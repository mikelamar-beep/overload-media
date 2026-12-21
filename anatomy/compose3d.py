#!/usr/bin/env python3
"""3D-model version (Dec 21, 2026): three.js render of the Mixamo "Y Bot" mannequin doing hammer curls
(scene in three3d/scene.html, frames via three3d/shoot.js) with the same header, word-by-word captions, muscle
labels, end card and voice as render_map.py.   python3 anatomy/compose3d.py <frames dir> <out id>"""
import json, math, subprocess, sys
from pathlib import Path
import numpy as np, cv2, cairocffi as cairo
sys.path.insert(0, str(Path(__file__).parent))
import render_map as R

frames, oid = Path(sys.argv[1]), sys.argv[2]
vid = dict(next(v for v in R.CFG if v['id'] == 'map-hammer-curl'))
vid['id'] = oid
meta = json.load(open(frames / 'meta.json'))
words = R.words_for(vid)
T_end = next(a for w, a, b in words if w.lower().startswith('overload'))
T = words[-1][2] + 0.9
N = int(T * R.FPS)
hdr = R.text_img(vid['title'], 118, R.WHITE)
tiles = R.end_card(vid)
bg = np.zeros((R.H, R.W, 3), np.float32) + np.array([11, 13, 16])
labels = [dict(word=15, part='upper', text='BRACHIALIS\n(under the biceps)', xy=[40, 470], primary=False),
          dict(word=17, part='fore', text='BRACHIORADIALIS', xy=[40, 1330], primary=True)]
cache = {}
tmp = Path('/tmp') / f'{oid}.mp4'
p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{R.W}x{R.H}', '-r', str(R.FPS), '-i', '-',
                      '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', str(tmp)], stdin=subprocess.PIPE)
for i in range(N):
    t = i / R.FPS
    j = min(i, len(meta) - 1)
    frame = cv2.cvtColor(cv2.imread(str(frames / f'{j:04d}.jpg')), cv2.COLOR_BGR2RGB).astype(np.float32)
    mk = cv2.imread(str(frames / f'm{j:04d}.png')).astype(np.float32) / 255   # BGR: R = primary, G = secondary
    pulse = 0.8 + 0.2 * math.sin(t * 2 * math.pi / 1.3)
    for m, col, amt in ((mk[:, :, 2], R.ORANGE, 1.0), (mk[:, :, 1], R.AMBER, 0.7)):
        if m.max() <= 0: continue
        lum = frame.mean(axis=2, keepdims=True) / 255
        core = m[:, :, None] * amt
        frame[:] = frame * (1 - core) + np.array(col) * (0.55 + 0.6 * lum) * core
        small = cv2.resize(m, (R.W // 4, R.H // 4))
        bl = cv2.resize(cv2.GaussianBlur(small, (0, 0), 8), (R.W, R.H))[:, :, None] * amt * pulse
        frame[:] = np.minimum(255, frame + np.array(col) * bl * 1.2)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, R.W, R.H); cr = cairo.Context(surf)
    for lab in labels:
        t0 = words[lab['word']][1] - 0.05
        if t < t0 or t > T_end - 0.1: continue
        k = min(1, (t - t0) / 0.2)
        mx, my = meta[j]['Right'][lab['part']]
        cr.select_font_face('Inter', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(40)
        lines = lab['text'].split('\n')
        wmax = max(cr.text_extents(l)[4] for l in lines)
        bw, bh = wmax + 40, 52 * len(lines) + 20
        bx, by = lab['xy'][0], lab['xy'][1] - bh / 2
        cr.set_source_rgba(1, 1, 1, 0.9 * k); cr.set_line_width(3)
        cr.move_to(mx, my); cr.line_to(bx + bw / 2, by + (bh if my > by + bh else 0)); cr.stroke()
        cr.arc(mx, my, 8, 0, 2 * math.pi); cr.fill()
        cr.set_source_rgba(0.06, 0.07, 0.08, 0.88 * k); cr.rectangle(bx, by, bw, bh); cr.fill_preserve()
        col = np.array(R.ORANGE if lab['primary'] else R.AMBER) / 255
        cr.set_source_rgba(*col, k); cr.set_line_width(3); cr.stroke()
        cr.set_source_rgba(1, 1, 1, k)
        for li, l in enumerate(lines): cr.move_to(bx + 20, by + 10 + 40 + li * 52); cr.show_text(l)
    surf.flush()
    ov = np.ndarray((R.H, R.W, 4), np.uint8, surf.get_data()).astype(np.float32)
    oa = ov[:, :, 3:4] / 255
    frame[:] = frame * (1 - oa) + ov[:, :, [2, 1, 0]]
    R.paste(frame, *hdr, R.W / 2, 150)
    cur = None
    for jj, (w, a0, b0) in enumerate(words):
        if a0 - 0.04 <= t and a0 < T_end - 0.05: cur = jj
    if cur is not None and t < T_end - 0.05:
        w = words[cur][0].strip('.,?!').upper()
        if cur not in cache:
            hl = any(w.startswith(h.upper()) for h in vid['hl'])
            cache[cur] = R.text_img(w, 170, R.ORANGE if hl else R.WHITE)
        pop = 1.0 + 0.12 * max(0, 1 - (t - words[cur][1]) / 0.12)
        R.paste(frame, *cache[cur], R.W / 2, 1640, scale=pop)
    if t >= T_end - 0.15:
        k = min(1, (t - T_end + 0.15) / 0.3)
        frame[:] = frame * (1 - k) + R.endframe(vid, tiles, bg) * k
    p.stdin.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())
p.stdin.close(); p.wait()
out = R.ROOT / 'videos' / f'{oid}.mp4'
R.mix(vid, tmp, out, T)
