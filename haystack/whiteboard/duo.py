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
ev=[];cuts=[];aud=[];t=0;LEAD=S.get('lead',0.3);APP=S.get('app',{})
for i,(s,txt,a,b,p) in enumerate(S['lines']):
    x=say(S.get('say',{}).get(str(i),txt),S['voices'][s],S.get('speed',1.05));d=len(x)/SR;L=LEAD if i else .1
    ev.append((t+L,t+L+d,t+L+d+p,s,txt,a,b));aud+=[np.zeros(int(L*SR)),x,np.zeros(int(p*SR))];t+=L+d+p
    if str(i) in APP:
        z=APP[str(i)].get('dur',1.6);cuts.append((t,t+z,str(i)));aud+=[np.zeros(int(z*SR))];t+=z
END=t;x=say(S['app_say'],S.get('app_voice','am_michael'),1.1);AL=max(len(x)/SR+.5,1.7*len(S['screens']));aud+=[np.zeros(int(.25*SR)),x];CARD=1.4;TOT=END+AL+CARD
sf.write(T+'/v.wav',np.concatenate(aud),SR)
HW=W//2
def panel(side,ts,gray,z=1.0):
    f=F[min(len(F)-1,max(0,int(ts*cf)))];cw=w0/2/z;ch=h0/z;x0=S['crop'][side]*w0+(w0/2-cw)/2;y0=(h0-ch)*.45
    f=cv2.resize(f[int(y0):int(y0+ch),int(x0):int(x0+cw)],(HW,H),interpolation=cv2.INTER_LANCZOS4)
    if gray:g=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY);f=cv2.convertScaleAbs(cv2.cvtColor(g,cv2.COLOR_GRAY2BGR),alpha=.62)
    return f
def pp(u,a,b):
    L=max(.05,b-a);m=u%(2*L);return a+(m if m<L else 2*L-m)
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
    if len(L)==2:i=min(range(1,len(ws)),key=lambda i:max(f.getlength(' '.join(ws[:i])),f.getlength(' '.join(ws[i:]))));L=[' '.join(ws[:i]),' '.join(ws[i:])]
    h=len(L)*80+40;im=Image.new('RGBA',(W,h));d=ImageDraw.Draw(im);tw=max(f.getlength(q) for q in L);d.rounded_rectangle((W/2-tw/2-36,0,W/2+tw/2+36,h-1),32,fill=(150,26,26,242) if side==0 else (22,92,52,242))
    for k,q in enumerate(L):d.text((W/2,20+(k+.5)*80),q,font=f,fill='white',anchor='mm')
    return rgba(im)
CP=[capim(e[4],e[3]) for e in ev]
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
rest=S['react'];tag=Image.new('RGBA',(W,50));ImageDraw.Draw(tag).text((W/4,25),'rough cut',font=D._font('small',30),fill=(255,255,255,170),anchor='mm');TAG=rgba(tag)
def scene(t):
    k=max([0]+[i for i,e in enumerate(ev) if t>=e[0]-(LEAD if i else .1)-.001]);a,b,c,s,txt,x,y=ev[k];P=[0,0]
    if t<a:act=s;P[s]=panel(s,pp(t-a+LEAD,*rest[s]),0,1.05);P[1-s]=panel(1-s,S.get('idle',[rest[0][0],rest[1][0]])[1-s],1)
    elif t<b:act=s;P[s]=panel(s,pp(t-a,x,y),0,1.05);P[1-s]=panel(1-s,S.get('idle',[rest[0][0],rest[1][0]])[1-s],1)
    else:act=s;P[s]=panel(s,pp(t-b,*S.get('hold',rest)[s]),0,1.05);P[1-s]=panel(1-s,S.get('idle',[rest[0][0],rest[1][0]])[1-s],1)
    f=np.hstack(P);cv2.rectangle(f,(HW-5,0),(HW+4,H),(255,255,255),-1)
    for q in(0,1):
        l=LB[q,int(q==act)];put(f,l,HW/2+q*HW-250,LY+110-l.shape[0])
    if a-.02<=t:put(f,CP[k],0,1500-CP[k].shape[0])
    if S.get('rough'):put(f,TAG,0,140)
    return f
APH={k:[phone(p) for p in v['shots']] for k,v in APP.items()};AHD={k:head(v['title']) for k,v in APP.items()}
BGC=(18,16,14) if OV else (226,240,248)
def heady(L):
    f=D._font('text' if OV else 'display',76);im=Image.new('RGBA',(W,230));d=ImageDraw.Draw(im)
    for i,l in enumerate(L):d.text((W/2,60+i*92),l,font=f,fill=((255,107,26,255) if i else (255,255,255,255)) if OV else ((38,110,64,255) if i else (42,32,24,255)),anchor='mm')
    return rgba(im)
