# Lumiva auto-posting runbook (followed by the scheduled task, twice a week)

Goal: Lumiva Jewelry (Square shop lumiva-jewelry.square.site) always has posts scheduled at least 10 days ahead **on each network separately** (Facebook, Instagram, TikTok, Threads, and Pinterest on its own count; pins never count for the other four), with no failed posts left unfixed, without the owner having to ask or check.
The owner (Promise) talks in English. He does not want to be asked questions by this task: decide, fix, and report.

## Daily output this keeps up
- 1 carousel post a day at 10:00 JST on Instagram, Facebook and Threads (10 square slides), and the same post on the Deco Dwelling TikTok at 08:00 JST **as a short video with music** (TikTok has been rejecting public photo posts since Dec 2026; keep `tiktok_mode: "video"` unless a Zernio check proves photo posts work again).
- Pinterest: exactly 3 Lumiva pins a day in total (13:30, 22:00, 03:00 JST = 04:30Z, 13:00Z, 18:00Z), counting pins already scheduled in Zernio that day (the Valentine pins run 1/day at 01:00Z, Jan 5–24 2027: on those days make only 2 new pins, at 13:00Z and 18:00Z).
- Never the same product twice on one day per channel; a product's carousel comes back at most once every 14 days; a product's pins at most once a day and at least 4 days apart.

## Fixed IDs (never put API keys in chat)
- Repo: danieljames12397-star/product-video-maker (push to `main` works; commit messages end with `Co-Authored-By: Claude <noreply@anthropic.com>`; push with `git -c push.negotiate=true push origin main`). If it is not cloned yet: use add_repo (access push), clone to /home/claude/product-video-maker.
- Make org 9362514, team 3242185. Data store "Post Queue" 195844 (5 MB limit; if size > 85 %, raise maxSizeMB, max 9).
- Make scenarios: 6949302 Post Queue Runner (posts due records every 30 min, do not edit); 7485373 Post Queue Loader (input `path` = `<commit sha>/<file>`); 7514916 Lumiva Pin Loader (input `path`, sends pins to Zernio and records them); 7514917 Zernio API Call (inputs url, method, body; returns status, body); 7485264 Failed Post Alert (ntfy, do not edit). 7194436 old Lumiva Pin Runner is OFF on purpose.
- Zernio: TikTok account 6af02036edbf0fab4ff9dd42 (deco_dwelling), Pinterest account 6af3c0514cfc629f31becf4f, Lumiva board 873065146453252547.
- Never delete Facebook connections in Make. Never use Firecrawl for BASE. Never use Metricool for posting.

## Each run, in this order

### 1. Health check and repair (always)
1. Zernio failures: run 7514917 with `https://zernio.com/api/v1/posts?status=failed&limit=50` (GET). For each failed post scheduled in the last 10 days:
   - "rejecting public photo posts" (TikTok): rebuild as a video: `python3 lumiva_auto/slideshow.py assets/lumiva/<key> assets/videos/lumiva/<key>.mp4`, push, then POST a new Zernio post (same content, video mediaItem, tiktokSettings without autoAddMusic/photoCoverIndex, scheduledFor = next free 08:00 or 20:00 JST within 2 days, never the same product twice in a day on that account), via 7514917 method post to `https://zernio.com/api/v1/posts`.
   - BASE (Deco Dwelling shop, decodwelling.base.shop links) TikTok photo posts that failed with the public-photo rejection: the owner chose to keep BASE as photo posts. Retry each once with `POST https://zernio.com/api/v1/posts/<id>/retry` if it failed less than 4 days ago. If TikTok still rejects it, leave it and only count it in the report ("TikTok still rejecting photo posts: N BASE posts waiting"). Never convert BASE posts to video. Etsy (etsy.com links) failed photo posts: rebuild as a video with `python3 lumiva_auto/slideshow.py --files <out.mp4> <n> <slide images...>` and re-create the post like the Lumiva case above.
   - Anything else: try `POST https://zernio.com/api/v1/posts/<id>/retry` once; if it fails again, fix the cause (image URL, title length, etc.) and re-create it.
