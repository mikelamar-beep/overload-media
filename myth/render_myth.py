"""Overload science myth-bust reel (Dec 14, 2026), modeled on Mindsetic's 1-3.7M view reels:
contrarian hook -> one named study -> animated numbers -> takeaway -> real Overload screen in the last seconds ->
save/send CTA. Voice: ElevenLabs (labeled AI-generated when posted). Music ducked under the voice.

Usage: python3 myth/render_myth.py myth/weekly-sets.json
The json holds the voice file, music file and one entry per scene with start/end seconds (from silencedetect).
"""
import json, os, subprocess, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FX = os.path.join(ROOT, "haystack", "fonts", "InterDisplay-ExtraBold.otf"); FB = os.path.join(ROOT, "haystack", "fonts", "InterDisplay-Bold.otf")
W, H, FPS = 1080, 1920, 30
BG = (14, 16, 18); INK = (241, 242, 240); MUTED = (142, 150, 157); OR = (255, 107, 26); GREEN = (76, 194, 122)
CLIPS = os.environ.get("CLIPS", "/tmp/mk/clips")
_fc = {}
def F(path, size):
    k = (path, size)
    if k not in _fc: _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]
ease = lambda t: 1 - (1 - max(0, min(1, t))) ** 3

def wrap(d, text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw: cur = t
        else: lines.append(cur); cur = w
    return lines + [cur]

def ctext(d, y, text, size, fill=INK, font=FX, maxw=W - 140, stroke=0):
    f = F(font, size); lh = int(size * 1.18)
    for i, ln in enumerate(wrap(d, text, f, maxw)):
        d.text(((W - d.textlength(ln, font=f)) / 2, y + i * lh), ln, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
    return y + len(wrap(d, text, f, maxw)) * lh

def boxed(d, y, text, size, box=OR, fill=BG, t=1.0):
    """Kinetic boxed word: pops in with a slight overshoot."""
    s = 0.85 + 0.15 * ease(t * 1.6); f = F(FX, int(size * s)); tw = d.textlength(text, font=f)
    pad = 26 * s; x = (W - tw) / 2
    d.rounded_rectangle((x - pad, y - pad * 0.6, x + tw + pad, y + size * s * 1.12 + pad * 0.5), int(18 * s), fill=box)
    d.text((x, y), text, font=f, fill=fill)

def brand(d):
    for i, h in enumerate([20, 32, 44]): d.rounded_rectangle((70 + i * 18, 120 - h, 82 + i * 18, 120), 3, fill=OR)
    d.text((138, 82), "OVERLOAD", font=F(FX, 34), fill=INK)

def clip_frames(cid, start, n):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(start), "-i", f"{CLIPS}/{cid}.mp4", "-frames:v", str(n),
                          "-vf", f"crop=ih*9/16:ih,scale={W}:{H},fps={FPS}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    for _ in range(n):
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        yield Image.frombytes("RGB", (W, H), b)
    p.stdout.close(); p.wait()

# ---------- scenes: each returns an Image for local time t (s) and scene length L ----------
def sc_hook(sc):
    frames = list(clip_frames(sc["clip"], sc.get("clip_t", 2), int(sc["L"] * FPS) + 2)); last = [None]
    def draw(t, L):
        i = min(int(t * FPS), len(frames) - 1); im = ImageEnhance.Brightness(frames[i]).enhance(0.55); d = ImageDraw.Draw(im)
        ctext(d, 560, sc["lines"][0], 92, stroke=6)
        if t > sc["split"] - sc["start"]:
            boxed(d, 860, sc["lines"][1], 80, t=(t - (sc["split"] - sc["start"])) * 3)
        return im
    return draw

def sc_study(sc):
    def draw(t, L):
        im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); brand(d)
        a = ease(t * 2)
        d.text((90, 520), "META-ANALYSIS", font=F(FX, 46), fill=OR)
        y = ctext(d, 610, "Weekly sets per muscle vs. muscle growth", 84, maxw=W - 180)
        # dot grid "lifters" sorting into 3 groups
        cols = [MUTED, (226, 178, 58), GREEN]
        for k in range(60):
            g = k % 3; x0, y0 = 150 + (k // 3 % 10) * 80, 1050 + (k // 30) * 70 + g * 170
            xs = 540 + (x0 - 540) * a; ys = 1200 + (y0 - 1200) * a
            d.ellipse((xs - 20, ys - 20, xs + 20, ys + 20), fill=cols[g] if a > 0.6 else INK)
        d.text((90, 1720), sc["cite"], font=F(FB, 36), fill=MUTED)
        return im
    return draw

BARS = [("Under 5 sets", 5.4, (142, 150, 157)), ("5-9 sets", 6.6, (226, 178, 58)), ("10+ sets", 9.8, GREEN)]
def sc_bars(sc):
    reveal = [b - sc["start"] for b in sc["beats"]]  # local times each bar starts
    def draw(t, L):
        im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); brand(d)
        ctext(d, 260, "Muscle growth", 78); ctext(d, 360, "by weekly sets per muscle", 46, MUTED, FB)
        base, top = 1500, 640; bw = 220
        for i, (lab, v, c) in enumerate(BARS):
            x = 130 + i * 300; p = ease((t - reveal[i]) * 1.8) if t >= reveal[i] else 0
            h = (base - top) * (v / 10.5) * p
            d.rounded_rectangle((x, base - 6, x + bw, base), 3, fill=(42, 47, 52))
            if p > 0:
                d.rounded_rectangle((x, base - h, x + bw, base), 22, fill=c)
                val = f"+{v * min(1, p * 1.05):.1f}%"; f = F(FX, 64)
                d.text((x + (bw - d.textlength(val, font=f)) / 2, base - h - 90), val, font=f, fill=INK)
            f2 = F(FB, 42); d.text((x + (bw - d.textlength(lab, font=f2)) / 2, base + 30), lab, font=f2, fill=c if p else MUTED)
        d.text((90, 1720), sc["cite"], font=F(FB, 36), fill=MUTED)
        return im
    return draw

def sc_double(sc):
    def draw(t, L):
        im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); brand(d)
        boxed(d, 640, "ALMOST 2X", 150, box=GREEN, t=t * 2.5)
        ctext(d, 960, "the growth", 80)
        if t > 1.2: ctext(d, 1180, "Same lifts. Just more weekly sets.", 64, MUTED, FB)
        return im
    return draw

