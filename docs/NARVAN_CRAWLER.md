# Narvan Ecotour source audit and crawler

Observed 2026-10-14 with Playwright attached to the existing operator Chrome on loopback CDP `127.0.0.1:9339`. Only crawler-owned tabs were opened and closed. The recurring crawler uses anonymous direct HTTP; it does not use Chrome, cookies, Telegram contact actions or checkout mutations.

## Discovery and transport

| Public source | Role | Observed membership | Distinct links | Notes |
| --- | --- | --- | ---: | --- |
| `https://narvanecotour.com/domestic-tours/` | Aggregate domestic listing | `.e-loop-item.product`, `post-ID`, `instock`/`outofstock` | 16 | 32 rendered cards due carousel repetition. Some cards say `تکمیل ظرفیت`. |
| `https://narvanecotour.com/international/` | Aggregate international listing | `article.elementor-element-f764766` | 25 | 42 rendered entries; same URL can appear more than once. Future and “coming soon” editorial entries coexist. |
| `/explore/`, `/trekking-tours/`, `/mountaineering/`, `/hiking/` | Declared WooCommerce tour categories | `li.product`, `post-ID`, stock classes; `a.page-numbers` | 14 pages total | Category pages expose products missing from the aggregate list. The crawler follows bounded same-category pagination and keeps every membership. |
| `https://narvanecotour.com/robots.txt` | Declared sitemap root | `Sitemap: /sitemap_index.xml` | — | `/sitemap.xml` redirects to that index. |

The declared sitemap index had ten children: four post, one page, two product, one international, one category and one product-category XML map. A private bounded traversal completed all 12 documents including the default redirect and declared index. The two product maps carried 177 direct entries; 28 visibly named merchandise/form/event URLs were excluded from tour admission, leaving 149 domestic tour-shaped entries. The international map carried 67; 924 other map URLs are outside the tour detail scope. After the four tour categories were added, a fresh bounded discovery found 223 distinct listed URLs: 198 domestic and 25 international. It reconciled to 271 tour-shaped URLs: 166 both listed and indexed, 57 listing-only, 48 sitemap-only. Three legacy URLs redirect to already discovered products and are archived as aliases, leaving 268 independently normalized bundles. This is source coverage at the observed time, not 268 bookable tours. Sitemap membership is historical discovery evidence, never current-offer evidence. Nested image `loc` elements are ignored.

The six initial attached-browser page loads (home, both aggregate listings, Shiraz, Kalardasht, Japan) recorded only Narvan document GETs plus static CSS, scripts, fonts and images. The respective same-host request totals were 100, 73, 72, 85, 84 and 99. None exposed a tour XHR/fetch API in that scoped observation. Clicking the domestic “ترکینگ” and international “ترکینگ خارجی” tabs changed neither URL nor total DOM card count and made no new document/XHR/fetch request; the cards were already in the document. Further attached-browser category inspection observed `li.product` cards, same-category pagination and three misleading `instock` mountaineering products whose detail dates were already in past months, without an enabled detail cart. The `hiking` category has eight observed pages; the remaining three categories have three, two and one respectively. This is a sanitized HAR-like summary of method, path, resource type, status and content type. It does not claim that no API exists elsewhere on the site. No request headers, cookies, analytics URLs or response bodies were retained in this report.

## Detail templates and qualification

