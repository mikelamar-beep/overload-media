#!/usr/bin/env python3
"""Whiteboard explainer (Mike, Dec 31, 2026): one idea drawn on a board while a voice explains it, then the real app.
  python3 board.py OUT.mp4 [--stills]   needs /tmp/hslists/env (lists/setup.sh) and screens.py output in $WB_SCREENS"""
import sys,os,json,re,math,subprocess,difflib
import numpy as np,cv2,soundfile as sf
from PIL import Image,ImageDraw,ImageFont,ImageFilter
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE+'/../lists');import design as D
W,H,FPS,SR=1080,1920,30,24000;OUT=sys.argv[1];K=os.environ.get('KOKORO','/tmp/k');SC=os.environ.get('WB_SCREENS','/tmp/c');T='/tmp/wb';os.makedirs(T,exist_ok=True)
LINES=[('hook','Why does Adventist dating feel impossible?',.1),('a','This circle keeps the Sabbath.',.12),('b','This one wants marriage.',.12),
 ('c','And this one lives near you.',.15),('spot','Your person is this tiny spot.',.35),('grow',"So don't lower your standards. Stretch this circle.",.35),
 ('app','On Haystack, set it to anywhere.',.35),('close',"Is distance really a dealbreaker when it's your forever?",.55)]
def voice():
    if os.path.exists(T+'/v.json'):return json.load(open(T+'/v.json'))
    from kokoro_onnx import Kokoro;from faster_whisper import WhisperModel
    k=Kokoro(f'{K}/kokoro-v1.0.onnx',f'{K}/voices-v1.0.bin');wh=WhisperModel('base.en',compute_type='int8');n=lambda w:re.sub(r"[^a-z0-9']",'',w.lower());t=0;P=[];R=[]
    for id_,say,gap in LINES:
        a,_=k.create(say,voice='af_heart',speed=1.1);i=np.flatnonzero(np.abs(a)>.012);a=a[max(0,i[0]-240):i[-1]+1400].astype(np.float32);a[-600:]*=np.linspace(1,0,600);d=len(a)/SR
        b=np.interp(np.arange(0,len(a),1.5),np.arange(len(a)),a).astype(np.float32);g=[(n(w.word),w.start,w.end) for s in wh.transcribe(b,word_timestamps=True,initial_prompt='Haystack. Sabbath. Adventist.')[0] for w in s.words]
        want=say.split();tt=[None]*len(want)
        for m in difflib.SequenceMatcher(None,[x[0] for x in g],[n(w) for w in want]).get_matching_blocks():
            for j in range(m.size):tt[m.b+j]=g[m.a+j][1:]
        for j in range(len(want)):
            if tt[j] is None:p=tt[j-1][1] if j else 0;tt[j]=(p,min(d,p+.3))
        print(f"{d:.2f}s {say} | heard: {' '.join(x[0] for x in g)}");R.append(dict(id=id_,t0=t,t1=t+d+gap,words=[[w,t+float(x),t+float(y)] for w,(x,y) in zip(want,tt)]));P+=[a,np.zeros(int(gap*SR),np.float32)];t+=len(a)/SR+int(gap*SR)/SR
    sf.write(T+'/v.wav',np.concatenate(P+[np.zeros(int(1.3*SR),np.float32)]),SR);json.dump(R,open(T+'/v.json','w'));return R
