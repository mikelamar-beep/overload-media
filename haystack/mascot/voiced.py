import sys, subprocess, numpy as np, soundfile as sf, os
from kokoro_onnx import Kokoro
src=open('/home/claude/mascot/make.py').read().split('for f in range(N):')[0]
exec(src)
voice,semi,speed,tag=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),sys.argv[4]
k=Kokoro('/home/claude/tts/kokoro.onnx','/home/claude/tts/voices.bin')
wd=f'/tmp/v_{tag}'; os.makedirs(wd,exist_ok=True)
def say(text,name):
    a,sr=k.create(text,voice=voice,speed=speed,lang='en-us'); sf.write(f'{wd}/{name}_raw.wav',a,sr)
    r=2**(semi/12)
    subprocess.run(['ffmpeg','-v','error','-y','-i',f'{wd}/{name}_raw.wav','-af',f'asetrate={sr}*{r},aresample=24000,atempo={1/r*1.05:.4f},silenceremove=start_periods=1:start_threshold=-45dB:stop_periods=1:stop_threshold=-45dB:stop_silence=0.05','-ar','24000','-ac','1',f'{wd}/{name}.wav'],check=True)
    return sf.read(f'{wd}/{name}.wav')
a1,sr=say('Adventist and single?','l1'); a2,_=say('Wait!','l2')
t1=0.05; t2=t1+len(a1)/sr+0.3; end=t2+len(a2)/sr+0.7
total=np.zeros(int(end*sr)+10)
total[int(t1*sr):int(t1*sr)+len(a1)]+=a1; total[int(t2*sr):int(t2*sr)+len(a2)]+=a2
sf.write(f'{wd}/voice.wav',total,sr)
NF=int(end*FPS); sw=int(t2*FPS)
env=[np.sqrt(np.mean(total[int(f/FPS*sr):int((f+1)/FPS*sr)]**2)) for f in range(NF)]
mx=max(env)
for f in range(NF):
    img=bg.copy().convert('RGBA')
    s=1.0+0.35*max(0,1-f/6)*math.cos(f*1.2); bob=8*math.sin(f/4)
    mouth=min(1,env[f]/mx*1.4) if env[f]>mx*0.08 else 0.12
    tilt=4*math.sin(f/7) if f>=sw else 0
    stack(img,W/2,1540+bob,s,f in(sw-4,sw-3,sw-2),mouth,tilt)
    if f<sw: bubble(img,'Adventist and\nsingle?',fb,560,1)
    else: bubble(img,'WAIT.',fbig,560,(f-sw)/3)
    g=ImageDraw.Draw(img); t='App Store: Haystack Adventist Dating'; tw=g.textlength(t,font=fs)
    g.rounded_rectangle([W/2-tw/2-30,1700,W/2+tw/2+30,1770],radius=35,fill=(255,255,255,235)); g.text((W/2-tw/2,1712),t,font=fs,fill=(40,40,40))
    img.convert('RGB').save(f'{wd}/f{f:03d}.png')
print(tag, round(end,2))
