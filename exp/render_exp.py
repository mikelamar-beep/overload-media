"""Overload style experiments (Dec 17, 2026). Renders exp/expN.json videos in one of three hook styles:

  slam     A giant stat (Anton) is on screen from frame 0 and lands with a punch-in, shake and flash in the
           first 5 frames; the hook line sits under it. Later beats are kinetic captions: words pop in one at a
           time and *starred* words sit on an orange box.
  verdict  Split screen. Top half: red MYTH stamp + the myth (on frame 0). Bottom half is dimmed until 1.6 s,
           then a green FACT stamp + the finding. Then a full-frame beat with the study and the takeaway.
  pov      TikTok-native look: black text on white rounded boxes, one relatable line on frame 0, punchline swap
           halfway. No stat, no study.

Footage comes from library/assign.py like every batch (run it first). Each video is one JSON entry with
"style", "pools", "beats" (each beat has "text" [line1, line2]) and, for slam, "stat".
Usage: python3 exp/render_exp.py exp/exp1.json [video-id ...]
"""
import json, os, subprocess, sys, shutil
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
import importlib.util
_spec = importlib.util.spec_from_file_location("b10render", os.path.join(ROOT, "batch10", "render.py"))
b10 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(b10)  # stock_cut + batch2 helpers
b2 = b10.b2
W, H, FPS = b2.W, b2.H, b2.FPS
ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
XB = b2.FONT
SB = os.path.join(ROOT, "haystack", "fonts", "InterDisplay-SemiBold.otf")
ORANGE, WHITE = b2.ORANGE, b2.WHITE
RED, GREEN = (229, 57, 53), (34, 170, 84)
TMP = "/tmp/exptmp"

def font(path, size): return ImageFont.truetype(path, size)

# ---------- background video ----------
def cut(c, dur, o): b10.stock_cut(c, dur, o)

def half_cut(c, dur, o):
    """Landscape clip scaled to fill a 1080x960 half (shows far more of the lift than a 9:16 crop), same grade."""
    src = os.path.join(b2.CLIPS, f"{c['id']}.mp4"); n = int(dur * FPS); hh = H // 2
    vf = (f"scale=-2:{hh}:flags=lanczos,crop={W}:{hh}:'max(0,min(iw-{W},iw*{c.get('x', 0.5)}-{W}/2))':0,setsar=1,fps={FPS},"
          "eq=brightness=-0.06:contrast=1.12:saturation=0.55,vignette=PI/5,noise=alls=10:allf=t,format=yuv420p")
    b2.run(["ffmpeg", "-v", "error", "-y", "-ss", str(c["t"]), "-t", str(dur), "-i", src, "-vf", vf, "-an", "-frames:v", str(n),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", o])

def concat(parts, o):
    lst = o + ".txt"; open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    b2.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "19", "-r", str(FPS), "-pix_fmt", "yuv420p", o])

