"""Color-coded chart overlay videos for @overloadlifts (Dec 15, 2026).

Format: one matched stock clip, darkened, with a bold two-tone headline + subtitle pill, then a stack of
color-coded rows (green -> red) that slide in one at a time. The full chart holds at the end so people
screenshot / save it. Music only (never silent). 1080x1920, ~11 s.

Usage: python3 chart/render_chart.py [id ...]     (clips in $CLIPS, music in $AUDIO, like batch 9)
"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
CLIPS = os.environ.get("CLIPS", "/tmp/mk/clips"); AUDIO = os.environ.get("AUDIO", "/tmp/mk/audio")
OUT = os.path.join(HERE, "videos"); TMP = "/tmp/charttmp"
os.makedirs(OUT, exist_ok=True); os.makedirs(TMP, exist_ok=True)
W, H, FPS = 1080, 1920, 30
ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
INTER = os.path.join(ROOT, "haystack", "fonts", "InterDisplay-SemiBold.otf")
INTER_B = os.path.join(ROOT, "haystack", "fonts", "InterDisplay-ExtraBold.otf")
TIER = [(92, 214, 74), (250, 214, 56), (255, 168, 38), (255, 107, 26), (240, 64, 64)]  # green..red
CARD_W, ROW_H, GAP = 920, 150, 22
X0 = (W - CARD_W) // 2

def run(a): subprocess.run(a, check=True)
def font(p, s): return ImageFont.truetype(p, s)

def fit(text, path, size, maxw):
    while size > 20 and font(path, size).getlength(text) > maxw: size -= 2
    return font(path, size)

def wrap(d, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else: lines.append(cur); cur = w
    return lines + [cur]

def shadowed(layer, blur=14, alpha=170):
    a = layer.split()[3].filter(ImageFilter.GaussianBlur(blur)).point(lambda v: v * alpha // 255)
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0)); sh.putalpha(a)
    out = Image.new("RGBA", layer.size, (0, 0, 0, 0)); out.alpha_composite(sh, (0, 8)); out.alpha_composite(layer)
    return out

def header_png(v, k):
    """Headline (white line + colored line), subtitle pill, handle. Returns path and bottom y."""
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    a, b = v["title"]; y = v.get("title_y", 430)
    fa = fit(a, ANTON, 118, CARD_W); fb = fit(b, ANTON, 118, CARD_W)
    for txt, f, col in ((a, fa, (255, 255, 255)), (b, fb, tuple(v.get("accent", TIER[0])))):
        tw = d.textlength(txt, font=f)
        d.text(((W - tw) / 2, y), txt, font=f, fill=col, stroke_width=6, stroke_fill=(10, 12, 14))
        y += int(f.size * 1.12)
    fs = font(INTER, 40); sw = d.textlength(v["subtitle"], font=fs)
    px, py = (W - sw) / 2 - 34, y + 18
    d.rounded_rectangle([px, py, px + sw + 68, py + 74], 37, fill=(14, 16, 18, 235), outline=(255, 255, 255, 200), width=3)
    d.text((px + 34, py + 14), v["subtitle"], font=fs, fill=(255, 255, 255))
    p = f"{TMP}/{k}_head.png"; shadowed(c).save(p)
    return p, int(py + 74 + 40)

def check_png(r, i, k):
    """Checklist style: dark card, orange numbered circle that turns into a check, one bold line."""
    c = Image.new("RGBA", (CARD_W + 40, ROW_H + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    ox, oy = 20, 14; acc = (255, 107, 26)
    d.rounded_rectangle([ox, oy, ox + CARD_W, oy + ROW_H], 26, fill=(245, 246, 247, 245))
    cx, cy, rr = ox + 75, oy + ROW_H / 2, 46
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=acc)
    d.line([(cx - 22, cy + 2), (cx - 6, cy + 18), (cx + 24, cy - 16)], fill=(255, 255, 255), width=11, joint="curve")
    f = font(INTER_B, 44); lines = wrap(d, r["text"], f, CARD_W - 190)[:2]; lh = 52
    ty = cy - lh * len(lines) / 2
    for j, ln in enumerate(lines): d.text((ox + 150, ty + j * lh), ln, font=f, fill=(14, 16, 18))
    p = f"{TMP}/{k}_row{i}.png"; shadowed(c, 10, 150).save(p); return p

def row_png(r, i, k):
    if "text" in r: return check_png(r, i, k)
    col = tuple(r.get("color", TIER[i]))
    c = Image.new("RGBA", (CARD_W + 40, ROW_H + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    ox, oy = 20, 14
    d.rounded_rectangle([ox, oy, ox + CARD_W, oy + ROW_H], 26, fill=(12, 14, 16, 238), outline=col + (255,), width=5)
    lw = 250  # colored label block
    d.rounded_rectangle([ox + 12, oy + 12, ox + 12 + lw, oy + ROW_H - 12], 18, fill=col + (255,))
    fl = fit(r["label"], ANTON, 66, lw - 30); lt = d.textlength(r["label"], font=fl)
    d.text((ox + 12 + (lw - lt) / 2, oy + ROW_H / 2), r["label"], font=fl, fill=(14, 16, 18), anchor="lm")
    # big value
    vx = ox + 12 + lw + 30; fv = fit(r["value"], ANTON, 66, 270)
    d.text((vx, oy + ROW_H / 2), r["value"], font=fv, fill=col + (255,), anchor="lm")
    # divider + note
    nx = vx + 290; d.line([nx - 18, oy + 28, nx - 18, oy + ROW_H - 28], fill=(255, 255, 255, 110), width=3)
    fn = font(INTER, 31); lines = wrap(d, r["note"], fn, ox + CARD_W - nx - 22)[:3]
    lh = 38; ny = oy + ROW_H / 2 - lh * len(lines) / 2
    for j, ln in enumerate(lines): d.text((nx, ny + j * lh), ln, font=fn, fill=(235, 238, 240))
    p = f"{TMP}/{k}_row{i}.png"; shadowed(c, 10, 150).save(p); return p

def mark_png(v, k):
    c = Image.new("RGBA", (W, 120), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    f = font(INTER_B, 34); t = v.get("mark", "O V E R L O A D   ·   @overloadlifts"); tw = d.textlength(t, font=f)
    d.rounded_rectangle([(W - tw) / 2 - 30, 20, (W + tw) / 2 + 30, 92], 36, fill=(14, 16, 18, 220), outline=(255, 107, 26, 255), width=3)
    d.text(((W - tw) / 2, 56), t, font=f, fill=(255, 107, 26), anchor="lm")
    p = f"{TMP}/{k}_mark.png"; c.save(p); return p

GRADE = "eq=brightness=-0.08:contrast=1.12:saturation=0.7"
def first_bright(src, t0, crop):
    """Frame 0 is the thumbnail and the scroll-stopper: move the clip start on (up to 8 s) until it isn't near black."""
    for i in range(33):
        t = round(t0 + i * 0.25, 2)
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", src, "-vf", f"{crop},{GRADE},scale=32:56,format=gray", "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True).stdout
        if raw and sum(raw) / len(raw) >= 15: return t
    sys.exit(f"{src}: no frame bright enough to open on, pick another clip")

