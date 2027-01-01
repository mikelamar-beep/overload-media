#!/usr/bin/env python3
"""Clone video: BAD ADVICE / GOOD ADVICE labels, a red X on the bad line, captions, the real app on a phone, logo card.
  python3 clone.py CLIP.mp4 SPEC.json OUT.mp4 [--stills]
Optional: "labels":["LEFT","RIGHT"] (use \\n for two lines), "brand":"overload" (orange, Overload card, ready-made phone picture), "x_word" can be left out (no red X).
SPEC: {"lines":[["bad","..."],["good","..."]],"x_word":"friday","app_say":"...","app":"chat.png"}"""
import sys,os,json,re,math,subprocess,difflib
import numpy as np,cv2,soundfile as sf
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE+'/../lists');import design as D
CLIP,S,OUT=sys.argv[1],json.load(open(sys.argv[2])),sys.argv[3];W,H,FPS,SR=1080,1920,30,44100;K=os.environ.get('KOKORO','/tmp/k');T='/tmp/cl';os.makedirs(T,exist_ok=True)
from faster_whisper import WhisperModel
n=lambda w:re.sub(r"[^a-z0-9']",'',w.lower())
aud=lambda p,r:np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-f','f32le','-ac','1','-ar',str(r),'-'],capture_output=True,check=True).stdout,np.float32)
wh=WhisperModel('small.en',compute_type='int8');said=[(n(w.word),w.start,w.end) for s in wh.transcribe(aud(CLIP,16000),word_timestamps=True)[0] for w in s.words];print('HEARD:',' '.join(x[0] for x in said))
want=[(who,w) for who,l in S['lines'] for w in l.split()];tt=[None]*len(want)
for m in difflib.SequenceMatcher(None,[x[0] for x in said],[n(w) for _,w in want]).get_matching_blocks():
    for j in range(m.size):tt[m.b+j]=said[m.a+j][1:]
print('NOT HEARD:',[want[i][1] for i in range(len(want)) if tt[i] is None])
for j in range(len(want)):
    if tt[j] is None:
        p=tt[j-1][1] if j else 0;q=next((x[0] for x in tt[j+1:] if x),p+.4);tt[j]=(p,min(q,p+.35))
WD=[(who,w,float(a),float(b)) for (who,w),(a,b) in zip(want,tt)]
cap=cv2.VideoCapture(CLIP);cf=cap.get(5);F=[]
while 1:
    ok,f=cap.read()
    if not ok:break
    F.append(f)
D0=len(F)/cf;end=min(D0,WD[-1][3]+.45)
# ---- app voice
from kokoro_onnx import Kokoro
a,_=Kokoro(f'{K}/kokoro-v1.0.onnx',f'{K}/voices-v1.0.bin').create(S['app_say'],voice='am_michael',speed=1.1);i=np.flatnonzero(np.abs(a)>.012);a=a[max(0,i[0]-240):i[-1]+1400];AL=len(a)/24000+.35;CARD=1.2;TOT=end+AL+CARD
sf.write(T+'/app.wav',a,24000);OV=S.get('brand')=='overload';tx=next(x[2] for x in WD if n(x[1])==S['x_word']) if S.get('x_word') else 1e9
def rr(d,box,r,c):d.rounded_rectangle(box,r,fill=c)
def lab(t,c,icon):
    f=D._font('text',46);im=Image.new('RGBA',(470,96));d=ImageDraw.Draw(im);tw=f.getlength(t);w=tw+110;x=235-w/2;rr(d,(x,4,x+w,92),44,c)
    cx,cy=x+46,48
    if icon=='x':[d.line(q,fill='white',width=11) for q in((cx-15,cy-15,cx+15,cy+15),(cx+15,cy-15,cx-15,cy+15))]
    else:d.line((cx-18,cy+1,cx-5,cy+15,cx+19,cy-15),fill='white',width=11,joint='curve')
    d.text((x+78,48),t,font=f,fill='white',anchor='lm');return np.array(im).astype(np.float32)[...,[2,1,0,3]]
