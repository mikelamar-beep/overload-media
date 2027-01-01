#!/usr/bin/env python3
"""Post HQ Reddit radar: find fresh Reddit conversations where each app genuinely helps.

Reddit closed self-service API keys (Nov 2025) and logged-out .json (May 2026). Free sources, tried in order:
the Arctic Shift API (https://arctic-shift.photon-reddit.com, a public Reddit archive, ~4 days behind live), then
PullPush (https://api.pullpush.io, another public archive), then Reddit's public subreddit RSS (no comment counts).
Arctic Shift returned HTTP 500 "Technical difficulties" for every sub on Dec 21-22, 2026, hence the fallbacks. The radar reads the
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
PP = "https://api.pullpush.io/reddit/search/submission/"
UA = {"User-Agent": "PostHQ-radar/1.1 (by u/Ok-Counter-290)"}
WARN = []   # source outages that a fallback covered; saved to radar.json "warnings"


def window_start():
    hours = int(TOPICS["posted_after"].split()[0]) * (24 if "day" in TOPICS["posted_after"] else 1)
    return int(dt.datetime.now(dt.timezone.utc).timestamp()) - hours * 3600


def as_item(p):
    """A Pushshift-shaped post (Arctic Shift, PullPush) in the actor's shape, or None if removed/NSFW."""
    if p.get("removed_by_category") or p.get("selftext") in ("[removed]", "[deleted]") or p.get("over_18"):
        return None
    link = p.get("permalink") or f"/r/{p.get('subreddit')}/comments/{p['id']}/"
    return {"type": "post", "id": p["id"], "url": "https://www.reddit.com" + link,
            "title": p.get("title"), "selftext": p.get("selftext"), "subreddit": p.get("subreddit"),
            "author": p.get("author"), "numComments": p.get("num_comments"), "score": p.get("score"),
            "createdAt": dt.datetime.fromtimestamp(int(float(p["created_utc"])), dt.timezone.utc).isoformat()}


def paged(name, url, params_for, cfg):
    """Read each watched subreddit oldest-first since the window start, 5 x 100 per sub. Returns (items, failed subs)."""
    out, failed = [], []
    for sub in cfg["watch_subreddits"]:
        since = window_start()
        for _ in range(5):
            r = None
            for attempt in range(4):  # these archives ask callers to slow down (422/429) or blip (5xx): back off, retry
                time.sleep(2 + attempt * 6)
                try:
                    r = requests.get(url, timeout=90, headers=UA, params=params_for(sub, since))
                except requests.RequestException as e:
                    print(name, sub, "network", e); r = None; continue
                if r.status_code not in (422, 429, 500, 502, 503, 504):
                    break
            if r is None or r.status_code >= 300:
                print(name, sub, getattr(r, "status_code", "-"), (r.text[:200] if r is not None else ""))
                failed.append(sub); break
            try:
                rows = r.json().get("data") or []
            except (ValueError, AttributeError):
                print(name, sub, "not JSON", r.text[:200]); failed.append(sub); break
            out += [x for x in map(as_item, rows) if x]
            if len(rows) < 100:
                break
            since = int(float(rows[-1]["created_utc"]))
        if len(failed) >= 3 and not out:   # source is down: stop hammering it, let the next source try
            failed += [s for s in cfg["watch_subreddits"] if s not in failed and s != sub]; break
    return out, failed


def arctic(cfg):
    return paged("arctic-shift", AS, lambda sub, since: {"subreddit": sub, "after": since, "limit": 100, "sort": "asc"}, cfg)


def pullpush(cfg):
    return paged("pullpush", PP, lambda sub, since: {"subreddit": sub, "after": since, "size": 100,
                                                     "sort": "asc", "sort_type": "created_utc"}, cfg)


