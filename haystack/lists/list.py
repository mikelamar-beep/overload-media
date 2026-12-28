#!/usr/bin/env python3
"""Countdown-list TikTok: real footage + voice + the real app on a phone in a real hand.
  python3 list.py SPEC.json OUT.mp4 [--stills]      see README.md"""
import sys,json,subprocess,os,re,shutil,tempfile,hashlib
import cv2,numpy as np,soundfile as sf
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE);import design as D
W,H,FPS=1080,1920,30;S=json.load(open(sys.argv[1]));OUT=sys.argv[2];STOCK=os.environ.get('HS_STOCK','/home/claude/stock/v');KOK=os.environ.get('KOKORO','/tmp/k')
tmp=tempfile.mkdtemp();SR=24000
# ---- voice: one take per line, tight gaps, word times from whisper
from kokoro_onnx import Kokoro
from faster_whisper import WhisperModel
kok=Kokoro(f'{KOK}/kokoro-v1.0.onnx',f'{KOK}/voices-v1.0.bin');wh=WhisperModel('base.en',compute_type='int8')
norm=lambda w:re.sub(r"[^a-z0-9']",'',w.lower().replace('’',"'"))
import difflib
def take(l):
    say=l.get('speak',l['say']);a,_=kok.create(say,voice=S.get('voice','af_heart'),speed=l.get('speed',S.get('speed',1.12)))
    e=np.abs(a)>.012;i=np.flatnonzero(e);a=a[max(0,i[0]-240):i[-1]+1400].astype(np.float32);a[-600:]*=np.linspace(1,0,600)
    from math import gcd
    b=np.interp(np.arange(0,len(a),1.5),np.arange(len(a)),a).astype(np.float32)
    seg,_=wh.transcribe(b,word_timestamps=True,initial_prompt='Haystack. Sabbath. Adventist. Orion. Rook.');got=[(norm(w.word),w.start,w.end) for s in seg for w in s.words]
    want=l['say'].split();t=[None]*len(want);dur=len(a)/SR
    for m in difflib.SequenceMatcher(None,[g[0] for g in got],[norm(w) for w in want]).get_matching_blocks():
        for k in range(m.size):t[m.b+k]=got[m.a+k][1:]
    for i in range(len(want)):
        if t[i] is None:
            p=t[i-1][1] if i else 0;n=next((x[0] for x in t[i+1:] if x),dur);t[i]=(p,max(p+.08,min(n,p+.4)))
    print(f"{dur:4.2f}s  {l['say']}   | heard: {' '.join(g[0] for g in got)}");return a,[(w,*x) for w,x in zip(want,t)],dur
t=0;parts=[]
for l in S['lines']:
    a,ws,d=take(l);l['t0']=t;l['words']=[(w,x+t,y+t) for w,x,y in ws];l['t1']=t+d+l.get('gap',S.get('gap',.14));parts.append(a);parts.append(np.zeros(round((l['t1']-t-d)*SR),np.float32));t=l['t1']
VO=t;CARD=1.1;TOT=VO+CARD;voice=np.concatenate(parts+[np.zeros(round(CARD*SR)+SR,np.float32)])[:round(TOT*SR)];sf.write(tmp+'/v.wav',voice,SR)
at=lambda l,w,n=0:[x for x in l['words'] if norm(x[0])==norm(w)][n][1]
# ---- app footage
A=next(l for l in S['lines'] if l['part']=='app');cl=[l for l in S['lines'] if l['part'] in('app','close') and not l.get('clip')]
app0=A['t0'];app1=cl[-1]['t1'];q=dict(S['app']);clip=q.pop('clip');q['dur']=app1-app0;tc=q.pop('clip_tap',None)
T_=lambda v:(at(A,v[0])-app0+v[1]) if isinstance(v,list) else v
q['taps']=[[T_(x[0]),*x[1:]] for x in q.get('taps',[])]
if 'type' in q:q['type']={**q['type'],'from':T_(q['type']['from']),'to':T_(q['type']['to'])}
if 'reply' in q:q['reply']=[q['reply'][0],T_(q['reply'][1])]
if 'at' in q:q['at']=[T_(x) for x in q['at']]
json.dump(q,open(tmp+'/cues.json','w'));subprocess.run([sys.executable,HERE+'/app.py',tmp+'/cues.json',tmp],check=True)
finger=next((x[0] for x in q['taps'] if x[2]=='finger'),None)
off=(tc-finger) if tc is not None and finger is not None else S['app'].get('clip_from',0)
class Clip:
    def __init__(s,c):
        s.v=cv2.VideoCapture(f'{STOCK}/{c}.mp4');assert s.v.isOpened(),c;s.fps=s.v.get(5);s.n=int(s.v.get(7));s.i=-1;s.f=None
    def at(s,t):
        k=min(max(0,round(t*s.fps)),s.n-2)
        if k<s.i or k>s.i+90:s.v.set(1,k);s.i=k-1
        while s.i<k:
            ok,f=s.v.read();s.i+=1
            if ok:s.f=f
        return s.f
