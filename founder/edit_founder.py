"""Founder-led Overload video editor (Dec 21, 2026).

Turns Mike's raw phone clips into a finished 1080x1920 TikTok / Instagram Reel:
  1. transcribes every take (faster-whisper) and keeps the take that best matches the script
  2. cuts dead air and restarted sentences, with alternating punch-in zooms on the cuts
  3. cleans the voice (high-pass, de-noise, compression) and normalises it to -14 LUFS
  4. word-by-word captions (Inter Display Black, current word in Overload orange)
  5. hook text on frame 0, checklist overlays, b-roll cutaways and real app screen cards at their cue words
  6. end card (app icon + "Overload: Gym Workout Planner / Free on the App Store")
  7. optional music bed, ducked under the voice
  8. QA: refuses to finish a file without an audible audio track; writes a frame grid, a cover and qa.json

Usage:
  python3 founder/edit_founder.py F01 --part founder/raw/F01A_1.mov founder/raw/F01A_2.mov \
      [--part founder/raw/F01B_1.mov --keep 2] [--broll G1=path ...] [--screen S3=path ...] [--music none|bed|path]

Raw files are also found automatically in founder/raw/: <ID><PART>_<take>.* (F01A_1.mov), G1.*, S3.*.
"""
import argparse, glob, json, os, re, subprocess, sys, difflib, shutil

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
W, H, FPS = 1080, 1920, 30
ORANGE_ASS = "&H1A6BFF&"            # FF6B1A in ASS BGR
FONT = "Inter Display Black"
ICON = os.path.join(ROOT, "texts", "icon.png")
RAW = os.path.join(HERE, "raw"); OUT = os.path.join(HERE, "videos")
TMP = "/tmp/founder"; os.makedirs(TMP, exist_ok=True); os.makedirs(OUT, exist_ok=True)
MUSIC_BED = os.path.join(ROOT, "batch1", "09-chest-day.mp4")
GAP = 0.34          # silences longer than this are cut
PAD_IN, PAD_OUT = 0.08, 0.14
HOOK_SECS = 2.9
END_SECS = 2.6

NUM = {"zero": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
       "ten": "10", "eleven": "11", "twelve": "12", "fifteen": "15", "twenty": "20", "thirty": "30", "forty": "40", "fortyfive": "45",
       "fifty": "50", "sixty": "60", "twentyfive": "25", "fortyeight": "48", "twentytwo": "22"}


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        sys.exit(f"FAILED: {' '.join(cmd[:6])} ...\n{r.stderr[-3000:]}")
    return r


def norm_tokens(text):
    t = text.lower().replace("-", "").replace("’", "'")
    toks = re.findall(r"[a-z0-9']+", t)
    return [NUM.get(x, x) for x in toks]


