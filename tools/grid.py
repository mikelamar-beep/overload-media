"""1-fps frame grid of a finished video for QA (frames 360 px wide). Usage: python3 tools/grid.py in.mp4 out.jpg [fps]"""
import subprocess, sys, glob, os, shutil
from PIL import Image, ImageDraw
src, out = sys.argv[1], sys.argv[2]; fps = sys.argv[3] if len(sys.argv) > 3 else "1"
d = "/tmp/gridf"; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", f"fps={fps},scale=360:-2", f"{d}/%03d.jpg"], check=True)
fs = sorted(glob.glob(f"{d}/*.jpg")); ims = [Image.open(f) for f in fs]; w, h = ims[0].size; cols = 7
g = Image.new("RGB", (w * cols, h * ((len(ims) + cols - 1) // cols)), "white")
for i, im in enumerate(ims):
    ImageDraw.Draw(im).text((8, 8), f"{i/float(fps):.1f}s", fill=(255, 255, 0)); g.paste(im, ((i % cols) * w, (i // cols) * h))
g.save(out, quality=85); print(out, len(ims))
