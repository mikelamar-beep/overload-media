#!/usr/bin/env python3
"""Finished two-sided video from real Flow clips (their own voices, both people in every clip).
  python3 duo_final.py SPEC.json OUT.mp4 [--stills]      run from this folder
SPEC shots: {"clip","in","out","who":0 left|1 right|2 both,"app":name,"app_at":clip second the phone starts to grow,"hold":[clip,in,out]}"""
import sys,os,json,subprocess
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE+'/../lists',HERE+'/../../tools'];import design as D
S=json.load(open(sys.argv[1]));OUT=sys.argv[2];W,H,FPS,SR=1080,1920,30,44100;HW=W//2;T='/tmp/duo';os.makedirs(T,exist_ok=True);OV=S['brand']=='overload'
AN="/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
sm=lambda x:0. if x<=0 else 1. if x>=1 else x*x*(3-2*x)
eo=lambda x:1-(1-min(1,max(0,x)))**3
mix=lambda a,b,w:tuple(p+(q-p)*w for p,q in zip(a,b))
rgba=lambda im:np.array(im).astype(np.float32)[...,[2,1,0,3]]
# ---- clips, sound, words
CL={}
from faster_whisper import WhisperModel
wh=WhisperModel('small.en',compute_type='int8')
for k,p in S['clips'].items():
    c=cv2.VideoCapture(p);cf=c.get(5);F=[]
    while 1:
        ok,f=c.read()
        if not ok:break
        F.append(f)
    raw=lambda r,n:np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-af','highpass=f=70,loudnorm=I=-15:TP=-1.5:LRA=11,aresample='+str(r),'-f','f32le','-ac',str(n),'-ar',str(r),'-'],capture_output=True,check=True).stdout,np.float32)
    CL[k]=dict(F=F,fps=cf,a=raw(SR,1),w=[(w.word.strip(),float(w.start),float(w.end)) for s in wh.transcribe(raw(16000,1),word_timestamps=True,no_speech_threshold=None,log_prob_threshold=None)[0] for w in s.words])
h0,w0=next(iter(CL.values()))['F'][0].shape[:2]
SG=[];t=0;APPS=[]          # picture segments: t0,t1,clip,in,who
au=np.zeros(int(90*SR));
def lay(x,at,g=1.0):
    i=int(at*SR);au[i:i+len(x)]+=x*g
WORDS=[];BRK=[]                                   # '|' in say = start a new caption here
for n,s in enumerate(S['shots']):
    d=s['out']-s['in'];SG.append([t,t+d,s['clip'],s['in'],s['who'],s.get('other')]);a=CL[s['clip']]['a'][int(s['in']*SR):int(s['out']*SR)].copy();f=int(.03*SR);a[:f]*=np.linspace(0,1,f);a[-f:]*=np.linspace(1,0,f);lay(a,t)
    brk=[len(x.split()) for x in s.get('say','').split('|')[:-1]];fix=s.get('say','').replace('|',' ').split();ws=[w for w in CL[s['clip']]['w'] if w[2]>s['in']+.12 and w[1]<s['out']-.05]
    if s.get('pre'):ws=[(s['pre'][0],s['pre'][1],ws[0][1])]+ws     # a first word Whisper missed
    print(n,'heard:',' '.join(w[0] for w in ws))
    ws=ws[s.get('skip',0):]                             # a gasp Whisper heard as a word
    if fix and len(fix)==len(ws):ws=[(f2,a2,b2) for f2,(_,a2,b2) in zip(fix,ws)]
    elif fix:print('   WORD COUNT DIFFERS',len(fix),len(ws))
    if s['who']<2:BRK.append({sum(brk[:i+1]) for i in range(len(brk))});WORDS.append([(w,t+max(s.get('from',0),a2)-s['in'],t+b2-s['in']) for w,a2,b2 in ws]+[s['who']])
    t0=t;t+=d
    if s.get('hold'):
        c,a2,b2=s['hold'];SG.append([t,t+b2-a2,c,a2,s['who'],s.get('hold_other')]);t+=b2-a2
    if s.get('app'):APPS.append([t0+s['app_at']-s['in'],t,s['app']])
    if n==0:HOOK=t
