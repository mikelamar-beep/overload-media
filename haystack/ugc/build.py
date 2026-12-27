#!/usr/bin/env python3
"""Presenter + real app video, like Mike's reference (Dec 26, 2026).
  python3 build.py spec.json CLIP_A.mp4 CLIP_B.mp4 OUT.mp4
A = presenter holding a phone with a green screen; B = same presenter, no phone.
spec "scene" picks the app footage in rec.py (filters, chat).
Cut points, app taps, highlights and captions all follow the spoken words (faster-whisper)."""
import sys,json,subprocess,os,re,shutil,tempfile,difflib
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__));W,H,FPS=1080,1920,30
spec=json.load(open(sys.argv[1]));A,B,OUT=sys.argv[2:5]
F=lambda w,s:ImageFont.truetype(f'{HERE}/../fonts/InterDisplay-{w}.otf',s)
NAVY,CREAM,GOLD,INK=(31,42,68),(251,246,236),(242,184,75),(42,32,24)
norm=lambda w:re.sub(r"[^a-z0-9']",'',w.lower().replace('’',"'"))
def words(clip,line):
    from faster_whisper import WhisperModel
    seg,_=WhisperModel('base.en',compute_type='int8').transcribe(np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',clip,'-ac','1','-ar','16000','-f','f32le','-'],capture_output=True,check=True).stdout,np.float32),word_timestamps=True,initial_prompt='Haystack. Sabbath.')
    got=[(norm(w.word),w.start,w.end) for s in seg for w in s.words];want=line.split()
    print('HEARD:',' '.join(g[0] for g in got))
    r=difflib.SequenceMatcher(None,[g[0] for g in got],[norm(w) for w in want]).ratio()
    if r<.8: print(f'WARNING: spoken words match the script only {r:.0%}; listen before posting')
    t=[None]*len(want)
    for m in difflib.SequenceMatcher(None,[g[0] for g in got],[norm(w) for w in want]).get_matching_blocks():
        for k in range(m.size):t[m.b+k]=got[m.a+k][1:]
    for i in range(len(want)):
        if t[i] is None:
            a=t[i-1][1] if i and t[i-1] else got[0][1];n=next((x for x in t[i+1:] if x),None);t[i]=(a,min(n[0],a+.35) if n else a+.3)
    return [(w,*x) for w,x in zip(want,t)]
at=lambda ws,word,n=0:[w for w in ws if norm(w[0])==norm(word)][n]
wa,wb=words(A,spec['a']['line']),words(B,spec['b']['line'])
a0=max(0,wa[0][1]-.06);cut=at(wa,spec['a']['app_from'])[1]-.04;a1=wa[-1][2]+.12
b0=max(0,wb[0][1]-.05);back=at(wb,spec['b']['face_from'])[1]-.06;b1=wb[-1][2]+.25
LA,LB=a1-a0,b1-b0;CARD=1.1;tmp=tempfile.mkdtemp()
q={'a':{'dur':a1-cut+.05,'tap':at(wa,spec['a']['tap'])[1]-cut},
   'b':{'dur':back-b0+.05,**{k:max(.35,at(wb,w)[1]-b0-.1) for k,w in spec['b']['show'].items()}},'scene':spec.get('scene','filters')}
json.dump(q,open(tmp+'/cues.json','w'));print('CUES',{k:v if isinstance(v,str) else {a:round(float(b),2) for a,b in v.items()} for k,v in q.items()})
subprocess.run([sys.executable,HERE+'/rec.py',tmp+'/cues.json',tmp],check=True)
def frames(clip):
    d=tmp+'/'+os.path.basename(clip)+'_f';os.makedirs(d)
    subprocess.run(['ffmpeg','-v','error','-i',clip,'-vf',f'fps={FPS},scale={W}:{H}:flags=lanczos:force_original_aspect_ratio=increase,crop={W}:{H}','-q:v','2',d+'/%04d.jpg'],check=True)
    return lambda i:cv2.imread(f'{d}/{min(max(i,0),len(os.listdir(d))-1)+1:04d}.jpg')
fa,fb=frames(A),frames(B)
hand=cv2.imread(tmp+'/hand.png');hand=np.vstack([np.full((76,hand.shape[1],3),hand[4,4],np.uint8),hand]);hh,hw=hand.shape[:2]
def quad(img):
    b,g,r=[c.astype(np.int16) for c in cv2.split(img)]
    m=((g-np.maximum(r,b)>45)&(g>90)).astype(np.uint8)*255
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5)));n,l,s,_=cv2.connectedComponentsWithStats(m)
    if n<2:return None,m
    k=1+int(np.argmax(s[1:,4]))
    if s[k,4]<8000:return None,m
    m=(l==k).astype(np.uint8)*255;hull=cv2.convexHull(cv2.findContours(m,0,1)[0][0]).reshape(-1,2).astype(np.float32)
    box=cv2.boxPoints(cv2.minAreaRect(hull));c=box.mean(0);box=np.array(sorted(box,key=lambda p:np.arctan2(p[1]-c[1],p[0]-c[0])))
    box=np.roll(box,-int(np.argmin(box.sum(1))),0)
    L=[]
    for i in range(4):   # refine each side with a line through nearby outline points (perspective)
        p,e=box[i],box[(i+1)%4]-box[i];n_=np.linalg.norm(e);u=e/n_;v=hull_pts(m)-p;al=v@u/n_;dd=np.abs(v[:,0]*u[1]-v[:,1]*u[0])
        s_=hull_pts(m)[(al>.18)&(al<.82)&(dd<14)]
        if len(s_)<20:L.append((p,u))
        else:vx,vy,x,y=cv2.fitLine(s_.astype(np.float32),cv2.DIST_HUBER,0,.01,.01).ravel();L.append((np.array([x,y]),np.array([vx,vy])))
    def X(a,b):t=np.linalg.solve(np.array([a[1],-b[1]]).T,b[0]-a[0]);return a[0]+a[1]*t[0]
    return np.float32([X(L[3],L[0]),X(L[0],L[1]),X(L[1],L[2]),X(L[2],L[3])]),m
