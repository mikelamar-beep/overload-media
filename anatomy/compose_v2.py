#!/usr/bin/env python3
"""3D muscle videos v2 (Dec 26, 2026). Reads anatomy/batch3d.json. Two endings, for Mike's test:
  "map"   = short: 2 app screens on a phone (the set, then the recovery map), then the logo card.
  "phone" = walk-through: 5 app screens on a phone (plan, set, rest timer, progress, recovery), then the logo card.
Mike, Dec 26: the app must always sit on a whole phone, show several screens, and match the exercise in the video.
Voice: free Kokoro am_michael (KOKORO dir, default /tmp/k), or drop a finished vo/<id>.mp3 in first to use another voice.
    python3 anatomy/compose_v2.py [id ...]   -> anatomy/videos/<id>.mp4
Phone screens: tools/appscreens/<lift>/phone-*.png (see its README). Each batch3d.json entry names its "lift"."""
import json, os, re, subprocess, sys, math
from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
R0 = Path(__file__).parent; ROOT = R0.parent; sys.path[:0] = [str(R0), str(ROOT/'tools')]
import render_map as R, app_endcard as AE
W, H, FPS = 1080, 1920, 30
CTA = {'map': 'Overload shows every muscle you hit.', 'phone': "Overload builds your workout, tells you the weight, and tracks your progress and recovery."}
CARD = 1.3
K = os.environ.get('KOKORO', '/tmp/k')

def voice(v):
    mp3 = R0/'vo'/f"{v['id']}.mp3"; js = R0/'vo'/f"{v['id']}.json"
    if not mp3.exists():
        from kokoro_onnx import Kokoro; import soundfile as sf
        s, sr = Kokoro(f'{K}/kokoro-v1.0.onnx', f'{K}/voices-v1.0.bin').create(v['say']+' '+CTA[v['end']], voice='am_michael', speed=1.22, lang='en-us')
        sf.write('/tmp/v.wav', s, sr); subprocess.run(['ffmpeg','-v','error','-y','-i','/tmp/v.wav','-af','silenceremove=start_periods=1:start_threshold=-45dB,loudnorm=I=-15:TP=-1.5','-ar','44100','-b:a','160k',str(mp3)],check=True)
    if not js.exists():
        from faster_whisper import WhisperModel
        a = np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',str(mp3),'-f','f32le','-ac','1','-ar','16000','-'],capture_output=True).stdout, np.float32)
        seg,_ = WhisperModel('base.en',compute_type='int8').transcribe(a, word_timestamps=True, initial_prompt=v['say']+' '+CTA[v['end']])
        json.dump([[w.word.strip(), round(float(w.start),2), round(float(w.end),2)] for s in seg for w in s.words], open(js,'w'))
    return mp3, json.load(open(js))

def rgba(im): a = np.array(im.convert('RGBA')); return a
def put(f, im, cx, cy, alpha=1.0):
    h, w = im.shape[:2]; x0, y0 = int(round(cx-w/2)), int(round(cy-h/2))
    xa, ya, xb, yb = max(0,x0), max(0,y0), min(W,x0+w), min(H,y0+h)
    if xa>=xb or ya>=yb: return
    s = im[ya-y0:yb-y0, xa-x0:xb-x0]; a = s[:,:,3:4].astype(np.float32)*(alpha/255)
    d = f[ya:yb, xa:xb]; d[:] = (d*(1-a)+s[:,:,:3]*a).astype(np.uint8)
def txt(t, size, col, maxw=1000):
    im, sh = R.text_img(t, size, col, maxw); a = im[:,:,3:4]/255; al = np.maximum(im[:,:,3], sh*.8)
    return np.dstack([im[:,:,:3]*a, al]).astype(np.uint8) if False else np.dstack([im[:,:,:3]*(im[:,:,3:4]>0), al]).astype(np.uint8)
def pill(t, size=74):
    f = ImageFont.truetype(R.ANTON, size); w = int(f.getlength(t))+70; im = Image.new('RGBA',(w,size+56),(0,0,0,0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0,0,w-1,size+55),26,fill=(255,107,26,255)); d.text((w/2,(size+56)/2),t,font=f,fill=(255,255,255),anchor='mm'); return rgba(im)
def ease(x): x = min(1,max(0,x)); return 1-(1-x)**3

