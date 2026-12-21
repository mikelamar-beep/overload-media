# TikTok growth playbook: Overload, Haystack + Reel Talk (Dec 13, 2026)

## HARD LIMIT: 2 Overload posts a day (Mike, Dec 21, 2026)
Overrides everything older, here and in task prompts, including test and experiment slots.
- At most 2 posts per calendar day (ET) on each Overload account: TikTok, Instagram, Facebook.
- Before scheduling, count EVERY post that day at any time: Buffer (scheduled and sent) plus poster/queue.json. If the day already has 2, it is full, even if the 9:30 AM or 6:30 PM slot looks open. Buffer also holds some posts after `buffer_until`; they count.
- A new video idea replaces a queued post or takes the next day with room. Never add a third.
- Post HQ enforces this with `daily_cap: 2`; Buffer does not, so check before every create_post. Late overflow would post after midnight, so never queue a third entry.

Mike's goal: many more views. Research (Dec 13, 2026) says the indie apps that grow on TikTok post lots of slideshows across several accounts. So the plan is more volume, carousel-first, and a daily feedback loop. The daily scheduled tasks read this file.

## HARD RULE: never post a TikTok without sound (Mike, Dec 13, 2026)
Every TikTok, on every account (Overload, Haystack, Reel Talk and any new one), must be a video with an audible audio track. TikTok photo-mode carousels sent through Buffer go out SILENT, so never post images to a TikTok channel. Render every carousel to a video with music first: `python3 tools/carousel_to_video.py <slide_dir> <music> <slide_dir>.mp4` (Haystack: Mixkit tracks from `haystack/library.json`, `--start 8 --sec 3.0`; Overload: audio of `batch1/*.mp4`, `--sec 2.6`). The script refuses to keep a silent file. Before queueing, confirm Buffer's upload_asset result shows an `audioCodec`. Instagram/Facebook carousels can stay as images.

