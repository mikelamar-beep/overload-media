"""Infographic swipe carousels for TikTok photo posts (Jan 1, 2027). Mike: "infographic content, statics or swipes, set to trending music".
Each: hook photo -> color chart -> practical slide -> real Overload screen on a phone -> App Store card. 1080x1920.
Text stays left of x=930 (TikTok buttons) and above y=1560 (caption area).
Post ONLY as a Buffer reminder (schedulingType notification): Mike adds a trending sound in TikTok. An auto-posted photo post is silent.
Usage: CLIPS=/tmp/mk/clips python3 slides/render_info.py  -> slides/info/{sets,rest,rir}/1..5.jpg
"""
import os, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
CLIPS = os.environ.get("CLIPS", "/tmp/mk/clips")
W, H, M, R, PH = 1080, 1920, 72, 930, 1120
OR, WH, GR, BD, BG = (255, 106, 0), (255, 255, 255), (170, 174, 182), (228, 230, 234), (9, 10, 12)
RED, AMB, GRN, GRY = (235, 64, 52), (245, 166, 35), (52, 199, 89), (120, 124, 132)
def F(w, s): return ImageFont.truetype(os.path.join(ROOT, "haystack", "fonts", f"InterDisplay-{w}.otf"), s)

def fit(d, t, font):
    assert M + d.textlength(t, font=font) <= R, (t, d.textlength(t, font=font)); return t

def lines(d, y, rows, font, fill, lh, x=M):
    for r in rows: fit(d, r, font); d.text((x, y), r, font=font, fill=fill); y += lh
    return y

def glow(cy=900):
    bg = Image.new("RGB", (W, H), BG); g = Image.new("L", (W, H), 0)
    ImageDraw.Draw(g).ellipse((140, cy - 440, 940, cy + 440), fill=80)
    bg.paste(Image.new("RGB", (W, H), OR), (0, 0), g.filter(ImageFilter.GaussianBlur(190))); return bg

def still(cid, t, cx, light, top=640):
    p = f"/tmp/info_{cid}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", f"{CLIPS}/{cid}.mp4", "-frames:v", "1", p], check=True)
    im = Image.open(p).convert("RGB"); im = im.resize((round(im.width * PH / im.height), PH), Image.LANCZOS)
    x = int((im.width - W) * cx); im = im.crop((x, 0, x + W, PH)).filter(ImageFilter.UnsharpMask(2, 60, 2))
    im = ImageEnhance.Brightness(ImageEnhance.Color(im).enhance(0.8)).enhance(light)
    bg = Image.new("RGB", (W, H), BG); bg.paste(im, (0, 0)); g = Image.new("L", (1, H), 0)
    for y in range(H): g.putpixel((0, y), int(255 * min(1, max(0, (y - top) / 380))))
    bg.paste(Image.new("RGB", (W, H), BG), (0, 0), g.resize((W, H))); return bg

def tag(d, n):
    f = F("SemiBold", 30); d.text((M, 1500), f"@overloadlifts  ·  {n}/5", font=f, fill=GR)

def hook(out, cid, t, cx, light, big, small):
    im = still(cid, t, cx, light); d = ImageDraw.Draw(im)
    sz = 124
    while max(d.textlength(b, font=F("ExtraBold", sz)) for b in big) > R - M: sz -= 2
    y = lines(d, 1000, big, F("ExtraBold", sz), WH, int(sz * 1.07))
    lines(d, y + 20, small, F("ExtraBold", 66), OR, 76); tag(d, 1); im.save(f"{out}/1.jpg", quality=94)

