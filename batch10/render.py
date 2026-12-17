"""Renders Overload batch-10 videos (1080x1920, ~8-9 s) from batch10.json.

Value-first format: every beat is a stock cut (Mixkit dark-warehouse series, graded like batches 1-2) with a big
two-line headline that is on screen from the very first frame. No voiceover, no end card (loops cleanly).
A beat can instead be an app screen ("screen": ...), rendered with batch 2's screen_segment.
Beats with "mark": true get a small OVERLOAD wordmark.

Usage: python3 batch3/render.py [video-id ...]   (needs ffmpeg, Pillow, stock clips in $CLIPS, tracks in $AUDIO)
"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "batch2"))
import render as b2  # noqa: E402

W, H, FPS = b2.W, b2.H, b2.FPS
OUT = os.path.join(HERE, "videos"); TMP = "/tmp/b10tmp"
os.makedirs(OUT, exist_ok=True); os.makedirs(TMP, exist_ok=True)
HOOK_CUT, BEAT = 1.0, 2.0

def stock_cut(c, dur, o):
    src = os.path.join(b2.CLIPS, f"{c['id']}.mp4")
    sw, sh = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0", src], capture_output=True, text=True).stdout.strip().split(","))
    crop = ""
    if c.get("fit"):  # show the whole landscape frame (bar + arms) over a blurred fill
        n = int(dur * FPS)
        vf = (f"split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:2,eq=brightness=-0.25[bg];"
              f"[b]scale=1500:-2:flags=lanczos,crop={W}:ih:{int(c.get('x', 0.47)*1500 - W/2)}:0,eq=brightness=0.02:contrast=1.1:saturation=0.7[fg];[bg][fg]overlay=0:{int(c.get('y', 820))},"
              f"setsar=1,fps={FPS},vignette=PI/4,noise=alls=10:allf=t,format=yuv420p")
        b2.run(["ffmpeg", "-v", "error", "-y", "-ss", str(c["t"]), "-t", str(dur), "-i", src, "-filter_complex", vf, "-an", "-frames:v", str(n),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", o]); return
    if sw > sh:
        cw = int(sh * 9 / 16); x = max(0, min(sw - cw, int(sw * c.get("x", 0.5) - cw / 2))); crop = f"crop={cw}:{sh}:{x}:0,"
    n = int(dur * FPS)
    vf = (f"{crop}scale={W}:{H}:flags=lanczos,setsar=1,fps={FPS},"
          f"scale={int(W*1.06)}:{int(H*1.06)},crop={W}:{H}:'(iw-{W})/2*(1-n/{n})':'(ih-{H})/2*(1-n/{n})',"  # gentle push
          "eq=brightness=-0.09:contrast=1.12:saturation=0.55,vignette=PI/4,noise=alls=10:allf=t,format=yuv420p")
    b2.run(["ffmpeg", "-v", "error", "-y", "-ss", str(c["t"]), "-t", str(dur), "-i", src, "-vf", vf, "-an", "-frames:v", str(n),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", o])

def overlay_png(beat, k, i):
    a, b = beat["text"]; size = b2.fit_lines(a, b, 96)
    t = b2.italic_text([(a, b2.WHITE), (b, b2.ORANGE)], size=size)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas.alpha_composite(t, (0, int(H * 0.38 - t.height / 2)))
    if beat.get("mark"):
        f = ImageFont.truetype(b2.FONT, 38); d = ImageDraw.Draw(canvas)
        txt = "O V E R L O A D"; tw = d.textlength(txt, font=f)
        d.text(((W - tw) / 2 + 2, H * 0.62 + 2), txt, font=f, fill=(0, 0, 0, 160))
        d.text(((W - tw) / 2, H * 0.62), txt, font=f, fill=b2.ORANGE + (235,))
    p = f"{TMP}/{k}_t{i}.png"; canvas.save(p); return p

def beat_segment(beat, k, i):
    if "screen" in beat:
        return b2.screen_segment(None, k, f"4_{i}", {"img": beat["screen"], "y": beat.get("y", 0), "text": beat["text"], "dur": beat.get("dur", 2.4)})
    clips = beat["clips"]; dur = HOOK_CUT if len(clips) > 1 else beat.get("dur", BEAT)
    parts = []
    for j, c in enumerate(clips):
        o = f"{TMP}/{k}_b{i}_{j}.mp4"; stock_cut(c, dur, o); parts.append(o)
    lst = f"{TMP}/{k}_b{i}.txt"; open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    joined = f"{TMP}/{k}_b{i}j.mp4"
    b2.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])
    o = f"{TMP}/{k}_b{i}.mp4"
    b2.run(["ffmpeg", "-v", "error", "-y", "-i", joined, "-i", overlay_png(beat, k, i), "-filter_complex", "[0:v][1:v]overlay=0:0,format=yuv420p",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-r", str(FPS), o])
    return o

def render(v, n):
    k = v["id"]
    segs = [beat_segment(b, k, i) for i, b in enumerate(v["beats"])]
    lst = f"{TMP}/{k}_all.txt"; open(lst, "w").write("".join(f"file '{p}'\n" for p in segs))
    silent = f"{TMP}/{k}_v.mp4"
    b2.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-r", str(FPS), "-pix_fmt", "yuv420p", silent])
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", silent], capture_output=True, text=True).stdout)
    track = os.path.join(b2.AUDIO, v["music"] + ".m4a"); out = os.path.join(OUT, f"{n:02d}-{k}.mp4")
    af = f"atrim=0:{dur},afade=t=in:d=0.05,afade=t=out:st={max(0, dur - 0.6)}:d=0.6,loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.85:level=false"
    b2.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-stream_loop", "-1", "-i", track, "-filter_complex", f"[1:a]{af}[a]", "-map", "0:v", "-map", "[a]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-maxrate", "8M", "-bufsize", "16M", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out])
    print(f"{out}  {dur:.1f}s")

if __name__ == "__main__":
    data = json.load(open(os.path.join(HERE, "batch10.json")))
    only = set(sys.argv[1:])
    for n, v in enumerate(data["videos"], 1):
        if not only or v["id"] in only: render(v, n)