def background(v, k, dur):
    c = v["clip"]; src = os.path.join(CLIPS, f"{c['id']}.mp4")
    sw, sh = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height",
                                      "-of", "csv=p=0", src], capture_output=True, text=True).stdout.strip().split(","))
    cw = int(sh * 9 / 16); x = max(0, min(sw - cw, int(sw * c.get("x", 0.5) - cw / 2)))
    n = int(dur * FPS); o = f"{TMP}/{k}_bg.mp4"; t = first_bright(src, c["t"], f"crop={cw}:{sh}:{x}:0")
    vf = (f"crop={cw}:{sh}:{x}:0,scale={W}:{H}:flags=lanczos,setsar=1,fps={FPS},"
          f"scale={int(W*1.06)}:{int(H*1.06)},crop={W}:{H}:'(iw-{W})/2*(1-n/{n})':'(ih-{H})/2*(1-n/{n})',"
          f"{GRADE},vignette=PI/3.5,format=yuv420p")
    if c.get("fit"):
        # Whole 16:9 frame as a band (so the bar and the full rep stay in view), over a blurred, darkened cover fill.
        bh = int(W * sh / sw) // 2 * 2; by = c.get("band_y", 370)
        vf = (f"fps={FPS},split[a][b];[a]crop={cw}:{sh}:{x}:0,scale={W}:{H},boxblur=20:2,eq=brightness=-0.25:saturation=0.5[bg];"
              f"[b]scale={W}:{bh}:flags=lanczos,{GRADE}[fg];[bg][fg]overlay=0:{by},setsar=1,vignette=PI/4,format=yuv420p")
    run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-t", str(dur), "-i", src, "-vf", vf, "-an", "-frames:v", str(n),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", o])
    return o

