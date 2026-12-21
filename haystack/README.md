# Haystack social videos (TikTok + Facebook Reels)

Same workflow as Overload: stock footage + captions + end card + music, rendered here, hosted here, and queued in Buffer.

## HARD RULE: never post a TikTok without sound (Mike, Dec 13, 2026)
Every TikTok, on every account (Overload, Haystack, Reel Talk and any new one), must be a video with an audible audio track. TikTok photo-mode carousels sent through Buffer go out SILENT, so never post images to a TikTok channel. Render every carousel to a video with music first: `python3 tools/carousel_to_video.py <slide_dir> <music> <slide_dir>.mp4` (Haystack: Mixkit tracks from `haystack/library.json`, `--start 8 --sec 3.0`; Overload: audio of `batch1/*.mp4`, `--sec 2.6`). The script refuses to keep a silent file. Before queueing, confirm Buffer's upload_asset result shows an `audioCodec`. Instagram/Facebook carousels can stay as images.

## Files
- `render.py` – renders a batch file into 1080x1920 MP4s (`python3 render.py batches/batch-02.json --out /tmp/hs-out`). Needs ffmpeg + Pillow. Downloads Mixkit clips/music on demand.
- `library.json` – vetted Mixkit clip IDs by mood, and music track IDs.
- `batches/batch-NN.json` – the scripts (scenes, captions, first comment). `"approved": true` means Mike OK'd the batch for posting.
- `videos/batch-NN/<id>.mp4` – finished videos. Buffer pulls them from
  `https://cdn.jsdelivr.net/gh/mikelamar-beep/overload-media@main/haystack/videos/batch-NN/<id>.mp4`
- `state.json` – what has been queued (video id → date, Buffer post ids).

## Posting schedule (America/New_York)
**Superseded Dec 21, 2026: 2 TikToks a day, each through the QA gate. See "HAYSTACK RULES" at the top of growth/PLAYBOOK.md.** Older schedule, for reference:
TikTok: 3 videos a day (Mike, Dec 12, 2026). Sun–Thu 7:45 AM, 12:30 PM, 7:30 PM; Friday 7:45 AM, 12:30 PM, 3:30 PM (all before sundown); Saturday 9:00 PM, 10:00 PM, 11:00 PM (after sundown, safe year-round).
Facebook: still 1 a day, at the TikTok evening slot (Sun–Thu 7:30 PM, Fri 12:30 PM, Sat 9:00 PM), using the same video as that TikTok slot. Morning/midday TikTok videos are TikTok-only.
Every slot gets a different video; a video is never posted twice to the same channel.

