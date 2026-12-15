"""'This or that' split-screen poll videos for @overloadlifts (Dec 15, 2026).

Top half = option 1 clip, bottom half = option 2 clip, a bold question banner across the middle, big
numbered badges with the exercise names, and a "Comment 1 or 2" pill that pops in. Music only, ~8 s.
Every clip shows exactly the exercise named on it (library/clips.json tags).

Usage: python3 versus/render_versus.py [id ...]
"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "chart"))
import render_chart as rc  # noqa: E402

W, H, FPS = rc.W, rc.H, rc.FPS; HALF = H // 2
OUT = os.path.join(HERE, "videos"); TMP = "/tmp/vstmp"
os.makedirs(OUT, exist_ok=True); os.makedirs(TMP, exist_ok=True)
C1, C2 = (92, 214, 74), (255, 107, 26)

def half_clip(c, dur, o):
    src = os.path.join(rc.CLIPS, f"{c['id']}.mp4")
    sw, sh = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height",
                                      "-of", "csv=p=0", src], capture_output=True, text=True).stdout.strip().split(","))
    ch = int(sw * HALF / W)
    if ch <= sh: crop = f"crop={sw}:{ch}:0:{int((sh - ch) * c.get('y', 0.5))}"
    else: cw = int(sh * W / HALF); crop = f"crop={cw}:{sh}:{int((sw - cw) * c.get('x', 0.5))}:0"
    rc.run(["ffmpeg", "-v", "error", "-y", "-ss", str(c["t"]), "-t", str(dur), "-i", src, "-vf",
            f"{crop},scale={W}:{HALF}:flags=lanczos,setsar=1,fps={FPS},eq=brightness=-0.06:contrast=1.1:saturation=0.75,format=yuv420p",
            "-an", "-frames:v", str(int(dur * FPS)), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", o])

def overlay(v, k):
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    # option badges
    for (name, col, y) in ((v["a"]["name"], C1, 210), (v["b"]["name"], C2, HALF + 150)):
        num = "1" if col == C1 else "2"; f = rc.font(rc.ANTON, 70); tw = d.textlength(name, font=f)
        x0 = (W - (tw + 150)) / 2
        d.rounded_rectangle([x0, y, x0 + tw + 150, y + 120], 28, fill=(12, 14, 16, 235), outline=col, width=5)
        d.rounded_rectangle([x0 + 12, y + 12, x0 + 108, y + 108], 20, fill=col)
        d.text((x0 + 60, y + 60), num, font=rc.font(rc.ANTON, 78), fill=(14, 16, 18), anchor="mm")
        d.text((x0 + 128, y + 60), name, font=f, fill=(255, 255, 255), anchor="lm")
    # middle question banner
    q1, q2 = v["question"]; fa = rc.fit(q1, rc.ANTON, 96, W - 120); fb = rc.fit(q2, rc.ANTON, 96, W - 120)
    bh = 250; d.rectangle([0, HALF - bh / 2, W, HALF + bh / 2], fill=(12, 14, 16, 240))
    d.rectangle([0, HALF - bh / 2, W, HALF - bh / 2 + 8], fill=C1); d.rectangle([0, HALF + bh / 2 - 8, W, HALF + bh / 2], fill=C2)
    d.text((W / 2, HALF - 52), q1, font=fa, fill=(255, 255, 255), anchor="mm")
    d.text((W / 2, HALF + 52), q2, font=fb, fill=(250, 214, 56), anchor="mm")
    p = f"{TMP}/{k}_ov.png"; rc.shadowed(c, 12, 160).save(p)
    # CTA pill
    c2 = Image.new("RGBA", (W, 160), (0, 0, 0, 0)); d2 = ImageDraw.Draw(c2); f = rc.font(rc.INTER_B, 54)
    t = v.get("cta", "COMMENT 1 OR 2 👇").replace(" 👇", ""); tw = d2.textlength(t, font=f)
    d2.rounded_rectangle([(W - tw) / 2 - 44, 20, (W + tw) / 2 + 44, 130], 55, fill=(250, 214, 56))
    d2.text((W / 2, 75), t, font=f, fill=(14, 16, 18), anchor="mm")
    p2 = f"{TMP}/{k}_cta.png"; c2.save(p2)
    return p, p2

sys.path.insert(0, os.path.join(ROOT, "library")); import assign  # noqa: E402
NAME_TAG = {"PULL-UPS": "pullup", "LAT PULLDOWN": "pulldown", "BENCH PRESS": "bench", "CHEST PRESS": "chestmachine",
            "BARBELL CURL": "curl", "DUMBBELL CURL": "dumbbellcurl", "SEATED ROW": "row", "SHOULDER PRESS": "shoulderpress"}

def render(v, n):
    for side in ("a", "b"):  # hard rule: each half must show exactly the exercise named on it
        o = v[side]; tag = NAME_TAG.get(o["name"]); tags = set(assign.LIB[o["clip"]["id"]]["tags"])
        if not tag or tag not in tags: sys.exit(f"{v['id']}: '{o['name']}' needs a clip tagged {tag!r}; {o['clip']['id']} shows {assign.LIB[o['clip']['id']]['shows']}")
    k = v["id"]; dur = v.get("dur", 8.0)
    a, b = f"{TMP}/{k}_a.mp4", f"{TMP}/{k}_b.mp4"; half_clip(v["a"]["clip"], dur, a); half_clip(v["b"]["clip"], dur, b)
    ov, cta = overlay(v, k); tc = 3.0
    fc = (f"[0:v][1:v]vstack=2[bg];[bg][2:v]overlay=0:0[s1];"
          f"[3:v]format=rgba,fade=t=in:st={tc}:d=0.25:alpha=1[c];[s1][c]overlay=0:{HALF + 300}:enable='gte(t,{tc})',format=yuv420p[v]")
    silent = f"{TMP}/{k}_v.mp4"
    rc.run(["ffmpeg", "-v", "error", "-y", "-i", a, "-i", b, "-loop", "1", "-i", ov, "-loop", "1", "-i", cta, "-filter_complex", fc,
            "-map", "[v]", "-t", str(dur), "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", silent])
    track = os.path.join(rc.AUDIO, v["music"] + ".m4a"); out = os.path.join(OUT, f"{k}.mp4")
    af = f"atrim=0:{dur},afade=t=in:d=0.05,afade=t=out:st={dur-0.7}:d=0.7,loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.85:level=false"
    rc.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-stream_loop", "-1", "-i", track, "-filter_complex", f"[1:a]{af}[a]",
            "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out])
    vol = subprocess.run(["ffmpeg", "-i", out, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    mean = float(vol.split("mean_volume:")[1].split("dB")[0])
    if mean < -40: os.remove(out); sys.exit(f"{out} silent - removed")
    print(f"{out}  {dur:.1f}s  audio {mean:.1f} dB")

if __name__ == "__main__":
    data = json.load(open(os.path.join(HERE, "versus1.json"))); only = set(sys.argv[1:])
    for n, v in enumerate(data["videos"], 1):
        if (not only or v["id"] in only) and not v.get("dropped"): render(v, n)
