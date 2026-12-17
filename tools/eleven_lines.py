#!/usr/bin/env python3
"""ElevenLabs voice lines for the video renderers (Dec 14, 2026).

ElevenLabs is reached through Claude's ElevenLabs connector, not an API key, so lines are generated in the
Claude session and cached in the repo (vo-cache/<key>.mp3). Renderers read the cache; nothing here calls
ElevenLabs itself.

Voices (a batch video sets "voice": "eleven:<name>"; a scene may set its own for skits):
  will    = bIHbv24MWmeRgasZH58o  Haystack skits (him)
  nan     = jVMsZEw3hfmEAe9OUUtS  Haystack skits (grandma / mom)
  nicole  = 54FMJGnzgRE67pxXGHg4  Haystack (warm, conversational American female)
  montana = Jyn1nkIE3PRt6dLoOGyf  Overload (deep, warm American male; myth-bust reels)
  atlas   = CUFzAnEQmwKo5fWiMylE  Overload alt (deep, rich, confident American male)
Model: eleven_v4. Inline direction tags like [warm] or [laughs softly] may lead a "say" line; they are spoken
as direction, not words, and are part of the cache key.

Workflow (preferred: one ElevenLabs call per video):
  a. python3 tools/eleven_lines.py script haystack/batches/batch-NN.json <video id>  -> voice_id + prompt
  b. ElevenLabs creative_generate_speech(model_id "eleven_v4", voice_id, prompt, generations_count 1, the same
     flow_id for the whole batch), then creative_get_generations for each preview_url.
  c. python3 tools/eleven_lines.py split haystack/batches/batch-NN.json <video id> '<preview_url>'
     (needs pip install --break-system-packages faster-whisper; first run downloads the tiny.en model).
     Check every HEARD line matches its SCRIPT line (Whisper writes numbers as digits and may hear
     "Haystack" as "Hey Stack"; that's fine). If a line carries a word from the next one, re-run split or
     generate that line alone (workflow below). Spoken list numbers ("One.", "Two.") split badly: write
     "First." / "Next." instead.
  The end line ("Haystack. Search Haystack Adventist Dating on the App Store.") is shared across videos:
  once cached it is reused, so a later split may overwrite it; check its HEARD line.

Workflow (one line at a time):
  1. python3 tools/eleven_lines.py need haystack/batches/batch-NN.json
     -> prints JSON [{"key", "voice_id", "text"}] for every line not cached yet.
  2. For each: ElevenLabs creative_generate_speech(model_id "eleven_v4", voice_id, prompt=text,
     generations_count 1), then creative_get_generations(flow_id, [generation id]) for its preview_url.
  3. python3 tools/eleven_lines.py fetch <key> '<preview_url>'   (downloads, checks it is real audio)
  4. Render as usual, commit vo-cache/ with the batch.
"""
import hashlib, json, re, subprocess, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / 'vo-cache'
VOICES = {'nicole': '54FMJGnzgRE67pxXGHg4', 'will': 'bIHbv24MWmeRgasZH58o', 'nan': 'jVMsZEw3hfmEAe9OUUtS', 'montana': 'Jyn1nkIE3PRt6dLoOGyf', 'atlas': 'CUFzAnEQmwKo5fWiMylE'}


def voice_id(voice):
    name = voice.split(':', 1)[1]
    return VOICES.get(name, name)


def key(voice, text):
    return hashlib.sha1(f"{voice_id(voice)}|{text.strip()}".encode()).hexdigest()[:16]


def cached(voice, text):
    p = CACHE / f"{key(voice, text)}.mp3"
    return p if p.exists() and p.stat().st_size > 2000 else None


def lines_of(batch):
    for v in batch['videos']:
        voice = v.get('voice', '')
        if not voice.startswith('eleven:') or v.get('dropped'):
            continue
        for s in v.get('scenes', []) + [v.get('end') or {}]:
            if s.get('say'):
                yield s.get('voice', voice), s['say']


def need(path):
    batch = json.loads(Path(path).read_text())
    out, seen = [], set()
    for voice, text in lines_of(batch):
        k = key(voice, text)
        if k in seen or cached(voice, text):
            continue
        seen.add(k)
        out.append({'key': k, 'voice_id': voice_id(voice), 'text': text})
    print(json.dumps(out, indent=1))


def fetch(k, url):
    CACHE.mkdir(exist_ok=True)
    p = CACHE / f"{k}.mp3"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=120) as r:
        p.write_bytes(r.read())
    d = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(p)],
                       capture_output=True, text=True).stdout.strip()
    if not d or float(d) < 0.3:
        p.unlink(missing_ok=True)
        sys.exit(f"{k}: not usable audio")
    print(f"{p.relative_to(ROOT)}  {float(d):.2f}s")


