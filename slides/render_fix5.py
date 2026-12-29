"""One-off Instagram carousel test (Dec 29, 2026): "Same weight for months? Save these 5 fixes."
7 slides, 1080x1350 (4:5), real gym stills from library/clips.json plus real app screens on a phone.
Usage: CLIPS=/tmp/mk/clips python3 slides/render_fix5.py  -> slides/fix5/1.jpg .. 7.jpg
"""
import os, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "fix5"); CLIPS = os.environ.get("CLIPS", "/tmp/mk/clips")
W, H, M = 1080, 1350, 72
PH = 900  # photo height: the lifter stays above the text
OR, WH, GR = (255, 106, 0), (255, 255, 255), (196, 200, 206)
def F(w, s): return ImageFont.truetype(os.path.join(ROOT, "haystack", "fonts", f"InterDisplay-{w}.otf"), s)

def still(cid, t, cx=0.5, dark=0.9):
    p = f"/tmp/fix5_{cid}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", f"{CLIPS}/{cid}.mp4", "-frames:v", "1", p], check=True)
    im = Image.open(p).convert("RGB"); s = PH / im.height
    im = im.resize((round(im.width * s), PH), Image.LANCZOS); x = int((im.width - W) * cx)
    bg = Image.new("RGB", (W, H), (9, 10, 12)); bg.paste(im.crop((x, 0, x + W, PH)), (0, 0)); im = bg.filter(ImageFilter.UnsharpMask(2, 60, 2))
    return ImageEnhance.Brightness(ImageEnhance.Color(im).enhance(0.8)).enhance(dark)

def shade(im, top, full=255):
    """Dark gradient from `top` down so the text always reads."""
    g = Image.new("L", (1, H), 0)
    for y in range(H): g.putpixel((0, y), int(full * min(1, max(0, (y - top) / 300))))
    im.paste(Image.new("RGB", (W, H), (9, 10, 12)), (0, 0), g.resize((W, H))); return im

def lines(d, y, rows, font, fill, lh):
    for r in rows:
        assert d.textlength(r, font=font) <= W - 2 * M, r
        d.text((M, y), r, font=font, fill=fill); y += lh
    return y

def foot(d, n):
    f = F("SemiBold", 30); d.text((M, H - 78), "@overloadlifts", font=f, fill=GR)
    t = f"{n}/7"; d.text((W - M - d.textlength(t, font=f), H - 78), t, font=f, fill=GR)

def tip(n, im, head, body, src=None, y=755):
    shade(im, y - 170); d = ImageDraw.Draw(im)
    d.text((M, y - 140), str(n - 1), font=F("ExtraBold", 150), fill=OR)
    y = lines(d, y + 25, head, F("ExtraBold", 88), WH, 98) + 18
    y = lines(d, y, body, F("Medium", 43), (228, 230, 234), 58)
    if src: d.text((M, H - 128), src, font=F("Medium", 28), fill=GR)
    foot(d, n); im.save(f"{OUT}/{n}.jpg", quality=94)

def phone(name, h):
    p = Image.open(os.path.join(ROOT, "tools/appscreens/incline", f"phone-{name}.png")).convert("RGBA")
    return p.resize((round(p.width * h / p.height), h), Image.LANCZOS)

def glow():
    bg = Image.new("RGB", (W, H), (9, 10, 12)); g = Image.new("L", (W, H), 0)
    ImageDraw.Draw(g).ellipse((140, 420, 940, 1300), fill=95)
    bg.paste(Image.new("RGB", (W, H), OR), (0, 0), g.filter(ImageFilter.GaussianBlur(170))); return bg

os.makedirs(OUT, exist_ok=True)
# 1 hook
im = shade(still("23944", 6.0, 0.73, 1.15), 560); d = ImageDraw.Draw(im)
y = lines(d, 800, ["Same weight", "for months?"], F("ExtraBold", 142), WH, 146)
lines(d, y + 22, ["Save these 5 fixes."], F("ExtraBold", 72), OR, 80); foot(d, 1); im.save(f"{OUT}/1.jpg", quality=94)
# 2 double progression
tip(2, still("100543", 1.2, 0.5, 0.8), ["Add reps first.", "Then weight."],
    ["Same weight, a rep or two more each week.", "At the top of your rep range on every set?", "Go up, drop your reps, and build again."])
# 3 rest
tip(3, still("23458", 12, 0.5, 1.15), ["Rest longer on", "your big lifts."],
    ["3 minutes between sets beat 1 minute for", "both strength and muscle in trained men."], "Schoenfeld et al., 2016")
# 4 weekly sets
tip(4, still("100550", 2, 0.35, 0.85), ["Count your", "weekly sets."],
    ["Build toward 10+ hard sets per muscle.", "People doing 10+ grew more, on average,", "than people doing fewer than 5."], "Schoenfeld, Ogborn & Krieger, 2017 (review of 15 studies)")
# 5 smaller jumps
tip(5, still("23652", 7, 0.5, 1.0), ["Make smaller", "jumps."],
    ["Keep missing reps after adding 10 lb?", "Add 5 instead. Small plates still count."])
# 6 log it
im = glow(); d = ImageDraw.Draw(im); d.text((M, 60), "5", font=F("ExtraBold", 150), fill=OR)
d.text((M + 130, 72), "Write down", font=F("ExtraBold", 80), fill=WH); d.text((M + 130, 158), "every set.", font=F("ExtraBold", 80), fill=WH)
d.text((M, 278), "You can't beat a number you don't remember.", font=F("Medium", 43), fill=(228, 230, 234))
p = phone("set", 890); im.paste(p, ((W - p.width) // 2, 362), p); foot(d, 6); im.save(f"{OUT}/6.jpg", quality=94)
# 7 app
im = glow(); d = ImageDraw.Draw(im)
def mid(y, t, f, c): d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=c)
mid(62, "Beat last week.", F("ExtraBold", 100), WH); mid(172, "Every week.", F("ExtraBold", 100), OR)
a, b = phone("progress", 800), phone("recovery", 800); x = (W - a.width - b.width - 50) // 2
im.paste(a, (x, 322), a); im.paste(b, (x + a.width + 50, 322), b)
mid(1150, "Overload: Gym Workout Planner", F("ExtraBold", 50), WH); mid(1218, "Free to download on the App Store. Link in bio.", F("Medium", 35), GR)
im.save(f"{OUT}/7.jpg", quality=94)
s = Image.new("RGB", (4 * 540, 2 * 675))
for i in range(7): s.paste(Image.open(f"{OUT}/{i+1}.jpg").resize((540, 675)), (i % 4 * 540, i // 4 * 675))
s.save("/tmp/fix5_sheet.jpg")