def background(v, k):
    st, b = v["style"], v["beats"]; parts = []
    if st == "slam":
        c0 = b[0]["clips"]; d0 = v.get("hook_dur", 1.6)
        for j, c in enumerate(c0[:2]):
            o = f"{TMP}/{k}_h{j}.mp4"; cut(c, d0 / len(c0[:2]), o); parts.append(o)
        for i, beat in enumerate(b[1:], 1):
            o = f"{TMP}/{k}_s{i}.mp4"; cut(beat["clips"][0], beat.get("dur", 2.1), o); parts.append(o)
    elif st == "verdict":
        d = v.get("split_dur", 4.4)
        top, bot = f"{TMP}/{k}_top.mp4", f"{TMP}/{k}_bot.mp4"
        half_cut(b[0]["clips"][0], d, top); half_cut(b[1]["clips"][0], d, bot)
        split = f"{TMP}/{k}_split.mp4"
        b2.run(["ffmpeg", "-v", "error", "-y", "-i", top, "-i", bot, "-filter_complex", "[0:v][1:v]vstack,format=yuv420p",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-r", str(FPS), split])
        parts.append(split)
        o = f"{TMP}/{k}_full.mp4"; cut(b[2]["clips"][0], b[2].get("dur", 3.2), o); parts.append(o)
    elif st == "pov":
        for i, beat in enumerate(b):
            o = f"{TMP}/{k}_p{i}.mp4"; cut(beat["clips"][0], beat.get("dur", 3.5), o); parts.append(o)
    bg = f"{TMP}/{k}_bg.mp4"; concat(parts, bg)
    return bg

def duration(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                capture_output=True, text=True).stdout)

# ---------- drawing helpers ----------
def shadow_text(d, xy, s, f, fill, anchor="mm", sh=5):
    x, y = xy
    d.text((x + sh, y + sh), s, font=f, fill=(0, 0, 0, 170), anchor=anchor)
    d.text((x, y), s, font=f, fill=fill, anchor=anchor)

def fit(text, path, size, maxw):
    f = font(path, size)
    while f.getlength(text) > maxw and size > 30: size -= 4; f = font(path, size)
    return f

def wordmark(img):
    d = ImageDraw.Draw(img); f = font(XB, 38); t = "O V E R L O A D"
    shadow_text(d, (W / 2, H * 0.80), t, f, ORANGE + (235,), sh=2)

def kinetic(img, lines, t, start, y=H * 0.40, size=100, gap=0.09):
    """Words of both lines pop in one by one; *word* gets an orange box with dark text. Line 2 is smaller."""
    d = ImageDraw.Draw(img)
    words = []  # tokens; a *starred phrase* (one or more words) becomes one boxed token
    for li, line in enumerate(lines):
        buf = None
        for w in line.split():
            if buf is not None:
                buf.append(w)
                if "*" in w:
                    words.append((li, "*" + " ".join(buf).replace("*", ""))); buf = None
            elif w.startswith("*"):
                if w.count("*") >= 2: words.append((li, "*" + w.replace("*", "")))
                else: buf = [w]
            else:
                words.append((li, w))
        if buf: words.append((li, "*" + " ".join(buf).replace("*", "")))
    rows = [[], []]
    for li, w in words: rows[li].append(w)
    sizes = [size, int(size * 0.8)]
    yy = y
    n = 0
    for li, row in enumerate(rows):
        if not row: continue
        f = font(XB, sizes[li])
        clean = [w[1:] if w.startswith("*") else w for w in row]
        sp = f.getlength(" ")
        widths = [f.getlength(w) + (50 if r.startswith("*") else 0) for w, r in zip(clean, row)]
        total = sum(widths) + sp * (len(row) - 1)
        while total > W - 100:
            sizes[li] -= 4; f = font(XB, sizes[li]); sp = f.getlength(" ")
            widths = [f.getlength(w) + (50 if r.startswith("*") else 0) for w, r in zip(clean, row)]
            total = sum(widths) + sp * (len(row) - 1)
        x = (W - total) / 2
        for w, r, ww in zip(clean, row, widths):
            appear = start + n * gap; n += 1
            if t >= appear:
                age = (t - appear) * FPS
                sc = 1.0 + 0.28 * max(0.0, 1 - age / 3)
                fs = max(10, int(sizes[li] * sc))
                ff = font(XB, fs)
                cx = x + ww / 2
                if r.startswith("*"):
                    bw, bh = ff.getlength(w) + 30, fs * 1.2
                    d.rounded_rectangle([cx - bw / 2, yy - bh / 2, cx + bw / 2, yy + bh / 2], radius=14, fill=ORANGE + (255,))
                    d.text((cx, yy), w, font=ff, fill=(15, 15, 15, 255), anchor="mm")
                else:
                    shadow_text(d, (cx, yy), w, ff, (WHITE if li == 0 else (235, 235, 235)) + (255,))
            x += ww + sp
        yy += sizes[li] * 1.35

def stamp(img, label, color, cx, cy, age):
    """Rounded pill with a drawn X or check; lands from 1.5x over 4 frames."""
    sc = 1.0 + 0.5 * max(0.0, 1 - age / 4)
    f = font(XB, int(54 * sc)); d = ImageDraw.Draw(img)
    tw = f.getlength(label); ic = 46 * sc; pw, ph = tw + ic + 70 * sc, 86 * sc
    x0, y0 = cx - pw / 2, cy - ph / 2
    d.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], radius=int(20 * sc), fill=color + (255,))
    ix, iy = x0 + 28 * sc, cy
    if label == "MYTH":
        d.line([ix, iy - ic / 2, ix + ic, iy + ic / 2], fill=WHITE, width=int(9 * sc))
        d.line([ix, iy + ic / 2, ix + ic, iy - ic / 2], fill=WHITE, width=int(9 * sc))
    else:
        d.line([ix, iy, ix + ic * 0.38, iy + ic * 0.4, ix + ic, iy - ic * 0.45], fill=WHITE, width=int(9 * sc), joint="curve")
    d.text((ix + ic + 18 * sc, cy), label, font=f, fill=WHITE, anchor="lm")

def two_lines(img, lines, cy, size=76, color2=WHITE):
    d = ImageDraw.Draw(img)
    f1 = fit(lines[0], XB, size, W - 110); f2 = fit(lines[1], XB, int(size * 0.8), W - 110)
    shadow_text(d, (W / 2, cy - size * 0.55), lines[0], f1, WHITE + (255,))
    shadow_text(d, (W / 2, cy + size * 0.55), lines[1], f2, color2 + (255,))

def native_box(img, lines, cy):
    """TikTok-native caption: black text on white rounded boxes, one box per line."""
    d = ImageDraw.Draw(img); f = font(XB, 62)
    y = cy - (len(lines) - 1) * 50
    for line in lines:
        f = fit(line, XB, 62, W - 160)
        tw = f.getlength(line); bh = 92
        d.rounded_rectangle([W / 2 - tw / 2 - 26, y - bh / 2, W / 2 + tw / 2 + 26, y + bh / 2], radius=18, fill=(255, 255, 255, 250))
        d.text((W / 2, y + 2), line, font=f, fill=(10, 10, 10, 255), anchor="mm")
        y += 100

