#!/usr/bin/env python3
"""Two-sided conversation (Mike, Jan 1, 2027): line down the middle, only the person talking is in color, the other is grayscale.
After each line the color moves to the other person for a silent reaction, then they answer.
  python3 duo.py SPEC.json OUT.mp4 [--stills]     run from this folder
SPEC: {"clip", "labels", "crop":[left x, right x] (0-1, left edge of each half-width crop), "lines":[[side 0|1, text, talk_from, talk_to, pause after], ...],
 "react":[[from,to],[from,to]], "voices":[l,r], "screens":[png,...], "titles":[[a,b],...], "app_say", "brand"}
Statement mode (Mike: statement, pause, cut, statement, app): "app" per line index {"3":{"shots":[png,...],"tap":[x,y],"ring":[x0,y0,x1,y1],"title":[a,b],"dur":1.6}} cuts to the full-screen app after that line. "lead" = silent beat after each cut.
Rough cut: free Kokoro voices over reused footage, so lips don't match."""
import sys,os,json,subprocess
import numpy as np,cv2,soundfile as sf
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE+'/../lists',HERE+'/../../tools'];import design as D
S=json.load(open(sys.argv[1]));OUT=sys.argv[2];W,H,FPS,SR=1080,1920,30,24000;K=os.environ.get('KOKORO','/tmp/k');T='/tmp/duo';os.makedirs(T,exist_ok=True);OV=S.get('brand')=='overload'
from kokoro_onnx import Kokoro
KO=Kokoro(f'{K}/kokoro-v1.0.onnx',f'{K}/voices-v1.0.bin')
def say(t,v,sp):
    a,_=KO.create(t,voice=v,speed=sp);i=np.flatnonzero(np.abs(a)>.012);a=a[max(0,i[0]-200):i[-1]+900];return a/np.abs(a).max()*.8
cap=cv2.VideoCapture(S['clip']);cf=cap.get(5);F=[]
while 1:
    ok,f=cap.read()
    if not ok:break
    F.append(f)
h0,w0=F[0].shape[:2]
# Smooth timeline (Mike, Jan 1: cuts were rough, app must feel natural). Nothing jumps: color fades between sides, footage dissolves,
# and the app grows out of the phone in the right person's hand, stays beside them, then goes back into it.
ev=[];APPS=[];aud=[];seg=[[],[]];t=0;LEAD=S.get('lead',.4);APP=S.get('app',{});N=len(S['lines']);act=[]
for i,(s,txt,a,b,p) in enumerate(S['lines']):
    x=say(S.get('say',{}).get(str(i),txt),S['voices'][s],S.get('speed',1.05));d=len(x)/SR;same=i and S['lines'][i-1][0]==s;L=.16 if same else LEAD if i else .15;k=APP.get(str(i));z=k.get('dur',2.3) if k else 0
    act.append((t,s));seg[s].append((t+L-.12,a,b,1.0))
    if not same:seg[1-s].append((t,*S['idle'][1-s],.55))
    ev.append((t+L,t+L+d,s,txt));aud+=[np.zeros(int(L*SR)),x]
    e=t+L+d
    if k:seg[s].append((e-.05,*S['use'],.8));APPS.append([e-min(k['pre'],d) if k.get('pre') else e+.12,e+z,str(i)]);aud.append(np.zeros(int(z*SR)));t=e+z
    else:seg[s].append((e+.05,*S['hold'][s],.7));aud.append(np.zeros(int(p*SR)));t=e+p
END=t;x=say(S['app_say'],S.get('app_voice','am_michael'),1.1);AL=max(len(x)/SR+.6,1.9*len(S['screens']));aud+=[np.zeros(int(.3*SR)),x];CARD=1.5;TOT=END+AL+CARD
sf.write(T+'/v.wav',np.concatenate(aud),SR)
HW=W//2
def src(ts):
    u=min(len(F)-1.001,max(0,ts*cf));k=int(u);return F[k]
def pp(u,a,b):
    L=max(.05,b-a);m=max(0,u)%(2*L);return a+(m if m<L else 2*L-m)
