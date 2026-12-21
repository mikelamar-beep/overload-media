# Founder-led videos (Mike on camera), from Dec 21, 2026

Mike films himself (age-first, founder-to-camera talking heads); Claude edits and posts. Inspired by the Boston Reels
"founder-led video" pitch, built from a vidIQ outlier search of men 35-55 fitness posts (Dec 21, 2026).

- **Playbook for Mike** (scripts, filming setup, filming-day order, shot lists, posting plan):
  Claude doc https://claude.ai/artifact/9vY4UonogirVm2kYrcHuNu
- **Scripts as data:** `founder/scripts.json` (F01-F12, screen recordings S1-S9, b-roll G1-G12). Change words there and
  in the doc together, so captions, cues and overlays stay in sync.
- **Editor:** `founder/edit_founder.py`

## Running the editor
```
pip install --break-system-packages faster-whisper     # first time only (downloads small.en)
python3 founder/edit_founder.py F01                      # auto-finds founder/raw/F01A_*.mov, G*.mov, S*.mov
python3 founder/edit_founder.py F05 --keep 2             # F05 part B (the set) stays uncut with natural sound
python3 founder/edit_founder.py F01 --part a.mov b.mov --broll G1=x.mov --screen S3=y.mov --music none
```
Raw naming: `founder/raw/<ID><PART>_<take>.<ext>` (F01A_1.mov, F05B_1.mov), `G1.mov`, `S3.mov`. Raw footage is never
committed (`founder/raw/` is git-ignored). Output: `founder/videos/<ID>.mp4` + `_grid.jpg`, `_cover.jpg`, `_qa.json`.

What it does: picks the take closest to the script; drops restarted sentences; cuts pauses > 0.34 s only where the
audio is actually quiet (so missed words are never cut); alternating 1.0/1.12 punch-ins; voice clean-up and -14 LUFS;
hook text on frame 0; word-by-word captions (Inter Display Black, current word #FF6B1A); checklists, b-roll cutaways
and rounded app-screen cards at their cue words; end card (icon, "OVERLOAD / GYM WORKOUT PLANNER / FREE ON THE APP
STORE"); optional ducked music bed (batch1 track); iPhone HDR is tone-mapped. QA deletes files with no or quiet audio.

## Rules
- Never post without sound (repo-wide hard rule). Look at `_grid.jpg` before queueing: footage must show what the words
  say (zero-mistakes rule). Check `_qa.json` warnings: "cue not heard" means an overlay was skipped.
- A screen with `"fallback": null` (S9) is skipped if not recorded, because a fallback would show the wrong numbers.
- Mike approves the first founder batch before it posts; after that they post on schedule.
- Slots: Mon/Wed/Fri 6:30 PM ET on TikTok and Instagram (@overloadlifts), taking the autopilot's 6:30 PM slot those
  days. Tracker angle: `founder-<format>`.
