#!/usr/bin/env python3
"""Muscle-map exercise videos (Dec 21, 2026), modeled on GannicusFit's 3D "HAMMER CURLS" format.

Overload's own Anatomy Heat figure (paths from overload-app src/engine/bodyAnatomy.ts, see body.json) with the
worked muscles glowing, a dashed movement path, muscle labels that pop in as the voice names them, one big word
at a time, and an end card of the app's recovery map. Voice: ElevenLabs Montana (vo/<id>.mp3), timings in
vo/words.json (faster-whisper). Post with isAiGenerated: true.

    python3 anatomy/render_map.py [id ...]      -> anatomy/videos/<id>.mp4
"""
import json, math, subprocess, sys
from pathlib import Path
import numpy as np, cv2, cairocffi as cairo
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).parent))
from shapes import B, VB, render

ROOT = Path(__file__).parent
W, H, FPS = 1080, 1920, 30
ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
INTER = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
ORANGE, AMBER, WHITE = (255, 107, 26), (245, 184, 56), (255, 255, 255)
TEMPO = 1.08          # voice sped up slightly, timings scaled to match
SCALE = 2.6           # px per viewBox unit for the pre-rendered figure (zoom headroom)
CFG = json.load(open(ROOT / 'videos.json'))
WORDS = json.load(open(ROOT / 'vo' / 'words.json'))


def font(path, size):
    return ImageFont.truetype(path, size)


def mask_of(side, sel):
    """sel: list of [path index, clip] where clip is null or {"x": [x0,x1]} / {"y": [y0,y1]} in viewBox units:
    a soft ramp keeps only the part of the muscle from x0 toward x1 (e.g. the outer half of the deltoid)."""
    m = np.zeros((int(VB[side][3] * SCALE), int(VB[side][2] * SCALE)), np.float32)
    for k, clip in sel:
        a = render(side, [(B[side][k]['d'], '#fff')], SCALE)[:, :, 3].astype(np.float32) / 255
        if clip:
            ax = 'x' if 'x' in clip else 'y'
            v0, v1 = clip[ax]
            n = a.shape[1] if ax == 'x' else a.shape[0]
            coords = VB[side][0 if ax == 'x' else 1] + np.arange(n) / SCALE
            ramp = np.clip((coords - v1) / (v0 - v1), 0, 1) ** 0.8
            a *= ramp[None, :] if ax == 'x' else ramp[:, None]
        m = np.maximum(m, a)
    return m


def base_figure(side):
    paths = [(s['d'], '#ffffff' if s['group'] else '#000000') for s in B[side]]
    body = render(side, [], SCALE, outline=('#20262c', '#4a535c'))
    mus = render(side, paths, SCALE)
    alpha = body[:, :, 3:4].astype(np.float32) / 255
    musc = (mus[:, :, 0:1].astype(np.float32) / 255) * (mus[:, :, 3:4].astype(np.float32) / 255)
    hands = ((mus[:, :, 3:4] > 0) & (mus[:, :, 0:1] < 128)).astype(np.float32)
    h = body.shape[0]
    light = np.linspace(1.18, 0.78, h, dtype=np.float32)[:, None, None]
    col = body[:, :, :3].astype(np.float32)
    col = col * (1 - musc) + np.array([70, 80, 92], np.float32) * musc
    col = col * (1 - hands) + np.array([50, 57, 65], np.float32) * hands
    # soft inner shading on every muscle so it reads as 3D
    edge = cv2.GaussianBlur(musc[:, :, 0], (0, 0), 6 * SCALE / 2.6)[:, :, None]
    col = col * (0.72 + 0.28 * edge) * light
    return np.clip(col, 0, 255), alpha


def cam(v, t, T):
    """viewBox crop for time t: crop [x0,y0,x1,y1] eased toward the zoomed crop."""
    c0, c1 = np.array(v['crop'], float), np.array(v.get('crop_end', v['crop']), float)
    k = 0.5 - 0.5 * math.cos(math.pi * min(1, t / T))
    return c0 + (c1 - c0) * k


def warp(img, side, crop, out_w, out_h, oy, interp=cv2.INTER_LINEAR):
    x0, y0, x1, y1 = crop
    s = out_w / (x1 - x0)
    vx, vy = VB[side][0], VB[side][1]
    M = np.float32([[s / SCALE, 0, -(x0 - vx) * s], [0, s / SCALE, -(y0 - vy) * s + oy]])
    return cv2.warpAffine(img, M, (out_w, out_h), flags=interp, borderMode=cv2.BORDER_CONSTANT), s


def to_px(pt, crop, s, oy):
    return ((pt[0] - crop[0]) * s, (pt[1] - crop[1]) * s + oy)


