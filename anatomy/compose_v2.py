#!/usr/bin/env python3
"""3D muscle videos v2 (Dec 26, 2026). Reads anatomy/batch3d.json. Two endings, for Mike's test:
  "map"   = the original recovery-map card, then the app card.
  "phone" = phone rises beside the 3D model with the real app on it -> app fills the screen -> logo card
            (order copied from the PepLog video Mike sent).
Voice: free Kokoro am_michael (KOKORO dir, default /tmp/k), or drop a finished vo/<id>.mp3 in first to use another voice.
    python3 anatomy/compose_v2.py [id ...]   -> anatomy/videos/<id>.mp4
Phone screens: tools/endcard/phone/*.png, cut from overload-app store/apple/screenshot/en-US/APP_IPHONE_67. Refresh when the app changes."""
import json, os, re, subprocess, sys, math
from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
R0 = Path(__file__).parent; ROOT = R0.parent; sys.path[:0] = [str(R0), str(ROOT/'tools')]
import render_map as R, app_endcard as AE
W, H, FPS = 1080, 1920, 30
CTA = {'map': 'Overload shows every muscle you hit.', 'phone': "Overload builds your workout, tells you the weight, and shows what's recovered."}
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
    raw = subprocess.run(['ffmpeg','-v','error','-i',str(R0/'ai'/f"{v['rep']}.mp4"),'-vf',f'scale={W}:{H}:flags=lanczos','-r',str(FPS),'-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True,check=True).stdout
    clip = np.frombuffer(raw,np.uint8).reshape(-1,H,W,3)
    order = list(range(len(clip)-1))
    if v.get('quick_top'):   # the glow is hidden at the top of the curl: play that part twice as fast
        g = [int(((c[::8,::8,0].astype(int)-c[::8,::8,2])>70).sum()) for c in clip]; lim = .35*max(g)
        order = [j for j in order if g[j]>=lim or j%2==0]
    L = len(order)
    yy = np.linspace(0,1,H); shade = (255*(1-.5*np.clip(1-yy/.2,0,1)-.35*np.clip((yy-.72)/.28,0,1))).astype(np.uint8); shade = np.repeat(np.repeat(shade[:,None,None],W,1),3,2)
    h1, h2 = txt(v['hook'][0],104,R.WHITE,960), txt(v['hook'][1],104,R.ORANGE,960)
    wi = {}
    if v['end']=='map':
        T_main = Tv+.45; vid={'id':v['id'],'title':v['label'],'end_worked':v['worked']}
        ef = R.endframe(vid, R.end_card(vid), np.zeros((H,W,3),np.float32)+np.array([11,13,16])).astype(np.uint8); card = np.array(Image.open(AE.card('/tmp/ae.png')))
    else:
        T_main = Tv+.35; card = logo_card()
        ph = {n: cv2.cvtColor(cv2.imread(str(ROOT/f'tools/endcard/phone/{n}.png'),-1),cv2.COLOR_BGRA2RGBA) for n in ('plan','set','recovery')}
        find = lambda k,d: next((a for w,a,b in words if a>=Te and re.sub(r'\W','',w.lower()).startswith(k)), Te+d)
        t2, t3 = find('tells',1.6)-.05, find('shows',3.0)-.05
        pl = [pill('BUILDS YOUR WORKOUT'), pill('TELLS YOU THE WEIGHT'), pill("SHOWS WHAT'S RECOVERED")]
        dark = np.zeros((H,W,3),np.uint8); dark[:] = (14,16,18)
        def phone(n, h, rot=0):
            p = cv2.resize(ph[n], (int(h*ph[n].shape[1]/ph[n].shape[0]), int(h)), interpolation=cv2.INTER_AREA)
            if abs(rot)<.05: return p
            q = int(math.hypot(*p.shape[:2]))+4; M = cv2.getRotationMatrix2D((p.shape[1]/2,p.shape[0]/2),rot,1); M[:,2]+=((q-p.shape[1])/2,(q-p.shape[0])/2)
            pm = p.astype(np.float32); pm[:,:,:3]*=pm[:,:,3:4]/255; o = cv2.warpAffine(pm,M,(q,q),flags=cv2.INTER_LINEAR); a=np.maximum(o[:,:,3:4],1)/255; o[:,:,:3]=np.minimum(255,o[:,:,:3]/a); return o.astype(np.uint8)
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
            c = next((j for j in range(len(words)-1,-1,-1) if words[j][1]-.04<=t), None)
            if c is not None:
                if c not in wi:
                    w = words[c][0].strip('.,?!:').upper(); wi[c] = txt(w,160,R.ORANGE if any(w.startswith(h.upper()) for h in v['hl']) else R.WHITE)
                s = 1+.12*max(0,1-(t-words[c][1])/.12); im = wi[c] if s==1 else cv2.resize(wi[c],None,fx=s,fy=s)
                put(f,im,W/2,1480)
        elif v['end']=='map':
            k = min(1,(t-Te+.05)/.25); f = cv2.addWeighted(f,1-k,ef,k,0)
        else:
            u = t-Te+.05; zoom = ease((t-(t2-.35))/.35)
            f = cv2.addWeighted(f,1-zoom*.999,dark,zoom,0) if zoom>0 else f
            n = 'plan' if t<t2 else 'set' if t<t3 else 'recovery'
            hh = 1180+(2316-1180)*zoom; up = ease(u/.4); drift = 0 if t<t2 else (t-(t2 if t<t3 else t3))*26
            im = phone(n, hh+(0 if zoom<1 else 0), -7*(1-zoom))
            cx = 735+(540-735)*zoom; cy = (1230+(1-up)*1400)*(1-zoom)+(1095-drift)*zoom
            put(f,im,cx,cy)
            q = 0 if t<t2 else 1 if t<t3 else 2; put(f,pl[q],W/2,330 if zoom<.5 else 1560)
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
