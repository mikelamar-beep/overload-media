#!/usr/bin/env python3
"""Gym-interview tier ranking (Mike, Dec 31, 2026). A made-up AI lifter ranks exercises; the tier board fills in as he says each tier.
Clips: tier/clips/<src>.mp4, talking clips from Google Flow (Veo 3.1 Lite, 8 s, sound on), all from one start picture. Config: tier/tiers.json.
  python3 tier/compose_tier.py <id>                        -> tier/videos/<id>.mp4 (music) and <id>-voice.mp4 (for TikTok)
  python3 tier/compose_tier.py --still frame.png <id>      -> tier/videos/<id>-preview.png, layout only
The lifter gives opinions on exercises and never endorses Overload: he isn't a real customer.
Never burn an "AI-generated" tag into a video (Mike, Dec 31, 2026). The AI setting on the post itself stays on."""
import sys,re,json,subprocess,pathlib,cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
D=pathlib.Path(__file__).resolve().parent; ROOT=D.parent; sys.path.insert(0,str(ROOT/'anatomy'))
import compose_v2 as C
W,H,FPS=C.W,C.H,C.FPS; norm=lambda w: re.sub(r'\W','',w.lower())
COL={'S':(255,107,26),'A':(240,180,41),'B':(92,132,168),'F':(168,44,40)}; ROWS='SABF'; BX,BY,RH,LW=60,96,88,112
def chip(t):
    f=ImageFont.truetype(C.R.ANTON,50); w=int(f.getlength(t))+44; im=Image.new('RGBA',(w*2,140),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle((0,0,w*2-1,139),24,fill=(245,245,242,255)); d.text((w,70),t,font=ImageFont.truetype(C.R.ANTON,100),fill=(14,16,18,255),anchor='mm'); return np.array(im.resize((w,70),Image.LANCZOS))
def board():
    im=Image.new('RGBA',(W-2*BX,RH*4),(0,0,0,0)); d=ImageDraw.Draw(im)
    for i,k in enumerate(ROWS):
        d.rectangle((0,i*RH,W-2*BX,(i+1)*RH-6),fill=(14,16,18,205)); d.rectangle((0,i*RH,LW,(i+1)*RH-6),fill=COL[k]+(255,)); d.text((LW/2,i*RH+RH/2-3),k,font=ImageFont.truetype(C.R.ANTON,68),fill=(14,16,18,255),anchor='mm')
    return np.array(im)
BOARD=board()
def draw(f,t,placed,word,hook):
    C.put(f,BOARD,W/2,BY+RH*2); x={k:BX+LW+18 for k in ROWS}
    for t0,row,im in placed:
        w=im.shape[1]; cx,cy=x[row]+w/2,BY+ROWS.index(row)*RH+RH/2-3; x[row]+=w+14
        if t<t0: continue
        s=1+.7*(1-C.ease((t-t0)/.22)); q=im if s<1.01 else cv2.resize(im,None,fx=s,fy=s); C.put(f,q,cx,cy,min(1,(t-t0)/.08+.2))
    if hook is not None:
        C.put(f,hook[0],W/2,1290); C.put(f,hook[1],W/2,1420)
    elif word is not None: C.put(f,word,W/2,1370)
def probe_words(src,say):
    js=D/'words'/f'{src}.json'
    if not js.exists():
        from faster_whisper import WhisperModel
        a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',str(D/'clips'/f'{src}.mp4'),'-f','f32le','-ac','1','-ar','16000','-'],capture_output=True,check=True).stdout,np.float32)
        seg,_=WhisperModel('small.en',compute_type='int8').transcribe(a,word_timestamps=True,initial_prompt=say)
        json.dump([[w.word.strip(),round(float(w.start),2),round(float(w.end),2)] for s in seg for w in s.words],open(js,'w'))
    return json.load(open(js))
def build(v,still=None):
    hook=[C.txt(v['hook'][0],104,C.R.WHITE,980),C.txt(v['hook'][1],104,C.R.ORANGE,980)]
    if still:
        s=cv2.cvtColor(cv2.resize(cv2.imread(still),(W,H),interpolation=cv2.INTER_CUBIC),cv2.COLOR_BGR2RGB); a,b,c=s.copy(),s.copy(),s.copy()
        al=[(0,r,chip(n)) for q in v['clips'] for n,r in q['chips']]
        draw(a,9,[],None,hook); draw(b,9,al[:2],C.txt('S TIER.',130,C.R.ORANGE,980),None); draw(c,9,al,C.txt('TRAMPOLINE.',130,C.R.WHITE,980),None)
        cv2.imwrite(str(D/'videos'/f"{v['id']}-preview.png"),cv2.cvtColor(cv2.resize(np.hstack([a,b,c]),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA),cv2.COLOR_RGB2BGR)); return
    cuts=[];placed=[];caps=[];covers=[];t=0;tp=None
    for q in v['clips']:
        ws=[w for w in probe_words(q['src'],q['say']) if w[2]-w[1]>.01]; print(q['src'],' '.join(w[0] for w in ws)); j=0
        segs=q.get('segs') or [[max(0,ws[0][1]-.12),min(7.9,ws[-1][2]+q['tail'])]]      # segs = parts of the clip to keep (jump cuts)
        out=[]
        for a,b in segs:
            out+=[(w,t+max(0,s-a),t+e-a) for w,s,e in ws if a-.05<=s<b]; cuts.append((q['src'],a,b)); t+=b-a
        for n,r in q['chips']:
            j=next(i for i in range(j,len(out)) if norm(out[i][0])==r.lower()+'tier' or (norm(out[i][0])==r.lower() and i+1<len(out) and norm(out[i+1][0]).startswith('tier'))); placed.append((out[j][1],r,chip(n))); j+=1
        k=q.get('cover'); cs=next((s for w,s,e in out if norm(w)==k['from']),None) if k else None      # big words over his mouth when his lips don't match the line
        if k: covers.append((cs-.06,t,[C.txt(l,z,c,1010) for l,z,c in zip(k['lines'],(170,215),(C.R.WHITE,C.R.ORANGE))]))
        for w,s,e in out:
            if cs is None or s<cs-.01: caps.append((s,w))
        if q.get('phone'): tp=next(s for w,s,e in out if norm(w).startswith(q['phone']))-.1
    m=[]      # caption "S TIER.", not "S" then "TIER."
    for s,w in caps:
        if m and norm(w)=='tier' and norm(m[-1][1]) in('s','a','b','f'): m[-1]=(m[-1][0],m[-1][1]+' '+w)
        else: m.append((s,w))
    caps=m
    TE=tp+3.0; T=TE+C.CARD; hook_end=1.5; last=None; tmp=f"/tmp/{v['id']}.mp4"
    def frames():
        nonlocal last
        for src,a,b in cuts:
            p=subprocess.Popen(['ffmpeg','-v','error','-ss',f'{a}','-t',f'{b-a}','-i',str(D/'clips'/f'{src}.mp4'),'-vf',f'fps={FPS},scale={W}:{H}:flags=lanczos,unsharp=5:5:0.4','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
            while len(r:=p.stdout.read(W*H*3))==W*H*3: last=np.frombuffer(r,np.uint8).reshape(H,W,3); yield last
        while True: yield last
    wi={}; steps=[(tp,v['end'][0]),(tp+1.4,v['end'][1])]
    scr=[cv2.resize(cv2.cvtColor(cv2.imread(str(ROOT/f"tools/appscreens/{v['lift']}/phone-{n}.png"),-1),cv2.COLOR_BGRA2RGBA),(691,1430),interpolation=cv2.INTER_AREA) for _,(n,_) in steps]; pl=[C.pill(l,72) for _,(_,l) in steps]; card=C.logo_card()
    o=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','veryfast','-crf','18','-maxrate','10M','-bufsize','20M','-pix_fmt','yuv420p',tmp],stdin=subprocess.PIPE)
    for i,fr in zip(range(int(T*FPS)),frames()):
        t=i/FPS
        if t>=TE: o.stdin.write(card.tobytes()); continue
        f=fr.copy(); c=next((k for k in range(len(caps)-1,-1,-1) if caps[k][0]-.03<=t),None); w=None
        if c is not None and t<tp:
            if c not in wi: s=caps[c][1].upper(); wi[c]=C.txt(s,140,C.R.ORANGE if norm(s).endswith('tier') or norm(s) in('s','a','b','f','trampoline','upper','chest') else C.R.WHITE,980)
            w=wi[c]
        cv=next((z for z in covers if z[0]<=t<z[1]),None)
        draw(f,t,placed,None if cv else w,hook if t<hook_end else None)
        if cv:
            u=1+.5*(1-C.ease((t-cv[0])/.16))
            for im,y in zip(cv[2],(600,800)): C.put(f,cv2.resize(im,None,fx=u,fy=u) if u>1.01 else im,W/2,y)
        if t>=tp:
            k=C.ease((t-tp)/.4); soft=cv2.resize(cv2.GaussianBlur(cv2.resize(f,(W//4,H//4),interpolation=cv2.INTER_AREA),(0,0),5),(W,H)); f=cv2.addWeighted(f,1-k,cv2.convertScaleAbs(soft,alpha=.45),k,0); j=int(t>=steps[1][0]); C.put(f,scr[j],W/2,1025+(1-k)*1500); C.put(f,pl[j],W/2,215,min(1,(t-steps[j][0])/.2))
        o.stdin.write(f.tobytes())
    o.stdin.close(); o.wait()
    ins=[]; fc=''
    for i,(s,a,b) in enumerate(cuts): ins+=['-i',str(D/'clips'/f'{s}.mp4')]; fc+=f'[{i+1}:a]atrim={a}:{b},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-15:TP=-1.5,aresample=48000,afade=t=in:d=0.02,afade=t=out:st={b-a-.04:.2f}:d=0.04[c{i}];'
    n=len(cuts); fc+=''.join(f'[c{i}]' for i in range(n))+f'concat=n={n}:v=0:a=1,apad[v]'; m=['-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','192k','-t',f'{T:.2f}','-movflags','+faststart']; out=D/'videos'/f"{v['id']}.mp4"; vo=out.with_name(out.stem+'-voice.mp4')
    subprocess.run(['ffmpeg','-v','error','-y','-i',tmp,*ins,'-filter_complex',fc+';[v]alimiter=limit=0.95[a]',*m,str(vo)],check=True)
    subprocess.run(['ffmpeg','-v','error','-y','-i',tmp,*ins,'-stream_loop','-1','-i',str(ROOT/'batch1'/v['music']),'-filter_complex',fc+f";[{n+1}:a]volume=0.16,afade=t=out:st={T-.7:.2f}:d=0.7[m];[v][m]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[a]",*m,str(out)],check=True)
    for q in(out,vo):
        e=subprocess.run(['ffmpeg','-i',str(q),'-af','volumedetect','-f','null','-'],capture_output=True,text=True).stderr; mv=float(e.split('mean_volume:')[1].split('dB')[0]); assert mv>-30; print(q.name,f'{T:.1f}s',mv,'dB')
A=sys.argv[1:]; still=None
if '--still' in A: i=A.index('--still'); still=A[i+1]; del A[i:i+2]
for v in json.load(open(D/'tiers.json')):
    if not A or v['id'] in A: build(v,still)
