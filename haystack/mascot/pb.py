# Pattern-break mascot openers (voice B = af_heart). Usage: pb.py <concept 1-5>
import sys, subprocess, numpy as np, soundfile as sf, os
from kokoro_onnx import Kokoro
src=open('/home/claude/mascot/make.py').read().split('for f in range(N):')[0]
exec(src)
from PIL import ImageFont
C=sys.argv[1]; SR=24000; wd=f'/tmp/pb{C}'; os.makedirs(wd,exist_ok=True)
k=Kokoro('/home/claude/tts/kokoro.onnx','/home/claude/tts/voices.bin')
def say(text,i):
    a,_=k.create(text,voice='af_heart',speed=1.1,lang='en-us'); sf.write(f'{wd}/r{i}.wav',a,SR)
    subprocess.run(['ffmpeg','-v','error','-y','-i',f'{wd}/r{i}.wav','-af','silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.03,apad=pad_dur=0.06','-ar',str(SR),'-ac','1',f'{wd}/l{i}.wav'],check=True)
    return sf.read(f'{wd}/l{i}.wav')[0]
def tone(fr,d,dec):   # simple synth sfx
    t=np.arange(int(d*SR))/SR; return np.sin(2*np.pi*fr*t)*np.exp(-t*dec)
thud=sf.read('/tmp/impact.wav')[0]
ding=0.5*tone(1568,0.6,7)+0.3*tone(2349,0.6,9)
def knock():
    n=np.random.randn(int(0.07*SR))*np.exp(-np.arange(int(0.07*SR))/SR*60); b=tone(180,0.09,45)
    out=np.zeros(int(0.09*SR)); out[:len(n)]+=0.5*n; out+=0.9*b; return out
rng=np.random.default_rng(1)
def scratch():
    d=0.45; t=np.arange(int(d*SR))/SR; f=600+1800*np.abs(np.sin(2*np.pi*3.2*t))
    s=np.sin(2*np.pi*np.cumsum(f)/SR)*0.5+rng.normal(0,0.35,len(t)); return s*np.exp(-t*3)
F2='/home/claude/overload-media/haystack/fonts/InterDisplay-'
fhuge=ImageFont.truetype(F2+'ExtraBold.otf',230); fmed=ImageFont.truetype(F2+'ExtraBold.otf',70); fsb=ImageFont.truetype(F2+'SemiBold.otf',46); fbb=ImageFont.truetype(F2+'Bold.otf',40)
ev=[]   # (time, kind, payload)
beats=[] # (start,end,state)
def line(text,t,i): a=say(text,i); ev.append((t,'v',a)); return t+len(a)/SR
# ---------- concept timelines ----------
if C=='1':
    t=0.0; ev.append((0,'s',thud))
    for i,w in enumerate(['Stop.','Single?','Adventist?',"Don't scroll."]):
        if i: ev.append((t,'s',thud))
        e=line(w,t+0.05,i); beats.append((t,e+0.12,w.upper().replace("DON'T SCROLL.","DON'T\nSCROLL."))); t=e+0.12
    T=t+0.35
elif C=='2':
    t=0.0; ev.append((0,'s',thud)); rows=['Single?','Adventist?',"Tired of apps that\ndon't get Sabbath?"]
    for i,w in enumerate(rows):
        e=line(w.replace('\n',' '),t+0.05,i); ev.append((e+0.02,'s',ding)); beats.append((t,e+0.2,i)); t=e+0.2
    e=line('Okay. Stay right there.',t+0.05,9); beats.append((t,e+0.3,3)); T=e+0.4
elif C=='3':
    ev+= [(0.0,'s',knock()),(0.22,'s',knock()),(0.5,'s',thud)]
    e=line('Hey. In here.',0.75,0); beats.append((0,e,0))
    e2=line('Single? Adventist?',e+0.15,1); beats.append((e,e2+0.3,1)); T=e2+0.4
elif C=='4':
    ev.append((0.0,'s',ding)); beats.append((0,0.9,0))
    e=line('Yeah. We need to talk.',1.0,0); beats.append((0.9,e+0.35,1)); T=e+0.45
elif C=='5':
    ev.append((0.9,'s',scratch())); beats.append((0,0.9,0))
    e=line('Wait.',1.55,0); e2=line('Are you Adventist?',e+0.25,1); e3=line('And single?',e2+0.2,2)
    beats+= [(0.9,e+0.12,1),(e+0.12,e2+0.1,2),(e2+0.1,e3+0.35,3)]; T=e3+0.45
# ---------- audio ----------
tot=np.zeros(int(T*SR)+SR); vo=np.zeros_like(tot)
for s,kind,a in ev:
    i=int(s*SR); tot[i:i+len(a)]+=a*(1.0 if kind=='v' else 0.8)
    if kind=='v': vo[i:i+len(a)]+=a
sf.write(f'{wd}/fx.wav',tot[:int(T*SR)],SR)
NF=int(T*FPS); env=[np.sqrt(np.mean(vo[int(f/FPS*SR):int((f+1)/FPS*SR)]**2)) for f in range(NF)]; mx=max(env) or 1
def state(t):
    for b in beats:
        if b[0]<=t<b[1]: return b
    return beats[-1]
def pill(img):
    g=ImageDraw.Draw(img); tt='App Store: Haystack Adventist Dating'; tw=g.textlength(tt,font=fs)
    g.rounded_rectangle([W/2-tw/2-30,1700,W/2+tw/2+30,1770],radius=35,fill=(255,255,255,235)); g.text((W/2-tw/2,1712),tt,font=fs,fill=(40,40,40))
