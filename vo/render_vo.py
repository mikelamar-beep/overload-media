"""Overload voiceover videos (1080x1920).

Each video: the batch-1 stock hook (first 2.9 s of an existing video, headline included),
then real app screens with a slow push-in, then the batch-2 end card.
Voice: Kokoro TTS (open-source), one clip per phrase so captions line up exactly.
Music: the same video's licensed Mixkit track, ducked under the voice.

Usage: python3 vo/render_vo.py [id ...]
"""
import os, subprocess, sys, json
import soundfile as sf
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "vo", "videos"); TMP = "/tmp/votmp_" + os.environ.get("VOICE", "am_michael")
os.makedirs(OUT, exist_ok=True); os.makedirs(TMP, exist_ok=True)
FONT = os.path.join(ROOT, "haystack", "fonts", "InterDisplay-ExtraBold.otf")
W, H, FPS = 1080, 1920, 30
BG = (14, 16, 18); ORANGE = (255, 107, 26)
HOOK_LEN = 2.9
VOICE = os.environ.get("VOICE", "am_michael"); SPEED = float(os.environ.get("SPEED", "1.0"))

VIDEOS = [
    {"id": "vo-beat-last-week", "src": "batch1/05-pr-card.mp4",
     "screens": [("prshot/01.png", 0), ("prshot/03.png", 0), ("streak/01.png", 0)],
     "lines": ["Beat last week. Every week.",
               "Overload gives every lift a target from your last session,",
               "so you always know the number to hit.",
               "Hit it, and that's a new PR.",
               "Stack those up every week, and you grow.",
               "Search Overload Gym on the App Store."]},
    {"id": "vo-back-day-hour", "src": "batch1/06-back-day-1hr.mp4",
     "screens": [("time/01.png", 0), ("recovery/02.png", 0), ("time/02.png", 0)],
     "lines": ["Got an hour? Back day is built.",
               "Pick your time and your muscles,",
               "and Overload plans the whole session. Warm-ups, working sets, the right lifts.",
               "It learns how fast you train, so you finish right on time.",
               "Search Overload Gym on the App Store."]},
    {"id": "vo-still-sore", "src": "batch1/10-recovery.mp4",
     "screens": [("recovery/01.png", 0), ("recovery/02.png", 0)],
     "lines": ["Still sore? Train something else.",
               "Overload tracks recovery for every muscle,",
               "so you can see what's actually ready today.",
               "Hit what's fresh, rest what's beat up, and keep growing.",
               "Search Overload Gym on the App Store."]},
]

VIDEOS2 = [
    {"id": "vo2-beat-last-week", "src": "batch1/05-pr-card.mp4", "hook_lines": 2,
     "screens": [("prshot/01.png", 0), ("prshot/03.png", 0), ("streak/01.png", 0)],
     "lines": ["Beat last week.", "Every week.",
               "Every lift in Overload has a target.",
               "It's your number from last session.",
               "Hit it.",
               "That's a new PR.",
               "Do it again next week.",
               "That's how you grow.",
               "Search Overload Gym on the App Store."]},
    {"id": "vo2-back-day-hour", "src": "batch1/06-back-day-1hr.mp4", "hook_lines": 2,
     "screens": [("time/01.png", 0), ("recovery/02.png", 0), ("time/02.png", 0)],
     "lines": ["Got an hour?", "Back day is built.",
               "Pick your time.",
               "Pick your muscles.",
               "Overload plans the whole session.",
               "Warm-ups. Working sets. The right lifts.",
               "It learns how fast you train,",
               "so you finish right on time.",
               "Search Overload Gym on the App Store."]},
    {"id": "vo2-still-sore", "src": "batch1/10-recovery.mp4", "hook_lines": 2,
     "screens": [("recovery/01.png", 0), ("recovery/02.png", 0)],
     "lines": ["Still sore?", "Train something else.",
               "Overload tracks recovery for every muscle.",
               "So you can see what's ready today.",
               "Hit what's fresh.",
               "Rest what's beat up.",
               "And keep growing.",
               "Search Overload Gym on the App Store."]},
    # Dec 2026 readout: viewers left the ~17s voiceovers after ~2.4s. Short cut, under 10s.
    {"id": "vo3-still-sore-short", "src": "batch1/10-recovery.mp4", "hook_lines": 2,
     "screens": [("recovery/01.png", 0)],
     "lines": ["Still sore?", "Train something else.",
               "Overload shows what's recovered.",
               "Hit what's ready.",
               "Search Overload Gym."]},
]

