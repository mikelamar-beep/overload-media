#!/usr/bin/env python3
"""Wrong vs better form, side by side (Mike, Dec 27, 2026). Realistic person, never the 3D mannequin.
Reads form/clips/<id>-wrong.mp4 and -better.mp4 (seamless 30 fps loops) and form/forms.json.
  python3 form/compose_form.py [ids]            final
  python3 form/compose_form.py --preview [ids]  stands in the stills when the clips don't exist yet
Writes form/videos/<id>.mp4 (music) and <id>-voice.mp4 (voice only, for TikTok)."""
import sys,re,json,math,subprocess,pathlib,cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
D=pathlib.Path(__file__).resolve().parent; ROOT=D.parent; sys.path.insert(0,str(ROOT/'anatomy'))
import compose_v2 as C
W,H,FPS=C.W,C.H,C.FPS; RED,GREEN=(229,57,53),(30,170,84)
Y0,PH,PW=486,1044,536            # panels: y 486-1530, tags sit above them so they never cover the head, 8 px gap in the middle
norm=lambda w: re.sub(r'\W','',w.lower())
def label(t,col,size=58,mark=None,maxw=500):
    f=ImageFont.truetype(C.R.ANTON,size)
    while f.getlength(t)+(size+14 if mark else 0)+44>maxw: size-=2; f=ImageFont.truetype(C.R.ANTON,size)
    mw=size+14 if mark else 0; w=int(f.getlength(t))+mw+44; h=size+38; S=3
    im=Image.new('RGBA',(w*S,h*S),(0,0,0,0)); d=ImageDraw.Draw(im); d.rounded_rectangle((0,0,w*S-1,h*S-1),18*S,fill=col+(255,))
    if mark:
        a,b=22*S,h*S/2; q=size*.3*S; x=a+q; L=int(7*S)
        if mark=='x': d.line((x-q,b-q,x+q,b+q),fill='white',width=L); d.line((x-q,b+q,x+q,b-q),fill='white',width=L)
        else: d.line((x-q,b,x-q*.25,b+q*.75,x+q,b-q*.8),fill='white',width=L,joint='curve')
    d.text(((mw+22)*S,h*S/2),t,font=ImageFont.truetype(C.R.ANTON,size*S),fill='white',anchor='lm')
    return np.array(im.resize((w,h),Image.LANCZOS))