def shake(img,n):
    dx,dy=[(22,-14),(-18,12),(12,8),(-8,-6),(4,3)][n]; z=img.resize((int(W*1.06),int(H*1.06)),Image.BICUBIC)
    ox=(z.width-W)//2+dx; oy=(z.height-H)//2+dy; return z.crop((ox,oy,ox+W,oy+H))
def punch(img,n,amt=0.14):
    s=1+amt*max(0,1-n/5); z=img.resize((int(W*s),int(H*s)),Image.BICUBIC); ox=(z.width-W)//2; oy=(z.height-H)//2; return z.crop((ox,oy,ox+W,oy+H))
calm=None
for f in range(NF):
    t=f/FPS; b=state(t); n=int((t-b[0])*FPS)
    mouth=min(1,env[f]/mx*1.5) if env[f]>mx*0.08 else 0.12
    img=bg.copy().convert('RGBA')
    if C=='1':
        stack(img,W/2,1560,1.0,False,mouth,[0,-5,5,0][beats.index(b)%4])
        g=ImageDraw.Draw(img); w=b[2]; lines=w.split('\n'); y=330
        for ln in lines:
            ft=fhuge if len(ln)<9 else ImageFont.truetype(F2+'ExtraBold.otf',165)
            tw=g.textlength(ln,font=ft); g.text((W/2-tw/2+6,y+6),ln,font=ft,fill=(60,30,10)); g.text((W/2-tw/2,y),ln,font=ft,fill='white'); y+=ft.size*1.05
        pill(img); img=punch(img,n)
        if n<5 and beats.index(b) in(0,3): img=shake(img,n)
    elif C=='2':
        stack(img,W/2+170,1600,0.78,False,mouth,0)
        g=ImageDraw.Draw(img); g.rounded_rectangle([90,260,770,1260],radius=30,fill=(250,244,228),outline=(120,80,40),width=8)
        g.rounded_rectangle([330,220,530,300],radius=20,fill=(150,150,160))
        rows=['Single?','Adventist?',"Tired of apps that\ndon't get Sabbath?"]
        for i,r in enumerate(rows):
            y=380+i*260; g.rectangle([140,y,230,y+90],outline=(60,40,20),width=7)
            g.multiline_text((260,y+(10 if '\n' not in r else -25)),r,font=fmed if '\n' not in r else fsb,fill=(40,30,20),spacing=6)
            done = b[2]>i or (b[2]==i and t>=b[1]-0.18)
            if done: g.line([(150,y+45),(180,y+80),(245,y-20)],fill=(30,150,70),width=16)
        if b[2]==3:
            tw=g.textlength('Stay right there.',font=fmed); g.text((430-tw/2,1150),'Stay right there.',font=fmed,fill=(30,150,70))
        pill(img); img=punch(img,n,0.08) if n<5 and b[2]==0 else img
    elif C=='3':
        stage=b[2]; rise=min(1,max(0,(t-0.5)/0.25))
        stack(img,W/2,1560+(1-rise)*900,1.0,False,mouth,0)
        g=ImageDraw.Draw(img)
        if t>=0.5:   # cracked glass from the knock point
            cx,cy=W*0.62,700; rnd=np.random.default_rng(5)
            for a in np.linspace(0,2*np.pi,11)[:-1]:
                L=rnd.uniform(160,380); g.line([(cx,cy),(cx+L*np.cos(a),cy+L*np.sin(a))],fill=(255,255,255,210),width=5)
            g.ellipse([cx-120,cy-120,cx+120,cy+120],outline=(255,255,255,160),width=4)
        if stage==0 and t>=0.75: bubble(img,'Hey. In here.',fb,420,1)
        if stage==1: bubble(img,'Single?\nAdventist?',fb,420,1)
        pill(img)
        for kt in(0.0,0.22,0.5):
            if 0<=t-kt<4/FPS: img=shake(img,min(4,int((t-kt)*FPS)))
    elif C=='4':
        look=b[2]==0
        stack(img,W/2,1560,1.0,False,mouth,8 if look else 0)
        g=ImageDraw.Draw(img); drop=min(1,t/0.2); y0=80-(1-drop)*300
        g.rounded_rectangle([50,y0,W-50,y0+230],radius=44,fill=(245,245,247,245))
        g.rounded_rectangle([85,y0+38,165,y0+118],radius=18,fill=(52,199,89))
        g.text((195,y0+34),'Mom',font=fbb,fill=(20,20,20)); g.text((W-230,y0+38),'now',font=fs,fill=(120,120,125))
        g.text((195,y0+100),'Are you seeing anyone yet??',font=fsb,fill=(30,30,30))
        g.ellipse([110,y0+58,145,y0+93],fill='white')  # speech glyph
        if not look: bubble(img,'Yeah...\nwe need to talk.',fb,820,(t-b[0])*8)
        pill(img)
    elif C=='5':
        st=b[2]
        stack(img,W/2,1560,1.0,False,mouth,0)
        if st==0:   # calm, slow and unaware
            bubble(img,'...',fb,560,1)
        txt={1:'WAIT.',2:'Are you\nAdventist?',3:'And single?'}.get(st)
        if txt: bubble(img,txt,fbig if st==1 else fb,560,(t-b[0])*8)
        pill(img)
        if st>=1:
            g=Image.new('RGBA',(W,H),(0,0,0,70)); img.alpha_composite(g)   # lights dim when the music stops
        if 0<=t-0.9<5/FPS: img=shake(img,min(4,int((t-0.9)*FPS)))
    img.convert('RGB').save(f'{wd}/f{f:03d}.png')
print(C,round(T,2))