def rss(cfg):
    """Last resort: Reddit's public RSS of each sub's newest posts (no comment or vote counts)."""
    import xml.etree.ElementTree as ET
    ns = {"a": "http://www.w3.org/2005/Atom"}
    out, failed, since = [], [], window_start()
    subs = cfg["watch_subreddits"]
    # Jan 1, 2027: one request per sub got HTTP 429 from GitHub's runners after the first call, so read all
    # watched subs as one multireddit feed (r/a+b+c), on www then old.reddit.com, waiting out a 429 once.
    feed, err = None, None
    for host in ("www.reddit.com", "old.reddit.com"):
        for attempt in range(2):
            try:
                r = requests.get(f"https://{host}/r/{'+'.join(subs)}/new/.rss", params={"limit": 100},
                                 timeout=60, headers=UA)
                if r.status_code == 429 and attempt == 0:
                    time.sleep(min(int(float(r.headers.get("Retry-After", 20) or 20)), 60)); continue
                if r.status_code >= 300:
                    raise RuntimeError(f"{host} {r.status_code}")
                feed = ET.fromstring(r.content)
                break
            except Exception as e:  # noqa: BLE001
                err = e; print("rss", host, e); break
        if feed is not None:
            break
        time.sleep(5)
    if feed is None:
        return [], list(subs)
    for en in feed.findall("a:entry", ns):
        link = (en.find("a:link", ns).get("href") or "").split("?")[0]
        m = re.search(r"/comments/([a-z0-9]+)/", link)
        when = en.findtext("a:published", "", ns) or en.findtext("a:updated", "", ns)
        try:
            if not m or dt.datetime.fromisoformat(when).timestamp() < since:
                continue
        except ValueError:
            continue
        body = re.sub(r"<[^>]+>", " ", en.findtext("a:content", "", ns))
        body = re.sub(r"\s+", " ", body.replace("&#32;", " ").replace("&quot;", '"').replace("&amp;", "&")).strip()
        body = re.sub(r"submitted by .*$", "", body).strip()
        out.append({"type": "post", "id": m.group(1), "url": link, "title": en.findtext("a:title", "", ns),
                    "selftext": body, "subreddit": (en.find("a:category", ns).get("term")
                                                      if en.find("a:category", ns) is not None else
                                                      (re.search(r"/r/([^/]+)/", link) or [None, ""])[1]),
                    "author": (en.findtext("a:author/a:name", "", ns) or "").removeprefix("/u/"),
                    "numComments": None, "score": None, "createdAt": when})
    return out, failed


def free_sources(app, cfg):
    """Arctic Shift, then PullPush, then RSS: the first source that reads most watched subs wins.
    Raises if every source fails, so radar.json "errors" shows it (it used to fail silently)."""
    best = None
    for name, fn in (("arctic-shift", arctic), ("pullpush", pullpush), ("reddit-rss", rss)):
        items, failed = fn(cfg)
        print(f"{app}: {name}: {len(items)} recent posts from {len(cfg['watch_subreddits']) - len(failed)}"
              f"/{len(cfg['watch_subreddits'])} subreddits")
        if failed:
            WARN.append(f"{app}: {name} failed for {len(failed)} subreddits")
        elif not items:
            WARN.append(f"{app}: {name} answered but had no posts from the last {TOPICS['posted_after']} (stale archive)")
        if items and (best is None or len(items) > len(best[1])):
            best = (name, items)
        if items and len(failed) <= len(cfg["watch_subreddits"]) // 3:
            break
    if not best:
        raise RuntimeError("every free source failed (arctic-shift, pullpush, reddit-rss)")
    SOURCES[app] = best[0]
    return best[1]


SOURCES = {}


def fetch(app, cfg):
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        return free_sources(app, cfg)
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
    for l in radar["leads"]:   # leads the daily task adds by hand (web search) may lack first_seen/fit/status
        l.setdefault("first_seen", str(l.get("created") or now.isoformat(timespec="minutes")))
        l.setdefault("status", "new"); l["fit"] = l.get("fit") or 0
    radar["leads"] = sorted([l for l in radar["leads"] if str(l["first_seen"]) >= cutoff],
                            key=lambda l: (l["status"] != "new", -l["fit"], -(l.get("comments") or 0), str(l.get("created") or "")))
    radar.update(updated=now.isoformat(timespec="minutes"), errors=errors, warnings=WARN, sources=SOURCES)
    RADAR.write_text(json.dumps(radar, indent=1, ensure_ascii=False) + "\n")
    print(f"added {added} leads; {sum(l['status'] == 'new' for l in radar['leads'])} new in radar.json")
    if errors and not added:
        sys.exit(1)


if __name__ == "__main__":
    main()