V=voice();L={x['id']:x for x in V};VO=V[-1]['t1'];TOT=VO+1.2
at=lambda i,w:next(a for x,a,b in L[i]['words'] if x.lower().startswith(w))
# ---- the board: off-white, soft window light, faint smudges
rng=np.random.default_rng(4);yy,xx=np.mgrid[0:H,0:W].astype(np.float32);b=238+9*np.exp(-(((xx-250)/520)**2+((yy-430)/700)**2))-10*(yy/H)-6*(xx/W)
sm=cv2.GaussianBlur(rng.normal(0,1,(H//8,W//8)).astype(np.float32),(0,0),9);sm=cv2.resize(sm/np.abs(sm).max(),(W,H),interpolation=cv2.INTER_CUBIC);b-=np.clip(sm,0,1)*4
for _ in range(7):   # old eraser swipes
    q=np.zeros((H,W),np.float32);x,y=rng.integers(80,1000),rng.integers(500,1600);cv2.line(q,(int(x),int(y)),(int(x+rng.integers(-320,320)),int(y+rng.integers(-90,90))),1,46);b-=cv2.GaussianBlur(q,(0,0),16)*2.2
b+=rng.normal(0,.8,(H,W));BOARD=np.stack([b-3,b-1,b],2).clip(0,255).astype(np.float32)   # BGR, slightly warm
INK=dict(black=(40,34,34),navy=(118,62,28),green=(74,122,52),red=(52,60,205),gold=(40,160,240))
MK=lambda s:ImageFont.truetype(HERE+'/fonts/permanent-marker.ttf',s)
def rough(cx,cy,r,a0,seed,over=.16,n=240):
    q=np.random.default_rng(seed);p1,p2=q.uniform(0,6,2);th=a0+np.linspace(0,2*np.pi*(1+over/6.28*2),n);u=np.linspace(0,1,n)
    rr=r*(1+.012*np.sin(2*th+p1)+.008*np.sin(3*th+p2)+.022*(u-.5));return np.stack([cx+rr*np.cos(th),cy+rr*np.sin(th)*.985],1)
class Ink:   # alpha layer
    def __init__(s,c):s.a=np.zeros((H,W),np.float32);s.c=np.float32(INK[c])
    def on(s,f):k=np.clip(s.a,0,1)[...,None]*.93;f[:]=f*(1-k)+s.c*k
def stroke(a,pts,u,w):
    n=max(2,int(len(pts)*min(1,u)));m=np.zeros((H,W),np.uint8);cv2.polylines(m,[np.round(pts[:n]*8).astype(np.int32)],False,255,w,cv2.LINE_AA,3);np.maximum(a,m/255.,out=a);return pts[n-1]
def label(txt,size,cx,cy,col,rot=0):
    f=MK(size);im=Image.new('L',(W,H));ImageDraw.Draw(im).multiline_text((cx,cy),txt,font=f,fill=255,anchor='mm',align='center',spacing=2)
    if rot:im=im.rotate(rot,center=(cx,cy),resample=Image.BICUBIC)
    A=np.array(im)/255.;ys,xs=np.nonzero(A>.3);return dict(A=A,c=np.float32(INK[col]),x0=xs.min(),x1=xs.max(),y0=ys.min(),y1=ys.max(),lines=txt.count('\n')+1)
def write(f,l,u):   # reveal left to right, line by line; returns the pen tip
    if u<=0:return None
    k=min(1,u)*l['lines'];i=min(l['lines']-1,int(k));fr=k-i;h=(l['y1']-l['y0']+1)/l['lines'];x=l['x0']+(l['x1']-l['x0']+8)*fr;ya=l['y0']+h*i;m=np.zeros((H,W),np.float32);m[:int(ya)]=1;m[int(ya):int(ya+h)+1,:int(x)]=1
    if u>=1:m[:]=1
    a=(l['A']*m)[...,None]*.94;f[:]=f*(1-a)+l['c']*a;return None if u>=1 else np.array([x,ya+h*(.5+.32*math.sin(fr*38))])
A_,B_,C0,C1=(395,770,262),(685,770,262),(540,1175,196),(540,1130,470)
PA,PB,PC=rough(*A_,-2.2,1),rough(*B_,-.9,2),rough(*C0,-1.8,3)
hook1,hook2=label('WHY ADVENTIST DATING',68,520,215,'black',1),label('FEELS IMPOSSIBLE',86,520,320,'red',1)
la,lb,lc=label('KEEPS THE\nSABBATH',42,278,755,'navy',3),label('WANTS\nMARRIAGE',42,802,755,'green',-3),label('LIVES\nNEAR YOU',50,540,1215,'red',2)
you=label('YOUR PERSON',46,222,1092,'black',4)
def inter(r):   # the shared region of all three circles
    m=np.ones((H,W),bool)
    for (x,y,q) in(A_,B_,r):m&=((xx-x)**2+((yy-y)/.985)**2)<(q-5)**2
    return cv2.GaussianBlur(m.astype(np.float32),(0,0),1.2)
hatch=.55+.45*(np.sin((xx+yy)/6.5)>-.25)
def pen(f,p,col):
    if p is None:return
    s=Image.new('RGBA',(300,560));d=ImageDraw.Draw(s);c=tuple(int(v) for v in INK[col][::-1])   # tip at (150,20), body down
    d.polygon([(141,46),(159,46),(154,20),(146,20)],fill=c+(255,));d.polygon([(124,92),(176,92),(162,44),(138,44)],fill=(228,228,230,255));d.rounded_rectangle((118,88,182,470),14,fill=(246,246,247,255));d.rectangle((118,150,182,330),fill=c+(255,));d.rounded_rectangle((116,455,184,540),16,fill=c+(255,))
    d.rectangle((126,92,134,470),fill=(255,255,255,120));d.rectangle((166,92,182,470),fill=(0,0,0,38));s=s.rotate(33,center=(150,20),resample=Image.BICUBIC,expand=False)
    base=Image.new('RGBA',(760,760));s2=Image.new('RGBA',(300,560));P=np.array(PENC.setdefault(col,mkpen(col)));h,w=P.shape[:2]
    def lay(img,x,y,k):
        x0,y0=int(x),int(y);xa,ya=max(0,x0),max(0,y0);xb,yb=min(W,x0+w),min(H,y0+h)
        if xa>=xb or ya>=yb:return
        q=img[ya-y0:yb-y0,xa-x0:xb-x0];al=q[...,3:]*k;f[ya:yb,xa:xb]=f[ya:yb,xa:xb]*(1-al)+q[...,:3]*al
    sh=P.copy();sh[...,:3]=60;sh[...,3]=cv2.GaussianBlur(sh[...,3],(0,0),9);lay(sh,p[0]-PT[0]+16,p[1]-PT[1]+22,.38);lay(P,p[0]-PT[0],p[1]-PT[1],1)
PENC={};PT=(60,60)
def mkpen(col):
    S=3;im=Image.new('RGBA',(620*S,620*S));d=ImageDraw.Draw(im);c=tuple(int(v) for v in INK[col][::-1]);q=lambda *v:[x*S for x in v];X=310;Y=310
    d.polygon([(S*(X-9),S*(Y+28)),(S*(X+9),S*(Y+28)),(S*(X+4),S*Y),(S*(X-4),S*Y)],fill=c+(255,));d.polygon([(S*(X-26),S*(Y+74)),(S*(X+26),S*(Y+74)),(S*(X+13),S*(Y+26)),(S*(X-13),S*(Y+26))],fill=(222,222,226,255))
    d.rounded_rectangle(q(X-31,Y+70,X+31,Y+300),14*S,fill=(247,247,248,255));d.rectangle(q(X-31,Y+120,X+31,Y+230),fill=c+(255,));a=np.array(im).astype(np.float32)
    g=np.clip(1-np.abs((np.arange(620*S)/S-(X-9))/40)**2*.42,.45,1)[None,:,None];a[...,:3]*=g;im=Image.fromarray(a.astype(np.uint8)).rotate(38,center=(X*S,Y*S),resample=Image.BICUBIC).resize((620,620),Image.LANCZOS)
    a=np.array(im).astype(np.float32)[250:,250:];a=a[...,[2,1,0,3]];a[...,3]/=255;return a
# ---- phone with the real app
def phone(n):
    s=Image.open(f'{SC}/{n}.png').convert('RGB');pw=640;s=s.resize((pw,round(s.height*pw/s.width)),Image.LANCZOS);top=58;ph=s.height+top;scr=Image.new('RGB',(pw,ph),(252,247,238));scr.paste(s,(0,top));d=ImageDraw.Draw(scr);d.text((74,40),'9:41',font=D._font('small',27),fill=(40,32,26),anchor='mm');d.rounded_rectangle((pw//2-88,16,pw//2+88,58),21,fill=(12,12,14))
    B=15;p=Image.new('RGBA',(pw+2*B,ph+2*B));ImageDraw.Draw(p).rounded_rectangle((0,0,pw+2*B-1,ph+2*B-1),92,fill=(22,22,25,255));m=Image.new('L',(pw,ph));ImageDraw.Draw(m).rounded_rectangle((0,0,pw-1,ph-1),78,fill=255);p.paste(scr,(B,B),m);a=np.array(p).astype(np.float32)[...,[2,1,0,3]];a[...,3]/=255;return a,B,top,pw/360
PH={n:phone(n) for n in('state','anywhere')};ANY=json.load(open(SC+'/any.json'))
def lay(f,p,cx,y,k=1):
    h,w=p.shape[:2];x0,y0=int(cx-w/2),int(y);yb=min(H,y0+h)
    if y0>=H:return
    q=p[:yb-y0];sh=np.zeros((H,W),np.float32);cv2.rectangle(sh,(x0+20,y0+30),(x0+w-20,yb),1,-1);sh=cv2.GaussianBlur(sh,(0,0),28)[...,None]*.35;f*=1-sh;al=q[...,3:]*k;f[y0:yb,x0:x0+w]=f[y0:yb,x0:x0+w]*(1-al)+q[...,:3]*al
ease=lambda u:1-(1-min(1,max(0,u)))**3
CAPS=[]
for l in V:
    c=[]
    for w in l['words']:
        c.append(w)
        if len(c)==4 or w[0][-1] in '.?!,':CAPS.append(c);c=[]
    if c:CAPS.append(c)
def cap(f,t):
    for i,c in enumerate(CAPS):
        z=CAPS[i+1][0][1] if i+1<len(CAPS) else VO
        if c[0][1]-.03<=t<z-.03 and c[0][0]!='Why':
            a=max([0]+[j for j,w in enumerate(c) if t>=w[1]-.03]);ws=[w[0].rstrip('.,').replace('anywhere','Anywhere') for w in c];F=D._font('text',62);g=16;wd=[F.getlength(x) for x in ws];tw=sum(wd)+g*(len(ws)-1);im=Image.new('RGBA',(W,120));d=ImageDraw.Draw(im);x=W/2-tw/2-20*0;d.rounded_rectangle((x-34,8,x+tw+34,112),30,fill=(24,28,42,238))
            for j,s in enumerate(ws):d.text((x,60),s,font=F,fill=((242,184,75,255) if j==a else (255,255,255,255)),anchor='lm');x+=wd[j]+g
            q=np.array(im).astype(np.float32)[...,[2,1,0,3]];al=q[...,3:]/255;y=1432;f[y:y+120]=f[y:y+120]*(1-al)+q[...,:3]*al
ta,tb,tc=L['a']['t0'],L['b']['t0'],L['c']['t0'];ts=at('spot','tiny')-.05;tg=at('grow','stretch');tap=L['app']['t0'];tz=at('app','anywhere')
def frame(t):
    if t>=VO:return cv2.cvtColor(np.array(D.end_card(t-VO).convert('RGB')),cv2.COLOR_RGB2BGR)
    f=BOARD.copy();P=None;col='black'
    g=ease((t-tg)/1.15);c=tuple(a+(b-a)*g for a,b in zip(C0,C1))
    if t>=ts-.02:
        r=inter(c);u=1 if g>0 else min(1,(t-ts)/.3);k=(r*hatch*u*.85)[...,None];f[:]=f*(1-k)+np.float32(INK['gold'])*k
    write(f,hook1,1);write(f,hook2,1)   # the whole hook is on the board from frame 0
    u=Ink('red')
    if t<ta-.25:   # underline under the hook, already moving on frame 0
        q=np.stack([np.linspace(170,870,120),388+7*np.sin(np.linspace(0,7,120))],1);P=stroke(u.a,q,.12+t/(ta-.45),9);col='red'
        if .12+t/(ta-.45)>1:P=None
    else:q=np.stack([np.linspace(170,870,120),388+7*np.sin(np.linspace(0,7,120))],1);stroke(u.a,q,1,9)
    u.on(f)
    for t0,pts,lb_,cn,dr,wr in((ta,PA,la,'navy',.75,.85),(tb,PB,lb,'green',.7,.75),(tc,PC,lc,'red',.7,.7)):
        s=t-t0+.12
        if s<=0:continue
        i=Ink(cn);q=pts
        if cn=='red' and g>0:q=np.stack([(pts[:,0]-C0[0])*c[2]/C0[2]+c[0],(pts[:,1]-C0[1])*c[2]/C0[2]+c[1]],1)
        p=stroke(i.a,q,s/dr,11);i.on(f)
        if s<dr:P,col=p,cn
        p=write(f,lb_,(s-dr)/wr)
        if p is not None:P,col=p,cn
    if ts-.02<=t<tg:   # arrow + label to the tiny spot
        s=t-ts;i=Ink('black');q=np.stack([np.linspace(330,505,40),1035-65*np.sin(np.linspace(0,1.57,40))+0],1);p=stroke(i.a,q,s/.28,9)
        if s>.28:stroke(i.a,np.float64([[470,945],[507,970],[474,998]]),1,9)
        i.on(f);p2=write(f,you,(s-.25)/.5);P,col=(p if s<.28 else p2),'black'
    if g>0 and g<1:P,col=np.array([c[0]+c[2]*.72,c[1]-c[2]*.70]),'red'
    pen(f,P,col)
    if t>=tap-.1:
        u=ease((t-tap+.1)/.4);f=f*(1-.35*u);n='anywhere' if t>=tz else 'state';p,B,top,z=PH[n];y0=1920+(400-1920)*u;lay(f,p,540,y0)
        if abs(t-tz)<.24:
            x=int(540-p.shape[1]/2+B+ANY[0]*z+60);y=int(y0+B+top+ANY[1]*z);o=f.copy();cv2.circle(o,(x,y),int(44-14*math.cos(min(1.5,abs(t-tz)*7))),(70,60,55),-1,cv2.LINE_AA);k=.42*min(1,(.24-abs(t-tz))/.08);f=f*(1-k)+o*k
        write(f,hook1,1) if False else None
    f=f.clip(0,255).astype(np.uint8)
    if t<tap+.3:   # slight hand-held drift
        z=1.02+.012*t/VO;M=np.float32([[z,0,W/2*(1-z)+3*math.sin(t*1.1)],[0,z,H/2*(1-z)+3*math.sin(t*.8+1)]]);f=cv2.warpAffine(f,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    f=f.astype(np.float32);cap(f,t);return f.clip(0,255).astype(np.uint8)
if '--stills' in sys.argv:
    S=[0,1.2,ta+.4,tb+.9,tc+1.2,ts+.6,tg+.4,tg+1.3,tap+.5,tz+.3,VO-.3,VO+.5];r=[cv2.resize(frame(x),(450,800),interpolation=cv2.INTER_AREA) for x in S];cv2.imwrite(OUT,np.vstack([np.hstack(r[i:i+4]) for i in(0,4,8)]));sys.exit()
v=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p',T+'/v.mp4'],stdin=subprocess.PIPE)
for i in range(round(TOT*FPS)):v.stdin.write(frame(i/FPS).tobytes())
v.stdin.close();v.wait()
subprocess.run(['ffmpeg','-v','error','-y','-i',T+'/v.mp4','-i',T+'/v.wav','-stream_loop','-1','-i','/tmp/hslists/m657.mp3','-filter_complex',f'[1:a]aresample=44100,loudnorm=I=-15:TP=-1.5,aresample=44100,apad[v];[2:a]volume=0.10,afade=t=out:st={TOT-.7:.2f}:d=0.7[m];[v][m]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[a]','-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','192k','-t',f'{TOT:.2f}','-movflags','+faststart',OUT],check=True);print(OUT,f'{TOT:.1f}s')
