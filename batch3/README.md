# Overload batch 3: value-first rework (Dec 2026)

Batches 1–2 averaged 2–4 s watch time on 13–18 s videos and stalled at ~100–250 views. Batch 3 changes the format:

- A gym tip carries each video; Overload appears only as the tool (3 of 10 end on an app screen; the rest get a small wordmark).
- A bold two-line hook is on screen from frame one, with quick 1 s cuts under it.
- ~8 s total, no end card, loops cleanly. Text only (no AI voice) to test against the voiceover posts.
- Captions ask a question to drive comments; no "Search on the App Store" on tip videos.

`batch3.json` holds the beats and captions; `render.py` builds `videos/` (reuses batch 2's helpers; needs Mixkit clips in $CLIPS and batch-1 music tracks in $AUDIO).
