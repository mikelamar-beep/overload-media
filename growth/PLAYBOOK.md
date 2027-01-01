# TikTok growth playbook: Overload, Haystack + Reel Talk (Dec 13, 2026)

## HAYSTACK: DON'T CALL OUT AI (Mike, Dec 31, 2026)
Never write "made with AI" or similar in a Haystack video, caption or comment. Realistic AI video still needs each platform's own label: Buffer `isAiGenerated: true` on TikTok, and `"ai_label": true` on the queue.json entries (Post HQ then sets Instagram's and Facebook's built-in label, and adds a caption line only if the platform refuses it). Never post realistic AI video without that label: TikTok can remove it and Instagram stops recommending it.

## HAYSTACK SWIPE INFOGRAPHICS FIRST (Mike, Jan 1, 2027)
Mike asked for infographic swipes set to trending music, then "prioritize these". They take the evening slots ahead of the chart videos: Jan 2 9:00 PM which haystack, Jan 3 7:30 PM state map, Jan 4 7:30 PM best places. Charts: Jan 3 and 4 at 12:30 PM, Jan 6 7:30 PM. Those days are full. This lifts the "no carousels" rule for this style only (`haystack/swipes/`, source in `source/s.html`); the old card carousels stay benched. TikTok: Buffer phone reminder (`schedulingType: "notification"`) with the 1080x1920 images so Mike adds the sound, never automatic (it would go out silent). Instagram and Facebook: the 1080x1350 `feed/` images. Every number needs a named source on the slide.

## HAYSTACK CHART VIDEOS GO FIRST (Mike, Jan 1, 2027)
Mike: "Move them up to the front of the queue because what we're doing is not working." Animated data charts (`haystack/charts/`, drawn in code, free) came first until the swipes above. TikTok goes out as a Buffer phone reminder so Mike adds a trending sound; Instagram and Facebook post by themselves. Haystack logo on screen the whole time. If a video is for one gender, say so in the first word ("Ladies," / "Guys,"). Judge on average watch time: 7 s or more means make more.

## HAYSTACK CLONE SPLIT SCREEN, TESTING (Mike, Jan 1, 2027)
`hay-tinder-clone` (Tinder twin vs Haystack twin, real filters) goes out Jan 5, 7:30 PM ET on TikTok (automatic, own sound), Instagram and Facebook. Approved by Mike, caption included. That day is full: don't book another Haystack video on it. Compare views and watch time with the chart videos once it is 72 h old. How: `haystack/whiteboard/README.md`.

## HAYSTACK: NO "AUNTIES" (Mike, Jan 1, 2027)
Never say "auntie", "aunty" or "the aunties" in a Haystack video, caption, on-screen text or AI prompt. Mike: "That's not a thing." Use mom, grandma, the pastor or a married friend. Older drafts that use it (04-potluck-aunties, 74-car-aunt-comebacks, 84-car-auntie-setup and the Buffer drafts) stay benched; don't reschedule or remake them.

## HAYSTACK LIST SERIES (Mike, Dec 28, 2026): make these first
Mike: "Ideas type content seem to be working the best on TikTok. Lean into more of that… then end with Haystack, showing the app and functionality."
- **Main format:** numbered list (3, 4, 5 or 7), payoff last, then a real hand using the real app, a question, logo card. How: `haystack/lists/README.md`. The presenter format below is the second choice.
- Evidence (Buffer, small sample): the "Which one are you guilty of?" list carousel 440 views and 11 shares, "Save this for your next Sabbath" 294, green flags 227; most other posts 60-130.
- Judge after the first four (Dec 29, 30, 31, Jan 2): views, average watch, shares and saves against the 60-130 range.
- "Tonight" videos go out Saturday after sundown only.

## HAYSTACK FORMAT (Mike, Dec 26, 2026): REALISTIC PRESENTER + REAL APP — overrides the format rules below
Mike: "The TikTok videos need to be remade with nano banana veo and Omni using real looking people using the app. And showing the app functionality."
- **Second format:** a realistic AI presenter holds the phone up, the real app goes full screen doing what they say, back to the presenter, 1.1 s logo card. How: `haystack/ugc/README.md`.
- **Never make or post skits, chat skits, cards, carousels or mascot videos again** (Mike, Dec 29: "don't post the old ones"). All remaining ones are Buffer drafts and stay there, held batch items included (205). An empty day is better than an old one.
- Early evidence (Buffer, small sample): the Dec 23 realistic presenter video got 121 views and 6.3 s average watch; the skits and cards around it got 63-79 views and 1-2.9 s.
- The QA gate, stall brake and content rules below still apply. Showing the app inside the video is now wanted.