## Content rules
- Audience: Seventh-day Adventist singles, marriage-minded. Warm, faith-friendly, light humor.
- Never show or imply real members, member counts, matches or testimonials that aren't real. No seeded test profiles.
- Only describe features that exist (check the app repo's CLAUDE.md). Sabbath Mode (app pause) was removed Nov 2026: don't mention the app resting on Sabbath.
- Footage: no alcohol, kissing, meat dishes, jewelry close-ups, or other-faith imagery. Use clips from `library.json`; add new Mixkit clips only after checking a frame of each.
- On-screen text has no emoji (the font can't draw them); emoji are fine in captions.
- TikTok has no clickable links (no Website field until the account is verified or hits 1,000 followers), so every video drives App Store search: render.py puts an "App Store: Haystack Adventist Dating" tag on every scene and the end card shows the phrase typed in an App Store search bar. Keep the phrase exactly "Haystack Adventist Dating" (matches the App Store title).
- TikTok caption format: (1) hook with a question or "tag a friend" to drive comments, (2) one line with search keywords ("Adventist dating app", "SDA singles", "Seventh-day Adventist"), (3) the line 👉 Free on the App Store: search "Haystack Adventist Dating", (4) 5 hashtags starting with #sdasingles #adventist. No URLs.
- Facebook caption ends with "link in the comments 👇"; the first comment carries the App Store link.
- Fully automated (Mike, Dec 12, 2026): new batches are 14 videos, written with `"approved": true` once every video passes the frame-grid QA check (no human approval step). Hooks must differ from every earlier batch.

## Hook-first voiceover format (Dec 2026, batch 04 on)
Batches 01–03 averaged ~150 views with 2–4 s watch time; feature-ad videos did worst and the life-first "first date questions" video did best. New batches use this format:
- **Spoken hook in the first second** about Adventist life (POV, "signs you…", red flag/green flag, rate this, comment ME/AMEN). On-screen text matches the voice.
- **80% about SDA singles life, not app features.** Haystack appears only on the end card and in the caption. At most 1–2 feature videos per batch.
- **End with a comment prompt** (rate it, pick one, tag someone).
- Voiceover: `"voice": "af_heart"` (or `"am_michael"`) on the video, `"say"` on every scene and on `"end"` ("Haystack. Search Haystack Adventist Dating on the App Store."). Setup once per session: `pip install --break-system-packages -q kokoro-onnx soundfile pillow` and download `kokoro-v1.0.onnx` → /home/claude/tts/kokoro.onnx and `voices-v1.0.bin` → /home/claude/tts/voices.bin from https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0.
- **TikTok posts of voiceover videos must set `isAiGenerated: true`** (synthetic voice).
- A batch file with `"priority": true` is posted before older approved batches.
- Hosting note (Dec 3, 2026): jsDelivr URLs for commits after the repo passed ~550 MB fail in Buffer ("Video could not be read from its URL"). Use the commit-pinned raw URL instead: `https://raw.githubusercontent.com/mikelamar-beep/overload-media/<SHA>/haystack/videos/batch-NN/<id>.mp4` (works in Buffer).

## Hard-hook text format (Dec 3, 2026, batch 05 on)
Mike asked for scroll-stopping hooks. Batch 05 has no voiceover: the hook is on screen in frame one (`"hook": true` on scene 0 = no caption fade, 0.3 s punch-in zoom), the brand tag shows on every scene, 4 scenes + end card (~13 s), and every caption ends in a comment prompt. No synthetic voice or AI imagery, so TikTok posts use `isAiGenerated: false`. Batch 05 took the Dec 3–10 slots; the bumped videos (08, 09, 31, 32, 33) go back in line. 47 and 48 are still unposted. Next ideas: Photo Mode slideshows and app screen-recording demos (needs app screenshots), plus real-face clips from Mike or his wife.

## Haystack mascot format (Dec 3, 2026, batch 06)
Mike liked the cartoon haystack mascot hook and picked two layouts: (1) hook, then the mascot shrinks into the bottom-right corner and stays over the stock footage; (5) fully animated, the mascot talks through the whole video, then the end card. Voice: kokoro `af_heart` at speed 1.1, natural pitch (pitched-up voices were rejected as "kiddy"). Hook: STOP / SINGLE? / ADVENTIST? / DON'T SCROLL, one huge word per beat with a thud and punch-in. Transitions must be smooth, with no hard cuts and no black edges. Mascot posts use the AI voice, so TikTok `isAiGenerated: true` (Mike agreed). Scripts: `haystack/mascot/`.

## Style mix (Mike, Dec 12, 2026)
Mike wants the 3 daily TikToks in a few different styles. Rotate so no two posts in a row share a style, and each new batch mixes them:
- **Stock** (original): Mixkit clips + captions (`"clip"` scenes), with or without the voiceover.
- **Cards**: designed text-card videos (`"card": "cream" | "navy" | "gold" | "sage"` scenes, optional `"label"` chip like TIER LIST / RED FLAG / STEP 1). Batch 07 = 60–66. No AI, `isAiGenerated: false`.
- **Carousel**: TikTok photo-mode posts (`"format": "carousel"`, rendered by `carousel.py` into `videos/batch-NN/<id>/slide-NN.png`, last slide = App Store end card). Then render `videos/batch-NN/<id>.mp4` with `tools/carousel_to_video.py` and post THAT video to TikTok (never the images: photo posts go out silent). Never to Facebook. Batch 07 = 67–73. Listicles, "save this", glossaries and prayer lists work well here.
- **AI people**: photoreal AI stills from `ai/images/p-*.jpg` (`"image": "p-..."` scenes, slow Ken Burns motion). Set `"ai": true` on the video and `isAiGenerated: true` on TikTok (Mike agreed to the label for AI people).
- **Animated**: 3D animated-movie-style stills of original characters from `ai/images/a-*.jpg` (`"image": "a-..."`), same AI label. Never name or imitate a studio's characters, logos or titles; original characters only.
- **Mascot** (batch 06 scripts in `mascot/`), occasionally.

AI images are made by `ai/generate.py` on free Hugging Face ZeroGPU Spaces (FLUX.1 Krea for people, Qwen-Image for animated) from `ai/prompts.json`. Only use images that already exist in `ai/images/`; when fewer than 15 unused images of a style remain, append new prompts to `ai/prompts.json` (same rules: modest clothes, no jewelry, alcohol, meat or kissing, young adults in Adventist settings, no text). Use each image in at most 2 videos.


## AI image supply (Dec 12, 2026)
Free Hugging Face quota is about 8 images/day. `.github/workflows/haystack-ai-images.yml` runs `ai/generate.py` daily (secret `HF_TOKEN`) and commits unchecked images. The daily run must look at every new image and delete any with jewelry (necklace, earrings, rings, watch), odd hands or text before using it; FLUX ignores "no jewelry" about half the time. Build an AI-image batch once about 15 clean unused images of a style exist.


## ElevenLabs voice (Dec 14, 2026, batch 11 on)
Mike connected ElevenLabs and vidIQ on Dec 14 and approved switching voiced videos to ElevenLabs (research: `growth/PLAYBOOK.md` "Dec 14 research"). Kokoro is the fallback only when the ElevenLabs connector isn't available in the session.
- Voice: `"voice": "eleven:nicole"` (Nicole, warm conversational American female, `54FMJGnzgRE67pxXGHg4`, model eleven_v4). Leading direction tags like `[softly]`, `[upbeat]`, `[laughs softly]` are allowed in `"say"` lines.
- Lines are generated through the ElevenLabs connector and cached in `vo-cache/` (repo root); `render.py` reads the cache and stops with the missing line if one isn't there. How: `tools/eleven_lines.py` (one call per video with `script` + `split`).
- Formats that broke out for Christian-dating creators (vidIQ outliers, Oct–Dec 2026), all voice-led: encouragement for singles who are waiting (116, 121), marriage-minded advice lists (117), comment-section matchmaking (118), hot takes (119), hyper-specific church humor (120). Aim for 17–22 s with the hook spoken in the first second.
- `isAiGenerated`: unchanged (false for regular voiceover videos, per Mike's Dec 3 decision; true for AI images and mascot).
- Batch 11 (116–121) is `"priority": true`; 3 of them replaced the Dec 15 regular TikTok slots (the bumped videos went back to the unposted pool).


## Animated-style images (Dec 14, 2026)
Why there were none until now: the nightly "Haystack AI images" workflow had an empty `HF_TOKEN` secret, so every request failed ("Illegal header value b'Bearer '") while the run still showed green. `generate.py` now fails the run when the token is missing or no image is made.
- 15 animated stills (`a-*`) were made on Dec 14 with ElevenLabs (gpt-image-2.5-sunburst, 9:16, ~95 credits each) and checked by eye; one stud earring was painted out. They are ready for "image" scenes.
- **Church look (Mike, Dec 14): churches must look Seventh-day Adventist, never Catholic.** Simple sanctuary: plain wooden pulpit, baptistry window with a river mural, one plain wooden cross, hymn number board, clear windows, a "SABBATH SCHOOL 9:30" sign is a good marker. No altar, candles, statues, crucifix, stained glass or altar cloth. Sabbath lunches: no candlesticks (reads as Jewish Shabbat). Never use the official SDA logo or other church trademarks (implies endorsement).
- If the free Hugging Face supply stays down, more images can be made with the ElevenLabs connector the same way (set aspect_ratio 9:16 on the node: creative_update_node, then creative_run_flow_nodes with generations_count 1).


## Southern countdown (Dec 16, 2026, batch 13): PINNED, don't move
Batch 13 (126-134) promotes "Haystack Opens at Southern" (Thursday, Jan 21, 2027, 8 PM ET). Every post was scheduled by hand to a fixed date; `state.json` marks them `"pinned": "southern-countdown"`. The daily task must not move, replace or reuse them, and must not post another Southern-dated video.
- TikTok (Buffer): 126 Dec 16 9:30 PM, 127 Dec 17 12:30 PM, 128 Dec 17 9:30 PM, 129 Dec 18 10:30 AM (these replaced 77, 117, 78, 79, which went back to the unposted pool), then 130 Jan 11 6 PM, 131 Jan 14 6 PM, 132 Jan 20 6 PM, 133 Jan 21 10 AM, 134 Jan 21 8:05 PM. The January ones sit outside the regular slots, so fill the regular slots those days as usual.
- Facebook (Post HQ `hayfb-*`): 126 Dec 16 8:30 PM, 128 Dec 17 8:30 PM, 130 Jan 11, 131 Jan 14, 132 Jan 20 (6 PM), 133 Jan 21 10 AM, 134 Jan 21 8:05 PM.
- If the launch date moves, these posts must be edited or deleted (they say "Jan 21, 8 PM" on screen and in the voice).


## Skit formats (Dec 17, 2026, batch 14)
Apify competitor research (Haystack project doc `claude/tiktok-competitor-research-2026-12-17.md`): Christian-dating comedy skits get ~10x the views of app-style posts (median 187K vs 18K); SDA insider jokes 61K; real POV dialogue with original audio, 15-60 s. Mike asked for these new styles first in the queue.
- **Chat skit** (`"style": "chat"`): a phone text thread. Video-level `"thread": [{"from": "me"|"them", "text"}]` and `"chat_name"`; each scene `"chat": k` shows the first k bubbles (k=0 = empty phone for the spoken hook), `"text"` = hook line above the phone. Each bubble is read in its sender's voice (scene `"voice"`). No AI images, so TikTok `isAiGenerated: false`.
- **Animated skit** (`"style": "skit"`, `"ai": true`): animated stills with character dialogue; each scene has `"speaker"` (gold name chip: HIM, ME, GRANDMA...) and its own `"voice"`. Captions go `"pos": "top"` (lower collides with the App Store tag).
- Voices: `eleven:nicole` (her / narrator), `eleven:will` (him, Will - Relaxed Optimist `bIHbv24MWmeRgasZH58o`), `eleven:nan` (grandma/mom, `jVMsZEw3hfmEAe9OUUtS`). One ElevenLabs take per character per video: `tools/eleven_lines.py script|split <batch> <video id> [url] eleven:<name>`.
- Rotation: skits are the lead style now. Each new batch: about half skits (chat + animated), the rest carousels/cards/voiced stock. Skit hooks are SDA insider humor (potluck, Sabbath School, Pathfinders, sundown, grandma), never app features; Haystack only on the end card and caption.

## Hook rule (Mike, Dec 17, 2026): hit hard in the first second, no robotic "POV" narrator
- Never open with a flat "P.O.V. ..." narration. Frame one must already carry the hook text, and the voice starts at 0 s.
- Chat skits: scene 0 is a full-screen hook card (`"card"`, `"label"`, `"size": 132`, `"hook": true`) with an emotional first-person line ("I sat next to ONE guy at church. My mom knew in 4 minutes."), then the phone.
- Animated skits: cold-open on the character's most confrontational line (`"hook": true`, `"speaker"`, plus a `"small"` context line in parentheses), e.g. GRANDMA: "So. Are you baptized?"
- `"sfx": true` on the video adds an impact hit at 0 s and a message pop on every chat bubble; image hook scenes get a punch-in zoom and no caption fade.

## HARD RULE: never say "conference" (Mike, Dec 21, 2026)
Nobody talks about "conferences" like that. Never use "conference" (or "conferences") in any Haystack script, voiceover, on-screen text, title or caption: no "one conference over", "what's your conference?", "three conferences in one tent". Say it the way people do: "the next town over", "a few churches over", "a few states away", "people from all over", "what church do you go to?". Before queueing a batch, grep it: `grep -ril conference haystack/batches/batch-NN.json` must print nothing. Pulled from the queue on Dec 21 for this: 66, 84, 100, 137 (Buffer posts moved to drafts).

## Content rules: camp meeting and Sabbath (Mike, Dec 21, 2026)
- Camp meeting is about the speakers. People rally around big-name Adventist speakers, so the angle is the crowd they draw (new faces, people from all over in one tent, "who's speaking?"). No "everyone is your cousin" jokes about camp meeting.
- Sabbath (including Sabbath afternoon and Sabbath lunch) is never framed as a date. Date night is Saturday night after sundown.
