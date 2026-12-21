"""Muscle masks for the Overload anatomy figure (paths copied from overload-app src/engine/bodyAnatomy.ts)."""
import json, io
from pathlib import Path
import numpy as np, cairosvg
from PIL import Image
B = json.load(open(Path(__file__).parent / 'body.json'))
VB = {'front': (40, 115, 644, 1250), 'back': (764, 115, 644, 1250)}

def render(side, paths, scale, fill='#fff', outline=None, base=None):
    x, y, w, h = VB[side]
    W, H = int(w * scale), int(h * scale)
    body = ''
    if outline: body += f'<path d="{B["outline"][side]}" fill="{outline[0]}" stroke="{outline[1]}" stroke-width="2.5"/>'
    for d, f in paths: body += f'<path d="{d}" fill="{f}"/>'
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {w} {h}" width="{W}" height="{H}">{body}</svg>'
    return np.array(Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert('RGBA'))

def bbox(side, k):
    m = render(side, [(B[side][k]['d'], '#fff')], 0.5)[:, :, 3]
    ys, xs = np.nonzero(m > 0)
    x, y, _, _ = VB[side]
    return (x + xs.min() * 2, y + ys.min() * 2, x + xs.max() * 2, y + ys.max() * 2)

if __name__ == '__main__':
    for side in ['front', 'back']:
        for k, s in enumerate(B[side]):
            if s['group'] in ('forearms', 'shoulders', 'chest', 'biceps', 'triceps', 'hamstrings', 'glutes', 'lowerback'):
                print(side, k, s['group'], bbox(side, k))