def video_lines(batch, vid, only=None):
    """Lines of one video; with only='eleven:<name>', just that character's lines (skits have several voices)."""
    v = next(x for x in batch['videos'] if x['id'] == vid)
    voice = only or v['voice']
    return voice, [s['say'] for s in v['scenes'] + [v.get('end') or {}]
                   if s.get('say') and s.get('voice', v['voice']) == voice]


def script(path, vid, only=None):
    """One ElevenLabs prompt for a whole video (fewer calls, one consistent read): lines on their own paragraphs."""
    voice, lines = video_lines(json.loads(Path(path).read_text()), vid, only)
    print(json.dumps({'voice_id': voice_id(voice), 'lines': len(lines), 'prompt': '\n\n'.join(lines)}, indent=1))


def _words(text):
    return re.findall(r"[A-Za-z0-9']+", re.sub(r'\[[^\]]*\]', '', text))


NUM = {'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5', 'six': '6', 'seven': '7', 'eight': '8',
       'nine': '9', 'ten': '10', 'eleven': '11', 'twelve': '12'}


def _norm(w):
    w = re.sub(r"[^a-z0-9]", '', w.lower())
    return NUM.get(w, w)


def split(path, vid, url, only=None):
    """Download a whole-video take and cut it into its lines. Word timings come from faster-whisper (tiny.en,
    pip install faster-whisper): each cut goes in the widest pause within 2 words of where the line's word
    count says it ends. Prints what each piece actually says so it can be checked against the script."""
    import tempfile, numpy as np
    from faster_whisper import WhisperModel
    voice, lines = video_lines(json.loads(Path(path).read_text()), vid, only)
    if len(lines) == 1:  # one line: keep the whole take
        CACHE.mkdir(exist_ok=True); fetch(key(voice, lines[0]), url); return
    CACHE.mkdir(exist_ok=True)
    tmp = Path(tempfile.mkdtemp())
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=120) as r:
        (tmp / 'take.mp3').write_bytes(r.read())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(tmp / 'take.mp3'), '-ar', '16000', '-ac', '1',
                    '-f', 'f32le', str(tmp / 'take.raw')], check=True)
    a = np.fromfile(tmp / 'take.raw', dtype=np.float32)
    segs, _ = WhisperModel('tiny.en', compute_type='int8').transcribe(a, word_timestamps=True)
    ws = [w for s in segs for w in s.words]
    counts = [len(_words(t)) for t in lines]
    scale = len(ws) / max(1, sum(counts))
    cuts, idx, cum = [], 0, 0
    for c in counts[:-1]:
        cum += c
        target = min(len(ws) - 2, max(idx, round(cum * scale) - 1))
        lo, hi = max(idx, target - 3), min(len(ws) - 2, target + 3)
        last = _norm(_words(lines[len(cuts)])[-1])
        same = [i for i in range(lo, hi + 1) if _norm(ws[i].word) == last]
        best = (min(same, key=lambda i: abs(i - target)) if same
                else max(range(lo, hi + 1), key=lambda i: ws[i + 1].start - ws[i].end))
        cuts.append(best); idx = best + 1
    bounds, prev = [], 0
    for b in cuts + [len(ws) - 1]:
        bounds.append((prev, b)); prev = b + 1
    total = len(a) / 16000
    for i, (text, (w0, w1)) in enumerate(zip(lines, bounds)):
        t0 = 0.0 if i == 0 else (ws[w0 - 1].end + ws[w0].start) / 2
        t1 = total if i == len(lines) - 1 else (ws[w1].end + ws[w1 + 1].start) / 2
        out = CACHE / f"{key(voice, text)}.mp3"
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(tmp / 'take.mp3'), '-ss', f"{t0:.3f}", '-to',
                        f"{t1:.3f}", '-c:a', 'libmp3lame', '-q:a', '2', str(out)], check=True)
        heard = ''.join(w.word for w in ws[w0:w1 + 1]).strip()
        print(f"{t1 - t0:5.2f}s  SCRIPT: {text}\n        HEARD:  {heard}")


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'need' and len(sys.argv) == 3:
        need(sys.argv[2])
    elif cmd == 'fetch' and len(sys.argv) == 4:
        fetch(sys.argv[2], sys.argv[3])
    elif cmd == 'script' and len(sys.argv) in (4, 5):
        script(*sys.argv[2:])
    elif cmd == 'split' and len(sys.argv) in (5, 6):
        split(*sys.argv[2:])
    else:
        sys.exit(__doc__)