def chart(out, n, title, sub, rows, src):
    """rows: (color, label, detail, value)"""
    im = glow(); d = ImageDraw.Draw(im)
    y = lines(d, 190, title, F("ExtraBold", 92), WH, 100) + 10
    y = lines(d, y, sub, F("Medium", 40), BD, 54) + 50
    rh = 196
    for col, lab, det, val in rows:
        d.rounded_rectangle((M, y, R, y + rh - 26), 28, fill=(24, 25, 29))
        d.rounded_rectangle((M, y, M + 22, y + rh - 26), 11, fill=col)
        d.text((M + 52, y + 30), lab, font=F("ExtraBold", 58), fill=WH)
        d.text((M + 52, y + 104), det, font=F("Medium", 34), fill=GR)
        if val:
            vf = F("ExtraBold", 64); d.text((R - 36 - d.textlength(val, font=vf), y + 46), val, font=vf, fill=col)
        assert M + 52 + d.textlength(lab, font=F("ExtraBold", 58)) <= R - (36 + (d.textlength(val, font=F("ExtraBold", 64)) + 24 if val else 0)), lab
        fit(d, det, F("Medium", 34)); y += rh
    lines(d, y + 20, src, F("Medium", 30), GR, 40); tag(d, n); im.save(f"{out}/{n}.jpg", quality=94)

def text_slide(out, n, title, body, src=None):
    im = glow(1000); d = ImageDraw.Draw(im)
    y = lines(d, 300, title, F("ExtraBold", 96), WH, 106) + 40
    for b in body:
        if isinstance(b, tuple):
            col, t = b; d.rounded_rectangle((M, y + 14, M + 18, y + 48), 9, fill=col); lines(d, y, [t], F("SemiBold", 46), WH, 64, M + 44); y += 64
        else: y = lines(d, y, [b], F("Medium", 44), BD, 62)
    if src: lines(d, y + 40, src, F("Medium", 30), GR, 40)
    tag(d, n); im.save(f"{out}/{n}.jpg", quality=94)

def phone(name, h):
    p = Image.open(os.path.join(ROOT, "tools/appscreens/hammer", f"phone-{name}.png")).convert("RGBA")
    return p.resize((round(p.width * h / p.height), h), Image.LANCZOS)

def app_slide(out, title, sub, screens):
    im = glow(1000); d = ImageDraw.Draw(im)
    y = lines(d, 150, title, F("ExtraBold", 88), WH, 96)
    y = lines(d, y + 10, sub, F("Medium", 42), BD, 56) + 40
    ps = [phone(s, 1560 - 120 - y) for s in screens]; gap = 30
    tw = sum(p.width for p in ps) + gap * (len(ps) - 1)
    if tw > R - M:  # keep phones clear of TikTok's right-hand buttons
        sc = (R - M) / tw; ps = [p.resize((int(p.width * sc), int(p.height * sc)), Image.LANCZOS) for p in ps]; gap = int(gap * sc); tw = R - M
    x = M + (R - M - tw) // 2
    for p in ps: im.paste(p, (int(x), y), p); x += p.width + gap
    tag(d, 4); im.save(f"{out}/4.jpg", quality=94)

