// node shoot.js <seconds> <outdir> [still times...]
const puppeteer = require('puppeteer-core'); const fs = require('fs'); const http = require('http'); const path = require('path');
const srv = http.createServer((req, res) => { const f = path.join(__dirname, decodeURIComponent(req.url.split('?')[0])); fs.readFile(f, (e, d) => { if (e) { res.writeHead(404); res.end(); return; } res.writeHead(200, { 'Content-Type': f.endsWith('.js') ? 'text/javascript' : f.endsWith('.html') ? 'text/html' : 'application/octet-stream' }); res.end(d); }); }).listen(8765);
(async () => {
  const T = parseFloat(process.argv[2]), out = process.argv[3], stills = process.argv.slice(4).map(Number);
  fs.mkdirSync(out, { recursive: true });
  const b = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'], defaultViewport: { width: 1080, height: 1920 } });
  const p = await b.newPage(); p.on('console', (m) => console.log('page:', m.text())); p.on('pageerror', (e) => console.log('ERR', e.message));
  if (process.env.CAMYAW) await p.evaluateOnNewDocument((y) => { window.CAMYAW = +y; }, process.env.CAMYAW);
  await p.goto('http://localhost:8765/scene.html'); await p.waitForFunction('window.READY', { timeout: 60000 });
  const times = stills.length ? stills : Array.from({ length: Math.round(T * 30) }, (_, i) => i / 30);
  const meta = [];
  for (let i = 0; i < times.length; i++) {
    const r = await p.evaluate((t, T) => FRAME(t, T), times[i], T);
    fs.writeFileSync(`${out}/${String(i).padStart(4, '0')}.jpg`, Buffer.from(r.img.split(',')[1], 'base64'));
    fs.writeFileSync(`${out}/m${String(i).padStart(4, '0')}.png`, Buffer.from(r.mask.split(',')[1], 'base64'));
    meta.push(r.pts);
  }
  fs.writeFileSync(`${out}/meta.json`, JSON.stringify(meta));
  await b.close(); srv.close();
})();
