"""Haystack 'Sundown Countdown' overlay system. Every function returns a 1080x1920 RGBA image.

Idea: the app icon is a sun meeting the horizon, and Sabbath is counted sundown to sundown,
so every number in the series is a sun sitting on one full-width horizon line.

Stack order over footage: scrim() -> progress -> hook / number_card / tease -> captions. end_card is opaque.
"""
from functools import lru_cache
import os
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
SAFE_TOP, SAFE_BOTTOM, SAFE_RIGHT = 130, 370, 120          # TikTok interface margins
SAFE_L, SAFE_R, SAFE_T, SAFE_B = 72, W - SAFE_RIGHT, SAFE_TOP, H - SAFE_BOTTOM   # 72, 960, 130, 1550

CREAM, NAVY, GOLD, INK, SAGE = (251, 246, 236), (31, 42, 68), (242, 184, 75), (42, 32, 24), (221, 231, 216)
SHADE = (14, 18, 32)

PROGRESS_Y = 190        # track
TEASE_Y = 238           # top of the tease text
CARD_HORIZON_Y = 1330   # number_card: sun and label sit on this line
CAPTION_Y = 1392        # top of the first caption line (two lines end by 1550)
HOOK_BOTTOM = 1372      # hook text ends here; it grows upward
SUN_R = 170
ENTER = 0.25

HERE = os.path.dirname(os.path.abspath(__file__))
MEDIA = os.path.dirname(HERE)
FONTS = {'display': f'{HERE}/fonts/literata-latin-800.ttf', 'numeral': f'{HERE}/fonts/literata-latin-900.ttf',
         'text': f'{MEDIA}/fonts/InterDisplay-ExtraBold.otf', 'small': f'{MEDIA}/fonts/InterDisplay-SemiBold.otf'}


# ---------- helpers ----------
@lru_cache(None)
def _font(role, size):
    return ImageFont.truetype(FONTS[role], size)


def _ease(t, dur=ENTER, delay=0.0):
    p = min(1.0, max(0.0, (t - delay) / max(1e-6, dur - delay)))
    return 1 - (1 - p) ** 3


def _blank():
    return Image.new('RGBA', (W, H), (0, 0, 0, 0))


def _put(canvas, sprite, x, y, alpha=1.0):
    """Alpha-composite a sprite, allowing fades and positions partly off-canvas."""
    if alpha <= 0:
        return
    if alpha < 1:
        sprite = sprite.copy()
        sprite.putalpha(sprite.getchannel('A').point(lambda v: int(v * alpha)))
    x, y = int(round(x)), int(round(y))
    sx, sy = max(0, -x), max(0, -y)
    if sx or sy:
        sprite = sprite.crop((sx, sy, sprite.width, sprite.height))
    canvas.alpha_composite(sprite, (max(0, x), max(0, y)))


PAD = 70


