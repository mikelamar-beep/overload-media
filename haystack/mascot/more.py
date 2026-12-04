import math, sys, subprocess
src=open('/home/claude/mascot/make.py').read().split('for f in range(N):')[0]
exec(src)
from PIL import ImageDraw, Image, ImageFilter
def face(g,cx,ey,s,blink,mouth,my):
    for sx in(-1,1):
        ex=cx+sx*95*s
        if blink: g.line([(ex-45*s,ey),(ex+45*s,ey)],fill=(40,25,10),width=int(9*s))
        else:
            g.ellipse([ex-50*s,ey-58*s,ex+50*s,ey+58*s],fill='white',outline=(60,40,10),width=int(6*s))
            g.ellipse([ex-21*s,ey-14*s,ex+21*s,ey+26*s],fill=(25,20,15)); g.ellipse([ex-7*s,ey-8*s,ex+5*s,ey+4*s],fill='white')
    g.ellipse([cx-60*s,my-8*s-mouth*38*s,cx+60*s,my+16*s+mouth*38*s],fill=(110,30,30),outline=(60,25,10),width=int(6*s))
    for sx in(-1,1): g.ellipse([cx+sx*175*s-34*s,my-34*s,cx+sx*175*s+34*s,my],fill=(240,140,110))
def shadow(img,cx,base,w):
    sh=Image.new('RGBA',(W,H),(0,0,0,0)); ImageDraw.Draw(sh).ellipse([cx-w,base-30,cx+w,base+40],fill=(0,0,0,90))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
random.seed(3)
bits=[(random.uniform(-1,1),random.uniform(0,1)) for _ in range(90)]
def bowl(img,cx,base,s,blink,mouth,tilt):
    shadow(img,cx,base,420*s); L=Image.new('RGBA',(W,H),(0,0,0,0)); g=ImageDraw.Draw(L)
    top=base-300*s
    # haystack pile (chips, beans, lettuce, cheese, tomato) above the bowl rim
    g.ellipse([cx-330*s,top-230*s,cx+330*s,top+60*s],fill=(214,170,80))          # chips layer
    g.ellipse([cx-280*s,top-250*s,cx+280*s,top-20*s],fill=(120,70,40))           # beans
    g.ellipse([cx-250*s,top-300*s,cx+250*s,top-80*s],fill=(120,190,80))          # lettuce
    for u,v in bits:
        x=cx+u*230*s; y=top-120*s-v*200*s
        g.rectangle([x,y,x+38*s,y+10*s],fill=(250,170,40))                       # cheese shreds
    for k in range(-2,3): g.ellipse([cx+k*85*s-26*s,top-320*s+abs(k)*30*s,cx+k*85*s+26*s,top-268*s+abs(k)*30*s],fill=(220,50,40))
    for k in range(-3,4): g.polygon([(cx+k*80*s,top-40*s),(cx+k*80*s+50*s,top-150*s),(cx+k*80*s+90*s,top-30*s)],fill=(232,190,90),outline=(190,140,50))
    # bowl with face
    g.chord([cx-380*s,top-260*s,cx+380*s,base+20*s],0,180,fill=(250,248,240),outline=(70,60,50),width=int(8*s))
    g.line([(cx-380*s,top-120*s+120*s),(cx+380*s,top)],fill=(70,60,50),width=int(8*s))
    face(g,cx,top+90*s,s,blink,mouth,top+200*s)
    img.alpha_composite(L.rotate(tilt,center=(cx,base),resample=Image.BICUBIC))
def needle(img,cx,base,s,blink,mouth,tilt,rise):
    shadow(img,cx,base,390*s); L=Image.new('RGBA',(W,H),(0,0,0,0)); g=ImageDraw.Draw(L)
    w,h=380*s,330*s
    # needle character rising out of the hay (drawn first, hay covers its bottom)
    ny=base-h-rise
    nw=120*s
    g.rounded_rectangle([cx-nw,ny-430*s,cx+nw,ny+260*s],radius=nw,fill=(205,212,222),outline=(70,80,95),width=int(7*s))
    g.ellipse([cx-34*s,ny-400*s,cx+34*s,ny-290*s],fill=(255,190,110),outline=(70,80,95),width=int(6*s))   # the needle's eye
    g.line([(cx-70*s,ny-380*s),(cx-70*s,ny+120*s)],fill=(245,248,255),width=int(14*s))                    # shine
    face(g,cx,ny-170*s,s*0.85,blink,mouth,ny-60*s)
    wave=math.sin(rise/40+mouth*3)*25
    g.line([(cx+nw,ny-80*s),(cx+nw+110*s,ny-200*s-wave)],fill=(70,80,95),width=int(14*s))                  # waving arm
    g.ellipse([cx+nw+90*s,ny-230*s-wave,cx+nw+140*s,ny-180*s-wave],fill=(205,212,222),outline=(70,80,95),width=int(5*s))
    pts=[(cx+w*math.cos(a),base-h*math.sin(a)) for a in [i*math.pi/60 for i in range(61)]]
    g.polygon(pts,fill=(222,170,64))
    for u,v,dx in straws:
        x=cx+u*w*0.95*math.sqrt(max(0,1-(v*0.9)**2)); y=base-v*h*0.92
        g.line([(x,y),(x+dx*60*s,y+70*s)],fill=(176,124,36),width=int(6*s))
    img.alpha_composite(L.rotate(tilt,center=(cx,base),resample=Image.BICUBIC))
def render(kind,out,lines):
    import os; os.makedirs(f'/tmp/m_{kind}',exist_ok=True)
    for f in range(N):
        img=bg.copy().convert('RGBA')
        s=1.0+0.35*max(0,1-f/6)*math.cos(f*1.2); bob=8*math.sin(f/4)
        talk=(15<=f<34) or (42<=f<56); mouth=abs(math.sin(f*0.9)) if talk else 0.15
        tilt=4*math.sin(f/7) if f>=40 else 0; blink=f in(36,37,38)
        if kind=='bowl': bowl(img,W/2,1560+bob,s,blink,mouth,tilt)
        else: needle(img,W/2,1560,1.0,blink,mouth,tilt,min(1,0.55+f/12)*260)
        fm=ImageFont.truetype(F+'ExtraBold.otf',78)
        if f<40: bubble(img,lines[0],fm if max(len(x) for x in lines[0].split(chr(10)))>18 else fb,520,1)
        else: bubble(img,lines[1],fbig if len(lines[1])<8 else fb,520,(f-40)/3)
        g=ImageDraw.Draw(img); t='App Store: Haystack Adventist Dating'; tw=g.textlength(t,font=fs)
        g.rounded_rectangle([W/2-tw/2-30,1700,W/2+tw/2+30,1770],radius=35,fill=(255,255,255,235)); g.text((W/2-tw/2,1712),t,font=fs,fill=(40,40,40))
        img.convert('RGB').save(f'/tmp/m_{kind}/f{f:03d}.png')
render(sys.argv[1],None,[sys.argv[2].replace('|','\n'),sys.argv[3].replace('|','\n')])
