"""Overload end card (Dec 24, 2026 audit): the last 1.5 s of every Overload video is a real app screen, the app's full
name and how to find it. There is no link in the TikTok bio, so App Store search is the only way from video to install.

  python3 tools/app_endcard.py in.mp4 out.mp4      # append the card to a finished video (AI muscle videos)
chart/render_chart.py uses card() directly.
Screen: tools/endcard/overload-workout.png, taken from the app's own workout screen. Retake it when that screen changes.
"""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, SEC = 1080, 1920, 1.5
ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
INTER_B = os.path.join(ROOT, "haystack", "fonts", "InterDisplay-ExtraBold.otf")

def card(path):
    c = Image.new("RGB", (W, H), (14, 16, 18)); d = ImageDraw.Draw(c)
    def line(y, t, f, col): d.text((W / 2, y), t, font=f, fill=col, anchor="mm")
    line(300, "OVERLOAD:", ImageFont.truetype(ANTON, 130), (255, 107, 26))
    line(435, "GYM WORKOUT PLANNER", ImageFont.truetype(ANTON, 92), (255, 255, 255))
    s = Image.open(os.path.join(ROOT, "tools", "endcard", "overload-workout.png")).convert("RGB")
    w = 720; s = s.resize((w, round(s.height * w / s.width)), Image.LANCZOS)
    m = Image.new("L", s.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, s.width - 1, s.height - 1], 44, fill=255)
    x, y = (W - w) // 2, 545
    d.rounded_rectangle([x - 12, y - 12, x + w + 11, y + s.height + 11], 54, fill=(42, 47, 52)); c.paste(s, (x, y), m)
    line(1470, "Search it on the App Store", ImageFont.truetype(INTER_B, 60), (255, 255, 255))
    c.save(path); return path

def append(src, out):
    p = card("/tmp/overload_endcard.png")
    fps = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", src], capture_output=True, text=True).stdout.strip()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-loop", "1", "-framerate", fps, "-t", str(SEC), "-i", p, "-filter_complex",
                    f"[0:v]scale={W}:{H},setsar=1,fps={fps},format=yuv420p[a];[1:v]setsar=1,format=yuv420p[b];[a][b]concat=n=2:v=1:a=0[v];[0:a]apad=pad_dur={SEC}[au]",
                    "-map", "[v]", "-map", "[au]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-maxrate", "8M", "-bufsize", "16M", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", out], check=True)

if __name__ == "__main__": append(sys.argv[1], sys.argv[2])