sm=lambda x:0. if x<=0 else 1. if x>=1 else x*x*(3-2*x)
DIS=.3
DF=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM);FC={}
def morph(A,B,w,key):      # head turns from one take to the next instead of ghosting
    if key not in FC:
        g=[cv2.cvtColor(x,cv2.COLOR_BGR2GRAY) for x in(A,B)];FC.clear();FC[key]=(DF.calc(g[0],g[1],None),DF.calc(g[1],g[0],None))
    fa,fb=FC[key];h,w_=A.shape[:2];X,Y=np.meshgrid(np.arange(w_,dtype=np.float32),np.arange(h,dtype=np.float32))
    a=cv2.remap(A,X-fa[...,0]*w,Y-fa[...,1]*w,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE);b=cv2.remap(B,X-fb[...,0]*(1-w),Y-fb[...,1]*(1-w),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    m=sm((w-.3)/.4);return cv2.addWeighted(b,m,a,1-m,0)
def side(q,t):
    Q=seg[q];k=max([0]+[i for i,v in enumerate(Q) if t>=v[0]]);v=Q[k]
    if k and t-v[0]<DIS:
        o=Q[k-1];x0=max(0,int((S['crop'][q])*w0)-40);x1=min(w0,int((S['crop'][q]+.5)*w0)+40);e0=v[0]
        A=src(pp((e0-o[0])*o[3],o[1],o[2])).copy();B=src(pp(DIS*v[3],v[1],v[2]));A[:,x0:x1]=morph(A[:,x0:x1].copy(),B[:,x0:x1].copy(),sm((t-e0)/DIS),(q,k));return A
    return src(pp((t-v[0])*v[3],v[1],v[2]))
def on(q,t):       # 1 = in color, 0 = grayscale, eased
    k=max(i for i,v in enumerate(act) if t>=v[0]);cur=float(act[k][1]==q)
    if k and act[k-1][1]!=act[k][1]:w=sm((t-act[k][0])/.34);return cur*w+(1-cur)*(1-w)
    return cur
def panel(q,t):
    c=on(q,t);f=side(q,t);z=1+.045*c;cw=w0/2/z;ch=h0/z;x0=S['crop'][q]*w0+(w0/2-cw)/2;y0=(h0-ch)*.45
    M=np.float32([[HW/cw,0,-x0*HW/cw],[0,H/ch,-y0*H/ch]]);f=cv2.warpAffine(f,M,(HW,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    if c<.999:
        g=cv2.convertScaleAbs(cv2.cvtColor(cv2.cvtColor(f,cv2.COLOR_BGR2GRAY),cv2.COLOR_GRAY2BGR),alpha=.6);f=cv2.addWeighted(f,c,g,1-c,0)
    return f
def rgba(im):return np.array(im).astype(np.float32)[...,[2,1,0,3]]
def put(f,a,x,y,k=1):
    x,y=int(x),int(y);h,w=a.shape[:2];x0,y0,x1,y1=max(0,x),max(0,y),min(W,x+w),min(H,y+h)
    if x0>=x1 or y0>=y1:return
    q=a[y0-y:y1-y,x0-x:x1-x];al=q[...,3:]/255*k;f[y0:y1,x0:x1]=(f[y0:y1,x0:x1]*(1-al)+q[...,:3]*al).astype(np.uint8)
COL=[(206,40,40,255),(38,132,72,255)]
def label(t,side,on):
    L=t.split('\n');z=50 if max(map(len,L))<10 else 42;f=D._font('text',z);tw=max(f.getlength(q) for q in L);h=36+len(L)*(z+8);ic=82 if S.get('icons') else 0;w=tw+60+ic;im=Image.new('RGBA',(500,h));d=ImageDraw.Draw(im);x=250-w/2
    d.rounded_rectangle((x,0,x+w,h-1),30,fill=COL[side] if on else (88,88,88,255))
    if ic:
        cx,cy=x+62,h/2
        if side==0:[d.line(q,fill='white',width=12) for q in((cx-17,cy-17,cx+17,cy+17),(cx+17,cy-17,cx-17,cy+17))]
        else:d.line((cx-20,cy+1,cx-5,cy+17,cx+21,cy-17),fill='white',width=12,joint='curve')
    for k,q in enumerate(L):d.text((x+30+ic+tw/2,18+(k+.5)*(z+8)),q,font=f,fill='white',anchor='mm')
    return rgba(im)
LB={(s,o):label(S['labels'][s],s,o) for s in(0,1) for o in(0,1)};LY=S.get('label_y',500)
def capim(txt,side):
    f=D._font('text',64);ws=txt.split();L=[];c=''
    for w in ws:
        if c and f.getlength(c+' '+w)>860:L.append(c);c=w
        else:c=(c+' '+w).strip()
    L.append(c)
    import re
    P2=re.split(r'(?<=[.?!]) ',txt)
    if len(L)>=2 and len(P2)==2 and max(f.getlength(q) for q in P2)<=900:L=P2
    elif len(L)==2:i=min(range(1,len(ws)),key=lambda i:max(f.getlength(' '.join(ws[:i])),f.getlength(' '.join(ws[i:]))));L=[' '.join(ws[:i]),' '.join(ws[i:])]
    h=len(L)*80+40;im=Image.new('RGBA',(W,h));d=ImageDraw.Draw(im);tw=max(f.getlength(q) for q in L);d.rounded_rectangle((W/2-tw/2-36,0,W/2+tw/2+36,h-1),32,fill=(150,26,26,242) if side==0 else (22,92,52,242))
    for k,q in enumerate(L):d.text((W/2,20+(k+.5)*80),q,font=f,fill='white',anchor='mm')
    return rgba(im)
CP=[capim(e[3],e[2]) for e in ev]
def phone(p):
    s=Image.open(p)
    if OV:return rgba(s.convert('RGBA').resize((700,round(s.height*700/s.width)),Image.LANCZOS))
    s=s.convert('RGB');pw=700;s=s.resize((pw,round(s.height*pw/s.width)),Image.LANCZOS);B=16;p=Image.new('RGBA',(pw+2*B,s.height+60+2*B));ImageDraw.Draw(p).rounded_rectangle((0,0,p.width-1,p.height-1),96,fill=(22,22,25,255));q=Image.new('RGB',(pw,s.height+60),(252,247,238));q.paste(s,(0,60));d=ImageDraw.Draw(q);d.text((78,42),'9:41',font=D._font('small',29),fill=(40,32,26),anchor='mm');d.rounded_rectangle((pw//2-92,16,pw//2+92,60),22,fill=(12,12,14));m=Image.new('L',q.size);ImageDraw.Draw(m).rounded_rectangle((0,0,pw-1,q.height-1),82,fill=255);p.paste(q,(B,B),m);return rgba(p)
PH=[phone(p) for p in S['screens']]
def head(L):
    f=D._font('text' if OV else 'display',72);im=Image.new('RGBA',(W,230));d=ImageDraw.Draw(im)
    for i,l in enumerate(L):d.text((W/2,60+i*88),l,font=f,fill=(251,246,236,255),anchor='mm')
    return rgba(im)
HD=[head(x) for x in S['titles']]
if OV:
    import app_endcard;OC=cv2.imread(app_endcard.card(T+'/card.png'))
tag=Image.new('RGBA',(W,50));ImageDraw.Draw(tag).text((W/4,25),'rough cut',font=D._font('small',30),fill=(255,255,255,170),anchor='mm');TAG=rgba(tag)
SHOT={k:[phone(p) for p in v['shots']] for k,v in APP.items()};PW=SHOT[next(iter(SHOT))][0].shape[1];PHH=SHOT[next(iter(SHOT))][0].shape[0]
def pill(t):
    f=D._font('text',46);w=f.getlength(t)+76;im=Image.new('RGBA',(W,92));d=ImageDraw.Draw(im);d.rounded_rectangle((W/2-w/2,0,W/2+w/2,91),46,fill=(255,107,26,255) if OV else (38,110,64,255));d.text((W/2,46),t,font=f,fill='white',anchor='mm');return rgba(im)
PILL={k:pill(v['title']) for k,v in APP.items()};HAND=S['hand']     # where the phone is held, in px on the finished frame
SIDE=(S.get('phone_x',322),1050,.82);MID=(540,1180,1.0)
SHA=None
def place(f,im,cx,cy,sc,k=1,shadow=1):
    w,h=max(2,int(im.shape[1]*sc)),max(2,int(im.shape[0]*sc));q=cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA if sc<1 else cv2.INTER_LINEAR);x,y=cx-w/2,cy-h/2
    if shadow and sc>.3:
        p=int(60*sc);sh=np.zeros((h+2*p,w+2*p,4),np.float32);sh[p:-p,p:-p,3]=q[...,3]*.5;s4=cv2.resize(sh,(sh.shape[1]//8,sh.shape[0]//8));s4=cv2.GaussianBlur(s4,(0,0),max(1,3.2*sc));put(f,cv2.resize(s4,(sh.shape[1],sh.shape[0])),x-p,y-p+18*sc,k)
    put(f,q,x,y,k)
mix=lambda a,b,w:tuple(p+(q-p)*w for p,q in zip(a,b))
eo=lambda x:1-(1-min(1,max(0,x)))**3
RM=Image.new('L',(PW,PHH),0);ImageDraw.Draw(RM).rounded_rectangle((20,20,PW-21,PHH-21),80,fill=255);RM=(np.array(RM).astype(np.float32)/255)[...,None]
def push(a,b,q):           # the next screen slides in, like a real phone
    if q<=0:return a
    if q>=1:return b
    I=30 if OV else 16;w=PW-2*I;d=int(w*q);m=a.copy();m[:,I:I+w-d]=a[:,I+d:I+w];m[:,I+w-d:I+w]=b[:,I:I+d];o=a*(1-RM)+m*RM;o[...,3]=a[...,3];return o
def appover(f,t,a,b,k,last):
    v=APP[k];P=SHOT[k];u=t-a;IN,OUT=.5,.4;w=eo(u/IN)
    if not last:w=min(w,1-sm((t-(b-OUT))/OUT))
    h0_=(HAND[0],HAND[1],.13);cx,cy,sc=mix(h0_,SIDE,w);al=min(1,w/.12)
    fx=v.get('focus',v.get('tap') or [.5,.4]);g=sm((u-.45)/1.1)*.045;cy-=(fx[1]-.5)*PHH*sc*g;sc*=1+g
    at=.95;tp=v.get('tap')
    if last:
        m=sm((t-b)/.55);cx,cy,sc=mix((cx,cy,sc),MID,m)
    st=v.get('steps') or ([dict(shot=1,tap=tp,at=at)] if tp and len(P)>1 else []);im=P[0];cur=P[0]
    for e in st:
        nx=P[e['shot']];im=push(cur,nx,eo((u-e['at'])/.4)) if e.get('push') else (cur if u<=e['at'] else nx if u>=e['at']+.12 else cur*(1-sm((u-e['at'])/.12))+nx*sm((u-e['at'])/.12))
        if u<e['at']+(.4 if e.get('push') else .12):break
        cur=nx
    if last and t>b+.15:
        n=min(len(PH)-1,int((t-b-.15)/((AL-.15)/len(PH))));s0=b+.15+n*(AL-.15)/len(PH);q=eo((t-s0-(.25 if n==0 else 0))/.45);prev=(P[-1] if n==0 else PH[n-1]);cur=PH[n]
        if prev.shape==cur.shape:im=push(prev,cur,q)
        else:im=cur
    place(f,im,cx,cy,sc,al)
    for e in st:
        if e.get('tap') and abs(u-e['at'])<.3:
            tx,ty=e['tap'];at=e['at']
            if OV:X=cx+(tx-.5)*PW*sc;Y=cy+(ty-.5)*PHH*sc
            else:X=cx+((16+tx*700)/PW-.5)*PW*sc;Y=cy+((76+ty*(PHH-92))/PHH-.5)*PHH*sc
            r=(36-9*(u>at))*min(1,(.3-abs(u-at))/.12);o=f.copy();cv2.circle(o,(int(X),int(Y)),int(max(1,r)),(225,225,225) if OV else (70,70,70),-1,cv2.LINE_AA);cv2.addWeighted(o,.5,f,.5,0,f)
    kp=sm((u-.25)/.25)*(1-sm((t-(b-OUT-.05))/.2));put(f,PILL[k],SIDE[0]-W/2,284+20*(1-sm((u-.25)/.25)),kp)
def scene(t):
    f=np.hstack([panel(0,t),panel(1,t)]);app=next((c for c in APPS if c[0]<=t<c[1]),None);last=t>=END
    if last:app=APPS[-1]
    cv2.rectangle(f,(HW-4,0),(HW+3,H),(255,255,255),-1)
    hide=0 if not app else sm((t-app[0]-.1)/.25)*(1 if last or app is APPS[-1] else 1-sm((t-app[1]+.35)/.3))
    for q in(0,1):
        c=on(q,t);x,y=HW/2+q*HW-250,LY+110
        k=(1-hide) if q==0 else 1
        put(f,LB[q,0],x,y-LB[q,0].shape[0],k)
        if c>0:put(f,LB[q,1],x,y-LB[q,1].shape[0],k*c)
    if last:
        u=sm((t-END)/.5);f=cv2.convertScaleAbs(cv2.addWeighted(f,1-u,cv2.resize(cv2.GaussianBlur(cv2.resize(f,(270,480)),(0,0),9),(W,H)),u,0),alpha=1-.62*u)
        n=min(len(HD)-1,int((t-END)/(AL/len(HD))));put(f,HD[n],0,170,sm((t-END-n*AL/len(HD)-.2)/.3)*(1-(sm((t-END-(n+1)*AL/len(HD)+.2)/.2) if n+1<len(HD) else 0)))
    if app:appover(f,t,*app,last or app is APPS[-1])
    for i,e in enumerate(ev):
        z=(ev[i+1][0]-(.16 if S['lines'][i+1][0]==e[2] else LEAD)) if i+1<N else END
        if str(i) in APP:z=e[1]+(.45 if APP[str(i)].get('pre') else .12)
        k=sm((t-e[0]+.1)/.14)*(1-sm((t-z+.02)/.16))
        if k>0:put(f,CP[i],0,1500-CP[i].shape[0],k)
    if S.get('rough') and not last:put(f,TAG,0,140)
    return f
def card(t):return OC if OV else cv2.cvtColor(np.array(D.end_card(t).convert('RGB')),cv2.COLOR_RGB2BGR)
def frame(t):
    z=END+AL
    if t<z:return scene(t)
    u=sm((t-z)/.35);return card(t-z) if u>=1 else cv2.addWeighted(card(t-z),u,scene(z-.01),1-u,0)
print('conversation',round(END,1),'total',round(TOT,1))
if '--stills' in sys.argv:
    ts=sorted([q for e in ev for q in((e[0]+e[1])/2,)]+[q for c in APPS for q in(c[0]+.14,c[0]+.3,c[0]+.95,c[1]-.5,c[1]-.15)]+[END+.3,END+1,END+AL-.3,TOT-.3]);r=[cv2.resize(frame(x),(270,480),interpolation=cv2.INTER_AREA) for x in ts]
    while len(r)%8:r.append(r[-1]*0)
    cv2.imwrite(OUT,np.vstack([np.hstack(r[i:i+8]) for i in range(0,len(r),8)]));sys.exit()
v=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p',T+'/v.mp4'],stdin=subprocess.PIPE)
for i in range(round(TOT*FPS)):v.stdin.write(frame(i/FPS).tobytes())
v.stdin.close();v.wait()
subprocess.run(['ffmpeg','-v','error','-y','-i',T+'/v.mp4','-i',T+'/v.wav','-stream_loop','-1','-i','/tmp/hslists/m657.mp3','-filter_complex',f'[1:a]aresample=44100,loudnorm=I=-15:TP=-1.5,aresample=44100,apad[a];[2:a]volume=0.06,afade=t=out:st={TOT-.7:.2f}:d=0.7[m];[a][m]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[o]','-map','0:v','-map','[o]','-c:v','copy','-c:a','aac','-b:a','160k','-t',f'{TOT:.2f}','-movflags','+faststart',OUT],check=True);print(OUT)
