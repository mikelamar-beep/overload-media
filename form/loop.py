#!/usr/bin/env python3
"""Turn a one-way Flow clip (bottom to top) into a seamless up-and-down loop at 30 fps.
  python3 form/loop.py src.mp4 out.mp4 first last up_rate down_rate   (rates = source frames per output frame)"""
import sys,subprocess,cv2,numpy as np
src,out=sys.argv[1:3]; a,b=map(int,sys.argv[3:5]); up,dn=map(float,sys.argv[5:7])
c=cv2.VideoCapture(src); F=[]
while (r:=c.read())[0]: F.append(r[1])
H,W=F[0].shape[:2]; G=[cv2.cvtColor(f,cv2.COLOR_BGR2GRAY) for f in F]; dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); gx,gy=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32)); memo={}
def at(t):
    i=int(t); k=t-i
    if k<.02: return F[i]
    if k>.98: return F[i+1]
    if i not in memo: memo[i]=(dis.calc(G[i],G[i+1],None),dis.calc(G[i+1],G[i],None))
    f,g=memo[i]; w=lambda im,fl,s: cv2.remap(im,gx+fl[...,0]*s,gy+fl[...,1]*s,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return cv2.addWeighted(w(F[i],g,k),1-k,w(F[i+1],f,1-k),k,0)
n=round((b-a)/up); m=round((b-a)/dn)
T=[a+(b-a)*i/n for i in range(n)]+[b-(b-a)*i/m for i in range(m)]
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-crf','14','-preset','fast','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
O=[at(t) for t in T]
for f in O: p.stdin.write(f.tobytes())
p.stdin.close(); p.wait()
d=[float(cv2.absdiff(O[i],O[(i+1)%len(O)]).mean()) for i in range(len(O))]
print(out,len(O),'frames',round(len(O)/30,2),'s | seam step',round(d[-1],2),'top step',round(d[n-1],2),'median',round(float(np.median(d)),2),'max',round(max(d),2))
