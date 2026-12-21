# Overload media

## HARD RULE: never post a TikTok without sound (Mike, Dec 13, 2026)
Every TikTok, on every account (Overload, Haystack, Reel Talk and any new one), must be a video with an audible audio track. TikTok photo-mode carousels sent through Buffer go out SILENT, so never post images to a TikTok channel. Render every carousel to a video with music first: `python3 tools/carousel_to_video.py <slide_dir> <music> <slide_dir>.mp4` (Haystack: Mixkit tracks from `haystack/library.json`, `--start 8 --sec 3.0`; Overload: audio of `batch1/*.mp4`, `--sec 2.6`). The script refuses to keep a silent file. Before queueing, confirm Buffer's upload_asset result shows an `audioCodec`. Instagram/Facebook carousels can stay as images.


Finished marketing videos for the Overload app (@overloadlifts), hosted here so Buffer can pull them for scheduled TikTok posts.

## Founder-led videos (Mike on camera, from Dec 21, 2026)
Scripts, editor and rules: `founder/README.md`. Founder videos take the 6:30 PM slot on Mon/Wed/Fri; the autopilot keeps its other slots.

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

## Formats from the Dec 14 competitor analysis (Project doc `claude/competitor-video-analysis.md`)

- **Strength-rank carousels** (`slides/render_rank.py`, `slides/rank1.json`): 8 slides, hook over a matched still → Beginner…Elite, one tier per slide → full ladder + comment prompt → app card. Numbers are Overload's own STANDARDS (overload-app `src/engine/extras.ts`, men). TikTok gets the `.mp4` from `tools/carousel_to_video.py`. Reply to bodyweight comments with a new set at that bodyweight.
- **Myth-bust reels** (`myth/render_myth.py`): ~35 s, one cited study, animated numbers, a real app screen only near the end, "send this to your gym bro" CTA. Voice: ElevenLabs (Montana, `Jyn1nkIE3PRt6dLoOGyf`, eleven_v4). Update Dec 14, 2026: elevenlabsusercontent.com downloads now work from the workspace (curl the generation's preview_url), so mix the voice locally with ffmpeg under the music bed and check it with faster-whisper (`tools/eleven_lines.py` shows how). Avoid `vidiq_compose`/`vidiq_edit_media` for this: vidIQ credits are only 150 a month. Post with `isAiGenerated: true`.
- **Debate one-liners** (`batch9/`): ~7 s, provocative line → short answer → wordmark.
- **Chart overlays** (`chart/render_chart.py`, `CHART=chart2.json` for other sets): headline + color-coded rows that slide in, or a checklist variant (rows with `"text"`). **This-or-that polls** (`versus/render_versus.py`): split screen, two matched clips, "Comment 1 or 2". Test slot: 9:30 AM (and open 3 PM slots).
- **Every caption asks for a one-number or yes/no reply** ("Just the number 👇", "Comment 1 or 2 👇").

## Zero-mistakes rule (Mike, Dec 15, 2026)
"It's imperative these videos make no mistakes and know what they're talking about." On Dec 15 two library clips were mislabeled (44421/100551 were hanging leg raises tagged as pull-ups; 21272 is a barbell curl tagged as dumbbells), and a pull-up poll went to the queue with leg-raise footage. Since then:
- Every clip in `library/clips.json` was audited (Dec 15). Small thumbnails were NOT enough: they missed 100538 (a chest-supported row, pad on chest, tagged chest press) and 23657 (behind-the-neck press, tagged lat pulldown). Audit and QA frames must be at least 360 px wide. Ask: where is the pad, which way does the weight move, what is the implement (barbell / dumbbell / cable / machine)? A tag is only allowed if that exercise is visible in EVERY frame of the range.
- Claims: no overreach. E.g. 'split sets over 2 days = more growth' is NOT supported when weekly volume is equal; say only what the evidence says.
- `chart/render_chart.py` and `versus/render_versus.py` refuse to render if the words name an exercise the clip isn't tagged with. Batch renderers already run `library/assign.py`.
- Before queueing ANY video: look at a 1-fps frame grid of the finished file, with its text, and confirm each beat's footage shows what the words say, and that the framing actually shows the movement (bar, grip, weight). If in doubt, don't post it.
- Every number or claim is either a cited study (named on screen or in the caption) or standard, mainstream guidance. No invented stats.

## Footage matching (hard rule, Mike Dec 13, 2026)

The footage has to show what the words say: a bench press caption or line gets bench press footage, curls get curls, and so on. Until Dec 13 the renderer cycled 20 dark-warehouse clips at random, and those clips only show ropes, kettlebells, landmine and overhead presses and a bike, so most videos mismatched.

- `library/clips.json` holds every allowed clip, tagged by what it actually shows (checked frame by frame), with its source URL and usable start-time range. `sh library/fetch.sh` downloads them into `/tmp/mk/clips`.
- Each video in `batchN.json` has `"pools"`: one pool per beat (bench, incline, chest, chestfly, machine, curl, arms, deadlift, row, pulldown, pullup, back, shoulderpress, water, shake, rest, cardio, warmup, heavy, lift). `python3 library/assign.py batchN/batchN.json` fills the clips and fails if any beat or caption names an exercise its clip doesn't show. Run it before every render; never hand-pick clip ids.
- No footage yet for squats, leg press, lunges, leg day, calves, lateral raises, rear delts or triceps. Don't write those tips. `"dropped"` on a video means it's never rendered or queued (Dec 13: lateral-raise, calves, squat-depth, skip-legs; the matching Buffer posts were moved to drafts).
- To add footage: find a Mixkit clip page, get its `-720.mp4` URL, look at a frame grid, then add it to `clips.json` with honest tags.