END=t;AL=S['end_len'];CARD=S.get('card',1.6);TOT=END+AL+CARD
# ---- sound effects, all synthesized
rng=np.random.default_rng(3);tt=lambda d:np.arange(int(d*SR))/SR
def boom(d=.7):x=tt(d);return (np.sin(2*np.pi*(48*x+38*(1-np.exp(-x*16))/16*3))*np.exp(-x*6)+.35*rng.normal(0,1,len(x))*np.exp(-x*55))*.8
def whoosh(d=.38,up=1):
    x=tt(d);n=np.convolve(rng.normal(0,1,len(x)),np.ones(10)/10,'same');n-=np.convolve(n,np.ones(160)/160,'same');return n*np.sin(np.pi*x/d)**2*.55
def click():x=tt(.05);return (np.sin(2*np.pi*1900*x)*np.exp(-x*160)+.5*np.sin(2*np.pi*900*x)*np.exp(-x*110))*.5
def pop():x=tt(.09);return np.sin(2*np.pi*(420*x+1500*x*x))*np.exp(-x*38)*.45
lay(boom(),0,.5);lay(boom(.9),S['hook'][1][1],.95);lay(whoosh(),HOOK-.28,.8);lay(boom(.5),HOOK,.55)
for a,b,k in APPS:
    lay(whoosh(),a,.7)
    for e in S['apps'][k].get('steps',[]):
        if e.get('tap'):lay(click(),a+e['at'],1.)
        else:lay(whoosh(.25),a+e['at'],.35)
lay(whoosh(),END,.7);lay(boom(.8),END+AL,.7)
# ---- picture helpers
def put(f,a,x,y,k=1):
    x,y=int(round(x)),int(round(y));h,w=a.shape[:2];x0,y0,x1,y1=max(0,x),max(0,y),min(W,x+w),min(H,y+h)
    if x0>=x1 or y0>=y1 or k<=0:return
    q=a[y0-y:y1-y,x0-x:x1-x];al=q[...,3:]/255*k;f[y0:y1,x0:x1]=(f[y0:y1,x0:x1]*(1-al)+q[...,:3]*al).astype(np.uint8)
