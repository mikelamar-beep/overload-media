# Post HQ

Mike's own social scheduler for **Overload, Haystack and Reel Talk**. It works alongside Buffer and covers only what Buffer doesn't, so nothing is posted twice: Buffer posts the three TikToks and the Haystack Facebook Page; Post HQ posts the Instagram accounts (Overload, Haystack, Reel Talk) and any other channel Buffer lacks. Channels Buffer handles carry `"handled_by": "buffer"` in `config.json`; the engine skips them, but their queue entries still feed the Instagram mirrors. It runs free on GitHub Actions every 10 minutes, posts straight to TikTok, Instagram and Facebook through their official APIs, and is fed by Claude's daily content tasks. Every TikTok post is mirrored to the app's Instagram as a Reel or carousel (Reel Talk: Reels only).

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
   - Facebook and Instagram: run https://github.com/mikelamar-beep/overload-media/actions/workflows/poster.yml → Run workflow → action `connect`, channel `haystack-facebook`, code = the Explorer token. Repeat with channel `overload-instagram`, `haystack-instagram` and `reeltalk-instagram` (same token works for all; or just paste the token to Claude).
6. **Go live**: tell Claude "go live on Post HQ". Claude switches each connected channel from dry run to live, clears the dry-run results, points the daily content tasks at Post HQ instead of Buffer, and you can cancel Buffer. Facebook and Instagram can go live right away (Meta needs no review to post to your own accounts); TikTok goes live once the audit passes (private posts before that would waste content).

## Running by hand
```
python3 poster/engine.py status                       # next posts, recent results
python3 poster/engine.py add --channel haystack-tiktok --due "2026-12-20 21:30" --kind photos \
   --media haystack/videos/batch-08/81-car-verses-waiting/slide-01.jpg ... --caption "..." --angle save
python3 poster/dashboard.py                           # rebuild the dashboard page
```
Media are repo paths (served from GitHub Pages) or full `https://` URLs. Reel Talk videos use their public URL on its site, e.g. `https://reeltalk-delta.vercel.app/social/<folder>/<file>.mp4`, so they aren't copied here; TikTok downloads the file and uploads it, Instagram fetches the URL. TikTok photo posts need JPEG/WebP (carousel.py writes .jpg twins); videos upload directly.
