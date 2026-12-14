#!/usr/bin/env python3
"""Post HQ: a self-hosted social scheduler for Mike's apps (replaces Buffer).

Runs in GitHub Actions every 10 minutes (.github/workflows/poster.yml). The queue lives in
poster/queue.json, written by Claude's daily content tasks (or `engine.py add`). Media are files in
this repo (or full https URLs, see media_url); TikTok photos are pulled from GitHub Pages (a URL prefix verified in the TikTok app).

  python3 poster/engine.py run            publish everything due (respects dry_run, caps, blackouts)
  python3 poster/engine.py metrics        pull views/likes/comments/shares for posted items
  python3 poster/engine.py connect CH --code CODE        TikTok: trade an OAuth code for tokens
  python3 poster/engine.py connect CH --fb-token TOKEN   Facebook: store a never-expiring Page token
  python3 poster/engine.py besttimes      write poster/besttimes.json (views by weekday x hour)
  python3 poster/engine.py add --channel C --due "2026-12-14 20:45" --kind photos --media a.jpg b.jpg --caption "..."
  python3 poster/engine.py status         print the next posts and recent results

Secrets (GitHub Actions secrets): POSTER_KEY (any long password; encrypts poster/tokens.enc),
TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, META_APP_ID, META_APP_SECRET.
"""
import argparse, datetime as dt, json, math, os, re, sys, time
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CFG = json.loads((HERE / "config.json").read_text())
TZ = ZoneInfo(CFG["timezone"])
QUEUE, STATE = HERE / "queue.json", HERE / "state.json"   # queue: written by Claude tasks; state: written only by this engine
LOG, TOKENS = HERE / "log.jsonl", HERE / "tokens.enc"
STATE_KEYS = ("status", "posted_at", "dry_run", "result", "error", "attempts", "retry_at", "metrics")
TT = "https://open.tiktokapis.com/v2"
FB = "https://graph.facebook.com/v21.0"


# ---------- storage ----------
def add_cta(caption, cta):
    """Put a channel's call to action (e.g. the App Store link) before the trailing hashtags."""
    if not cta or cta in caption:
        return caption
    m = re.search(r"(\s*(?:#\w+\s*)+)$", caption)
    body, tags = (caption[:m.start()], m.group(1).strip()) if m else (caption, "")
    return f"{body.rstrip()}\n\n{cta}" + (f"\n\n{tags}" if tags else "")

def load_queue():
    q = json.loads(QUEUE.read_text()) if QUEUE.exists() else {"posts": []}
    st = json.loads(STATE.read_text()) if STATE.exists() else {}
    twins = []
    for p in q["posts"]:  # "mirror_to": every post on a channel is also published on its mirror channels (TikTok -> Instagram)
        for m in CFG["channels"].get(p["channel"], {}).get("mirror_to", []):
            mc = CFG["channels"].get(m, {})
            if mc.get("enabled") and p["kind"] in mc.get("kinds", ["video", "photos"]):
                twins.append({**p, "id": f"{p['id']}@{m}", "channel": m, "mirror_of": p["id"],
                              "caption": add_cta(p["caption"], mc.get("cta"))})
    q["posts"] += twins
    for p in q["posts"]:
        p.setdefault("status", "scheduled")
        p.update(st.get(p["id"], {}))
    q["posts"].sort(key=lambda p: p["due"])
    return q

def save_state(q):
    st = json.loads(STATE.read_text()) if STATE.exists() else {}
    for p in q["posts"]:
        e = {k: p[k] for k in STATE_KEYS if p.get(k) is not None}
        if e and e != {"status": "scheduled"}:
            st[p["id"]] = e
    STATE.write_text(json.dumps(st, indent=1, ensure_ascii=False) + "\n")

def save_queue(q):  # only `add` changes the queue itself
    keep = [{k: v for k, v in p.items() if k not in STATE_KEYS} for p in q["posts"] if not p.get("mirror_of")]
    QUEUE.write_text(json.dumps({"posts": keep}, indent=1, ensure_ascii=False) + "\n")

def media_url(m):
    """A queue media entry is a repo path (served from GitHub Pages) or a full https URL (e.g. Reel Talk's
    videos on reeltalk-delta.vercel.app). TikTok videos are downloaded and uploaded as a file; Instagram and
    Facebook fetch the URL themselves, so any public https URL works there."""
    return m if m.startswith("https://") else CFG["pages_base"] + m

