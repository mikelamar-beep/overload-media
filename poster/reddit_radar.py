#!/usr/bin/env python3
"""Post HQ Reddit radar: find fresh Reddit conversations where each app genuinely helps.

Reddit closed self-service API keys (Nov 2025) and logged-out .json (May 2026), so search runs through the Apify
actor automation-lab/reddit-scraper (pay per post, about $1.15 per 1,000; each app run is capped by
max_usd_per_app_run in reddit/topics.json). Runs daily in .github/workflows/reddit-radar.yml.

  APIFY_TOKEN=... python3 poster/reddit_radar.py          writes poster/reddit/radar.json
  python3 poster/reddit_radar.py --from-file items.json --app Overload   score a saved actor dataset (testing)

radar.json: {"updated": ..., "leads": [{id, app, url, title, subreddit, author, created, comments, score, snippet,
query, fit, first_seen, status}]}. status is "new" until the daily Reddit task marks it "drafted", "replied" or "skip".
"""
import argparse, datetime as dt, json, os, re, sys
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent / "reddit"
TOPICS = json.loads((HERE / "topics.json").read_text())
RADAR = HERE / "radar.json"
QUESTION = re.compile(r"\?|\b(recommend|suggest|looking for|any (good|apps?)|which app|best app|alternative|what (app|do you use)|help me)\b", re.I)


def fetch(app, cfg):
    token = os.environ.get("APIFY_TOKEN")
    if not token:  # the daily Claude task runs the actor through its Apify connector and passes --from-file instead
        raise LookupError("no APIFY_TOKEN")
    body = {"searchQueries": cfg["queries"], "sort": "new", "timeFilter": "week",
            "postedAfter": TOPICS["posted_after"], "maxPostsPerSource": TOPICS["max_posts_per_query"],
            "includeComments": False, "includeNsfw": False, "deduplicatePosts": True}
    r = requests.post(f"https://api.apify.com/v2/acts/{TOPICS['actor']}/run-sync-get-dataset-items", json=body, timeout=330,
                      params={"token": token, "maxTotalChargeUsd": TOPICS["max_usd_per_app_run"], "timeout": 300})
    if r.status_code >= 300:
        raise RuntimeError(f"Apify {r.status_code}: {r.text[:300]}")
    return r.json()


def text_of(it):
    return " ".join(str(it.get(k) or "") for k in ("title", "selftext", "body", "text", "content"))


def fit(it, cfg):
    """0-100: matches the app's words, asks for a recommendation, has room to be seen (not buried, not dead)."""
    t = text_of(it).lower()
    if not any(w in t for w in cfg["must"]) or any(w in t for w in cfg["exclude"]):
        return 0
    s = 40 + 10 * min(3, sum(w in t for w in cfg["must"]))
    if QUESTION.search(it.get("title") or ""):
        s += 20
    n = it.get("numComments") or 0
    s += 10 if n < 30 else (0 if n < 150 else -20)  # an early, small thread is where a reply gets read
    if (it.get("subreddit") or "").lower() in {x.lower() for x in cfg.get("watch_subreddits", [])}:
        s += 5
    return max(0, min(100, s))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-file"); ap.add_argument("--app")
    a = ap.parse_args()
    now = dt.datetime.now(dt.timezone.utc)
    radar = json.loads(RADAR.read_text()) if RADAR.exists() else {"leads": []}
    known = {l["id"] for l in radar["leads"]}
    me = {u.lower() for u in TOPICS.get("own_usernames", [])}
    skip = {s.lower() for s in TOPICS.get("skip_subreddits", [])}
    added, errors = 0, []
    for app, cfg in TOPICS["apps"].items():
        if a.app and app != a.app:
            continue
        try:
            items = json.loads(Path(a.from_file).read_text()) if a.from_file else fetch(app, cfg)
        except LookupError:
            print("no APIFY_TOKEN secret; the daily Reddit task feeds the radar instead"); return
        except Exception as e:  # noqa: BLE001
            errors.append(f"{app}: {e}"); print("error", app, e); continue
        for it in items:
            if it.get("type") not in (None, "post") or not it.get("url"):
                continue
            pid = it.get("id") or it.get("postId") or it["url"]
            key = f"{app}:{pid}"
            if key in known or (it.get("author") or "").lower() in me or (it.get("subreddit") or "").lower() in skip:
                continue
            score = fit(it, cfg)
            if score < 50:
                continue
            body = re.sub(r"\s+", " ", str(it.get("selftext") or it.get("body") or it.get("text") or "")).strip()
            radar["leads"].append({"id": key, "app": app, "url": it["url"], "title": it.get("title"),
                                   "subreddit": it.get("subreddit"), "author": it.get("author"),
                                   "created": it.get("createdAt"), "comments": it.get("numComments"),
                                   "score": it.get("score"), "snippet": body[:600], "fit": score,
                                   "first_seen": now.isoformat(timespec="minutes"), "status": "new"})
            known.add(key); added += 1
    cutoff = (now - dt.timedelta(days=TOPICS["keep_days"])).isoformat()
    radar["leads"] = sorted([l for l in radar["leads"] if l["first_seen"] >= cutoff],
                            key=lambda l: (l["status"] != "new", -l["fit"], l["first_seen"]))
    radar.update(updated=now.isoformat(timespec="minutes"), errors=errors)
    RADAR.write_text(json.dumps(radar, indent=1, ensure_ascii=False) + "\n")
    print(f"added {added} leads; {sum(l['status'] == 'new' for l in radar['leads'])} new in radar.json")
    if errors and not added:
        sys.exit(1)


if __name__ == "__main__":
    main()
