import sys, subprocess, numpy as np, soundfile as sf, os
from kokoro_onnx import Kokoro
src=open('/home/claude/mascot/make.py').read().split('for f in range(N):')[0]
exec(src)
voice,speed,tag=sys.argv[1],float(sys.argv[2]),sys.argv[3]
k=Kokoro('/home/claude/tts/kokoro.onnx','/home/claude/tts/voices.bin')
wd=f'/tmp/w_{tag}'; os.makedirs(wd,exist_ok=True)
LINES=[('Hey. You.','Hey. You.',fbig),('Adventist and single?','Adventist and\nsingle?',fb),("Don't scroll.","DON'T\nSCROLL.",fbig)]
SR=24000
def say(text,i):
    a,sr=k.create(text,voice=voice,speed=speed,lang='en-us'); sf.write(f'{wd}/r{i}.wav',a,sr)
    subprocess.run(['ffmpeg','-v','error','-y','-i',f'{wd}/r{i}.wav','-af','silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.03,apad=pad_dur=0.06','-ar',str(SR),'-ac','1',f'{wd}/l{i}.wav'],check=True)
    return sf.read(f'{wd}/l{i}.wav')[0]
clips=[say(t,i) for i,(t,_,_) in enumerate(LINES)]
starts=[];t=0.12
for c in clips: starts.append(t); t+=len(c)/SR+0.18
end=t+0.55
total=np.zeros(int(end*SR)+10)
for s,c in zip(starts,clips): total[int(s*SR):int(s*SR)+len(c)]+=c
sf.write(f'{wd}/voice.wav',total,SR)
NF=int(end*FPS); sw=[int(s*FPS) for s in starts]
env=[np.sqrt(np.mean(total[int(f/FPS*SR):int((f+1)/FPS*SR)]**2)) for f in range(NF)]; mx=max(env)
for f in range(NF):
    idx=max(i for i in range(len(sw)) if f>=sw[i]) if f>=sw[0] else 0
    img=bg.copy().convert('RGBA')
    s=1.0+0.35*max(0,1-f/6)*math.cos(f*1.2); bob=6*math.sin(f/4)
    mouth=min(1,env[f]/mx*1.5) if env[f]>mx*0.08 else 0.12
    tilt=-6 if idx==2 else (3*math.sin(f/6) if idx==1 else 0)
    stack(img,W/2,1540+bob,s*(1.06 if idx==2 else 1),False,mouth,tilt)
    _,txt,font=LINES[idx]; bubble(img,txt,font,560,1 if idx==0 else (f-sw[idx])/2)
    g=ImageDraw.Draw(img); tt='App Store: Haystack Adventist Dating'; tw=g.textlength(tt,font=fs)
    g.rounded_rectangle([W/2-tw/2-30,1700,W/2+tw/2+30,1770],radius=35,fill=(255,255,255,235)); g.text((W/2-tw/2,1712),tt,font=fs,fill=(40,40,40))
    if f<6 or (sw[2]<=f<sw[2]+4):   # screen shake on the impact and on DON'T SCROLL
        dx,dy=[(18,-12),(-16,10),(12,8),(-8,-6),(5,4),(-2,2)][min(5,f if f<6 else f-sw[2])]
        z=img.resize((int(W*1.05),int(H*1.05)),Image.BICUBIC); ox=(z.width-W)//2+dx; oy=(z.height-H)//2+dy
        img=z.crop((ox,oy,ox+W,oy+H))
    img.convert('RGB').save(f'{wd}/f{f:03d}.png')
print(tag,round(end,2))