def _shadow(mask, tight=0.80, wide=0.70):
    """Two-layer shade: a tight one for edges on bright footage, a wide one that reads as light falloff."""
    a = mask.filter(ImageFilter.GaussianBlur(4)).point(lambda v: min(255, int(v * 1.5 * tight)))
    q = mask.resize((mask.width // 4, mask.height // 4), Image.BOX)     # quarter size: fast, and invisible after the blur
    b = q.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(7)).resize(mask.size, Image.BILINEAR)
    b = b.point(lambda v: min(255, int(v * wide * 1.15)))
    out = Image.new('RGBA', mask.size, SHADE + (0,))
    out.putalpha(ImageChops.lighter(a, b))
    return out


def _wrap(words, font, width):
    lines, cur = [], []
    for w in words:
        if cur and font.getlength(' '.join(cur + [w])) > width:
            lines.append(cur)
            cur = [w]
        else:
            cur = cur + [w]
    return lines + ([cur] if cur else [])


@lru_cache(256)
def _text(lines, role, size, leading, color, align='l', wide=.70):
    """Text block sprite with shade. Returns (sprite, width, height); the text starts at (PAD, PAD)."""
    f = _font(role, size)
    wid = [f.getlength(s) for s in lines]
    w, step = int(max(wid)) + 4, int(size * leading)
    h = step * (len(lines) - 1) + int(size * 1.22)
    m = Image.new('L', (w + 2 * PAD, h + 2 * PAD), 0)
    d = ImageDraw.Draw(m)
    for i, s in enumerate(lines):
        x = PAD + {'l': 0, 'r': w - wid[i], 'c': (w - wid[i]) / 2}[align]
        d.text((x, PAD + i * step + size), s, font=f, fill=255, anchor='ls')
    out = _shadow(m, wide=wide)
    fill = Image.new('RGBA', m.size, color + (0,))
    fill.putalpha(m)
    out.alpha_composite(fill)
    return out, w, step * (len(lines) - 1) + size


def _balance(words, font, width, n):
    """Break into n lines whose longest line is as short as possible (no orphans)."""
    if n != 2:
        return _wrap(words, font, width)
    k = min(range(1, len(words)), key=lambda k: max(font.getlength(' '.join(words[:k])), font.getlength(' '.join(words[k:]))))
    return [list(words[:k]), list(words[k:])]


def _fit(text, role, sizes, width, max_lines):
    """Largest size at which text wraps within width and max_lines."""
    words = text.split()
    for size in sizes:
        f = _font(role, size)
        lines = _wrap(words, f, width)
        if len(lines) <= max_lines and all(f.getlength(' '.join(l)) <= width for l in lines):
            break
    return size, tuple(' '.join(l) for l in _balance(words, f, width, len(lines)))


# ---------- the sun and the horizon ----------
def _arc_y(x):
    """Horizon curve, relative to its height at the middle of the frame (same bow as the app icon)."""
    return 26 * ((x - W / 2) / (W / 2)) ** 2


@lru_cache(8)
def _horizon(bands):
    """Full-width curved lines. bands = ((offset, thickness, rgb), ...). Sprite y=90 is the horizon."""
    s, h = 3, 240
    m = Image.new('RGBA', (W * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(m)
    xs = np.linspace(0, W, 90)
    for off, th, c in bands:
        top = [(x * s, (90 + off + _arc_y(x)) * s) for x in xs]
        bot = [(x, y + th * s) for x, y in top]
        d.polygon(top + bot[::-1], fill=c + (255,))
    m = m.resize((W, h), Image.LANCZOS)
    out = _shadow(m.getchannel('A'), 0.6, 0.4)
    out.alpha_composite(m)
    return out


LINE = ((0, 9, GOLD),)
LINE_LAST = ((0, 9, GOLD), (16, 6, (200, 147, 47)), (28, 4, (168, 115, 31)))


def _icon_parts():
    """Sun-with-heart cut from the real app icon, as an alpha mask (flat bottom)."""
    ic = Image.open(f'{MEDIA}/icon.png').convert('RGB')
    a = np.asarray(ic).astype(np.float32)
    bg, gold = a[10, 10], a[340, 512]
    v = np.clip(((a - bg) @ (gold - bg)) / ((gold - bg) @ (gold - bg)), 0, 1)
    return ic, tuple(int(c) for c in bg), Image.fromarray((v[306:601, 278:747] * 255).astype(np.uint8))


_ICON, ICON_NAVY, _HEART_SUN = _icon_parts()


HP = 90   # room for the shade around the heart sun


@lru_cache(32)
def _heart_sun(width):
    m = _HEART_SUN.resize((width, round(width * _HEART_SUN.height / _HEART_SUN.width)), Image.LANCZOS)
    p = Image.new('L', (m.width + 2 * HP, m.height + 2 * HP), 0)
    p.paste(m, (HP, HP))
    # the heart stays navy, so it reads on any footage
    s = 4
    solid = Image.new('L', (p.width * s, p.height * s), 0)
    r = width / 2 * .985
    ImageDraw.Draw(solid).ellipse([(HP + width / 2 - r) * s, (HP + 2) * s, (HP + width / 2 + r) * s, (HP + 2 + 2 * r) * s], fill=255)
    solid = solid.resize(p.size, Image.LANCZOS)
    solid.paste(0, (0, HP + m.height - 1, p.width, p.height))
    out = _shadow(solid, .6, .4)
    base = Image.new('RGBA', p.size, NAVY + (0,))
    base.putalpha(solid)
    g = Image.new('RGBA', p.size, GOLD + (0,))
    g.putalpha(p)
    out.alpha_composite(base)
    out.alpha_composite(g)
    return out


@lru_cache(32)
def _sun(n, cx, r=SUN_R):
    """Gold disc with a navy numeral, unclipped. The sprite centre is the disc centre."""
    s, box = 3, 2 * r + 20
    im = Image.new('RGBA', (box * s, box * s), GOLD + (0,))
    d = ImageDraw.Draw(im)
    d.ellipse([10 * s, 10 * s, (box - 10) * s, (box - 10) * s], fill=GOLD + (255,))
    im = im.resize((box, box), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    txt = str(n)
    f = _font('numeral', int(r * (1.36 if len(txt) == 1 else .95)))
    l, t, rr, b = d.textbbox((0, 0), txt, font=f)
    # centre the numeral optically in the visible part of the disc (from -r to +0.3r)
    d.text((box / 2 - (l + rr) / 2, box / 2 - r * .30 - (t + b) / 2), txt, font=f, fill=NAVY + (255,))
    return im


@lru_cache(16)
def _above_mask(cx, hz, box, gap):
    """Everything above the horizon curve (minus a gap), for a box whose bottom is 30 px below the horizon."""
    s = 3
    m = Image.new('L', (box * s, box * s), 0)
    x0, y0 = cx - box / 2, hz + 30 - box
    pts = [(i * s, (hz + _arc_y(x0 + i) - gap - y0) * s) for i in range(0, box + 1, 6)]
    ImageDraw.Draw(m).polygon([(0, 0)] + pts + [(box * s, 0)], fill=255)
    return m.resize((box, box), Image.LANCZOS)


def _draw_sun(canvas, n, cx, hz, p, r=SUN_R, start=1.0):
    """Sun on the horizon hz. p 0..1 is how far it has risen; start is how much is hidden at p=0."""
    spr = _sun(n, cx, r)
    box = spr.width
    cy = hz - r * .30 + (1 - p) * start * r * 1.45
    layer = Image.new('RGBA', (box, box), GOLD + (0,))
    x0, y0 = int(cx - box / 2), int(hz + 30 - box)
    dy = int(round(cy - box / 2)) - y0
    layer.paste(spr, (0, dy))
    layer.putalpha(ImageChops.multiply(layer.getchannel('A'), _above_mask(cx, hz, box, 9)))
    if p > .6:
        _put(canvas, _sun_glow(r), cx - r - 90, hz - r * 1.3 - 90, (p - .6) / .4)
    _put(canvas, layer, x0, y0)


@lru_cache(4)
def _sun_glow(r):
    """Soft shade around the disc, so gold separates from bright skies."""
    m = Image.new('L', (2 * r + 180, int(1.3 * r) + 180), 0)
    d = ImageDraw.Draw(m)
    d.ellipse([90, 90, 90 + 2 * r, 90 + 2 * r], fill=255)
    m.paste(0, (0, 90 + int(1.3 * r), m.width, m.height))
    out = Image.new('RGBA', m.size, SHADE + (0,))
    out.putalpha(m.filter(ImageFilter.GaussianBlur(26)).point(lambda v: int(v * .5)))
    return out


# ---------- public elements ----------
@lru_cache(1)
def _scrim():
    y = np.arange(H, dtype=np.float32)
    s = lambda a, b: np.clip((y - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((y - a) / (b - a), 0, 1))
    a = np.maximum(.60 * s(980, 1500), .34 * (1 - s(80, 440)))
    arr = np.zeros((H, W, 4), np.uint8)
    arr[..., :3] = SHADE
    arr[..., 3] = (a * 255).astype(np.uint8)[:, None]
    return Image.fromarray(arr)


@lru_cache(8)
def _scrim_at(strength):
    c = _scrim().copy()
    c.putalpha(c.getchannel('A').point(lambda v: int(v * strength)))
    return c


def scrim(strength=1.0):
    """Always-on soft shade (top and lower third). Lay once over all footage, under everything else.
    Use about 0.6 over close-ups of the app so its cream screens stay clean."""
    return _scrim_at(round(strength, 2)).copy()


def hook(lines, t=9.0):
    """Frame-0 title. If the first line starts with a number, the number becomes the sun:
    hook(['4 Sabbath dates', 'better than dinner'], t). 1-3 lines, about 18 characters each."""
    return _hook(tuple(lines), min(round(t, 3), ENTER)).copy()


@lru_cache(24)
def _hook(lines, t):
    c = _blank()
    head, _, rest = lines[0].partition(' ')
    num = head if head.isdigit() and rest else None
    body = ((rest,) + lines[1:]) if num else lines
    size = next((s for s in range(132, 71, -4)
                 if max(_font('display', s).getlength(x) for x in body) <= SAFE_R - SAFE_L), 72)
    size = min(size, {1: 132, 2: 124, 3: 104}.get(len(body), 88))
    spr, w, h = _text(body, 'display', size, 1.04, CREAM)
    top = HOOK_BOTTOM - h
    hz = top - 34
    p = _ease(t)
    _put(c, _horizon(LINE), 0, hz - 90)
    if num:
        _draw_sun(c, num, SAFE_L + SUN_R, hz, p, start=.03)   # numeral is complete from the first frame
    else:
        s = _heart_sun(230)
        _put(c, s, SAFE_L - HP, hz + _arc_y(SAFE_L + 115) - 8 - (s.height - HP))
    _put(c, spr, SAFE_L - PAD, top - PAD)
    return c


def number_card(n, label, t=9.0, last=False):
    """List item: numeral sun plus a 2-5 word label. last=True (the promised item) adds the icon's furrows."""
    return _card(n, label, min(round(t, 3), ENTER), last).copy()


@lru_cache(64)
def _card(n, label, t, last):
    c = _blank()
    hz, p = CARD_HORIZON_Y, _ease(t)
    _put(c, _horizon(LINE_LAST if last else LINE), 0, hz - 90, min(1, p * 2))
    _draw_sun(c, n, SAFE_L + SUN_R, hz, p)
    x = SAFE_L + 2 * SUN_R + 30
    size, lines = _fit(label, 'display', range(96, 59, -4), SAFE_R - x, 2)
    spr, w, h = _text(lines, 'display', size, 1.02, CREAM)
    q = _ease(t, delay=.05)
    _put(c, spr, x - PAD - 22 * (1 - q), hz - 30 - int(size * .12) - h - PAD, q)
    return c


def progress(i, n):
    """Slim track; item i of n (1-based, in playing order; 0 = during the hook). It ends in the heart sun."""
    return _progress(i, n).copy()


@lru_cache(32)
def _progress(i, n):
    s, h = 3, 200
    x0, x1 = SAFE_L + 17, SAFE_R - 52
    xs = [x0 + (x1 - x0) * k / max(1, n - 1) for k in range(n)]
    base = 100
    bow = lambda x: base + _arc_y(x) * .45
    m = Image.new('RGBA', (W * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(m)

    def band(a, b, th, col):
        q = np.linspace(a, b, 40)
        up = [(x * s, (bow(x) - th / 2) * s) for x in q]
        d.polygon(up + [(x, y + th * s) for x, y in up[::-1]], fill=col)
    band(x0, x1, 5, CREAM + (190,))
    if i > 1:
        band(x0, xs[min(i, n) - 1], 9, GOLD + (255,))
    for k, x in enumerate(xs[:-1], 1):
        r, col = (17, GOLD) if k == i else (10, GOLD) if k < i else (9, CREAM)
        d.ellipse([(x - r) * s, (bow(x) - r) * s, (x + r) * s, (bow(x) + r) * s], fill=col + (255,))
    m = m.resize((W, h), Image.LANCZOS)
    out = _shadow(m.getchannel('A'), .7, .5)
    out.alpha_composite(m)
    c = _blank()
    _put(c, out, 0, PROGRESS_Y - base)
    g = _heart_sun(104 if i >= n else 84)
    _put(c, g, x1 - g.width / 2, PROGRESS_Y + _arc_y(x1) * .45 + 3 - (g.height - HP))
    return c


def tease(text, t=9.0):
    """Short tease that hangs from the heart sun at the end of the progress track. Use with progress()."""
    return _tease(text, min(round(t, 3), ENTER)).copy()


@lru_cache(32)
def _tease(text, t):
    c, p = _blank(), _ease(t)
    size, lines = _fit(text, 'display', range(62, 51, -2), 640, 2)
    spr, w, h = _text(lines, 'display', size, 1.06, CREAM, 'r', .85)
    _put(c, spr, SAFE_R - w - PAD, TEASE_Y - PAD - 14 * (1 - p), p)
    return c


@lru_cache(128)
def _caption_layout(words):
    for size in range(76, 47, -4):
        f = _font('text', size)
        lines = _wrap(words, f, SAFE_R - SAFE_L)
        if (len(lines) == 1 or len(lines) == 2 and size <= 68) and all(f.getlength(' '.join(l)) <= SAFE_R - SAFE_L for l in lines):
            break
    return size, _balance(words, f, SAFE_R - SAFE_L, len(lines))


@lru_cache(256)
def _caption(words, active):
    size, lines = _caption_layout(words)
    f = _font('text', size)
    spr = _text(tuple(' '.join(l) for l in lines), 'text', size, 1.1, CREAM, 'l', .92)[0].copy()
    d, k = ImageDraw.Draw(spr), 0
    for r, l in enumerate(lines):
        for j, w in enumerate(l):
            if k == active:
                x = f.getlength(' '.join(l[:j]) + ' ') if j else 0
                d.text((PAD + x, PAD + r * int(size * 1.1) + size), w, font=f, fill=GOLD + (255,), anchor='ls')
            k += 1
    return spr


def captions(words, active_index=-1):
    """Word-timed caption chunk (2-6 words). The spoken word turns gold; -1 = none active."""
    c = _blank()
    if words:
        _put(c, _caption(tuple(words), active_index), SAFE_L - PAD, CAPTION_Y - PAD)
    return c


@lru_cache(1)
def _end_parts():
    k = W / 1024
    ic = _ICON.resize((W, W), Image.LANCZOS).convert('RGBA')
    y_cut = round(607 * k)
    base = Image.new('RGBA', (W, H), ICON_NAVY + (255,))
    furrows = ic.crop((0, y_cut, W, round(890 * k)))
    sun = ic.crop((round(270 * k), round(300 * k), round(754 * k), y_cut))
    return base, furrows, sun, y_cut


def end_card(t=9.0):
    """Opaque logo card: the app icon opened up to full screen."""
    return _end(min(round(t, 3), ENTER)).copy()


@lru_cache(24)
def _end(t):
    base, furrows, sun, y_cut = _end_parts()
    c, oy, p = base.copy(), 70, _ease(t)
    rise = int((1 - p) * sun.height * .55)
    c.paste(sun.crop((0, 0, sun.width, sun.height - rise)), (round(270 * W / 1024), oy + y_cut - sun.height + rise))
    c.paste(furrows, (0, oy + y_cut))
    d = ImageDraw.Draw(c)
    d.text((W / 2, 1220), 'Haystack', font=_font('display', 180), fill=CREAM + (255,), anchor='ms')
    d.text((W / 2, 1338), 'Adventist dating app', font=_font('small', 66), fill=CREAM + (255,), anchor='ms')
    d.text((W / 2, 1462), 'Free on the App Store', font=_font('text', 66), fill=GOLD + (255,), anchor='ms')
    return c
