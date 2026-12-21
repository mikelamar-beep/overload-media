#!/usr/bin/env python3
"""Motion-graphics explainer: "Here's what nobody tells you about Adventist dating" (Dec 20, 2026, batch 18 / 190).

Style borrowed from a nicksrv.clips "5 tools" TikTok Mike liked: big numbered "1 of 3" tiles that slam in,
kinetic words timed to the voice, a little mascot in the corner, real app UI near the end.
Hook formula #12 from Mike's trndr list ("Here's what nobody tells you about...").

Voice: ElevenLabs Nicole (eleven_v4), one take, word times from faster-whisper (TIMES below).
  python3 haystack/motion/nobody_tells.py <voice.mp3> <music.mp3> <out.mp4>
"""
import math, subprocess, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from render import end_card, search_pill, wrap, make_sfx, NAVY, GOLD, CREAM, FONT, W, H  # noqa: E402

FPS = 30
END = 37.4
IMG = HERE / 'ai' / 'images'
SCREEN = Path('/home/claude/haystack-app/assets/store/raw/filters-section.png')
INK = NAVY

# segment: (start, end, image, tile number)
SEGS = [(0.0, 3.4, 'a-scroll-tired', None), (3.4, 10.8, 'a-camp-meeting', 1),
        (10.8, 18.5, 'a-vegan-date', 2), (18.5, 24.0, 'a-phone-hope', 3)]
PLUG, ENDCARD = 24.0, 33.0
D = PLUG - 22.3   # plug animation times below were written for PLUG 22.3

# text items: (start, segment index, kind, text). kinds: small, big, gold, strike, chip
TEXT = [
    (-0.3, 0, 'big', "Here's what nobody tells you about"), (2.2, 0, 'huge', 'ADVENTIST DATING'),
    (4.3, 1, 'big', 'The pool is tiny.'), (6.6, 1, 'small', "New faces only show up when a big-name speaker packs the camp meeting tent."),
    (11.5, 2, 'small', "The first-date question isn't"), (13.2, 2, 'strike', '"What do you do?"'),
    (15.3, 2, 'chip', 'Vegan?'), (16.2, 2, 'chip', 'Vegetarian?'), (17.1, 2, 'chip', 'Clean meats?'),
    (19.3, 3, 'big', "Friday night isn't date night."), (21.7, 3, 'gold', 'Saturday night after sundown is.'),
]
STRIKE_AT = 14.0


def font(k, s):
    return ImageFont.truetype(FONT[k], s)


def ease(x):
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3


def back(x):  # overshoot ease for slams
    x = max(0.0, min(1.0, x)); c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


# ---------- mascot (same haystack character as haystack/mascot/make.py, drawn small) ----------
rng = np.random.default_rng(7)
STRAWS = [(rng.uniform(-1, 1), rng.uniform(0.05, 1), rng.uniform(-0.5, 0.5)) for _ in range(120)]


def mascot(cx, base, s, mouth, blink, tilt):
    size = int(900 * s) + 40
    L = Image.new('RGBA', (size, size), (0, 0, 0, 0)); g = ImageDraw.Draw(L)
    ox, oy = size / 2, size - 20
    w, h = 360 * s, 430 * s
    pts = [(ox + w * math.cos(a), oy - h * math.sin(a)) for a in [i * math.pi / 60 for i in range(61)]]
    g.polygon(pts + [(ox - w, oy), (ox + w, oy)], fill=(222, 170, 64))
    for u, v, dx in STRAWS:
        x = ox + u * w * 0.95 * math.sqrt(max(0, 1 - (v * 0.9) ** 2)); y = oy - v * h * 0.92
        g.line([(x, y), (x + dx * 60 * s, y + 70 * s)], fill=(176, 124, 36), width=max(1, int(6 * s)))
    for k in range(-3, 4):
        x = ox + k * 40 * s; g.line([(x, oy - h + 10 * s), (x + k * 12 * s, oy - h - 70 * s)], fill=(232, 186, 80), width=max(1, int(9 * s)))
    ey = oy - h * 0.58
    for sx in (-1, 1):
        ex = ox + sx * 120 * s
        if blink:
            g.line([(ex - 55 * s, ey), (ex + 55 * s, ey)], fill=(40, 25, 10), width=max(2, int(10 * s)))
        else:
            g.ellipse([ex - 62 * s, ey - 72 * s, ex + 62 * s, ey + 72 * s], fill='white', outline=(60, 40, 10), width=max(1, int(6 * s)))
            g.ellipse([ex - 26 * s + sx * 8 * s, ey - 20 * s, ex + 26 * s + sx * 8 * s, ey + 32 * s], fill=(25, 20, 15))
            g.ellipse([ex - 8 * s + sx * 8 * s, ey - 12 * s, ex + 6 * s + sx * 8 * s, ey + 2 * s], fill='white')
    my = oy - h * 0.3
    g.ellipse([ox - 70 * s, my - 10 * s - mouth * 45 * s, ox + 70 * s, my + 20 * s + mouth * 45 * s], fill=(110, 30, 30), outline=(60, 25, 10), width=max(1, int(6 * s)))
    for sx in (-1, 1):
        g.ellipse([ox + sx * 210 * s - 40 * s, my - 40 * s, ox + sx * 210 * s + 40 * s, my], fill=(240, 140, 110))
    L = L.rotate(tilt, center=(ox, oy), resample=Image.BICUBIC)
    return L, (int(cx - ox), int(base - oy))


