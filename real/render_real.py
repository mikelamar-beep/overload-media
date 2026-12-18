"""Real-looking-people tests (Dec 18, 2026). Mike: "We need real looking people, with real engaging content."

Footage is AI-generated with Veo 3.1 Lite (ElevenLabs), so every post goes out labeled AI-generated
(isAiGenerated: true). Overlays and the app screen payoff reuse texts/render_texts.py.

  r1-legs     "Overload texts you": a lifter on a bench gets the notification on frame 0 (banner + chime), reads it,
              looks up at the camera and mutters "...what about them?" The thread continues over a dimmed freeze of
              him, then the real Overload screen (Hamstrings 3/10-20 sets, last 7 days) is highlighted.
  d1-curl     "Gym documentary": species card on frame 0 ("THE CURL-RACK MALE / Bicepus maximus"), curl-rack clip,
              squat-rack walk-away on "Legs?", then the real Overload sets screen on "tracks every set". Narration:
              ElevenLabs library voice "Magellan - Deep Documentary Narrator" (CJlEMfhTiz6ruIfdcWB8), eleven_v4.

Usage: python3 real/render_real.py [r1-legs|d1-curl]   (clips in real/clips/, narration in doc/vo/)
"""
import os, subprocess, sys, json, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "texts"))
import render_texts as rt
W, H, FPS = rt.W, rt.H, rt.FPS
OUT = os.path.join(HERE, "videos"); TMP = "/tmp/real"; os.makedirs(OUT, exist_ok=True); os.makedirs(TMP, exist_ok=True)
SERIF_B = "/usr/share/fonts/truetype/google-fonts/ofl/crimsontext/CrimsonText-Bold.ttf"
SERIF_I = "/usr/share/fonts/truetype/google-fonts/ofl/crimsontext/CrimsonText-Italic.ttf"