def load(v,side,prev):
    p=D/'clips'/f"{v['id']}-{side}.mp4"; w=round(PH*9/16)//2*2; x=(w-PW)//2
    if p.exists():
        raw=subprocess.run(['ffmpeg','-v','error','-i',str(p),'-vf',f'scale={w}:{PH}:flags=lanczos','-r',str(FPS),'-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True,check=True).stdout
        return np.frombuffer(raw,np.uint8).reshape(-1,PH,w,3)[:,:,x:x+PW]
    assert prev,f'missing {p}'
    s=[cv2.cvtColor(cv2.resize(cv2.imread(str(D/'stills'/f"{v['id'].replace('form-','')}-{n}-preview.png")),(w,PH),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2RGB)[:,x:x+PW] for n in('start',side)]
    return np.stack([s[0]]*24+[s[1]]*36)
def build(v,prev):
    C.R0=D; C.CTA['form']=''; mp3,words=C.voice({**v,'end':'form'}); at=lambda k,a=0:next(s for w,s,e in words if s>=a and norm(w).startswith(k))
    tl,tr,te=at('left'),at('right'),at('overload'); T_main=words[-1][2]+.7; T=T_main+C.CARD
    A,B=load(v,'wrong',prev),load(v,'better',prev)
    h1,h2=C.txt(v['hook'][0],112,C.R.WHITE,980),C.txt(v['hook'][1],112,C.R.ORANGE,980)
    hl,hr=label('WRONG',RED,64,'x'),label('BETTER',GREEN,64,'ok')
    cl=[(at(k,tl),label(t,RED,54,'x')) for k,t in v['left']]; cr=[(at(k,tr),label(t,GREEN,54,'ok')) for k,t in v['right']]
    steps=[(at(k,te),n,C.pill(t,72)) for k,n,t in v['end']]; steps[0]=(te-.05,)+steps[0][1:]
    scr={n:cv2.resize(cv2.cvtColor(cv2.imread(str(ROOT/f"tools/appscreens/{v['lift']}/phone-{n}.png"),-1),cv2.COLOR_BGRA2RGBA),(691,1430),interpolation=cv2.INTER_AREA) for _,n,_ in steps}
    card=C.logo_card(); tmp=f"/tmp/{v['id']}.mp4"
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','veryfast','-crf','18','-maxrate','10M','-bufsize','20M','-pix_fmt','yuv420p',tmp],stdin=subprocess.PIPE)
    dim=lambda im,k: im if k<=0 else cv2.convertScaleAbs(im,alpha=1-.55*k)
    for i in range(int(T*FPS)):
        t=i/FPS
        if t>=T_main: p.stdin.write(card.tobytes()); continue
        f=np.full((H,W,3),(14,16,18),np.uint8); r=lambda s:C.ease((t-s)/.25) if t>s else 0
        kl=r(tr); kr=r(tl)-r(tr)                      # dim the side that isn't being explained
        f[Y0:Y0+PH,:PW]=dim(A[i%len(A)],kl); f[Y0:Y0+PH,W-PW:]=dim(B[i%len(B)],kr)
        C.put(f,h1,W/2,150); C.put(f,h2,W/2,285); C.put(f,hl,PW/2,Y0-62); C.put(f,hr,W-PW/2,Y0-62)
        for cs,cx in((cl,PW/2),(cr,W-PW/2)):
            for j,(s,im) in enumerate(cs):
                if t>=s-.05: C.put(f,im,cx,Y0+PH-60-(len(cs)-1-j)*104+(1-C.ease((t-s+.05)/.2))*40,min(1,(t-s+.05)/.15))
        if t>=te-.05:
            k=C.ease((t-te+.05)/.45); soft=cv2.resize(cv2.GaussianBlur(cv2.resize(f,(W//4,H//4),interpolation=cv2.INTER_AREA),(0,0),5),(W,H)); f=cv2.addWeighted(f,1-k,cv2.convertScaleAbs(soft,alpha=.45),k,0)
            j=max(q for q,s in enumerate(steps) if t>=s[0]-1e-6); C.put(f,scr[steps[j][1]],W/2,1025+(1-k)*1500); C.put(f,steps[j][2],W/2,215,min(1,(t-steps[j][0])/.2))
        p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait(); o=D/'videos'/f"{v['id']}{'-preview' if prev else ''}.mp4"; n=['-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','192k','-t',f'{T:.2f}','-movflags','+faststart']
    subprocess.run(['ffmpeg','-v','error','-y','-i',tmp,'-i',str(mp3),'-stream_loop','-1','-i',str(ROOT/'batch1'/v['music']),'-filter_complex',f"[1:a]volume=1.25,apad[v];[2:a]volume=0.22,afade=t=out:st={T-.7:.2f}:d=0.7[m];[v][m]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[a]",*n,str(o)],check=True)
    subprocess.run(['ffmpeg','-v','error','-y','-i',tmp,'-i',str(mp3),'-filter_complex','[1:a]volume=1.25,apad,alimiter=limit=0.95[a]',*n,str(o.with_name(o.stem+'-voice.mp4'))],check=True)
    for q in(o,o.with_name(o.stem+'-voice.mp4')):
        e=subprocess.run(['ffmpeg','-i',str(q),'-af','volumedetect','-f','null','-'],capture_output=True,text=True).stderr; mv=float(e.split('mean_volume:')[1].split('dB')[0]); assert mv>-30; print(q.name,f'{T:.1f}s',mv,'dB')
    print([(w,s) for w,s,e in words])
a=[x for x in sys.argv[1:] if x!='--preview']
for v in json.load(open(D/'forms.json')):
    if not a or v['id'] in a: build(v,'--preview' in sys.argv)
