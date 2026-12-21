"""Hook-list concepts with real-looking people + app promotion (Dec 20, 2026).

Mike: "make sure to also promote the app. Not just generic videos." So every video:
  - shows an Overload brand chip from frame 0,
  - pays off on a REAL Overload screen (batch2/screens) that proves the line,
  - ends on an App Store card (icon, name, "Free on the App Store", search term).
Footage: Veo 3.1 Lite via ElevenLabs (real/clips/h*.mp4) -> post with isAiGenerated: true.

  h1-notes   "Stop planning workouts in your Notes app" (nicksrv checklist flip You -> Overload) -> block/01 time picker
  h4-stairs  "Nobody prepared me for day 2 after leg day" -> recovery/01 per-muscle recovery %
  h2-bench   "Same bench. Same weight. 8 weeks." log cards -> plateau/01 stall warning -> prshot/01 PR target

Usage: python3 real/render_hooks.py [h1-notes h4-stairs h2-bench]
"""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "texts")); sys.path.insert(0, HERE)
import render_texts as rt
from render_real import frames, encode, dim_blur
W, H, FPS = rt.W, rt.H, rt.FPS
OUT = os.path.join(HERE, "videos"); TMP = "/tmp/hooks"; os.makedirs(TMP, exist_ok=True)
SCR = os.path.join(ROOT, "batch2", "screens")
F = rt.F; XB, SB, MD = rt.F_XB, rt.F_SB, rt.F_MD
ORANGE, WHITE, GREY = rt.ORANGE, rt.WHITE, (170, 170, 178)
END = 2.4

def ease(k): k = min(1.0, max(0.0, k)); return k * k * (3 - 2 * k)

def brand_chip(im, a=1.0):
    """Small 'Overload' app chip, top-left, on every footage frame."""
    f = F(SB, 38); w = 96 + int(f.getlength("Overload")) + 34
    chip = rt.rounded((w, 76), 38, (0, 0, 0, int(150 * a))); chip.alpha_composite(rt.icon(56), (12, 10))
    ImageDraw.Draw(chip).text((82, 38), "Overload", font=f, fill=(255, 255, 255, int(255 * a)), anchor="lm")
    im.alpha_composite(chip, (56, 190))

