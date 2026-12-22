#!/usr/bin/env python3
"""Print how much of each free plan is used, for the Usage boxes in Project HQ. Read-only.

Covers the tools whose keys only live in this repo's secrets: Hugging Face ZeroGPU and bundle.social.
Output is one line, "USAGE <json>", with numbers and dates only (this repo and its logs are public).
"""
import json, os
from datetime import datetime, timezone
import requests

now = datetime.now(timezone.utc)
out = {"at": now.isoformat(timespec="seconds")}

try:
    from huggingface_hub import get_zero_gpu_quota
    q = get_zero_gpu_quota(token=os.environ["HF_TOKEN"])
    out["huggingface"] = {"limit_sec": q.base, "remaining_sec": q.remaining,
                          "resets_at": q.resets_at.isoformat() if q.resets_at else None}
except Exception as e:
    out["huggingface"] = {"error": type(e).__name__}

try:
    team = json.load(open("poster/config.json"))["channels"]["overload-reddit"]["bundle_team"]
    n, off = 0, 0
    while True:
        r = requests.get("https://api.bundle.social/api/v1/post", timeout=60,
                         headers={"x-api-key": os.environ["BUNDLE_SOCIAL_API_KEY"]},
                         params={"teamId": team, "limit": 50, "offset": off})
        r.raise_for_status()
        items = r.json().get("items", [])
        for p in items:
            d = p.get("postedDate") or p.get("postDate") or p.get("createdAt") or ""
            if d[:7] == now.strftime("%Y-%m") and p.get("status") in ("POSTED", "SCHEDULED", "PROCESSING"):
                n += 1
        off += 50
        if len(items) < 50:
            break
    out["bundle_social"] = {"posts_this_month": n}
except Exception as e:
    out["bundle_social"] = {"error": f"{type(e).__name__} {getattr(getattr(e, 'response', None), 'status_code', '')}".strip()}

print("USAGE " + json.dumps(out))