def run(a):
    r = subprocess.run(a, capture_output=True, text=True)
    if r.returncode: raise SystemExit(f"failed: {' '.join(a)[:300]}\n{r.stderr[-1500:]}")

_k = None
def tts(text, path):
    global _k
    if _k is None:
        from kokoro_onnx import Kokoro
        _k = Kokoro("/home/claude/tts/kokoro.onnx", "/home/claude/tts/voices.bin")
    if ":" in VOICE:
        style = sum(_k.get_voice_style(n) * float(w) for n, w in (x.split(":") for x in VOICE.split(",")))
    else:
        style = VOICE
    s, sr = _k.create(text, voice=style, speed=SPEED, lang="en-us")
    # trim leading/trailing silence
    idx = np.where(np.abs(s) > 0.01)[0]
    s = s[max(0, idx[0] - int(0.03 * sr)): idx[-1] + int(0.08 * sr)]
    pitch = float(os.environ.get("PITCH", "0"))
    if pitch:
        raw = path + ".raw.wav"; sf.write(raw, s, sr)
        run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"rubberband=pitch={2 ** (pitch / 12):.4f}:formant=preserved", path])
        s, sr = sf.read(path, dtype="float32")
    else:
        sf.write(path, s, sr)
    return len(s) / sr, sr