def hull_pts(m):return cv2.findContours(m,0,1)[0][0].reshape(-1,2).astype(np.float32)
iA=range(round(a0*FPS),round(cut*FPS)+1);qs=[quad(fa(i))[0] for i in iA]
ok=[k for k,x in enumerate(qs) if x is not None];print(f'phone found in {len(ok)}/{len(qs)} frames')
if len(ok)<len(qs)*.9:print('WARNING: phone screen lost; check the clip')
def smooth(k):
    n=[qs[j] for j in range(max(0,k-2),min(len(qs),k+3)) if qs[j] is not None];return np.mean(n,0) if n else None
def phone(k):
    img=fa(iA[0]+k);Q=smooth(k)
    if Q is None:return img
    _,m=quad(img);ar=np.linalg.norm(Q[3]-Q[0])/np.linalg.norm(Q[1]-Q[0]);ch=min(hh,int(hw*ar))
    warp=cv2.warpPerspective(hand[:ch],cv2.getPerspectiveTransform(np.float32([[0,0],[hw,0],[hw,ch],[0,ch]]),Q),(W,H),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE)
    al=cv2.GaussianBlur(cv2.dilate(m,np.ones((5,5))),(5,5),0)[...,None]
    near=cv2.dilate(m,np.ones((31,31)))>0;b,g,r=cv2.split(img);img=cv2.merge([b,np.where(near,np.minimum(g,np.maximum(r,b)),g),r])
    return ((img.astype(np.uint16)*(255-al)+cv2.convertScaleAbs(warp,alpha=.96).astype(np.uint16)*al)//255).astype(np.uint8)
def punch(img,z,cy=.36):
    w,h=W/z,H/z;x,y=(W-w)/2,(H-h)*cy;return cv2.warpAffine(img,np.float32([[z,0,-x*z],[0,z,-y*z]]),(W,H),flags=cv2.INTER_LINEAR)
# captions: up to 3 words a box, spoken word in gold
def chunks(ws,t0):
    out,cur=[],[]
    for w in ws:
        cur.append((w[0],w[1]+t0,w[2]+t0))
        if len(cur)==3 or w[0][-1] in '.,?!':out.append(cur);cur=[]
    if cur:out.append(cur)
    if len(out)>1 and len(out[-1])==1:out[-2]+=out.pop()
    return out
caps=chunks(wa,-a0)+chunks(wb,LA-b0);f=F('ExtraBold',62);cache={}
def caption(t):
    for i,c in enumerate(caps):
        end=caps[i+1][0][1] if i+1<len(caps) else c[-1][2]+.25
        if c[0][1]-.03<=t<min(end-.03,c[-1][2]+.5):
            k=max([0]+[j for j,w in enumerate(c) if t>=w[1]-.03])
            if (i,k) not in cache:
                ws=[w[0].strip('.,') if w[0][-1] in '.,' else w[0] for w in c];sp=f.getlength(' ');tw=sum(f.getlength(w) for w in ws)+sp*(len(ws)-1)
                im=Image.new('RGBA',(int(tw)+72,116),(0,0,0,0));d=ImageDraw.Draw(im);d.rounded_rectangle((0,0,im.width-1,115),30,fill=(24,20,17,225));x=36
                for j,w in enumerate(ws):d.text((x,58),w,font=f,fill=GOLD if j==k else (255,255,255),anchor='lm');x+=f.getlength(w)+sp
                cache[i,k]=im
            return cache[i,k]
def hook():
    f2=F('ExtraBold',64);L=spec['hook'].split('\n');im=Image.new('RGBA',(W,96*len(L)+8),(0,0,0,0));d=ImageDraw.Draw(im)
    for i,l in enumerate(L):
        w=f2.getlength(l)+56;d.rounded_rectangle(((W-w)/2,i*92,(W+w)/2,i*92+96),22,fill=(255,255,255,255))
    for i,l in enumerate(L):d.text((W/2,i*92+48),l,font=f2,fill=INK,anchor='mm')
    return im
def card():
    im=Image.new('RGB',(W,H),NAVY);d=ImageDraw.Draw(im);ic=Image.open(HERE+'/../icon.png').convert('RGB').resize((330,330),Image.LANCZOS);m=Image.new('L',(330,330));ImageDraw.Draw(m).rounded_rectangle((0,0,329,329),74,fill=255)
    im.paste(ic,(375,560),m);d.text((540,985),'Haystack',font=F('ExtraBold',128),fill=CREAM,anchor='mm');d.text((540,1105),spec['card'][0],font=F('SemiBold',54),fill=CREAM,anchor='mm')
    d.rounded_rectangle((230,1190,850,1300),55,fill=GOLD);d.text((540,1245),spec['card'][1],font=F('Bold',46),fill=INK,anchor='mm');return np.array(im)[:,:,::-1].copy()
HK,CD=hook(),card();TOT=LA+LB+CARD;N=round(TOT*FPS);p1=at(wa,spec['a']['punch'])[1]-a0
V=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',A,'-i',B,'-filter_complex',
 f'[1:a]atrim={a0}:{a1},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,afade=t=out:st={LA-.03}:d=0.03[x];[2:a]atrim={b0}:{b1},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,afade=t=in:d=0.02[y];[x][y]concat=n=2:v=0:a=1,apad=whole_dur={TOT},loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000[a]',
 '-map','0:v','-map','[a]','-c:v','libx264','-crf','18','-preset','medium','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-t',str(TOT),OUT],stdin=subprocess.PIPE)
