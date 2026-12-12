# Overload media

Finished marketing videos for the Overload app (@overloadlifts), hosted here so Buffer can pull them for scheduled TikTok posts.

## Haystack

The `haystack/` folder holds the Haystack (Adventist dating app) video pipeline, scripts and finished videos. See `haystack/README.md`.

## Overload TikTok autopilot (3 a day, from Dec 12, 2026)

Mike's decision (Dec 12, 2026): @overloadlifts posts **3 different videos a day**, fully automated, no approval step. A daily scheduled task ("Overload daily TikTok (3x/day)") keeps Buffer stocked 8 days ahead and writes new batches when it runs low.

- **Slots (America/New_York):** 7:15 AM, 12:15 PM, 6:30 PM every day. 6:30 PM stays the main slot (it beat mornings in the Dec 2–9 test). The batch-4 posts already queued at 6:30 PM through Dec 31 stay as they are.
- **Channel:** Buffer TikTok channel `overloadlifts` (6b05ae5e8541f09ecb8b6f82) only. The Overload Facebook Page is not connected to Buffer right now.
- **New batches:** `batchN/` (batch5, batch6, …) with `batchN.json` + `render.py` (copy of batch4's renderer pointed at its own folder) + `videos/`. Same winning format as batches 3–4: fix-a-mistake hook with a number on screen from frame one, ~8 s, music only, loops, 10 of 14 end on the wordmark and up to 4 on an app screen (batch 2 `screens/`). Hooks and tips must differ from every earlier batch. Add `"approved": true` only after the frame-grid QA passes.
- **Assets:** Mixkit dark-warehouse clips 52079–52099 download from `https://assets.mixkit.co/videos/<id>/<id>-720.mp4` into `/tmp/mk/clips`; music is the audio of `batch1/*.mp4` extracted to `/tmp/mk/audio/<name>.m4a` (`ffmpeg -i batch1/09-chest-day.mp4 -vn -c:a copy /tmp/mk/audio/09-chest-day.m4a`).
- **Video URLs for Buffer:** commit-pinned raw URLs (jsDelivr fails past ~550 MB): `https://raw.githubusercontent.com/mikelamar-beep/overload-media/<SHA>/batchN/videos/<file>.mp4`.
- **Captions:** a question or tag-a-friend prompt, at most one Overload mention ("Overload (Gym Workout Planner on the App Store)"), 5 hashtags starting with #gymtok. No URLs (TikTok has no clickable links). `isAiGenerated: false` (no synthetic voice).
- **`overload-state.json`:** which video went to which slot (`posted[<batch>/<id>] = {date, time, tiktok: <post id>}`), so nothing is posted twice.