def log(event, **kw):
    kw.update(event=event, at=dt.datetime.now(TZ).isoformat(timespec="seconds"))
    with LOG.open("a") as f:
        f.write(json.dumps(kw, ensure_ascii=False) + "\n")
    print(event, {k: v for k, v in kw.items() if k not in ("event", "at")})

def _fernet():
    """POSTER_KEY can be any long password; it is stretched into the Fernet key that encrypts tokens.enc."""
    import base64, hashlib
    from cryptography.fernet import Fernet
    key = os.environ.get("POSTER_KEY")
    if not key or len(key) < 16:
        raise SystemExit("POSTER_KEY secret is missing or shorter than 16 characters")
    raw = hashlib.pbkdf2_hmac("sha256", key.encode(), b"post-hq", 200_000)
    return Fernet(base64.urlsafe_b64encode(raw))

def load_tokens():
    if not TOKENS.exists():
        return {}
    return json.loads(_fernet().decrypt(TOKENS.read_bytes()))

def save_tokens(t):
    TOKENS.write_bytes(_fernet().encrypt(json.dumps(t).encode()))


# ---------- time rules ----------
def sunset(day, lat, lon):
    """NOAA sunset for a date at lat/lon, returned as an aware UTC datetime (accurate to ~2 min)."""
    n = day.timetuple().tm_yday
    g = 2 * math.pi / 365 * (n - 1)
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    decl = 0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g)
    ha = math.degrees(math.acos(math.cos(math.radians(90.833)) / (math.cos(math.radians(lat)) * math.cos(decl)) - math.tan(math.radians(lat)) * math.tan(decl)))
    minutes = 720 - 4 * (lon - ha) - eqt
    return dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc) + dt.timedelta(minutes=minutes)

def in_blackout(name, when):
    b = CFG["blackouts"].get(name)
    if not b:
        return False
    s, e = b["start"], b["end"]
    local = when.astimezone(TZ)
    # find the Friday of this week (or previous) and test [Friday sundown east, Saturday sundown west]
    fri = local.date() - dt.timedelta(days=(local.weekday() - s["weekday"]) % 7)
    start = sunset(fri, s["lat"], s["lon"])
    end = sunset(fri + dt.timedelta(days=(e["weekday"] - s["weekday"]) % 7), e["lat"], e["lon"])
    return start <= when.astimezone(dt.timezone.utc) <= end


# ---------- TikTok ----------
def tt_tokens(ch, tokens):
    t = tokens.get(ch)
    if not t:
        raise RuntimeError(f"{ch} is not connected (run the Connect workflow)")
    if time.time() > t["expires_at"] - 600:
        r = requests.post(f"{TT}/oauth/token/", data={
            "client_key": os.environ["TIKTOK_CLIENT_KEY"], "client_secret": os.environ["TIKTOK_CLIENT_SECRET"],
            "grant_type": "refresh_token", "refresh_token": t["refresh_token"]}, timeout=30).json()
        if "access_token" not in r:
            raise RuntimeError(f"TikTok token refresh failed: {r}")
        t.update(access_token=r["access_token"], refresh_token=r["refresh_token"],
                 expires_at=time.time() + r["expires_in"], refresh_expires_at=time.time() + r["refresh_expires_in"])
        tokens[ch] = t; save_tokens(tokens)
    return t["access_token"]

