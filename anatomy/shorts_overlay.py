import cv2,numpy as np,sys,subprocess
src,still,out=sys.argv[1:4]; OCC=int(sys.argv[4]) if len(sys.argv)>4 else 0
cap=cv2.VideoCapture(src); fps=cap.get(5)
frames=[]
while True:
    ok,f=cap.read()
    if not ok: break
    frames.append(f)
f0=frames[0]; H,W=f0.shape[:2]; s=cv2.imread(still)
gray=lambda x: cv2.cvtColor(x,cv2.COLOR_BGR2GRAY).astype(np.float32)
w=np.eye(2,3,dtype=np.float32)
_,w=cv2.findTransformECC(gray(f0),gray(s),w,cv2.MOTION_AFFINE,(3,200,1e-5))
s=cv2.warpAffine(s,w,(W,H),flags=cv2.INTER_LINEAR+cv2.WARP_INVERSE_MAP)
diff=cv2.absdiff(f0,s).max(2); dark=cv2.cvtColor(s,cv2.COLOR_BGR2GRAY)<70
m=((diff>25)&dark).astype(np.uint8)
n,lab,st,_=cv2.connectedComponentsWithStats(m); keep=np.zeros_like(m)
for i in range(1,n):
    if st[i,4]>800: keep[lab==i]=1
keep=cv2.morphologyEx(keep,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8)); keep=cv2.dilate(keep,np.ones((5,5),np.uint8))
ys,xs=np.where(keep); x0,x1,y0,y1=max(xs.min()-60,0),min(xs.max()+60,W),max(ys.min()-60,0),min(ys.max()+60,H)
mask=cv2.GaussianBlur(keep.astype(np.float32),(7,7),0)
ref=gray(f0)[y0:y1,x0:x1]
p=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(fps),'-i','-','-c:v','libx264','-crf','14','-preset','veryfast','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
wp=np.eye(2,3,dtype=np.float32); res=[]
for f in frames:
    try: _,wp=cv2.findTransformECC(ref,gray(f)[y0:y1,x0:x1],wp,cv2.MOTION_EUCLIDEAN,(3,100,1e-4))
    except cv2.error: pass
    # wp maps ref coords -> frame coords offset; build full-frame warp
    M=wp.copy(); M[0,2]+=x0-(M[0,0]*x0+M[0,1]*y0); M[1,2]+=y0-(M[1,0]*x0+M[1,1]*y0)
    sw=cv2.warpAffine(s,M,(W,H),flags=cv2.INTER_LINEAR+cv2.WARP_INVERSE_MAP)
    mw=cv2.warpAffine(mask,M,(W,H),flags=cv2.INTER_LINEAR+cv2.WARP_INVERSE_MAP)
    f0w=cv2.warpAffine(f0,M,(W,H),flags=cv2.INTER_LINEAR+cv2.WARP_INVERSE_MAP)
    occ=(cv2.absdiff(f,f0w).max(2)>70).astype(np.uint8)*OCC
    occ=cv2.morphologyEx(occ,cv2.MORPH_OPEN,np.ones((7,7),np.uint8))
    occ=cv2.GaussianBlur(cv2.dilate(occ,np.ones((9,9),np.uint8)).astype(np.float32),(9,9),0)
    res.append((round(float(M[0,2]),1),round(float(M[1,2]),1),round(float((occ*mw).sum()))))
    a=(mw*(1-occ))[...,None]
    p.stdin.write((sw*a+f*(1-a)).astype(np.uint8).tobytes())
p.stdin.close(); p.wait(); print(res[::10])