# ---------- static pieces ----------
def photo(name):
    return Image.open(IMG / f'{name}.jpg').convert('RGB').resize((W, H), Image.LANCZOS)


PHOTOS = {n: photo(n) for _, _, n, _ in SEGS}
PANEL_H = 820


VIS_TOP = PANEL_H - 60          # photo shows below the panel; faces in these stills sit around y 300-800


def ken_burns(img, t, dur, k):
    z = 1.04 + 0.08 * (t / dur)
    vh = H - VIS_TOP
    cw, ch = int(W / z), int(vh / z)
    x = int((W - cw) * (0.5 + 0.3 * math.sin(k))); y = 230 + int((vh - ch) * 0.3)
    out = Image.new('RGB', (W, H), NAVY)
    out.paste(img.crop((x, y, x + cw, y + ch)).resize((W, vh), Image.BILINEAR), (0, VIS_TOP))
    return out


def panel_layer():
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((-40, -80, W + 40, PANEL_H + 20), 70, fill=(0, 0, 0, 110))
    L.alpha_composite(sh.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(L)
    d.rounded_rectangle((-40, -80, W + 40, PANEL_H), 70, fill=CREAM + (255,))
    for k in range(-PANEL_H, W, 90):
        d.line((k, 0, k + PANEL_H, PANEL_H), fill=(255, 252, 246, 255), width=22)
    d.rounded_rectangle((-40, -80, W + 40, PANEL_H), 70, outline=GOLD, width=6)
    return L


PANEL = panel_layer()
PILL = search_pill()


def text_block(kind, text):
    """Pre-render one text item to an RGBA strip."""
    if kind == 'chip':
        f = font('ExtraBold', 62); tmp = ImageDraw.Draw(Image.new('RGB', (1, 1)))
        tw = int(tmp.textlength(text, font=f))
        im = Image.new('RGBA', (tw + 70, 104), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, tw + 69, 103), 52, fill=GOLD)
        d.text((35, 14), text, font=f, fill='white')
        return im
    spec = {'small': ('SemiBold', 58, (90, 96, 112)), 'big': ('ExtraBold', 100, INK), 'huge': ('ExtraBold', 122, GOLD),
            'gold': ('ExtraBold', 104, GOLD), 'strike': ('ExtraBold', 96, INK)}[kind]
    f = font(spec[0], spec[1])
    tmp = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    lines = wrap(tmp, text, f, W - 160)
    lh = int(spec[1] * 1.15)
    im = Image.new('RGBA', (W, lh * len(lines) + 10), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        d.text(((W - d.textlength(l, font=f)) / 2, i * lh), l, font=f, fill=spec[2])
    return im


BLOCKS = [text_block(k, s) for _, _, k, s in TEXT]


def layout(seg):
    """y position of every text item in a segment (chips sit side by side on one row)."""
    items = [i for i, it in enumerate(TEXT) if it[1] == seg]
    pos, y = {}, 0
    chips = [i for i in items if TEXT[i][2] == 'chip']
    rows = [i for i in items if TEXT[i][2] != 'chip']
    total = sum(BLOCKS[i].height + 34 for i in rows) + (250 if chips else 0)
    y = 120 + max(0, (PANEL_H - 120 - total) // 2)
    for i in rows:
        pos[i] = ((W - BLOCKS[i].width) // 2, y); y += BLOCKS[i].height + 34
    if chips:
        rows_c, cur = [], []
        for i in chips:
            if cur and sum(BLOCKS[j].width + 20 for j in cur) + BLOCKS[i].width > W - 80:
                rows_c.append(cur); cur = []
            cur.append(i)
        rows_c.append(cur)
        for r in rows_c:
            tw = sum(BLOCKS[j].width for j in r) + 20 * (len(r) - 1); x = (W - tw) // 2
            for j in r:
                pos[j] = (x, y + 10); x += BLOCKS[j].width + 20
            y += 124
    return pos


LAYOUTS = {s: layout(s) for s in range(len(SEGS))}


def tile(n, p):
    """Big gold "n of 3" tile that slams into the centre."""
    s = back(p)
    L = Image.new('RGBA', (W, H), (0, 0, 0, int(110 * min(1, p * 3))))
    size = int(420 * s)
    if size > 10:
        t = Image.new('RGBA', (460, 460), (0, 0, 0, 0)); d = ImageDraw.Draw(t)
        d.rounded_rectangle((20, 20, 440, 440), 60, fill=(0, 0, 0, 90))
        t = t.filter(ImageFilter.GaussianBlur(14)); d = ImageDraw.Draw(t)
        d.rounded_rectangle((10, 6, 430, 426), 60, fill=GOLD)
        f = font('ExtraBold', 300); txt = str(n)
        d.text((220 - d.textlength(txt, font=f) / 2, 40), txt, font=f, fill='white')
        t = t.resize((size, size), Image.BILINEAR)
        L.alpha_composite(t, ((W - size) // 2 - 90, (H - size) // 2 - 80))
        d = ImageDraw.Draw(L); f2 = font('ExtraBold', 120)
        d.text(((W + size) // 2 - 60, (H) // 2 - 40), 'of 3', font=f2, fill=(255, 255, 255, int(255 * ease(p * 2))))
    return L


def chip_label(n):
    im = Image.new('RGBA', (300, 90), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = font('Bold', 48); t = f'{n} of 3'; tw = d.textlength(t, font=f)
    d.rounded_rectangle((0, 0, tw + 70, 84), 42, fill=NAVY)
    d.text((35, 14), t, font=f, fill=GOLD)
    return im.crop((0, 0, int(tw + 71), 85))


# plug scene
ICON = Image.open(HERE / 'icon.png').convert('RGBA').resize((220, 220), Image.LANCZOS)
_m = Image.new('L', (220, 220), 0); ImageDraw.Draw(_m).rounded_rectangle((0, 0, 219, 219), 50, fill=255); ICON.putalpha(_m)


def plug_bg():
    img = Image.new('RGB', (W, H), NAVY); d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line((0, y, W, y), fill=(int(31 + 30 * t), int(42 + 20 * t), int(68 - 10 * t)))
    return img.convert('RGBA')


PLUG_BG = plug_bg()
scr = Image.open(SCREEN).convert('RGBA')
SW = 760; SH = int(scr.height * SW / scr.width)
scr = scr.resize((SW, SH), Image.LANCZOS)
_m = Image.new('L', (SW, SH), 0); ImageDraw.Draw(_m).rounded_rectangle((0, 0, SW - 1, SH - 1), 46, fill=255); scr.putalpha(_m)
SCR = Image.new('RGBA', (SW + 60, SH + 60), (0, 0, 0, 0))
ImageDraw.Draw(SCR).rounded_rectangle((30, 40, SW + 30, SH + 40), 46, fill=(0, 0, 0, 140))
SCR = SCR.filter(ImageFilter.GaussianBlur(18)); SCR.alpha_composite(scr, (30, 22))


def plug_frame(t):
    img = PLUG_BG.copy(); d = ImageDraw.Draw(img)
    p = ease((t - PLUG) / 0.35)
    f1 = font('SemiBold', 60); a = "That's why we built"
    d.text(((W - d.textlength(a, font=f1)) / 2, 150 - 40 * (1 - p)), a, font=f1, fill=CREAM + (int(255 * p),))
    if t >= (23.1 + D):
        q = back((t - (23.1 + D)) / 0.35)
        s = max(1, int(220 * q)); ic = ICON.resize((s, s), Image.BILINEAR)
        f2 = font('ExtraBold', 140); d = ImageDraw.Draw(img)
        tw = d.textlength('Haystack', font=f2); x0 = int((W - (220 + 30 + tw)) / 2)
        img.alpha_composite(ic, (x0 + (220 - s) // 2, 300 + (220 - s) // 2))
        d = ImageDraw.Draw(img)
        d.text((x0 + 250, 330), 'Haystack', font=f2, fill=(255, 255, 255, int(255 * ease((t - (23.1 + D)) / 0.25))))
    if t >= (24.2 + D):
        q = ease((t - (24.2 + D)) / 0.3); f3 = font('Bold', 58)
        for i, l in enumerate(['Free dating app made', 'just for Adventists']):
            d.text(((W - d.textlength(l, font=f3)) / 2, 580 + i * 72 + 30 * (1 - q)), l, font=f3, fill=GOLD + (int(255 * q),))
    if t >= (26.8 + D):
        q = ease((t - (26.8 + D)) / 0.5)
        y = int(800 + (H - 800) * (1 - q))
        img.alpha_composite(SCR, ((W - SCR.width) // 2, y))
        # pulse rings on the Diet and Sabbath picks
        if t >= (27.5 + D):
            d = ImageDraw.Draw(img); k = (t - (27.5 + D)) % 1.0
            sx = (W - SCR.width) // 2 + 30; sy = y + 22; sc = SW / 777
            for (x0, y0, x1, y1), at in [((39, 330, 420, 418), (27.5 + D)), ((39, 786, 598, 864), (28.0 + D))]:
                if t >= at:
                    r = int(14 * k)
                    d.rounded_rectangle((sx + x0 * sc - r, sy + y0 * sc - r, sx + x1 * sc + r, sy + y1 * sc + r),
                                        30, outline=GOLD + (int(255 * (1 - k)),), width=8)
    return img


END_IMG = None


def end_frame(t):
    global END_IMG
    if END_IMG is None:
        p = Path('/tmp/hm/end.png'); end_card(p, 'Meet Adventist singles who get it'); END_IMG = Image.open(p).convert('RGBA')
    img = END_IMG.copy()
    # cover the static search text, then type it out
    d = ImageDraw.Draw(img)
    full = 'Haystack Adventist Dating'
    n = int(len(full) * ease((t - ENDCARD - 0.3) / 1.6))
    # find search bar row: drawn at y (see render.end_card); repaint inside the bar
    bar_y = None
    arr = np.asarray(END_IMG)[:, W // 2, :3]
    rows = np.where((arr == [238, 238, 242]).all(axis=1))[0]
    if len(rows):
        bar_y = rows[0]
        d.rounded_rectangle((200, bar_y + 8, W - 100, bar_y + 122), 10, fill=(238, 238, 242))
        f = font('Bold', 54); s = full[:n]
        d.text((215, bar_y + 33), s, font=f, fill=(20, 20, 30))
        if int(t * 2) % 2 == 0 or n < len(full):
            x = 215 + d.textlength(s, font=f) + 8
            d.rectangle((x, bar_y + 30, x + 5, bar_y + 100), fill=(0, 122, 255))
    q = ease((t - ENDCARD) / 0.3)
    if q < 1:
        img = Image.blend(PLUG_BG, img, q)
    return img


# ---------- audio-driven mouth ----------
def mouth_curve(voice):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', voice, '-ar', '16000', '-ac', '1', '-f', 's16le', '-'], capture_output=True).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    hop = 16000 // FPS
    rms = np.array([np.sqrt(np.mean(a[i * hop:(i + 1) * hop] ** 2) + 1e-9) for i in range(len(a) // hop)])
    rms = rms / (np.percentile(rms, 95) + 1e-6)
    return np.clip(rms, 0, 1)


def frame(t, mouth):
    if t >= ENDCARD:
        return end_frame(t)
    if t >= PLUG:
        img = plug_frame(t)
    else:
        si = max(i for i, s in enumerate(SEGS) if s[0] <= t)
        st, en, name, n = SEGS[si]
        img = ken_burns(PHOTOS[name], t - st, en - st, si).convert('RGBA')
        img.alpha_composite(PANEL)
        img.alpha_composite(PILL)
        lay = LAYOUTS[si]
        for i, (at, seg, kind, _) in enumerate(TEXT):
            if seg != si or t < at:
                continue
            p = ease((t - at) / 0.28)
            b = BLOCKS[i]
            if kind in ('huge', 'chip'):
                s = back((t - at) / 0.3)
                if s < 0.999:
                    bw, bh = max(1, int(b.width * s)), max(1, int(b.height * s))
                    b = b.resize((bw, bh), Image.BILINEAR)
                x, y = lay[i]; x += (BLOCKS[i].width - b.width) // 2; y += (BLOCKS[i].height - b.height) // 2
            else:
                x, y = lay[i]; y = int(y + 40 * (1 - p))
                if p < 1:
                    b = b.copy(); b.putalpha(b.getchannel('A').point(lambda v, p=p: int(v * p)))
            img.alpha_composite(b, (x, y))
            if kind == 'strike' and t >= STRIKE_AT:
                q = ease((t - STRIKE_AT) / 0.25); d = ImageDraw.Draw(img)
                f = font('ExtraBold', 96); tw = d.textlength(TEXT[i][3], font=f)
                x0 = (W - tw) / 2 - 20; yy = lay[i][1] + 62
                d.line((x0, yy, x0 + (tw + 40) * q, yy), fill=(214, 60, 60), width=14)
        if n:
            img.alpha_composite(chip_label(n), (60, 40 + 0))
            if t - st < 0.85:
                img.alpha_composite(tile(n, (t - st) / 0.45))
    # mascot in the corner, talking with the voice (hidden on the end card)
    if t >= PLUG:
        return img
    k = max(0, min(len(mouth) - 1, int(t * FPS) - 4))
    m = float(mouth[k]) if t < END - 1.5 else 0.0
    bob = math.sin(t * 5) * 6
    L, (ox, oy) = mascot(830, 1480 + bob, 0.26, m, (int(t * 10) % 37) == 0 and t > 1, math.sin(t * 2.2) * 4)
    img.alpha_composite(L, (ox, oy))
    return img


def main(voice, music, out):
    mouth = mouth_curve(voice)
    n = int(END * FPS)
    tmp = Path('/tmp/hm/190-silent.mp4')
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                           '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', str(tmp)],
                          stdin=subprocess.PIPE)
    for i in range(n):
        ff.stdin.write(frame(i / FPS, mouth).convert('RGB').tobytes())
        if i % 150 == 0:
            print('frame', i, '/', n, flush=True)
    ff.stdin.close(); ff.wait()
    sfx = Path('/tmp/hm/sfx'); sfx.mkdir(exist_ok=True); make_sfx(sfx)
    hits = [(0.0, 'thud'), (2.2, 'thud')] + [(s[0], 'thud') for s in SEGS[1:]] + [(23.1 + D, 'thud'),
            (15.3, 'pop'), (16.2, 'pop'), (17.1, 'pop'), (26.8 + D, 'pop')]
    ins = ['-i', str(tmp), '-i', voice, '-stream_loop', '-1', '-ss', '6', '-i', music]
    fc = ['[1:a]adelay=150:all=1,volume=1.0[v]', f'[2:a]atrim=0:{END},volume=0.13,afade=t=out:st={END - 1.5}:d=1.5[m]']
    labels = ['[v]', '[m]']
    for j, (at, kind) in enumerate(hits):
        ins += ['-i', str(sfx / f'{kind}.wav')]
        fc.append(f'[{3 + j}:a]adelay={int(at * 1000)}:all=1,volume={0.9 if kind == "thud" else 0.6}[f{j}]'); labels.append(f'[f{j}]')
    fc.append(''.join(labels) + f'amix=inputs={len(labels)}:normalize=0:duration=first,atrim=0:{END}[a]')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', ';'.join(fc), '-map', '0:v', '-map', '[a]',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', str(END), out], check=True)
    print('wrote', out)


def stills(voice, times):
    mouth = mouth_curve(voice)
    for t in times:
        frame(t, mouth).convert('RGB').resize((360, 640)).save(f'/tmp/hm/st_{t:05.1f}.jpg')


if __name__ == '__main__':
    if sys.argv[1] == 'stills':
        stills(sys.argv[2], [float(x) for x in sys.argv[3:]])
    else:
        main(*sys.argv[1:4])