def tt_call(token, path, body, params=None):
    r = requests.post(f"{TT}{path}", params=params, json=body, timeout=60,
                      headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8"})
    j = r.json()
    if j.get("error", {}).get("code") not in (None, "ok"):
        raise RuntimeError(f"TikTok {path}: {j['error']}")
    return j.get("data", {})

def tt_post(ch, p, tokens):
    c = CFG["channels"][ch]
    token = tt_tokens(ch, tokens)
    info = tt_call(token, "/post/publish/creator_info/query/", {})
    privacy = c.get("privacy", "PUBLIC_TO_EVERYONE")
    if privacy not in info.get("privacy_level_options", []):
        privacy = "SELF_ONLY"  # unaudited app or private account: TikTok only allows this
    base = {"privacy_level": privacy, "disable_comment": False, "is_aigc": bool(p.get("ai")),
            "brand_organic_toggle": bool(p.get("brand_organic", False))}
    if p["kind"] == "video":
        f = ROOT / p["media"][0]
        if p["media"][0].startswith("https://") or not f.exists():  # the workflow checks out only poster/; fetch it
            f = Path("/tmp") / Path(p["media"][0].split("?")[0]).name
            with requests.get(media_url(p["media"][0]), stream=True, timeout=300) as r:
                r.raise_for_status(); f.write_bytes(r.content)
        size = f.stat().st_size
        chunk = size if size <= 64 * 2**20 else 10 * 2**20
        n = max(1, size // chunk)
        d = tt_call(token, "/post/publish/video/init/", {
            "post_info": {**base, "title": p["caption"][:2200], "disable_duet": False, "disable_stitch": False,
                          "video_cover_timestamp_ms": p.get("cover_ms", 1000)},
            "source_info": {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": chunk, "total_chunk_count": n}})
        with f.open("rb") as fh:
            for i in range(n):
                start = i * chunk; end = size - 1 if i == n - 1 else start + chunk - 1
                fh.seek(start); data = fh.read(end - start + 1)
                r = requests.put(d["upload_url"], data=data, timeout=300, headers={
                    "Content-Type": "video/mp4", "Content-Length": str(len(data)),
                    "Content-Range": f"bytes {start}-{end}/{size}"})
                if r.status_code not in (200, 201, 206):
                    raise RuntimeError(f"TikTok upload chunk {i}: {r.status_code} {r.text[:200]}")
    else:
        urls = [media_url(m) for m in p["media"]]
        for u in urls:
            if requests.head(u, timeout=20).status_code != 200:
                raise RuntimeError(f"photo not live on Pages yet: {u}")
        d = tt_call(token, "/post/publish/content/init/", {
            "post_info": {**base, "title": (p.get("title") or p["caption"])[:90], "description": p["caption"][:4000],
                          "auto_add_music": p.get("auto_music", True)},
            "source_info": {"source": "PULL_FROM_URL", "photo_cover_index": 0, "photo_images": urls},
            "post_mode": "DIRECT_POST", "media_type": "PHOTO"})
    pid = d["publish_id"]
    for _ in range(40):  # TikTok processes asynchronously
        time.sleep(6)
        s = tt_call(token, "/post/publish/status/fetch/", {"publish_id": pid})
        if s.get("status") == "PUBLISH_COMPLETE":
            ids = s.get("publicaly_available_post_id") or []
            return {"publish_id": pid, "post_id": str(ids[0]) if ids else None, "privacy": privacy}
        if s.get("status") == "FAILED":
            raise RuntimeError(f"TikTok publish failed: {s.get('fail_reason')}")
    return {"publish_id": pid, "post_id": None, "privacy": privacy, "note": "still processing"}


# ---------- Facebook ----------
def fb_post(ch, p, tokens):
    t = tokens.get(ch)
    if not t:
        raise RuntimeError(f"{ch} is not connected (run the Connect workflow with a Facebook token)")
    page, token = t["page_id"], t["page_token"]
    if p["kind"] == "video":
        start = requests.post(f"{FB}/{page}/video_reels", params={"upload_phase": "start", "access_token": token}, timeout=60).json()
        vid = start["video_id"]
        up = requests.post(f"https://rupload.facebook.com/video-upload/v21.0/{vid}", timeout=300,
                           headers={"Authorization": f"OAuth {token}", "file_url": media_url(p["media"][0])}).json()
        if not up.get("success"):
            raise RuntimeError(f"Facebook upload: {up}")
        fin = requests.post(f"{FB}/{page}/video_reels", timeout=60, params={
            "access_token": token, "video_id": vid, "upload_phase": "finish", "video_state": "PUBLISHED",
            "description": p["caption"]}).json()
        if not fin.get("success"):
            raise RuntimeError(f"Facebook publish: {fin}")
        post_id = vid
    else:
        ids = []
        for m in p["media"]:
            r = requests.post(f"{FB}/{page}/photos", timeout=60, params={
                "access_token": token, "url": media_url(m), "published": "false"}).json()
            ids.append(r["id"])
        r = requests.post(f"{FB}/{page}/feed", timeout=60, data={
            "access_token": token, "message": p["caption"],
            **{f"attached_media[{i}]": json.dumps({"media_fbid": x}) for i, x in enumerate(ids)}}).json()
        if "id" not in r:
            raise RuntimeError(f"Facebook feed post: {r}")
        post_id = r["id"]
    if p.get("first_comment"):
        time.sleep(5)
        requests.post(f"{FB}/{post_id}/comments", timeout=60, params={"access_token": token, "message": p["first_comment"]})
    return {"post_id": post_id}


# ---------- Instagram (Graph API via the linked Facebook Page) ----------
def ig_wait(cid, token, minutes=8):
    for _ in range(minutes * 6):
        r = requests.get(f"{FB}/{cid}", timeout=30, params={"fields": "status_code,status", "access_token": token}).json()
        if r.get("status_code") == "FINISHED":
            return
        if r.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram processing failed: {r}")
        time.sleep(10)
    raise RuntimeError("Instagram is still processing the media after 8 minutes")

def ig_post(ch, p, tokens):
    t = tokens.get(ch)
    if not t:
        raise RuntimeError(f"{ch} is not connected (run the Connect workflow with a Facebook token)")
    ig, token = t["ig_id"], t["page_token"]
    cap = p["caption"][:2200]
    def create(**kw):
        r = requests.post(f"{FB}/{ig}/media", timeout=60, params={"access_token": token, **kw}).json()
        if "id" not in r:
            raise RuntimeError(f"Instagram media: {r}")
        return r["id"]
    if p["kind"] == "video":
        cid = create(media_type="REELS", video_url=media_url(p["media"][0]), caption=cap, share_to_feed="true")
        ig_wait(cid, token)
    elif len(p["media"]) == 1:
        cid = create(image_url=media_url(p["media"][0]), caption=cap)
    else:
        kids = [create(image_url=media_url(m), is_carousel_item="true") for m in p["media"][:10]]
        for k in kids:
            ig_wait(k, token, 3)
        cid = create(media_type="CAROUSEL", children=",".join(kids), caption=cap)
        ig_wait(cid, token)
    r = requests.post(f"{FB}/{ig}/media_publish", timeout=60, params={"creation_id": cid, "access_token": token}).json()
    if "id" not in r:
        raise RuntimeError(f"Instagram publish: {r}")
    return {"post_id": r["id"]}


# ---------- run ----------
def already_posted(q, p):
    key = (p["channel"], tuple(p["media"]))
    return any(o is not p and o["status"] == "posted" and (o["channel"], tuple(o["media"])) == key for o in q["posts"])

def run(args):
    q = load_queue(); now = dt.datetime.now(TZ)
    if CFG.get("paused"):
        print("paused in config.json"); return
    tokens = None
    failures = []
    for p in q["posts"]:
        if p["status"] not in ("scheduled", "retry"):
            continue
        due = dt.datetime.fromisoformat(p["due"])
        if due > now or (p["status"] == "retry" and dt.datetime.fromisoformat(p["retry_at"]) > now):
            continue
        ch = CFG["channels"].get(p["channel"])
        if ch and ch.get("handled_by"):
            p.update(status="skipped", error=f"posted by {ch['handled_by'].title()}, not Post HQ"); continue
        if not ch or not ch.get("enabled"):
            p.update(status="skipped", error="channel disabled or unknown"); continue
        if ch.get("blackout") and in_blackout(ch["blackout"], due):
            p.update(status="skipped", error=f"inside {ch['blackout']} blackout"); log("skipped", id=p["id"], why="blackout"); continue
        if already_posted(q, p):
            p.update(status="skipped", error="same media already posted on this channel"); continue
        today = sum(1 for o in q["posts"] if o["channel"] == p["channel"] and o["status"] == "posted"
                    and o.get("posted_at", "")[:10] == now.date().isoformat())
        if today >= ch.get("daily_cap", 99):
            continue  # try again next run / tomorrow
        if (now - due).total_seconds() > 6 * 3600:
            p.update(status="missed", error="more than 6 h late"); log("missed", id=p["id"]); continue
        if ch.get("dry_run") or args.dry:
            p.update(status="posted", posted_at=now.isoformat(timespec="seconds"), dry_run=True, result={"note": "dry run"})
            log("dry_run_post", id=p["id"], channel=p["channel"], kind=p["kind"], media=len(p["media"]))
            continue
        tokens = tokens if tokens is not None else load_tokens()
        try:
            res = {"tiktok": tt_post, "facebook": fb_post, "instagram": ig_post}[ch["platform"]](p["channel"], p, tokens)
            p.update(status="posted", posted_at=dt.datetime.now(TZ).isoformat(timespec="seconds"), result=res, error=None)
            log("posted", id=p["id"], channel=p["channel"], **res)
        except Exception as e:  # noqa: BLE001
            p["attempts"] = p.get("attempts", 0) + 1; p["error"] = str(e)[:500]
            if p["attempts"] >= CFG["retry"]["max_attempts"]:
                p["status"] = "failed"; failures.append(p)
            else:
                p["status"] = "retry"
                p["retry_at"] = (now + dt.timedelta(minutes=CFG["retry"]["minutes_between"])).isoformat(timespec="seconds")
            log("error", id=p["id"], channel=p["channel"], attempt=p["attempts"], error=p["error"])
    save_state(q)
    if failures:
        (HERE / "failures.md").write_text("\n".join(
            f"- **{p['channel']}** `{p['id']}` due {p['due']}: {p['error']}" for p in failures) + "\n")


# ---------- metrics + best times ----------
def metrics(args):
    q = load_queue(); tokens = load_tokens(); now = time.time()
    by_ch = {}
    for p in q["posts"]:
        if p["status"] == "posted" and not p.get("dry_run") and (p.get("result") or {}).get("post_id"):
            by_ch.setdefault(p["channel"], []).append(p)
    for ch, posts in by_ch.items():
        c = CFG["channels"][ch]
        try:
            if c["platform"] == "tiktok":
                token = tt_tokens(ch, tokens); stats, cursor = {}, None
                for _ in range(10):
                    body = {"max_count": 20, **({"cursor": cursor} if cursor else {})}
                    d = tt_call(token, "/video/list/", body, params={"fields": "id,view_count,like_count,comment_count,share_count"})
                    for v in d.get("videos", []):
                        stats[str(v["id"])] = {"views": v.get("view_count", 0), "likes": v.get("like_count", 0),
                                               "comments": v.get("comment_count", 0), "shares": v.get("share_count", 0)}
                    if not d.get("has_more"):
                        break
                    cursor = d.get("cursor")
                for p in posts:
                    if p["result"]["post_id"] in stats:
                        p["metrics"] = {**stats[p["result"]["post_id"]], "at": int(now)}
            elif c["platform"] == "instagram":
                token = tokens[ch]["page_token"]
                for p in posts:
                    r = requests.get(f"{FB}/{p['result']['post_id']}/insights", timeout=30, params={
                        "access_token": token, "metric": "views,likes,comments,shares,saved"}).json()
                    vals = {x["name"]: x["values"][0]["value"] for x in r.get("data", [])}
                    if vals:
                        p["metrics"] = {**vals, "at": int(now)}
            else:
                token = tokens[ch]["page_token"]
                for p in posts:
                    r = requests.get(f"{FB}/{p['result']['post_id']}", timeout=30, params={
                        "access_token": token, "fields": "views,likes.summary(true),comments.summary(true)"}).json()
                    p["metrics"] = {"views": r.get("views", 0), "likes": r.get("likes", {}).get("summary", {}).get("total_count", 0),
                                    "comments": r.get("comments", {}).get("summary", {}).get("total_count", 0), "at": int(now)}
        except Exception as e:  # noqa: BLE001
            log("metrics_error", channel=ch, error=str(e)[:300])
    save_state(q); besttimes(args)

def besttimes(args):
    q = load_queue(); grid = {}
    for p in q["posts"]:
        m = p.get("metrics")
        if not m:
            continue
        d = dt.datetime.fromisoformat(p["due"]).astimezone(TZ)
        app = CFG["channels"][p["channel"]]["app"]
        cell = grid.setdefault(app, {}).setdefault(f"{d.weekday()}-{d.hour}", [0, 0])
        cell[0] += m.get("views", 0); cell[1] += 1
    out = {app: {k: round(v[0] / v[1]) for k, v in cells.items()} for app, cells in grid.items()}
    (HERE / "besttimes.json").write_text(json.dumps(out, indent=1) + "\n")


# ---------- connect ----------
def connect(args):
    tokens = load_tokens() if TOKENS.exists() else {}
    c = CFG["channels"][args.channel]
    if c["platform"] == "tiktok":
        r = requests.post(f"{TT}/oauth/token/", timeout=30, data={
            "client_key": os.environ["TIKTOK_CLIENT_KEY"], "client_secret": os.environ["TIKTOK_CLIENT_SECRET"],
            "code": args.code, "grant_type": "authorization_code", "redirect_uri": CFG["tiktok_redirect"]}).json()
        if "access_token" not in r:
            raise SystemExit(f"TikTok rejected the code: {r}")
        tokens[args.channel] = {"open_id": r["open_id"], "access_token": r["access_token"], "refresh_token": r["refresh_token"],
                                "expires_at": time.time() + r["expires_in"], "refresh_expires_at": time.time() + r["refresh_expires_in"],
                                "scope": r.get("scope")}
    else:
        long = requests.get(f"{FB}/oauth/access_token", timeout=30, params={
            "grant_type": "fb_exchange_token", "client_id": os.environ["META_APP_ID"],
            "client_secret": os.environ["META_APP_SECRET"], "fb_exchange_token": args.fb_token}).json()
        pages = requests.get(f"{FB}/me/accounts", timeout=30, params={"access_token": long["access_token"]}).json()
        page = next((x for x in pages.get("data", []) if x["name"] == c["page_name"]), None)
        if not page:
            raise SystemExit(f"Page '{c['page_name']}' not found among: {[x['name'] for x in pages.get('data', [])]}")
        tokens[args.channel] = {"page_id": page["id"], "page_token": page["access_token"]}
        if c["platform"] == "instagram":
            r = requests.get(f"{FB}/{page['id']}", timeout=30, params={
                "fields": "instagram_business_account{id,username}", "access_token": page["access_token"]}).json()
            acct = r.get("instagram_business_account")
            if not acct:
                raise SystemExit(f"No Instagram Business/Creator account is linked to the '{c['page_name']}' Facebook Page")
            tokens[args.channel].update(ig_id=acct["id"], ig_username=acct.get("username"))
    save_tokens(tokens); log("connected", channel=args.channel)


# ---------- add / status ----------
def add(args):
    q = load_queue()
    due = dt.datetime.strptime(args.due, "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
    pid = args.id or f"{args.channel}-{due:%Y%m%d-%H%M}"
    if any(p["id"] == pid for p in q["posts"]):
        raise SystemExit(f"{pid} already queued")
    q["posts"].append({"id": pid, "channel": args.channel, "due": due.isoformat(), "kind": args.kind, "media": args.media,
                       "caption": args.caption, "title": args.title, "ai": args.ai, "first_comment": args.first_comment,
                       "source": args.source, "angle": args.angle, "status": "scheduled"})
    save_queue(q); print("queued", pid)

def status(args):
    q = load_queue(); now = dt.datetime.now(TZ).isoformat()
    nxt = [p for p in q["posts"] if p["status"] in ("scheduled", "retry") and p["due"] >= now
           and CFG["channels"].get(p["channel"], {}).get("enabled")][:10]
    for p in nxt:
        print("next ", p["due"][:16], p["channel"], p["kind"], p["id"])
    for p in [p for p in q["posts"] if p["status"] in ("posted", "failed", "missed")][-10:]:
        print(p["status"].ljust(6), p["due"][:16], p["channel"], p.get("error") or "")


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("--dry", action="store_true")
    sub.add_parser("metrics"); sub.add_parser("besttimes"); sub.add_parser("status")
    c = sub.add_parser("connect"); c.add_argument("channel"); c.add_argument("--code"); c.add_argument("--fb-token")
    a = sub.add_parser("add")
    for k in ("channel", "due", "kind", "caption"):
        a.add_argument(f"--{k}", required=True)
    a.add_argument("--media", nargs="+", required=True)
    for k in ("id", "title", "first_comment", "source", "angle"):
        a.add_argument(f"--{k.replace('_', '-')}", dest=k)
    a.add_argument("--ai", action="store_true")
    args = ap.parse_args()
    {"run": run, "metrics": metrics, "besttimes": besttimes, "connect": connect, "add": add, "status": status}[args.cmd](args)


if __name__ == "__main__":
    main()
