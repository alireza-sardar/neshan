# Google Maps browser audit — 2026-10-07

Chrome was attached through `http://127.0.0.1:9339` using the operator's supplied
profile. Searches and public details were opened in owned pages. Operator pages
were left open. This audit measured web behavior; official Places API limits were
not applied to the browser UI.

## Observations

- Persian queries worked with an English UI in the Tehran viewport.
- Initial structured batches contained 20 place records. Repeated scrolling
  triggered additional batches; one audit displayed 67 search cards.
- Search data used `GET /search?tbm=map` on `www.google.com`. Parameter names
  included `q`, `pb`, `hl`, `authuser`, and continuation-related `psi`, `tch`, `ech`.
  Their values remain browser-managed and are not persisted in the connector.
- Place details used `/maps/preview/place`. Public CID navigation retrieved a
  detail record whose feature ID could be checked against the requested place.
- JSON had a `)]}'` XSSI prefix. Continuations could use a JSON object containing
  a `d` payload and a trailing comment. This is framing/serialization; no Neshan
  envelope decoder or application-level decryption was involved.
- Primary search records were `payload[64][i][1]`. The observed detail record was
  `payload[6]`. The runtime initialization state also contained Maps payload
  strings, allowing retrieval after a single-place search.
- Result URLs contained feature IDs, coordinates and sometimes public place IDs.
  These allow a minimal DOM fallback without retaining tracking parameters.
- Google sometimes returned places beyond the requested viewport. Returned
  coordinates are checked against the requested region and audited per tile.
- A Review tab's accessible name was `Reviews for <place name>`, rather than
  simply `Reviews`. Some places exposed no rendered review cards after opening
  that tab. Another tested pharmacy exposed two reviews, with author, star label,
  relative date, comment and a translation indication.

## Selected observed place indices

| Index | Meaning used by the connector |
| --- | --- |
| 4[7], 4[8] | aggregate rating, review count |
| 7[0] | website URL |
| 9[2:4] | latitude, longitude |
| 10, 78 | feature ID, public place ID |
| 11, 101 | display and local names |
| 13, 76 | category labels and canonical types |
| 30, 39, 149 | timezone, address, local address |
| 37, 51, 72 | available photo URL collections |
| 84, 100 | popular times and business attributes |
| 178 | phone-number collection |
| 203 | dated hours and current status |
| 243 | country code when supplied |

Only validated public fields are normalized. Tracking strings, account state,
saved-list memberships, claim URLs and raw request/response data are excluded
from normal output and checkpoints. The audit utility also persists only public
normalized place fields and sanitized response metadata.

## Implementation and verification

`google_maps_fields.py` validates the observed record shape and primary result
list. Recommendations nested in details are not treated as search results.
`google_maps_browser.py` registers listeners before UI actions and correlates
search responses by the exact query. Google generates its own geographic and
continuation parameters. The crawler does not construct or replay private RPCs.

`google_maps_search.py` reuses the existing polygon, transaction, scheduling and
locking infrastructure, with provider-specific checkpoints, budgets and pacing.
Discovery and enrichment are interleaved. A failed or budget-interrupted tile
retains its results and pending status. Full mode creates independent durable
details, About, Menu, photos and reviews jobs per place.

## Expanded enrichment audit

Restaurant detail pages exposed price histograms (4[9]), address forms (183),
menu highlights (120[4]), review topics (153[0]), gallery categories (171[0]),
and related-place references (99[0][0]). Attributes in 100[5] supplement those
in 100[1], including explicit negative availability in item[2][2][0].

Gallery pagination generated `/maps/_/MapsWizUi/data/batchexecute`, with the
observed gallery response method `hspqX`. Responses use an XSSI prefix followed
by length-framed JSON, with serialized JSON inside `wrb.fr` entries. The parser
accepts only this observed gallery method while a gallery is open. Public photo
records are checked against the requested place's numeric CID at photo[29][1].
Unknown RPC contents and request tokens remain unexported. Google creates and
sends these requests through the normal UI; the connector does not replay them.

Photo metadata was at photo[21], with the photo ID repeated at metadata[1][1],
image/video kind at metadata[2][1], and Google photo date at metadata[6][8]. The ID check
guards against associating an unrelated metadata array. Public attribution is
retained only when supplied with a contributor profile link. Collection display
labels such as “63 Photos” are kept separately from captions.

Gallery DOM cards use `data-photo-index`. Their thumbnail backgrounds are lazy:
several existing cards have no image URL until they approach the viewport.
With a validated RPC batch, all its photo records can be saved before scrolling
to the next batch. If RPC parsing is unavailable, overlapping viewport scrolling
avoids skipping intermediate thumbnails. A moving scroll position prevents an
early stall merely because those images were already in the detail payload.

Public review cards expose More and See original controls. Comment expansions
and translation toggles consume their own action budget. Expanded comments are
preserved across subsequent collapsed renders. Original and translated text
are kept separately when available; untranslated comments already supply the
original. ID coverage and text completeness are separate collection diagnostics.
Relative dates are retained literally, rather than inferred as exact timestamps.

Exact business queries can redirect directly to a place page with a different
initialization payload. The connector waits for the redirect and uses the public
URL's feature ID/coordinates and the page title as a minimal discovery fallback;
the subsequent CID detail visit still checks the requested identity.

The live acceptance files are under `var/acceptance/google/`. The original small
bbox run collected 35 unique places in six discovery actions, and three detail
visits in three enrichment actions. Fields included phone numbers, hours,
attributes and popular times. Later runs exercised review extraction and province
filtering. These are small acceptance samples, not a nationwide benchmark.

Reproduce a sanitized audit:

```bash
.venv/bin/python scripts/audit_google_browser.py 'داروخانه' \
  --scrolls 3 --output var/audit/google
```

Limitations: ranked results have no authoritative total, viewport bias is loose,
UI requests can prefetch multiple batches, review text may be translated or
truncated, and photos/reviews are bounded samples. No complete Iran coverage or
stable private API contract is claimed.

### Version 0.5 acceptance

The exact restaurant query `رستوران هندی ماه و مهر` was discovered through the
single-place redirect and enriched to 66 review IDs, all 37 visible comments
expanded, including 16 original/translated pairs. Gallery discovery retained
59 distinct photo IDs, including four videos, with supplied dimensions and Google photo
dates. Stable photo IDs collapsed changing URL variants across resumes. Pricing
included a three-range histogram based on 15 reports; the place also supplied
three menu highlights, review topics, 20 related references and explicit negative
attributes. Photo collection remains marked limited: these observations do not
prove that the website's displayed total is an authoritative inventory.

The local HTTP service returned this cached dataset with HTTP 200 and schema
version 2; `/healthz` confirmed Chrome was reachable. A pharmacy query separately
exercised an unavailable Menu tab, 24-hour schedules, service attributes and a
budget-interrupted review collection. Its first run saved 30 review IDs and
left the review job pending, while completed About/Menu/photo jobs stayed cached.
Resuming the pharmacy needed 18 additional actions and collected all 64 displayed
review IDs, 34 full original comments and 29 translated comments, with no pending
resource jobs. Its Menu remained explicitly unavailable and its photo collection
remained limited. These outcomes verify successful resume and unavailable-resource
handling without treating either case as complete website coverage.
Artifacts are `var/acceptance/google/full-restaurant-final.json` and
`var/acceptance/google/full-pharmacy*.json`. These contain normalized public data.
