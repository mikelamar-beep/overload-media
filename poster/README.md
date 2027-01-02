# Post HQ

## HARD RULE: never post a TikTok without sound (Mike, Dec 13, 2026)
Every TikTok, on every account (Overload, Haystack, Reel Talk and any new one), must be a video with an audible audio track. TikTok photo-mode carousels sent through Buffer go out SILENT, so never post images to a TikTok channel. Render every carousel to a video with music first: `python3 tools/carousel_to_video.py <slide_dir> <music> <slide_dir>.mp4` (Haystack: Mixkit tracks from `haystack/library.json`, `--start 8 --sec 3.0`; Overload: audio of `batch1/*.mp4`, `--sec 2.6`). The script refuses to keep a silent file. Before queueing, confirm Buffer's upload_asset result shows an `audioCodec`. Instagram/Facebook carousels can stay as images.


Mike's own social scheduler for **Overload, Haystack and Reel Talk**. It works alongside Buffer and covers only what Buffer doesn't, so nothing is posted twice: Buffer posts the three TikToks (and the Haystack Facebook Page until Post HQ's test post on it works); Post HQ posts the Instagram accounts (Overload, Haystack, Reel Talk), the Overload Facebook Page and any other channel Buffer lacks. Channels Buffer handles carry `"handled_by": "buffer"` in `config.json`; the engine skips them, but their queue entries still feed the Instagram mirrors. It runs free on GitHub Actions every 10 minutes, posts straight to TikTok, Instagram and Facebook through their official APIs, and is fed by Claude's daily content tasks. Every TikTok post is mirrored to the app's Instagram as a Reel or carousel (Reel Talk: Reels only).

- Dashboard: https://claude.ai/artifact/FrxnswaeKCMxazf3XG2oSx (rebuilt daily by the "Post HQ dashboard refresh" scheduled task)
- Engine: `poster/engine.py` · workflow: `.github/workflows/poster.yml` · queue: `poster/queue.json` (Claude writes) · results: `poster/state.json` (engine writes) · settings: `poster/config.json`

## What it takes from the best tools

| Feature | Borrowed from | How Post HQ does it |
|---|---|---|
| One post to many networks (TikTok → Instagram) | Buffer, Later, Publer | `mirror_to` in config: each TikTok post is also published to the app's Instagram |
| Posting slots per channel, auto-fill the next open slot | Buffer | `slots` per channel in config; Claude's tasks fill open slots 8 days ahead |
| Visual week calendar, preview of each post | Later | Dashboard calendar plus slide thumbnails |
| Analytics, best time to post | Metricool, Hootsuite | Hourly metrics pull (TikTok video.list, Facebook insights) and a weekday-by-hour heatmap (`besttimes.json`) |
| Bulk scheduling from a batch | Publer | Claude queues a whole batch at once (`engine.py add`, or writing `queue.json`) |
| Evergreen recycling of top posts | SocialBee, Publer | `recycle` in config (off for TikTok, where duplicates hurt reach) |
| Retries and failure alerts | Buffer, Hootsuite | 3 tries, 15 minutes apart; then a GitHub issue (GitHub emails Mike) |
| First comment with a link | Buffer, Later | `first_comment` on Facebook posts |
| AI label and branded-content flags | TikTok-native tools | `ai` / `brand_organic` per post |
| Agent/API access | Postiz, Blotato | It's Claude-native: the queue is a file Claude writes |
| Things none of them do | Post HQ | Sabbath blackout from Friday sundown (Eastern) to Saturday sundown (Pacific), computed daily; never posts the same media twice on a channel; daily caps per account; hook and angle leaderboard tied to the content pipeline; dry-run rehearsal mode |

## Setup (Mike, about 30 minutes; everything else is automated)

0. **Turn on GitHub Actions** (the repo has never run a workflow, so Actions looks switched off): https://github.com/mikelamar-beep/overload-media/settings/actions → "Allow all actions and reusable workflows", and under "Workflow permissions" pick "Read and write permissions" → Save. Then open https://github.com/mikelamar-beep/overload-media/actions and click "I understand my workflows, go ahead and enable them" if GitHub shows that button. (Public repos get unlimited free Actions minutes.)
1. **Turn on GitHub Pages** so TikTok and Facebook can pull media: https://github.com/mikelamar-beep/overload-media/settings/pages → Source "Deploy from a branch" → Branch `main`, folder `/ (root)` → Save.
2. **Add secrets** at https://github.com/mikelamar-beep/overload-media/settings/secrets/actions → "New repository secret":
   - `POSTER_KEY`: any long password (16+ characters) you make up. It encrypts the account tokens.
   - `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`: from step 3.
   - `META_APP_ID`, `META_APP_SECRET`: from step 4.
3. **TikTok developer app** at https://developers.tiktok.com/apps (log in with the Overload brand Gmail or your own):
   - Create an app. Products: **Login Kit** and **Content Posting API** (turn on **Direct Post**). Scopes: `user.info.basic`, `video.publish`, `video.list`.
   - Redirect URI: `https://mikelamar-beep.github.io/overload-media/poster/connect.html`
   - URL properties: verify the URL prefix `https://mikelamar-beep.github.io/overload-media/`. TikTok gives you a small file; send it to Claude to add to the repo.
   - Submit the app for review, then the **Content Posting API audit**. Until the audit passes, TikTok makes every API post private ("only me"). Claude will write the audit answers; the audit also wants a short screen recording of the posting flow.
4. **Meta app** at https://developers.facebook.com/apps → Create app → "Other" → Business. Add **Facebook Login for Business**. Privacy policy URL: `https://haystacksda.com/privacy` (or the Overload site). Switch the app to **Live**. You don't need App Review to post to Pages you manage.
   - Add the **Instagram** product too (Instagram API with Facebook Login).
   - Instagram accounts: each app's Instagram must be a **Professional (Business or Creator)** account linked to that app's Facebook Page (Instagram app → Settings → Account type and tools; then on the Facebook Page: Settings → Linked accounts → Instagram). Reel Talk needs its own Facebook Page named "Reel Talk" for this.
   - Get a token: https://developers.facebook.com/tools/explorer → your app → permissions `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `publish_video`, `instagram_basic`, `instagram_content_publish`, `instagram_manage_insights`, `business_management` → Generate Access Token → choose all the Pages.
5. **Connect accounts**:
   - TikTok: open https://mikelamar-beep.github.io/overload-media/poster/connect.html, enter the client key, pick the account, authorize while logged into that TikTok account, then run the workflow with the code it shows (or paste the code to Claude).
   - Facebook and Instagram: run https://github.com/mikelamar-beep/overload-media/actions/workflows/poster.yml → Run workflow → action `connect`, channel `haystack-facebook`, code = the Explorer token. Repeat with channel `overload-instagram`, `haystack-instagram` and `reeltalk-instagram` (same token works for all; or just paste the token to Claude). To connect an Instagram channel from a Facebook channel already connected to the same Page, use code `from:<channel>` (e.g. `from:overload-facebook`); no new token needed.
6. **Go live**: tell Claude "go live on Post HQ". Claude switches each connected channel from dry run to live, clears the dry-run results, points the daily content tasks at Post HQ instead of Buffer, and you can cancel Buffer. Facebook and Instagram can go live right away (Meta needs no review to post to your own accounts); TikTok goes live once the audit passes (private posts before that would waste content).

## Haystack (Dec 13, 2026)
- **Instagram and Facebook go live by themselves.** `haystack-instagram` and `haystack-facebook` carry `"go_live_after_test": true`. Run the workflow with action `connect`, channel `haystack-facebook,haystack-instagram`, code = a Graph API Explorer token. After connecting, the engine publishes one real post on each (the next upcoming Haystack carousel, posted early; the scheduled copy is then skipped). If that works it sets `dry_run: false`, removes `handled_by` and adds `live_since` in config.json. If it fails, the channel stays in dry run and the error shows in the run log. Retry with action `test`. Inside the Sabbath pause it waits; run `test` after sundown Saturday.
- **Facebook hand-over:** once `haystack-facebook` is live, the Haystack daily task writes Facebook posts to queue.json (`hayfb-<id>`) instead of Buffer; posts already scheduled in Buffer still go out.
- **Instagram mirror:** the daily task adds every Haystack TikTok it schedules in Buffer to queue.json (`hay-<id>`, `buffer_post`), so each one is mirrored to Instagram. Carousels use the `.jpg` slides (Instagram needs JPEG).
- **TikTok stays on Buffer** until TikTok approves the Post HQ app. `haystack-tiktok` has `require_approval`: Post HQ only posts a TikTok with the creator's own settings from the posting screen.

## Status (Dec 14, 2026)
- haystack-facebook: LIVE on Post HQ (test post 1374489009090623_122111496459568786).
- haystack-instagram: parked (enabled false) until Haystack has an Instagram Professional account linked to the Haystack Page.
- haystack-tiktok: connected through the SANDBOX app (secrets TIKTOK_CLIENT_KEY/SECRET = sandbox key sbaw3v708gb9v015g6). Sandbox only posts "Only me" to a private account, so TikTok stays on Buffer.
- Production app submitted for TikTok review Dec 14 with scopes user.info.basic + video.publish (video.list dropped; connect.html requests only those two). Demo video = the posting flow on compose.html.
- WHEN TIKTOK APPROVES: replace the TIKTOK_CLIENT_KEY / TIKTOK_CLIENT_SECRET secrets with the PRODUCTION key (aw0rk1kk55r7q6vv) and secret, reconnect @haystackdatingapp on connect.html with the production key, then the Content Posting API audit (so posts can be public) before moving TikTok off Buffer.
- Posting screen GitHub key "Post HQ posting screen" expires Feb 12, 2027.

## TikTok posting screen (for TikTok's audit)
https://mikelamar-beep.github.io/overload-media/poster/compose.html follows TikTok's Direct Post rules: it fetches fresh creator info (nickname and avatar shown), offers only the privacy levels TikTok allows with no default, has Comment/Duet/Stitch off by default (greyed out if the creator disabled them; photo posts show Comment only), the commercial-content disclosure toggle (Your brand / Branded content, with the matching labels, and branded content can't be "Only me"), the Music Usage Confirmation (plus Branded Content Policy) consent right above the button, an editable title and caption, a preview, a confirm dialog, and the post status afterwards. "Approve for its scheduled time" saves the same choices in `poster/approvals.json` for the scheduler.
- How it talks to Post HQ: it starts the Post HQ workflow (actions `creator`, `publish`, `approve`) with a request id and reads the answer from `poster/creator/<channel>.json` or `poster/publish/<request>.json`. It needs a fine-grained GitHub key for this repository only (Actions: read and write; Contents: read), kept in that browser's storage.
- While the app is unaudited, TikTok only accepts posts to **private** accounts and only as "Only me".

## Running by hand
```
python3 poster/engine.py status                       # next posts, recent results
python3 poster/engine.py add --channel haystack-tiktok --due "2026-12-20 21:30" --kind photos \
   --media haystack/videos/batch-08/81-car-verses-waiting/slide-01.jpg ... --caption "..." --angle save
python3 poster/dashboard.py                           # rebuild the dashboard page
```
Media are repo paths (served from GitHub Pages) or full `https://` URLs. Reel Talk videos use their public URL on its site, e.g. `https://reeltalk-delta.vercel.app/social/<folder>/<file>.mp4`, so they aren't copied here; TikTok downloads the file and uploads it, Instagram fetches the URL. TikTok photo posts need JPEG/WebP (carousel.py writes .jpg twins); videos upload directly.

## Reel Talk (Dec 14, 2026)
- Facebook Page "Reel Talk" created (https://www.facebook.com/profile.php?id=61597782291321). Channel `reeltalk-facebook` is set up in dry run with `go_live_after_test`; it mirrors every `reeltalk-tiktok` queue entry as a Reel.
- Instagram: not created yet. Meta suspended the first account made from Business Suite (repeated failed "create new Instagram profile" attempts). Create it later on Mike's phone, switch it to Business, link it to the Reel Talk Page, then connect `reeltalk-instagram`.
- To connect: run the workflow with action `connect`, channel `reeltalk-facebook` (add `,reeltalk-instagram` once Instagram exists), code = a Graph API Explorer token for the Post HQ app that includes the Reel Talk Page. The test post is the next upcoming Reel Talk TikTok video (video-only channels fall back to videos).
- The Reel Talk daily task adds each Reel Talk TikTok to queue.json as `reeltalk-tiktok` (handled_by buffer, so Post HQ only uses it as the source for the Facebook/Instagram mirrors). Videos live in reeltalk/videos/.

## TikTok handoff from Buffer (Dec 17, 2026)

TikTok approved the Post HQ app on Dec 17, 2026. The three TikTok channels have `go_live_after_test: true`:

1. Mike puts the production Client key/secret in the repo secrets and connects each account on connect.html, then runs the `connect` action (or sends the code to Claude).
2. Every hour `run` calls creator_info for each connected TikTok channel. While TikTok offers only `SELF_ONLY` (Content Posting API audit not passed), the channel stays on Buffer (`tiktok_audit: pending`).
3. Once `PUBLIC_TO_EVERYONE` is offered, the channel goes live: `handled_by` is removed, `buffer_until` is set to the end of the day 9 days out. Buffer posts everything it already had queued up to then; Post HQ posts every queue entry due after it. No double posts, no gap.
4. The daily tasks read `poster/config.json`: slots at or before `buffer_until` (or any slot while `handled_by` is `buffer`) go to Buffer; later slots go only to `poster/queue.json`, with media committed to this repo (served by Pages).
5. TikTok carousels (`kind: photos`) are posted as the music video next to the slide folder (`<folder>.mp4`, from tools/carousel_to_video.py). No sound, no post.

Buffer can be cancelled once every TikTok channel is live and the latest `buffer_until` has passed.

## Overload Instagram (Dec 18, 2026)
- The Dec 13 connect worked but its save was lost to a push conflict (fixed Dec 14: failed saves now turn the run red, and runs are serialized). Every Overload Instagram post failed with "not connected" until it was reconnected on Dec 18 with code `from:overload-facebook`.

## Reddit (Dec 21, 2026)

Overload and Haystack only (Mike, Dec 21, 2026: Reel Talk is out of scope). Two parts: a **radar** that finds conversations where an app genuinely helps, and a **profile** Post HQ posts from to start conversations.

**Why it's built this way.** Reddit stopped handing out API keys (Responsible Builder Policy, Nov 2025; new requests closed Oct 31, 2026) and blocked logged-out `.json` in May 2026. So:
- Search is free: the radar reads each app's watched subreddits through the public Arctic Shift API (https://arctic-shift.photon-reddit.com), a Reddit archive that runs about 4 days behind live (Dec 2026), so leads are up to a week old. No key, no credits. If Arctic Shift is down it falls back to PullPush (https://api.pullpush.io), then subreddit RSS; when every source fails, radar.json `errors` says so (`warnings` and `sources` show which source answered). Dec 22, 2026: Arctic Shift returned HTTP 500 "Technical difficulties" for every sub, PullPush had no posts newer than 7 days, and Reddit RSS answers GitHub's runners with 429, so the radar found nothing until Arctic Shift recovers (the daily task then finds leads by web search). Since about Dec 27, 2026 Arctic Shift answers every API request with a 301 redirect to the same URL (a server-side loop behind Cloudflare; requests reports "Exceeded 30 redirects"), so the radar keeps failing until they fix it. By Dec 31, 2026 the redirect loop was gone but every request got HTTP 500 "Technical difficulties" again, so it looks like they are mid-repair. General web search doesn't surface fresh Reddit threads, Jan 1, 2027: still HTTP 500 from Arctic Shift; the RSS fallback now asks for all watched subs in one multireddit feed, but Reddit answers GitHub's runners with 404 (www) and 403 (old.reddit.com) even for a single request, so RSS is blocked by IP, not rate. Jan 2, 2027: Arctic Shift still HTTP 500; vidIQ credits out until Jan 14 and Apify's free monthly limit reached, so no leads that day. So the daily task uses vidIQ's Reddit search while free credits last (5 credits a search; 150 refill monthly). (If an `APIFY_TOKEN` secret is ever added it switches to Apify's site-wide search instead.)
- Posting runs through **bundle.social** (it holds an approved Reddit API app; free plan = 20 posts/month, API included). One founder Reddit account, shared by the three channels.
- **Replies in other people's threads are drafted, not auto-posted.** Automated promo comments are what Reddit's spam filters and subreddit mods ban accounts for (and Reddit now requires bot accounts to carry an "App" label). The daily Reddit task drafts a reply for each good lead; Mike posts it from the same account with one tap. Profile posts (and any subreddit Mike adds to `allowed_sr` after reading its rules) go out automatically.

**Radar** — `poster/reddit_radar.py`, `.github/workflows/reddit-radar.yml` (every 6 hours). Topics, queries and filter words per app live in `poster/reddit/topics.json`. New leads land in `poster/reddit/radar.json` with a 0–100 `fit` score (matches the app's words, asks for a recommendation, small/early thread). Lead `status`: `new` → `drafted` → `replied` / `skip`.

**Daily Reddit task** (Claude scheduled task "Post HQ Reddit radar + replies", ~6:50 AM ET): reads radar.json, picks at most 3 leads per app worth answering (a real question, under ~3 days old, sub allows mentioning tools), writes a reply that answers the question first and discloses "I built X" only where the sub allows it, saves them to `poster/reddit/replies/<date>.md`, marks the leads `drafted`, and keeps the profile posting queue stocked.

**Profile posting** — channels `overload-reddit` (2/week) and `haystack-reddit` (1/week, Sabbath blackout); 20 a month total (the free plan). Engine caps: `weekly_cap`, `min_gap_hours`, and the 20/month limit. Posts go only to `u/<account>` (set on connect) or a subreddit in the channel's `allowed_sr`; anything else is refused. Queue entry:
```json
{"id": "ovr-20261223", "channel": "overload-reddit", "due": "2026-12-23T12:10:00-05:00", "kind": "text", "media": [],
 "caption": "", "reddit": {"title": "What's your rule for adding weight week to week?", "body": "...", "sr": "u/<account>"}}
```
Video/photo entries (`kind` video/photos with `media`) post as a Reddit video; `reddit.body` then goes in the first comment.

**Setup (Mike, ~15 minutes):**
1. Reddit account for posting (one founder account for all three apps, e.g. a "Mike who builds apps" handle). Use it like a person for a few days (upvote, a couple of normal comments) before promoting anything; brand-new accounts get filtered.
2. bundle.social: account and team "Post HQ Reddit" already created (Dec 21, signed up with GitHub; API key "Post HQ GitHub" exists). Only step left there: Social accounts -> Reddit -> Connect, signed in as the Reddit account.
3. GitHub secret `BUNDLE_SOCIAL_API_KEY` at https://github.com/mikelamar-beep/overload-media/settings/secrets/actions. The radar needs nothing.
4. Connect: automatic. Post HQ checks hourly; once `BUNDLE_SOCIAL_API_KEY` is set and a Reddit account is connected in the bundle.social team (id `ad73a822-8ce0-476c-a315-f016aef61c04`, already in config.json), it links both channels, makes one test post on the profile (the queued Overload intro post) and goes live.

## TikTok audit is still needed (Dec 22, 2026)

All three TikToks are connected to the production app, but a real public post was refused with `unaudited_client_can_only_post_to_private_accounts`. `creator_info` listing `PUBLIC_TO_EVERYONE` only means the ACCOUNT is public; it does NOT mean the app passed the audit (that mistake switched the channels live on Dec 20 and 22). So every TikTok is back on Buffer (`handled_by: buffer`). Every 6 hours the engine starts a public post without uploading a video (`tiktok_public_ok`); when TikTok accepts it, the channel hands off by itself as described above. Don't cancel Buffer before that. Audit form: https://developers.tiktok.com/app/7718901235902056468/live.