2. Post Queue errors: list records (data_store_record_list, ALL pages: offset 0, 50, 100 ... up to `total`; save to files) and run `python3 lumiva_auto/status.py <pages...>`. For each `ERROR` (status `error` or `error_alerted`) from the last 10 days: fix the cause if visible in `result`, then requeue a copy with key `<old key>-r1` (status pending, publish_at = next 10:00 JST that has no post of that product) through a small queue file and the Loader.
3. Check that 6949302 ran successfully in the last 2 hours of due posts (scenario_execution_list); if it errored, inspect and fix.

### 2. Is a new batch needed?
Check each network on its own. `status.py` prints one line each for Facebook, Instagram, TikTok and Threads, with the number of waiting Lumiva posts on each of the next 10 days (JST) and the days that are MISSING. Count pins from the Zernio scheduled list (`posts?status=scheduled&platform=pinterest&limit=100`, Lumiva pins per day by the lumiva link).
- `status.py` says INCOMPLETE: load the missing pages and run it again. Never decide from some of the pages. Moved or edited posts keep their old place in the store, so the newest pages alone make a full week look empty (false alarm on 2027-01-01).
- Every network says OK for all 10 days: no new carousels are needed. Pins, `skipped` records, errors, Etsy/BASE posts and TikTok @success_fuel_drive posts do not count (`status.py` already leaves them out).
- Days at the end are MISSING on all four networks: build the next 7 days of carousels, starting on the first missing day.
- Only some networks or single days are MISSING: fill only those. Build that day's post, and before loading remove the records of networks that already have a post that day from the queue file. Never load a second 10:00 post for a network that has one.
- If any of the next 10 days has fewer than 3 Lumiva pins, fill the next 7 days up to 3 a day.
Otherwise skip to step 5.

### 3. Plan and build the batch
1. Read `lumiva_auto/catalog.json` (true facts from the Square listings), `history.json` (what was posted when) and `photo_notes.json`.
2. Check the products are still live: run Make 6961616 (Lumiva Square API Call) with url `/v2/catalog/search`, method `POST`, body `{"object_types":["ITEM"],"limit":100}` (result is large: save it to a file); compare `square_id` in catalog.json with `outputs.tool_output.body.objects[].id` (skip is_deleted or item_data.is_archived). Only post items that exist and are not archived. If Square has a product not in catalog.json, add it to the report as "new product needs photos" (do not post it yet).
3. If `lumiva_auto/focus.json` exists (written by the weekly funnel check), give its "more" products extra slots and its "less" products fewer, and follow its note. Then pick products: least recently posted first (history.json), seasonal ones first in season (Valentine items p20–p23 until Feb 12; Valentine words are banned by build.py after Feb 14).
4. Look at photos: `python3 lumiva_auto/photos.py <p> <p> ...` then open `lumiva_auto/review/photos.jpg` with Read. Follow photo_notes.json. Use photos that make the jewellery clear; on-model photos are best for covers and pins.
5. Write `lumiva_auto/plans/<batch>.json` (batch = first date, e.g. `2027-01-09`). Format (see build.py): 
   ```
   {"batch":"2027-01-09","tiktok_mode":"video",
    "posts":[{"key":"a0109","p":"05","date":"2027-01-09","hook":"...","desc":"one or two short sentences","bullets":["...","...","..."],
              "price":"About $15","name":"Sculpted Gold Statement Earrings","sub":"Half-Moon or Wavy Square",
              "cover":"c3","slides":[["c7","A: Half-Moon"],["c8","B: Wavy Square"],["s2","",{"zoom":[0.5,0.5,1.6]}], ... exactly 8],"end":"c1"}],
    "pins":[{"key":"a0109-p1","p":"05","when":"2027-01-09T04:30:00Z","style":"A","photo":"c3","title":"Chunky Gold Statement Earrings",
             "sub":"Half-Moon or Wavy Square","price":"About $15","pin_title":"SEO title, main keyword first, <=100 chars","keywords":"4 search phrases"}]}
   ```
   - Optional per post: `"slot":"evening"` = an extra post on a day that already has its 10:00 one (Facebook, Instagram, Threads 18:30 JST, TikTok 21:00 JST; really sent from 19:05 JST). `"no_promo":true` = leave out the WELCOME10 line; use it when the product costs less than the code's minimum order of ¥4,960.
   - Keys must be new (letters/digits/hyphens); use the batch date in them.
   - Hooks: short, scroll-stopping, about the buyer (gift, outfit, season, a question to comment on). Each hook different from that product's earlier hooks in history.json.
   - Facts ONLY from catalog.json (size, material, options, price). Price as "About $X" (USD, from the listing description). Never claim: never fades / tarnish-free / real or solid gold / hypoallergenic / reviews / discounts / scarcity. build.py blocks the common ones.
   - Pin styles: A (big photo + cream panel), B (two photos, needs `photo2`), C (dark top line `top`, e.g. "Gift idea under $20"). Rotate styles and use a photo not used in that product's recent pins. Pin titles target real searches (gift for her, outfit ideas, everyday gold jewelry, the product type).
