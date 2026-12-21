#!/usr/bin/env python3
"""Split-screen "regular apps vs SDA dating" carousel (Dec 20, 2026, batch 18 / 191).

Hook formula from Mike's trndr list: "Let's settle this once and for all" + "The difference between ___ and ___".
  python3 haystack/motion/versus_slides.py <out_dir>
Then: python3 tools/carousel_to_video.py <out_dir> <music> <out_dir>.mp4 --start 8 --sec 3.0
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from render import end_card, search_pill, wrap, NAVY, GOLD, CREAM, FONT, W, H  # noqa: E402

GREY = (226, 228, 234)
ROWS = [
    ('"Want to grab drinks Friday night?"', '"Want to come to vespers Friday night?"'),
    ('"What\'s your sign?"', '"What\'s your home church?"'),
    ('Steakhouse first date', 'Haystacks at potluck'),
    ('His bio: "gym, travel, tacos"', 'His bio: "Pathfinder leader, Big Camp every summer"'),
]


def font(k, s):
    return ImageFont.truetype(FONT[k], s)


def base():
    img = Image.new('RGB', (W, H), CREAM)
    d = ImageDraw.Draw(img)
    for k in range(-H, W, 90):
        d.line((k, 0, k + H, H), fill=(255, 252, 246), width=22)
    return img


def hook(p):
    img = base(); d = ImageDraw.Draw(img)
    f_l = font('Bold', 46); lab = "LET'S SETTLE THIS"
    lw = d.textlength(lab, font=f_l)
    d.rounded_rectangle(((W - lw) / 2 - 36, 330, (W + lw) / 2 + 36, 410), 40, fill=GOLD)
    d.text(((W - lw) / 2, 343), lab, font=f_l, fill='white')
    y = 500
    for l in wrap(d, 'Regular dating apps', font('ExtraBold', 118), W - 160):
        d.text(((W - d.textlength(l, font=font('ExtraBold', 118))) / 2, y), l, font=font('ExtraBold', 118), fill=(120, 124, 136)); y += 132
    d.text(((W - d.textlength('vs', font=font('ExtraBold', 90))) / 2, y + 10), 'vs', font=font('ExtraBold', 90), fill=GOLD); y += 140
    for l in wrap(d, 'Adventist dating', font('ExtraBold', 118), W - 160):
        d.text(((W - d.textlength(l, font=font('ExtraBold', 118))) / 2, y), l, font=font('ExtraBold', 118), fill=NAVY); y += 132
    d.text(((W - d.textlength('Once and for all', font=font('SemiBold', 54))) / 2, y + 40), 'Once and for all', font=font('SemiBold', 54), fill=GOLD)
    Image.alpha_composite(img.convert('RGBA'), search_pill()).convert('RGB').save(p)


def panel(img, box, title, text, dark, n):
    x0, y0, x1, y1 = box
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 16, x1, y1 + 16), 50, fill=(0, 0, 0, 60))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(24)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, 50, fill=NAVY if dark else GREY, outline=GOLD if dark else None, width=6)
    f_t = font('Bold', 44); tw = d.textlength(title, font=f_t)
    d.rounded_rectangle((x0 + 40, y0 + 40, x0 + 100 + tw, y0 + 116), 38, fill=GOLD if dark else (160, 164, 176))
    d.text((x0 + 70, y0 + 52), title, font=f_t, fill='white')
    size = 84
    while True:
        f = font('ExtraBold', size)
        lines = wrap(d, text, f, x1 - x0 - 120)
        if len(lines) * size * 1.16 <= (y1 - y0 - 200) or size <= 50: break
        size -= 4
    y = (y0 + 150 + y1) / 2 - len(lines) * size * 0.58
    for l in lines:
        d.text((x0 + 60, y), l, font=f, fill=CREAM if dark else (70, 74, 88)); y += size * 1.16


def row(p, n, left, right):
    img = base().convert('RGBA'); d = ImageDraw.Draw(img)
    f = font('ExtraBold', 60); t = f'{n} of {len(ROWS)}'
    d.text(((W - d.textlength(t, font=f)) / 2, 220), t, font=f, fill=GOLD)
    panel(img, (80, 330, W - 80, 770), 'REGULAR APPS', left, False, n)
    d = ImageDraw.Draw(img)
    d.ellipse((W - 290, 725, W - 150, 865), fill=GOLD, outline=CREAM, width=8)
    d.text((W - 220 - d.textlength('vs', font=font('ExtraBold', 64)) / 2, 751), 'vs', font=font('ExtraBold', 64), fill='white')
    panel(img, (80, 820, W - 80, 1260), 'ADVENTIST DATING', right, True, n)
    d = ImageDraw.Draw(img)
    d.ellipse((W - 290, 725, W - 150, 865), fill=GOLD, outline=CREAM, width=8)
    d.text((W - 220 - d.textlength('vs', font=font('ExtraBold', 64)) / 2, 751), 'vs', font=font('ExtraBold', 64), fill='white')
    img = Image.alpha_composite(img, search_pill())
    img.convert('RGB').save(p)


def ask(p):
    img = base(); d = ImageDraw.Draw(img)
    y = 560
    for l, s, c in [('Be honest.', 120, NAVY), ('Which side would', 96, NAVY), ('you swipe on?', 96, NAVY)]:
        f = font('ExtraBold', s); d.text(((W - d.textlength(l, font=f)) / 2, y), l, font=f, fill=c); y += int(s * 1.25)
    y += 40
    for l in ['Comment LEFT or RIGHT']:
        f = font('Bold', 64); tw = d.textlength(l, font=f)
        d.rounded_rectangle(((W - tw) / 2 - 40, y, (W + tw) / 2 + 40, y + 110), 55, fill=GOLD)
        d.text(((W - tw) / 2, y + 18), l, font=f, fill='white')
    Image.alpha_composite(img.convert('RGBA'), search_pill()).convert('RGB').save(p)


def main(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    hook(out / 'slide-01.png')
    for i, (a, b) in enumerate(ROWS, 1):
        row(out / f'slide-{i + 1:02d}.png', i, a, b)
    ask(out / f'slide-{len(ROWS) + 2:02d}.png')
    end_card(out / f'slide-{len(ROWS) + 3:02d}.png', 'The Adventist side has its own app')
    for p in sorted(out.glob('slide-*.png')):
        Image.open(p).convert('RGB').save(p.with_suffix('.jpg'), quality=92)


if __name__ == '__main__':
    main(sys.argv[1])