pc=Clip(clip)
def green(img):
    b,g,r=[x.astype(np.int16) for x in cv2.split(img)];m=((g-np.maximum(r,b)>42)&(g>85)).astype(np.uint8)*255
    # keep the biggest green area and fill holes inside it (tracking crosses); a finger crosses the edge, so it isn't a hole
    n,l,st,_=cv2.connectedComponentsWithStats(cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((3,3))))
    if n<2:return None
    k=1+int(np.argmax(st[1:,4]))
    if st[k,4]<9000:return None
    o=np.zeros_like(m);cv2.drawContours(o,cv2.findContours((l==k).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],-1,255,-1);return o
def matte(img,m):   # soft edge from the actual color, not the hard mask
    b,g,r=[x.astype(np.float32) for x in cv2.split(img)];s=np.clip((g-np.maximum(r,b)-12)/70,0,1)*255
    e=cv2.erode(m,np.ones((9,9)));d=cv2.dilate(m,np.ones((7,7)));return np.where(e>0,255,np.where(d>0,s,0)).astype(np.uint8)
def quad(m):
    P=cv2.findContours(m,0,1)[0][0].reshape(-1,2).astype(np.float32);b=cv2.boxPoints(cv2.minAreaRect(cv2.convexHull(P)));c=b.mean(0)
    b=np.array(sorted(b,key=lambda p:np.arctan2(p[1]-c[1],p[0]-c[0])));b=np.roll(b,-int(np.argmin(b.sum(1))),0);L=[]
    for i in range(4):
        p,e=b[i],b[(i+1)%4]-b[i];n=np.linalg.norm(e);u=e/n;v=P-p;al=v@u/n;dd=np.abs(v[:,0]*u[1]-v[:,1]*u[0]);s=P[(al>.1)&(al<.9)&(dd<6)]
        if len(s)<25:L.append((p,u))
        else:vx,vy,x,y=cv2.fitLine(s,cv2.DIST_HUBER,0,.01,.01).ravel();L.append((np.array([x,y]),np.array([vx,vy])))
    X=lambda a,b:a[0]+a[1]*np.linalg.solve(np.array([a[1],-b[1]]).T,b[0]-a[0])[0]
    return np.float32([X(L[3],L[0]),X(L[0],L[1]),X(L[1],L[2]),X(L[2],L[3])])
nA=round((app1-app0)*FPS)+2;Qs=[]
for k in range(nA):
    m=green(pc.at(off+k/FPS));Qs.append(quad(m) if m is not None else None)
good=[x for x in Qs if x is not None];print(f'phone found in {len(good)}/{nA} frames, clip from {off:.2f}s');assert len(good)>nA*.9
med=np.median(good,0);ph=max(med[:,1])-min(med[:,1]);fh=pc.at(off).shape[0];fw=pc.at(off).shape[1];Z=max(H/fh,1210/ph)
C=np.array([(x if x is not None else med).mean(0) for x in Qs]);C=np.stack([cv2.GaussianBlur(C[:,i:i+1].astype(np.float32),(1,61),14,borderType=cv2.BORDER_REPLICATE)[:,0] for i in(0,1)],1)
def mat(k):   # the camera gently follows the phone
    cx,cy=C[min(k,nA-1)];tx=min(max(0,cx-W/2/Z),fw-W/Z);ty=min(max(0,cy-ph/2-(135 if Z>H/fh+.01 else 0)/Z),fh-H/Z);return np.float32([[Z,0,-tx*Z],[0,Z,-ty*Z]])
