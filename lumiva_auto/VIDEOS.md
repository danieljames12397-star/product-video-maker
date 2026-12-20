# Lumiva supplier videos + new products (scheduled cloud task)

Owner: Promise. Decided 2026-12-19: CJ supplier videos are downloaded AUTOMATICALLY by Make (no downloading by him, no Mac needed). For every NEW product in the Square shop this task checks CJ for videos, marks column V of the Lumiva sheet, gets the videos into the repo, edits and schedules them. Don't ask him questions; report in English, short.

## Places
- **Make scenario 7515758 "CJ video downloader (Lumiva)"** (on-demand; inputs `pid` = CJ product id, `nn` = 2-digit Lumiva number). It gets a CJ token (the owner's CJ API key is stored inside it; never read, print or change module 2), lists the product's CJ videos and saves each one to the repo as `assets/cj/<nn>/<videoId>.mp4` (outputs: token_status, videos_status, results). CJ often answers `videos_status` 1600200 "Too Many Requests, one ip limit 3 users" (Make's shared IPs): then wait 60 s and run it again, up to 4 tries; if it still fails, try again next run. CJ also limits new tokens: don't run it more than about once a minute. Files that already exist make GitHub answer 422: that's fine (already saved).
- CJ pids are in catalog.json (`cj_pid`, from column G of the sheet).
- Lumiva sheet: Google Sheet `1vXTfYA8S50ENwT26zHxwFOq5RD7FlGRg9LuWCA9em90`, tab `Products Found` (sheetId 1226641756): A `#`, B SKU, C Store title (= Square name), G CJ link, K–P image URLs, V `CJ videos (download from the CJ link in column G)`. Write V as `YES – N videos` / `YES – 1 video`, or leave it empty when CJ has none. Keep every cell's wrap set to CLIP. Never change other columns' values.
- Repo danieljames12397-star/product-video-maker: `lumiva_auto/catalog.json` (products), `lumiva_auto/videos_done.json` (processed video files), `lumiva_auto/clipvideo.py` (editor), `lumiva_auto/templates.json` (post formats).
- Make: Post Queue Loader 7485373 (input path), Zernio API Call 7514917, Square API Call 6961616. Post Queue data store 195844.

## A. New products (every run)
1. Square items: Make 6961616, url `/v2/catalog/search`, method POST, body `{"object_types":["ITEM"],"limit":100}`; compare ids with `square_id` in catalog.json. Also, on the first run (videos_done.json has `"first_run_done": false`), treat every product whose column V is empty as "to check".
2. For each new item: find its sheet row (column C equals the Square name, or the same product clearly). Take the CJ pid from column G (the part after `-p-` before `.html`). Call CJ `get_product_detail` with `pid` and `features: "enable_video"` (max 1 call per second; on "QPS limit" wait 2 s and retry). Count `productVideo` entries.
   - videos > 0: write V = `YES – N videos` (or `YES – 1 video`).
   - none: leave V empty.
3. If it has videos, run scenario 7515758 for it (see above) so its videos land in `assets/cj/<nn>/`.
4. Add it to catalog.json: product ("Lumiva – <short name>"), square_id, square_name, link (`https://lumiva-jewelry.square.site/product/<slug>/<square_id>`: take the slug the same way as the other entries; if unsure, open the shop page list via GA4 page paths or ask nothing and use Square's `ecom_uri` if present), tags (5 relevant hashtags), description (the Square description), variations_jpy, options. Photos: CJ's image host is blocked from the cloud; if the photos aren't in `assets/lumiva/src/`, report "new product NN needs photos" so the posting task skips its carousels (a Make HTTP→GitHub step like scenario 7515758 can be added later for photos).
5. Commit and push catalog.json. The posting task (RUNBOOK.md) will then include the product.

## B. New videos (every run)
1. `git pull`. Videos to process = files in `assets/cj/<nn>/` not listed in `lumiva_auto/videos_done.json` (key `<nn>/<file>`). First run (`first_run_done` false): for every product whose column V says YES, run scenario 7515758 (respecting the retry/wait rules) so the backlog is downloaded; then set first_run_done true. Process at most 2 products per run (oldest first) so posts are spread out. Also run 7515758 for every product listed in videos_done.json `pending_downloads` (same retry rules) and remove it from that list once its files land. `versions` in videos_done.json records the versions made per product; a product's used clips can be reused for its next version (different segments/hook/voice) once `next_version_not_before` has passed.
2. For each product with new clips (files are already local after git pull):
   - Make a contact sheet of frames every 1 s (ffmpeg) and look at it with Read. Choose 3–6 segments of 2–5 s that show the jewellery clearly (on-model and close-ups first). Never keep frames with supplier logos, watermarks, Chinese text, prices or other shops' names (crop them away with `crop` or skip that part). **Skip any frames showing a colour/variant the shop doesn't sell** (e.g. silver when catalog.json only offers gold) and anything that isn't this product.
   - Write a job (see clipvideo.py docstring): hook = short, buyer-focused, different from that product's hooks in history.json; name and "About $X" price from catalog.json. Total 12–25 s. If a clip has a person talking to camera (check by measuring loudness per second and, if loud and speech-like, transcribing a few seconds), set `"keep_audio": true` and use that clip's talking part so the voice is heard with the music quiet underneath; most CJ clips are muted or music-only, then leave it false.
   - `python3 lumiva_auto/clipvideo.py job.json` → `assets/videos/lumiva/clip-<NN>-<date>.mp4`. Check 3 frames (start, middle, end) with Read: text readable, nothing cut off, no supplier marks, no wrong colour. With 6+ good clips for one product, make 2 different videos (different segments and hook) and schedule them at least 5 days apart.
3. Push, check every video URL returns 200.
4. Schedule each video (queue file `queue/lumiva-clips-<date>.json`, load with 7485373), keys `lumiva-clip-<NN>-<date>-<net>`:
   - Deco Dwelling TikTok: network `tiktok`, media_json = templates.json `tiktok_video_deco` with new content/description (hook, 3 ✓ facts, price + free tracked shipping, `Shop: <link>?utm_source=tiktok&utm_medium=social&utm_campaign=lumiva_clips&utm_content=clip<NN>`, hashtags), mediaItems video URL, scheduledFor = publish_at + 2 h. Time 21:00 JST.
   - @success_fuel_drive TikTok: network `threads` (Buffer route), media_json = templates.json `tiktok_video_success_buffer` with new text and assets [{"video":{"url":...}}] (utm_campaign=tiktok_success_fuel). Time 10:30 JST the next day.
   - Instagram Reel: network `ig_reel`, video_url, caption (hook + facts + "Shop link in the comments 👇" + hashtags), first_comment "Shop it here 👉 <link utm_source=instagram>". Facebook Reel: network `fb_reel`, video_url, title = product name, caption with the link (utm_source=facebook). Time 18:30 JST.
   - Spread: at most one clip video per day, never on a day that product already has a post on that account (check the Post Queue), starting from the first free day within the next 3 days.
5. Verify the records saved (read back), add the source files to videos_done.json with the date and output video, commit and push.

## Captions on every video (owner's rule 2026-12-19)
Every clip video gets TikTok-style word-by-word captions (white text, dark outline, the word being spoken in gold), placed in the lower middle. Set `words` (and `words_offset`) in the clipvideo job:
- **AI voiceover:** `python3 lumiva_auto/align.py assets/voice/<key>.mp3 "<the exact script>" assets/voice/<key>.words.json` (offline; script tags like [excited] are dropped), then `"words": "assets/voice/<key>.words.json"`, offset 0.4 (default when `voiceover` is set).
- **Real person talking (`keep_audio`):** extract the edited speech (`ffmpeg -i <out.mp4> -vn -ac 1 /tmp/s.wav`) and run `python3 lumiva_auto/align.py /tmp/s.wav "" <words.json> --whisper` (needs faster-whisper and huggingface.co), set `words_offset: 0`, and render again. If whisper can't run, post it without word captions and say so in the report.
- Check 3 frames: captions readable, not over the hook box or end card, words match the voice.
- Music-only videos (no voice) get no word captions; the hook and end card carry the text.

## Voice and versions (owner's decision 2026-12-19)
- **Clip has a real person talking** (speech you can hear): keep it (`keep_audio: true`). **Never add an AI voiceover on top.**
- **No voice in the clips** (muted, music only, or near-silent: about -40 dB or quieter on the talking parts): add an **AI voiceover** that matches the scenes:
  1. Plan the segments first, then write a script whose lines follow the order of the shots (e.g. "Okay, I'm obsessed" over the model; "eighteen K gold plated, waterproof" over the close-up; price + "shipping is free" over the end card). 30–45 words for a 15–20 s video. Casual, first-person UGC tone, American English. Only facts from catalog.json (material, size, price, free tracked shipping); no "never fades", "hypoallergenic", reviews, discounts or scarcity. Say prices in words ("about eighteen dollars").
  2. ElevenLabs `creative_generate_speech`: model `eleven_v4`, voice "Emma - Natural UGC Storyteller" `khRJR4biCazcMtaSblGC` (vary with "Roxy" `a1OczCXSqtrzJryFHE6V` or "Bonnie" `bdnrgqVhA7BVIZlGQA4R` for other versions), `generations_count: 1` (never retry a generation call: each call is charged). Get the file link with `creative_get_flow_run_status`, download it with curl into `assets/voice/<key>.mp3`, push it, and pass it as `voiceover` in the job.
  3. If the download host is blocked or the ElevenLabs call fails: make the video music-only and say so in the report (don't route the download through Make).
- **Several versions per product:** from a product's clips make up to 3 different versions (different order and segments, different hook, different voiceover script/voice, different music track). Schedule them at least 5 days apart so the product keeps appearing on TikTok (both accounts), Instagram Reels and Facebook Reels without repeating the same video. Make the first version on the first run, the others on later runs (at most 2 new videos per run in total).

## C. Report (SendUserMessage, max 5 lines)
New products checked (which have CJ videos → "download them into folder NN_…"), videos edited and scheduled (product, dates), files skipped and why, anything that needs him (photos for a new product, CJ downloads failing 3 runs in a row). If nothing new, send nothing.

## Never
Post a clip without checking its frames; invent product facts; read or change the CJ key in Make module 2; touch BASE/Etsy; put API keys in chat.

## Phone alerts (owner's rule 2026-12-19)
The owner gets ntfy phone alerts for failures:
- Make "Failed Post Alert (ntfy, hourly)" (7485264) alerts every Post Queue record with status `error` from the last 48 h, then sets it to `error_alerted`. Treat `error_alerted` exactly like `error` (still needs fixing and requeueing).
- Make "Zernio Failed Post Alert (ntfy, hourly)" (7516063) alerts every Zernio post (TikTok, Pinterest) that failed in the last hour.
- Any failure inside a Claude task that stops a post or video (build fails, Make/CJ/ElevenLabs error you can't fix, queue load fails, verification shows a missing record): run Make on-demand scenario 7516069 "Phone Alert (ntfy)" with inputs `title` (short, e.g. "Lumiva video failed") and `message` (what failed, what you did, what the owner must do, if anything). One alert per problem per run; never for a normal run with nothing wrong.