def lab2(t,c):
    L=t.split('\n');z=46 if max(map(len,L))<13 else 40;f=D._font('text',z);h=34+len(L)*(z+8);w=max(f.getlength(x) for x in L)+60;im=Image.new('RGBA',(470,h));d=ImageDraw.Draw(im);rr(d,(235-w/2,0,235+w/2,h-1),32,c)
    for k,x in enumerate(L):d.text((235,17+(k+.5)*(z+8)),x,font=f,fill='white',anchor='mm')
    return np.array(im).astype(np.float32)[...,[2,1,0,3]]
BAD,GOOD=(lab2(S['labels'][0],(206,40,40,255)),lab2(S['labels'][1],(38,132,72,255))) if S.get('labels') else (lab('BAD ADVICE',(206,40,40,255),'x'),lab('GOOD ADVICE',(38,132,72,255),'v'))
def put(f,a,x,y,k=1):
    x,y=int(x),int(y);h,w=a.shape[:2];x0,y0,x1,y1=max(0,x),max(0,y),min(W,x+w),min(H,y+h)
    if x0>=x1 or y0>=y1:return
    q=a[y0-y:y1-y,x0-x:x1-x];al=q[...,3:]/255*k;f[y0:y1,x0:x1]=(f[y0:y1,x0:x1]*(1-al)+q[...,:3]*al).astype(np.uint8)
def cross(s):
    im=Image.new('RGBA',(s,s));d=ImageDraw.Draw(im);m=s*.14
    for w,c in((int(s*.22),(255,255,255,255)),(int(s*.155),(214,32,32,255))):
        for q in((m,m,s-m,s-m),(s-m,m,m,s-m)):d.line(q,fill=c,width=w)
    return np.array(im).astype(np.float32)[...,[2,1,0,3]]
CH=[];c=[]
for i,w in enumerate(WD):
    c.append(w)
    L=' '.join(x[1] for x in c)
    if len(c)>=6 or len(L)>21 or (len(c)>=4 and w[1][-1]==',') or w[1][-1] in '.?!' or i+1==len(WD) or WD[i+1][0]!=w[0]:CH.append(c);c=[]
def caps(f,t):
    for i,c in enumerate(CH):
        z=CH[i+1][0][2] if i+1<len(CH) else end
        if c[0][2]-.04<=t<z-.03:
            j=max([0]+[q for q,w in enumerate(c) if t>=w[2]-.03]);ws=[w[1].rstrip('.,') for w in c];ft=D._font('text',68);g=18;wd=[ft.getlength(x) for x in ws];tw=sum(wd)+g*(len(ws)-1);im=Image.new('RGBA',(W,130));d=ImageDraw.Draw(im);x=W/2-tw/2;rr(d,(x-36,6,x+tw+36,124),32,(150,26,26,240) if c[0][0]=='bad' else (22,92,52,240))
            for q,s in enumerate(ws):d.text((x,65),s,font=ft,fill=(255,214,110,255) if q==j else (255,255,255,255),anchor='lm');x+=wd[q]+g
            put(f,np.array(im).astype(np.float32)[...,[2,1,0,3]],0,1400)