| Template | DOM evidence | Current decision |
| --- | --- | --- |
| Domestic WooCommerce product | `[data-elementor-type="product"]` owns `post-ID`, `instock`/`outofstock`, `purchasable`; price meta has IRR amount/currency; Elementor icon and image boxes give duration, transport, price, departure/return; numbered `.jet-listing-grid__item` blocks own program days | A fresh year-qualified card and positive stock are necessary. `purchasable` markup alone is insufficient: most inspected products had no active same-product cart button. Explicit sold-out overrides price/date. |
| Domestic product with cart (`/kalardasht-to-motel-ghoo/`) | Enabled `form.cart` posts to the same tour URL, button `add-to-cart=64014`, quantity input labeled `تعداد محصول`; 7–8 Aban 1405, one camp night, bus, 6,000,000 toman displayed = 60,000,000 IRR meta | Source verifies a product unit price, not the traveler count covered by it. `charge_basis` remains unknown. The offer is archived but withheld from current publication under the price-basis quality gate. No cart submission was made. |
| Sold-out domestic (`/lafur/`) | Future 6–8 Aban 1405, published price, card `تکمیل ظرفیت`, matching detail `outofstock` | Noncurrent despite future date and price. |
| Category-only in-stock mountaineering (`/sabalan-trekking/`, `/sarakchal-mountaineering/`, `/filzamin-mountaneering/`) | The category card says `افزودن به سبد خرید`, but detail departures are 18 Shahrivar, 12 Tir and 15 Khordad respectively, with no year and no enabled detail cart | Do not infer a current departure from category stock or card CTA. Their detail timing is not year-qualified and appears stale. |
| International editorial (`/international/japan-tour/`) | 22 Aban–4 Azar 1405; 3,850 USD package plus airfare, 4,650 USD single, 100 USD visa, indicative 290 million toman airfare; daily program | Rates are separate components with incomplete total and unknown charge basis. No WooCommerce product/cart state; `شروع سفر` is the generic Telegram contact action. Noncurrent. |

The origin is taken from the departure text, including the exact meeting point. Tehran city is added only where the day program explicitly says departure from Tehran. Stops are reviewed against their day narratives and stored in source order; a title alone does not supply route stops. Unknown or changed narrative stays unresolved. A hotel category such as “دو شب هتل سه ستاره” is retained as a category and never turned into a named hotel. The normalizer never turns an international dollar package plus estimated airfare into a complete IRR/person total.

The source quality limit is material: the inspected domestic price/form templates do not state `هر نفر` or another explicit traveler scope. In the private acceptance catalog, 268 bundles validated, 13/13 year-dated in-stock domestic card narratives were manually reviewed against their full program digests (66 ordered named visits), and zero tours passed current-offer qualification. Of 268, 267 lack an enabled same-product detail booking control; the one with a control has an unknown traveler charge basis. The remaining historical, undated or editorial pages retain an explicit `needs_semantic_review` reason and unresolved route when the prose was not reviewed. No Narvan tours are enabled in the unified Tours app by this change. Source-owned `instock` and a working product cart do not establish inventory for a selected party.

## Commands and bounds

Use a private archive/catalog when evaluating a new scope:

```sh
.venv/bin/python -m travel_crawlers.agencies.narvan.cli discover --db var/narvan-dev/archive.sqlite3 --max-requests 40 --seconds 180
.venv/bin/python -m travel_crawlers.agencies.narvan.cli crawl --db var/narvan-dev/archive.sqlite3 --catalog var/narvan-dev/catalog.sqlite3 --max-requests 320 --seconds 1200
.venv/bin/python -m travel_crawlers.agencies.narvan.cli normalize --db var/narvan-dev/archive.sqlite3 --catalog var/narvan-dev/catalog.sqlite3
.venv/bin/python -m travel_crawlers.agencies.narvan.cli status --db var/narvan-dev/archive.sqlite3
```

Default production bounds are one pooled connection, 0.8 s minimum pacing, 30 s request timeout, 2 MiB response cap, 320 requests and 1,200 s per operation. The source archive stores bounded public DOM facts, not raw HTML or third-party links. Listing membership is staged only after both aggregate seeds and all bounded tour-category pages succeed. Sitemap maps and detail units commit incrementally; failed or cutoff units remain retryable. Confirmed in-scope redirects become archived aliases rather than independent offers. A 24-hour freshness check gates any current status; already archived out-of-stock details can be reused under fresh negative card evidence. Resource observations for a specific run belong in the OpenSpec verification, since they depend on the workload and environment.

Narvan is registered as a `BaseTravelCrawler` provider with Tours disabled. `$agc-front` is required before any app publication, after the source resolves the booking/price-basis gap and the semantic route review covers the intended current cohort.