def frames(path, start=0.0, dur=None):
    """Decode a clip to 1080x1920 RGB frames at 30 fps."""
    args = ["ffmpeg", "-v", "error", "-ss", str(start), "-i", path]
    if dur: args += ["-t", str(dur)]
    args += ["-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(args, capture_output=True, check=True).stdout
    n = len(raw) // (W * H * 3)
    return [Image.frombuffer("RGB", (W, H), raw[i * W * H * 3:(i + 1) * W * H * 3]).convert("RGBA") for i in range(n)]

def encode(frame_iter, out):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    n = 0
    for fr in frame_iter: p.stdin.write(fr.convert("RGB").tobytes()); n += 1
    p.stdin.close(); p.wait(); return n

def dim_blur(im, k=0.42):
    b = im.filter(ImageFilter.GaussianBlur(14)); return Image.blend(Image.new("RGBA", im.size, (0, 0, 0, 255)), b, k)

# ---------------- r1-legs ----------------
def r1():
    clip = os.path.join(HERE, "clips", "r1-bench-phone.mp4")
    fs = frames(clip); tA = len(fs) / FPS
    card = rt.notif_card("We need to talk about your legs.")
    thread = [("o", "We need to talk about your legs."), ("u", "what about them"), ("o", "Exactly."),
              ("u", "i did leg extensions"), ("o", "That's quads. Hamstrings got 3 sets all week."), ("o", "Here's the receipt.")]
    items = []; t = tA; events = [(0.0, "chime")]
    for j, (s, text) in enumerate(thread):
        if j < 2: items.append((s, rt.bubble(s, text), tA + 0.05 * j)); continue
        if s == "o": t += rt.TYPE
        items.append((s, rt.bubble(s, text), t)); events.append((t, "pop" if s == "o" else "swoosh"))
        t += rt.STEP - (rt.TYPE if s == "o" else 0) + (0.12 if s == "o" else 0)
    events.insert(1, (tA, "swoosh"))
    t_screen = t + 0.25; dur = t_screen + rt.SCREEN; events.append((t_screen, "swoosh"))
    freeze = dim_blur(fs[-1]); shot = Image.open(os.path.join(ROOT, "batch2/screens/growth/01.png")).convert("RGB")
    hdr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); hdr.alpha_composite(rt.chat_chrome().crop((0, 0, W, rt.HEAD - 30)), (0, 0))

    def gen():
        for i in range(int(round(dur * FPS))):
            tt = i / FPS
            if tt < tA:
                im = fs[min(i, len(fs) - 1)].copy()
                if tt < 3.4:
                    c = card; dx = int(22 * np.sin(tt * 70) * np.exp(-tt * 9)) if tt < 0.45 else 0
                    im.alpha_composite(c, ((W - c.width) // 2 + dx, 1180))
                if 3.6 <= tt:
                    f = ImageFont.truetype(rt.F_XB, 72); d = ImageDraw.Draw(im)
                    d.text((W // 2, 1420), "...what about them?", font=f, fill=rt.WHITE, anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
                yield im
            elif tt < t_screen:
                bg = freeze.copy(); chat = rt.chat_frame(Image.new("RGBA", (W, H), (0, 0, 0, 0)), items, tt)
                bg.alpha_composite(chat); bg.alpha_composite(hdr); yield bg
            else:
                yield rt.screen_frame(shot, 1.0, ["Overload counts your sets", "for every muscle, every week."], tt - t_screen, [0.872, 0.912])
    silent = f"{TMP}/r1_v.mp4"; encode(gen(), silent)
    sfx = f"{TMP}/r1_sfx.wav"; rt.sfx_track(events, dur, sfx)
    out = os.path.join(OUT, "r1-legs.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", clip, "-i", rt.MUSIC, "-i", sfx, "-filter_complex",
                    f"[1:a]volume=1.6,apad,atrim=0:{dur}[c];"
                    f"[2:a]atrim=0:{dur},asetpts=N/SR/TB,volume='if(lt(t,{tA}),0.12,0.5)':eval=frame,afade=t=out:st={dur-0.6}:d=0.6[m];"
                    "[3:a]volume=1.6[s];[c][m][s]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-t", str(dur), out], check=True)
    print(out, round(dur, 2))

# ---------------- d1-curl ----------------
WORDS = None
def caption(im, words, tt, key=("arms,", "Legs?", "again.", "set.")):
    """Show the current narration phrase (words since the last pause), 2 lines max, lower third."""
    live = [w for w in words if w[1] <= tt]
    if not live: return
    # phrase = trailing words after the last gap > 0.6 s
    ph = [live[-1]]
    for a, b in zip(live[-2::-1], live[::-1]):
        if b[1] - a[1] > 0.9 or len(ph) >= 6: break
        ph.insert(0, a)
    if tt - ph[-1][1] > 1.6: return
    f = ImageFont.truetype(rt.F_XB, 66); d = ImageDraw.Draw(im)
    lines = rt.wrap(" ".join(w for w, _ in ph), f, 900); y = 1340
    for ln in lines:
        x = (W - f.getlength(ln)) / 2
        for wd in ln.split():
            col = rt.ORANGE if wd in key else rt.WHITE
            d.text((x, y), wd, font=f, fill=col, stroke_width=7, stroke_fill=(0, 0, 0))
            x += f.getlength(wd + " ")
        y += 84

def species_card(im, a):
    if a <= 0: return
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.rectangle([0, 0, W, 360], fill=(0, 0, 0, int(150 * a)))
    d.text((80, 150), "THE CURL-RACK MALE", font=ImageFont.truetype(SERIF_B, 92), fill=(255, 255, 255, int(255 * a)), anchor="lm")
    d.text((84, 250), "Bicepus maximus", font=ImageFont.truetype(SERIF_I, 64), fill=(255, 180, 120, int(255 * a)), anchor="lm")
    d.line([84, 300, 520, 300], fill=(255, 107, 26, int(255 * a)), width=4)
    im.alpha_composite(ov)

def d1():
    words = [(w.split("@")[0], float(w.split("@")[1])) for w in open(os.path.join(ROOT, "doc/vo/d1-curl.words")).read().split()]
    a = frames(os.path.join(HERE, "clips", "d1-curl-mirror.mp4"))
    b = frames(os.path.join(HERE, "clips", "d1-squat-walkaway.mp4"), 0.0)
    T_B, T_S = 6.0, 9.2; vo_len = 13.24; dur = vo_len + 1.2
    shot = Image.open(os.path.join(ROOT, "batch2/screens/growth/01.png")).convert("RGB")
    def gen():
        for i in range(int(round(dur * FPS))):
            tt = i / FPS
            if tt < T_B: im = a[min(i, len(a) - 1)].copy(); species_card(im, 1.0 if tt < 3.6 else max(0, 1 - (tt - 3.6) / 0.4))
            elif tt < T_S: im = b[min(i - int(T_B * FPS), len(b) - 1)].copy()
            else: im = rt.screen_frame(shot, 1.0, ["Overload counts every set", "for every muscle."], tt - T_S, [0.872, 0.912]); yield im; continue
            caption(im, words, tt); yield im
    silent = f"{TMP}/d1_v.mp4"; encode(gen(), silent)
    out = os.path.join(OUT, "d1-curl.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", os.path.join(ROOT, "doc/vo/d1-curl.mp3"),
                    "-i", os.path.join(HERE, "clips", "d1-curl-mirror.mp4"), "-i", os.path.join(HERE, "clips", "d1-squat-walkaway.mp4"), "-filter_complex",
                    f"[1:a]volume=1.5,apad,atrim=0:{dur}[n];[2:a]volume=0.35,atrim=0:{T_B}[x];[3:a]volume=0.35,atrim=0:{T_S-T_B}[y];"
                    f"[x][y]concat=n=2:v=0:a=1,apad,atrim=0:{dur}[amb];[n][amb]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-t", str(dur), out], check=True)
    print(out, round(dur, 2))

if __name__ == "__main__":
    want = sys.argv[1:] or ["r1-legs", "d1-curl"]
    if "r1-legs" in want: r1()
    if "d1-curl" in want: d1()
