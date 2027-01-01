# Whiteboard + clone videos (Haystack, Mike, Dec 31, 2026)
Mike shared a @lacedmedia tier list that ranks both formats S tier: "Try clone videos and whiteboard style videos as well, but for haystack."

**Whiteboard** (free): one idea drawn on a board while the voice explains it, then the real app doing that thing.
- `bash haystack/lists/setup.sh <haystack-app clone>`, `source /tmp/hslists/env`, `python3 screens.py /tmp/c | tail -1 > /tmp/c/any.json` (real Filters page), `python3 board.py OUT.mp4` (about 5 min; `--stills` for a frame sheet).
- 01-three-circles: keeps the Sabbath / wants marriage / lives near you. Stretch the distance circle, not your standards.

**Clone**: the same person twice, side by side, two shirts, BAD ADVICE and GOOD ADVICE labels above their heads, 8 s, then the app.
- Still 5 credits (Muse Image 2) + 8 s H3 Move 720p, Non Turbo, two takes, 120 credits: both from Suno's Visuals credits. Ask Mike before spending more.
- The workspace can't download from Suno. Mike saves the take from its suno.com link and attaches it.
- 01-friday-night takes: https://suno.com/visual/ast_01a2cc54-79ce-7316-a476-e9181a116d2f and https://suno.com/visual/ast_01a2cc54-79c5-7e64-baaa-713feaf74b59

## Rules from Mike (Dec 31, 2026)
- **Make video in Google Flow, not Suno.** It is signed in (mikelamar@gmail.com, Plus plan) in the Claude app's built-in browser. Credits are monthly now (136 left on Dec 31, reset Jan 31). Stills 0, Omni 1.2 Flash 720p 8 s = 24, Veo 3.1 Lite 8 s = 10. Mike has to press Save in the Mac Save window after a download.
- Say "the Sabbath" ("That's the Sabbath"), never "that is Sabbath" or "keep Sabbath".
- A clone video must never look like it recommends the bad advice: make it a real argument, label both sides, put a red X on the bad line, end on the right answer. Friday night is during the Sabbath; Saturday night after sundown is fine.
- 01-three-circles ends with "Is distance really a dealbreaker when it's your forever?"

## Jan 1, 2027
- clone-02-filters (Haystack vs Tinder/Bumble/Hinge, names as plain text, no logos) and clone-03-overload-january. Each: one Flow still (0 credits) + one Omni 1.2 Flash 8 s clip (24 credits). Not posted until Mike approves.
- Hinge and Bumble DO filter by religion, so only claim the Sabbath filter. Keep each script to about 22 words: the clip skipped "Adventist" in clone-02.
- SPEC `labels`, `brand: "overload"` set the look; run clone.py from this folder.

## Two-sided format, duo.py (Mike, Jan 1, 2027)
- Line down the middle. Only the talker is in color, the other side is grayscale.
- Statement, pause, cut, statement: each line stands alone. Not a back-and-forth argument.
- After each right-side statement, cut to the real app doing that exact thing (`duo_screens.py` films Haystack, `tools/appscreens` has Overload).
- Never imply Sunday keepers call Sunday the Sabbath (no "Isn't that Sunday?" line).
- Show him a free rough cut before spending Flow credits.
- Smooth, never jumpy: color fades between sides, head turns are morphed, and the app grows out of the phone in the right person's hand and stays beside them (no full-screen cutaways until the ending).
- Avoid words a voice can misread ("buffet" came out like Jimmy Buffett).
- Running punchlines (Mike): Haystack "We have a filter for that." Overload "I don't even have to think about it. I just click what I want, and how long I have." The app rises while the line is said and the tap lands on the words (`pre`, `steps` in the spec).
- `tools/appscreens/pick.js` films picking muscles and time in Overload.

## Finished two-sided videos (`duo_final.py`)
- `python3 duo_final.py final-overload-january.json OUT.mp4 [--stills]` cuts real Flow clips with the actors' own voices. Output: `videos/overload-wrong-right-january.mp4`.
- Three Veo 3.1 Lite clips (10 credits each), all from the same still, one speaker per clip. Flow goes back to the 24-credit model on every new edit page: check the price before pressing the button.
- Hook: big text from the first frame, the second half slams in at 1 second, no labels or line until the hook is over.
- `say` fixes caption wording, `pre` adds a first word Whisper missed, `app_at` is the clip second when the phone starts to grow, `hold` is the quiet footage of him looking at his phone.
- Keep true peak below -1 dB (`alimiter ... level=disabled`; its default setting turns the sound back up to 0).
- `brand: "haystack"` uses Haystack's phone, pills and logo card. Spec: `final-haystack-tinder.json`, video `videos/haystack-tinder-clone.mp4` (TINDER as plain text, never a logo).
- `other` / `hold_other`: quiet footage for the listener when she mouths along in the speaker's clip. `|` in `say` starts a new caption, `skip` drops a gasp heard as a word.
- **Always run `--cuts` and look at every cut up close.** Blending two very different poses smears the face for 2 or 3 frames; the editor now makes a clean cut when a face can't blend.
- Prompts for excited voices that worked: one emotion per line ("squealing with joy, hand on her heart"), "never flat", a one second pause between lines, one 8 s clip with at most 22 words.
