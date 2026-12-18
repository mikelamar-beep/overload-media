"""Concept 1: "Overload texts you" (Dec 18, 2026).

Frame 0 is a phone lock screen with an Overload notification already on it (shake + chime on frame 0). At ~1.4 s it
cuts into a chat thread where Overload, a petty deadpan character, texts the lifter. Overload's last line hands over
a REAL Overload screen (batch2/screens) that shows exactly what the line said, then a two-line tag.
No stock footage, so no footage-mismatch risk. Audio: chime/pop/swoosh effects synthesized here + a music bed
from batch1 (licensed), so the file is never silent.

Usage: python3 texts/render_texts.py texts/texts1.json [video-id ...]   -> texts/videos/<id>.mp4
"""
import json, math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
W, H, FPS = 1080, 1920, 30
ORANGE, WHITE = (255, 107, 26), (255, 255, 255)
F_XB = os.path.join(ROOT, "haystack", "fonts", "InterDisplay-ExtraBold.otf")
F_SB = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
F_MD = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
F_LT = "/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf"
ICON = Image.open(os.path.join(HERE, "icon.png")).convert("RGBA")
OUT = os.path.join(HERE, "videos"); TMP = "/tmp/texts"; os.makedirs(OUT, exist_ok=True); os.makedirs(TMP, exist_ok=True)
MUSIC = os.path.join(ROOT, "batch1", "09-chest-day.mp4")

LOCK = 1.4          # lock-screen beat
STEP = 1.05         # seconds per message
TYPE = 0.42         # typing dots before an Overload message
SCREEN = 3.4        # payoff screen beat

def F(p, s): return ImageFont.truetype(p, s)

def rounded(size, r, fill):
    im = Image.new("RGBA", size, (0, 0, 0, 0)); ImageDraw.Draw(im).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], r, fill=fill); return im

def icon(sz, r=None):
    ic = ICON.resize((sz, sz), Image.LANCZOS); m = Image.new("L", (sz, sz), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, sz - 1, sz - 1], r or int(sz * 0.23), fill=255); ic.putalpha(m); return ic

