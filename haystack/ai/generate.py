#!/usr/bin/env python3
"""Make Haystack's AI image library on free Hugging Face ZeroGPU Spaces.

Reads ai/prompts.json  [{"id": "p01-potluck-laugh", "style": "people"|"animated", "prompt": "..."}]
and writes ai/images/<id>.jpg (1080x1920) for every prompt that has no image yet, until the daily
free GPU quota runs out. Needs env HF_TOKEN (a free Hugging Face read token). Run by the
"Haystack AI images" GitHub Action; safe to re-run.
"""
import json, os, sys, time
from pathlib import Path
from gradio_client import Client
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE / 'images'
MAX = int(os.environ.get('MAX_IMAGES', '30'))
PEOPLE = ("Candid vertical smartphone photo, photorealistic, natural skin texture, warm natural light. "
          "Modest high-neck crew-neck or collared tops, completely bare neck, bare earlobes, bare fingers and wrists, "
          "no necklace, no chain, no pendant, no earrings, no rings, no bracelet, no watch, no makeup glam, no alcohol, no meat, no text. "
          + "Any church interior must look like a simple Seventh-day Adventist church, never Catholic or liturgical: plain wooden pulpit, baptistry window with a painted river mural, one plain wooden cross, hymn number board, clear windows; no altar, candles, statues, crucifix, stained glass, vestments or altar cloth. ")
ANIMATED = ("3D animated feature film style, soft rounded stylized characters with big expressive eyes, "
            "warm cinematic lighting, rich color, original characters, modest clothing, no jewelry, no text, no logos. "
            + "Any church interior must look like a simple Seventh-day Adventist church, never Catholic or liturgical: plain wooden pulpit, baptistry window with a painted river mural, one plain wooden cross, hymn number board, clear windows; no altar, candles, statues, crucifix, stained glass, vestments or altar cloth. ")
NEG = "text, letters, watermark, logo, jewelry, earrings, necklace, alcohol, wine, beer, meat, kissing, blurry, deformed hands"

def main():
    prompts = json.loads((HERE / 'prompts.json').read_text())
    todo = [p for p in prompts if not (OUT / f"{p['id']}.jpg").exists()]
    print(f"{len(todo)} prompts without images; making up to {MAX}")
    tok = os.environ.get('HF_TOKEN')
    if not tok:
        # Dec 14, 2026: the HF_TOKEN repo secret was empty, so every request failed with
        # "Illegal header value b'Bearer '" while the workflow still showed success. Fail loudly instead.
        sys.exit("HF_TOKEN is empty: add a Hugging Face read token as the repo secret HF_TOKEN")
    clients, made = {}, 0
    for p in todo[:MAX]:
        try:
            if p['style'] == 'people':
                c = clients.get('k') or clients.setdefault('k', Client('mcp-tools/FLUX.1-Krea-dev', token=tok, verbose=False))
                r = c.predict(PEOPLE + p['prompt'], 0, True, 768, 1344, 4.5, 22, api_name='/infer')
            else:
                c = clients.get('q') or clients.setdefault('q', Client('mcp-tools/Qwen-Image', token=tok, verbose=False))
                r = c.predict(ANIMATED + p['prompt'], 0, True, '9:16', NEG, 4.0, 16, api_name='/generate_image')
        except Exception as e:
            msg = str(e)
            print(f"{p['id']}: {msg[:200]}")
            if 'quota' in msg.lower() or 'limit' in msg.lower():
                break
            continue
        src = r[0] if isinstance(r[0], str) else r[0].get('path')
        im = Image.open(src).convert('RGB')
        s = max(1080 / im.width, 1920 / im.height)
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        l, t = (im.width - 1080) // 2, (im.height - 1920) // 2
        im.crop((l, t, l + 1080, t + 1920)).save(OUT / f"{p['id']}.jpg", quality=90)
        made += 1
        print(f"made {p['id']}")
        time.sleep(2)
    print(f"done: {made} new images, {len(todo) - made} still waiting")
    if todo and not made:
        sys.exit("no images were made this run (see the errors above)")

if __name__ == '__main__':
    sys.exit(main())
