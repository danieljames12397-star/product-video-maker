# Lumiva weekly "where do buyers leave?" check (scheduled task, Mondays)

Owner: Promise. He asked (2026-12-19) for an automation that finds where visitors leave before buying and applies a countermeasure, instead of checking data himself. Do not ask him questions; report in English, short.

## IDs
- Google Analytics 4 property `properties/570800760` (manifold `analytics_get_report`, free). Events tracked: page_view, view_item, add_to_cart, begin_checkout, checkout_progress, purchase.
- Square via Make scenario 6961616 "Lumiva Square API Call" (inputs url, method, body; Square-Version header set). Location L7G62YAGF9DDY. Large results: save to file.
- Repo danieljames12397-star/product-video-maker (lumiva_auto/). Log: `lumiva_auto/experiments.json`. Backups of anything changed: `lumiva_auto/backups/`.
- Lumiva posting system: lumiva_auto/RUNBOOK.md (run by another task). This task may write `lumiva_auto/focus.json` to steer which products that task posts more.

## Steps
1. **Collect last 7 days and the 7 before** (GA4, both ranges in one call with compare dates):
   - Funnel: eventName x eventCount/totalUsers for page_view, view_item, add_to_cart, begin_checkout, purchase. **Filter country not_equals Japan** (the owner and Claude test from Japan; buyers are in the West).
   - Per product: pagePath (begins_with /product/) with screenPageViews, totalUsers, averageSessionDuration, and add_to_cart by pagePath if available (eventName filter + pagePath).
   - Sources: sessionSource/sessionCampaignName/sessionManualAdContent with sessions, engagementRate, averageSessionDuration.
   - Devices: deviceCategory with sessions and engagementRate.
   - Square: open (unpaid) orders and checkouts of the period: POST `/v2/orders/search` body `{"location_ids":["L7G62YAGF9DDY"],"query":{"filter":{"state_filter":{"states":["OPEN","COMPLETED"]},"date_time_filter":{"created_at":{"start_at":"<ISO>"}}}},"limit":100}`. Count paid orders (sales). This can be empty: Square Online carts that never pay do not show up as orders, so GA4 is the source for cart and checkout drop-off.
2. **Enough data?** If fewer than 30 non-Japan product views in the 7 days: change nothing in the shop. Report the numbers and say the shop needs more visitors first (the main lever then is traffic: posting, pins, the planned Valentine's ad test). Still do step 5.
3. **Find the biggest leak** (largest % drop between consecutive steps, with at least 10 users at the upper step):
   - A. Arrive → leave in under 10 s (from social links): post and page don't match, or slow/confusing page.
   - B. View product → no add to cart: photo, price, trust or description problem on that product.
   - C. Add to cart → no checkout: cart surprise (shipping, yen total, minimums).
   - D. Checkout → no purchase: payment/trust/currency surprise at checkout.
4. **Countermeasure (one change per week, so its effect can be measured):**
   - A: write `lumiva_auto/focus.json` = {"more": [products with longest engaged time], "less": [products with most <10 s visits], "note": "..."}; the posting task uses it to choose products and hooks. Also check that every post link of the leaky source goes to the right product page (UTM link opens the product, not 404) by reading the Post Queue records of that source.
   - B: for the 1–2 products with the most views and no add to cart, improve the Square listing **automatically**, but only these fields: the description text (keep the first line "About $X USD · Free tracked shipping", keep every true fact, make the opening line about the buyer's benefit, put size/material/shipping/returns in short bullets; facts only from the current description and lumiva_auto/catalog.json) and the order of its existing photos (best on-model or clearest photo first; never add or delete photos). Method: GET `/v2/catalog/object/<item id>?include_related_objects=true`, save it to `lumiva_auto/backups/<date>-<item>.json` and commit before changing, then POST `/v2/catalog/object` with the full object (current version, all variations) and the changed `image_ids` order / text, idempotency_key = new uuid. **ALWAYS send BOTH `description` (plain text with \n line breaks) and `description_html` (<p> per line)**: on 2026-12-19 an upsert with only description_html wiped the Halo Ring description. Remove read-only fields (description_plaintext, updated_at, created_at) from the copy you send. Never change name, price, variations, options, stock, tax, shipping or policies. Re-GET right away and confirm the description and photos are exactly as intended; if the description is empty or wrong, restore from the backup at once (same rule: both fields).
   - C or D: these are shop settings only the owner can change in the Square dashboard. Do not change anything; send him the exact fix in 3–5 numbered steps (where to click), e.g. show a clearer "prices are charged in JPY, about $X" note at cart, add a trust line, check that shipping shows Free.
5. **Judge last change:** read experiments.json. For each change older than 14 days, compare its step rate before vs after (same filters). If it got worse by more than a third with at least 20 users each side, restore the backup with the same upsert method (fresh version) and log "reverted". Otherwise log "kept".
6. **Log** every change in experiments.json: {date, leak, product, change, backup file, before_metrics, status:"testing"}. Commit and push.
7. **Report** with SendUserMessage, max 6 short lines: visitors (non-Japan) this week vs last, the funnel in one line (views → add to cart → checkout → purchase), the biggest leak, what was changed (or the steps he must do), result of last week's change. If nothing changed and data is too small, still send a short message, only on the first Monday of each month; other weeks stay silent unless something needs him.

## Never
Invent numbers; claim a cause without the data; change prices, names, policies or variations; delete photos or products; touch BASE or Etsy; put API keys in chat.

## Phone alerts (owner's rule 2026-12-19)
The owner gets ntfy phone alerts for failures:
- Make "Failed Post Alert (ntfy, hourly)" (7485264) alerts every Post Queue record with status `error` from the last 48 h, then sets it to `error_alerted`. Treat `error_alerted` exactly like `error` (still needs fixing and requeueing).
- Make "Zernio Failed Post Alert (ntfy, hourly)" (7516063) alerts every Zernio post (TikTok, Pinterest) that failed in the last hour.
- Any failure inside a Claude task that stops a post or video (build fails, Make/CJ/ElevenLabs error you can't fix, queue load fails, verification shows a missing record): run Make on-demand scenario 7516069 "Phone Alert (ntfy)" with inputs `title` (short, e.g. "Lumiva video failed") and `message` (what failed, what you did, what the owner must do, if anything). One alert per problem per run; never for a normal run with nothing wrong.

## First-order code (live 2026-12-20)
Square voucher WELCOME10: ¥500 (about $3) off the first online order, minimum order ¥4,960 (always name the minimum wherever the code is shown), until 2027-02-15 (lumiva_auto/promo.json). It is in new post captions, carousel end slides, video end cards and a bar at the top of the shop. When judging changes, remember it started on 2026-12-20. Square Dashboard > Customers > Marketing > Vouchers shows how many times it was redeemed; the owner can check that, or report "redemptions: unknown". Don't remove or change the voucher; after 2027-02-15 the code lines turn off by themselves.