def probe(path):
    r = run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path])
    j = json.loads(r.stdout); v = next((s for s in j["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    return {"dur": float(j["format"]["duration"]), "video": v, "audio": a,
            "hdr": bool(v and v.get("color_transfer") in ("arib-std-b67", "smpte2084"))}


_model = None
def transcribe(path):
    """Word timestamps for a file. Cached by path + size + mtime."""
    global _model
    st = os.stat(path); key = re.sub(r"\W", "_", f"{path}_{st.st_size}_{int(st.st_mtime)}")
    cache = os.path.join(TMP, key + ".json")
    if os.path.exists(cache): return json.load(open(cache))
    from faster_whisper import WhisperModel
    if _model is None: _model = WhisperModel("small.en", device="cpu", compute_type="int8")
    import numpy as np
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768.0
    segs, _ = _model.transcribe(audio, word_timestamps=True, vad_filter=True, beam_size=5,
                                initial_prompt="Overload, PR, progressive overload, supersets, warm-up sets, bro split.")
    out = []
    for s in segs:
        ws = []
        for w in (s.words or []):
            t = w.word.strip()
            if not t: continue
            if ws and (t[0] in "-'’%" or w.word[:1] not in (" ", "")):   # glue "full" + "-time", "45" + "%"
                ws[-1]["w"] += t; ws[-1]["e"] = w.end
            else:
                ws.append({"w": t, "s": w.start, "e": w.end})
        out.append({"start": s.start, "end": s.end, "text": s.text.strip(), "words": ws})
    json.dump(out, open(cache, "w")); return out


def pick_take(takes, ref):
    ref_t = norm_tokens(ref); best = None
    for t in takes:
        segs = transcribe(t); words = " ".join(s["text"] for s in segs)
        score = difflib.SequenceMatcher(None, ref_t, norm_tokens(words)).ratio()
        print(f"   take {os.path.basename(t)}: match {score:.2f}")
        if best is None or score > best[0]: best = (score, t, segs)
    return best


def loudness_track(path):
    """Per-20ms loudness (dB) of a file and its 'quiet' threshold (noise floor + 9 dB), so pauses are judged
    against the room it was filmed in (a gym with music is never truly silent)."""
    import numpy as np
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768.0
    n = len(x) // 320; fr = x[:n * 320].reshape(n, 320)
    db = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9)
    return db, float(np.percentile(db, 12)) + 9.0


def quiet_share(db, thr, a, b):
    i, j = int(a / 0.02), max(int(a / 0.02) + 1, int(b / 0.02))
    seg = db[i:j]
    return float((seg < thr).mean()) if len(seg) else 1.0


def keep_ranges(segs, dur, path, keep_all=False):
    """Ranges of the source to keep: drop restarted sentences, cut pauses longer than GAP, but only pauses that are
    actually quiet, so a word the transcriber missed is never cut out."""
    if keep_all:
        return [(0.0, dur)]
    db, thr = loudness_track(path)
    segs = [s for s in segs if s["words"]]
    kept, dropped = [], []
    for i, s in enumerate(segs):
        nxt = segs[i + 1] if i + 1 < len(segs) else None
        a, b = norm_tokens(s["text"])[:3], norm_tokens(nxt["text"])[:3] if nxt else []
        if nxt and len(a) == 3 and a == b:
            print(f"   dropped restarted line: \"{s['text']}\""); dropped.append((s["start"], s["end"])); continue
        kept.append(s)
    words = [w for s in kept for w in s["words"]]
    if not words: sys.exit("No speech found in the chosen take.")
    ranges = []; cs, ce = words[0]["s"], words[0]["e"]
    for w in words[1:]:
        gap_a, gap_b = ce, w["s"]
        has_flub = any(gap_a - 0.05 <= ds and de <= gap_b + 0.05 for ds, de in dropped)
        if gap_b - gap_a > GAP and (has_flub or quiet_share(db, thr, gap_a, gap_b) > 0.8):
            ranges.append((cs, ce)); cs = w["s"]
        ce = w["e"]
    ranges.append((cs, ce))
    # let each range breathe out to where the sound actually stops (catches trailing words the transcriber missed)
    out = []
    for s, e in ranges:
        k = int(e / 0.02)
        while k < len(db) and k * 0.02 < e + 0.9 and db[k] >= thr: k += 1
        out.append((max(0.0, s - PAD_IN), min(dur, max(e, k * 0.02) + PAD_OUT)))
    return out


def cover_filter(info, zoom=1.0):
    pre = ""
    if info["hdr"]:
        pre = "zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,"
    zw, zh = int(W * zoom) // 2 * 2, int(H * zoom) // 2 * 2
    # face sits in the upper third of a talking-head frame, so bias the zoom crop upward
    return (f"{pre}scale={zw}:{zh}:force_original_aspect_ratio=increase,"
            f"crop={W}:{H}:(iw-{W})/2:(ih-{H})*0.32,setsar=1,fps={FPS},format=yuv420p")


def render_part(src, ranges, out, zoom_cycle=True):
    info = probe(src); fv, fa = [], []
    has_a = info["audio"] is not None
    if not has_a: sys.exit(f"{src} has no audio track. Film with the mic on.")
    z = 1.0
    for i, (s, e) in enumerate(ranges):
        if zoom_cycle and i > 0 and e - s > 0.9: z = 1.12 if z == 1.0 else 1.0
        fv.append(f"[0:v]trim={s:.3f}:{e:.3f},setpts=PTS-STARTPTS,{cover_filter(info, z)}[v{i}]")
        fa.append(f"[0:a]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=mono,"
                  f"afade=t=in:d=0.012,afade=t=out:st={max(0, e - s - 0.015):.3f}:d=0.015[a{i}]")
    n = len(ranges)
    graph = ";".join(fv + fa) + ";" + "".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]"
    run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-c:a", "pcm_s16le", out])


