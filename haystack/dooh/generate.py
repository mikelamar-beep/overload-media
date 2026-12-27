import json, os, sys
from pathlib import Path
from gradio_client import Client
from PIL import Image
H = Path(__file__).resolve().parent
c = Client('mcp-tools/FLUX.1-Krea-dev', token=os.environ['HF_TOKEN'], verbose=False)
(H / 'photos').mkdir(exist_ok=True)
made = 0
for p in json.loads((H / 'prompts.json').read_text()):
    out = H / 'photos' / f"{p['id']}.jpg"
    if out.exists(): continue
    try:
        r = c.predict(p['prompt'], p.get('seed', 1), False, 1344, 768, 4.0, 28, api_name='/infer')
        Image.open(r[0] if isinstance(r[0], str) else r[0]['path']).convert('RGB').save(out, quality=96)
        made += 1; print('made', p['id'], flush=True)
    except Exception as e:
        print(p['id'], str(e)[:300], flush=True)
        if 'quota' in str(e).lower(): break
print(made, 'made')