def logo_card():
    c = Image.new('RGB',(W,H),(14,16,18)); d = ImageDraw.Draw(c); i = Image.open(ROOT/'tools/endcard/phone/icon.png'); m = Image.new('L',i.size,0)
    ImageDraw.Draw(m).rounded_rectangle((0,0,511,511),114,fill=255); i=i.resize((340,340),Image.LANCZOS); m=m.resize((340,340),Image.LANCZOS)
    d.rounded_rectangle((366,416,714,764),80,fill=(48,54,60)); c.paste(i,(370,420),m); F=lambda p,s: ImageFont.truetype(p,s)
    d.text((540,890),'OVERLOAD',font=F(R.ANTON,150),fill=(255,107,26),anchor='mm'); d.text((540,1035),'GYM WORKOUT PLANNER',font=F(R.ANTON,84),fill=(255,255,255),anchor='mm')
    d.rounded_rectangle((150,1150,930,1280),65,fill=(255,255,255)); d.text((540,1215),'Search it on the App Store',font=F(AE.INTER_B,50),fill=(14,16,18),anchor='mm')
    d.text((540,1350),'First 3 workouts free',font=F(AE.INTER_B,44),fill=(190,196,202),anchor='mm'); return np.array(c)

def build(v):
    mp3, words = voice(v)
    Te = next(a for w,a,b in words if w.lower().startswith('overload')); Tv = words[-1][2]
    raw = subprocess.run(['ffmpeg','-v','error','-i',str(R0/'ai'/f"{v['rep']}-loop.mp4"),'-vf',f'scale={W}:{H}:flags=lanczos','-r',str(FPS),'-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True,check=True).stdout
    clip = np.frombuffer(raw,np.uint8).reshape(-1,H,W,3)
    order = list(range(len(clip)))   # -loop.mp4 files are 30 fps and seamless (make_loop.py): play every frame once
    L = len(order)
    yy = np.linspace(0,1,H); shade = (255*(1-.5*np.clip(1-yy/.2,0,1)-.35*np.clip((yy-.72)/.28,0,1))).astype(np.uint8); shade = np.repeat(np.repeat(shade[:,None,None],W,1),3,2)
    h1, h2 = txt(v['hook'][0],104,R.WHITE,960), txt(v['hook'][1],104,R.ORANGE,960)
    wi = {}
    card = logo_card(); PH = 1430; cy0 = 1025
    at = lambda k,d: next((a for w,a,b in words if a>=Te and re.sub(r'\W','',w.lower()).startswith(k)), Te+d)
    if v['end']=='map':
        t1 = at('every',.7)-.05; T_main = max(Tv+.55, t1+1.3)
        steps = [(Te-.05,'set','LOG EVERY SET'),(t1,'recovery','SEE EVERY MUSCLE YOU HIT')]
    else:
        t1 = at('tells',1.4)-.05; t2 = at('tracks',2.7)-.05; t3 = max(at('recovery',3.9)-.1, t2+.8); T_main = max(Tv+.6, t3+.95)
        steps = [(Te-.05,'plan','BUILDS YOUR WORKOUT'),(t1,'set','TELLS YOU THE WEIGHT'),(t1+(t2-t1)*.6,'rest','TIMES YOUR REST'),(t2,'progress','TRACKS YOUR PROGRESS'),(t3,'recovery',"SHOWS WHAT'S RECOVERED")]
    TAP = {'plan':(.5,.905),'set':(.62,.905)}
    scr = {n: cv2.cvtColor(cv2.imread(str(ROOT/f"tools/appscreens/{v['lift']}/phone-{n}.png"),-1),cv2.COLOR_BGRA2RGBA) for _,n,_ in steps}
    k0 = PH/1626; scr = {n: cv2.resize(p,(round(786*k0),PH),interpolation=cv2.INTER_AREA) for n,p in scr.items()}
    ix,iy,iw,ih = round(31.2*k0)+2, round(26.4*k0)+2, round(723.6*k0)-4, round(1573.2*k0)-4
    im_ = Image.new('L',(iw*2,ih*2),0); ImageDraw.Draw(im_).rounded_rectangle((0,0,iw*2-1,ih*2-1),2*98*k0,fill=255); im_ = np.array(im_.resize((iw,ih),Image.LANCZOS)).astype(np.float32)[:,:,None]/255
    pl = [pill(s[2],72) for s in steps]
    def phone_at(t):
        i = max(j for j,s in enumerate(steps) if t>=s[0]-1e-6); cur = scr[steps[i][1]]; u = (t-steps[i][0])/.2
        out = cur.copy()
        if i and u<1:      # push the next screen in from the right, inside the phone
            old = scr[steps[i-1][1]]; dx = int(iw*(1-ease(u))); flat = lambda q: (q[iy:iy+ih,ix:ix+iw,:3]*im_+np.array([14,16,18])*(1-im_)).astype(np.uint8); A = flat(old); Bn = flat(cur)
            m = np.concatenate([A,Bn],1)[:,iw-dx:2*iw-dx]; box = out[iy:iy+ih,ix:ix+iw,:3]; box[:] = (box*(1-im_)+m*im_).astype(np.uint8)
        nx = steps[i+1][0] if i+1<len(steps) else 1e9
        if v['end']=='phone' and steps[i][1] in TAP and nx-.32<=t<nx:   # finger tap on the real button
            q = (t-nx+.32)/.32; x,y = int(TAP[steps[i][1]][0]*out.shape[1]), int(TAP[steps[i][1]][1]*PH); o2 = out.copy()
            cv2.circle(o2,(x,y),int(58-20*math.sin(math.pi*q)),(255,255,255,255),-1,cv2.LINE_AA); out[:,:,:3] = cv2.addWeighted(o2,.55,out,.45,0)[:,:,:3]
        return i, out
    # Small whole phone from ~2.6 s, so the app is on screen before the average viewer leaves (audit, Dec 27, 2026).
    IN_ = min(2.6, Te-1.6); ph_s = cv2.resize(scr[steps[-1 if v['end']=='map' else 1][1]],(round(786*k0*.40),round(PH*.40)),interpolation=cv2.INTER_AREA)
    T = T_main+CARD; tmp = f"/tmp/{v['id']}.mp4"
    p = subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','veryfast','-crf','19','-maxrate','9M','-bufsize','18M','-pix_fmt','yuv420p',tmp],stdin=subprocess.PIPE)
    for i in range(int(T*FPS)):
        t = i/FPS
        if t >= T_main: p.stdin.write(card.tobytes()); continue
        z = v.get('z0',1)+.07*(.5-.5*math.cos(math.pi*min(1,t/Te)))
        M = np.float32([[z,0,W/2*(1-z)],[0,z,H*.42*(1-z)+v['dy']]])
        f = cv2.warpAffine(clip[order[i%L]],M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); f = cv2.multiply(f,shade,scale=1/255)
        if t < Te-.05:
            put(f,h1,W/2,205); put(f,h2,W/2,330)
            if t >= IN_: put(f, ph_s, v.get('px',190)-(1-ease((t-IN_)/.35))*420, v.get('py',1500))
            c = next((j for j in range(len(words)-1,-1,-1) if words[j][1]-.04<=t), None)
            if c is not None:
                if c not in wi:
                    w = words[c][0].strip('.,?!:').upper(); wi[c] = txt(w,160,R.ORANGE if any(w.startswith(h.upper()) for h in v['hl']) else R.WHITE)
                s = 1+.12*max(0,1-(t-words[c][1])/.12); im = wi[c] if s==1 else cv2.resize(wi[c],None,fx=s,fy=s)
                put(f,im,W/2 if t<IN_ else 690,1480)
        else:
            u = t-Te+.05; k = ease(u/.45)
            soft = cv2.resize(cv2.GaussianBlur(cv2.resize(f,(W//4,H//4),interpolation=cv2.INTER_AREA),(0,0),4),(W,H)); f = cv2.addWeighted(f,1-k,cv2.convertScaleAbs(soft,alpha=.6),k,0)
            i_, im = phone_at(t); rot = -9*(1-k); cy = cy0+(1-k)*1500
            if abs(rot)>.05:
                q = int(math.hypot(*im.shape[:2]))+4; Mr = cv2.getRotationMatrix2D((im.shape[1]/2,im.shape[0]/2),rot,1); Mr[:,2]+=((q-im.shape[1])/2,(q-im.shape[0])/2); im = cv2.warpAffine(im,Mr,(q,q),flags=cv2.INTER_LINEAR)
            put(f,im,W/2,cy); put(f,pl[i_],W/2,215,min(1,u/.2))
        p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait()
    out = R0/'videos'/f"{v['id']}.mp4"
    subprocess.run(['ffmpeg','-v','error','-y','-i',tmp,'-i',str(mp3),'-stream_loop','-1','-i',str(ROOT/'batch1'/v['music']),'-filter_complex',
        f"[1:a]volume=1.25,apad[v];[2:a]volume=0.22,afade=t=out:st={T-.7:.2f}:d=0.7[m];[v][m]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[a]",'-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','192k','-t',f'{T:.2f}','-movflags','+faststart',str(out)],check=True)
    e = subprocess.run(['ffmpeg','-i',str(out),'-af','volumedetect','-f','null','-'],capture_output=True,text=True).stderr; mv=float(e.split('mean_volume:')[1].split('dB')[0]); assert mv>-30
    print(v['id'],v['end'],f'{T:.1f}s',mv,'dB |',' '.join(w[0] for w in words),flush=True)

if __name__=='__main__':
    B=json.load(open(R0/'batch3d.json'))
    for v in B:
        if len(sys.argv)<2 or v['id'] in sys.argv[1:]: build(v)
