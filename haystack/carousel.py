#!/usr/bin/env python3
"""Haystack TikTok photo-carousel renderer (Dec 12, 2026).

A batch video with "format": "carousel" becomes 1080x1920 PNG slides instead of an MP4:
  {"id": "60-green-flags", "format": "carousel", "card": "cream",
   "slides": [{"text": "5 green flags in an Adventist date", "label": "SAVE THIS"},
              {"text": "...", "small": "...", "label": "1", "card": "navy"}],
   "end": {"line": "optional line on the final App Store slide"}, "tiktok": "...", "facebook": "..."}

  python3 carousel.py batches/batch-NN.json [--only 60] [--out videos/batch-NN]
Writes <out>/<id>/slide-01.png ... and a final App Store end-card slide. Post to TikTok as images
(photo mode, up to 10 per post).
"""
import argparse, json
from pathlib import Path
from render import card_png, end_card
from PIL import Image


def jpg(p):
    """TikTok's photo API (Post HQ) accepts JPEG/WebP only, so every slide also gets a .jpg twin."""
    Image.open(p).convert('RGB').save(Path(p).with_suffix('.jpg'), quality=92)


def render_carousel(v, out_dir):
    d = Path(out_dir) / v['id']
    d.mkdir(parents=True, exist_ok=True)
    slides = v['slides'][:9]
    paths = []
    for i, sl in enumerate(slides, 1):
        p = d / f'slide-{i:02d}.png'
        card_png({'card': v.get('card', 'cream'), 'pill': False, **sl}, p)
        jpg(p); paths.append(p)
    p = d / f'slide-{len(slides) + 1:02d}.png'
    end_card(p, (v.get('end') or {}).get('line'))
    jpg(p); paths.append(p)
    return paths


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('batch'); ap.add_argument('--only'); ap.add_argument('--out', default='/tmp/hs-out')
    a = ap.parse_args()
    for v in json.loads(Path(a.batch).read_text())['videos']:
        if v.get('format') != 'carousel' or (a.only and not v['id'].startswith(a.only)):
            continue
        print(v['id'], len(render_carousel(v, a.out)), 'slides')


if __name__ == '__main__':
    main()