def filt(k,r=3):
    n=[Qs[j] for j in range(max(0,k-r),min(nA,k+r+1)) if Qs[j] is not None];return np.median(n,0).astype(np.float32) if n else med.astype(np.float32)
bar=int(round(39*3))
def app_frame(k):
    M=mat(k);f=pc.at(off+k/FPS);m=green(f);Q=filt(k)@M[:,:2].T+M[:,2];img=cv2.warpAffine(f,M,(W,H),flags=cv2.INTER_CUBIC)
    s=cv2.imread(f'{tmp}/app/{min(k,len(os.listdir(tmp+"/app"))-1):04d}.jpg');s=np.vstack([np.full((bar,s.shape[1],3),s[3,s.shape[1]//2],np.uint8),s])
    cv2.putText(s,'9:41',(70,78),cv2.FONT_HERSHEY_DUPLEX,1.35,(24,32,42),3,cv2.LINE_AA)
    h,w=s.shape[:2];ar=np.linalg.norm(Q[3]-Q[0])/np.linalg.norm(Q[1]-Q[0]);ch=min(h,int(w*ar));w2=min(w,int(ch/ar))
    G=cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[w,ch],[0,ch]]),Q.astype(np.float32));scr=cv2.warpPerspective(cv2.GaussianBlur(s[:ch],(3,3),0),G,(W,H),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE)
    if m is None:return img
    al=cv2.warpAffine(matte(f,m),M,(W,H),flags=cv2.INTER_CUBIC);m=cv2.warpAffine(m,M,(W,H));al=np.clip((cv2.GaussianBlur(al,(9,9),0).astype(np.int16)-50)*1.7,0,255).astype(np.uint16)[...,None]
    near=cv2.dilate(m,np.ones((41,41)))>0;b,g,r=cv2.split(img);img=cv2.merge([b,np.where(near,np.minimum(g,cv2.addWeighted(r,.55,b,.45,0)),g),r]);img=grade(img)
    sc=cv2.convertScaleAbs(scr,alpha=S['app'].get('bright',.97));return ((img*(255-al)+sc*al)//255).astype(np.uint8)
# ---- grade: soft S-curve, slightly warm, so clips from different cameras sit together
x=np.arange(256)/255;c=x+.045*np.sin((x-.5)*2*np.pi)*-1*-1;LUT=np.stack([np.clip((c*.965+.004)*255,0,255),np.clip(c*1.0*255,0,255),np.clip((c*1.03+.006)*255,0,255)],1).astype(np.uint8)[:,None,:].transpose(1,0,2)
grade=lambda f:cv2.LUT(f,LUT)
clips={}
def stock(l,t):
    seq=l['clip'] if isinstance(l['clip'][0],list) else [l['clip']];edges=[l['t0']]+[at(l,s[3],s[4] if len(s)>4 else 0)-.04 for s in seq[1:]]
    j=max(i for i,e in enumerate(edges) if t>=e or i==0);cid,frm,cxf=seq[j][:3];end=edges[j+1] if j+1<len(edges) else l['t1']
    key=(id(l),j);clips.setdefault(key,Clip(cid));f=clips[key].at(frm+(t-edges[j])*l.get('rate',1));h,w=f.shape[:2];z=max(H/h,W/w)*(1.015+.02*(t-edges[j]))*l.get('zoom',1)
    X=min(max(0,cxf*w-W/2/z),w-W/z);Yv=(h-H/z)*l.get('cy',.5);return cv2.warpAffine(f,np.float32([[z,0,-X*z],[0,z,-Yv*z]]),(W,H),flags=cv2.INTER_CUBIC if z>1.2 else cv2.INTER_LINEAR)
# ---- overlays
spr={}
def put(img,key,make,dy=0):
    if key not in spr:
        a=np.array(make());ys=np.flatnonzero(a[...,3].any(1));xs=np.flatnonzero(a[...,3].any(0))
        spr[key]=None if len(ys)==0 else (ys[0],xs[0],a[ys[0]:ys[-1]+1,xs[0]:xs[-1]+1][:,:,[2,1,0,3]])
    if spr[key] is None:return
    y,x,a=spr[key];y+=dy;a=a[:H-y];R=img[y:y+a.shape[0],x:x+a.shape[1]];al=a[...,3:].astype(np.uint16);R[:]=((R*(255-al)+a[...,:3]*al+127)//255).astype(np.uint8)
def chunks(l):
    ws=l['words'][l.get('cap_from',0):];out,cur=[],[]
    for w in ws:
        cur.append(w)
        if len(cur)==4 or w[0][-1] in '.?!' or (w[0][-1]==',' and len(cur)>=2):out.append(cur);cur=[]
    if cur:out.append(cur)
    for i in range(len(out)-1,0,-1):
        if len(out[i])==1 and len(out[i-1])<=4 and out[i-1][-1][0][-1] not in '.?!':out[i-1]+=out.pop(i)
    return out
for l in S['lines']:l['caps']=chunks(l) if l['part']!='hook' else []
items=[l for l in S['lines'] if l['part']=='item'];nums=[];[nums.append(l['number']) for l in items if l['number'] not in nums];N=len(nums)
def frame(t):
    l=next((x for x in S['lines'] if x['t0']<=t<x['t1']),None);e=round(min(t-(l['t0'] if l else VO),.27)*30)/30
    if l is None:return cv2.cvtColor(np.array(D.end_card(t-VO).convert('RGB')),cv2.COLOR_RGB2BGR)
    inapp=l in cl;img=app_frame(round((t-app0)*FPS)).copy() if inapp else grade(stock(l,t)).copy()
    k=S.get('scrim',.8) if not inapp else .35;put(img,('scrim',k),lambda:D.scrim(k))
    if l['part']=='hook':put(img,'p0',lambda:D.progress(0,N));put(img,('h',e),lambda:D.hook(S['hook'],max(e,.2)))
    if l['part']=='item':
        i=nums.index(l['number'])+1;put(img,('p',i),lambda:D.progress(i,N));first=next(x for x in items if x['number']==l['number'])
        e2=round(min(t-first['t0'],.27)*30)/30 if l['label']==first['label'] else .27
        put(img,('n',i,l['label'],e2),lambda:D.number_card(l['number'],l['label'],e2,i==N))
        if l.get('tease'):put(img,('t',l['tease'],e),lambda:D.tease(l['tease'],e))
    for j,c in enumerate(l['caps']):
        z=l['caps'][j+1][0][1] if j+1<len(l['caps']) else l['t1']
        if c[0][1]-.03<=t<z-.03:
            a=max([0]+[n for n,w in enumerate(c) if t>=w[1]-.03]);ws=[re.sub(r'[.,]$','',w[0]) for w in c];put(img,('c',id(c),a),lambda:D.captions(ws,a),66 if inapp else 0)
    return img
if '--stills' in sys.argv:
    T=[.02]+[ (l['t0']+l['t1'])/2 for l in S['lines']]+[app0+q['dur']*f for f in(.15,.35,.5,.65,.8,.95)]+[VO+.6]
    I=[cv2.resize(frame(t),(405,720)) for t in sorted(T)];
    while len(I)%6:I.append(np.zeros_like(I[0]))
    cv2.imwrite(OUT,np.vstack([np.hstack(I[i:i+6]) for i in range(0,len(I),6)]));print(f'{TOT:.1f}s');sys.exit()
mus=S.get('music');mf=f'{STOCK}/../m{mus}.mp3'
fc=f'[1:a]aresample=48000,aformat=channel_layouts=stereo,volume=1.0,asplit=2[v][k];'
if mus:fc+=f'[2:a]atrim={S.get("music_from",0)},asetpts=PTS-STARTPTS,aresample=48000,volume=.16,afade=t=in:d=0.15,afade=t=out:st={TOT-.8:.3f}:d=0.8[m];[m][k]sidechaincompress=threshold=.05:ratio=4:attack=20:release=250[m2];[v][m2]amix=inputs=2:normalize=0,'
else:fc+='[k]anullsink;[v]anull,'
fc+='loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000[a]'
V=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',tmp+'/v.wav']+(['-i',mf] if mus else [])+['-filter_complex',fc,'-map','0:v','-map','[a]','-c:v','libx264','-crf','19','-preset','medium','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-t',f'{TOT:.3f}',OUT],stdin=subprocess.PIPE)
for i in range(round(TOT*FPS)):V.stdin.write(cv2.cvtColor(frame(i/FPS),cv2.COLOR_BGR2RGB).tobytes())
V.stdin.close();assert V.wait()==0;shutil.rmtree(tmp);print(f'{OUT} {TOT:.1f}s  app {app0:.1f}-{app1:.1f}')