def phone():
    if OV:p=Image.open(S['app']).convert('RGBA');return np.array(p.resize((700,round(p.height*700/p.width)),Image.LANCZOS)).astype(np.float32)[...,[2,1,0,3]]
    s=Image.open(S['app']).convert('RGB');pw=700;s=s.resize((pw,round(s.height*pw/s.width)),Image.LANCZOS);B=16;p=Image.new('RGBA',(pw+2*B,s.height+60+2*B));rr(ImageDraw.Draw(p),(0,0,p.width-1,p.height-1),96,(22,22,25,255));q=Image.new('RGB',(pw,s.height+60),(252,247,238));q.paste(s,(0,60));d=ImageDraw.Draw(q);d.text((78,42),'9:41',font=D._font('small',29),fill=(40,32,26),anchor='mm');rr(d,(pw//2-92,16,pw//2+92,60),22,(12,12,14));m=Image.new('L',q.size);rr(ImageDraw.Draw(m),(0,0,pw-1,q.height-1),82,255);p.paste(q,(B,B),m);return np.array(p).astype(np.float32)[...,[2,1,0,3]]
PH=phone();LX,RX=S.get('heads',[290,790]);LY=S.get('label_y',430)
hd=[]
def head(t):
    f=D._font('text' if OV else 'display',72)
    im=Image.new('RGBA',(W,230));d=ImageDraw.Draw(im)
    for i,l in enumerate(S['app_title']):d.text((W/2,60+i*88),l,font=f,fill=(251,246,236,255),anchor='mm')
    return np.array(im).astype(np.float32)[...,[2,1,0,3]]
HD=head(0)
if OV:
    sys.path.insert(0,HERE+'/../../tools');import app_endcard;OC=cv2.imread(app_endcard.card(T+'/card.png'))
def frame(t):
    if t>=end+AL and OV:return OC
    if t>=end+AL:return cv2.cvtColor(np.array(D.end_card(t-end-AL).convert('RGB')),cv2.COLOR_RGB2BGR)
    f=cv2.resize(F[min(len(F)-1,int(min(t,end-.02)*cf))],(W,H),interpolation=cv2.INTER_LANCZOS4)
    if t<end:
        put(f,BAD,LX-235,LY+96-BAD.shape[0]);put(f,GOOD,RX-235,LY+96-GOOD.shape[0])
        s=t-tx-.45
        if 0<=s<1.5:
            z=1+.9*max(0,1-s/.14);q=int(330*z);put(f,cross(q),LX-q/2,S.get('x_y',820)-q/2,min(1,(1.5-s)/.2))
        caps(f,t);return f
    u=1-(1-min(1,(t-end)/.35))**3;b=cv2.resize(cv2.GaussianBlur(cv2.resize(f,(270,480)),(0,0),6),(W,H));f=cv2.convertScaleAbs(b,alpha=1-.62*u);put(f,PH,(W-PH.shape[1])/2,1920+(460-1920)*u);put(f,HD,0,190,u);return f
if '--stills' in sys.argv:
    ts=list(np.linspace(0,end-.1,8))+[min(tx+.7,end-.3),end+.5,end+AL-.2,TOT-.3];r=[cv2.resize(frame(x),(450,800),interpolation=cv2.INTER_AREA) for x in ts];cv2.imwrite(OUT,np.vstack([np.hstack(r[i:i+4]) for i in(0,4,8)]));print('total',round(TOT,1));sys.exit()
v=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p',T+'/v.mp4'],stdin=subprocess.PIPE)
for i in range(round(TOT*FPS)):v.stdin.write(frame(i/FPS).tobytes())
v.stdin.close();v.wait()
subprocess.run(['ffmpeg','-v','error','-y','-i',T+'/v.mp4','-i',CLIP,'-i',T+'/app.wav','-stream_loop','-1','-i','/tmp/hslists/m657.mp3','-filter_complex',f'[1:a]atrim=0:{end:.2f},aresample=44100,loudnorm=I=-15:TP=-1.5,aresample=44100,apad[a];[2:a]aresample=44100,volume=1.3,adelay={int(end*1000+150)}:all=1,apad[b];[3:a]volume=0.07,afade=t=out:st={TOT-.7:.2f}:d=0.7[m];[a][b][m]amix=inputs=3:duration=longest:normalize=0,alimiter=limit=0.95[o]','-map','0:v','-map','[o]','-c:v','copy','-c:a','aac','-b:a','192k','-t',f'{TOT:.2f}','-movflags','+faststart',OUT],check=True);print(OUT,f'{TOT:.1f}s')
