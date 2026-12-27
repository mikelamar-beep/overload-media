"""Puts each captured app screen in a phone (1206x2622 screen + bezel)."""
import glob, os
from PIL import Image, ImageDraw, ImageFont
D=os.path.dirname(os.path.abspath(__file__)); F=os.path.join(D,'../../haystack/fonts/InterDisplay-ExtraBold.otf')
SW,SH,B=1206,2622,44; W,H=SW+2*B+16,SH+2*B; S=2
def rr(d,b,r,f): d.rounded_rectangle([x*S for x in b],r*S,fill=f)
frame=Image.new('RGBA',(W*S,H*S),(0,0,0,0)); d=ImageDraw.Draw(frame)
for b in ((0,520,14,620),(0,700,14,900),(0,940,14,1140),(W-14,760,W,1070)): rr(d,b,6,(120,126,134,255))
rr(d,(8,0,W-8,H),214,(176,182,190,255)); rr(d,(14,6,W-14,H-6),208,(92,98,106,255)); rr(d,(22,14,W-22,H-14),200,(6,7,8,255))
frame=frame.resize((W,H),Image.LANCZOS)
mask=Image.new('L',(SW*S,SH*S),0); ImageDraw.Draw(mask).rounded_rectangle((0,0,SW*S-1,SH*S-1),168*S,fill=255); mask=mask.resize((SW,SH),Image.LANCZOS)
for p in glob.glob(D+'/*/*.png'):
    n=os.path.basename(p)
    if n.startswith('phone-'): continue
    im=Image.open(p).convert('RGB'); s=Image.new('RGB',(SW,SH),im.getpixel((3,3))); s.paste(im,(0,SH-im.height)); q=ImageDraw.Draw(s)
    if n=='recovery.png': q.rectangle((0,0,SW,SH-im.height),fill=(14,16,18))
    q.text((210,92),'9:41',font=ImageFont.truetype(F,52),fill=(255,255,255),anchor='mm'); q.rounded_rectangle((415,36,791,146),55,fill=(0,0,0))
    q.rounded_rectangle((960,72,1036,110),12,outline=(255,255,255),width=4); q.rounded_rectangle((967,79,1024,103),6,fill=(255,255,255)); q.rounded_rectangle((1040,84,1046,98),3,fill=(255,255,255))
    q.rounded_rectangle((393,SH-26,813,SH-12),7,fill=(235,235,235))
    o=frame.copy(); o.paste(s,(B+8,B),mask); o.resize((W*3//5,H*3//5),Image.LANCZOS).save(os.path.join(os.path.dirname(p),'phone-'+n))
