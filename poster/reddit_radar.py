#!/usr/bin/env python3
"""Post HQ Reddit radar: find fresh Reddit conversations where each app genuinely helps.

Reddit closed self-service API keys (Nov 2025) and logged-out .json (May 2026). Free source: the Arctic Shift API
(https://arctic-shift.photon-reddit.com, a public Reddit archive, minutes-to-hours behind live). The radar reads the
newest posts of each app's watch_subreddits and keeps those matching its words. If an APIFY_TOKEN secret exists it uses
the Apify actor's site-wide Reddit search instead. Runs every 6 hours in .github/workflows/reddit-radar.yml.

  APIFY_TOKEN=... python3 poster/reddit_radar.py          writes poster/reddit/radar.json
  python3 poster/reddit_radar.py --from-file items.json --app Overload   score a saved actor dataset (testing)

radar.json: {"updated": ..., "leads": [{id, app, url, title, subreddit, author, created, comments, score, snippet,
query, fit, first_seen, status}]}. status is "new" until the daily Reddit task marks it "drafted", "replied" or "skip".
"""
import argparse, datetime as dt, json, math, os, re, sys, time
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent / "reddit"
TOPICS = json.loads((HERE / "topics.json").read_text())
RADAR = HERE / "radar.json"
QUESTION = re.compile(r"\?|\b(recommend|suggest|looking for|any (good|apps?)|which app|best app|alternative|what (app|do you use)|help me)\b", re.I)


AS = "https://arctic-shift.photon-reddit.com/api/posts/search"

def arctic(app, cfg):
    """Newest posts of each watched subreddit since posted_after (paged, at most 5 x 100 per sub), in the actor's shape."""
    hours = int(TOPICS["posted_after"].split()[0]) * (24 if "day" in TOPICS["posted_after"] else 1)
    after = int(dt.datetime.now(dt.timezone.utc).timestamp()) - hours * 3600
    out = []
    for sub in cfg["watch_subreddits"]:
        since = after
        for _ in range(5):
            for attempt in range(4):  # Arctic Shift asks callers to slow down (HTTP 422 "Timeout"): back off and retry
                time.sleep(2 + attempt * 6)
                r = requests.get(AS, timeout=90, headers={"User-Agent": "PostHQ-radar/1.0"},
                                 params={"subreddit": sub, "after": since, "limit": 100, "sort": "asc"})
                if r.status_code not in (422, 429, 500, 502, 503, 504):
                    break
            if r.status_code >= 300:
                print("arctic-shift", sub, r.status_code, r.text[:200]); break
            rows = r.json().get("data") or []
            for p in rows:
                if p.get("removed_by_category") or p.get("selftext") in ("[removed]", "[deleted]") or p.get("over_18"):
                    continue
                out.append({"type": "post", "id": p["id"], "url": "https://www.reddit.com" + p["permalink"],
                            "title": p.get("title"), "selftext": p.get("selftext"), "subreddit": p.get("subreddit"),
                            "author": p.get("author"), "numComments": p.get("num_comments"), "score": p.get("score"),
                            "createdAt": dt.datetime.fromtimestamp(p["created_utc"], dt.timezone.utc).isoformat()})
            if len(rows) < 100:
                break
            since = rows[-1]["created_utc"]
    print(f"{app}: {len(out)} recent posts read from {len(cfg['watch_subreddits'])} subreddits")
    return out

def fetch(app, cfg):
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        return arctic(app, cfg)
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


def has(t, w):
    return re.search(r"\b" + re.escape(w) + r"\b", t) is not None

def fit(it, cfg):
    """0-100. Every word group must match (home subreddits use home_groups). Then reach wins (Mike, Dec 21, 2026:
    pick threads with more comments and engagement, and newer ones): comments, upvotes and age drive the score,
    plus a recommendation-style question and bonus words."""
    t = text_of(it).lower()
    if any(w in t for w in cfg["exclude"]):
        return 0
    home = (it.get("subreddit") or "").lower() in {x.lower() for x in cfg.get("home_subreddits", [])}
    groups = cfg.get("home_groups") if home and cfg.get("home_groups") else cfg["groups"]
    if not all(any(has(t, w) for w in g) for g in groups):
        return 0
    s = 40 + 3 * min(3, sum(has(t, w) for g in groups for w in g)) + 3 * min(2, sum(has(t, w) for w in cfg.get("bonus", [])))
    if QUESTION.search(it.get("title") or ""):
        s += 8
    n, up = it.get("numComments") or 0, max(0, it.get("score") or 0)
    s += min(22, round(5 * math.log2(1 + n)))     # 3 comments +10, 15 +20, 40+ +22
    s += min(10, round(3 * math.log2(1 + up)))     # upvotes
    try:
        age_h = (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(str(it.get("createdAt")).replace("Z", "+00:00"))).total_seconds() / 3600
        s += max(0, round(12 - age_h / 12))        # newest +12, fading to 0 at 6 days
    except (TypeError, ValueError):
        pass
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
        except Exception as e:  # noqa: BLE001
            errors.append(f"{app}: {e}"); print("error", app, e); continue
        fresh = []
        for it in items:
            if it.get("type") not in (None, "post") or not it.get("url"):
                continue
            pid = it.get("id") or it.get("postId") or it["url"]
            key = f"{app}:{pid}"
            if key in known or (it.get("author") or "").lower() in me or (it.get("subreddit") or "").lower() in skip:
                continue
            score = fit(it, cfg)
            if score < TOPICS.get("min_fit", 70):
                continue
            body = re.sub(r"\s+", " ", str(it.get("selftext") or it.get("body") or it.get("text") or "")).strip()
            fresh.append({"id": key, "app": app, "url": it["url"], "title": it.get("title"),
                                   "subreddit": it.get("subreddit"), "author": it.get("author"),
                                   "created": it.get("createdAt"), "comments": it.get("numComments"),
                                   "score": it.get("score"), "snippet": body[:600], "fit": score,
                                   "first_seen": now.isoformat(timespec="minutes"), "status": "new"})
            known.add(key)
        fresh.sort(key=lambda l: -l["fit"])
        radar["leads"] += fresh[:TOPICS.get("max_new_per_app", 15)]; added += len(fresh[:TOPICS.get("max_new_per_app", 15)])
    cutoff = (now - dt.timedelta(days=TOPICS["keep_days"])).isoformat()
    radar["leads"] = sorted([l for l in radar["leads"] if l["first_seen"] >= cutoff],
                            key=lambda l: (l["status"] != "new", -l["fit"], -(l.get("comments") or 0), str(l.get("created") or "")))
    radar.update(updated=now.isoformat(timespec="minutes"), errors=errors)
    RADAR.write_text(json.dumps(radar, indent=1, ensure_ascii=False) + "\n")
    print(f"added {added} leads; {sum(l['status'] == 'new' for l in radar['leads'])} new in radar.json")
    if errors and not added:
        sys.exit(1)


if __name__ == "__main__":
    main()
