"""Overload "What's your rank on <lift>?" carousels (Dec 14, 2026).

Copies Liftoff's best format (1.6-1.7M views, 4-5K comments each): one slide per tier so viewers swipe until they
find themselves, then comment their number. The numbers are Overload's own strength-level standards
(overload-app src/engine/extras.ts STANDARDS, men), so every slide states exactly what the app would show.

Slides: 1 hook over a matched still -> 2..6 Beginner..Elite -> 7 full ladder + comment prompt -> 8 app card.
Usage: python3 slides/render_rank.py slides/rank1.json   -> slides/rank1/<id>/1.jpg ... 8.jpg
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import render_slides as rs

W, H = rs.W, rs.H
BOLD = os.path.join(rs.ROOT, "haystack", "fonts", "InterDisplay-Bold.otf")
LEVELS = ["Beginner", "Novice", "Intermediate", "Advanced", "Elite"]
# Same colors as the app's LEVEL_COLORS (muted, compound, up, isolation, accent).
COLORS = [(142, 150, 157), (91, 147, 232), (76, 194, 122), (226, 178, 58), (255, 107, 26)]
# Mirror of overload-app STANDARDS (men): Novice, Intermediate, Advanced, Elite thresholds.
STANDARDS = {
    "bench": ("Bench press", [0.75, 1, 1.5, 2], False), "squat": ("Back squat", [1, 1.5, 2, 2.5], False),
    "deadlift": ("Deadlift", [1.25, 1.75, 2.5, 3], False), "ohp": ("Overhead press", [0.5, 0.7, 0.95, 1.25], False),
    "row": ("Barbell row", [0.6, 0.9, 1.2, 1.5], False), "pullup": ("Pull-ups", [3, 8, 15, 22], True),
}
BG = (14, 16, 18)

def thresholds(lift, bw):
    name, ratios, reps = STANDARDS[lift]
    return name, ([int(r) for r in ratios] if reps else [int(round(r * bw / 5) * 5) for r in ratios]), reps

def center(d, y, text, font, fill, stroke=0):
    d.text(((W - d.textlength(text, font=font)) / 2, y), text, font=font, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))

def ladder_icon(d, cx, cy, n, color, scale=1.0):
    """The Rep Ladder mark: n of 5 rising bars lit in the tier color."""
    bw_, gap = int(46 * scale), int(22 * scale); x0 = cx - (5 * bw_ + 4 * gap) // 2
    for i in range(5):
        h = int((90 + i * 55) * scale); x = x0 + i * (bw_ + gap)
        d.rounded_rectangle((x, cy - h, x + bw_, cy), int(10 * scale), fill=color if i < n else (42, 47, 52))

def tier_slide(i, label, value_line, sub):
    c = COLORS[i]; tint = tuple(int(BG[k] * 0.75 + c[k] * 0.25) for k in range(3))
    im = Image.new("RGB", (W, H), tint); d = ImageDraw.Draw(im)
    d.rounded_rectangle((40, 40, W - 40, H - 40), 48, outline=c, width=10)
    center(d, 330, label.upper(), ImageFont.truetype(rs.FONT, 150 if len(label) < 10 else 120), c)
    ladder_icon(d, W // 2, 1040, i + 1, c)
    f = ImageFont.truetype(rs.FONT, 112); tw = d.textlength(value_line, font=f) + 90
    d.rounded_rectangle(((W - tw) / 2, 1180, (W + tw) / 2, 1340), 36, fill=c)
    center(d, 1200, value_line, f, BG)
    center(d, 1400, sub, ImageFont.truetype(BOLD, 48), (220, 222, 220))
    return im

def ladder_slide(name, th, reps, bw, prompt):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    center(d, 170, f"{name.upper().replace('PULL-UPS', 'PULL-UP')} RANKS", ImageFont.truetype(rs.FONT, 76), (241, 242, 240))
    center(d, 270, "any bodyweight" if reps else f"at {bw} lb bodyweight", ImageFont.truetype(BOLD, 46), (142, 150, 157))
    unit = (lambda n: f"{n} reps") if reps else (lambda n: f"{n} lb")
    f, f2 = ImageFont.truetype(rs.FONT, 56), ImageFont.truetype(rs.FONT, 52)
    for k, i in enumerate(range(4, -1, -1)):
        y = 420 + k * 200; c = COLORS[i]
        d.rounded_rectangle((90, y, W - 90, y + 160), 32, outline=c, width=6, fill=(22, 25, 28))
        ladder_icon(d, 210, y + 128, i + 1, c, 0.42)
        d.text((310, y + 46), LEVELS[i], font=f, fill=c)
        v = f"under {unit(th[0])}" if i == 0 else f"{unit(th[i - 1])}+"
        d.text((W - 125 - d.textlength(v, font=f2), y + 50), v, font=f2, fill=(241, 242, 240))
    rs.native_text(im, prompt, 1500, 66)
    center(d, 1780, "1-rep max. Rounded strength standards.", ImageFont.truetype(BOLD, 36), (142, 150, 157)) if not reps else \
        center(d, 1780, "Strict reps, bodyweight only.", ImageFont.truetype(BOLD, 36), (142, 150, 157))
    return im

def app_slide(name):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    ladder_icon(d, W // 2, 760, 5, COLORS[4], 1.1)
    rs.native_text(im, f"Overload ranks your {name.lower()} from the sets you log", 900, 66)
    center(d, 1300, "Overload: Gym Workout Planner", ImageFont.truetype(rs.FONT, 58), rs.ORANGE)
    center(d, 1385, "Free on the App Store", ImageFont.truetype(BOLD, 42), (200, 200, 200))
    return im

def render(path):
    data = json.load(open(path)); out_root = os.path.splitext(path)[0]
    for k, s in enumerate(data["sets"]):
        name, th, reps = thresholds(s["lift"], s.get("bw", 180)); bw = s.get("bw", 180)
        o = os.path.join(out_root, s["id"]); os.makedirs(o, exist_ok=True)
        im, cid = rs.still(s["pool"], k + 23) if "clip" not in s else rs.still_clip(s["clip"], k + 23)
        named = rs.assign.named(name + " " + s["tiktok"]); tags = set(rs.assign.LIB[cid]["tags"])
        assert not named or named & tags, f"{s['id']}: names {named}, still {cid} shows {rs.assign.LIB[cid]['shows']}"
        d = ImageDraw.Draw(im); d.rectangle((0, 0, W, H), fill=None)
        y = rs.native_text(im, f"What's your rank on {name.lower()}?", s.get("hook_y", 520), 96)
        rs.native_text(im, "(any bodyweight)" if reps else f"(for {bw} lb bodyweight)", y + 30, 62, rs.ORANGE)
        rs.native_text(im, "swipe to find yours  →", 1560, 54)
        im.save(f"{o}/1.jpg", quality=92)
        unit = (lambda n: f"{n} REPS") if reps else (lambda n: f"{n} LB")
        for i in range(5):
            val = f"UNDER {unit(th[0])}" if i == 0 else f"{unit(th[i - 1])}+"
            sub = "strict pull-ups in a row" if reps else "1-rep max"
            tier_slide(i, LEVELS[i], val, sub).save(f"{o}/{i + 2}.jpg", quality=92)
        ladder_slide(name, th, reps, bw, s["prompt"]).save(f"{o}/7.jpg", quality=92)
        app_slide(name).save(f"{o}/8.jpg", quality=92)
        s["still"] = cid; s["thresholds"] = th; print(o, cid, th)
    json.dump(data, open(path, "w"), indent=1, ensure_ascii=False)

if __name__ == "__main__": render(sys.argv[1])
