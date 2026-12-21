#!/usr/bin/env python3
"""Shorten the Haystack end card to about 1.2 s (viewers leave at the logo).

  python3 tools/trim_endcard.py IN.mp4 OUT.mp4 [--hold 1.2]        music-only videos
  python3 tools/trim_endcard.py IN.mp4 OUT.mp4 --cut T             voiced videos: T = end of the last word to
      keep ("Haystack.", before "Search..."), from faster-whisper word timestamps

Finds where the closing logo card takes over, cuts there, and holds the finished card
briefly while the sound fades. Refuses if it can't find a card.
"""
import argparse, json, subprocess, sys
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("--hold", type=float, default=1.2)
ap.add_argument("--fade-at", type=float, help="fade the sound here"); ap.add_argument("--cut", type=float)
a = ap.parse_args()
if a.cut:
    e = a.cut + .35
    r = subprocess.run(["ffmpeg","-y","-v","error","-i",a.src,"-t",str(e),"-af",f"afade=t=out:st={a.cut}:d=0.3","-c:v","libx264","-crf","18","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart",a.out])
    print(f"{a.src} cut at {e:.2f}s"); sys.exit(r.returncode)
p = json.loads(subprocess.run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",a.src],capture_output=True,text=True).stdout)
dur = float(p["format"]["duration"]); v = next(s for s in p["streams"] if s["codec_type"]=="video"); W, H = v["width"], v["height"]
F = 10
g = np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",a.src,"-vf",f"fps={F},scale=108:192:flags=area","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout,np.uint8).reshape(-1,192,108,3).astype(float)
# the card slowly zooms, so compare very small versions of the frames
lo = g.reshape(-1,12,16,6,18,3).mean((2,4))
d = np.abs(lo - lo[-2]).mean((1,2,3))
i = len(g) - 1
while i > 0 and d[i-1] < 9: i -= 1
full = i / F                       # card fully on screen
j = i
while j > 0 and i - j < 8 and np.abs(g[j] - g[j-1]).mean() > 1.2: j -= 1
start = j / F                      # cross-fade into it begins
if dur - full < 1.0: sys.exit(f"no end card found ({dur - full:.1f}s)")
end = start + a.hold
fs, fd = (a.fade_at, .15) if a.fade_at else (start - .05, .6)
fc = (f"[0:v]trim=0:{start},setpts=PTS-STARTPTS,fps=30,format=yuv420p,setsar=1[a];"
      f"[0:v]trim={dur-0.3},setpts=PTS-STARTPTS,select='eq(n,0)',loop=-1:1:0,setpts=N/30/TB,fps=30,trim=0:{a.hold},format=yuv420p,setsar=1[b];"
      f"[a][b]concat=n=2:v=1[v];[0:a]atrim=0:{end},afade=t=out:st={fs}:d={fd}[s]")
r = subprocess.run(["ffmpeg","-y","-v","error","-i",a.src,"-filter_complex",fc,"-map","[v]","-map","[s]","-c:v","libx264","-crf","18","-preset","veryfast","-c:a","aac","-b:a","192k","-movflags","+faststart","-t",str(end),a.out],capture_output=True,text=True)
if r.returncode: sys.exit(r.stderr[-800:])
print(f"{a.src}: {dur:.1f}s -> {end:.1f}s (card began {start:.1f}, full {full:.1f})")
