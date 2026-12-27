import json, io, requests
from pathlib import Path
from PIL import Image, ImageDraw
H = Path(__file__).resolve().parent; (H/'stock').mkdir(exist_ok=True)
S = requests.Session(); S.headers['User-Agent'] = 'HaystackBillboards/1.0 (thehaystackapp@gmail.com)'
job = json.loads((H/'stock.json').read_text()); found = {}
for n, q in enumerate(job.get('search', [])):
    try:
        r = S.get('https://api.openverse.org/v1/images/', params={'q': q['q'], 'license': 'cc0,pdm', 'source': q.get('source', 'stocksnap'), 'page_size': 12}, timeout=40).json()
    except Exception as e: print(q, e); continue
    res = r.get('results', []); print(q, len(res), r.get('detail', ''))
    sheet = Image.new('RGB', (1600, 840))
    for i, x in enumerate(res[:12]):
        found[f'{n}-{i}'] = {k: x.get(k) for k in ('title', 'url', 'license', 'width', 'height', 'foreign_landing_url', 'source')}
        try:
            im = Image.open(io.BytesIO(S.get(x['thumbnail'] or x['url'], timeout=40).content)).convert('RGB'); im.thumbnail((396, 276)); sheet.paste(im, (i % 4 * 400, i // 4 * 280))
            ImageDraw.Draw(sheet).text((i % 4 * 400 + 6, i // 4 * 280 + 4), f'{n}-{i} {x.get("width")}', fill=(255, 0, 0))
        except Exception as e: print(i, e)
    sheet.save(H/'stock'/f's{n}.jpg', quality=80)
if found: (H/'stock'/'found.json').write_text(json.dumps(found, indent=1))
for name, url in job.get('get', {}).items():
    im = Image.open(io.BytesIO(S.get(url, timeout=90).content)).convert('RGB'); im.thumbnail((2880, 2880)); im.save(H/'photos'/f'{name}.jpg', quality=93); print(name, im.size)