def wrap(text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if font.getlength(t) <= maxw: cur = t
        else: lines.append(cur); cur = w
    lines.append(cur); return lines

# ---------- lock screen ----------
def wallpaper():
    y = np.linspace(0, 1, H)[:, None]; x = np.linspace(0, 1, W)[None, :]
    glow = np.exp(-(((x - 0.5) / 0.55) ** 2 + ((y - 0.95) / 0.35) ** 2))
    r = 10 + 120 * glow; g = 11 + 45 * glow; b = 14 + 10 * glow
    return Image.fromarray(np.dstack([r, g, b]).clip(0, 255).astype(np.uint8)).convert("RGBA")

def notif_card(msg):
    w = 1000; f_t, f_m = F(F_SB, 36), F(F_XB, 64); lines = wrap(msg, f_m, w - 210)
    h = 150 + 78 * len(lines)
    card = rounded((w, h), 46, (58, 58, 62, 235)); d = ImageDraw.Draw(card)
    card.alpha_composite(icon(104), (36, 38))
    d.text((170, 44), "OVERLOAD", font=f_t, fill=(235, 235, 240)); d.text((w - 40, 44), "now", font=f_t, fill=(170, 170, 178), anchor="ra")
    for i, ln in enumerate(lines): d.text((170, 94 + 78 * i), ln, font=f_m, fill=WHITE)
    return card

def lock_frame(base, card, t):
    im = base.copy(); dx = int(26 * math.sin(t * 70) * math.exp(-t * 9)) if t < 0.45 else 0
    sc = 1.0 + 0.06 * math.exp(-t * 14)
    c = card.resize((int(card.width * sc), int(card.height * sc)), Image.LANCZOS)
    im.alpha_composite(c, ((W - c.width) // 2 + dx, 760 - (c.height - card.height) // 2)); return im

def lock_base(clock, date="Friday, December 19"):
    im = wallpaper(); d = ImageDraw.Draw(im)
    d.text((W // 2, 250), date, font=F(F_SB, 46), fill=(225, 225, 230), anchor="mm")
    d.text((W // 2, 420), clock, font=F(F_XB, 230), fill=(240, 240, 245), anchor="mm")
    return im

# ---------- chat ----------
HEAD = 250; BOT = 1760; START = 420
def bubble(side, text):
    f = F(F_MD, 62); lines = wrap(text, f, 800); lh = 78
    w = int(max(f.getlength(l) for l in lines)) + 80; h = lh * len(lines) + 54
    col = (44, 44, 48, 255) if side == "o" else (10, 132, 255, 255)
    b = rounded((w, h), 44, col); d = ImageDraw.Draw(b)
    for i, l in enumerate(lines): d.text((40, 24 + lh * i), l, font=f, fill=WHITE)
    return b

def typing(t):
    b = rounded((170, 104), 44, (44, 44, 48, 255)); d = ImageDraw.Draw(b)
    for i in range(3):
        a = 0.5 + 0.5 * math.sin(t * 12 - i * 0.9); c = int(120 + 110 * a)
        d.ellipse([38 + i * 34 - 12, 40, 38 + i * 34 + 12, 64], fill=(c, c, c))
    return b

def chat_chrome():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 255)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, HEAD - 30], fill=(22, 22, 24)); im.alpha_composite(icon(92, 46), (W // 2 - 46, 58))
    d.text((W // 2, 182), "Overload", font=F(F_SB, 36), fill=WHITE, anchor="mm")
    d.text((60, 104), "‹", font=F(F_SB, 96), fill=(10, 132, 255), anchor="lm")
    return im

def chat_frame(chrome, items, t):
    """items: list of (side, bubble_img, t_appear). Shows those with t_appear <= t, typing dots before 'o' ones."""
    im = chrome.copy(); shown = [(s, b, ta) for s, b, ta in items if ta <= t]
    nxt = next(((s, b, ta) for s, b, ta in items if ta > t), None)
    stack = [(s, b, ta) for s, b, ta in shown]
    dots = nxt and nxt[0] == "o" and nxt[2] - TYPE <= t
    heights = [b.height + 22 for _, b, _ in stack] + ([126] if dots else [])
    total = sum(heights); y = START if total <= BOT - START else max(HEAD, BOT - total)
    if total > BOT - HEAD: y = BOT - total
    for s, b, ta in stack:
        k = min(1.0, (t - ta) / 0.16); sc = 0.7 + 0.3 * (1 - (1 - k) ** 3)
        bb = b if k >= 1 else b.resize((max(1, int(b.width * sc)), max(1, int(b.height * sc))), Image.LANCZOS)
        x = 44 if s == "o" else W - 44 - bb.width
        if y + bb.height > HEAD - 30: im.alpha_composite(bb, (x, int(y + (b.height - bb.height) / 2)))
        y += b.height + 22
    if dots: im.alpha_composite(typing(t), (44, int(y)))
    return im

# ---------- payoff screen ----------
def screen_frame(shot, focus, tag, u, hl=None):
    """u = seconds into the screen beat."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    sw = 900; sh = int(shot.height * sw / shot.width); s = shot.resize((sw, sh), Image.LANCZOS)
    view_h = 1380; over = max(0, sh - view_h)
    k = min(1.0, max(0.0, (u - 0.5) / 1.6)); k = k * k * (3 - 2 * k)
    off = int(over * focus * k); crop = s.crop((0, off, sw, off + min(view_h, sh)))
    m = Image.new("L", crop.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, crop.width - 1, crop.height - 1], 48, fill=255)
    rise = int(700 * (1 - min(1, u / 0.35)) ** 3)
    im.paste(crop, ((W - sw) // 2, 420 + rise), m)
    ImageDraw.Draw(im).rounded_rectangle([(W - sw) // 2 - 3, 417 + rise, (W + sw) // 2 + 2, 420 + rise + crop.height + 2], 50, outline=ORANGE, width=5)
    if hl and u > 2.2:
        y0 = 420 + int(hl[0] * sh) - off; y1 = 420 + int(hl[1] * sh) - off; a = min(1, (u - 2.2) / 0.2)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        od.rounded_rectangle([(W - sw) // 2 + 10, y0 - 8, (W + sw) // 2 - 10, y1 + 8], 22, outline=ORANGE + (int(255 * a),), width=9, fill=(255, 107, 26, int(38 * a)))
        im.alpha_composite(ov)
    d = ImageDraw.Draw(im); f1, f2 = F(F_XB, 60), F(F_XB, 60)
    d.text((W // 2, 200), tag[0], font=f1, fill=WHITE, anchor="mm"); d.text((W // 2, 280), tag[1], font=f2, fill=ORANGE, anchor="mm")
    d.text((W // 2, 1872), "OVERLOAD · Gym Workout Planner", font=F(F_SB, 34), fill=(170, 170, 178), anchor="mm")
    return im

# ---------- audio ----------
SR = 44100
def tone(fs, dur, decay, amp):
    t = np.arange(int(SR * dur)) / SR; return sum(np.sin(2 * np.pi * f * t) for f in fs) / len(fs) * np.exp(-t * decay) * amp
def chime(): return np.concatenate([tone([1318.5, 2637], 0.16, 18, 0.5), tone([1760, 3520], 0.5, 7, 0.55)])
def pop():
    t = np.arange(int(SR * 0.09)) / SR; f = 900 - 3000 * t; return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 45) * 0.45
def swoosh():
    n = int(SR * 0.28); rng = np.random.default_rng(3); x = rng.standard_normal(n)
    k = np.convolve(x, np.ones(30) / 30, "same"); env = np.sin(np.linspace(0, np.pi, n)) ** 2; return k * env * 0.9

def sfx_track(events, dur, path):
    out = np.zeros(int(SR * dur) + SR)
    for t, kind in events:
        s = {"chime": chime, "pop": pop, "swoosh": swoosh}[kind](); i = int(t * SR); out[i:i + len(s)] += s[: len(out) - i]
    out = np.clip(out, -1, 1); pcm = (out * 32000).astype(np.int16)
    with wave.open(path, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())

# ---------- render ----------
def render(v):
    k = v["id"]; thread = v["thread"]
    items = []; t = LOCK; events = [(0.0, "chime")]
    for j, (s, text) in enumerate(thread):
        if s == "o" and j: t += TYPE
        items.append((s, bubble(s, text), t)); events.append((t, "pop" if s == "o" else "swoosh")); t += STEP - (TYPE if (s == "o" and j) else 0) + (0.12 if s == "o" else 0)
    t_screen = t + 0.25; dur = t_screen + SCREEN
    events.append((t_screen, "swoosh"))
    base, card, chrome = lock_base(v["clock"], v.get("date", "Friday, December 19")), notif_card(v["notif"]), chat_chrome()
    shot = Image.open(os.path.join(ROOT, v["screen"])).convert("RGB")
    silent = f"{TMP}/{k}_v.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
    n = int(round(dur * FPS))
    for i in range(n):
        tt = i / FPS
        if tt < LOCK: fr = lock_frame(base, card, tt)
        elif tt < t_screen: fr = chat_frame(chrome, items, tt)
        else: fr = screen_frame(shot, v["focus"], v["tag"], tt - t_screen, v.get("hl"))
        p.stdin.write(fr.convert("RGB").tobytes())
    p.stdin.close(); p.wait()
    sfx = f"{TMP}/{k}_sfx.wav"; sfx_track(events, dur, sfx)
    out = os.path.join(OUT, f"{k}.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", MUSIC, "-i", sfx, "-filter_complex",
                    f"[1:a]atrim=0:{dur},asetpts=N/SR/TB,volume=0.5,afade=t=out:st={dur-0.6}:d=0.6[m];[2:a]volume=1.8[s];[m][s]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", out], check=True)
    print(out, round(dur, 2))

if __name__ == "__main__":
    data = json.load(open(sys.argv[1])); want = set(sys.argv[2:])
    for v in data["videos"]:
        if not want or v["id"] in want: render(v)
