#!/usr/bin/env python3
"""Pre-post QA for Haystack TikToks. Free, local (ffmpeg, OpenCV, tesseract).

  python3 tools/tiktok_qa.py VIDEO.mp4 [...] [--against POSTED.mp4 ...] [--caption TEXT] [--json OUT]

It measures things that can be measured. It does NOT predict views: use it to block
broken or repetitive videos, then judge the hook by eye on the frame sheet.
BLOCK = never post. WARN = fix, or pick a better video.
"""
import argparse, json, re, subprocess, sys
import cv2, numpy as np, pytesseract

BANNED = [r"\bconferences?\b"]
BAIT = [r"\b(comment|type)\s+[\"']?(amen|me|ready)\b", r"like[- ]for[- ]like", r"follow (me )?for follow"]

def run(*a):
    return subprocess.run(a, capture_output=True, text=True)

def decode(path, w=1080, h=1920, fps=4):
    """Frame 0 at full size, plus the whole video as small grey frames at `fps`."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    f0 = np.frombuffer(raw, np.uint8).reshape(h, w, 3)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={fps}:round=up,scale=54:96:flags=area", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    return f0, np.frombuffer(raw, np.uint8).reshape(-1, 96, 54).astype(np.float32)

def words(f):
    h, w = f.shape[:2]
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    best = []
    for im in (g, 255 - g):
        d = pytesseract.image_to_data(cv2.resize(im, (w * 2 // 3, h * 2 // 3)), config="--psm 11", output_type=pytesseract.Output.DICT)
        ws = [(t, d["left"][i] * 1.5, d["top"][i] * 1.5, d["width"][i] * 1.5, d["height"][i] * 1.5)
              for i, t in enumerate(d["text"]) if float(d["conf"][i]) > 60 and re.search(r"[A-Za-z]{2,}|\d", t)]
        if len(ws) > len(best): best = ws
    return best

def measure(path):
    p = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path).stdout)
    v = next(s for s in p["streams"] if s["codec_type"] == "video")
    a = next((s for s in p["streams"] if s["codec_type"] == "audio"), None)
    dur = float(p["format"]["duration"])
    r = {"file": path, "dur": round(dur, 1), "size": [v["width"], v["height"]], "audio": bool(a)}
    if a:
        e = run("ffmpeg", "-hide_banner", "-i", path, "-af", "volumedetect", "-vn", "-f", "null", "-").stderr
        r["mean_db"] = float(re.search(r"mean_volume: (-?[\d.]+|-inf)", e)[1])
        e = run("ffmpeg", "-hide_banner", "-t", "3", "-i", path, "-af", "silencedetect=n=-38dB:d=0.25", "-vn", "-f", "null", "-").stderr
        m = re.search(r"silence_start: (-?[\d.]+)[\s\S]*?silence_end: ([\d.]+)", e)
        r["sound_start"] = float(m[2]) if m and float(m[1]) < 0.05 else 0.0
    f0, g = decode(path, v["width"], v["height"])
    w0 = words(f0)
    H, W = f0.shape[:2]
    tag = {"app", "store", "store:", "haystack", "adventist", "dating"}
    hook = [w for w in w0 if w[2] < H * .8 and w[0].lower().strip(".,:") not in tag]
    r["hook_words"] = " ".join(w[0] for w in hook)[:120]
    r["hook_n"] = len(hook)
    r["unsafe_words"] = sum(1 for w in hook if w[1] + w[3] > W * .96 or w[1] < W * .025 or w[2] < H * .06)
    d2 = np.abs(np.diff(g[:9], axis=0)).mean((1, 2))
    r["motion_2s"] = round(float(d2.mean()), 2)
    q = g[::2]
    r["static_share"] = round(float((np.abs(np.diff(q, axis=0)).mean((1, 2)) < .6).mean()), 2)
    # brand card: the closing frames that look like the last frame
    n = 0
    for x in reversed(q[:-1]):
        if np.abs(x - q[-1]).mean() > 9: break
        n += 1
    r["endcard_s"] = round((n + 1) * .5, 1)
    # opening layout signature, for the repetition check
    sig = cv2.resize(cv2.cvtColor(f0, cv2.COLOR_BGR2LAB), (18, 32), interpolation=cv2.INTER_AREA).astype(np.float32)
    return r, sig

def judge(r, sim, caption):
    B, W = [], []
    if not r["audio"] or r.get("mean_db", -99) < -30: B.append("no audible sound")
    if r["size"][0] * 16 != r["size"][1] * 9 or r["size"][0] < 720: B.append("not 9:16 at 720p or better")
    if r["dur"] < 5: B.append("under 5 s")
    if r.get("sound_start", 0) > .3: W.append(f"sound starts at {r['sound_start']:.1f}s")
    if r["hook_n"] < 2: W.append("no readable hook on frame 0")
    if r["hook_n"] > 16: W.append("too many words on frame 0")
    if r["unsafe_words"]: W.append("hook text near the edge")
    if r["motion_2s"] < .8: W.append("almost no movement in the first 2 s")
    if r["static_share"] > .6: W.append(f"{r['static_share']:.0%} of it is a still picture")
    if r["endcard_s"] > 2.5: W.append(f"last {r['endcard_s']}s is one screen")
    if r["dur"] > 16: W.append(f"{r['dur']}s long")
    if sim is not None and sim < 9: W.append(f"opening looks like a recent post (distance {sim:.0f})")
    for p in BANNED:
        if re.search(p, caption + " " + r["hook_words"], re.I): B.append("banned word")
    for p in BAIT:
        if re.search(p, caption, re.I): W.append("engagement-bait caption")
    return B, W

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("videos", nargs="+"); ap.add_argument("--against", nargs="*", default=[])
    ap.add_argument("--caption", default=""); ap.add_argument("--json")
    a = ap.parse_args()
    ref = [(x, measure(x)[1]) for x in a.against]
    out, bad = [], 0
    for x in a.videos:
        r, sig = measure(x)
        d = [float(np.abs(sig - s).mean()) for y, s in ref if y != x]
        r["nearest"] = round(min(d), 1) if d else None
        r["block"], r["warn"] = judge(r, r["nearest"], a.caption)
        bad += bool(r["block"]); out.append(r)
        print("BLOCK" if r["block"] else "WARN" if r["warn"] else "PASS", x, "|", "; ".join(r["block"] + r["warn"]), "| hook:", r["hook_words"])
    if a.json: json.dump(out, open(a.json, "w"), indent=1)
    sys.exit(1 if bad else 0)