def caption_png(text, path):
    font = ImageFont.truetype(FONT, 64)
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if font.getlength(t) > W - 160 and cur: lines.append(cur); cur = w
        else: cur = t
    lines.append(cur)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    lh = 80; y0 = int(H * 0.74) - lh * len(lines) // 2
    bw = max(font.getlength(ln) for ln in lines) + 70
    d.rounded_rectangle(((W - bw) / 2, y0 - 26, (W + bw) / 2, y0 + lh * len(lines) + 14), radius=28, fill=(0, 0, 0, 185))
    for i, ln in enumerate(lines):
        tw = font.getlength(ln); x = (W - tw) / 2; y = y0 + i * lh
        d.text((x, y), ln, font=font, fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
    img.save(path)

def chunks(line, dur):
    """Split a spoken line into caption chunks of <= 6 words, timed by word count."""
    w = line.split(); n = len(w)
    if n <= 7: return [(line, 0.0, dur)]
    k = (n + 5) // 6; size = -(-n // k); out = []; t = 0.0
    for i in range(0, n, size):
        part = w[i:i + size]; d = dur * len(part) / n
        out.append((" ".join(part), t, t + d)); t += d
    return out

def screen_clip(img, dur, path):
    shot = Image.open(os.path.join(ROOT, "batch2", "screens", img)).convert("RGB")
    shot = shot.resize((W, int(shot.height * W / shot.width)), Image.LANCZOS)
    frame = Image.new("RGB", (W, H), BG); frame.paste(shot.crop((0, 0, W, min(H, shot.height))), (0, 0))
    p = path + ".png"; frame.save(p); n = int(round(dur * FPS))
    vf = (f"scale={W*2}:{H*2},zoompan=z='1+0.04*on/{n}':x='iw/2-(iw/zoom/2)':y='ih*0.3-(ih/zoom*0.3)':d={n}:s={W}x{H}:fps={FPS},format=yuv420p")
    run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", p, "-vf", vf, "-frames:v", str(n), "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", path])

def render(v):
    k = v["id"]; gap = float(os.environ.get("GAP", "0.45")); lead = 0.25; hn = v.get("hook_lines", 1)
    clips = []
    for i, line in enumerate(v["lines"]):
        p = f"{TMP}/{k}_l{i}.wav"; d, sr = tts(line, p); clips.append((p, d))
    # timeline: line 0 over the hook, last line over the end card, the rest over screens
    starts = []; t = lead
    for i in range(hn):
        starts.append(t); t += clips[i][1] + (0.35 if i < hn - 1 else 0)
    body_start = max(HOOK_LEN, t + gap)
    t = body_start
    for i in range(hn, len(clips)):
        starts.append(t); t += clips[i][1] + gap
    end_start = starts[-1]
    endcard = os.path.join(ROOT, "batch2", "endcard.mp4")
    total = max(end_start + clips[-1][1] + 0.5, end_start + 2.4)
    # video: hook, screens (fill body_start..end_start), end card padded to the end
    hook = f"{TMP}/{k}_hook.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-t", str(body_start), "-i", os.path.join(ROOT, v["src"]), "-an",
         "-vf", f"fps={FPS},tpad=stop_mode=clone:stop_duration=2,format=yuv420p", "-t", str(body_start), "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", hook])
    body = end_start - body_start; per = body / len(v["screens"]); segs = [hook]
    for j, (img, _) in enumerate(v["screens"]):
        o = f"{TMP}/{k}_s{j}.mp4"; screen_clip(img, per, o); segs.append(o)
    ec = f"{TMP}/{k}_end.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-i", endcard, "-an", "-vf", f"fps={FPS},tpad=stop_mode=clone:stop_duration=5,format=yuv420p",
         "-t", str(total - end_start), "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", ec]); segs.append(ec)
    lst = f"{TMP}/{k}.txt"; open(lst, "w").write("".join(f"file '{s}'\n" for s in segs))
    silent = f"{TMP}/{k}_v.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent])
    # captions (skip line 0: the hook already shows it; skip the last: the end card shows it)
    overlays, inputs, fc, last = [], [], [], "0:v"
    caps = []
    for i in range(hn, len(clips) - 1):
        for txt, a, b in chunks(v["lines"][i], clips[i][1]):
            caps.append((txt, starts[i] + a, starts[i] + b + (gap if b >= clips[i][1] - 1e-6 else 0)))
    for n, (txt, a, b) in enumerate(caps):
        p = f"{TMP}/{k}_c{n}.png"; caption_png(txt, p); inputs += ["-i", p]
        fc.append(f"[{last}][{n+1}:v]overlay=0:0:enable='between(t,{a:.2f},{b:.2f})'[o{n}]"); last = f"o{n}"
    capped = f"{TMP}/{k}_cap.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-i", silent, *inputs, "-filter_complex", ";".join(fc), "-map", f"[{last}]",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", capped])
    # voice track
    sr = sf.info(clips[0][0]).samplerate; voice = np.zeros(int((total + 0.5) * sr), dtype=np.float32)
    for (p, d), s0 in zip(clips, starts):
        a, _ = sf.read(p, dtype="float32"); i0 = int(s0 * sr); voice[i0:i0 + len(a)] += a[: len(voice) - i0]
    vw = f"{TMP}/{k}_voice.wav"; sf.write(vw, voice, sr)
    out = os.path.join(OUT, f"{k}{os.environ.get('SUFFIX', '')}.mp4")
    fca = (f"[1:a]aresample=48000,highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,volume=1.6,asplit[vo][sc];"
           f"[2:a]aresample=48000,atrim=0:{total:.2f},volume=0.28,afade=t=out:st={total-1.0:.2f}:d=1.0[mus];"
           f"[mus][sc]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=300[duck];"
           f"[vo][duck]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    run(["ffmpeg", "-v", "error", "-y", "-i", capped, "-i", vw, "-stream_loop", "-1", "-i", os.path.join(ROOT, v["src"]),
         "-filter_complex", fca, "-map", "0:v", "-map", "[a]", "-t", f"{total:.2f}",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out])
    print(f"{out}  {total:.1f}s")
    return out

if __name__ == "__main__":
    only = set(sys.argv[1:])
    for v in VIDEOS:
        if not only or v["id"] in only: render(v)
    for v in VIDEOS2:
        if v["id"] in only: render(v)
