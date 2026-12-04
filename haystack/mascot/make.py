import math, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H,FPS,N=1080,1920,30,78
F='/home/claude/overload-media/haystack/fonts/InterDisplay-'
fb=ImageFont.truetype(F+'ExtraBold.otf',96); fbig=ImageFont.truetype(F+'ExtraBold.otf',170); fs=ImageFont.truetype(F+'SemiBold.otf',34)
random.seed(7)
# background: warm sunset gradient + field
bg=Image.new('RGB',(W,H))
d=ImageDraw.Draw(bg)
for y in range(H):
    t=y/H
    c=(int(255-60*t),int(176-90*t),int(90+20*t)) if y<1250 else (int(120-30*(y-1250)/670),int(150-40*(y-1250)/670),int(60-20*(y-1250)/670))
    d.line([(0,y),(W,y)],fill=c)
d.ellipse([W-430,700,W-90,1040],fill=(255,214,120))  # sun behind
straws=[(random.uniform(-1,1),random.uniform(0.05,1),random.uniform(-0.5,0.5)) for _ in range(140)]
def stack(img,cx,base,s,blink,mouth,tilt):
    L=Image.new('RGBA',(W,H),(0,0,0,0)); g=ImageDraw.Draw(L)
    w,h=360*s,430*s
    pts=[(cx+w*math.cos(a),base-h*math.sin(a)) for a in [i*math.pi/60 for i in range(61)]]
    g.polygon(pts+[(cx-w,base),(cx+w,base)],fill=(222,170,64))
    for u,v,dx in straws:
        x=cx+u*w*0.95*math.sqrt(max(0,1-(v*0.9)**2)); y=base-v*h*0.92
        g.line([(x,y),(x+dx*60*s,y+70*s)],fill=(176,124,36),width=int(6*s))
    for k in range(-3,4):  # tufts on top
        x=cx+k*40*s; g.line([(x,base-h+10*s),(x+k*12*s,base-h-70*s)],fill=(232,186,80),width=int(9*s))
    ey=base-h*0.58
    for sx in(-1,1):
        ex=cx+sx*120*s
        if blink: g.line([(ex-55*s,ey),(ex+55*s,ey)],fill=(40,25,10),width=int(10*s))
        else:
            g.ellipse([ex-62*s,ey-72*s,ex+62*s,ey+72*s],fill='white',outline=(60,40,10),width=int(6*s))
            g.ellipse([ex-26*s+sx*8*s,ey-20*s,ex+26*s+sx*8*s,ey+32*s],fill=(25,20,15))
            g.ellipse([ex-8*s+sx*8*s,ey-12*s,ex+6*s+sx*8*s,ey+2*s],fill='white')
    my=base-h*0.3
    g.ellipse([cx-70*s,my-10*s-mouth*45*s,cx+70*s,my+20*s+mouth*45*s],fill=(110,30,30),outline=(60,25,10),width=int(6*s))
    for sx in(-1,1): g.ellipse([cx+sx*210*s-40*s,my-40*s,cx+sx*210*s+40*s,my],fill=(240,140,110))
    L=L.rotate(tilt,center=(cx,base),resample=Image.BICUBIC)
    sh=Image.new('RGBA',(W,H),(0,0,0,0)); ImageDraw.Draw(sh).ellipse([cx-w*1.05,base-30,cx+w*1.05,base+40],fill=(0,0,0,90))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14))); img.alpha_composite(L)
def bubble(img,text,font,y,pop):
    g=ImageDraw.Draw(img); lines=text.split('\n')
    bw=max(g.textlength(l,font=font) for l in lines)+120; lh=font.size*1.15; bh=lh*len(lines)+90
    sc=min(1,0.5+pop); bw*=sc; bh*=sc
    x0,y0=W/2-bw/2,y-bh/2
    g.rounded_rectangle([x0,y0,x0+bw,y0+bh],radius=60,fill='white',outline=(40,30,20),width=8)
    g.polygon([(W/2-40,y0+bh-4),(W/2+40,y0+bh-4),(W/2+10,y0+bh+70)],fill='white')
    g.line([(W/2-40,y0+bh),(W/2+10,y0+bh+70),(W/2+40,y0+bh)],fill=(40,30,20),width=8)
    if sc>=1:
        for i,l in enumerate(lines):
            tw=g.textlength(l,font=font); g.text((W/2-tw/2,y0+45+i*lh),l,font=font,fill=(30,25,20))
for f in range(N):
    img=bg.copy().convert('RGBA')
    s=1.0+0.35*max(0,1-f/6)*math.cos(f*1.2)   # slam-in squash on frame one
    bob=8*math.sin(f/4)
    talk = (15<=f<34) or (42<=f<56)
    mouth=abs(math.sin(f*0.9)) if talk else 0.15
    tilt=4*math.sin(f/7) if f>=40 else 0
    stack(img,W/2,1540+bob,s,f in(36,37,38),mouth,tilt)
    if f<40: bubble(img,'Adventist and\nsingle?',fb,560,1)
    else: bubble(img,'WAIT.',fbig,560,(f-40)/3)
    g=ImageDraw.Draw(img); t='App Store: Haystack Adventist Dating'; tw=g.textlength(t,font=fs)
    g.rounded_rectangle([W/2-tw/2-30,1700,W/2+tw/2+30,1770],radius=35,fill=(255,255,255,235)); g.text((W/2-tw/2,1712),t,font=fs,fill=(40,40,40))
    img.convert('RGB').save(f'/tmp/mascot/f{f:03d}.png')
