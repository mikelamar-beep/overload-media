import subprocess, numpy as np, soundfile as sf, os
from kokoro_onnx import Kokoro
src=open('/home/claude/mascot/make.py').read().split('for f in range(N):')[0]
exec(src)
from PIL import ImageFont
SR=24000; wd='/tmp/tr5'; os.makedirs(wd,exist_ok=True)
k=Kokoro('/home/claude/tts/kokoro.onnx','/home/claude/tts/voices.bin')
L=[("You want someone who keeps Sabbath,","You want someone\nwho keeps Sabbath",4),("who won't laugh at your veggie meat,","who won't laugh at\nyour veggie meat",-5),("and is serious about marriage.","and is serious\nabout marriage.",0),("Find them on Haystack.","Find them on\nHaystack.",0)]
clips=[]
for i,(t,_,_) in enumerate(L):
    a,_=k.create(t,voice='af_heart',speed=1.1,lang='en-us'); sf.write(f'{wd}/r{i}.wav',a,SR)
    subprocess.run(['ffmpeg','-v','error','-y','-i',f'{wd}/r{i}.wav','-af','silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.03,apad=pad_dur=0.06','-ar',str(SR),'-ac','1',f'{wd}/l{i}.wav'],check=True)
    clips.append(sf.read(f'{wd}/l{i}.wav')[0])
st=[];t=0.1
for c in clips: st.append(t); t+=len(c)/SR+0.25
T=t+0.3; vo=np.zeros(int(T*SR)+10)
for s,c in zip(st,clips): vo[int(s*SR):int(s*SR)+len(c)]+=c
sf.write(f'{wd}/vo.wav',vo,SR)
NF=int(T*FPS); env=[np.sqrt(np.mean(vo[int(f/FPS*SR):int((f+1)/FPS*SR)]**2)) for f in range(NF)]; mx=max(env)
os.makedirs(f'{wd}/body',exist_ok=True)
for f in range(NF):
    tt=f/FPS; i=max([j for j in range(len(st)) if tt>=st[j]] or [0])
    img=bg.copy().convert('RGBA'); mouth=min(1,env[f]/mx*1.5) if env[f]>mx*0.08 else 0.12
    stack(img,W/2,1560+6*math.sin(f/5),1.0,(f%75) in(0,1,2),mouth,L[i][2])
    bubble(img,L[i][1],ImageFont.truetype(F+'ExtraBold.otf',84),540,(tt-st[i])*8 if i else 1)
    g=ImageDraw.Draw(img); s='App Store: Haystack Adventist Dating'; tw=g.textlength(s,font=fs)
    g.rounded_rectangle([W/2-tw/2-30,1700,W/2+tw/2+30,1770],radius=35,fill=(255,255,255,235)); g.text((W/2-tw/2,1712),s,font=fs,fill=(40,40,40))
    img.convert('RGB').save(f'{wd}/body/f{f:04d}.png',compress_level=1)
print(round(T,2))