def sc_question(sc):
    muscles = ["Chest", "Back", "Shoulders", "Biceps", "Triceps", "Quads", "Hamstrings"]
    def draw(t, L):
        im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); brand(d)
        ctext(d, 300, "How many sets did each muscle get this week?", 80, maxw=W - 160)
        for i, m in enumerate(muscles):
            a = ease((t - 0.25 * i) * 3)
            if a <= 0: continue
            y = 740 + i * 120; x = 150 + (1 - a) * 80
            d.text((x, y), m, font=F(FB, 58), fill=INK); q = "?"
            d.text((W - 200, y), q, font=F(FX, 64), fill=OR)
        return im
    return draw

def sc_screen(sc):
    shot = Image.open(os.path.join(ROOT, "batch2", "screens", sc["screen"])).convert("RGB")
    x0, y0, x1, y1 = sc["crop"]; part = shot.crop((x0, y0, x1, y1)); sw = 960
    part = part.resize((sw, int(part.height * sw / part.width)), Image.LANCZOS)
    mask = Image.new("L", part.size, 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, *part.size), 40, fill=255)
    def draw(t, L):
        im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); brand(d)
        ctext(d, 260, sc["caption"], 78, maxw=W - 160)
        a = ease(t * 2); y = int(560 + (1 - a) * 200)
        im.paste(part, ((W - sw) // 2, y), mask)
        d.rounded_rectangle(((W - sw) // 2 - 4, y - 4, (W + sw) // 2 + 4, y + part.height + 4), 44, outline=OR, width=4)
        return im
    return draw

def sc_cta(sc):
    end = list(clip_frames_file(os.path.join(ROOT, "batch2", "endcard.mp4"), int(sc["L"] * FPS) + 2))
    def draw(t, L):
        i = min(int(t * FPS), len(end) - 1); im = end[i].copy(); d = ImageDraw.Draw(im)
        boxed(d, 210, "SEND THIS", 110, t=t * 3)
        ctext(d, 380, "to the gym bro who does 3 sets of chest and calls it a day", 58, INK, FB, maxw=W - 180)
        return im
    return draw

def clip_frames_file(path, n):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={W}:{H},fps={FPS},tpad=stop_mode=clone:stop_duration=30",
                          "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    for _ in range(n):
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        yield Image.frombytes("RGB", (W, H), b)
    p.stdout.close(); p.wait()

KINDS = {"hook": sc_hook, "study": sc_study, "bars": sc_bars, "double": sc_double, "question": sc_question, "screen": sc_screen, "cta": sc_cta}

def render(cfg_path):
    cfg = json.load(open(cfg_path)); base = os.path.splitext(cfg_path)[0]
    total = cfg["scenes"][-1]["end"]; silent = base + "-silent.mp4"; out = base + ".mp4"
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
    for sc in cfg["scenes"]:
        sc["L"] = sc["end"] - sc["start"]; draw = KINDS[sc["kind"]](sc)
        for fi in range(int(round(sc["start"] * FPS)), int(round(sc["end"] * FPS))):
            enc.stdin.write(draw(fi / FPS - sc["start"], sc["L"]).tobytes())
    enc.stdin.close(); enc.wait()
    # Music bed only, kept low (about -26 LUFS) so the ElevenLabs voice laid on top in vidIQ compose sits clearly above it.
    # (The voice file host isn't reachable from this workspace, so the voice is mixed server-side.)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-stream_loop", "-1", "-i", cfg["music"], "-filter_complex",
                    f"[1:a]atrim=duration={total},asetpts=PTS-STARTPTS,loudnorm=I=-26:TP=-6,afade=t=in:d=0.3,afade=t=out:st={total - 1}:d=1[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-t", str(total),
                    "-movflags", "+faststart", out], check=True)
    os.remove(silent); print(out)

if __name__ == "__main__": render(sys.argv[1])
