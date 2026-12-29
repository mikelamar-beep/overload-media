#!/usr/bin/env bash
# One-time setup for a fresh session: packages, voice model, demo build of the real app.
#   bash haystack/lists/setup.sh /path/to/haystack-app        then: source /tmp/hslists/env
# The demo build uses invented members (haystack/ugc/fb.js). Never commit it to haystack-app.
set -euo pipefail
KIT="$(cd "$(dirname "$0")" && pwd)"; APP="${1:?path to a haystack-app clone}"; W=/tmp/hslists; mkdir -p $W/stock $W/k
pip install --break-system-packages -q kokoro-onnx soundfile faster-whisper opencv-python-headless pillow playwright
for f in kokoro-v1.0.onnx voices-v1.0.bin; do [ -s $W/k/$f ] || curl -fsSL -o $W/k/$f https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f; done
if [ ! -f $W/demo/dist-web/index.html ]; then
  rm -rf $W/demo; cp -R "$APP" $W/demo; cd $W/demo; npm ci --no-audit --no-fund --silent
  mkdir -p demo; cp "$KIT/../ugc/fb.js" demo/; cp "$KIT/../ugc/metro.config.demo.js" metro.config.js
  mv public .site-public; cp -R web public
  CI=1 EXPO_OFFLINE=1 npx expo export --platform web --output-dir dist-web
fi
bash "$KIT/grab.sh" 9181 36802 36803   # the green-screen phone clips
[ -s $W/m657.mp3 ] || curl -fsSL -o $W/m657.mp3 https://assets.mixkit.co/music/657/657.mp3   # music bed
echo "export HS_STOCK=$W/stock KOKORO=$W/k HS_DIST=$W/demo/dist-web" > $W/env; cat $W/env