## HAYSTACK RULES (Mike, Dec 21, 2026) — override everything below for Haystack
Mike: "drop to 2x a day, only the best of the best get posted, pre-posting QA, we can't get <100 views a video."

**Why:** Buffer data, 58 posts, Nov 27–Dec 20. Median views by how many Haystack posts went out in the 24 h before: 0 = 149, 1 = 169, 2 = 121, 3 = 122, 4 = 109, **5 or more = 5** (9 of 13 stayed under 10 views). Bursts stall the account.

**Slots: exactly 2 a day, no 4th carousel slot.** Sun–Thu 12:30 PM and 7:30 PM; Fri 7:45 AM and 12:30 PM; Sat 9:00 PM and 11:00 PM (ET). Never more than 2 posts in any 24 h, except the pinned Southern countdown (on those days, drop regular posts to stay at 2).

**An empty slot beats a weak post.** Never fill a slot with a video that fails the gate.

**The gate (every video, before it is queued):**
1. `python3 tools/tiktok_qa.py <video> --against <the last 6 posted and queued videos> --caption "<caption>"`. Any BLOCK: don't post. Two or more WARNs: fix or drop. An "opening looks like a recent post" warning always means drop or redesign.
2. View frames at 0, 0.7 and 2 s. The hook must be readable on frame 0, name a specific situation, and make you want the answer. If you'd scroll past it, drop it.
3. End card: 1.2 s or less (`tools/trim_endcard.py`). Voiced videos end right after "Haystack."; never cut a word.
4. Length 8–16 s. In our data, shorter videos hold a larger share of viewers (rank correlation -0.43, 43 posts). Nothing else the checker measures predicted views, so it is a filter for broken or repetitive videos, not a view predictor. The frame review decides.
5. No plain text-card or white-box carousel template more than twice a week. Lead with animated skits, chat skits and people on camera.
6. Captions: ask a real question. No "comment AMEN / ME / READY".

**Stall brake:** before queueing, look at the last 3 posts that are 12+ hours old. If all 3 are under 20 views, post nothing for 24 h, then resume at 1 a day until one passes 100.

**Judge a format after 4 posts:** median under 100 = retire it.

`state.json` entries with `"benched"` were pulled on Dec 21 by this gate; never queue them again without a redesign.

## OVERLOAD: 3D MUSCLE VIDEOS ONLY (Mike, Dec 26, 2026) — overrides everything below for Overload
Mike: "The 3d muscle videos on TikTok are performing the best. Pivot all content to that." On all Overload accounts (TikTok, Instagram, Facebook):
1. **Only 3D muscle videos.** No charts, "What's your rank?", tips or anything else. Still one post a day (9:30 AM ET TikTok, 12:15 PM IG/FB).
   **One-off exception (Mike, Dec 29, 2026: "test this format once on IG"):** `ovl-ig-fix5-carousel` (7-slide "Same weight for months? Save these 5 fixes."), Instagram only, Jan 2, 2027, 6:30 PM ET. Keep it in the queue next to that day's 3D video; don't mirror it, and don't make more until Mike has seen the result. The Instagram `daily_cap` is 2 only so both can go out; still plan one post a day.
   **Same carousel on TikTok (Mike, Dec 29, 2026: "Launch it tomorrow"):** `slides/fix5-tiktok/` as a swipeable photo post, Dec 30, 2026, 9:30 AM ET, Buffer reminder only (`schedulingType: "notification"`). This is the one allowed exception to "never post images to a TikTok channel": Mike adds a sound in TikTok before posting. Never switch it to automatic, which would post it silent. It is not in `poster/queue.json`, so it isn't mirrored. The TikTok copy of `ovl-3d-incline-45` moves to Jan 7, 9:30 AM ET, so that TikTok slot is taken; its IG/FB copy still runs Dec 30.