AHD={k:heady(v['title']) for k,v in APP.items()}
def appshot(t,t0,t1,k):
    v=APP[k];P=APH[k];u=t-t0;f=np.full((H,W,3),BGC,np.uint8);tp=v.get('tap');at=.55
    n=(1 if u>=at else 0) if tp and len(P)>1 else min(len(P)-1,int(u/((t1-t0)/len(P))))
    p=P[n];z=1.0+.035*min(1,u/(t1-t0));q=p if z<1.002 else cv2.resize(p,None,fx=z,fy=z,interpolation=cv2.INTER_LINEAR);X,Y=(W-q.shape[1])/2,430-(z-1)*300
    e=1-(1-min(1,u/.16))**3;Y+=60*(1-e);put(f,q,X,Y)
    if not OV:B,top=16,60
    def pt(x,y):return (X+(x*p.shape[1])*z,Y+(y*p.shape[0])*z) if OV else (X+(B+x*700)*z,Y+(B+top+y*(p.shape[0]-top-2*B))*z)
    if tp and abs(u-at)<.28:
        cx,cy=pt(*tp);o=f.copy();cv2.circle(o,(int(cx),int(cy)),int(46-10*(u>at)),(60,60,60),-1,cv2.LINE_AA);f=cv2.addWeighted(o,.4,f,.6,0);cv2.circle(f,(int(cx),int(cy)),46,(255,255,255),4,cv2.LINE_AA)
    rg=v.get('ring')
    if rg and u>.3:
        a,b=pt(rg[0],rg[1]),pt(rg[2],rg[3]);im=Image.new('RGBA',(W,H));ImageDraw.Draw(im).rounded_rectangle((*a,*b),24,outline=(255,107,26,255) if OV else (200,146,46,255),width=8);put(f,rgba(im),0,0,min(1,(u-.3)/.15))
    put(f,AHD[k],0,170);return f
def frame(t):
    for c in cuts:
        if c[0]<=t<c[1]:return appshot(t,*c)
    if t>=END+AL:return OC if OV else cv2.cvtColor(np.array(D.end_card(t-END-AL).convert('RGB')),cv2.COLOR_RGB2BGR)
    if t<END:return scene(t)
    u=1-(1-min(1,(t-END)/.35))**3;f=cv2.resize(cv2.GaussianBlur(cv2.resize(scene(END-.02),(270,480)),(0,0),8),(W,H));f=cv2.convertScaleAbs(f,alpha=1-.68*u);n=min(len(PH)-1,int((t-END)/(AL/len(PH))))
    put(f,PH[n],(W-PH[n].shape[1])/2,1920+(460-1920)*u);put(f,HD[min(n,len(HD)-1)],0,190,u);return f
print('conversation',round(END,1),'total',round(TOT,1))
if '--stills' in sys.argv:
    ts=sorted([q for e in ev for q in((e[0]+e[1])/2,)]+[c[1]-.15 for c in cuts]+[c[0]+.5 for c in cuts])+[END+.6,END+AL-.2,TOT-.3];r=[cv2.resize(frame(x),(270,480),interpolation=cv2.INTER_AREA) for x in ts]
    while len(r)%8:r.append(r[-1]*0)
    cv2.imwrite(OUT,np.vstack([np.hstack(r[i:i+8]) for i in range(0,len(r),8)]));sys.exit()
v=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p',T+'/v.mp4'],stdin=subprocess.PIPE)
for i in range(round(TOT*FPS)):v.stdin.write(frame(i/FPS).tobytes())
v.stdin.close();v.wait()
subprocess.run(['ffmpeg','-v','error','-y','-i',T+'/v.mp4','-i',T+'/v.wav','-stream_loop','-1','-i','/tmp/hslists/m657.mp3','-filter_complex',f'[1:a]aresample=44100,loudnorm=I=-15:TP=-1.5,aresample=44100,apad[a];[2:a]volume=0.06,afade=t=out:st={TOT-.7:.2f}:d=0.7[m];[a][m]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[o]','-map','0:v','-map','[o]','-c:v','copy','-c:a','aac','-b:a','160k','-t',f'{TOT:.2f}','-movflags','+faststart',OUT],check=True);print(OUT)
