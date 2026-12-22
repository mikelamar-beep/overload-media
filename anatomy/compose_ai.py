#!/usr/bin/env python3
"""AI-rendered muscle videos (Dec 21, 2026): one rep from Veo 3.1 Lite (start frame = end frame = the style still,
so it loops seamlessly), looped under the voiceover, with the header, one-word-at-a-time captions and the Overload
recovery-map end card from render_map.py.

    python3 anatomy/compose_ai.py <rep.mp4> <config id> <out id>
"""
import math, subprocess, sys
from pathlib import Path
import numpy as np, cv2
sys.path.insert(0, str(Path(__file__).parent))
import render_map as R

rep, cid, oid = sys.argv[1], sys.argv[2], sys.argv[3]
vid = dict(next(v for v in R.CFG if v['id'] == cid)); vid['id'] = oid
words = R.words_for(vid)
T_end = next(a for w, a, b in words if w.lower().startswith('overload'))
T = words[-1][2] + 0.9
N = int(T * R.FPS)

# decode the rep once at 1080x1920, then play it as a loop (it starts and ends on the same frame)
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', rep, '-vf', f'fps={R.FPS},scale={R.W}:{R.H}:flags=lanczos',
                      '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
clip = np.frombuffer(raw, np.uint8).reshape(-1, R.H, R.W, 3)
L = len(clip) - 1            # last frame == first frame, skip it so the loop doesn't stutter
hdr = R.text_img(vid['title'], 118, R.WHITE)
tiles = R.end_card(vid)
bg = np.zeros((R.H, R.W, 3), np.float32) + np.array([11, 13, 16])
cache = {}
tmp = Path('/tmp') / f'{oid}.mp4'
p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{R.W}x{R.H}', '-r', str(R.FPS), '-i', '-',
                      '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', str(tmp)], stdin=subprocess.PIPE)
for i in range(N):
    t = i / R.FPS
    z = 1.0 + float(__import__("os").environ.get("ZOOM", "0.07")) * (0.5 - 0.5 * math.cos(math.pi * min(1, t / T_end)))   # slow push-in (ZOOM=0 to turn off)
    M = np.float32([[z, 0, R.W / 2 * (1 - z)], [0, z, R.H * 0.42 * (1 - z)]])
    frame = cv2.warpAffine(clip[i % L], M, (R.W, R.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    # darken the top and bottom a touch so the text reads
    if 'shade' not in cache:
        y = np.linspace(0, 1, R.H)[:, None, None]
        cache['shade'] = (1 - 0.45 * np.clip(1 - y / 0.16, 0, 1) - 0.35 * np.clip((y - 0.72) / 0.28, 0, 1)).astype(np.float32)
    frame *= cache['shade']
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
        R.paste(frame, *cache[cur], R.W / 2, vid.get('ai_word_y', 1560), scale=pop)
    if t >= T_end - 0.15:
        k = min(1, (t - T_end + 0.15) / 0.3)
        frame[:] = frame * (1 - k) + R.endframe(vid, tiles, bg) * k
    p.stdin.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())
p.stdin.close(); p.wait()
R.mix(vid, tmp, R.ROOT / 'videos' / f'{oid}.mp4', T)