rd=lambda n,i:cv2.imread(f'{tmp}/{n}/{min(i,len(os.listdir(f"{tmp}/{n}"))-1):04d}.jpg')
def paste(img,im,y):
    a=np.array(im);h,w=a.shape[:2];x=(W-w)//2;R=img[y:y+h,x:x+w];al=a[...,3:].astype(np.uint16);R[:]=((R.astype(np.uint16)*(255-al)+a[...,2::-1].astype(np.uint16)*al)//255).astype(np.uint8)
for i in range(N):
    t=i/FPS
    if t<cut-a0:img=punch(phone(min(i,len(iA)-1)),(1.0 if t<p1 else 1.12)+.012*t)
    elif t<LA:img=cv2.resize(rd('a',round((t-(cut-a0))*FPS)),(W,H))
    elif t<LA+back-b0:img=cv2.resize(rd('b',round((t-LA)*FPS)),(W,H))
    elif t<LA+LB:img=punch(fb(round((t-LA+b0)*FPS)),1.04+.01*(t-LA))
    else:img=CD.copy()
    if t<cut-a0:paste(img,HK,112)
    if t<LA+LB:
        c=caption(t)
        y=spec.get('app_caption_y',1370) if cut-a0<=t<LA+back-b0 else 1370
        if q['scene']=='chat' and LA+q['b']['calendar']<=t<LA+q['b']['suggest']+.35:y=1200   # keep the top date ideas readable
        if c:paste(img,c,y)
    V.stdin.write(cv2.cvtColor(img,cv2.COLOR_BGR2RGB).tobytes())
V.stdin.close();assert V.wait()==0;shutil.rmtree(tmp)
print(f'{OUT}  {TOT:.1f}s  phone 0-{cut-a0:.1f}  app -{LA:.1f}  app -{LA+back-b0:.1f}  face -{LA+LB:.1f}  card')
