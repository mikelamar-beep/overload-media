#!/usr/bin/env python3
"""Haystack social video renderer.

Turns a batch file (marketing/batches/*.json) into finished 1080x1920 MP4s:
stock clip scenes (Mixkit) with bold captions, a Haystack end card, and soft music.

  python3 marketing/render.py marketing/batches/batch-01.json [--only 03] [--out /tmp/hs-out]

Each video in the batch:
  {"id": "01-green-flags", "music": 657,
   "scenes": [{"clip": 4530, "start": 2.0, "dur": 3.2, "text": "Big words", "small": "optional line", "pos": "center"}],
   "end": {"line": "optional line above the App Store prompt"}}
Voiceover (optional): add "voice": "af_heart" (Kokoro voice) to the video, a "say" line to each scene and
to "end". Scenes stretch to fit the spoken line and the music drops under the voice. Posts with a
voiceover must be labeled AI-generated on TikTok (isAiGenerated: true).

Scene sources (Dec 12, 2026 style mix): each scene uses ONE of
  "clip": <Mixkit id>                 stock footage (default style)
  "card": "cream"|"navy"|"gold"|"sage" a designed text card (text drawn on the card; optional "label", e.g. "RED FLAG")
  "image": "<id>"                      an AI still from ai/images/<id>.jpg with slow Ken Burns motion ("move": in|out|left|right|up)
  "chat": <k>                          text-message skit: the first k messages of the video's "thread"
                                       ([{"from": "me"|"them", "text": ...}]) on a phone screen, header "chat_name",
                                       optional "text" hook above the phone (Dec 17, 2026)
Skits (Dec 17, 2026): a scene may set its own "voice" (overrides the video's) so two or more characters talk,
and "speaker" draws a name chip above an image scene's caption.
A video may mix sources. Videos whose scenes use AI images of people set "ai": true (TikTok isAiGenerated).
"""
import argparse, json, os, re, subprocess, sys, textwrap, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
W, H, FPS = 1080, 1920, 30
NAVY, GOLD, GOLD_SOFT, CREAM = (31, 42, 68), (200, 146, 46), (245, 231, 204), (251, 247, 239)
FONT = {k: str(HERE / 'fonts' / f'InterDisplay-{k}.otf') for k in ('ExtraBold', 'Bold', 'SemiBold', 'Medium')}
CACHE = Path(os.environ.get('HS_CACHE', '/tmp/hs-cache'))
END_DUR, XF = 3.2, 0.35


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"command failed: {' '.join(map(str, cmd))[:300]}\n{r.stderr[-1500:]}")


def fetch(kind, i):
    CACHE.mkdir(parents=True, exist_ok=True)
    if kind == 'clip':
        p, url = CACHE / f'clip-{i}.mp4', f'https://assets.mixkit.co/videos/{i}/{i}-720.mp4'
    else:
        p, url = CACHE / f'music-{i}.mp3', f'https://assets.mixkit.co/music/{i}/{i}.mp3'
    if not p.exists() or p.stat().st_size < 10000:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=180) as r, open(p, 'wb') as f:
            f.write(r.read())
    return p


_kokoro = None
TTS_DIR = Path(os.environ.get('TTS_DIR', '/home/claude/tts'))