sys.path[:0] = [os.path.join(ROOT, "library"), os.path.join(ROOT, "tools")]; import app_endcard, assign  # noqa: E402

def check_footage(v):
    """Hard rule: any exercise the words name must be what the clip shows (library/clips.json tags)."""
    # the headline + subtitle say what the footage is about; row notes may cite study results (e.g. squat/bench 1RM)
    words = " ".join(v["title"]) + " " + v.get("subtitle", "")
    named = assign.named(words); tags = set(assign.LIB[v["clip"]["id"]]["tags"])
    if named and not named & tags: sys.exit(f"{v['id']}: words name {named} but clip {v['clip']['id']} shows {assign.LIB[v['clip']['id']]['shows']}")

def render(v, n):
    check_footage(v)
    k = v["id"]; rows = v["rows"]
    # Headline on frame 0, first row in place by 0.4 s, full chart holds, then 1.5 s of the app (tools/app_endcard.py).
    t0, step, hold = 0.08, v.get("step", 1.25), v.get("hold", 3.0)
    chart_end = round(t0 + step * len(rows) + hold, 2); dur = round(chart_end + app_endcard.SEC, 2)
    head, ytop = header_png(v, k)
    ytop = v.get("rows_y", ytop)  # rank videos: rows sit low so the lift stays visible above them
    inputs = ["-i", background(v, k, dur), "-loop", "1", "-i", head]
    for i, r in enumerate(rows): inputs += ["-loop", "1", "-i", row_png(r, i, k)]
    inputs += ["-loop", "1", "-i", mark_png(v, k), "-loop", "1", "-i", app_endcard.card(f"{TMP}/{k}_endcard.png")]
    # headline is there from the first frame (it used to fade in, so every chart opened with no words); rows slide in from the left with ease-out, one per step
    fc = "[1:v]format=rgba[h];[0:v][h]overlay=0:0:shortest=1[s0]"
    for i in range(len(rows)):
        ts = t0 + step * i; y = ytop + i * (ROW_H + GAP) - 14
        xe = f"if(lt(t,{ts}),-{W},if(lt(t,{ts+0.32}),{X0-20}-({W}+{X0-20})*pow(1-(t-{ts})/0.32,3),{X0-20}))"
        fc += f";[s{i}][{i+2}:v]overlay=x='{xe}':y={y}:enable='gte(t,{ts})'[s{i+1}]"
        last = i + 1
    ym = ytop + len(rows) * (ROW_H + GAP) + 6; tm = t0 + step * len(rows)
    fc += f";[{len(rows)+2}:v]format=rgba,fade=t=in:st={tm}:d=0.3:alpha=1[m];[s{last}][m]overlay=0:{ym}[c];[c][{len(rows)+3}:v]overlay=0:0:enable='gte(t,{chart_end})',format=yuv420p[v]"
    silent = f"{TMP}/{k}_v.mp4"
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", fc, "-map", "[v]", "-t", str(dur), "-r", str(FPS),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", silent])
    track = os.path.join(AUDIO, v["music"] + ".m4a"); out = os.path.join(OUT, f"{n:02d}-{k}.mp4")
    af = f"atrim=0:{dur},afade=t=in:d=0.05,afade=t=out:st={max(0, dur-0.7)}:d=0.7,loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.85:level=false"
    run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-stream_loop", "-1", "-i", track, "-filter_complex", f"[1:a]{af}[a]",
         "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-maxrate", "8M", "-bufsize", "16M",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out])
    # never keep a silent file (Mike's hard rule)
    vol = subprocess.run(["ffmpeg", "-i", out, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    mean = float(vol.split("mean_volume:")[1].split("dB")[0])
    if mean < -40: os.remove(out); sys.exit(f"{out} is silent ({mean} dB) - removed")
    print(f"{out}  {dur:.1f}s  audio {mean:.1f} dB")

if __name__ == "__main__":
    data = json.load(open(os.path.join(HERE, os.environ.get("CHART", "chart1.json"))))
    only = set(sys.argv[1:])
    for n, v in enumerate(data["videos"], 1):
        if (not only or v["id"] in only) and not v.get("dropped"): render(v, n)