def place(f,im,cx,cy,sc,k=1,shadow=1):
    w,h=max(2,int(im.shape[1]*sc)),max(2,int(im.shape[0]*sc));q=cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA if sc<1 else cv2.INTER_LINEAR);x,y=cx-w/2,cy-h/2
    if shadow and sc>.3:
        p=int(60*sc);sh=np.zeros((h+2*p,w+2*p,4),np.float32);sh[p:-p,p:-p,3]=q[...,3]*.55;s4=cv2.GaussianBlur(cv2.resize(sh,(sh.shape[1]//8,sh.shape[0]//8)),(0,0),max(1,3.2*sc));put(f,cv2.resize(s4,(sh.shape[1],sh.shape[0])),x-p,y-p+18*sc,k)
    put(f,q,x,y,k)
DIS=.26;DF=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM);FC={};BAD={}
def morph(A,B,w,key):
    if key not in FC:
        g=[cv2.cvtColor(x,cv2.COLOR_BGR2GRAY) for x in(A,B)];(FC.clear() if len(FC)>3 else 0);FC[key]=(DF.calc(g[0],g[1],None),DF.calc(g[1],g[0],None))
    fa,fb=FC[key];h,w_=A.shape[:2]
    if key not in BAD:      # can one face really turn into the other? If not, a clean cut beats a smeared face
        X,Y=np.meshgrid(np.arange(w_,dtype=np.float32),np.arange(h,dtype=np.float32));m=cv2.remap(B,X+fa[...,0],Y+fa[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        half=slice(0,w_//2) if key[1]==0 else slice(w_//2,w_);box=(slice(int(h*S.get('face',[.27,.52])[0]),int(h*S.get('face',[.27,.52])[1])),half)
        err=float(np.percentile(cv2.absdiff(cv2.GaussianBlur(A[box],(0,0),2),cv2.GaussianBlur(m[box],(0,0),2)).max(2),93));mv=float(np.percentile(np.hypot(fa[...,0],fa[...,1])[box],90))
        BAD[key]=err>S.get('morph_err',18) or mv>S.get('morph_move',22);print('cut',key,'error %.0f move %.0f'%(err,mv),'CLEAN CUT' if BAD[key] else 'morph')
    if BAD[key]:return B
    X,Y=np.meshgrid(np.arange(w_,dtype=np.float32),np.arange(h,dtype=np.float32))
    a=cv2.remap(A,X-fa[...,0]*w,Y-fa[...,1]*w,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE);b=cv2.remap(B,X-fb[...,0]*(1-w),Y-fb[...,1]*(1-w),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE);m=sm((w-.3)/.4);return cv2.addWeighted(b,m,a,1-m,0)
def grab(c,ts):q=CL[c];return q['F'][min(len(q['F'])-1,max(0,int(round(ts*q['fps']))))]
def side(v,q):      # "other": quiet footage for the listener, when she moves her lips in the speaker's clip
    return v[5] if v[5] and v[4]<2 and v[4]!=q else v[2:4]
def src(t,q=1):
    k=max(i for i,v in enumerate(SG) if t>=v[0]-1e-6);v=SG[k];v=[v[0],v[1],*side(v,q)];f=grab(v[2],v[3]+min(t,v[1])-v[0])
    if k and t-v[0]<DIS and not(k==1 and 0):
        o=SG[k-1];o=[o[0],o[1],*side(o,q)];
        m=morph(grab(o[2],o[3]+o[1]-o[0]-.03),grab(v[2],v[3]+DIS),sm((t-v[0])/DIS),(k,q));return f if BAD[k,q] else m
    return f
def on(q,t):
    g=lambda v:1. if v[4]==2 or v[4]==q else 0.
    k=max(i for i,v in enumerate(SG) if t>=v[0]-1e-6);cur=g(SG[k])
    if k:w=sm((t-SG[k][0])/.3);return cur*w+g(SG[k-1])*(1-w)
    return cur
def warp(f,x0,y0,cw,ch,w,h):
    M=np.float32([[w/cw,0,-x0*w/cw],[0,h/ch,-y0*h/ch]]);g=cv2.warpAffine(f,M,(w,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE);return g
def panel(f,q,t):
    c=on(q,t);z=1+.045*c;cw=w0/2/z;ch=h0/z;f=warp(f,q*w0/2+(w0/2-cw)/2,(h0-ch)*.45,cw,ch,HW,H)
    if c<.999:g=cv2.convertScaleAbs(cv2.cvtColor(cv2.cvtColor(f,cv2.COLOR_BGR2GRAY),cv2.COLOR_GRAY2BGR),alpha=.6);f=cv2.addWeighted(f,c,g,1-c,0)
    return f
COL=[(206,40,40,255),(38,132,72,255)]
def label(t,side,o):
    ic=82 if S.get('icons',OV) else 0
    f=D._font('text',54);tw=f.getlength(t);w=tw+68+ic;im=Image.new('RGBA',(500,100));d=ImageDraw.Draw(im);x=250-w/2;d.rounded_rectangle((x,0,x+w,99),32,fill=COL[side] if o else (88,88,88,255));cx,cy=x+66,50
    if not ic:pass
    elif side==0:[d.line(q,fill='white',width=13) for q in((cx-18,cy-18,cx+18,cy+18),(cx+18,cy-18,cx-18,cy+18))]
    else:d.line((cx-21,cy+1,cx-5,cy+18,cx+22,cy-18),fill='white',width=13,joint='curve')
    d.text((x+(104 if ic else 34)+tw/2,50),t,font=f,fill='white',anchor='mm');return rgba(im)
LB={(s,o):label(S['labels'][s],s,o) for s in(0,1) for o in(0,1)}
# ---- captions: a few words at a time, the spoken word lights up
CH=[]
for L,BK in zip(WORDS,BRK):
    who=L[-1];c=[]
    for i,w in enumerate(L[:-1]):
        c.append(w);nx=L[i+1] if i+1<len(L)-1 else None
        if BK:cut=i+1 in BK
        else:cut=None
        if nx is None or cut or cut is None and (w[0][-1] in '.?!' or (w[0][-1]==',' and len(c)>2) or len(c)>=4 and len(L)-1-i-1!=1 and not(nx and nx[0][-1] in '.?!')):CH.append((who,c,nx[1] if nx else w[2]+.35));c=[]
CF=D._font('text',80);CC={}
def capim(i,j):
    if (i,j) in CC:return CC[i,j]
    who,c,_=CH[i];ws=[w[0] for w in c];g=20;wd=[CF.getlength(x) for x in ws];tw=sum(wd)+g*(len(ws)-1);z=min(1,930/tw);im=Image.new('RGBA',(int(tw)+96,142));d=ImageDraw.Draw(im);d.rounded_rectangle((0,0,im.width-1,141),40,fill=(158,24,24,245) if who==0 else (20,98,54,245));x=48
    for k,s in enumerate(ws):d.text((x,71),s,font=CF,fill=(255,216,92,255) if k==j else (255,255,255,255),anchor='lm');x+=wd[k]+g
    if z<1:im=im.resize((int(im.width*z),int(im.height*z)),Image.LANCZOS)
    CC[i,j]=rgba(im);return CC[i,j]
def caps(f,t):
    for i,(who,c,z) in enumerate(CH):
        if c[0][1]-.05<=t<z-.03:
            j=max([0]+[k for k,w in enumerate(c) if t>=w[1]-.04]);place(f,capim(i,j),W/2,S.get('cap_y',1455),1+.16*(1-eo((t-c[0][1]+.05)/.13)),1,0);return
# ---- phone
def hphone(p):        # Haystack's screens are bare pages: give them a phone body
    s=Image.open(p).convert('RGB');pw=700;s=s.resize((pw,1439),Image.LANCZOS);B=16;p=Image.new('RGBA',(pw+2*B,s.height+60+2*B));ImageDraw.Draw(p).rounded_rectangle((0,0,p.width-1,p.height-1),96,fill=(22,22,25,255));q=Image.new('RGB',(pw,s.height+60),(252,247,238));q.paste(s,(0,60));d=ImageDraw.Draw(q);d.text((78,42),'9:41',font=D._font('small',29),fill=(40,32,26),anchor='mm');d.rounded_rectangle((pw//2-92,16,pw//2+92,60),22,fill=(12,12,14));m=Image.new('L',q.size);ImageDraw.Draw(m).rounded_rectangle((0,0,pw-1,q.height-1),82,fill=255);p.paste(q,(B,B),m);return rgba(p)
def phone(p):
    if not OV:return hphone(p)
    s=Image.open(p).convert('RGBA');return rgba(s.resize((700,round(s.height*700/s.width)),Image.LANCZOS))
SH={k:[phone(p) for p in v['shots']] for k,v in S['apps'].items()};PH=[phone(p) for p in S['screens']];PHH,PW=PH[0].shape[:2]
RM=Image.new('L',(PW,PHH),0);ImageDraw.Draw(RM).rounded_rectangle((20,20,PW-21,PHH-21),80,fill=255);RM=(np.array(RM).astype(np.float32)/255)[...,None]
def push(a,b,q):
    if q<=0:return a
    if q>=1:return b
    I=30 if OV else 16;w=PW-2*I;d=int(w*q);m=a.copy();m[:,I:I+w-d]=a[:,I+d:I+w];m[:,I+w-d:I+w]=b[:,I:I+d];o=a*(1-RM)+m*RM;o[...,3]=a[...,3];return o
def pill(t):f=D._font('text',46);w=f.getlength(t)+76;im=Image.new('RGBA',(W,92));d=ImageDraw.Draw(im);d.rounded_rectangle((W/2-w/2,0,W/2+w/2,91),46,fill=(255,107,26,255) if OV else (38,110,64,255));d.text((W/2,46),t,font=f,fill='white',anchor='mm');return rgba(im)
PL={k:pill(v['title']) for k,v in S['apps'].items()};HAND=S['hand'];SIDE=(322,1030,.82) if OV else (322,1050,.8);MID=(540,1115,.93) if OV else (540,1130,.92)
def appover(f,t,a,b,k,last):
    v=S['apps'][k];P=SH[k];u=t-a;w=eo(u/.5)
    if not last:w=min(w,1-sm((t-(b-.4))/.4))
    cx,cy,sc=mix((HAND[0],HAND[1],.13),SIDE,w);fx=v.get('focus',[.5,.4]);g=sm((u-.45)/1.1)*.045;cy-=(fx[1]-.5)*PHH*sc*g;sc*=1+g
    if last:cx,cy,sc=mix((cx,cy,sc),MID,sm((t-b)/.55))
    im=cur=P[0];st=v.get('steps',[])
    for e in st:
        nx=P[e['shot']];D2=.4 if e.get('push') else .12;im=push(cur,nx,eo((u-e['at'])/.4)) if e.get('push') else (cur if u<=e['at'] else nx if u>=e['at']+.12 else cur*(1-sm((u-e['at'])/.12))+nx*sm((u-e['at'])/.12))
        if u<e['at']+D2:break
        cur=nx
    if last and t>b+.3:
        n=min(len(PH)-1,int((t-b-.3)/((AL-.3)/len(PH))));im=push(P[-1] if n==0 else PH[n-1],PH[n],eo((t-b-.35-n*(AL-.3)/len(PH))/.45))
    place(f,im,cx,cy,sc,min(1,w/.12))
    for e in st:
        if e.get('tap') and abs(u-e['at'])<.3:
            tx,ty=e['tap']
            if not OV:tx,ty=(16+tx*700)/PW,(76+ty*(PHH-92))/PHH
            X=cx+(tx-.5)*PW*sc;Y=cy+(ty-.5)*PHH*sc;r=(38-10*(u>e['at']))*min(1,(.3-abs(u-e['at']))/.12);o=f.copy();cv2.circle(o,(int(X),int(Y)),int(max(1,r)),(235,235,235) if OV else (70,70,70),-1,cv2.LINE_AA);cv2.addWeighted(o,.55,f,.45,0,f)
    put(f,PL[k],SIDE[0]-W/2,268+20*(1-sm((u-.25)/.25)),sm((u-.25)/.25)*(1-sm((t-(b-.45))/.2)))
ACC=(255,107,26,255) if OV else (247,186,72,255)
def big(t,z,col):
    f=ImageFont.truetype(AN,z);w=int(f.getlength(t))+70;im=Image.new('RGBA',(w,int(z*1.5)));ImageDraw.Draw(im).text((w/2,z*.75),t,font=f,fill=col,anchor='mm',stroke_width=13,stroke_fill=(0,0,0,255));return rgba(im)
HK=[(big(a,z,(255,255,255,255) if i==0 else ACC),b,y) for i,(a,b,z,y) in enumerate(S['hook'])]
HD=[]
for L in S['titles']:
    im=Image.new('RGBA',(W,270));d=ImageDraw.Draw(im)
    for i,l in enumerate(L):d.text((W/2,70+i*118),l,font=ImageFont.truetype(AN,104) if OV else D._font('display',84),fill=(255,255,255,255) if i==0 or not OV else ACC,anchor='mm')
    HD.append(rgba(im))
if OV:import app_endcard;OC=cv2.imread(app_endcard.card(T+'/card.png'))
card=lambda u:OC if OV else cv2.cvtColor(np.array(D.end_card(u).convert('RGB')),cv2.COLOR_RGB2BGR)
def scene(t):
    f0=src(min(t,END-.001));sp=sm((t-HOOK+.06)/.16)          # split snaps in when the hook ends
    if t<HOOK-.06:
        z=1.02+.09*eo(t/2.2)+.035*np.exp(-max(0,t-HK[1][1])*9)*(t>=HK[1][1]);cw,ch=w0/z,h0/z;f=warp(f0,(w0-cw)/2,(h0-ch)*.42,cw,ch,W,H)
        if t>=HK[1][1]:q=np.exp(-(t-HK[1][1])*11)*16;f=np.roll(f,(int(q*np.sin(t*95)),int(q*np.cos(t*80))),(0,1))
    else:f=np.hstack([panel(src(min(t,END-.001),0),0,t),panel(f0,1,t)])
    if sp>0:cv2.rectangle(f,(HW-4,0),(HW+3,int(H*eo((t-HOOK+.06)/.18))),(255,255,255),-1)
    last=t>=END;app=APPS[-1] if last else next((c for c in APPS if c[0]<=t<c[1]),None);fin=app is APPS[-1]
    hide=0 if not app else sm((t-app[0]-.1)/.25)*(1 if fin else 1-sm((t-app[1]+.35)/.3))
    for q in(0,1):
        u=(t-HOOK-.04-.08*q)/.2
        if u<=0:continue
        sc=1+.5*(1-eo(u));c=on(q,t);k=min(1,u*2)*((1-hide) if q==0 else 1);X=HW/2+q*HW
        place(f,LB[q,0],X,S.get('label_y',548),sc,k,0)
        if c>0:place(f,LB[q,1],X,S.get('label_y',548),sc,k*c,0)
    if last:
        u=sm((t-END)/.5);f=cv2.convertScaleAbs(cv2.addWeighted(f,1-u,cv2.resize(cv2.GaussianBlur(cv2.resize(f,(270,480)),(0,0),9),(W,H)),u,0),alpha=1-.66*u);n=min(len(HD)-1,int((t-END)/(AL/len(HD))));s0=END+n*AL/len(HD)+.12;place(f,HD[n],W/2,270,1+.25*(1-eo((t-s0)/.16)),sm((t-s0)/.1),0)
    if app:appover(f,t,*app,last or fin)
    for im,a,y in HK:
        if t>=a and t<HOOK:place(f,im,W/2,y,min(1,1040/im.shape[1])*(1+.22*(1-eo((t-a)/.15))*(a>0)),1-sm((t-HOOK+.14)/.12),0)
    if not last:caps(f,t)
    return f
def frame(t):
    z=END+AL
    if t<z:return scene(t)
    u=sm((t-z)/.22);C=card(t-z);return C if u>=1 else cv2.addWeighted(C,u,scene(z-.01),1-u,0)
print('hook',round(HOOK,2),'talk ends',round(END,2),'total',round(TOT,2));print([(' '.join(w[0] for w in c)) for _,c,_ in CH])
if '--cuts' in sys.argv:      # every cut up close: start, a third, halfway, two thirds, end of the morph
    R=[cv2.resize(frame(v[0]+a)[480:1500],(360,340)) for v in SG[1:] for a in(.03,.09,.13,.17,.24)]
    while len(R)%10:R.append(R[-1]*0)
    cv2.imwrite(OUT,np.vstack([np.hstack(R[i:i+10]) for i in range(0,len(R),10)]));sys.exit()
if '--stills' in sys.argv:
    ts=[.03,.5,1.0,1.7,HOOK+.05,HOOK+.3]+[x for _,c,z in CH for x in((c[0][1]+z)/2,)]+[q for a,b,k in APPS for q in(a+.2,a+1.1,b-.6)]+[END+.3,END+1,END+AL-.3,TOT-.3];ts=sorted(ts);r=[cv2.resize(frame(x),(270,480),interpolation=cv2.INTER_AREA) for x in ts]
    while len(r)%9:r.append(r[-1]*0)
    cv2.imwrite(OUT,np.vstack([np.hstack(r[i:i+9]) for i in range(0,len(r),9)]));sys.exit()
v=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','medium','-crf','18','-maxrate','12M','-bufsize','24M','-pix_fmt','yuv420p',T+'/f.mp4'],stdin=subprocess.PIPE)
for i in range(round(TOT*FPS)):v.stdin.write(frame(i/FPS).tobytes())
v.stdin.close();v.wait()
import soundfile as sf;sf.write(T+'/f.wav',au[:int(TOT*SR)],SR)
subprocess.run(['ffmpeg','-v','error','-y','-i',T+'/f.mp4','-i',T+'/f.wav','-stream_loop','-1','-i',S['music'],'-filter_complex',f"[1:a]asplit[a][k];[2:a]aresample=44100,volume={S.get('music_vol',.16)},afade=t=out:st={TOT-.8:.2f}:d=0.8[m];[m][k]sidechaincompress=threshold=0.05:ratio=5:attack=15:release=260[d];[a][d]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.74:level=disabled[o]",'-map','0:v','-map','[o]','-c:v','copy','-c:a','aac','-b:a','192k','-t',f'{TOT:.2f}','-movflags','+faststart',OUT],check=True);print(OUT)
