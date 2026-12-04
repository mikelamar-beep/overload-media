import sys, os, glob, math, numpy as np
src=open('/home/claude/mascot/make.py').read().split('for f in range(N):')[0]
exec(src)
V=sys.argv[1]; out=f'/tmp/tr{V}'; os.makedirs(out,exist_ok=True)
intro=sorted(glob.glob('/tmp/pb1/f*.png')); body=sorted(glob.glob('/tmp/body/b*.png'))
TI=len(intro); TR=18
def B(i): return Image.open(body[min(i,len(body)-1)]).convert('RGBA')
def hay(s,blink=False,mouth=0.12,tilt=0,cx=W/2,base=1560):
    L=Image.new('RGBA',(W,H),(0,0,0,0)); stack(L,cx,base,s,blink,mouth,tilt); return L
def ease(x): x=max(0,min(1,x)); return x*x*(3-2*x)
n=0
def save(img):
    global n; img.convert('RGB').save(f'{out}/f{n:04d}.png',compress_level=1); n+=1
cart_bg=bg.convert('RGBA')
if V in('1','2','3'):
    for p in intro: save(Image.open(p))
    for i in range(len(body)):
        f=i; img=B(i)
        if V=='1':
            if f<TR:   # cartoon world dissolves away while the haystack shrinks into the corner
                k=ease(f/TR); base=Image.blend(cart_bg,img,k)
                s=1-0.68*k; cx=W/2+(W*0.32)*k; by=1560+(1770-1560)*k
                base.alpha_composite(hay(s,cx=cx,base=by)); save(base); continue
            blink=(f%70) in(0,1,2); nod=4*math.sin(f/5) if (f%78)<12 else 0
            img.alpha_composite(hay(0.32,blink,0.12,nod,cx=W/2+W*0.32,base=1770+2*math.sin(f/6))); save(img)
        elif V=='2':
            T2=24
            if f<T2:   # haystack holds up a frame with the footage playing in it, then we zoom through it
                k=ease(f/T2); base=cart_bg.copy(); base.alpha_composite(hay(1.0,base=1560+260*k))
                sc=0.36+0.64*ease((f-6)/(T2-6)) if f>=6 else 0.36*ease(f/6+0.01)
                fw,fh=int(W*sc),int(H*sc); cy=900+(H/2-900)*ease((f-6)/(T2-6))
                if fw>20:
                    win=img.resize((fw,fh)); bx,by=int(W/2-fw/2),int(cy-fh/2)
                    g=ImageDraw.Draw(base); pad=max(4,int(22*(1-sc)+6))
                    g.rounded_rectangle([bx-pad,by-pad,bx+fw+pad,by+fh+pad],radius=30,fill=(120,80,40))
                    base.alpha_composite(win,(bx,by))
                save(base); continue
            save(img)
        elif V=='3':
            T3=16
            if f<T3:   # rush toward the haystack's mouth, a circle opens and reveals the footage
                k=f/T3; mx,my=W/2,1560-430*0.3
                z=1+1.2*ease(k); cart=Image.open(intro[-1]).convert('RGBA')
                cz=cart.resize((int(W*z),int(H*z))); ox=int(mx*z-mx); oy=int(my*z-my); cart=cz.crop((ox,oy,ox+W,oy+H))
                r=int(2300*ease((k-0.15)/0.85)); m=Image.new('L',(W,H),0); ImageDraw.Draw(m).ellipse([mx-r,my-r,mx+r,my+r],fill=255)
                cart.paste(img,(0,0),m); g=ImageDraw.Draw(cart)
                if r>0: g.ellipse([mx-r,my-r,mx+r,my+r],outline=(40,25,10),width=14)
                save(cart); continue
            save(img)
print(V,n)