def concat_parts(parts, out):
    lst = os.path.join(TMP, "parts.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out])


def clean_voice(src, out):
    chain = "highpass=f=80,lowpass=f=14000,afftdn=nr=10:nf=-32,acompressor=threshold=-21dB:ratio=3:attack=8:release=120:makeup=3"
    r = run(["ffmpeg", "-v", "info", "-y", "-i", src, "-af", f"{chain},loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"])
    m = json.loads(r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
          f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-af", f"{chain},{ln}", "-ar", "48000", "-ac", "1", out])


def find_cue(words, cue, after=0.0):
    """Start time of the first word of `cue`, matched on letters only so 'warm-up' / 'warm up' / 'warmup' all match."""
    toks = norm_tokens(cue)
    s, owner = "", []
    for i, w in enumerate(words):
        t = "".join(norm_tokens(w["w"])); s += t; owner += [i] * len(t)
    for n in (len(toks), 2, 1):
        sub = "".join(toks[:n])
        if not sub: continue
        k = s.find(sub)
        while k != -1:
            i = owner[k]
            if (k == 0 or owner[k - 1] != i) and words[i]["s"] >= after:   # must start on a word boundary
                return words[i]["s"]
            k = s.find(sub, k + 1)
    return None


def ass_time(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def esc(t):
    return t.replace("{", "(").replace("}", ")").replace("\n", "\\N")


def caption_chunks(words):
    chunks, cur = [], []
    for w in words:
        cur.append(w); txt = " ".join(x["w"] for x in cur)
        if len(cur) >= 3 or len(txt) > 15 or re.search(r"[.,!?;:]$", w["w"]):
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    return chunks


def build_ass(v, words, total, list_events, hidden_windows, end_start):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{FONT},88,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,8,3,5,60,60,0,1
Style: Hook,{FONT},80,&H00FFFFFF,&H00FFFFFF,&H00000000,&H1A000000,0,0,0,0,100,100,0,0,3,26,0,5,90,90,0,1
Style: List,{FONT},60,&H00FFFFFF,&H00FFFFFF,&H00000000,&H40000000,0,0,0,0,100,100,1,0,3,18,0,7,90,90,0,1
Style: End0,{FONT},104,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,2,0,1,7,0,5,60,60,0,1
Style: End1,{FONT},52,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,6,0,5,60,60,0,1
Style: End2,{FONT},58,{ORANGE_ASS.replace('&H', '&H00').rstrip('&')},&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,6,0,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    # hook: on screen from frame 0, key phrase in orange
    hook = v["hook_text"]; key = v.get("hook_key", "")
    hook_end = min(HOOK_SECS, list_events[0][0]) if list_events else HOOK_SECS
    if key and key in hook:
        hook = hook.replace(key, "{\\c" + ORANGE_ASS + "}" + key + "{\\c&HFFFFFF&}", 1)
    ev.append(f"Dialogue: 5,{ass_time(0)},{ass_time(hook_end)},Hook,,0,0,0,,{{\\pos(540,470)\\fad(0,150)}}{hook}")
    # word-by-word captions
    caps = []
    for ch in caption_chunks(words):
        start = ch[0]["s"]
        for j, w in enumerate(ch):
            ws = w["s"] if j else start
            we = ch[j + 1]["s"] if j + 1 < len(ch) else w["e"] + 0.18
            if any(a <= ws < b for a, b in hidden_windows): continue
            parts = []
            for k, x in enumerate(ch):
                t = esc(x["w"].upper())
                parts.append("{\\c" + ORANGE_ASS + "\\fscx106\\fscy106}" + t + "{\\c&HFFFFFF&\\fscx100\\fscy100}" if k == j else t)
            pop = "\\fscx88\\fscy88\\t(0,90,\\fscx100\\fscy100)" if j == 0 else ""
            caps.append([ws, min(we, total), f"{{\\pos(540,1190){pop}}}{' '.join(parts)}"])
    caps.sort(key=lambda c: c[0])
    for k, c in enumerate(caps):          # never two caption lines on screen at once
        if k + 1 < len(caps): c[1] = min(c[1], caps[k + 1][0])
        if c[1] - c[0] > 0.01: ev.append(f"Dialogue: 3,{ass_time(c[0])},{ass_time(c[1])},Cap,,0,0,0,,{c[2]}")
    # checklist items: each appears at its cue and stays until the list ends
    for k, (ts, te, text) in enumerate(list_events):
        y = 420 + k * 98
        ev.append(f"Dialogue: 4,{ass_time(ts)},{ass_time(te)},List,,0,0,0,,{{\\pos(90,{y})\\fad(120,120)}}{{\\c{ORANGE_ASS}}}■ {{\\c&HFFFFFF&}}{esc(text)}")
    # end card text (icon is overlaid by ffmpeg)
    ev.append(f"Dialogue: 6,{ass_time(end_start)},{ass_time(total)},End0,,0,0,0,,{{\\pos(540,660)\\fad(150,0)}}OVERLOAD")
    ev.append(f"Dialogue: 6,{ass_time(end_start)},{ass_time(total)},End1,,0,0,0,,{{\\pos(540,750)\\fad(150,0)}}GYM WORKOUT PLANNER")
    ev.append(f"Dialogue: 6,{ass_time(end_start)},{ass_time(total)},End2,,0,0,0,,{{\\pos(540,825)\\fad(150,0)}}FREE ON THE APP STORE")
    return head + "\n".join(ev) + "\n"


def rounded_assets(cw, ch, r=46, border=7):
    from PIL import Image, ImageDraw
    m = Image.new("L", (cw, ch), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, cw - 1, ch - 1], r, fill=255)
    mp = os.path.join(TMP, f"mask_{cw}x{ch}.png"); m.save(mp)
    b = Image.new("RGBA", (cw + 2 * border, ch + 2 * border), (0, 0, 0, 0))
    ImageDraw.Draw(b).rounded_rectangle([0, 0, cw + 2 * border - 1, ch + 2 * border - 1], r + border, outline=(255, 107, 26, 255), width=border)
    bp = os.path.join(TMP, f"border_{cw}x{ch}.png"); b.save(bp)
    return mp, bp


def find_raw(name):
    hits = sorted(glob.glob(os.path.join(RAW, name + ".*")))
    return hits[0] if hits else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vid"); ap.add_argument("--part", nargs="+", action="append", default=[])
    ap.add_argument("--keep", type=int, action="append", default=[], help="1-based part number to keep uncut (natural sound)")
    ap.add_argument("--broll", action="append", default=[]); ap.add_argument("--screen", action="append", default=[])
    ap.add_argument("--music", default=None); ap.add_argument("--out", default=None)
    ap.add_argument("--scripts", default=os.path.join(HERE, "scripts.json"))
    a = ap.parse_args()

    data = json.load(open(a.scripts)); v = next(x for x in data["videos"] if x["id"] == a.vid)
    out = a.out or os.path.join(OUT, f"{a.vid}.mp4"); base = os.path.splitext(out)[0]
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    parts = a.part
    if not parts:  # auto-discover founder/raw/F01A_1.mov, F01A_2.mov, F01B_1.mov ...
        letters = sorted({os.path.basename(p)[len(a.vid)] for p in glob.glob(os.path.join(RAW, a.vid + "?_*"))})
        parts = [sorted(glob.glob(os.path.join(RAW, f"{a.vid}{L}_*"))) for L in letters]
    if not parts: sys.exit(f"No takes found for {a.vid}. Put them in {RAW} as {a.vid}A_1.mov, {a.vid}A_2.mov ...")
    broll = dict(x.split("=", 1) for x in a.broll); screens = dict(x.split("=", 1) for x in a.screen)
    report = {"id": a.vid, "warnings": []}

    # 1-2. pick takes, cut, render the A-roll
    ref = v["spoken"]; rendered = []
    for i, takes in enumerate(parts, 1):
        print(f"Part {i}: {len(takes)} take(s)")
        score, take, segs = pick_take(takes, ref)
        report[f"part{i}"] = {"take": os.path.basename(take), "match": round(score, 2)}
        if score < 0.35 and i not in a.keep: report["warnings"].append(f"part {i}: best take only matches the script {score:.0%}")
        ranges = keep_ranges(segs, probe(take)["dur"], take, keep_all=(i in a.keep))
        p = os.path.join(TMP, f"{a.vid}_part{i}.mkv"); render_part(take, ranges, p, zoom_cycle=(i not in a.keep)); rendered.append(p)
    aroll = os.path.join(TMP, f"{a.vid}_aroll.mkv")
    concat_parts(rendered, aroll) if len(rendered) > 1 else shutil.copy(rendered[0], aroll)

    # 3. voice
    voice = os.path.join(TMP, f"{a.vid}_voice.wav"); clean_voice(aroll, voice)
    total = probe(voice)["dur"]

    # 4. final-timeline words
    words = [w for s in transcribe(voice) for w in s["words"]]
    report["transcript"] = " ".join(w["w"] for w in words)

    # 5. timed overlays
    def cue_t(c, after=0.0, need=True):
        t = find_cue(words, c, after)
        if t is None and need: report["warnings"].append(f"cue not heard: \"{c}\" (overlay skipped)")
        return t
    end_start = max(0.0, total - END_SECS)
    card_cap = total - 1.3          # app cards may run into the end card window, but the end card always gets >= 1.3 s
    windows_cut, windows_ins = [], []
    for c in v.get("cutaways", []):
        t = cue_t(c["cue"])
        src = broll.get(c["broll"]) or find_raw(c["broll"])
        if t is None: continue
        if not src: report["warnings"].append(f"b-roll {c['broll']} missing (cutaway skipped)"); continue
        windows_cut.append((t, min(t + c["dur"], end_start), src))
    for c in v.get("inserts", []):
        t = cue_t(c["cue"])
        if t is None: continue
        src = screens.get(c["screen"]) or find_raw(c["screen"])
        if not src:
            fb = data["screens"][c["screen"]].get("fallback")
            if not fb: report["warnings"].append(f"{c['screen']} not recorded and has no safe fallback (app card skipped)"); continue
            src = os.path.join(ROOT, fb); report["warnings"].append(f"{c['screen']}: using fallback still {os.path.basename(src)}")
        windows_ins.append((t, min(t + c["dur"], card_cap), src))
    list_events = []
    if v.get("list"):
        lend = total if v.get("list_end") in (None, "END") else (cue_t(v["list_end"]) or total)
        last = 0.0
        for it in v["list"]:
            t = cue_t(it["cue"], last)
            if t is None: continue
            last = t; list_events.append((t, lend, it["text"]))
    if windows_ins: end_start = max(end_start, max(e for _, e, _ in windows_ins))
    windows_cut = [(s0, min(e0, end_start), p0) for s0, e0, p0 in windows_cut if s0 < end_start - 0.3]
    ass = os.path.join(TMP, f"{a.vid}.ass")
    open(ass, "w").write(build_ass(v, words, total, list_events, [], end_start))

    # 6. compose
    inputs = ["-i", aroll, "-i", voice]; fc = []; idx = 2
    fc.append("[0:v]setpts=PTS-STARTPTS[base0]"); last = "base0"
    for k, (s, e, src) in enumerate(windows_cut):
        info = probe(src); d = e - s
        inputs += ["-i", src]
        fc.append(f"[{idx}:v]trim=0:{min(d, info['dur']):.3f},setpts=PTS-STARTPTS+{s:.3f}/TB,{cover_filter(info)}[c{k}]")
        fc.append(f"[{last}][c{k}]overlay=0:0:eof_action=pass:enable='between(t,{s:.3f},{e:.3f})'[bc{k}]"); last = f"bc{k}"; idx += 1
    if windows_ins:
        en = "+".join(f"between(t,{s:.3f},{e:.3f})" for s, e, _ in windows_ins)
        fc.append(f"[{last}]split[bx][by];[by]boxblur=24:3,eq=brightness=-0.28[blur];[bx][blur]overlay=0:0:enable='{en}'[bi]"); last = "bi"
        for k, (s, e, src) in enumerate(windows_ins):
            is_img = src.lower().endswith((".png", ".jpg", ".jpeg"))
            info = None if is_img else probe(src)
            ch = 1400
            if is_img:
                from PIL import Image
                iw, ih = Image.open(src).size
            else:
                iw, ih = int(info["video"]["width"]), int(info["video"]["height"])
                if str(info["video"].get("tags", {}).get("rotate", "0")) in ("90", "270"): iw, ih = ih, iw
            cw = int(round(iw * ch / ih / 2)) * 2
            mask, border = rounded_assets(cw, ch)
            if is_img: inputs += ["-loop", "1", "-t", f"{e - s + 0.1:.3f}", "-i", src]
            else: inputs += ["-i", src]
            inputs += ["-loop", "1", "-i", mask, "-loop", "1", "-i", border]
            mi, bi = idx + 1, idx + 2
            fc.append(f"[{idx}:v]trim=0:{e - s:.3f},setpts=PTS-STARTPTS,scale={cw}:{ch},format=rgba[sc{k}]")
            fc.append(f"[{mi}:v]trim=0:{e - s:.3f},setpts=PTS-STARTPTS,format=gray[mk{k}]")
            fc.append(f"[sc{k}][mk{k}]alphamerge,fade=in:st=0:d=0.15:alpha=1,setpts=PTS+{s:.3f}/TB[card{k}]")
            fc.append(f"[{bi}:v]trim=0:{e - s:.3f},setpts=PTS+{s:.3f}/TB,format=rgba,fade=in:st={s:.3f}:d=0.15:alpha=1[bd{k}]")
            x = (W - cw) // 2; y = 150
            fc.append(f"[{last}][card{k}]overlay={x}:{y}:eof_action=pass:enable='between(t,{s:.3f},{e:.3f})'[ic{k}]")
            fc.append(f"[ic{k}][bd{k}]overlay={x - 7}:{y - 7}:eof_action=pass:enable='between(t,{s:.3f},{e:.3f})'[ib{k}]"); last = f"ib{k}"
            idx += 3
    # end card: dim + icon
    from PIL import Image, ImageDraw
    ic = Image.open(ICON).convert("RGBA").resize((230, 230)); m = Image.new("L", (230, 230), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, 229, 229], 52, fill=255); ic.putalpha(m)
    icon_p = os.path.join(TMP, "icon_round.png"); ic.save(icon_p)
    inputs += ["-loop", "1", "-t", f"{END_SECS + 0.2:.2f}", "-i", icon_p]
    fc.append(f"[{idx}:v]format=rgba,setpts=PTS+{end_start:.3f}/TB,fade=in:st={end_start:.3f}:d=0.15:alpha=1[icon]")
    fc.append(f"[{last}]drawbox=0:0:{W}:{H}:black@0.45:t=fill:enable='gte(t,{end_start:.3f})'[dim]")
    fc.append(f"[dim][icon]overlay=(W-w)/2:310:eof_action=pass:enable='gte(t,{end_start:.3f})'[pre]")
    fc.append(f"[pre]subtitles={ass}:fontsdir=/usr/share/fonts/opentype/inter,format=yuv420p[vout]"); idx += 1
    # audio: voice + optional ducked music bed
    music = a.music or v.get("music", "none")
    if music != "none":
        mpath = MUSIC_BED if music == "bed" else music
        inputs += ["-stream_loop", "-1", "-i", mpath]
        fc.append(f"[{idx}:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,volume=-20dB,"
                  f"afade=t=out:st={total - 1.2:.3f}:d=1.2[mus]")
        fc.append("[1:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit[vo][sc]")
        fc.append("[mus][sc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=300[duck]")
        fc.append("[vo][duck]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89[aout]")
    else:
        fc.append("[1:a]aformat=sample_rates=48000:channel_layouts=stereo,alimiter=limit=0.89[aout]")
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
         "-t", f"{total:.3f}", "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-profile:v", "high",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", out])

    # 7. QA
    info = probe(out)
    if not info["audio"]: os.remove(out); sys.exit("QA FAIL: no audio track. File deleted.")
    r = run(["ffmpeg", "-v", "info", "-i", out, "-af", "volumedetect,ebur128=framelog=quiet", "-f", "null", "-"])
    mean = float(re.search(r"mean_volume: ([-\d.]+)", r.stderr).group(1))
    lufs = float(re.findall(r"I:\s+([-\d.]+) LUFS", r.stderr)[-1])
    if mean < -35: os.remove(out); sys.exit(f"QA FAIL: audio too quiet (mean {mean} dB). File deleted.")
    report.update({"file": out, "secs": round(info["dur"], 2), "size": f"{info['video']['width']}x{info['video']['height']}",
                   "mean_db": mean, "lufs": lufs, "cutaways": len(windows_cut), "app_cards": len(windows_ins), "list_items": len(list_events)})
    if info["dur"] > 62: report["warnings"].append("over 60 s: trim the script")
    run(["python3", os.path.join(ROOT, "tools", "grid.py"), out, base + "_grid.jpg", "2"])
    run(["ffmpeg", "-v", "error", "-y", "-ss", "0.5", "-i", out, "-frames:v", "1", "-q:v", "2", base + "_cover.jpg"])
    json.dump(report, open(base + "_qa.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in report.items() if k != "transcript"}, indent=1))


if __name__ == "__main__":
    main()