def clip_len(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(p)],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def tts(text, voice, path):
    """Kokoro TTS (Apache-2.0), or an ElevenLabs line from the repo's vo-cache when voice is "eleven:<name>".
    Needs kokoro-onnx + kokoro.onnx/voices.bin in TTS_DIR for Kokoro voices. Returns seconds."""
    if voice.startswith('eleven:'):
        sys.path.insert(0, str(HERE.parent / 'tools'))
        import eleven_lines
        src = eleven_lines.cached(voice, text)
        if not src:
            sys.exit(f"missing ElevenLabs line ({voice}): {text!r}\n"
                     f"run: python3 tools/eleven_lines.py need <batch.json>  (see tools/eleven_lines.py)")
        # Trim leading/trailing silence, mono 44.1k wav.
        run(['ffmpeg', '-y', '-v', 'error', '-i', str(src), '-af',
             'silenceremove=start_periods=1:start_threshold=-45dB,areverse,'
             'silenceremove=start_periods=1:start_threshold=-45dB,areverse', '-ac', '1', '-ar', '44100', str(path)])
        return clip_len(path)
    global _kokoro
    import numpy as np, soundfile as sf
    if _kokoro is None:
        from kokoro_onnx import Kokoro
        _kokoro = Kokoro(str(TTS_DIR / 'kokoro.onnx'), str(TTS_DIR / 'voices.bin'))
    a, sr = _kokoro.create(text, voice=voice, speed=1.05, lang='en-us')
    idx = np.where(np.abs(a) > 0.01)[0]
    a = a[max(0, idx[0] - int(0.03 * sr)): idx[-1] + int(0.08 * sr)]
    sf.write(str(path), a, sr)
    return len(a) / sr


def wrap(draw, text, font, width):
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if draw.textlength(t, font=font) <= width or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines


EMOJI = re.compile('[\U0001F000-\U0001FFFF\u2600-\u27BF\uFE0F\u200D]')


