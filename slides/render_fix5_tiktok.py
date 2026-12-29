"""TikTok photo-post version of slides/render_fix5.py: 1080x1920, text kept out of TikTok's right-hand buttons and bottom caption.
Usage: CLIPS=/tmp/mk/clips python3 slides/render_fix5_tiktok.py  -> slides/fix5-tiktok/1.jpg .. 7.jpg
Post ONLY as a Buffer reminder (schedulingType notification): Mike adds a sound in TikTok. An auto-posted photo post is silent.
"""
import os, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "fix5-tiktok"); CLIPS = os.environ.get("CLIPS", "/tmp/mk/clips")
W, H, M, PH, R = 1080, 1920, 72, 1120, 930  # PH photo height; R right edge for text
OR, WH, GR, BD = (255, 106, 0), (255, 255, 255), (196, 200, 206), (228, 230, 234)
def F(w, s): return ImageFont.truetype(os.path.join(ROOT, "haystack", "fonts", f"InterDisplay-{w}.otf"), s)

def still(cid, t, cx, light, top=620):
    p = f"/tmp/fix5tt_{cid}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", f"{CLIPS}/{cid}.mp4", "-frames:v", "1", p], check=True)
    im = Image.open(p).convert("RGB"); im = im.resize((round(im.width * PH / im.height), PH), Image.LANCZOS)
    x = int((im.width - W) * cx); im = im.crop((x, 0, x + W, PH)).filter(ImageFilter.UnsharpMask(2, 60, 2))
    im = ImageEnhance.Brightness(ImageEnhance.Color(im).enhance(0.8)).enhance(light)
    bg = Image.new("RGB", (W, H), (9, 10, 12)); bg.paste(im, (0, 0))
    g = Image.new("L", (1, H), 0)
    for y in range(H): g.putpixel((0, y), int(255 * min(1, max(0, (y - top) / 380))))
    bg.paste(Image.new("RGB", (W, H), (9, 10, 12)), (0, 0), g.resize((W, H))); return bg

def lines(d, y, rows, font, fill, lh):
    for r in rows:
        assert M + d.textlength(r, font=font) <= R, (r, d.textlength(r, font=font))
        d.text((M, y), r, font=font, fill=fill); y += lh
    return y

def tip(n, im, head, body, src=None):
    d = ImageDraw.Draw(im); d.text((M, 760), str(n - 1), font=F("ExtraBold", 160), fill=OR)
    y = lines(d, 945, head, F("ExtraBold", 92), WH, 102) + 22
    y = lines(d, y, body, F("Medium", 43), BD, 60)
    if src: lines(d, y + 22, src, F("Medium", 30), GR, 40)
    im.save(f"{OUT}/{n}.jpg", quality=94)

def phone(name, h):
    p = Image.open(os.path.join(ROOT, "tools/appscreens/incline", f"phone-{name}.png")).convert("RGBA")
    return p.resize((round(p.width * h / p.height), h), Image.LANCZOS)

def glow():
    bg = Image.new("RGB", (W, H), (9, 10, 12)); g = Image.new("L", (W, H), 0)
    ImageDraw.Draw(g).ellipse((140, 520, 940, 1400), fill=95)
    bg.paste(Image.new("RGB", (W, H), OR), (0, 0), g.filter(ImageFilter.GaussianBlur(180))); return bg

os.makedirs(OUT, exist_ok=True)
im = still("23944", 6.0, 0.73, 1.15, 680); d = ImageDraw.Draw(im)
y = lines(d, 1010, ["Same weight", "for months?"], F("ExtraBold", 138), WH, 146)
lines(d, y + 24, ["Save these 5 fixes."], F("ExtraBold", 74), OR, 80); im.save(f"{OUT}/1.jpg", quality=94)
tip(2, still("100543", 1.2, 0.5, 0.85), ["Add reps first.", "Then weight."],
    ["Same weight, a rep or two more each week.", "At the top of your rep range on every set?", "Go up, drop your reps, and build again."])
tip(3, still("23458", 12, 0.5, 1.15), ["Rest longer on", "your big lifts."],
    ["3 minutes between sets beat 1 minute for", "both strength and muscle in trained men."], ["Schoenfeld et al., 2016"])
tip(4, still("100550", 2, 0.35, 0.9), ["Count your", "weekly sets."],
    ["Build toward 10+ hard sets per muscle.", "People doing 10+ grew more, on average,", "than people doing fewer than 5."],
    ["Schoenfeld, Ogborn & Krieger, 2017", "(review of 15 studies)"])
tip(5, still("23652", 7, 0.5, 1.05), ["Make smaller", "jumps."],
    ["Keep missing reps after adding 10 lb?", "Add 5 instead. Small plates still count."])
im = glow(); d = ImageDraw.Draw(im); d.text((M, 170), "5", font=F("ExtraBold", 160), fill=OR)
d.text((M + 140, 184), "Write down", font=F("ExtraBold", 84), fill=WH); d.text((M + 140, 274), "every set.", font=F("ExtraBold", 84), fill=WH)
d.text((M, 402), "You can't beat a number you don't remember.", font=F("Medium", 43), fill=BD)
p = phone("set", 1020); im.paste(p, ((W - p.width) // 2, 500), p); im.save(f"{OUT}/6.jpg", quality=94)
im = glow(); d = ImageDraw.Draw(im)
def mid(y, t, f, c): d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=c)
mid(190, "Beat last week.", F("ExtraBold", 104), WH); mid(304, "Every week.", F("ExtraBold", 104), OR)
a, b = phone("progress", 780), phone("recovery", 780); x = (W - a.width - b.width - 40) // 2
im.paste(a, (x, 480), a); im.paste(b, (x + a.width + 40, 480), b)
mid(1310, "Overload: Gym Workout Planner", F("ExtraBold", 48), WH); mid(1380, "Free to download on the App Store", F("Medium", 38), GR)
im.save(f"{OUT}/7.jpg", quality=94)
s = Image.new("RGB", (4 * 432, 2 * 768))
for i in range(7):
    t = Image.open(f"{OUT}/{i+1}.jpg").convert("RGB"); g = ImageDraw.Draw(t)
    g.rectangle((950, 850, 1079, 1560), outline=(0, 255, 255), width=5); g.rectangle((0, 1560, 1079, 1919), outline=(0, 255, 255), width=5)
    s.paste(t.resize((432, 768)), (i % 4 * 432, i // 4 * 768))
s.save("/tmp/fix5tt_sheet.jpg")
