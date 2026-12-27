"""Free fix (Dec 26, 2026): in incline-rep-shorts the arms glowed too and read as biceps. Keeps the glow on the upper chest only."""
import cv2, numpy as np, subprocess
src='anatomy/ai/incline-rep-shorts.mp4'; out='anatomy/ai/incline-rep-chest.mp4'
c=cv2.VideoCapture(src); fps=c.get(5); W,H=720,1280
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(fps),'-i','-','-c:v','libx264','-crf','14','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
k=720/640
poly=np.array([[186,482],[196,462],[232,448],[268,444],[300,447],[322,458],[338,478],[330,496],[300,486],[262,494],[225,500],[192,498]],np.float32)*k
keep=np.zeros((H,W),np.uint8); cv2.fillPoly(keep,[poly.astype(np.int32)],255); keep=cv2.GaussianBlur(keep,(0,0),6).astype(np.float32)/255
while True:
    ok,f=c.read()
    if not ok: break
    g=f.astype(np.float32); warm=np.clip((g[:,:,2]-g[:,:,0]*0.96)/38,0,1); warm[900:]=0
    warm=cv2.GaussianBlur(warm,(0,0),1.5)*(1-keep)
    y=g[:,:,1]*.75+g[:,:,2]*.1+g[:,:,0]*.15; y=np.minimum(y*0.98,205)
    grey=np.dstack([y*1.10,y*1.0,y*0.965]); a=warm[...,None]
    p.stdin.write(np.clip(g*(1-a)+grey*a,0,255).astype(np.uint8).tobytes())
p.stdin.close(); p.wait()
