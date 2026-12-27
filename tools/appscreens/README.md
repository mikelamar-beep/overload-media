# Real app screens per exercise (Dec 26, 2026)
Mike: app screens in videos must sit on a whole phone, show several screens, and match the exercise in the video.
`<lift>/{plan,set,rest,progress,recovery}.png` come from the real app with demo history. `python3 tools/appscreens/frame.py` puts each one in the phone (`<lift>/phone-*.png`).
To add a lift or refresh after an app change (never commit these edits to overload-app):
1. In a clone of overload-app: `npm ci`; in src/lib/purchases.tsx start `isPro` as true; add a metro.config.js that resolves @expo/ui, expo-widgets and react-native-healthkit to stub.js; `EXPO_OFFLINE=1 CI=1 npx expo export --clear --platform web --output-dir /tmp/web`.
2. Copy capture.js and stub.js to /tmp/appcap, `npm i puppeteer-core`, add the lift to `P`, `RT` and `TODAY` (keys are in src/engine), `node capture.js <lift>`, copy out/<lift> here. It blocks all network, so no analytics are sent.
3. Look at every screen: right exercise, right muscles on the map, sensible numbers.
