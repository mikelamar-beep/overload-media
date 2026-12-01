# Overload voiceover videos

Voice: Kokoro TTS (Apache-2.0, commercial use OK), voice `am_michael`, speed 1.0, no pitch change, ~0.5 s pauses between short lines.
Visuals: batch-1 stock hook (first 2.9 s), real app screens from `batch2/screens`, batch-2 end card. Music: the source video's Mixkit track, ducked under the voice.
Render: `VOICE=am_michael GAP=0.4 SUFFIX=-michael python3 vo/render_vo.py vo2-beat-last-week vo2-back-day-hour vo2-still-sore` (needs kokoro-onnx + model files in /home/claude/tts).
Posts must be labeled AI-generated (synthetic voice).
