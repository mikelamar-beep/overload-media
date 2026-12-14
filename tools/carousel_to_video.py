#!/usr/bin/env python3
"""Turn a TikTok carousel (folder of 1080x1920 slides) into an MP4 slideshow WITH MUSIC.

Rule (Mike, Dec 13, 2026): never post a TikTok without sound. TikTok photo-mode posts sent
through Buffer go out silent, so every carousel is posted to TikTok as this video instead.

Usage: carousel_to_video.py <slide_dir> <music_file> <out.mp4> [--sec 2.8] [--start 0]
Exits non-zero if the result has no audio stream or the audio is near-silent.
"""
import argparse, glob, os, re, subprocess, sys

def slides_in(d):
    files = sorted(glob.glob(os.path.join(d, '*.png'))) or sorted(glob.glob(os.path.join(d, '*.jpg')))
    files = [f for f in files if re.search(r'(slide-)?\d+\.(png|jpg)$', os.path.basename(f))]
    if not files:
        sys.exit(f'no slides in {d}')
    return files

def has_sound(path, floor_db=-50.0):
    streams = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries',
                              'stream=codec_type', '-of', 'csv=p=0', path], capture_output=True, text=True).stdout
    if 'audio' not in streams:
        return False, 'no audio stream'
    log = subprocess.run(['ffmpeg', '-hide_banner', '-i', path, '-vn', '-af', 'volumedetect', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    m = re.search(r'mean_volume: (-?[\d.]+) dB', log)
    if not m:
        return False, 'could not measure volume'
    mean = float(m.group(1))
    return mean > floor_db, f'mean_volume {mean} dB'

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('slides'); ap.add_argument('music'); ap.add_argument('out')
    ap.add_argument('--sec', type=float, default=2.8)
    ap.add_argument('--start', type=float, default=0.0)
    a = ap.parse_args()
    files = slides_in(a.slides)
    fade, n = 0.35, len(files)
    durs = [a.sec] * n
    durs[-1] += 1.0  # hold the end card a bit longer
    total = sum(durs) - fade * (n - 1)
    cmd = ['ffmpeg', '-v', 'error', '-y']
    for f, d in zip(files, durs):
        cmd += ['-loop', '1', '-framerate', '30', '-t', f'{d:.3f}', '-i', f]
    cmd += ['-stream_loop', '-1', '-ss', str(a.start), '-i', a.music]
    fc, prev, off = [], None, 0.0
    for i in range(n):
        fc.append(f'[{i}:v]scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,'
                  f'setsar=1,format=yuv420p,fps=30[v{i}]')
    prev = 'v0'
    for i in range(1, n):
        off += durs[i - 1] - fade
        fc.append(f'[{prev}][v{i}]xfade=transition=fade:duration={fade}:offset={off:.3f}[x{i}]')
        prev = f'x{i}'
    fc.append(f'[{n}:a]atrim=duration={total:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.3,'
              f'afade=t=out:st={max(total - 1.2, 0):.3f}:d=1.2,loudnorm=I=-16:TP=-1.5[a]')
    cmd += ['-filter_complex', ';'.join(fc), '-map', f'[{prev}]', '-map', '[a]',
            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-pix_fmt', 'yuv420p',
            '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-t', f'{total:.3f}', '-movflags', '+faststart', a.out]
    subprocess.run(cmd, check=True)
    ok, why = has_sound(a.out)
    print(f'{a.out}: {total:.1f}s, {n} slides, {why}')
    if not ok:
        os.remove(a.out)
        sys.exit(f'SILENT - refusing to keep {a.out}: {why}')

if __name__ == '__main__':
    main()
