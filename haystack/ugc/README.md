# Presenter + real app videos (Haystack TikTok)

Mike, Dec 26, 2026: "The TikTok videos need to be remade with nano banana veo and Omni using real looking people using the app. And showing the app functionality. Similar to this" (a PepLog-style ad: presenter holds the phone up, app goes full screen, back to the presenter, logo card).

**Shape (11-16 s):** hook with the phone held up and the real app on its screen → the app full screen doing what she says → back to the presenter → 1.1 s logo card. Captions are dark boxes with the spoken word in gold.

**1. Clips: Google Flow, free (needs Mike's Chrome, signed in; project `374f67d1-d23a-4874-acba-b9f7b5201891`)**
- Stills: Nano Banana 3, 9:16, x1 = 0 credits. Clip A still = presenter holding a phone whose screen is flat pure green (#00FF00), fingers off the screen. Clip B still = "Exactly the same person", new place, no phone, made with the first still as the reference.
- Video: Omni 1.2 Flash, Frames mode with the still as the start frame, 720p, 8 s, x1 = 24 credits. 50 free credits a day, no rollover, so 2 clips = 1 video a day. Never buy credits. Flow also has a separate daily cap: on Dec 26 a third clip failed with "You've reached your usage limit" even after the credits refreshed.
- Same voice in both clips: type `@` → Voices. Woman 1 = Callirrhoe. Man 1 = Achird.
- Prompt: speaks from the first frame, "says exactly: ...", one continuous shot, no zoom, no music, no text, no jewelry; for clip A "holds the phone completely still, the green screen never changes".
- About 18-21 words per 8 s clip.
- A Claude chat can't pull the finished clips out of Flow by itself: Mike downloads them and attaches them, or links the Mac folder.

**2. App footage: the real app, made-up members, no live data**
- In a private copy of `haystack-app`: `npm ci`, put `fb.js` in `demo/`, `metro.config.demo.js` as `metro.config.js`, then build like `scripts/build-web.sh` with `EXPO_OFFLINE=1 npx expo export --platform web --output-dir dist-web`. Never commit that to haystack-app.
- `HS_DIST=<that>/dist-web`. `rec.py` films it frame by frame; `build.py` runs it for you.
- `fb.js` replaces Firebase with a few invented profiles. Photos `him.jpg` and `her.jpg` are AI-made.
- Scenes so far: `filters` (Sabbath and diet dealbreakers, then a profile's church, diet and timeline) and `chat` (Opening Move, typed answer, Suggest a date). Never show a made-up member count.

**3. Edit:** `python3 haystack/ugc/build.py haystack/ugc/01-before-date-one.json A.mp4 B.mp4 out.mp4`, then `tools/tiktok_qa.py`, then look at the frames and check the HEARD line against the script.

Post with `isAiGenerated: true` and `isBrandOrganic: true`. The presenter explains the app; never write them as a member, a couple or a testimonial.
