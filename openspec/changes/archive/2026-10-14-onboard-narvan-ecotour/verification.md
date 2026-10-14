# Narvan source and crawler verification

## Source evidence manifest (2026-10-14)

All browser observations used Playwright attached to the already running operator Chrome at `127.0.0.1:9339`. Only new crawler-owned tabs were closed. The recorded network summary includes method, same-host path, resource type, status and content type; it omits headers, cookies, request bodies, external analytics and user data. This is a scoped sanitized HAR summary, not a replayable full HAR.

| Public source | Observed selector or signal | Parser/decision supported |
| --- | --- | --- |
| `/domestic-tours/` | 32 `.e-loop-item.product` renderings, 16 distinct `post-ID` URLs; card date, stock and sold-out text | Aggregate domestic card deduplication and date provenance |
| `/international/` | 42 `article.elementor-element-f764766` renderings, 25 distinct URLs; alternate card dates | Separate international editorial listing template |
| `/robots.txt`, `/sitemap.xml`, `/sitemap_index.xml` | Declared index, default redirect, ten child map paths | Bounded sitemap graph and direct URL-loc reconciliation |
| `/explore/`, `/trekking-tours/`, `/mountaineering/`, `/hiking/` and observed page 2 URLs | `li.product` with `post-ID`, stock class and product link; `a.page-numbers` within category | Additional product-category discovery and bounded pagination |
| `/shiraz-tour/` | Product `post-65029`, IRR meta, dated four-day program, no `form.cart` | Product identity, price conversion, no enabled detail booking |
| `/kalardasht-to-motel-ghoo/` | Product `post-64014`, IRR meta, two program days, enabled same-product `form.cart`, quantity label `تعداد محصول` | Cart ownership; charge basis unknown |
| `/lafur/` | Future dated card but `تکمیل ظرفیت`/`outofstock` | Sold-out override |
| `/international/japan-tour/` | Editorial date/program, USD base and single rates, separate airfare/visa costs, generic Telegram CTA | Partial money components; no verified booking state |
| `/sabalan-trekking/`, `/sarakchal-mountaineering/`, `/filzamin-mountaneering/` | Category `instock` and add-to-cart text, but detail has old or unqualified date and no enabled form | Category card alone never establishes a current offer |

The six initial attached-browser page loads had 100, 73, 72, 85, 84 and 99 same-host requests respectively (home, domestic, international, Shiraz, Kalardasht, Japan). They were document GETs and static asset GETs, with no observed tour XHR/fetch. A focused repeat on Kalardasht and Shiraz recorded 85 and 86 same-host GET responses and zero XHR/fetch responses. In rendered product text, occurrences of `نفر` referred to group capacity or room arrangements; no inspected price or cart field said the displayed amount was per traveler. The Kalardasht quantity label was `تعداد محصول`; no cart was submitted. This observation supports direct HTTP collection and the unknown price basis, but does not prove the absence of APIs or per-traveler wording on every historical page.

A sanitized response-by-response capture is retained only in the ignored local `var/narvan-dev/sanitized-har.json`; it has no headers, query strings, cookies or bodies. The `/mountaineering/` load returned 62 same-host responses (1 document, 35 stylesheets, 12 images, 8 scripts, 6 fonts), zero XHR/fetch and only GET forms. The `/kalardasht-to-motel-ghoo/` load returned 85 (1 document, 55 stylesheets, 11 images, 10 scripts, 8 fonts), zero XHR/fetch and one product-local POST cart form. No form was submitted. Network observation covers these rendered states only.

## Private catalog and resource evidence

`discover --db var/narvan-dev/archive.sqlite3 --max-requests 50 --seconds 240 --delay 0.8` completed with 17 requests, 5,331,256 response bytes, 14 category pages and 12/12 sitemap documents complete. It took 30.794 s of crawler elapsed time, 0.826 s of process CPU and 74,232 kB process VmHWM (shell `/usr/bin/time` observed 31.56 s, 1.59 s user+system CPU and 73,004 kB peak RSS). The crawler count was 223 fresh listed URLs (198 domestic, 25 international), 271 distinct tour candidates after sitemap reconciliation (166 both, 57 listing only, 48 sitemap only), and 28 explicitly excluded non-tour product-map URLs. These measurements exclude the separate operator Chrome process.