## What changed on Dec 13
- **4th daily slot per app, carousel-style slideshows posted as videos with music** (see hard rule above) (most accounts top out around 4 posts a day):
  - Overload (@overloadlifts): 8:45 PM ET every day. Content: `slides/setN.json`, 6-slide sets (`"tips"` key), rendered with `python3 slides/render_slides.py slides/setN.json`, then turned into a video with music by `tools/carousel_to_video.py`.
  - Haystack (@haystackdatingapp): Sun–Thu 9:30 PM, Fri 10:30 AM (before sundown), Sat 11:45 PM ET. Content: batch items with `"slot": "carousel4"`, rendered with `haystack/carousel.py`, then turned into a video with music by `tools/carousel_to_video.py`.
  - Reel Talk (@reeltalk.app): 7:30 AM ET every day, as a 6-slide hook slideshow **video with music** (Mike's Reel Talk rule: never silent, never image carousels). Made by the Reel Talk daily task with render.js + slides-video.sh.
  - Regular video slots stay as they were (3 a day each).
- **6-slide "hook → 4-5 points → reveal" format.** Slide 1 hook is about another person plus a conflict or doubt ("When your skinny friend asks...", "When the potluck auntie..."). The app is never named in the hook; it shows up only on the last slide and in the caption. This follows the Larry/Snugly and Cal AI pattern.
- **Hook banks:** `growth/hooks-overload.json`, `growth/hooks-haystack.json` (formulas, rules, used ids, queue). Take hooks from the queue and add new ones when fewer than 10 remain.
- **Tracker:** the "App Growth Tracker" Google Sheet (id 10zfEjobFogBvTSC-SStGuCs2xrwEN2_28JeTSqwUwNY) has a "TikTok Posts" tab: one row per post with app, date, slot, format, angle, hook, views, likes, comments, shares, avg watch time. Daily tasks append new rows and refresh metrics for the last 14 days.

## Rules from the research
- Carousels get about the same reach as video on TikTok but much more engagement; small accounts do well with them. Our best Haystack post so far was a carousel (423 views, 11 shares, Dec 6).
- Watch time/completion first, then shares and saves. "Save this" lists and "comment the number" prompts earn saves and comments.
- Search: put the topic words in the slide 1 text and in the first line of the caption.
- Vary every post (no duplicates across accounts). TikTok is cracking down on repetitive AI spam accounts; label realistic AI images as AI.
- Weekly: keep the angles that beat the channel median, drop the bottom ones.

## Multiple accounts (needs Mike: TikTok accounts need a phone)
Each app gets 2-3 extra "creator" accounts in the same niche, each with its own angle. Setup per account: create it on the phone, warm it up for about a week (30 min a day watching and engaging in the niche, a few non-app posts) before any app content, then connect it to Buffer. Buffer's plan currently allows 4 channels, and all 4 are used, so each new account needs a Buffer channel slot.
- Overload: `@overload.over40` (lifting after 40, dad strength), `@overload.beginner` (gym nerves, first 90 days), `@overload.bench` (bench/chest/arms progress).
- Haystack: `@sdasinglesdaily` (relatable SDA singles humor), `@haystack.faith` (verses, prayer, marriage-minded).
- Reel Talk: `@reeltalk.datenight` (date-night picks and couple movie lists), `@reeltalk.couples` (relatable movie-night couple humor). Hook slideshow videos with music only.
Once a new channel shows up in Buffer with a name containing "overload", "haystack"/"sda" or "reeltalk"/"reel", the daily task posts slideshow videos with music there: 1 a day in week 1, 2 a day in week 2, then 3 a day. It uses different hooks from the main account, follows each account's angle, and never posts the same set to two accounts.


## Dec 14 research (vidIQ outliers + ElevenLabs), approved by Mike
Full write-up: Claude doc "Social media playbook: Haystack and Overload" (https://claude.ai/artifact/BsoaVxqg5sa1zZQJyWaHS1).
- **Haystack was stuck at ~100–190 views per post** (Dec 10–14): same 13 s text-card template every time, near-zero shares. The Christian-dating posts that broke out (10–477x their creator's median) were nearly all voice-led: encouragement ("God sees your desire for marriage", 167K), marriage-minded advice lists (126K), hot takes ("How to date in church", 365K), hyper-specific church humor (227K), and comment-section matchmaking (56K). Competitor apps (SALT, Upward, Ark, Holy, Eden) are general Christian; Haystack's edge is SDA specifics.
- **Overload**: concrete one-principle posts win (double progression 863 views); generic questions lose. Breakouts in the niche: study summaries with animated numbers (380K, 427K), myth flips (228K, 692K), number-first hooks.
- **Algorithm 2026**: watch time/completion first; own voiceover reportedly ~10% more reach than trending audio alone; repetitive batch-identical posts and AI faces get down-ranked.
- **Changes**: every Haystack batch now includes at least 4 ElevenLabs-voiced videos (`eleven:nicole`) in the formats above, 17–22 s; no two posts in a row in the same style still applies. Overload voiced formats (myth-bust reels) use ElevenLabs Montana; the voice can now be mixed locally (elevenlabsusercontent.com downloads work from the workspace as of Dec 14), so `vidiq_compose` isn't needed (vidIQ credits are scarce: 150/month).

## Overload style experiments (Mike, Dec 17, 2026: "keep experimenting with video style, concept, design; must be engaging with a strong hook out of the gate")
- Every Overload batch keeps testing. Of each new batch of 10: 6 in the current best format, 4 in experiment styles (at least 1 style that has never been posted before).
- First-frame rule for every video: the hook (a number, a claim or a relatable line) is fully readable on frame 0, inside the frame, never cropped by an animation, and it says something the viewer wants answered.
- Styles so far (renderer: `exp/render_exp.py`, JSON like `exp/exp1.json`, footage through `library/assign.py` as always):
  - `baseline`: batch10 8 s study tip (`batch10/render.py`).
  - `slam`: giant stat lands on frame 0 (punch-in, shake, flash), hook under it, then kinetic word-by-word captions with orange keyword boxes.
  - `verdict`: MYTH/FACT split screen; the fact half is dimmed with a "?" until 1.6 s, then stamps in; ends on the study + takeaway.
  - `pov`: TikTok-native black-on-white text boxes, one relatable line, punchline swap at 3.5 s. No study.
- Styles to build next, one per batch until each has run twice: `ranked` (tier list of exercises per muscle, S→D), `countdown` (3-2-1 list, best last), `before-after numbers` (Overload screen of a lift going up week by week, real screens only), `question card` (white card, one question, answers appear as the comments would), `green-screen reaction` to a myth headline (text only, no real person's post).
- Tracker: put the style name in the "Angle" column for every Overload video. Rank styles by median views and avg watch %; after 4+ posts, drop any style below the baseline median and give its slots to the leader. Report the style ranking in the Monday summary.
- Exp 1 (Dec 17): slam-protein, verdict-cardio, slam-rest, pov-holidays, verdict-machines, pov-5lb, queued Dec 23–30 between baseline posts.