6. Run `python3 lumiva_auto/build.py lumiva_auto/plans/<batch>.json`. Fix any PLAN ERROR and run again.
7. Open `lumiva_auto/review/<batch>.jpg` with Read and check every slide and pin: jewellery visible and not covered by text, no supplier codes/stamps, text not cut off or overlapping, price shown. Fix (other photo, `fix` box, `zoom`, `offset`) and rebuild until clean.

### 4. Upload, schedule, verify
1. `git add lumiva_auto assets/lumiva assets/pins assets/videos/lumiva queue && git commit && push`. Check every new image/video URL returns 200 (curl) before scheduling.
2. Run 7485373 with `path` = `<commit sha>/queue/lumiva-auto-<batch>-posts.json`.
3. Run 7514916 with `path` = `<commit sha>/queue/lumiva-auto-<batch>-pins.json`.
4. Verify: read the new records back (last pages of the data store) and compare with the queue files (every post record present, status pending, same publish_at; every pin status "zernio" with a "201 <id>" result). Then run `status.py` on all pages again: each of the four networks must show the new days filled. Re-run or fix anything missing. If the Loader fails with OutOfSpaceError, raise the data store size and run again.
5. `python3 lumiva_auto/record.py lumiva_auto/plans/<batch>.json`, commit and push history.json.

### 5. Report
Finish with 3–5 short lines: what was fixed, what was scheduled (dates), anything the owner must do (e.g. new product needs photos, a connection expired). Send it as a push notification only if the owner must do something or something could not be fixed; otherwise just end with the summary. Never claim a post went out unless Zernio/Make shows it.

## Phone alerts (owner's rule 2026-12-19)
The owner gets ntfy phone alerts for failures:
- Make "Failed Post Alert (ntfy, hourly)" (7485264) alerts every Post Queue record with status `error` from the last 48 h, then sets it to `error_alerted`. Treat `error_alerted` exactly like `error` (still needs fixing and requeueing).
- Make "Zernio Failed Post Alert (ntfy, hourly)" (7516063) alerts every Zernio post (TikTok, Pinterest) that failed in the last hour.
- Any failure inside a Claude task that stops a post or video (build fails, Make/CJ/ElevenLabs error you can't fix, queue load fails, verification shows a missing record): run Make on-demand scenario 7516069 "Phone Alert (ntfy)" with inputs `title` (short, e.g. "Lumiva video failed") and `message` (what failed, what you did, what the owner must do, if anything). One alert per problem per run; never for a normal run with nothing wrong.
