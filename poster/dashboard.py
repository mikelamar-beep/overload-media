#!/usr/bin/env python3
"""Build poster/dashboard.html: the Post HQ dashboard (a single page with its data embedded).
Artifact pages can't fetch other hosts, so the daily tasks re-run this and republish the artifact.
  python3 poster/dashboard.py   -> poster/dashboard.html
"""
import base64, datetime as dt, io, json
from pathlib import Path
from zoneinfo import ZoneInfo
from PIL import Image

HERE = Path(__file__).resolve().parent; ROOT = HERE.parent
TZ = ZoneInfo("America/New_York")
cfg = json.loads((HERE / "config.json").read_text())
q = json.loads((HERE / "queue.json").read_text())["posts"]
st = json.loads((HERE / "state.json").read_text()) if (HERE / "state.json").exists() else {}
hist = json.loads((HERE / "history.json").read_text()) if (HERE / "history.json").exists() else []

now = dt.datetime.now(TZ)
posts = []
for p in sorted(q, key=lambda p: p["due"]):
    s = st.get(p["id"], {})
    e = {k: p.get(k) for k in ("id", "channel", "due", "kind", "caption", "angle", "hook", "source")}
    e["n"] = len(p["media"]); e.update({k: s.get(k) for k in ("status", "error", "metrics", "dry_run")})
    e["status"] = e["status"] or "scheduled"
    posts.append(e)

# small thumbnails (first slide or video frame is skipped) for the next 16 upcoming photo posts
thumbs = {}
for p in [x for x in q if x["kind"] == "photos" and x["due"] >= now.isoformat()][:16]:
    f = ROOT / p["media"][0]
    if f.exists():
        im = Image.open(f).convert("RGB"); im.thumbnail((120, 214))
        b = io.BytesIO(); im.save(b, "JPEG", quality=70)
        thumbs[p["id"]] = "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()

# results: engine metrics once live, Buffer-era history before that
results = [dict(h, src="buffer") for h in hist]
for p in posts:
    if p.get("metrics") and not p.get("dry_run"):
        d = dt.datetime.fromisoformat(p["due"]).astimezone(TZ)
        results.append({"app": cfg["channels"][p["channel"]]["app"], "date": d.strftime("%Y-%m-%d"), "time": d.strftime("%-I:%M %p"),
                        "format": "Carousel" if p["kind"] == "photos" else "Video", "angle": p.get("angle") or "",
                        "hook": (p.get("hook") or p["caption"])[:120], "watch": 0, **p["metrics"], "src": "posthq"})

data = {"built": now.strftime("%b %-d, %-I:%M %p ET"), "today": now.date().isoformat(), "nowISO": now.isoformat(),
        "channels": {k: {kk: v.get(kk) for kk in ("platform", "handle", "page_name", "app", "enabled", "dry_run", "daily_cap", "blackout", "slots", "mirror_to", "kinds", "handled_by")}
                     for k, v in cfg["channels"].items()},
        "paused": cfg.get("paused"), "posts": posts, "thumbs": thumbs, "results": results}

html = (HERE / "dashboard.tpl.html").read_text().replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
(HERE / "dashboard.html").write_text(html)
print("wrote poster/dashboard.html", len(html) // 1024, "KB,", len(posts), "posts,", len(results), "results")
