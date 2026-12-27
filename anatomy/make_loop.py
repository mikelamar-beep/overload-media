"""Seamless rep loops (Dec 26, 2026). Veo clips finish the rep, then start another for the last few frames and snap back to frame 0.
This cuts at the still point that ends the rep, eases the last frames onto frame 0 with optical flow, and writes every source
frame exactly once at 30 fps (24 fps clip -> 1.25x speed), so nothing is repeated or skipped.
    python3 anatomy/make_loop.py <rep name> ...   -> anatomy/ai/<rep>-loop.mp4   (run it on every new rep before using it)"""
import cv2, numpy as np, subprocess, sys
AI='anatomy/ai/'; K=16
dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); g=lambda f: cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)
sm=lambda f: cv2.GaussianBlur(f,(0,0),3)
def between(a,b,t,ab,ba):
    h,w=a.shape[:2]; y,x=np.mgrid[0:h,0:w].astype(np.float32)
    A=cv2.remap(a,x-ab[...,0]*t,y-ab[...,1]*t,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); B=cv2.remap(b,x-ba[...,0]*(1-t),y-ba[...,1]*(1-t),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return cv2.addWeighted(A,1-t,B,t,0)
def read(p):
    c=cv2.VideoCapture(p); F=[]
    while True:
        ok,f=c.read()
        if not ok: return F
        F.append(f)
EASE={'hammer-rep-shorts':{34:(.12,.35,.66),35:(.5,)}}   # turns that snap: in-between frames added after these source frames
def main(n):
    F=read(AI+n+'.mp4'); s=[cv2.resize(g(f),(360,640),interpolation=cv2.INTER_AREA) for f in F]
    d=np.array([cv2.absdiff(s[i],s[i+1]).mean() for i in range(len(s)-1)]); lo=int(len(F)*.8)
    e=lo+int(np.argmin(np.convolve(d[lo:],np.ones(3)/3,'same')[:-1]))      # still point after the rep
    out=[]
    for i in range(e+1):
        k=i-(e-K)
        if k<=0: out.append(F[i]); continue
        t=k/(K+1); t=t*t*(3-2*t); ab,ba=sm(dis.calc(g(F[i]),g(F[0]),None)),sm(dis.calc(g(F[0]),g(F[i]),None)); out.append(between(F[i],F[0],t,ab,ba))
    out=out[:-2]
    for j in sorted(EASE.get(n,{}),reverse=True):
        ab,ba=sm(dis.calc(g(F[j]),g(F[j+1]),None)),sm(dis.calc(g(F[j+1]),g(F[j]),None)); out[j+1:j+1]=[between(F[j],F[j+1],t,ab,ba) for t in EASE[n][j]]
    h,w=F[0].shape[:2]; o=AI+n+'-loop.mp4'
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r','30','-i','-','-c:v','libx264','-crf','13','-pix_fmt','yuv420p',o],stdin=subprocess.PIPE)
    for f in out: p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait()
    s=[cv2.resize(g(f),(360,640),interpolation=cv2.INTER_AREA) for f in out]; st=[cv2.absdiff(s[i],s[(i+1)%len(s)]).mean() for i in range(len(s))]
    print(n,'rep ends at',e,'| frames',len(out),f'({len(out)/30:.1f}s) | seam step {st[-1]:.2f}, median {np.median(st):.2f} | around seam',' '.join('%.1f'%x for x in st[-18:]+st[:6]))
for n in sys.argv[1:]: main(n)