def words_for(vid):
    ws = []
    for w, a, b in WORDS[vid['vo']]:
        ws.append((w, a / TEMPO, b / TEMPO))
    return ws


def text_img(txt, size, color, maxw=980):
    f = font(ANTON, size)
    while f.getlength(txt) > maxw and size > 60:
        size -= 6; f = font(ANTON, size)
    bb = f.getbbox(txt)
    w, h = bb[2] - bb[0] + 60, bb[3] - bb[1] + 60
    im = Image.new('RGBA', (int(w), int(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((30 - bb[0], 30 - bb[1]), txt, font=f, fill=color + (255,), stroke_width=max(3, size // 22), stroke_fill=(0, 0, 0, 255))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    sh.putalpha(im.split()[3].point(lambda a: int(a * 0.7)))
    a = np.array(im).astype(np.float32)
    s = cv2.GaussianBlur(np.array(sh)[:, :, 3].astype(np.float32), (0, 0), 10)
    return a, s


def paste(frame, rgba, shadow, cx, cy, scale=1.0, alpha=1.0):
    if scale != 1.0:
        rgba = cv2.resize(rgba, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
        shadow = cv2.resize(shadow, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
    h, w = rgba.shape[:2]
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xa >= xb or ya >= yb: return
    sub = frame[ya:yb, xa:xb]
    sa = shadow[ya - y0:yb - y0, xa - x0:xb - x0, None] / 255 * alpha
    sub *= (1 - sa * 0.9)
    r = rgba[ya - y0:yb - y0, xa - x0:xb - x0]
    a = r[:, :, 3:4] / 255 * alpha
    sub[:] = sub * (1 - a) + r[:, :, :3] * a


def end_card(vid):
    """The app's recovery map, both sides, the muscles this exercise works shown just-trained (ember/orange)."""
    worked = set(vid['end_worked'])
    cols = {'ember': '#e83c34', 'orange': '#ff6b1a', 'amber': '#f5b838', 'mint': '#34d399'}
    tiles = []
    for side in ['front', 'back']:
        paths = []
        for s in B[side]:
            g = s['group']
            if not g: paths.append((s['d'], '#2B3036'))
            elif g in worked: paths.append((s['d'], cols['ember'] if g == vid['end_worked'][0] else cols['orange']))
            else: paths.append((s['d'], cols['mint']))
        im = render(side, paths, 0.75, outline=('#1C2024', '#3A4148'))
        tiles.append(im)
    return tiles


def build(vid):
    side = vid['side']
    words = words_for(vid)
    T_end_word = next(a for w, a, b in words if w.lower().startswith('overload'))
    T = words[-1][2] + 0.9
    N = int(T * FPS)
    fig, falpha = base_figure(side)
    prim = mask_of(side, vid['primary'])
    sec = mask_of(side, vid.get('secondary', []))
    glow_src = np.dstack([prim, sec])
    hdr = text_img(vid['title'], 118, WHITE)
    word_imgs = {}
    lab_font = font(INTER, 34)
    tiles = end_card(vid)
    bg = np.zeros((H, W, 3), np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - H * 0.52) / H) ** 2)
    bg[:] = (np.clip(1 - r * 1.6, 0, 1) ** 1.5)[:, :, None] * np.array([34, 40, 48]) + np.array([10, 12, 15])
    oy = vid.get('oy', 230)
    out = ROOT / 'videos' / f"{vid['id']}.mp4"
    out.parent.mkdir(exist_ok=True)
    tmp = Path('/tmp') / f"anat_{vid['id']}.mp4"
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', str(tmp)], stdin=subprocess.PIPE)
    for i in range(N):
        t = i / FPS
        frame = bg.copy()
        crop = cam(vid, t, T_end_word)
        fh = H - oy
        f_img, s = warp(np.dstack([fig, falpha[:, :, 0] * 255]).astype(np.float32), side, crop, W, fh, 0)
        a = f_img[:, :, 3:4] / 255
        region = frame[oy:]
        region[:] = region * (1 - a) + f_img[:, :, :3] * a
        g, _ = warp(glow_src, side, crop, W, fh, 0)
        pulse = 0.78 + 0.22 * math.sin(t * 2 * math.pi / 1.3)
        intro = min(1, t / 0.25 + 0.6)
        for ch, col, amt in ((0, ORANGE, 1.0), (1, AMBER, 0.75)):
            m = g[:, :, ch]
            if m.max() <= 0: continue
            core = m[:, :, None] * amt * intro
            region[:] = region * (1 - core * 0.85) + np.array(col) * core * 0.85 * (0.85 + 0.15 * pulse)
            small = cv2.resize(m, (W // 4, fh // 4))
            bl = cv2.resize(cv2.GaussianBlur(small, (0, 0), 7), (W, fh))[:, :, None] * amt * pulse * intro
            region[:] = np.minimum(255, region + np.array(col) * bl * 1.35)
        # overlay: path, labels
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        cr = cairo.Context(surf)
        for path in vid.get('paths', []):
            pts = [to_px(q, crop, s, oy) for q in path['pts']]
            cr.set_source_rgba(1, 1, 1, 0.75); cr.set_line_width(6); cr.set_dash([16, 14])
            cr.move_to(*pts[0])
            for q in pts[1:]: cr.line_to(*q)
            cr.stroke(); cr.set_dash([])
            # head arrow
            (ax, ay), (bx, by) = pts[-2], pts[-1]
            ang = math.atan2(by - ay, bx - ax)
            cr.move_to(bx, by)
            for da in (2.6, -2.6): cr.line_to(bx + 26 * math.cos(ang + da), by + 26 * math.sin(ang + da)); cr.move_to(bx, by)
            cr.set_line_width(7); cr.stroke()
            # dot riding the path, out and back
            ph = (t % path.get('period', 2.2)) / path.get('period', 2.2)
            u = 0.5 - 0.5 * math.cos(2 * math.pi * ph)
            seglen = [math.dist(pts[j], pts[j + 1]) for j in range(len(pts) - 1)]
            d = u * sum(seglen)
            for j, L in enumerate(seglen):
                if d <= L or j == len(seglen) - 1:
                    f = min(1, d / L if L else 0)
                    dx = pts[j][0] + (pts[j + 1][0] - pts[j][0]) * f; dy = pts[j][1] + (pts[j + 1][1] - pts[j][1]) * f
                    break
                d -= L
            cr.set_source_rgba(1, 0.42, 0.1, 1); cr.arc(dx, dy, 15, 0, 2 * math.pi); cr.fill()
            cr.set_source_rgba(1, 1, 1, 1); cr.arc(dx, dy, 7, 0, 2 * math.pi); cr.fill()
        for lab in vid.get('labels', []):
            t0 = words[lab['word']][1] - 0.05
            if t < t0 or t > T_end_word - 0.1: continue
            k = min(1, (t - t0) / 0.2)
            mx, my = to_px(lab['at'], crop, s, oy)
            tx, ty = lab['text_xy']
            cr.set_source_rgba(1, 1, 1, 0.9 * k); cr.set_line_width(3)
            cr.move_to(mx, my); cr.line_to(tx, ty); cr.stroke()
            cr.arc(mx, my, 8, 0, 2 * math.pi); cr.fill()
            cr.select_font_face('Inter', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(40)
            lines = lab['text'].split('\n')
            wmax = max(cr.text_extents(l)[4] for l in lines)
            bw, bh = wmax + 40, 52 * len(lines) + 20
            bx = tx - bw if lab.get('anchor') == 'right' else tx
            by = ty - bh / 2
            cr.set_source_rgba(0.06, 0.07, 0.08, 0.88 * k)
            rr = 14
            cr.new_sub_path(); cr.arc(bx + bw - rr, by + rr, rr, -math.pi / 2, 0); cr.arc(bx + bw - rr, by + bh - rr, rr, 0, math.pi / 2)
            cr.arc(bx + rr, by + bh - rr, rr, math.pi / 2, math.pi); cr.arc(bx + rr, by + rr, rr, math.pi, 3 * math.pi / 2); cr.close_path(); cr.fill_preserve()
            cr.set_source_rgba(*(np.array(ORANGE if lab.get('primary', True) else AMBER) / 255), k); cr.set_line_width(3); cr.stroke()
            cr.set_source_rgba(1, 1, 1, k)
            for li, l in enumerate(lines):
                cr.move_to(bx + 20, by + 10 + 40 + li * 52); cr.show_text(l)
        for extra in vid.get('inset', []):
            if 'word' in extra and t < words[extra['word']][1] - 0.05: continue
            draw_inset(cr, extra, t)
        surf.flush()
        ov = np.ndarray((H, W, 4), np.uint8, surf.get_data()).astype(np.float32)
        oa = ov[:, :, 3:4] / 255
        frame[:] = frame * (1 - oa) + ov[:, :, [2, 1, 0]]
        # header + big word
        paste(frame, *hdr, W / 2, 150)
        cur = None
        for j, (w, a0, b0) in enumerate(words):
            if a0 - 0.04 <= t and a0 < T_end_word - 0.05: cur = j
        if cur is not None and t < T_end_word - 0.05:
            w = words[cur][0].strip('.,?!').upper()
            key = cur
            if key not in word_imgs:
                hl = any(w.startswith(h.upper()) for h in vid['hl'])
                word_imgs[key] = text_img(w, 170, ORANGE if hl else WHITE)
            pop = 1.0 + 0.12 * max(0, 1 - (t - words[cur][1]) / 0.12)
            paste(frame, *word_imgs[key], W / 2, vid.get('word_y', 1180), scale=pop)
        # end card crossfade
        if t >= T_end_word - 0.15:
            k = min(1, (t - T_end_word + 0.15) / 0.3)
            frame[:] = frame * (1 - k) + endframe(vid, tiles, bg) * k
        p.stdin.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()
    mix(vid, tmp, out, T)
    return out


_END = {}
def endframe(vid, tiles, bg):
    if vid['id'] in _END: return _END[vid['id']]
    f = bg.copy()
    tw = 450
    for j, im in enumerate(tiles):
        im = cv2.resize(im, (tw, int(im.shape[0] * tw / im.shape[1])), interpolation=cv2.INTER_AREA).astype(np.float32)
        x0, y0 = 75 + j * (tw + 30), 500
        sub = f[y0:y0 + im.shape[0], x0:x0 + tw]
        a = im[:, :, 3:4] / 255
        sub[:] = sub * (1 - a) + im[:, :, :3] * a
    pil = Image.fromarray(np.clip(f, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(pil)
    ft = font(ANTON, 140); t1 = 'OVERLOAD'
    d.text((W / 2, 250), t1, font=ft, fill=(255, 107, 26), anchor='mm')
    fs = font(INTER, 46)
    d.text((W / 2, 380), 'See every muscle you train.', font=fs, fill=(255, 255, 255), anchor='mm')
    fb = font(INTER, 40)
    d.rounded_rectangle((170, 1560, 910, 1680), 60, fill=(255, 255, 255))
    d.text((W / 2, 1620), 'Overload on the App Store', font=fb, fill=(10, 12, 15), anchor='mm')
    d.text((W / 2, 1745), 'Recovery map shown after ' + vid['title'].lower(), font=font(INTER, 30), fill=(150, 158, 166), anchor='mm')
    _END[vid['id']] = np.array(pil).astype(np.float32)
    return _END[vid['id']]


def draw_inset(cr, spec, t):
    if spec['type'] == 'angle':
        cx, cy, L = spec['xy'][0], spec['xy'][1], 230
        a = math.radians(30)
        cr.set_source_rgba(0.06, 0.07, 0.08, 0.85)
        cr.rectangle(cx - 40, cy - 190, 330, 240); cr.fill()
        cr.set_source_rgba(1, 1, 1, 0.5); cr.set_line_width(5)
        cr.move_to(cx, cy); cr.line_to(cx + L, cy); cr.stroke()
        cr.set_source_rgba(1, 0.42, 0.1, 1); cr.set_line_width(14); cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.move_to(cx, cy); cr.line_to(cx + L * math.cos(a), cy - L * math.sin(a)); cr.stroke()
        cr.set_line_width(4); cr.set_source_rgba(1, 1, 1, 0.9)
        cr.arc_negative(cx, cy, 110, 0, -a); cr.stroke()
        cr.select_font_face('Anton'); cr.set_font_size(64); cr.move_to(cx + 120, cy - 22); cr.show_text('30°')
        cr.select_font_face('Inter', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(24)
        cr.set_source_rgba(1, 1, 1, 0.75); cr.move_to(cx - 20, cy - 150); cr.show_text('BENCH ANGLE')
        cr.set_line_cap(cairo.LINE_CAP_BUTT)
    if spec['type'] == 'note':
        cr.select_font_face('Inter', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(spec.get('size', 26))
        cr.set_source_rgba(1, 1, 1, 0.6); x, y = spec['xy']
        e = cr.text_extents(spec['text']); cr.move_to(x - e[4] / 2, y); cr.show_text(spec['text'])


def mix(vid, video, out, T):
    vo = ROOT / 'vo' / f"{vid['vo']}.mp3"
    music = ROOT.parent / 'batch1' / vid.get('music', '09-chest-day.mp4')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(video), '-i', str(vo), '-i', str(music),
                    '-filter_complex', f"[1:a]atempo={TEMPO},volume=1.6[v];[2:a]volume=0.22,afade=t=out:st={T-0.8:.2f}:d=0.8[m];[v][m]amix=inputs=2:duration=longest:normalize=0[a]",
                    '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', f'{T:.2f}', '-shortest', str(out)], check=True)
    vol = subprocess.run(['ffmpeg', '-i', str(out), '-af', 'volumedetect', '-f', 'null', '-'], capture_output=True, text=True).stderr
    mv = float(vol.split('mean_volume:')[1].split('dB')[0])
    assert mv > -40, f'{out} is too quiet ({mv} dB)'
    print(out, f'{T:.1f}s mean {mv} dB')


if __name__ == '__main__':
    ids = sys.argv[1:] or [v['id'] for v in CFG]
    for v in CFG:
        if v['id'] in ids: build(v)