def headline(im, l1, l2, strike=0.0, y=370, pop=1.0):
    d = ImageDraw.Draw(im); f = F(XB, 84)
    sc = 1.0 + 0.12 * (1 - ease(pop))
    for i, (txt, col) in enumerate([(l1, WHITE), (l2, ORANGE)]):
        if not txt: continue
        base = 84
        while F(XB, base).getlength(txt) > 960: base -= 2
        ff = F(XB, int(base * sc)); yy = y + i * 104
        d.text((W // 2, yy), txt, font=ff, fill=col, anchor="mm", stroke_width=9, stroke_fill=(0, 0, 0))
        if i == 1 and strike > 0:
            tw = ff.getlength(txt); x0 = W // 2 - tw / 2 - 10; x1 = x0 + (tw + 20) * ease(strike)
            d.line([x0, yy + 4, x1, yy - 2], fill=(235, 40, 40), width=14)

def end_card(u, pre=None):
    """App Store card. u = seconds into the card."""
    im = Image.new("RGBA", (W, H), (10, 10, 12, 255)); d = ImageDraw.Draw(im)
    glow = Image.new("L", (W, H), 0); ImageDraw.Draw(glow).ellipse([140, 360, 940, 1160], fill=110)
    im.alpha_composite(Image.merge("RGBA", [Image.new("L", (W, H), c) for c in ORANGE] + [glow.filter(ImageFilter.GaussianBlur(160))]))
    k = ease(u / 0.35); sz = int(300 * (0.7 + 0.3 * k)); ic = rt.icon(sz)
    im.alpha_composite(ic, ((W - sz) // 2, 610 - sz // 2))
    if pre: d.text((W // 2, 330), pre, font=F(XB, 74), fill=WHITE, anchor="mm")
    d.text((W // 2, 870), "Overload", font=F(XB, 120), fill=WHITE, anchor="mm")
    d.text((W // 2, 965), "Gym Workout Planner", font=F(SB, 50), fill=GREY, anchor="mm")
    k2 = ease((u - 0.3) / 0.3)
    if k2 > 0:
        pw, ph = 760, 132; pill = rt.rounded((pw, ph), 66, ORANGE + (int(255 * k2),))
        ImageDraw.Draw(pill).text((pw // 2, ph // 2), "Free on the App Store", font=F(XB, 58), fill=(255, 255, 255, int(255 * k2)), anchor="mm")
        im.alpha_composite(pill, ((W - pw) // 2, 1100 + int(40 * (1 - k2))))
        d.text((W // 2, 1310), "Search \u201cOverload Gym\u201d", font=F(MD, 48), fill=(220, 220, 225, int(255 * k2)), anchor="mm")
    return im

def screen(name, tag, focus, hl):
    shot = Image.open(os.path.join(SCR, name)).convert("RGB")
    return lambda u: rt.screen_frame(shot, focus, tag, u, hl)

# ---------- h1-notes ----------
ROWS = ["Pick today's exercises", "Track every set", "Know when to add weight", "Balance every muscle"]
def checklist(t0, tt):
    card = rt.rounded((960, 640), 44, (250, 250, 252, 245)); d = ImageDraw.Draw(card)
    d.text((48, 62), "Who does the work?", font=F(SB, 40), fill=(110, 110, 118), anchor="lm")
    done = sum(1 for j in range(4) if tt >= t0 + 0.55 + j * 0.95)
    d.text((912, 62), f"{done}/4", font=F(SB, 40), fill=ORANGE if done else (110, 110, 118), anchor="rm")
    for j, r in enumerate(ROWS):
        y = 150 + j * 118; d.line([48, y - 30, 912, y - 30], fill=(228, 228, 232), width=2)
        d.text((48, y + 26), r, font=F(SB, 44), fill=(20, 20, 24), anchor="lm")
        tj = t0 + 0.55 + j * 0.95
        if tt < tj:
            p = rt.rounded((130, 64), 32, (232, 232, 236)); ImageDraw.Draw(p).text((65, 32), "You", font=F(SB, 36), fill=(90, 90, 98), anchor="mm")
            card.alpha_composite(p, (912 - 130, y - 6))
        else:
            k = ease((tt - tj) / 0.18); pw = 250; p = rt.rounded((pw, 64), 32, ORANGE + (255,))
            p.alpha_composite(rt.icon(44, 12), (12, 10)); ImageDraw.Draw(p).text((66, 32), "Overload", font=F(XB, 36), fill=WHITE, anchor="lm")
            ps = p.resize((max(1, int(pw * (0.6 + 0.4 * k))), max(1, int(64 * (0.6 + 0.4 * k)))), Image.LANCZOS)
            card.alpha_composite(ps, (912 - ps.width, y + 26 - ps.height // 2))
    return card

def h1():
    clip = os.path.join(HERE, "clips", "h1-notes.mp4"); fs = frames(clip); tA = len(fs) / FPS
    T_C = tA; T_S = T_C + 0.55 + 3 * 0.95 + 1.6; T_E = T_S + 3.4; dur = T_E + END
    freeze = dim_blur(fs[-1], 0.55)
    scr = screen("block/01.png", ["Pick your time.", "Overload builds the workout."], 0.0, [0.47, 0.67])
    ev = [(0.0, "swoosh"), (1.1, "swoosh"), (T_C, "swoosh")] + [(T_C + 0.55 + j * 0.95, "pop") for j in range(4)] + [(T_S, "swoosh"), (T_E, "chime")]
    def gen():
        for i in range(int(round(dur * FPS))):
            tt = i / FPS
            if tt < T_C:
                im = fs[min(i, len(fs) - 1)].copy(); brand_chip(im)
                headline(im, "Stop planning workouts", "in your Notes app", strike=(tt - 1.1) / 0.35, pop=tt / 0.2)
            elif tt < T_S:
                im = freeze.copy(); brand_chip(im)
                headline(im, "Stop planning workouts", "in your Notes app", strike=1.0)
                c = checklist(T_C, tt); rise = int(500 * (1 - ease((tt - T_C) / 0.3)))
                im.alpha_composite(c, ((W - c.width) // 2, 640 + rise))
                if tt > T_S - 1.3:
                    ImageDraw.Draw(im).text((W // 2, 1420), "Let Overload do it.", font=F(XB, 92), fill=ORANGE, anchor="mm", stroke_width=9, stroke_fill=(0, 0, 0))
            elif tt < T_E: im = scr(tt - T_S)
            else: im = end_card(tt - T_E)
            yield im
    mix("h1-notes", gen(), clip, tA, dur, ev, clip_vol=1.5, music_lo=0.18)

# ---------- h4-stairs ----------
def h4():
    clip = os.path.join(HERE, "clips", "h4-stairs.mp4"); fs = frames(clip); tA = len(fs) / FPS
    T_S = tA; T_E = T_S + 3.6; dur = T_E + END
    scr = screen("recovery/01.png", ["Overload shows how recovered", "every muscle is."], 0.25, [0.45, 0.77])
    ev = [(T_S, "swoosh"), (T_E, "chime")]
    def gen():
        for i in range(int(round(dur * FPS))):
            tt = i / FPS
            if tt < T_S:
                im = fs[min(i, len(fs) - 1)].copy(); brand_chip(im)
                headline(im, "Nobody prepared me for", "day 2 after leg day", pop=tt / 0.2)
            elif tt < T_E: im = scr(tt - T_S)
            else: im = end_card(tt - T_E, pre="Train smarter tomorrow.")
            yield im
    mix("h4-stairs", gen(), clip, tA, dur, ev, clip_vol=1.7, music_lo=0.12)

# ---------- h2-bench ----------
LOG = [("Week 1", 1.0), ("Week 2", 1.6), ("Week 4", 2.2), ("Week 8", 2.8)]
def logcard(tt):
    shown = [w for w, t in LOG if tt >= t]
    if not shown: return None
    h = 90 + 104 * len(shown); card = rt.rounded((640, h), 36, (12, 12, 14, 225)); d = ImageDraw.Draw(card)
    d.text((36, 52), "BENCH PRESS LOG", font=F(SB, 32), fill=GREY, anchor="lm")
    for j, w in enumerate(shown):
        y = 120 + j * 104; d.text((36, y), w, font=F(SB, 50), fill=WHITE, anchor="lm")
        d.text((604, y), "135 \u00d7 8", font=F(XB, 56), fill=WHITE, anchor="rm")
    return card

def h2():
    # Real Mixkit 100543 (full reps to the chest). Both Veo takes stopped short of the chest (Mike, Dec 20).
    clip = os.path.join(HERE, "clips", "h2-bench-real.mp4"); fs = frames(clip); tA = len(fs) / FPS
    T_S1 = tA; T_S2 = T_S1 + 3.4; T_E = T_S2 + 3.4; dur = T_E + END
    s1 = screen("plateau/01.png", ["Overload catches the stall", "and tells you what to do."], 0.0, [0.30, 0.46])
    s2 = screen("prshot/01.png", ["Then it sets your", "next PR target."], 0.0, [0.29, 0.45])
    ev = [(0.0, "swoosh")] + [(t, "pop") for _, t in LOG] + [(3.9, "swoosh"), (T_S1, "swoosh"), (T_S2, "swoosh"), (T_E, "chime")]
    def gen():
        for i in range(int(round(dur * FPS))):
            tt = i / FPS
            if tt < T_S1:
                im = fs[min(i, len(fs) - 1)].copy(); brand_chip(im)
                headline(im, "Same bench. Same weight.", "8 weeks straight.", pop=tt / 0.2)
                c = logcard(tt)
                if c: im.alpha_composite(c, (W - 640 - 56, 1700 - c.height))
                if tt >= 3.9:
                    k = ease((tt - 3.9) / 0.2); f = F(XB, int(96 * (1.25 - 0.25 * k)))
                    ImageDraw.Draw(im).text((W // 2, 600), "That's not progress.", font=f, fill=ORANGE, anchor="mm", stroke_width=10, stroke_fill=(0, 0, 0))
            elif tt < T_S2: im = s1(tt - T_S1)
            elif tt < T_E: im = s2(tt - T_S2)
            else: im = end_card(tt - T_E, pre="Ready to stop guessing?")
            yield im
    mix("h2-bench", gen(), clip, tA, dur, ev, clip_vol=1.0, music_lo=0.5)

# ---------- audio mix ----------
def mix(name, frame_iter, clip, tA, dur, events, clip_vol, music_lo):
    silent = f"{TMP}/{name}_v.mp4"; encode(frame_iter, silent)
    sfx = f"{TMP}/{name}_sfx.wav"; rt.sfx_track(events, dur, sfx)
    out = os.path.join(OUT, f"{name}.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", clip, "-i", rt.MUSIC, "-i", sfx, "-filter_complex",
                    f"[1:a]volume={clip_vol},atrim=0:{tA},apad,atrim=0:{dur}[c];"
                    f"[2:a]atrim=0:{dur},asetpts=N/SR/TB,volume='if(lt(t,{tA}),{music_lo},0.55)':eval=frame,afade=t=out:st={dur-0.6}:d=0.6[m];"
                    "[3:a]volume=1.4[s];[c][m][s]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-t", str(dur), out], check=True)
    print(out, round(dur, 2))

if __name__ == "__main__":
    want = sys.argv[1:] or ["h1-notes", "h4-stairs", "h2-bench"]
    for k, fn in [("h1-notes", h1), ("h4-stairs", h4), ("h2-bench", h2)]:
        if k in want: fn()
