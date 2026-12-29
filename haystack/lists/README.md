# Haystack list videos ("7 finds, 1 Sabbath", "4 Sabbath dates")

Numbered list, last item is the payoff, then a real hand using the real app, a question, 1.2 s logo card. 18-23 s.

0. Setup (about a minute): attach and clone `mikelamar-beep/haystack-app`, then `bash haystack/lists/setup.sh <that clone>` and `source /tmp/hslists/env`. `bash haystack/lists/grab.sh <ids>` downloads clips and makes contact strips in `$HS_STOCK/strips`.
1. Pick a script from `scripts-2026-12-28.json` (reserves: skip-the-nap-3, catch-feelings-5, potluck-flags-4, states-away-3) or write one to `BRIEF.md`.
2. Copy a spec (`01-*.json`), change the lines, clips and app scene.
3. `python3 list.py SPEC.json OUT.mp4` (`--stills` for frames only).
4. Look at the whole video as a frame grid, then `python3 tools/tiktok_qa.py OUT.mp4`.

- Footage: real clips from mixkit.co (free licence), saved as `<id>.mp4`. The phone hand is real footage with the real app filmed by `app.py`; example profiles only.
- Check every clip for rings, earrings, bracelets, crosses, wine, coffee, meat. Trim or swap.
- The hook must deliver what it promises. The payoff has to be a real surprise, not "you won't believe".
- Never spend paid credits to make one of these.
- Voice is AI: set isAiGenerated true. Always check the audio track.
- App scenes: `sheet` (suggest a date), `diet` (profile scroll), `answer` (Opening Move). Phone clips: 9181 (finger taps at 5.7 s), 36803 (taps at 2.5 and 10.5 s), 36802 (no tap, for scrolling).
- The live app writes "sabbath" in lowercase when someone suggests a date with that word. Until `src/app/chat/[matchId].tsx` is fixed, pick a date idea without "Sabbath" in the `sheet` scene.