# ---------- per-frame overlay ----------
def frame(v, t, total):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); st, b = v["style"], v["beats"]
    f = int(round(t * FPS))
    if st == "slam":
        d0 = v.get("hook_dur", 1.6)
        if t < d0:
            sc = 1.0 + 0.12 * max(0.0, 1 - f / 5)
            shake = 12 * max(0.0, 1 - f / 8); dx = shake * (1 if f % 2 else -1); dy = shake * (1 if f % 3 else -1)
            base = fit(v["stat"], ANTON, 320, (W - 120) / 1.12).size
            big = font(ANTON, int(base * sc))
            d = ImageDraw.Draw(img)
            shadow_text(d, (W / 2 + dx, H * 0.33 + dy), v["stat"], big, ORANGE + (255,), sh=8)
            two_lines(img, b[0]["text"], H * 0.51, size=82, color2=ORANGE)
            if f < 3:
                fl = Image.new("RGBA", (W, H), (255, 255, 255, int(70 * (1 - f / 3)))); img.alpha_composite(fl)
        else:
            acc = d0
            for i, beat in enumerate(b[1:], 1):
                bd = beat.get("dur", 2.1)
                if t < acc + bd or i == len(b) - 1:
                    kinetic(img, beat["text"], t, acc + 0.02, y=H * 0.40)
                    if beat.get("mark"): wordmark(img)
                    break
                acc += bd
    elif st == "verdict":
        d = v.get("split_dur", 4.4); reveal = v.get("reveal", 1.6)
        if t < d:
            dr = ImageDraw.Draw(img)
            dr.rectangle([0, H / 2 - 4, W, H / 2 + 4], fill=ORANGE + (255,))
            stamp(img, "MYTH", RED, W / 2, H * 0.12, f)
            two_lines(img, b[0]["text"], H * 0.27, size=104)
            if t < reveal:
                dr.rectangle([0, H / 2 + 4, W, H], fill=(0, 0, 0, 170))
                shadow_text(dr, (W / 2, H * 0.75), "?", font(ANTON, 220), (255, 255, 255, 200))
            else:
                stamp(img, "FACT", GREEN, W / 2, H * 0.62, f - int(reveal * FPS))
                two_lines(img, b[1]["text"], H * 0.77, size=86, color2=ORANGE)
        else:
            kinetic(img, b[2]["text"], t, d + 0.02, y=H * 0.40, size=80)
            if b[2].get("mark"): wordmark(img)
    elif st == "pov":
        acc = 0
        for i, beat in enumerate(b):
            bd = beat.get("dur", 3.5)
            if t < acc + bd or i == len(b) - 1:
                native_box(img, beat["text"], H * 0.30); break
            acc += bd
    return img

def render(v, n, out_dir):
    k = v["id"]; os.makedirs(TMP, exist_ok=True)
    bg = background(v, k); total = duration(bg)
    fd = f"{TMP}/{k}_ov"; shutil.rmtree(fd, ignore_errors=True); os.makedirs(fd)
    nf = int(round(total * FPS)); last = None; lastkey = None
    for i in range(nf):
        im = frame(v, i / FPS, total)
        im.save(f"{fd}/{i:04d}.png", compress_level=1)
    silent = f"{TMP}/{k}_v.mp4"
    b2.run(["ffmpeg", "-v", "error", "-y", "-i", bg, "-framerate", str(FPS), "-i", f"{fd}/%04d.png", "-filter_complex",
            "[0:v][1:v]overlay=0:0:shortest=1,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-r", str(FPS), silent])
    dur = duration(silent)
    track = os.path.join(b2.AUDIO, v["music"] + ".m4a"); out = os.path.join(out_dir, f"{n:02d}-{k}.mp4")
    af = f"atrim=0:{dur},afade=t=in:d=0.05,afade=t=out:st={max(0, dur - 0.6)}:d=0.6,loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.85:level=false"
    b2.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-stream_loop", "-1", "-i", track, "-filter_complex", f"[1:a]{af}[a]",
            "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-maxrate", "8M", "-bufsize", "16M",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out])
    shutil.rmtree(fd, ignore_errors=True)
    print(f"{out}  {dur:.1f}s", flush=True)

if __name__ == "__main__":
    path = sys.argv[1]; data = json.load(open(path)); only = set(sys.argv[2:])
    out_dir = os.path.join(os.path.dirname(os.path.abspath(path)), os.path.splitext(os.path.basename(path))[0] + "_videos")
    os.makedirs(out_dir, exist_ok=True)
    for n, v in enumerate(data["videos"], 1):
        if v.get("dropped"): continue
        if not only or v["id"] in only: render(v, n, out_dir)
