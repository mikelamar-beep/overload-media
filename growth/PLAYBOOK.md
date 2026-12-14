# TikTok growth playbook: Overload, Haystack + Reel Talk (Dec 13, 2026)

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