def end(out, a, b):
    im = glow(900); d = ImageDraw.Draw(im)
    def mid(y, t, f, c): d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=c)
    ic = Image.open(os.path.join(ROOT, "texts", "icon.png")).convert("RGBA") if os.path.exists(os.path.join(ROOT, "texts", "icon.png")) else None
    if ic:
        ic = ic.resize((300, 300), Image.LANCZOS); m = Image.new("L", (300, 300), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, 299, 299), 66, fill=255)
        im.paste(ic, ((W - 300) // 2, 420), m)
    mid(790, a, F("ExtraBold", 96), WH); mid(900, b, F("ExtraBold", 96), OR)
    mid(1080, "Overload: Gym Workout Planner", F("ExtraBold", 50), WH)
    pill = F("ExtraBold", 50); t = "Free on the App Store"; tw = d.textlength(t, font=pill)
    d.rounded_rectangle(((W - tw) / 2 - 50, 1170, (W + tw) / 2 + 50, 1290), 60, fill=OR); mid(1198, t, pill, WH)
    mid(1340, "Search \u201cOverload Gym\u201d", F("Medium", 40), GR)
    d.text((M, 1500), "@overloadlifts  ·  5/5", font=F("SemiBold", 30), fill=GR); im.save(f"{out}/5.jpg", quality=94)

def sheet(out):
    s = Image.new("RGB", (5 * 360, 640))
    for i in range(5):
        t = Image.open(f"{out}/{i+1}.jpg").convert("RGB"); g = ImageDraw.Draw(t)
        g.rectangle((R, 0, 1079, 1919), outline=(0, 255, 255), width=4); g.rectangle((0, 1560, 1079, 1919), outline=(0, 255, 255), width=4)
        s.paste(t.resize((360, 640)), (i * 360, 0))
    s.save(f"/tmp/info_{os.path.basename(out)}.jpg")

SETS, REST, RIR, REPS, ADDW, PROT = (os.path.join(HERE, "info", k) for k in ("sets", "rest", "rir", "reps", "addweight", "protein"))
for o in (SETS, REST, RIR, REPS, ADDW, PROT): os.makedirs(o, exist_ok=True)

# --- 1. How many sets build muscle? (Schoenfeld, Ogborn & Krieger 2017)
hook(SETS, "100550", 2, 0.35, 1.0, ["How many sets", "build muscle?"], ["Save this chart.", "Swipe \u2192"])
chart(SETS, 2, ["Weekly sets", "per muscle"], ["Average muscle growth in the studies,", "by hard sets per muscle per week"],
      [(RED, "Under 5 sets", "the least growth", "+5.4%"), (AMB, "5\u20139 sets", "more", "+6.6%"), (GRN, "10+ sets", "the most growth", "+9.8%")],
      ["Schoenfeld, Ogborn & Krieger, 2017", "(meta-analysis of 15 studies)"])
text_slide(SETS, 3, ["Count them", "per muscle."], ["Every hard set that trains it counts.", "Chest this week:", "",
           (OR, "Bench press \u00b7 3 sets"), (OR, "Incline dumbbell press \u00b7 3 sets"), (OR, "Cable flys \u00b7 3 sets"), (OR, "Push-ups \u00b7 2 sets"), "",
           "= 11 sets. You're in the green."])
app_slide(SETS, ["Overload plans", "your sets."], ["Then logs every one, so you always", "know what to beat."], ["plan", "progress"])
end(SETS, "Plan it. Log it.", "Beat it.")

# --- 2. How long to rest? (Schoenfeld et al. 2016)
hook(REST, "23458", 12, 0.5, 1.15, ["How long should", "you rest?"], ["Most people cut it short.", "Swipe \u2192"])
chart(REST, 2, ["Rest between", "sets"], ["A simple guide for building muscle"],
      [(GRN, "Big lifts", "squat, bench, deadlift, rows", "2\u20133+ min"), (AMB, "Smaller lifts", "curls, raises, pushdowns", "1\u20132 min"),
       (RED, "Under 1 min", "you'll lose reps on the next set", "")],
      ["Guide based on Schoenfeld et al., 2016"])
text_slide(REST, 3, ["3 minutes beat", "1 minute."], ["In an 8-week study of trained men on", "the same workouts, resting 3 minutes", "between sets built more strength, and", "more thigh muscle, than resting 1 minute."],
           ["Schoenfeld et al., 2016", "(J Strength Cond Res)"])
app_slide(REST, ["Overload times", "your rest."], ["A rest timer runs between sets,", "with the next set ready to go."], ["rest", "set"])
end(REST, "Rest right.", "Lift more.")

# --- 3. Do you need to train to failure? (Refalo et al. 2023)
hook(RIR, "100543", 1.2, 0.5, 0.9, ["Do you need to", "train to failure?"], ["Short answer: no.", "Swipe \u2192"])
chart(RIR, 2, ["Reps left in", "the tank"], ["How close to failure to stop a set"],
      [(RED, "0 left", "failure: use it sparingly", ""), (GRN, "1\u20133 left", "the sweet spot for most sets", ""), (GRY, "4+ left", "warm-up territory", "")],
      ["Reps left = reps you could still do", "with good form"])
text_slide(RIR, 3, ["Failure wasn't", "better."], ["A 2023 review of the research found", "no evidence that training to failure", "builds more muscle than stopping", "a rep or two short."],
           ["Refalo et al., 2023", "(Sports Medicine, meta-analysis)"])
app_slide(RIR, ["Overload asks", "\u201cReps left?\u201d"], ["Tap 0 to 4+ after each set,", "so you know how hard you pushed."], ["rest"])
end(RIR, "Train hard.", "Train smart.")

# --- 4. Which rep range? (Schoenfeld, Grgic, Ogborn & Krieger 2017)
hook(REPS, "23652", 3, 0.5, 1.05, ["Heavy or light:", "which builds muscle?"], ["Both. Here's the chart.", "Swipe \u2192"])
chart(REPS, 2, ["Pick your", "rep range"], ["What each range is best at"],
      [(AMB, "1\u20135 reps", "heavy: builds the most strength", ""), (GRN, "6\u201312 reps", "the classic muscle-building range", ""),
       (GRN, "15\u201330 reps", "builds muscle too, taken close to failure", "")],
      ["Schoenfeld et al., 2017", "(meta-analysis of 21 studies)"])
text_slide(REPS, 3, ["Light weights", "grew muscle too."], ["Across 21 studies, light loads (60% of", "your max or less) built about as much", "muscle as heavy loads when every set", "went to failure. Heavy loads still built", "more strength."],
           ["Schoenfeld, Grgic, Ogborn & Krieger, 2017", "(J Strength Cond Res)"])
app_slide(REPS, ["Overload sets", "your rep range."], ["Every exercise comes with a target range", "and shows what you did last time."], ["set", "plan"])
end(REPS, "Any weight.", "All sets count.")

# --- 5. When to add weight (double progression)
hook(ADDW, "23944", 6.0, 0.73, 1.15, ["When should you", "add weight?"], ["Use the rep ladder.", "Swipe \u2192"])
chart(ADDW, 2, ["The rep ladder"], ["Same weight until every set hits the top", "of your range (8\u201312 here)"],
      [(GRY, "Week 1", "135 lb", "8 \u00b7 8 \u00b7 8"), (AMB, "Week 2", "135 lb", "10 \u00b7 9 \u00b7 9"),
       (GRN, "Week 3", "135 lb: top of the range", "12 \u00b7 12 \u00b7 12"), (OR, "Week 4", "add 5 lb, climb again", "140 \u00d7 8")],
      ["Known as double progression"])
text_slide(ADDW, 3, ["Reps first.", "Then weight."], ["1. Pick a rep range, like 8\u201312.", "2. Keep the weight. Add a rep or two", "    each week.", "3. Every set at the top? Add the smallest", "    jump you can and climb again."])
app_slide(ADDW, ["Overload shows", "what to beat."], ["Last time's reps on every set, and", "your progress over time."], ["set", "progress"])
end(ADDW, "Beat last week.", "Every week.")

# --- 6. Protein per day (Morton et al. 2018)
hook(PROT, "100550", 6, 0.35, 1.0, ["How much protein", "do you need?"], ["Here's the chart.", "Swipe \u2192"])
chart(PROT, 2, ["Protein per day"], ["About 0.7 g per lb of bodyweight"],
      [(GRN, "150 lb", "bodyweight", "110 g"), (GRN, "180 lb", "bodyweight", "130 g"), (GRN, "200 lb", "bodyweight", "145 g"), (GRN, "220 lb", "bodyweight", "160 g")],
      ["Morton et al., 2018", "(meta-analysis of 49 studies)"])
text_slide(PROT, 3, ["More isn't", "always better."], ["In the review, extra muscle from protein", "leveled off around 1.6 g per kg a day", "(about 0.7 g per lb). Aiming for 1 g per lb", "covers almost everyone."],
           ["Morton et al., 2018", "(British Journal of Sports Medicine)"])
app_slide(PROT, ["Eat the protein.", "Overload tracks", "the rest."], ["Every set, every PR, and how", "recovered each muscle is."], ["progress", "recovery"])
end(PROT, "Eat well.", "Lift smarter.")

for o in (SETS, REST, RIR, REPS, ADDW, PROT): sheet(o)
print("done")