2. **App endings (Mike, Dec 26: "The app screens need to look like they're on a phone and show multiple screens, that relate to the workout exercise").** In every video the app sits on a whole phone the entire time, shows at least 2 screens, and every screen is for the exercise in the video. Never crop into the phone, never go full-bleed, never show another exercise. Test: `"end": "phone"` = 5-screen walk-through (plan, set, rest timer, progress, recovery); `"end": "map"` = 2 screens (set, recovery map). Both finish on the logo card. Alternate them, and swap which exercise gets which. After 4 posts of each are 72 h old, compare median views, average watch % and shares; keep the winner and say so.
3. **How to make one (free):** add an entry to `anatomy/batch3d.json`, run `python3 anatomy/compose_v2.py <id>`, view a frame grid, check every claim against ExRx or a named study. 10-13 s, spoken part under about 22 words, two-line hook on frame 0 that never covers the head.
4. **Loops ready now:** `hammer-rep-shorts`, `lateral-rep-shorts`, `incline-rep-chest` (the incline glow was fixed on Dec 26 and is off hold; never use `incline-rep-shorts`). Until new loops exist, the same loop needs 2 other videos in between, always with a new script and hook. The 7-day loop rule is back once there are 7 or more loops.
   **Every new rep goes through `python3 anatomy/make_loop.py <rep>` first** (Mike, Dec 26: the loops stuttered and weren't seamless). `compose_v2.py` reads the `<rep>-loop.mp4` it writes. Veo clips start a second rep in the last frames and snap back; the script cuts at the end of the rep, joins it to frame 0 and plays every frame once at 30 fps. Check its printout: the seam step must be well under the median. If a turn snaps, add it to `EASE`.
5. **New loops: Nano Banana still, then Veo or Omni for the motion** (Mike, Dec 26). ElevenLabs is out of credits until Jan 5, 2027; never buy credits. First in line: `anatomy/ai/shoulder-press-still-nb3.png` (Nano Banana 3 still, approved look, needs a Veo rep). Next: the mannequin holding a phone up to the camera with a blank screen, so the real app can be placed on it (Mike's reference: a presenter holding her phone up, then the app full screen, then a logo card).
6. App screens live in `tools/appscreens/<lift>/` (hammer, incline, lateral). A new exercise needs its own set first: see `tools/appscreens/README.md`. Say only what those screens show.
7. **TikTok posts are phone reminders, not auto-posts (Mike, Dec 26: "Ping me to push TikTok, so I can pick trending music").** This replaces "schedulingType automatic" in the daily task. Every Overload TikTok goes to Buffer with `schedulingType: "notification"`, mode customScheduled, 9:30 AM ET, and a **voice-only** copy of the video, so his sound doesn't clash with a music bed. Make it from the finished video and `anatomy/vo/<id>.mp3` (volume 1.25, limiter, apad, `-c:v copy`) as `anatomy/videos/tiktok/<id>-voice.mp4`; it must still pass the sound check (mean above -30 dB). Put the Buffer id in the queue entry's `buffer_post`. Instagram and Facebook stay automatic at 12:15 PM with the music version. A reminder past its time that Mike hasn't posted is not an error: leave it, don't auto-post it, and mention it in the summary.
8. **Second format, testing: wrong vs better form, side by side (Mike, Dec 27, 2026).** An explainer with an ultra-realistic fitness model, never the 3D mannequin, made in Google Flow (flow.google.com, Mike's own account). The one exception to rule 1. `form/forms.json` + `python3 form/compose_form.py <id>`: left panel WRONG, right panel BETTER, same person, same gym; the side not being explained dims; the app on a phone, then the logo card. Stills are 0 credits (Nano Banana 3): make the start pose once, then edit it into the wrong top and the better top. Clips are Flow frames-to-video from those stills; the free plan refills to 50 credits a day at about 9:54 PM ET. Never buy credits. Check every frame: the wrong side shows exactly the named mistake, the better side is textbook, two hands, two dumbbells, no logos. The form points must match what named trainers or ExRx say. Label as AI-generated. The daily task may not make these by itself (Flow needs Mike's signed-in browser); it only queues finished ones. **How the first one was made (Dec 27, 9 credits a clip):** Omni 1.2 Flash, 720p, 3 s, 9:16. In the picture's history, use "Save to projects" on each pose so it shows in the End frame picker. The settings reset to 360p, 8 s after every clip. Download through Chrome. Then `python3 form/loop.py src.mp4 out.mp4 first last up_rate down_rate` makes the seamless rep. Post HQ sends the AI label to TikTok only, so put "Model and video made with AI." in the Instagram/Facebook caption of every realistic-person video. First one posts Dec 29; compare its views and watch time with the 3D videos before making more.
   **Third format, testing: gym-interview tier ranking (Mike, Dec 31, 2026).** A made-up AI bodybuilder (Mike's pick, "A") ranks lifts while a tier board fills in: `tier/`, `python3 tier/compose_tier.py <id>`. Videos run Jan 1 and Jan 3, 2027; don't move or replace them. Never put "AI-generated" text on a video; turn on TikTok's AI setting and put "Model and video made with AI." in the Instagram/Facebook caption. He never endorses Overload. The daily task may not make these by itself. Compare views and watch time with the 3D videos once both are 72 h old.
   **Fourth format, testing: wrong vs right split screen (Mike, Jan 1, 2027).** `ovl-wrong-right-january`, Jan 1, 6:30 PM ET on TikTok (automatic, with its own sound), Instagram and Facebook; a second post that day, approved by Mike. The Facebook `daily_cap` is 2 only so it can go out; still plan one post a day. The "Same weight for 8 weeks" TikTok moved to Jan 2, 6:30 PM, so that day is full. The daily task may not make these by itself. Compare views and watch time once it is 72 h old.
9. **Holistic audit fixes (Dec 27, 2026).** (a) The phone is on screen by second 3 in every video (viewers leave at about 4 s): `compose_v2.py` now slides in a small whole phone and enlarges the app at the end. (b) `hammer-rep-shorts` is **on hold**: the glow vanishes behind the dumbbells for half the rep. It needs a new rep filmed from the side or a 3/4 angle; `3d-hammer-how` and `3d-hammer-both` stay pulled until then. (c) Never use one loop twice in a week once enough loops exist; new loops can now come free from Google Flow (50 credits a day, Mike's signed-in browser), so don't wait for ElevenLabs. (d) Incline claims say "30 to 45 degrees lit up the upper chest most": the 2020 study found no significant gap between the two. (e) One color chart a week is allowed as a comparison. (f) Say "First 3 workouts free. No account." when making an offer. (g) Decision rule: after eight 3D posts are 72 h old, keep daily 3D if median views top 200 and median watched tops 35%; otherwise every other day.

## OVERLOAD: DEC 24, 2026 AUDIT RULES (approved by Mike; override everything older below for Overload)
1. **One post a day** on each Overload account: 9:30 AM ET on TikTok, 12:15 PM on Instagram and Facebook. No second slot.
2. Three formats only, in rotation: color charts, AI muscle videos, and **"What's your rank?"** (6-7 s: frame 0 is a loaded bar mid-lift with e.g. "BENCH RANK AT 180 LB", then one standard every 0.8 s using the app's own numbers from `src/engine/extras.ts` STANDARDS in overload-app, then the app card). No stock-footage tips, slideshows, polls, or promos of 14 s or longer.
3. Never the same rep loop within 7 days, and never the same script twice.
4. Frame 0 always carries the full hook and isn't near black (`chart/render_chart.py` enforces both). AI videos need a full hook line that stays up ("HAMMER CURLS: NOT JUST BICEPS"), not just the exercise name.
5. The last 1.5 s is always the app card: `python3 tools/app_endcard.py in.mp4 out.mp4` (charts get it automatically).
6. TikTok posts: `isBrandOrganic: true` ("your brand"); AI figures also `isAiGenerated: true`.
7. **On hold until re-made:** `ai-incline-press`, `ai-incline-tips` (at the top the glow sits on the inner upper arm and reads as biceps) and `ai-hammer-tips` (glow disappears in the top half; names mistakes over a perfect rep). In new loops, check that the glow stays on the named muscle for the whole rep and the dumbbells stay in frame.
8. **Never post** `frequency-chart`: a 25-study review (PubMed 30558493) found no meaningful difference between frequencies when weekly sets are equal.

## OVERLOAD FORMAT RULES (Mike, Dec 22, 2026): "the AI muscle video and the colorful charts work best"
**Data:** Buffer metrics, 35 @overloadlifts TikToks, Dec 12-21. Median 139 views, about 40% average watch.
- **AI muscle video** (`anatomy/compose_ai.py`, 1 post): 619 views in under 24 h, 6.3 s average watch (54% of 11.6 s, the most watch time of any post), 27 likes (4.4% of views, the best like rate).
- **Color charts** (`chart/render_chart.py`): weekly-sets chart 631 views at 65% watched (the best retention of any post); bench-rarity chart 284 views with 7 shares; double-progression ladder 182.
- **Study-backed tips get shared:** "same plates" 17 shares, bench rarity 7, heavy-vs-light (Morton) 6. Generic questions with no number get about 0.
- **Losers:** app-demo and promo videos 14 s or longer (90-125 views, 15-30% watched); "tag the friend" humor (139-232); "Overload texts you" skit (90).
- **Comments: 0 on all 35 posts.** "Comment a number" and "yes or no" asks don't work here. Drop them.

**Rules from now on (Overload TikTok, Instagram and Facebook):**
1. **PRIORITY ORDER (Mike, Dec 22: "make more like these and prioritize them, the old style isn't getting much engagement"):** (a) AI muscle videos FIRST, aim for 1 a day on TikTok (9:30 AM slot), mirrored to IG/FB; (b) color charts (`chart/render_chart.py`, free) for the other slot; (c) nothing else. Retire the old styles: question/poll videos ("Yes or no 👇", "Just the number 👇"), tag-a-friend, debates, rank photos, myth/another-person carousels, promos and app demos. When you find one still queued, replace it with an AI video or a chart. AI videos need ElevenLabs credits (about 1,150 each: 430 shorts still edit or 190 fresh still, 730 Veo rep, plus the voiceover); credits reset monthly on the 5th (131k a month on Creator, about 100 videos). If credits run out (Mike won't buy more), use the free fallback in anatomy/README.md ("Free version"): reuse an approved rep loop with a new script and the free Kokoro voice, then fill the rest with charts.
2. AI muscle videos: one ElevenLabs still (gpt-image-2.5-sunburst, 9:16, about 190 credits), then ONE 4 s rep in Veo 3.1 Lite (9:16, 720p, audio off, still wired as BOTH start_frame and end_frame, about 730 credits), looped by `anatomy/compose_ai.py` under a Montana voiceover. Prompt for the glow to stay on; don't ask for it to get brighter (that made the dumbbells see-through). Check every rep frame for full range of motion, correct grip and solid equipment before queueing. Each one must name the exact muscles and be correct anatomy (ExRx or a cited study). **The mannequin always wears plain matte black compression shorts down to mid-thigh** (Mike, Dec 22: a bare mannequin reads as nude). Put the shorts in the still prompt, say "the black shorts stay on" in the Veo prompt, and never put "clothing" in the negative prompt. An old bare clip can be fixed for free with `anatomy/shorts_overlay.py <rep.mp4> <shorts-still.png> <out.mp4>` (it lays the shorts from an edited still over each frame; it works only when the hips stay still). Image edits cost about 430 credits, not 190.
3. Charts: 3-5 colored rows, a full-chart hold at the end so people save it, footage that matches the exercise (library guard).
4. Length: 8-12 s. Nothing over 12 s unless it's voiced and the voice carries it.
5. Captions: open with "Save this for ___ day" or the study's finding, then one short real question. No "comment the number / yes or no / tag a friend".
6. Every video names Overload only at the end (end card, plus one line in the caption).
7. Judge every format after 4 posts on views and average watch %; anything with a median under 150 views gets retired.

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
- **6-slide "hook → 4-5 points → reveal" format.** Slide 1 hook is about another person plus a conflict or doubt ("When your skinny friend asks...", "When your church friend..."). The app is never named in the hook; it shows up only on the last slide and in the caption. This follows the Larry/Snugly and Cal AI pattern.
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
