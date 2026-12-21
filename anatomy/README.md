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
