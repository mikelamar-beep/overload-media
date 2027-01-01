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
  python3 poster/engine.py creator CH     TikTok creator info for the posting screen (poster/creator/CH.json)
  python3 poster/engine.py publish CH --options JSON --request R   post one queued item now with the creator's settings
  python3 poster/engine.py approve CH --options JSON --request R   save the creator's settings for a scheduled post
  python3 poster/engine.py test CH        Facebook/Instagram/Reddit: one real post now; on success the channel goes live
  python3 poster/engine.py connect CH --code TEAM_ID     Reddit: link the bundle.social team that holds the Reddit account

Secrets (GitHub Actions secrets): POSTER_KEY (any long password; encrypts poster/tokens.enc),
TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, META_APP_ID, META_APP_SECRET, BUNDLE_SOCIAL_API_KEY (Reddit).

Reddit: Reddit stopped issuing new API keys (Responsible Builder Policy, Nov 2025; new requests closed Oct 31, 2026),
so Reddit posts go out through bundle.social's API (free plan: 20 posts a month), from Mike's own Reddit account.
Post HQ only posts to that account's own profile or subreddits listed in the channel's `allowed_sr`.
Replies in other people's threads are drafted by the daily Reddit task and posted by Mike himself.
"""
import shutil, subprocess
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
APPROVALS = HERE / "approvals.json"   # TikTok choices saved from the posting screen (compose.html), keyed by post id
STATE_KEYS = ("status", "posted_at", "dry_run", "result", "error", "attempts", "retry_at", "metrics")
TT = "https://open.tiktokapis.com/v2"
FB = "https://graph.facebook.com/v21.0"
BS = "https://api.bundle.social/api/v1"
REDDIT_MONTHLY_CAP = 20  # bundle.social free plan: 20 posts a month across all Reddit channels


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
    ap = json.loads(APPROVALS.read_text()) if APPROVALS.exists() else {}
    for p in q["posts"]:
        if p["id"] in ap:  # the creator's own settings (and any edited title/caption) from the posting screen
            a = ap[p["id"]]
            p["tiktok"] = a
            p.update({k: a[k] for k in ("caption", "title") if a.get(k)})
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

def tt_creator(ch, tokens):
    """TikTok creator_info: nickname, avatar, allowed privacy levels and the creator's interaction settings.
    TikTok's Direct Post guidelines require fetching this fresh before every post."""
    return tt_call(tt_tokens(ch, tokens), "/post/publish/creator_info/query/", {})

def tt_as_video(p):
    """TikToks are always videos with sound. A carousel (slides in a folder) posts as the music video rendered next
    to it by tools/carousel_to_video.py: <slide folder>.mp4."""
    if p["kind"] == "video":
        return p
    mp4 = p["media"][0].rsplit("/", 1)[0] + ".mp4"
    if requests.head(media_url(mp4), timeout=20, allow_redirects=True).status_code != 200:
        raise RuntimeError(f"carousel has no music video yet ({mp4}); render it with tools/carousel_to_video.py and push")
    return {**p, "kind": "video", "media": [mp4]}