def caption_png(scene, path):
    """Big white caption with a soft dark glow, plus an optional smaller line (emoji stripped: the font has none)."""
    scene = {**scene, 'text': EMOJI.sub('', scene.get('text', '')).strip(), 'small': EMOJI.sub('', scene.get('small', '')).strip()}
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    big = scene.get('text', '')
    size = scene.get('size', 92 if len(big) < 40 else 78)
    f_big = ImageFont.truetype(FONT['ExtraBold'], size)
    f_small = ImageFont.truetype(FONT['SemiBold'], 50)
    lines = wrap(d, big, f_big, W - 150)
    small = wrap(d, scene.get('small', ''), f_small, W - 170) if scene.get('small') else []
    lh, sh = int(size * 1.14), 64
    block = len(lines) * lh + (30 + len(small) * sh if small else 0)
    pos = scene.get('pos', 'center')
    y = {'top': 300, 'center': (H - block) // 2 - 60, 'lower': H - block - 520}[pos]
    shadow = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(shadow)
    # Soft dark band behind the text block so captions stay readable on bright footage.
    sd.rectangle((0, y - 90, W, y + block + 90), fill=(0, 0, 0, 120))
    yy = y
    items = [(l, f_big, lh, (255, 255, 255)) for l in lines] + ([('', None, 30, None)] if small else []) + [(l, f_small, sh, GOLD_SOFT) for l in small]
    for text, font, step, color in items:
        if font:
            x = (W - d.textlength(text, font=font)) / 2
            sd.text((x, yy), text, font=font, fill=(0, 0, 0, 200))
            d.text((x, yy), text, font=font, fill=color)
        yy += step
    shadow = shadow.filter(ImageFilter.GaussianBlur(40))
    out = Image.alpha_composite(shadow, img)
    spk = EMOJI.sub('', scene.get('speaker', '')).strip().upper()
    if spk:  # skit speaker name chip just above the caption block
        cd = ImageDraw.Draw(out); f_s = ImageFont.truetype(FONT['Bold'], 44); sw = cd.textlength(spk, font=f_s)
        cy = y - 120
        cd.rounded_rectangle(((W - sw) / 2 - 34, cy, (W + sw) / 2 + 34, cy + 76), 38, fill=GOLD)
        cd.text(((W - sw) / 2, cy + 12), spk, font=f_s, fill=(255, 255, 255))
    if scene.get('pill', True):
        out = Image.alpha_composite(out, search_pill())
    out.save(path)


def search_pill():
    """Small 'App Store: Haystack Adventist Dating' tag shown on every scene.
    Sits left of TikTok's right-hand buttons and above its caption area."""
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    f1, f2 = ImageFont.truetype(FONT['SemiBold'], 34), ImageFont.truetype(FONT['Bold'], 40)
    a, b = 'App Store:  ', 'Haystack Adventist Dating'
    tw = d.textlength(a, font=f1) + d.textlength(b, font=f2)
    x0, y0 = 60, 1290
    d.rounded_rectangle((x0, y0, x0 + tw + 64, y0 + 84), 42, fill=(251, 247, 239, 235))
    d.text((x0 + 32, y0 + 24), a, font=f1, fill=(110, 110, 120))
    d.text((x0 + 32 + d.textlength(a, font=f1), y0 + 19), b, font=f2, fill=NAVY)
    return layer


def end_card(path, line=None):
    img = Image.new('RGB', (W, H), NAVY)
    icon = Image.open(HERE / 'icon.png').convert('RGB').resize((560, 560), Image.LANCZOS)
    mask = Image.new('L', (560, 560), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, 559, 559), 120, fill=255)
    img.paste(icon, ((W - 560) // 2, 380), mask)
    d = ImageDraw.Draw(img)
    def center(t, font, y, fill):
        d.text(((W - d.textlength(t, font=font)) / 2, y), t, font=font, fill=fill)
    center('Haystack', ImageFont.truetype(FONT['ExtraBold'], 130), 1000, (255, 255, 255))
    center('Where faith finds love', ImageFont.truetype(FONT['SemiBold'], 58), 1160, GOLD)
    y = 1330
    if line:
        for l in wrap(d, line, ImageFont.truetype(FONT['Medium'], 46), W - 200):
            center(l, ImageFont.truetype(FONT['Medium'], 46), y, CREAM); y += 60
        y += 30
    center('Free on the App Store. Search:', ImageFont.truetype(FONT['SemiBold'], 46), y, GOLD); y += 80
    d.rounded_rectangle((90, y, W - 90, y + 130), 34, fill=(238, 238, 242))
    cx, cy = 160, y + 62   # magnifying glass
    d.ellipse((cx - 24, cy - 24, cx + 16, cy + 16), outline=(120, 120, 130), width=7)
    d.line((cx + 12, cy + 12, cx + 34, cy + 34), fill=(120, 120, 130), width=8)
    f = ImageFont.truetype(FONT['Bold'], 54)
    d.text((215, y + 33), 'Haystack Adventist Dating', font=f, fill=(20, 20, 30))
    d.rectangle((215 + d.textlength('Haystack Adventist Dating', font=f) + 8, y + 30, 215 + d.textlength('Haystack Adventist Dating', font=f) + 13, y + 100), fill=(0, 122, 255))
    img.save(path)


CARD_THEMES = {  # bg, card, text, accent
    'cream': ((245, 231, 204), (255, 255, 255), NAVY, GOLD),
    'navy': (NAVY, (40, 54, 86), CREAM, GOLD),
    'gold': ((200, 146, 46), (255, 250, 240), NAVY, (176, 120, 30)),
    'sage': ((196, 211, 189), (255, 255, 255), (38, 61, 47), (92, 128, 96)),
}


def card_png(scene, path):
    """Full-frame designed card: colored background, rounded panel, big text, optional label chip."""
    bg, panel, ink, acc = CARD_THEMES.get(scene.get('card') or 'cream', CARD_THEMES['cream'])
    img = Image.new('RGB', (W, H), bg); d = ImageDraw.Draw(img)
    # soft diagonal stripes for texture
    for k in range(-H, W, 90):
        d.line((k, 0, k + H, H), fill=tuple(min(255, c + 6) for c in bg), width=22)
    text = EMOJI.sub('', scene.get('text', '')).strip()
    small = EMOJI.sub('', scene.get('small', '')).strip()
    size = scene.get('size') or (120 if len(text) < 24 else 100 if len(text) < 44 else 84)
    f_big = ImageFont.truetype(FONT['ExtraBold'], size)
    while True:
        lines = wrap(d, text, f_big, W - 260)
        if len(lines) <= 6 or size <= 60: break
        size -= 8; f_big = ImageFont.truetype(FONT['ExtraBold'], size)
    f_small = ImageFont.truetype(FONT['SemiBold'], 52)
    sm = wrap(d, small, f_small, W - 280) if small else []
    lh = int(size * 1.12)
    label = EMOJI.sub('', scene.get('label', '')).strip().upper()
    block = len(lines) * lh + (40 + len(sm) * 66 if sm else 0) + (110 if label else 0)
    top = max(260, (H - block) // 2 - 120)
    shadow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((90, top - 90 + 18, W - 90, top + block + 90 + 18), 60, fill=(0, 0, 0, 70))
    img = Image.alpha_composite(img.convert('RGBA'), shadow.filter(ImageFilter.GaussianBlur(28)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((90, top - 90, W - 90, top + block + 90), 60, fill=panel)
    if (scene.get('card') or 'cream') == 'navy':  # lift the dark panel off the dark background
        d.rounded_rectangle((90, top - 90, W - 90, top + block + 90), 60, outline=acc, width=5)
    y = top
    if label:
        f_l = ImageFont.truetype(FONT['Bold'], 44); lw = d.textlength(label, font=f_l)
        d.rounded_rectangle(((W - lw) / 2 - 34, y, (W + lw) / 2 + 34, y + 76), 38, fill=acc)
        d.text(((W - lw) / 2, y + 12), label, font=f_l, fill=(255, 255, 255)); y += 110
    for l in lines:
        d.text(((W - d.textlength(l, font=f_big)) / 2, y), l, font=f_big, fill=ink); y += lh
    if sm:
        y += 40
        for l in sm:
            d.text(((W - d.textlength(l, font=f_small)) / 2, y), l, font=f_small, fill=acc); y += 66
    if scene.get('pill', True):
        img = Image.alpha_composite(img, search_pill())
    img.convert('RGB').save(path)


def chat_png(v, scene, path):
    """Text-message skit frame: optional hook line on top, then a phone screen with the first k bubbles."""
    img = Image.new('RGB', (W, H), (245, 231, 204)); d = ImageDraw.Draw(img)
    for k in range(-H, W, 90):
        d.line((k, 0, k + H, H), fill=(250, 238, 214), width=22)
    hook = EMOJI.sub('', scene.get('text', '')).strip()
    top = 250
    if hook:
        f = ImageFont.truetype(FONT['ExtraBold'], 74)
        hl = wrap(d, hook, f, W - 160)
        y = 150
        for l in hl:
            d.text(((W - d.textlength(l, font=f)) / 2, y), l, font=f, fill=NAVY); y += 84
        top = y + 40
    x0, x1, bottom = 70, W - 70, 1250
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((x0, top + 16, x1, bottom + 16), 56, fill=(0, 0, 0, 70))
    img = Image.alpha_composite(img.convert('RGBA'), sh.filter(ImageFilter.GaussianBlur(26))); d = ImageDraw.Draw(img)
    d.rounded_rectangle((x0, top, x1, bottom), 56, fill=(255, 255, 255))
    # header: avatar + name
    name = EMOJI.sub('', v.get('chat_name', 'Him')).strip()
    d.rounded_rectangle((x0, top, x1, top + 150), 56, fill=(246, 246, 248))
    d.rectangle((x0, top + 100, x1, top + 150), fill=(246, 246, 248))
    d.line((x0, top + 150, x1, top + 150), fill=(225, 225, 230), width=2)
    cx = W // 2
    d.ellipse((cx - 38, top + 14, cx + 38, top + 90), fill=(160, 166, 180))
    fi = ImageFont.truetype(FONT['Bold'], 40)
    d.text((cx - d.textlength(name[:1].upper(), font=fi) / 2, top + 26), name[:1].upper(), font=fi, fill=(255, 255, 255))
    fn = ImageFont.truetype(FONT['SemiBold'], 34)
    d.text((cx - d.textlength(name, font=fn) / 2, top + 100), name, font=fn, fill=(30, 30, 40))
    # bubbles
    fb = ImageFont.truetype(FONT['Medium'], 46)
    msgs = v['thread'][:scene['chat']]
    blocks = []
    for m in msgs:
        t = EMOJI.sub('', m['text']).strip()
        ls = wrap(d, t, fb, 640)
        bw = max(d.textlength(l, font=fb) for l in ls) + 64
        bh = len(ls) * 58 + 40
        blocks.append((m['from'], ls, bw, bh))
    avail_top, avail_bot = top + 180, bottom - 40
    gap = 22
    while blocks and sum(b[3] + gap for b in blocks) > avail_bot - avail_top:
        blocks.pop(0)
    y = avail_top
    for who, ls, bw, bh in blocks:
        me = who == 'me'
        bx0 = x1 - 40 - bw if me else x0 + 40
        fill, ink = ((10, 132, 255), (255, 255, 255)) if me else ((233, 233, 235), (20, 20, 30))
        d.rounded_rectangle((bx0, y, bx0 + bw, y + bh), 40, fill=fill)
        ty = y + 18
        for l in ls:
            d.text((bx0 + 32, ty), l, font=fb, fill=ink); ty += 58
        y += bh + gap
    if scene.get('pill', True):
        img = Image.alpha_composite(img, search_pill())
    img.convert('RGB').save(path)


KB = {  # Ken Burns moves on a 1.18x canvas: (zoom expr, x expr, y expr)
    'in': ("1+0.12*on/{n}", "iw/2-iw/zoom/2", "ih/2-ih/zoom/2"),
    'out': ("1.12-0.12*on/{n}", "iw/2-iw/zoom/2", "ih/2-ih/zoom/2"),
    'left': ("1.1", "(iw-iw/zoom)*(1-on/{n})", "ih/2-ih/zoom/2"),
    'right': ("1.1", "(iw-iw/zoom)*on/{n}", "ih/2-ih/zoom/2"),
    'up': ("1.1", "iw/2-iw/zoom/2", "(ih-ih/zoom)*(1-on/{n})"),
}

GRADE = ("eq=contrast=1.04:saturation=1.08:brightness=-0.02,"
         "colorbalance=rs=.04:gs=.01:bs=-.04:rm=.03:bm=-.03,vignette=PI/5")


def render_video(v, out_dir, work):
    work.mkdir(parents=True, exist_ok=True)
    parts, voice = [], v.get('voice')  # voiceover: each scene's "say" line is spoken; the scene stretches to fit it
    lines = []  # (wav, scene index or 'end')
    for n, sc in enumerate(v['scenes']):
        png = work / f"{v['id']}-cap{n}.png"
        if 'chat' in sc:
            chat_png(v, sc, png)
        elif 'card' in sc:
            card_png(sc, png)
        else:
            caption_png(sc, png)
        seg = work / f"{v['id']}-s{n}.mp4"
        body = sc['dur']
        if voice and sc.get('say'):
            wav = work / f"{v['id']}-vo{n}.wav"
            body = max(body, tts(sc['say'], sc.get('voice', voice), wav) + 0.45)
            lines.append((wav, n))
        dur = body + XF
        frames = int(dur * FPS) + 2
        if 'chat' in sc:  # static phone screen: consecutive scenes crossfade, so each new bubble fades in
            vf = f"[0:v]scale={W}:{H},setsar=1,fps={FPS},format=yuv420p"
            ins = ['-loop', '1', '-framerate', str(FPS), '-t', str(dur), '-i', str(png)]
            run(['ffmpeg', '-y', '-v', 'error', *ins, '-vf', vf, '-t', str(dur), '-an',
                 '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', str(seg)])
            parts.append((seg, dur))
            continue
        if 'card' in sc or 'image' in sc:
            if 'card' in sc:  # the card PNG is the whole frame: gentle punch-in, no grade
                vf = (f"[0:v]scale={W}:{H},setsar=1,zoompan=z='if(lt(on,8),1.08-0.01*on,1+0.025*(on-8)/{frames})':"
                      f"x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={W}x{H}:fps={FPS},format=yuv420p")
                ins = ['-loop', '1', '-framerate', str(FPS), '-t', str(dur), '-i', str(png)]
            else:
                img_p = HERE / 'ai' / 'images' / f"{sc['image']}.jpg"
                zx = KB.get(sc.get('move', ['in', 'left', 'out', 'right', 'up'][n % 5]))
                z, x, y = (e.format(n=frames) for e in zx)
                if n == 0 and sc.get('hook'):  # cold-open punch-in: hard zoom over the first 0.3 s, then settle
                    z = f"if(lt(on,9),1.3-0.025*on,1.075+0.05*(on-9)/{frames})"
                vf = (f"[0:v]scale={int(W*1.18)}:{int(H*1.18)}:force_original_aspect_ratio=increase,"
                      f"crop={int(W*1.18)}:{int(H*1.18)},setsar=1,"
                      f"zoompan=z='{z}':x='{x}':y='{y}':d=1:s={W}x{H}:fps={FPS},{GRADE}[bg];" +
                      ("[1:v]format=rgba,null[cap];" if (n == 0 and sc.get('hook')) else f"[1:v]format=rgba,fade=in:st={0 if n == 0 else 0.15}:d=0.3:alpha=1,null[cap];") +
                      f"[bg][cap]overlay=0:0,format=yuv420p")
                ins = ['-loop', '1', '-framerate', str(FPS), '-t', str(dur), '-i', str(img_p),
                       '-loop', '1', '-t', str(dur), '-i', str(png)]
            seg = work / f"{v['id']}-s{n}.mp4"
            fc_flag = '-filter_complex' if 'image' in sc else '-vf'
            run(['ffmpeg', '-y', '-v', 'error', *ins, fc_flag, vf, '-t', str(dur), '-an',
                 '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', str(seg)])
            parts.append((seg, dur))
            continue
        src = fetch('clip', sc['clip'])
        start = min(sc.get('start', 0), max(0.0, clip_len(src) - dur - 0.05))
        sc = {**sc, 'start': start}
        # Cover-crop to 9:16 with a slow push-in, warm grade, caption fades in.
        frames = int(dur * FPS) + 2
        # "hook": true (Dec 2026 pattern-interrupt opener) = hard punch-in zoom over the first 0.3 s and the
        # caption already on screen in frame one, so the very first frame reads as the hook.
        hook = n == 0 and sc.get('hook')
        z = f"if(lt(on,9),1.24-0.026*on,1.006+0.06*(on-9)/{frames})" if hook else f"1+0.07*on/{frames}"
        capfade = "" if hook else f"fade=in:st={0 if n == 0 else 0.15}:d={0.2 if n == 0 else 0.35}:alpha=1,"
        vf = (f"[0:v]fps={FPS},scale=-2:{H},crop={W}:{H},setsar=1,"
              f"zoompan=z='{z}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={W}x{H}:fps={FPS},{GRADE}[bg];"
              f"[1:v]format=rgba,{capfade}null[cap];[bg][cap]overlay=0:0,format=yuv420p")
        run(['ffmpeg', '-y', '-v', 'error', '-ss', str(sc.get('start', 0)), '-t', str(dur), '-i', str(src),
             '-loop', '1', '-t', str(dur), '-i', str(png), '-filter_complex', vf, '-an',
             '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', str(seg)])
        parts.append((seg, dur))
    endpng = work / f"{v['id']}-end.png"; end_card(endpng, (v.get('end') or {}).get('line'))
    endseg = work / f"{v['id']}-end.mp4"
    end_dur = END_DUR
    if voice and (v.get('end') or {}).get('say'):
        wav = work / f"{v['id']}-vo-end.wav"
        end_dur = max(END_DUR, tts(v['end']['say'], v['end'].get('voice', voice), wav) + 0.9)
        lines.append((wav, 'end'))
    run(['ffmpeg', '-y', '-v', 'error', '-loop', '1', '-t', str(end_dur), '-i', str(endpng),
         '-vf', f"fps={FPS},zoompan=z='1+0.0006*on':d=1:s={W}x{H}:fps={FPS},format=yuv420p",
         '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', str(endseg)])
    parts.append((endseg, end_dur))

    # Crossfade everything together, then lay music under it.
    inputs, fc, prev, offset = [], [], '0:v', 0.0
    for i, (p, d) in enumerate(parts):
        inputs += ['-i', str(p)]
    for i in range(1, len(parts)):
        offset += parts[i - 1][1] - XF
        lbl = f'x{i}'
        fc.append(f"[{prev}][{i}:v]xfade=transition=fade:duration={XF}:offset={offset:.3f}[{lbl}]")
        prev = lbl
    total = offset + parts[-1][1]
    music = fetch('music', v.get('music', 657))
    mi = len(parts)
    fc.append(f"[{mi}:a]atrim=start={v.get('music_start', 8)}:duration={total:.3f},asetpts=PTS-STARTPTS,"
              f"volume={0.16 if lines else 0.55},afade=in:d=0.6,afade=out:st={total - 1.4:.3f}:d=1.4[m]")
    # Scene start times on the final timeline (each crossfade overlaps by XF).
    starts, t = [], 0.0
    for p_, d_ in parts:
        starts.append(t); t += d_ - XF
    vo_inputs, labels = [], []
    for j, (wav, n) in enumerate(lines):
        at = starts[-1] + 0.25 if n == 'end' else starts[n] + (0.05 if n == 0 else 0.2)
        vo_inputs += ['-i', str(wav)]
        fc.append(f"[{mi + 1 + j}:a]adelay={int(at * 1000)}:all=1,volume=1.6[v{j}]"); labels.append(f'[v{j}]')
    if v.get('sfx'):
        sfx_dir = work / 'sfx'; sfx_dir.mkdir(exist_ok=True)
        make_sfx(sfx_dir)
        hits = [(0.0, 'thud')] + [(starts[i] + 0.05, 'pop') for i, sc in enumerate(v['scenes']) if sc.get('chat')]
        for j, (at, kind) in enumerate(hits):
            k = len(vo_inputs) // 2
            vo_inputs += ['-i', str(sfx_dir / f'{kind}.wav')]
            fc.append(f"[{mi + 1 + k}:a]adelay={int(at * 1000)}:all=1,volume={1.4 if kind == 'thud' else 0.7}[f{j}]"); labels.append(f'[f{j}]')
    if labels:
        fc.append(f"[m]{''.join(labels)}amix=inputs={len(labels) + 1}:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    else:
        fc.append("[m]anull[a]")
    out = out_dir / f"{v['id']}.mp4"
    run(['ffmpeg', '-y', '-v', 'error', *inputs, '-i', str(music), *vo_inputs, '-filter_complex', ';'.join(fc),
         '-map', f'[{prev}]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',
         '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', '-r', str(FPS), str(out)])
    return out, total


def make_sfx(d):
    """Synth impact (low sweep + noise burst) and a soft message pop; written once per work dir."""
    import numpy as np, wave
    sr = 44100
    def save(name, a):
        a = (np.clip(a, -1, 1) * 32000).astype('<i2')
        with wave.open(str(d / f'{name}.wav'), 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(a.tobytes())
    t = np.arange(int(0.55 * sr)) / sr
    f = 110 * np.exp(-t * 6) + 42
    thud = 0.9 * np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 7)
    thud[:int(0.03 * sr)] += np.random.default_rng(1).normal(0, 0.5, int(0.03 * sr)) * np.linspace(1, 0, int(0.03 * sr))
    save('thud', thud)
    t = np.arange(int(0.12 * sr)) / sr
    save('pop', 0.6 * np.sin(2 * np.pi * (900 + 700 * t / 0.12) * t) * np.exp(-t * 40))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('batch'); ap.add_argument('--only'); ap.add_argument('--out', default='/tmp/hs-out')
    a = ap.parse_args()
    batch = json.loads(Path(a.batch).read_text())
    out_dir = Path(a.out); out_dir.mkdir(parents=True, exist_ok=True)
    for v in batch['videos']:
        if (a.only and not v['id'].startswith(a.only)) or v.get('format') == 'carousel':
            continue
        out, total = render_video(v, out_dir, out_dir / 'work')
        print(f"{out}  {total:.1f}s")


if __name__ == '__main__':
    main()
