"""Overload TikTok photo carousels (Dec 13, 2026): 2-3 slide "relatable hook -> app proof" posts,
the format behind most workout-app breakouts (hook slide over a gym still, then a real Overload screen).
Slide 1's still comes from library/clips.json by pool, so it matches the hook (bench hook -> bench still).
Usage: python3 slides/render_slides.py slides/setN.json   -> slides/setN/<id>/1.jpg 2.jpg 3.jpg
"""
import json, os, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "library")); import assign
FONT = os.path.join(ROOT, "haystack", "fonts", "InterDisplay-ExtraBold.otf")
W, H = 1080, 1920; ORANGE = (255, 106, 0); CLIPS = os.environ.get("CLIPS", "/tmp/mk/clips")

def wrap(d, text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw: cur = t
        else: lines.append(cur); cur = w
    return lines + [cur]

def native_text(img, text, y, size=72, color=(255, 255, 255)):
    """TikTok-native look: centered, white, heavy black outline."""
    d = ImageDraw.Draw(img); f = ImageFont.truetype(FONT, size)
    lines = wrap(d, text, f, W - 140); lh = int(size * 1.22)
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=f)
        d.text(((W - tw) / 2, y + i * lh), ln, font=f, fill=color, stroke_width=max(4, size // 12), stroke_fill=(0, 0, 0))
    return y + len(lines) * lh

def still(pool, seed):
    rng = random.Random(seed); cid = rng.choice(assign.clips_for(pool)); lo, hi = assign.LIB[cid]["t"]
    t = round(rng.uniform(lo, hi), 1); out = f"/tmp/slide_{cid}_{t}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", f"{CLIPS}/{cid}.mp4", "-frames:v", "1",
                    "-vf", f"crop=ih*9/16:ih,scale={W}:{H}:flags=lanczos", out], check=True)
    im = Image.open(out).convert("RGB")
    im = ImageEnhance.Color(im).enhance(0.6); im = ImageEnhance.Brightness(im).enhance(0.8)
    return im, cid

def still_clip(cid, seed):
    """Same as still() but for one pinned clip id."""
    rng = random.Random(seed); lo, hi = assign.LIB[cid]["t"]; t = round(rng.uniform(lo, hi), 1); out = f"/tmp/slide_{cid}_{t}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", f"{CLIPS}/{cid}.mp4", "-frames:v", "1",
                    "-vf", f"crop=ih*9/16:ih,scale={W}:{H}:flags=lanczos", out], check=True)
    im = Image.open(out).convert("RGB"); im = ImageEnhance.Color(im).enhance(0.6); im = ImageEnhance.Brightness(im).enhance(0.8)
    return im, cid

def screen_slide(path, caption):
    bg = Image.new("RGB", (W, H), (12, 12, 14)); sc = Image.open(os.path.join(ROOT, "batch2", "screens", path)).convert("RGB")
    sw = 860; sc = sc.resize((sw, int(sc.height * sw / sc.width)), Image.LANCZOS)
    mask = Image.new("L", sc.size, 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, *sc.size), 48, fill=255)
    y0 = native_text(bg, caption, 120, 64) + 40
    crop_h = min(sc.height, H - y0 - 60); sc = sc.crop((0, 0, sw, crop_h)); mask = mask.crop((0, 0, sw, crop_h))
    bg.paste(sc, ((W - sw) // 2, y0), mask); return bg

def cta_slide(line):
    bg = Image.new("RGB", (W, H), (12, 12, 14)); d = ImageDraw.Draw(bg)
    y = native_text(bg, line, 700, 66)
    f = ImageFont.truetype(FONT, 56); t = "Overload: Gym Workout Planner"
    d.text(((W - d.textlength(t, font=f)) / 2, y + 60), t, font=f, fill=ORANGE)
    f2 = ImageFont.truetype(FONT, 40); t2 = "Free on the App Store"
    d.text(((W - d.textlength(t2, font=f2)) / 2, y + 140), t2, font=f2, fill=(200, 200, 200))
    return bg

def numbered(im, n):
    d = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, 150); t = str(n)
    d.text(((W - d.textlength(t, font=f)) / 2, 470), t, font=f, fill=ORANGE, stroke_width=8, stroke_fill=(0, 0, 0))

def reveal_slide(path, caption):
    """Last slide of a 6-slide set: real Overload screen + name, so the app shows up only at the end."""
    bg = screen_slide(path, caption); d = ImageDraw.Draw(bg)
    d.rectangle((0, H - 250, W, H), fill=(12, 12, 14))
    f = ImageFont.truetype(FONT, 54); t = "Overload: Gym Workout Planner"
    d.text(((W - d.textlength(t, font=f)) / 2, H - 220), t, font=f, fill=ORANGE)
    f2 = ImageFont.truetype(FONT, 40); t2 = "Free on the App Store"
    d.text(((W - d.textlength(t2, font=f2)) / 2, H - 140), t2, font=f2, fill=(200, 200, 200))
    return bg

def render6(s, k, out_root):
    """6-slide "Larry" format: hook (still matches the hook) -> 4 numbered tips, each over a still that
    shows what the tip names -> app reveal. Each tip is {"text", "pool"}."""
    o = os.path.join(out_root, s["id"]); os.makedirs(o, exist_ok=True)
    used = []
    beats = [{"text": s["hook"], "pool": s["pool"]}] + s["tips"]
    for i, b in enumerate(beats):
        for tries in range(6):
            im, cid = still(b["pool"], k * 31 + i * 7 + tries)
            if cid not in used: break
        tags = set(assign.LIB[cid]["tags"]); named = assign.named(b["text"])
        assert not named or named <= tags, f"{s['id']} slide {i+1}: names {named}, still {cid} shows {assign.LIB[cid]['shows']}"
        used.append(cid)
        if i == 0: native_text(im, s["hook"], 360, 76)
        else: numbered(im, i); native_text(im, b["text"], 700, 72)
        im.save(f"{o}/{i+1}.jpg", quality=92)
    reveal_slide(s["screen"], s["proof"]).save(f"{o}/6.jpg", quality=92)
    s["stills"] = used; print(o, used)

def render(path):
    data = json.load(open(path)); out_root = os.path.splitext(path)[0]
    cap_named = lambda s: assign.named(s["tiktok"])
    for k, s in enumerate(data["sets"]):
        if "tips" in s:
            assert not cap_named(s) or cap_named(s) & set().union(*[assign.LIB[c]["tags"] for c in assign.clips_for(s["pool"])]), s["id"]
            render6(s, k, out_root); continue
        named = assign.named(s["hook"] + " " + s["tiktok"])
        im, cid = still_clip(s["pin"], k + 11) if s.get("pin") else still(s["pool"], k + 11)
        tags = set(assign.LIB[cid]["tags"])
        assert not named or named & tags, f"{s['id']}: hook names {named}, still {cid} shows {assign.LIB[cid]['shows']}"
        native_text(im, s["hook"], 360, 76)
        o = os.path.join(out_root, s["id"]); os.makedirs(o, exist_ok=True)
        im.save(f"{o}/1.jpg", quality=92)
        screen_slide(s["screen"], s["proof"]).save(f"{o}/2.jpg", quality=92)
        if s.get("cta"): cta_slide(s["cta"]).save(f"{o}/3.jpg", quality=92)
        s["still"] = cid; print(o, cid)
    json.dump(data, open(path, "w"), indent=1, ensure_ascii=False)

if __name__ == "__main__": render(sys.argv[1])