The bounded private detail crawl (`crawl --max-tours 271 --max-requests 320 --seconds 1600 --delay 0.8`) made 244 source requests and read 82,658,195 response bytes, with one active request and one pooled connection. It completed in 312.912 s crawler elapsed time, 23.082 s process CPU and 133,124 kB process VmHWM; `/usr/bin/time` measured 314.05 s wall time and 133,124 kB peak RSS. It initially normalized 268 bundles and flagged three old URLs redirecting to another already discovered URL. A separate six-request inspection confirmed `/opert-lamasieh-tour-2/` and `/opert-lamasieh-tour-3/` redirect to `/opert-lamasieh-tour/`, while `/international/kashmir-delhi-tour/` redirects to `/international/kashmir-tour/`. The private archive now records these as three noncurrent aliases.

A fresh acceptance pass after alias reconciliation (`crawl --max-tours 271 --max-requests 50 --seconds 240 --delay 0.8`) had 268 discovered independent units, 221 saved, 47 unchanged checkpoints skipped and zero failures. It reused 268 detail captures and made 17 requests for the aggregate/category listings and robots/sitemap check; it took 23.622 s crawler elapsed time, 9.173 s CPU and 78,752 kB VmHWM. A network-free `normalize` into a new private catalog at normalizer version `narvan-normalizer-4` produced 268 products and 268 offers in 8.44 s wall time, with 65,492 kB peak RSS. All resource figures exclude operator Chrome.

The 13 year-dated in-stock domestic card programs were manually interpreted and matched against their archived program digests: 13/13 reviews valid, 66 ordered named visits. The clean private catalog has 13 products with reviewed route stops and **zero currently offered** products. Its exclusion reasons overlap: 267/268 have no enabled same-product detail booking, 193 have an unknown charge basis, 235 lack a future year-qualified date and 255 still need route review (mainly historical or editorial archive pages). These are not additive counts. The only observed enabled cart (`/kalardasht-to-motel-ghoo/`) labels quantity `تعداد محصول`, which does not establish a per-traveler price.

Sample private bundle checks against the observed source:

| Page | Persisted fact | Source check |
| --- | --- | --- |
| `/shiraz-tour/` | 2026-11-03 departure; two hotel-category nights without a fabricated property name; 12 ordered named visits; 187,000,000 IRR product amount, charge basis unknown | Card date 12 Aban 1405; two nights of unnamed three-star accommodation; 18.7 million toman and matching IRR meta |
| `/kalardasht-to-motel-ghoo/` | 2026-10-29 departure; one camp night; four reviewed visits; 60,000,000 IRR product amount, basis unknown | Card date 7 Aban 1405; 6 million toman and matching IRR meta; enabled product cart with `تعداد محصول` |
| `/sabalan-trekking/` | date unknown, noncurrent, 210,000,000 IRR product amount | Category card `instock` but detail shows an undated/past-month departure and no enabled detail cart |
| `/international/japan-tour/` | 3,850/4,650 USD package/single lines, 2,900,000,000 IRR indicative airfare and 100 USD visa as distinct components; ten nights; noncurrent | Editorial source prices and conditions; no WooCommerce bookability |

The shared catalog and deployed service were not modified. The bounded CDP and HTTP checks establish these facts for the observed cohort and time; they do not guarantee seats or future content stability.

## Automated checks

- `.venv/bin/python -m unittest tests.test_narvan -q`: 22 tests passed. These cover listing/category DOM identities and pagination caps, source-owned price/date/room facts, route-review invalidation, negative current-offer signals, alias archive, pool/budget/redirect handling, cache reuse, lazy registry and the shared ABC.
- `.venv/bin/python -m unittest discover -s tests -v`: 496 tests passed, one existing skip; 51.328 s. The first full run found one new fixture mismatch in the route invalidation test; the test was corrected to hash its own source-shaped fixture rather than requiring a private live archive, and the full suite was rerun green.
- `git diff --check`: passed.
- `openspec validate onboard-narvan-ecotour --type change --strict --no-interactive`: passed before final archive.
- `openspec archive onboard-narvan-ecotour --yes`: synchronized four requirements and archived the complete change.
- `openspec validate --specs --strict --no-interactive`: 29 canonical specs passed after replacing the generated purpose placeholder.
