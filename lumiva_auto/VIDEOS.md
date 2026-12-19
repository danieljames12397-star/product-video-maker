# Lumiva supplier videos + new products (scheduled task, needs the owner's Mac)

Owner: Promise. Decided 2026-12-19: he downloads CJ supplier videos into a product folder on his Mac; this task edits and schedules them automatically. For every NEW product in the Square shop it checks CJ for videos and marks column V of the Lumiva sheet, so he knows which videos to download. Don't ask him questions; report in English, short.

## Places
- Mac folder: `/Users/user/Downloads/Lumiva_Videos/` with one sub-folder per product, named `NN_Product-Name` (NN = Lumiva number, the `#` column of the sheet = catalog.json key, e.g. `09_Starfish-Earrings`). Use the device tools (device_list_dir, device_bash, device_stage_files). If the Mac can't be reached (asleep/off/app closed), skip the video part this run and say so in one line; the next run catches up.
- Lumiva sheet: Google Sheet `1vXTfYA8S50ENwT26zHxwFOq5RD7FlGRg9LuWCA9em90`, tab `Products Found` (sheetId 1226641756): A `#`, B SKU, C Store title (= Square name), G CJ link, K–P image URLs, V `CJ videos (download from the CJ link in column G)`. Write V as `YES – N videos` / `YES – 1 video`, or leave it empty when CJ has none. Keep every cell's wrap set to CLIP. Never change other columns' values.
- Repo danieljames12397-star/product-video-maker: `lumiva_auto/catalog.json` (products), `lumiva_auto/videos_done.json` (processed video files), `lumiva_auto/clipvideo.py` (editor), `lumiva_auto/templates.json` (post formats).
- Make: Post Queue Loader 7485373 (input path), Zernio API Call 7514917, Square API Call 6961616. Post Queue data store 195844.

## A. New products (every run)
1. Square items: Make 6961616, url `/v2/catalog/search`, method POST, body `{"object_types":["ITEM"],"limit":100}`; compare ids with `square_id` in catalog.json. Also, on the first run (videos_done.json has `"first_run_done": false`), treat every product whose column V is empty as "to check".
2. For each new item: find its sheet row (column C equals the Square name, or the same product clearly). Take the CJ pid from column G (the part after `-p-` before `.html`). Call CJ `get_product_detail` with `pid` and `features: "enable_video"` (max 1 call per second; on "QPS limit" wait 2 s and retry). Count `productVideo` entries.
   - videos > 0: write V = `YES – N videos` (or `YES – 1 video`).
   - none: leave V empty.
3. Create its Mac folder `NN_Name` (letters, digits, hyphens) if it doesn't exist, even when there are no videos yet (he may find videos elsewhere).
4. Add it to catalog.json: product ("Lumiva – <short name>"), square_id, square_name, link (`https://lumiva-jewelry.square.site/product/<slug>/<square_id>`: take the slug the same way as the other entries; if unsure, open the shop page list via GA4 page paths or ask nothing and use Square's `ecom_uri` if present), tags (5 relevant hashtags), description (the Square description), variations_jpy, options. Photos: try downloading the sheet's image URLs on the Mac with device_bash curl into the scratch folder and stage them into `assets/lumiva/src/pNN_0X.jpg`; CJ's image host is blocked from the cloud. If that also fails, report "new product NN needs photos" so the posting task skips its carousels.
5. Commit and push catalog.json. The posting task (RUNBOOK.md) will then include the product.

## B. New videos (every run)
1. `device_list_dir` recursive on the folder. Video files: .mp4 .mov .m4v .webm. New = not in videos_done.json (key: `<folder>/<file name>|<size>`). Files directly in the root, or in a folder whose number doesn't match a catalog product: don't post; report them.
2. Stage the new files (device_stage_files, max 50 files / 500 MB per call). For each product with new clips:
   - Make a contact sheet of frames every 1 s (ffmpeg) and look at it with Read. Choose 3–6 segments of 2–5 s that show the jewellery clearly (on-model and close-ups first). Never keep frames with supplier logos, watermarks, Chinese text, prices or other shops' names: crop them away (`crop` in the job) or skip that part. Skip clips that show a different product or colour than the listing.
   - Write a job (see clipvideo.py docstring): hook = short, buyer-focused, different from that product's hooks in history.json; name and "About $X" price from catalog.json. Total 12–25 s.
   - `python3 lumiva_auto/clipvideo.py job.json` → `assets/videos/lumiva/clip-<NN>-<date>.mp4`. Check 3 frames (start, middle, end) with Read: text readable, nothing cut off, no supplier marks. With 6+ good clips for one product, make 2 different videos (different segments and hook).
3. Push, check every video URL returns 200.
4. Schedule each video (queue file `queue/lumiva-clips-<date>.json`, load with 7485373), keys `lumiva-clip-<NN>-<date>-<net>`:
   - Deco Dwelling TikTok: network `tiktok`, media_json = templates.json `tiktok_video_deco` with new content/description (hook, 3 ✓ facts, price + free tracked shipping, `Shop: <link>?utm_source=tiktok&utm_medium=social&utm_campaign=lumiva_clips&utm_content=clip<NN>`, hashtags), mediaItems video URL, scheduledFor = publish_at + 2 h. Time 21:00 JST.
   - @success_fuel_drive TikTok: network `threads` (Buffer route), media_json = templates.json `tiktok_video_success_buffer` with new text and assets [{"video":{"url":...}}] (utm_campaign=tiktok_success_fuel). Time 10:30 JST the next day.
   - Instagram Reel: network `ig_reel`, video_url, caption (hook + facts + "Shop link in the comments 👇" + hashtags), first_comment "Shop it here 👉 <link utm_source=instagram>". Facebook Reel: network `fb_reel`, video_url, title = product name, caption with the link (utm_source=facebook). Time 18:30 JST.
   - Spread: at most one clip video per day, never on a day that product already has a post on that account (check the Post Queue), starting from the first free day within the next 3 days.
5. Verify the records saved (read back), add the files to videos_done.json with the date and output video, commit and push.

## C. Report (SendUserMessage, max 5 lines)
New products checked (which have CJ videos → "download them into folder NN_…"), videos edited and scheduled (product, dates), files skipped and why, anything that needs him (photos for a new product, Mac unreachable for 2 runs in a row). If nothing new, send nothing.

## Never
Post a clip without checking its frames; invent product facts; delete or move his files on the Mac (read and create folders only); touch BASE/Etsy; put API keys in chat.