def tt_post(ch, p, tokens, opts=None):
    """opts are the creator's choices from the posting screen (compose.html) or a saved approval:
    privacy, allow_comment, allow_duet, allow_stitch, brand_organic (your brand), brand_content (paid partnership)."""
    c = CFG["channels"][ch]
    opts = opts or p.get("tiktok") or {}
    p = tt_as_video(p)
    token = tt_tokens(ch, tokens)
    info = tt_call(token, "/post/publish/creator_info/query/", {})
    allowed = info.get("privacy_level_options", [])
    privacy = opts.get("privacy") or c.get("privacy", "PUBLIC_TO_EVERYONE")
    if privacy not in allowed:
        if allowed == ["SELF_ONLY"] and not opts.get("privacy"):
            privacy = "SELF_ONLY"  # unaudited app: TikTok only allows this
        else:
            raise RuntimeError(f"privacy {privacy} is not allowed for this creator right now (allowed: {allowed})")
    if opts.get("brand_content") and privacy == "SELF_ONLY":
        raise RuntimeError("Branded content visibility cannot be set to private")
    if p["kind"] != "video":  # Mike's rule: never post a TikTok without sound. Photo posts go out silent.
        raise RuntimeError("refusing TikTok photo post: TikToks must be videos with sound (render with tools/carousel_to_video.py)")
    if p["kind"] == "video" and p.get("duration") and info.get("max_video_post_duration_sec") \
            and p["duration"] > info["max_video_post_duration_sec"]:
        raise RuntimeError(f"video is {p['duration']} s; this creator can post up to {info['max_video_post_duration_sec']} s")
    def off(key, flag):  # interactions are off unless the creator turned them on, and always off if TikTok says disabled
        return bool(info.get(flag)) or not opts.get(key, not opts)
    base = {"privacy_level": privacy, "disable_comment": off("allow_comment", "comment_disabled"), "is_aigc": bool(p.get("ai")),
            "brand_organic_toggle": bool(opts.get("brand_organic", p.get("brand_organic", False))),
            "brand_content_toggle": bool(opts.get("brand_content", False))}
    if p["kind"] == "video":
        f = ROOT / p["media"][0]
        if p["media"][0].startswith("https://") or not f.exists():  # the workflow checks out only poster/; fetch it
            f = Path("/tmp") / Path(p["media"][0].split("?")[0]).name
            with requests.get(media_url(p["media"][0]), stream=True, timeout=300) as r:
                r.raise_for_status(); f.write_bytes(r.content)
        size = f.stat().st_size
        if shutil.which("ffprobe"):  # never post a TikTok without sound
            a = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_type",
                                "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout
            if "audio" not in a:
                raise RuntimeError("refusing TikTok video with no audio track")
        chunk = size if size <= 64 * 2**20 else 10 * 2**20
        n = max(1, size // chunk)
        d = tt_call(token, "/post/publish/video/init/", {
            "post_info": {**base, "title": p["caption"][:2200], "disable_duet": off("allow_duet", "duet_disabled"),
                          "disable_stitch": off("allow_stitch", "stitch_disabled"),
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
AI_LINE = "Video made with AI."

def fb_ai_label(ch, p, page, post_id, token):
    """Turn on Facebook's own AI label (Graph API v27+, only possible after publishing). If Facebook refuses it,
    disclose in the caption instead. Never raises: the post is already out, and a retry would double it."""
    pid = post_id if "_" in str(post_id) else f"{page}_{post_id}"
    try:
        r = requests.post(f"https://graph.facebook.com/v27.0/{pid}", timeout=60,
                          params={"access_token": token, "is_ai_generated": "true"}).json()
        if r.get("success") is True:
            log("ai_label", id=p["id"], channel=ch); return
        log("ai_label_fallback", id=p["id"], channel=ch, error=str(r)[:300])
        key = "description" if p["kind"] == "video" else "message"
        r = requests.post(f"{FB}/{post_id}", timeout=60,
                          params={"access_token": token, key: p["caption"] + "\n\n" + AI_LINE}).json()
        if r.get("success") is not True:
            log("ai_label_missing", id=p["id"], channel=ch, error=str(r)[:300])
    except Exception as e:  # noqa: BLE001
        log("ai_label_missing", id=p["id"], channel=ch, error=str(e)[:300])

def fb_post(ch, p, tokens):
    t = tokens.get(ch)
    if not t:
        raise RuntimeError(f"{ch} is not connected (run the Connect workflow with a Facebook token)")
    page, token = t["page_id"], t["page_token"]
    if p["kind"] == "video":
        start = requests.post(f"{FB}/{page}/video_reels", params={"upload_phase": "start", "access_token": token}, timeout=60).json()
        vid = start["video_id"]
        up = requests.post(f"https://rupload.facebook.com/video-upload/v21.0/{vid}", timeout=300,
                           headers={"Authorization": f"OAuth {token}", "file_url": p.get("media_url") or media_url(p["media"][0])}).json()
        if not up.get("success"):
            raise RuntimeError(f"Facebook upload: {up}")
        done = {"access_token": token, "video_id": vid, "upload_phase": "finish", "video_state": "PUBLISHED"}
        if p.get("ai_label"):  # Reels take Facebook's own AI label while publishing (no extra permission needed)
            fin = requests.post(f"https://graph.facebook.com/v27.0/{page}/video_reels", timeout=60, params={
                **done, "description": p["caption"], "is_ai_generated": "true"}).json()
            err = fin.get("error") or {}
            if err and ("is_ai_generated" in json.dumps(err) or err.get("code") in (3, 10, 100, 200)):  # label or permission refused, nothing published: disclose in the caption
                log("ai_label_fallback", id=p["id"], channel=ch, error=str(fin)[:300])
                fin = requests.post(f"{FB}/{page}/video_reels", timeout=60, params={
                    **done, "description": p["caption"] + "\n\n" + AI_LINE}).json()
            elif fin.get("success"):
                log("ai_label_sent", id=p["id"], channel=ch)
        else:
            fin = requests.post(f"{FB}/{page}/video_reels", timeout=60, params={**done, "description": p["caption"]}).json()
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
    if p.get("ai_label") and p["kind"] != "video":  # photo posts can only be labeled after publishing
        fb_ai_label(ch, p, page, post_id, token)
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
        label = bool(p.get("ai_label")) and "is_carousel_item" not in kw  # Instagram's own AI label, not a caption line
        r = requests.post(f"{FB}/{ig}/media", timeout=60, params={"access_token": token, **kw,
                          **({"is_ai_generated": "true"} if label else {})}).json()
        if label and "id" not in r and "is_ai_generated" in json.dumps(r):  # label refused: disclose in the caption instead
            log("ai_label_fallback", id=p["id"], channel=ch, error=str(r)[:300])
            r = requests.post(f"{FB}/{ig}/media", timeout=60, params={"access_token": token, **kw,
                              "caption": (kw.get("caption", "")[:2150] + "\n\n" + AI_LINE)}).json()
        if "id" not in r:
            raise RuntimeError(f"Instagram media: {r}")
        return r["id"]
    if p["kind"] == "video":
        cid = create(media_type="REELS", video_url=p.get("media_url") or media_url(p["media"][0]), caption=cap, share_to_feed="true")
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


# ---------- Reddit (through bundle.social) ----------
def bs(method, path, **kw):
    key = os.environ.get("BUNDLE_SOCIAL_API_KEY")
    if not key:
        raise RuntimeError("BUNDLE_SOCIAL_API_KEY secret is missing")
    r = requests.request(method, f"{BS}{path}", headers={"x-api-key": key}, timeout=120, **kw)
    j = r.json() if r.content else {}
    if r.status_code >= 300:
        raise RuntimeError(f"bundle.social {method} {path}: {r.status_code} {str(j)[:400]}")
    return j

def reddit_title(p):
    """A Reddit title from a post: its own reddit.title, else the first sentence of the caption without hashtags,
    emojis, links or the app plug (Reddit titles read like a person talking, not an ad)."""
    t = (p.get("reddit") or {}).get("title") or p.get("title") or p["caption"]
    t = re.sub(r"https?://\S+|#\w+|[^\w\s.,!?'\"()%&:;/-]", " ", t)
    t = re.split(r"(?<=[.!?])\s|\n", t.strip())[0]
    t = re.sub(r"\s+", " ", t).strip(" -:")
    if len(t) < 8:
        raise RuntimeError("no usable Reddit title; add reddit.title to the queue entry")
    return t[:300]

def rd_post(ch, p, tokens=None):
    c = CFG["channels"][ch]
    team = c.get("bundle_team")
    if not team:
        raise RuntimeError(f"{ch} is not connected (run the workflow with action connect, channel {ch}, code = bundle.social team id)")
    rd = p.get("reddit") or {}
    sr = rd.get("sr") or c.get("sr")
    allowed = {x.lower() for x in [c.get("sr")] + c.get("allowed_sr", []) if x}
    if not sr or sr.lower() not in allowed:
        raise RuntimeError(f"{sr} is not in {ch}'s allowed subreddits ({sorted(allowed)}); Post HQ never posts elsewhere")
    data = {"sr": sr, "text": reddit_title(p), "nsfw": False}
    body = rd.get("body")
    first = rd.get("first_comment") or p.get("first_comment")
    if rd.get("link"):
        data["link"] = rd["link"]
    elif p.get("media"):
        media = tt_as_video(p)["media"] if p["kind"] == "photos" and not c.get("galleries") else p["media"]
        data["uploadIds"] = [bs("POST", "/upload/from-url", json={"url": media_url(m), "teamId": team})["id"] for m in media[:10]]
        if body:  # Reddit media posts carry their text as the first comment
            first = f"{body}\n\n{first}" if first else body
            body = None
    if body:
        data["description"] = body[:30000]
    if rd.get("flair_id"):
        data["flairId"] = rd["flair_id"]
    req = {"teamId": team, "title": data["text"][:100], "postDate": dt.datetime.now(dt.timezone.utc).isoformat(),
           "status": "SCHEDULED", "socialAccountTypes": ["REDDIT"], "data": {"REDDIT": data},
           "referenceKey": p["id"][:128]}
    if first:
        req["firstComment"] = {"REDDIT": first[:10000]}
    post = bs("POST", "/post", json=req)
    for _ in range(30):  # bundle.social publishes within a minute or two
        st = post.get("status")
        if st == "POSTED":
            ext = json.dumps(post.get("externalData") or {})
            link = re.search(r"https://(?:www\.)?reddit\.com/[^\"]+", ext)
            return {"post_id": post["id"], "sr": sr, "url": link.group(0) if link else None}
        if st in ("ERROR", "DELETED"):
            raise RuntimeError(f"Reddit post failed: {str(post.get('error') or post.get('errors') or post)[:400]}")
        time.sleep(8)
        post = bs("GET", f"/post/{post['id']}")
    return {"post_id": post["id"], "sr": sr, "note": f"still {post.get('status')}"}

def reddit_room(q, p, ch, now):
    """Reddit is easy to over-post: per-channel weekly cap and minimum gap, plus the 20-a-month plan limit."""
    real = [o for o in q["posts"] if o["status"] == "posted" and not o.get("dry_run")
            and CFG["channels"].get(o["channel"], {}).get("platform") == "reddit" and o.get("posted_at")]
    ago = lambda o: (now - dt.datetime.fromisoformat(o["posted_at"])).total_seconds() / 3600
    if sum(ago(o) < 24 * 30 for o in real) >= REDDIT_MONTHLY_CAP:
        return "monthly Reddit limit (20) reached"
    mine = [o for o in real if o["channel"] == p["channel"]]
    if sum(ago(o) < 24 * 7 for o in mine) >= ch.get("weekly_cap", 2):
        return "weekly Reddit cap reached"
    if any(ago(o) < ch.get("min_gap_hours", 48) for o in mine):
        return "too soon after the last Reddit post"
    return None


def reddit_connect(ch, team_id):
    """Link a Reddit channel to the bundle.social team holding the Reddit account; go live (one test post for the
    first channel on that account, none for the others)."""
    c = CFG["channels"][ch]
    team = bs("GET", f"/team/{team_id}")
    acct = next((a for a in team.get("socialAccounts") or [] if a["type"] == "REDDIT" and not a.get("deletedAt")), None)
    if not acct:
        raise RuntimeError(f"bundle.social team '{team.get('name')}' has no Reddit account connected yet")
    user = acct.get("username") or acct.get("userUsername")
    set_config(ch, bundle_team=team["id"], reddit_user=user, sr=f"u/{user}")
    log("connected", channel=ch, reddit_user=user)
    twin = next((k for k, o in CFG["channels"].items() if k != ch and o.get("platform") == "reddit"
                 and o.get("bundle_team") == team["id"] and o.get("live_since")), None)
    if twin and c.get("go_live_after_test"):
        set_config(ch, dry_run=False, go_live_after_test=None, live_since=dt.datetime.now(TZ).isoformat(timespec="seconds"))
        log("live", channel=ch, via=twin)
    elif c.get("go_live_after_test"):
        golive(ch)

def reddit_autoconnect():
    """Every 10-minute run: Reddit channels with a bundle_team but no account yet connect themselves as soon as the
    BUNDLE_SOCIAL_API_KEY secret exists and a Reddit account is linked in that team (checked at most hourly)."""
    if not os.environ.get("BUNDLE_SOCIAL_API_KEY"):
        return
    st = HERE / "creator" / "_reddit_check.txt"
    if st.exists() and time.time() - float(st.read_text() or 0) < 3600:
        return
    st.parent.mkdir(exist_ok=True); st.write_text(str(time.time()))
    for ch, c in sorted(CFG["channels"].items(), key=lambda kv: kv[1].get("app") != "Overload"):  # Overload first: one test post only
        if c.get("platform") == "reddit" and c.get("bundle_team") and not c.get("reddit_user"):
            try:
                reddit_connect(ch, c["bundle_team"])
            except (RuntimeError, SystemExit) as e:
                log("reddit_waiting", channel=ch, why=str(e)[:300]); break
        elif c.get("platform") == "reddit" and c.get("bundle_team"):
            # Reddit lets a Google sign-up rename its account once: follow the new username
            try:
                acct = next((a for a in bs("GET", f"/team/{c['bundle_team']}").get("socialAccounts") or []
                             if a["type"] == "REDDIT" and not a.get("deletedAt")), None)
            except RuntimeError as e:
                log("reddit_check_error", channel=ch, error=str(e)[:200]); continue
            user = acct and (acct.get("username") or acct.get("userUsername"))
            if user and user != c.get("reddit_user"):
                set_config(ch, reddit_user=user, sr=f"u/{user}")
                log("reddit_renamed", channel=ch, reddit_user=user)


# ---------- run ----------
def already_posted(q, p):
    def key(o):  # text posts (Reddit) have no media: compare titles instead
        return (o["channel"], tuple(o["media"]) or ((o.get("reddit") or {}).get("title") or o.get("title") or o["id"],))
    return any(o is not p and o["status"] == "posted" and key(o) == key(p) for o in q["posts"])

def run(args):
    q = load_queue(); now = dt.datetime.now(TZ)
    if CFG.get("paused"):
        print("paused in config.json"); return
    tiktok_handoff_check()
    try:
        reddit_autoconnect()
    except Exception as e:  # noqa: BLE001
        log("reddit_autoconnect_error", error=str(e)[:300])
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
        if ch.get("buffer_until") and due <= dt.datetime.fromisoformat(ch["buffer_until"]):
            p.update(status="skipped", error="posted by Buffer (queued there before the Post HQ handoff)"); continue
        if ch["platform"] == "tiktok" and p.get("buffer_post"):
            p.update(status="skipped", error="scheduled in Buffer (buffer_post); posting it here too would double it"); continue
        if ch["platform"] == "tiktok" and ch.get("require_approval") and not p.get("tiktok"):
            p.update(status="skipped", error="not approved on the posting screen (compose.html)"); continue
        if ch.get("blackout") and in_blackout(ch["blackout"], due):
            p.update(status="skipped", error=f"inside {ch['blackout']} blackout"); log("skipped", id=p["id"], why="blackout"); continue
        if already_posted(q, p):
            p.update(status="skipped", error="same media already posted on this channel"); continue
        today = sum(1 for o in q["posts"] if o["channel"] == p["channel"] and o["status"] == "posted"
                    and o.get("posted_at", "")[:10] == now.date().isoformat())
        if today >= ch.get("daily_cap", 99):
            continue  # try again next run / tomorrow
        if ch["platform"] == "reddit" and not (ch.get("dry_run") or args.dry):
            why = reddit_room(q, p, ch, now)
            if why:
                if p.get("mirror_of"):
                    p.update(status="skipped", error=why)
                elif (now - due).total_seconds() < 5 * 3600:
                    continue  # its own post: wait for room (missed after 6 h)
                else:
                    p.update(status="skipped", error=why)
                continue
        if (now - due).total_seconds() > 6 * 3600:
            p.update(status="missed", error="more than 6 h late"); log("missed", id=p["id"]); continue
        if ch.get("dry_run") or args.dry:
            p.update(status="posted", posted_at=now.isoformat(timespec="seconds"), dry_run=True, result={"note": "dry run"})
            log("dry_run_post", id=p["id"], channel=p["channel"], kind=p["kind"], media=len(p["media"]))
            continue
        tokens = tokens if tokens is not None else load_tokens()
        try:
            res = {"tiktok": tt_post, "facebook": fb_post, "instagram": ig_post, "reddit": rd_post}[ch["platform"]](p["channel"], p, tokens)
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
            elif c["platform"] == "facebook":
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
                                "scope": r.get("scope"), "connected_at": time.time()}
    elif c["platform"] == "reddit":
        reddit_connect(args.channel, (args.code or c.get("bundle_team") or "").strip())
        return
    elif (args.fb_token or "").startswith("from:"):
        # Reuse the Page token another connected channel already holds for the same Facebook Page
        # (e.g. code "from:overload-facebook" connects overload-instagram without a new Explorer token).
        src = args.fb_token[5:].strip()
        s = tokens.get(src)
        if not s or "page_token" not in s:
            raise SystemExit(f"{src} has no saved Facebook Page token to reuse; connect with a Graph API Explorer token instead")
        if CFG["channels"].get(src, {}).get("page_name") != c["page_name"]:
            raise SystemExit(f"{src} is connected to a different Facebook Page than '{c['page_name']}'")
        page = requests.get(f"{FB}/{s['page_id']}", timeout=30, params={"fields": "id,name", "access_token": s["page_token"]}).json()
        if page.get("id") != s["page_id"]:
            raise SystemExit(f"The saved {src} Page token no longer works: {page.get('error', page)}")
        tokens[args.channel] = {"page_id": s["page_id"], "page_token": s["page_token"]}
        if c["platform"] == "instagram":
            r = requests.get(f"{FB}/{s['page_id']}", timeout=30, params={
                "fields": "instagram_business_account{id,username}", "access_token": s["page_token"]}).json()
            acct = r.get("instagram_business_account")
            if not acct:
                raise SystemExit(f"No Instagram Business/Creator account is linked to the '{c['page_name']}' Facebook Page "
                                 f"(or the saved token lacks instagram_basic): {r.get('error', r)}")
            tokens[args.channel].update(ig_id=acct["id"], ig_username=acct.get("username"))
            # Publishing check without posting: this endpoint needs instagram_content_publish.
            chk = requests.get(f"{FB}/{acct['id']}/content_publishing_limit", timeout=30, params={
                "fields": "config,quota_usage", "access_token": s["page_token"]}).json()
            ok = "data" in chk
            print("publish_check", "ok" if ok else chk.get("error", chk))
            log("publish_check", channel=args.channel, ok=ok, username=acct.get("username"),
                error=None if ok else str(chk.get("error", chk))[:300])
    else:
        long = requests.get(f"{FB}/oauth/access_token", timeout=30, params={
            "grant_type": "fb_exchange_token", "client_id": os.environ["META_APP_ID"],
            "client_secret": os.environ["META_APP_SECRET"], "fb_exchange_token": args.fb_token}).json()
        pages = requests.get(f"{FB}/me/accounts", timeout=30, params={"access_token": long["access_token"]}).json()
        page = next((x for x in pages.get("data", []) if x["name"] == c["page_name"]), None)
        if not page and c.get("page_id"):  # Pages reached through a business portfolio are missing from me/accounts
            r = requests.get(f"{FB}/{c['page_id']}", timeout=30, params={
                "fields": "id,name,access_token", "access_token": long["access_token"]}).json()
            page = r if r.get("access_token") else None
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
    if c.get("go_live_after_test"):
        golive(args.channel, tokens)


# ---------- TikTok posting screen (poster/compose.html) ----------
# The page dispatches this workflow with action creator / publish / approve and a request id, waits for the run,
# then reads poster/creator/<channel>.json or poster/publish/<request>.json from the repo.
def _out(path, data):
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")

def creator(args):
    tokens = load_tokens()
    info = tt_creator(args.channel, tokens)
    keep = ("creator_nickname", "creator_username", "creator_avatar_url", "privacy_level_options", "comment_disabled",
            "duet_disabled", "stitch_disabled", "max_video_post_duration_sec")
    _out(HERE / "creator" / f"{args.channel}.json", {**{k: info.get(k) for k in keep}, "channel": args.channel,
         "request": args.request, "fetched_at": dt.datetime.now(TZ).isoformat(timespec="seconds")})
    log("creator_info", channel=args.channel, nickname=info.get("creator_nickname"))

def _options(args):
    o = json.loads(args.options or "{}")
    allowed = {"id", "privacy", "allow_comment", "allow_duet", "allow_stitch", "brand_organic", "brand_content", "title", "caption", "duration", "revoke"}
    return {k: v for k, v in o.items() if k in allowed}

def publish(args):
    """Post one queued item to TikTok now, with the settings the creator picked on the posting screen."""
    out = HERE / "publish" / f"{args.request or 'manual'}.json"
    o = _options(args)
    rec = {"request": args.request, "channel": args.channel, "id": o.get("id"), "status": "started",
           "at": dt.datetime.now(TZ).isoformat(timespec="seconds")}
    try:
        ch = CFG["channels"][args.channel]
        if ch["platform"] != "tiktok":
            raise RuntimeError("the posting screen is for TikTok channels")
        if ch.get("blackout") and in_blackout(ch["blackout"], dt.datetime.now(TZ)):
            raise RuntimeError("Sabbath pause is on (Friday sundown to Saturday sundown); try again after sundown Saturday")
        q = load_queue()
        p = next((x for x in q["posts"] if x["id"] == o.get("id") and x["channel"] == args.channel), None)
        if not p:
            raise RuntimeError(f"{o.get('id')} is not in the {args.channel} queue")
        p = {**p, **{k: o[k] for k in ("caption", "title", "duration") if o.get(k)}}
        res = tt_post(args.channel, p, load_tokens(), o)
        rec.update(status="posted" if res.get("post_id") or res.get("privacy") == "SELF_ONLY" else "processing", result=res)
        # remember it so the scheduler never posts the same media to this channel again
        st = json.loads(STATE.read_text()) if STATE.exists() else {}
        st[p["id"]] = {"status": "posted", "posted_at": dt.datetime.now(TZ).isoformat(timespec="seconds"),
                       "result": {**res, "via": "compose"}}
        STATE.write_text(json.dumps(st, indent=1, ensure_ascii=False) + "\n")
        log("posted", id=p["id"], channel=args.channel, via="compose", **res)
    except Exception as e:  # noqa: BLE001
        rec.update(status="failed", error=str(e)[:500])
        log("error", id=o.get("id"), channel=args.channel, via="compose", error=rec["error"])
    rec["done_at"] = dt.datetime.now(TZ).isoformat(timespec="seconds")
    _out(out, rec)
    if rec["status"] == "failed":
        raise SystemExit(rec["error"])

def approve(args):
    """Save the creator's TikTok settings for a queued post; the scheduler posts it at its time with exactly these."""
    o = _options(args)
    ap = json.loads(APPROVALS.read_text()) if APPROVALS.exists() else {}
    if o.get("revoke"):
        ap.pop(o["id"], None)
    else:
        if not o.get("privacy"):
            raise SystemExit("pick who can view the post first")
        ap[o["id"]] = {**{k: v for k, v in o.items() if k != "id"}, "channel": args.channel,
                       "approved_at": dt.datetime.now(TZ).isoformat(timespec="seconds")}
    APPROVALS.write_text(json.dumps(ap, indent=1, ensure_ascii=False) + "\n")
    _out(HERE / "publish" / f"{args.request or 'manual'}.json",
         {"request": args.request, "channel": args.channel, "id": o.get("id"), "status": "approved"})
    log("approved", id=o.get("id"), channel=args.channel)


# ---------- go live after a test post (Facebook / Instagram) ----------
def set_config(ch, **changes):
    """Edit one channel in config.json (the workflow commits it). A value of None removes the key."""
    raw = json.loads((HERE / "config.json").read_text())
    c = raw["channels"][ch]
    for k, v in changes.items():
        if v is None:
            c.pop(k, None)
        else:
            c[k] = v
    (HERE / "config.json").write_text(json.dumps(raw, indent=1, ensure_ascii=False) + "\n")
    CFG["channels"][ch] = c

BUFFER_DRAIN_DAYS = 9  # the daily tasks fill Buffer 8 days ahead; Buffer keeps everything it already has

def tiktok_public_ok(ch, tokens):
    """Will TikTok accept a PUBLIC post from this app on this account? Returns (ok, why).
    creator_info can't tell: its privacy options follow the account's own setting (a public account lists
    PUBLIC_TO_EVERYONE even when the app is unaudited). So start a public post and never upload the video:
    an unaudited app is refused here, and an unfinished upload publishes nothing."""
    opts = tt_creator(ch, tokens).get("privacy_level_options") or []
    if "PUBLIC_TO_EVERYONE" not in opts:
        return False, f"TikTok allows only {opts} on this account"
    size = 1_000_000
    try:
        tt_call(tt_tokens(ch, tokens), "/post/publish/video/init/", {
            "post_info": {"title": "", "privacy_level": "PUBLIC_TO_EVERYONE", "disable_comment": False,
                          "disable_duet": False, "disable_stitch": False},
            "source_info": {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": size, "total_chunk_count": 1}})
    except RuntimeError as e:
        if "unaudited_client" in str(e):
            return False, "Content Posting API audit not passed yet (TikTok refuses public posts from this app)"
        raise
    return True, ""

def tiktok_golive(ch, tokens):
    """Hand a connected TikTok channel from Buffer to Post HQ, once TikTok accepts public posts from the app.
    Until the Content Posting API audit passes, the channel stays on Buffer."""
    ok, why = tiktok_public_ok(ch, tokens)
    if not ok:
        if CFG["channels"][ch].get("tiktok_audit") != "pending":
            set_config(ch, tiktok_audit="pending")
        log("golive_waiting", channel=ch, why=why)
        return False
    now = dt.datetime.now(TZ)
    until = (now + dt.timedelta(days=BUFFER_DRAIN_DAYS)).replace(hour=23, minute=59, second=0, microsecond=0)
    set_config(ch, enabled=True, dry_run=False, handled_by=None, require_approval=None, go_live_after_test=None,
               tiktok_audit="passed", buffer_until=until.isoformat(), live_since=now.isoformat(timespec="seconds"),
               note=f"Post HQ posts this TikTok from {until:%b %d}; Buffer posts what it already had queued until then.")
    log("live", channel=ch, buffer_until=until.isoformat())
    return True

def tiktok_handoff_check():
    """Every 6 hours: connected TikTok channels still on Buffer go live as soon as TikTok's audit passes."""
    st = HERE / "creator" / "_handoff_check.txt"
    if st.exists() and time.time() - float(st.read_text() or 0) < 6 * 3600:
        return
    waiting = [k for k, c in CFG["channels"].items() if c["platform"] == "tiktok" and c.get("go_live_after_test")]
    if not waiting or not TOKENS.exists():
        return
    tokens = load_tokens()
    for ch in waiting:
        if tokens.get(ch, {}).get("connected_at"):  # only tokens from the approved production app (not the Dec 14 sandbox)
            try:
                tiktok_golive(ch, tokens)
            except Exception as e:  # noqa: BLE001
                log("golive_error", channel=ch, error=str(e)[:300])
    st.parent.mkdir(exist_ok=True); st.write_text(str(time.time()))

def golive(ch, tokens=None):
    """Publish one real post now (the next upcoming approved carousel for this app); if it works, switch the channel
    from dry run to live and hand it over from Buffer to Post HQ."""
    c = CFG["channels"][ch]
    if c["platform"] == "tiktok":
        return tiktok_golive(ch, tokens or load_tokens())
    now = dt.datetime.now(TZ)
    if c.get("blackout") and in_blackout(c["blackout"], now):
        log("golive_waiting", channel=ch, why="Sabbath pause; run the workflow with action test after sundown Saturday")
        return
    tokens = tokens or load_tokens()
    q = load_queue()
    upcoming = [p for p in q["posts"] if p["status"] == "scheduled" and p["due"] > now.isoformat()
                and CFG["channels"].get(p["channel"], {}).get("app") == c["app"]]
    pick = next((p for p in upcoming if p["channel"] == ch and (p["kind"] == "photos" or c["platform"] == "reddit")), None)  # its own post, if any
    if not pick:  # otherwise the app's next TikTok carousel, posted to this channel too
        tts = [p for p in upcoming if CFG["channels"][p["channel"]]["platform"] == "tiktok"
               and p["kind"] in c.get("kinds", ["video", "photos"])]
        # a carousel if the channel takes them, otherwise the next video (Reel Talk is video only)
        src = next((p for p in tts if p["kind"] == "photos"), None) or next(iter(tts), None)
        if not src:
            raise SystemExit(f"no upcoming {c['app']} TikTok post to use as the test post")
        pick = {**src, "id": f"{src['id']}@{ch}", "channel": ch, "mirror_of": src["id"], "caption": add_cta(src["caption"], c.get("cta"))}
        q["posts"].append(pick)
    if already_posted(q, pick):
        raise SystemExit(f"{pick['id']} is already posted on {ch}")
    try:
        res = {"facebook": fb_post, "instagram": ig_post, "reddit": rd_post}[c["platform"]](ch, pick, tokens)
    except Exception as e:  # noqa: BLE001
        log("golive_failed", channel=ch, id=pick["id"], error=str(e)[:400])
        raise SystemExit(f"Test post on {ch} failed, channel stays in dry run: {e}")
    pick.update(status="posted", posted_at=dt.datetime.now(TZ).isoformat(timespec="seconds"), result={**res, "test": True})
    save_state(q)
    set_config(ch, dry_run=False, enabled=True, handled_by=None, go_live_after_test=None,
               live_since=dt.datetime.now(TZ).isoformat(timespec="seconds"))
    log("live", channel=ch, test_id=pick["id"], **res)

def test(args):
    golive(args.channel)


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
    for name in ("creator", "publish", "approve", "test"):
        x = sub.add_parser(name); x.add_argument("channel")
        x.add_argument("--options", default="{}"); x.add_argument("--request", default="")
    args = ap.parse_args()
    {"run": run, "metrics": metrics, "besttimes": besttimes, "connect": connect, "add": add, "status": status,
     "creator": creator, "publish": publish, "approve": approve, "test": test}[args.cmd](args)


if __name__ == "__main__":
    main()
