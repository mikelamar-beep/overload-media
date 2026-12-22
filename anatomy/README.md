# Muscle-map videos (Dec 21, 2026)

Modeled on GannicusFit's 3D "HAMMER CURLS" post (93K likes, 60K saves): a figure with the worked muscles
glowing, the exercise name on top, one big word at a time, labels that pop in as the voice names each muscle.

Two styles, same voice, captions and end card:

- **Body map** (`render_map.py`): Overload's own Anatomy Heat figure (paths from overload-app
  `src/engine/bodyAnatomy.ts`, copied into `body.json`). Muscles and positions live in `make_config.py`
  (writes `videos.json`). Path indices: `python3 anatomy/shapes.py` prints every muscle's bounding box.
- **3D model** (`3d/`, `compose3d.py`): three.js render of the Mixamo Y Bot (Mixamo characters are free for
  commercial use) doing hammer curls. `cd anatomy/3d && npm i three puppeteer-core && node shoot.js 11.7 /tmp/frames3d`
  writes frames plus a glow mask per frame; `python3 anatomy/compose3d.py /tmp/frames3d map3d-hammer-curl`.
  Glow is chosen in the bind pose by angle around each arm bone (forearm thumb side = brachioradialis,
  upper-arm front = biceps/brachialis region).

Voice: ElevenLabs Montana (eleven_v4), `vo/<name>.mp3`, word timings in `vo/words.json` (faster-whisper),
sped up 1.08×. Music: audio of `batch1/*.mp4` under the voice. Post with `isAiGenerated: true`.

## Claims and sources (zero-mistakes rule)
- Hammer curl: neutral grip shifts work toward brachialis and brachioradialis (ExRx: target brachioradialis;
  synergists brachialis, biceps). Brachialis sits under the biceps, so the figure lights that region amber.
- Lateral raise: lateral (side) deltoid is the target (ExRx). Raise to about shoulder height.
- Romanian deadlift: hamstrings and glutes; spinal erectors hold the back steady (ExRx). Hinge cues are standard.
- Incline press: Rodríguez-Ridao et al. 2020 (IJERPH 17:7339): a 30° bench gave the most upper-chest
  (clavicular pec) activity; steeper angles shifted work to the front delts. Front delts and triceps assist.
- End card is the app's recovery map after that exercise. The app groups all three deltoid heads as
  "shoulders", so the lateral-raise end card lights the rear view's shoulders too (that is what the app shows).

## New AI muscle video: the recipe (Dec 22, 2026; Mike: these are the top priority)
Cost about 1,150 ElevenLabs credits per video. Check `account_get_usage` first (credits reset on the 5th).
1. **Still** (ElevenLabs `creative_edit_image`, gpt-image-2.5-sunburst, `model_parameters {"aspect_ratio": "9:16"}`,
   flow `lWtCDAbqojCxOXj48fa4`): edit an existing approved shorts still so the style matches, e.g. connect_from the
   lateral shorts still node `wEYO23xn07GtZHqmc3Sd` and describe the new start pose + equipment + which muscle glows orange.
   The mannequin ALWAYS wears plain black compression shorts. Check the still at full size: right equipment and grip,
   solid dumbbells, glow on the right muscle, nothing anatomically odd.
2. **Rep** (Veo 3.1 Lite, `creative_duplicate_flow_nodes` of `rvwHMyzPB6OeRwT2drL6` with copy_incoming_edges false, then
   wire the still to BOTH start_frame and end_frame, update the prompt; params duration_secs 4, 9:16, 720p,
   generate_audio false, negative prompt without "clothing"). Prompt: locked-off camera, exactly ONE slow rep, full range,
   ending in exactly the start pose, the shorts stay on, the glow stays on (don't ask it to get brighter).
   QA a frame grid of the whole rep: correct movement, full range of motion, solid equipment. Two failed takes = drop it.
   Hip hinges (RDL) and squats failed in Veo; prefer arm, shoulder, chest and back movements done standing or on a bench.
3. **Voice**: script like vo/*.txt in make_config (about 25-30 words: what it hits + one cue + "Overload shows every
   muscle you hit."), ElevenLabs Montana `Jyn1nkIE3PRt6dLoOGyf` eleven_v4 -> `anatomy/vo/<name>.mp3`; word timings with
   faster-whisper base.en into `vo/words.json` (decode with ffmpeg to 16k float first). Every claim cited (ExRx or a study)
   in the config `sources`.
4. **Config**: add a dict to `make_config.py` V (id `map-<name>`, vo, title, side, crop/crop_end like the others, word_y,
   music, primary/secondary/labels/paths may be [] for AI-only use, hl words to color orange, end_worked from:
   abs adductors back biceps calves chest forearms glutes hamstrings lowerback quads shoulders traps triceps), run it.
5. **Compose**: `python3 anatomy/compose_ai.py anatomy/ai/<name>-rep.mp4 map-<name> ai-<name>` (ZOOM=0 if the arms
   reach the frame edge). Check audio (mean above -30 dB) and a frame grid, then queue it per growth/PLAYBOOK.md with
   isAiGenerated true.

## Free version when ElevenLabs credits run out (Dec 22, 2026)
Mike doesn't want to buy credits. Free fallback that still looks like the winning format:
- **Reuse an approved rep loop** (`anatomy/ai/*-rep-shorts.mp4`: hammer, lateral, incline) with a NEW script on the
  same exercise (mistakes, cues, myth, sets/reps), so the visuals stay the AI mannequin. Space repeats of the same
  exercise at least 5 days apart.
- **Free voice: Kokoro TTS** (open source, runs here in about 8 s): `pip install --break-system-packages kokoro-onnx soundfile`;
  model files from https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/ (kokoro-v1.0.onnx,
  voices-v1.0.bin); `Kokoro(onnx, voices).create(text, voice="am_michael", speed=1.0, lang="en-us")` -> wav -> mp3 at
  `vo/<name>.mp3`; word timings with faster-whisper (word_timestamps=True) into `vo/words.json`; add a config with
  `V.append({**<existing exercise config>, 'id': 'map-<name>', 'vo': '<name>', 'hl': [...]})` in make_config.py, run it,
  then `compose_ai.py <rep-shorts.mp4> map-<name> ai-<name>`. Sample: `videos/ai-lateral-tips.mp4`.
- New exercises still need ElevenLabs (still + Veo), so make those after the 5th when credits reset.
