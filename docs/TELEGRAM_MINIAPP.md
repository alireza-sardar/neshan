# Telegram Mini App

The Mini App runs on this machine and uses the existing Google Maps Playwright
connector through the operator's Chrome CDP port 9339. The original loopback
Google API and its unrestricted options are not exposed by the tunnel.

## Open the deployed app

1. Open [@Naghshehbot](https://t.me/Naghshehbot) in Telegram.
2. Send `/start`, then tap the **🔎** menu button or **🔎 باز کردن نقشه خوان** below the reply.
3. Select Tehran, Dubai or Istanbul and enter any place name or search phrase.
4. Watch the queue position, elapsed time, discovery and enrichment messages,
   and result cards. Closing the app does not cancel the job. Reopening restores
   its results and countdown.

The current public URL is in `var/telegram/public-url.json`. The tunnel provider
is selected by `MINIAPP_TUNNEL_PROVIDER`: `cloudflare-quick` is the default
temporary hostname; `tailscale-funnel` uses this node's stable `*.ts.net` HTTPS
hostname. The bot automatically updates its menu after a URL change.
The machine, network, user services and graphical Chrome session must remain
available. Services are enabled in the user's systemd instance; they are not a
cloud deployment or an uptime guarantee.

### Quick Tunnel recovery

`cloudflare-quick` is supervised as a child process only.  The supervisor probes
the published URL externally every 60 seconds using DNS (3-second bound) and
`https://<public-url>/healthz` (5-second bound).  `/healthz` is deliberately
unauthenticated and returns only `{"ok": true}`; it does not read sessions,
catalog data, or user data.  A candidate URL is written atomically only after
that probe succeeds.

After a 90-second startup grace period, three consecutive failed probes, or two
failed probes plus persistent Cloudflare retry signals, terminates only the
`cloudflared` child (10 seconds graceful, then 5 seconds forced), removes the
old public URL, and obtains a replacement.  Recovery waits 15, 30, then 60
seconds; three restarts within 30 minutes enter a 30-minute cooldown.  The bot
already detects the atomically changed URL and updates `setChatMenuButton`.

Owner alerts are off unless `NESHAN_TUNNEL_ALERT_CHAT_ID` is configured.  When
enabled, the supervisor writes a mode-0600 private event; the bot, which already
owns its token, sends the owner a recovery/cooldown notice.  Neither the tunnel
supervisor nor logs print the chat ID (other than its final three digits), bot
token, cookies, or URLs.  A Mini App already opened on an old Quick Tunnel URL
cannot be redirected; users reopen it from the refreshed Telegram menu.

The owner selected the free Quick Tunnel path: this recovery never silently
falls back to a named Cloudflare Tunnel or Tailscale Funnel.  Either alternative
needs a separate owner-approved configuration change and must not expose its
credentials in logs or diagnostics.  For a controlled rollback, set
`MINIAPP_TUNNEL_PROVIDER=cloudflare-quick`; a controller may restart only the
`neshan-telegram-tunnel` unit after reviewing the alert and state file.  It is
not necessary to restart `neshan-telegram` for a child-only tunnel recovery.

The Tahagasht live quote/HTTP runtime (commit `6e06935`) was deployed on
2026-10-11 at 15:31 UTC after the active search count reached zero. Scoped
public HTTPS checks returned a matching hotel, flight choices and priced room
offers; results were partial because the configured output limits were reached.
Authentication, CSRF, short expiry/cache reuse and unchanged Maps quota passed.
The production quote form rendered without overflow at 320/390/1280 pixels in
the existing attached Chrome. This does not establish inventory for every tour
or date. Private reports are under `var/health/tahagasht-live-quotes/deployment*.json`.

To repeat the scoped checks (the first performs one live inventory search):

```bash
.venv/bin/python scripts/check_telegram_quote_deployment.py
.venv/bin/python scripts/check_telegram_quote_deployment.py --ui-only
```

Telegram draws its native menu button outside the HTML app. Its label is a
compact search icon to avoid the Persian text overlapping the message composer
observed on an Android client. The inline launch button retains a Persian label.

## Features and defaults

### Tahagasht tours

The **تورهای طاهاگشت** tab browses the saved normalized travel catalog. It uses
the same Telegram authentication and does not spend Google Maps search quota or
start a crawler. `/api/tours/meta` provides available filter choices;
`POST /api/tours/search` returns paginated summaries and `POST /api/tours/{id}`
returns structured details. Both POST endpoints require the session CSRF token.
Raw archives, source payloads, filesystem paths and downloads are not exposed.

The authenticated `POST /api/tours/{id}/quote` endpoint remains as a legacy
backend compatibility contract, but the Mini App does not call it. Every date,
hotel, room, flight, traveler price row, capacity and availability choice shown
in Tours comes from the periodic crawler and saved catalog/projection. User
selection and party totals are computed from that cached evidence, with its
observation time and a source link for confirmation. Missing combinations wait
for a later scheduled refresh and remain unknown meanwhile.

The Mini App only exposes tours with positive evidence from a successful current
category check (`currently_offered`, `listing_checked_at`, `current_listing_urls`).
Checks must be at most 24 hours old. Old scope/expired/excluded request flags cannot
reopen the archive, including through a direct detail request. Known expired or
sold-out offers are omitted. Filter facets also use current records only.

The crawler scopes cards to `#tour-list-container` within the main tour section,
waits for loaders and checks every native origin-city tab. It expands and captures
all main-list cards before checking `#filter-sidebar input[name="upcomingTours"]`
and clicking `#apply-filters` for every exact source airport option. A successful
native response must contain the submitted `upcomingTours=on` and exact origin.
The returned list is expanded too. Evidence uses `published_availability_v4`.

A titled, visible card needs an enabled `/tours/item/…` link or an enabled
`.online-book-btn` with origin/destination codes. It qualifies through a positive
native upcoming result, explicit future departure dates with a source-provided
Jalali year, a current/future dated month or season window, an enabled flexible
`data-tour-package-search="1"` booking option, or an explicit individual-package
tag. Published past fixed departures and sold-out labels such as `تکمیل ظرفیت`
are excluded even if an action works. Missing years are never guessed. Fresh
card schedules replace older archived detail schedules during normalization.

On 2026-10-11 the native checked filter returned an empty response despite
published future China departures and flexible booking cards. Its empty response
is recorded but cannot erase those independently supported offers. Portugal's
explicit empty main list remains empty. Each card is retained separately even
when departures share a URL. City-tab/pagination hiding is not a negative signal.
Unrecognized markup, failed HTTP, incomplete pagination, sitemap/navigation
links, generic modal search forms and reachable archive pages cannot qualify.

This describes published offers. Final seat/hotel inventory requires confirmation.
Exact date filters still require a published date with a known year. All price,
date and capacity claims retain source timestamps and require agency confirmation.

The repository's [refresh timer](../systemd/neshan-tour-refresh.timer) and
[service](../systemd/neshan-tour-refresh.service) cover Tahagasht, Arand,
Dalahoo and Narvan. The timer runs on a six-hour wall-clock schedule and within about
seven minutes after boot (five minutes plus up to two minutes of jitter).
`Persistent=true` catches a missed calendar run after downtime. The refresh
script holds a nonblocking lock, so overlapping activations cannot run two
crawls. It uses bounded pooled HTTP collection, defers when Maps searches are
active, and reports each agency independently. Opening the app does not start
a crawler. If updates fail, stale tours expire from the app after 24 hours;
raw archives remain available internally.

Narvan's scheduled step is registry-gated and refreshes only the reviewed visible
catalog cohort (1–60 source URLs), using two aggregate listings and at most 60
details. It makes at most 80 HTTP requests in 300 seconds with 0.8-second
pacing. A 26-current-offer seed has a 28-request ceiling per run, or 112
requests per day at four runs; the 29-product qualification source would be
31 requests per run if all of it were seeded. A missing or oversized cohort
reports a Narvan failure independently; new tour discovery uses a separately reviewed bounded
inventory run. The installed refresh service must set
`NARVAN_TOURS_ENABLED=1` when Narvan is published, as the repository unit does;
the Telegram service also needs that flag in its protected environment.

The Telegram deployment script does not install the refresh units. The
controller installs the reviewed repository files into
`~/.config/systemd/user/`, runs `systemctl --user daemon-reload`, then
`systemctl --user enable --now neshan-tour-refresh.timer` (or restarts the
already enabled timer). Check `systemctl --user list-timers neshan-tour-refresh.timer`
and the service journal after the first activation. Installing the unit does
not require restarting `neshan-telegram`.

Filters: text, exact origin/destination names or published aliases, nights, exact Gregorian departure date,
minimum hotel stars, hotel name, meal plan, transport mode, currency and published
price range. Hotel, meal, transport,
duration and price filters remain bound to the same offer. Sorts: title,
published price ascending/descending, exact departure, hotel stars and observation
time. Pagination is 20 cards per page (server maximum 50).

Price comparisons use an adult per-person double-room rate. IRR amounts are
displayed in toman by dividing by ten; no FX conversion is performed. Single
currency rates with known components can satisfy a price filter. Mixed currency
or incomplete amounts remain visible without a price filter and sort after
comparable rates. All published rates require agency confirmation.

Routes use explicit departure-city/airport data and all published nights/city
itinerary clauses in source order. Ordered stays override a connecting flight’s
arrival city; layovers are not added as tour stops. Multiple departure cities
are alternatives, and arrows separate consecutive stops. Return destinations
are added only from an explicit published inbound flight. Hotel-city sets
without a known route order are kept unordered.

Details include available descriptions, dates/windows, hotels and amenities,
room/meal choices, transport segments, adult/child/infant rates, payment and
cancellation conditions, documents and original page links. Matching offers are
marked; other current choices are labelled separately. Missing source facts and
filler labels are omitted. A source list link remains available when there is no
direct detail page; it is labelled separately from a package page. The cache contains compact
domain records and is invalidated when the catalog database/WAL changes or the
freshness clock advances.

Dates converted from explicit, year-qualified Jalali source dates are labelled
«تبدیل از تاریخ شمسی منبع». This is a calendar conversion, not a guessed
departure. Original source schedule text is shown beside the dates. A return
computed by adding the published nights is labelled as an estimate; flight
timing is unconfirmed. Derived month/season endpoints are labelled as boundaries
of the published window, not exact departures. Yearless dates remain source text.
Identical unnamed hotel-variant durations do not repeat the main trip duration;
named or genuinely different duration choices and hotel/rate associations remain.

Mixed Persian/English descriptions and ordered/unordered lists preserve source
text while isolating Latin phrases and numeric expressions in the RTL layout.
Hotel rate tables identify the associated hotel, meal plan and nights. Rows are
different traveler/room conditions within that hotel (such as single/double
occupancy, extra bed or child rates); the amount's per-person/per-room basis is
shown separately. Unbound category advertisements explicitly have no specified
hotel/room. Category advertisements retain the published price label and link to
their actual category page; the same package may be advertised on several pages.
The recognized toman icon supplies explicit currency evidence even when the
number's text contains no currency word. Original price text is expandable, and explicitly unpriced source
rows ask for an agency quote rather than inventing a number.

The SQLite `offer_rate_context` view exposes these saved associations for audit:

```sql
SELECT hotel_name, meal_plan, nights, association_status, original_label,
       room_occupancy, bed_requirement, charge_basis, components_json
FROM offer_rate_context
WHERE tour_id = :tour_id
ORDER BY offer_id, stay_ordinal, price_line_id;
```

One row represents an offer/price line/ordered stay. Multi-stop accommodation
therefore repeats a rate once per stay; do not sum those repeated rows. Unbound
advertisements retain null hotel/price-line fields and their offer components.
Decimal amounts remain in original normalized currencies (IRR is displayed as
toman in the app). The view covers current **stored projections**, including
archived/ineligible products; app availability filtering remains separate.
Catalog initialization installs the view for new/imported catalogs. Existing
deployments can install the additive `OFFER_RATE_CONTEXT_SQL` definition from
`travel_crawlers.catalog` without reimporting or rewriting source records.

Default catalog: `var/travel-catalog/catalog.sqlite3`; server administrators can
override it using `MINIAPP_TOUR_CATALOG`. A direct link ending in `#tours` opens
the tab. Guests see a Telegram login prompt. No data is fabricated or refreshed
by merely opening the tab.

```bash
.venv/bin/python -m unittest tests.test_telegram_tours -v
.venv/bin/python scripts/check_telegram_tours_ui.py
.venv/bin/python scripts/check_telegram_tour_date_duration_ui.py
.venv/bin/python scripts/check_telegram_rtl_rates_ui.py
.venv/bin/python -m unittest tests.test_offer_rate_context -v
```

### Google Maps search

- Persian RTL layout, locally served Vazirmatn font, mobile and desktop views,
  dark appearance, keyboard focus and reduced-motion support.
- Tehran, Dubai and Istanbul are the only allowed locations, validated by the
  backend. Other locations show **در دست ساخت** and do not spend a search quota.
- Literal free-text query, 1–200 characters. The selected city remains the
  geographic filter even when a query mentions somewhere else.
- **Five accepted searches in total per Telegram user, at most one per 600 seconds**, persisted in
  SQLite and reserved atomically. This is per user, not one global search for
  the whole bot. Duplicate submissions cannot reserve multiple jobs.
- One serial crawl worker; at most four active/queued searches in total. A user
  cannot have two outstanding searches. Rejected busy/invalid/unsupported
  requests do not consume the quota. Accepted jobs spend their quota even if a
  source failure later interrupts them.
- Each search has 100 discovery and 400 enrichment UI actions, normal 3-second
  source pacing, a 900-second (15-minute) execution deadline after leaving the queue,
  and a 300-second cutoff since the last newly discovered unique location.
  Enrichment activity does not reset that cutoff. Cleanup then closes only the
  crawler-owned page and releases its checkpoint/CDP lane before another job runs.
  These are UI actions, not location counts or all HTTP requests. Defaults:
  full enrichment, 2 search batches per tile, depth 1–3, 2 review/photo snapshots
  per place, targets of 10 reviews and 6 photos. Preloaded source records can
  exceed an item target; there is no completeness claim.
- **توقف جست‌وجو** cancels an owned queued/running search and preserves collected
  checkpoint results. The waiting period is released once cleanup finishes, so
  another term can be submitted immediately when a lifetime turn remains.
  Stopped searches still count toward the five-turn limit. Repeated Stop on a
  terminal job does not change a later search's quota/cooldown. Stop requires
  the authenticated owner, CSRF token and same-origin checks.
- **نتایج آماده** shows the requested Tehran travel-agency search beside the
  query input, labelled with its query, city and count. Selecting it opens the
  saved results with filtering, pagination and all four rankings, without a
  crawl or quota use. Saved capture dates and coverage limits remain visible.
  Only this explicitly requested public search is shared; other user queries
  remain private. The cache is copied separately and survives job retention.
  Authenticated routes: `POST /api/jobs/{id}/stop`, `GET /api/saved-searches`,
  `GET /api/saved-searches/{id}?ranking=...`.
- Authenticated WebSocket updates with polling fallback every four seconds.
  The live checkpoint reader uses SQLite read-only transactions and does not
  take the crawler's exclusive writer lock. No fabricated progress percentages.
  Cloudflare Quick Tunnels do not support SSE, so this deployment uses WebSockets.
- Result cards: title, category, rating/count, address, status, phone, website,
  map link, query-relevance flag, hours, attributes, collected reviews, owner
  responses, media links, available menu items and relative popular-time peaks.
  Missing information is shown clearly; source fields are not guaranteed.
- In-place result filtering, pagination of displayed cards, four existing
  ranking modes. JSON download is disabled in the demo: no download button is
  shown and the authenticated download endpoint returns 403. Alternate sorting uses
  the existing server ranking code and spends no crawl quota. Nearby sorting
  uses the configured city center and straight-line distance, not routing.
- Rankings are product-derived from public data, not private Google Analytics.
  Media are public links/metadata, not downloaded files.
- Private per-user job views. Results and checkpoint files
  survive service restarts. Interrupted jobs remain explicitly interrupted;
  they are not silently rerun with a fresh budget. Old finished jobs are removed
  on service startup once older than seven days.

## Geographic limits

These are **approximate urban rectangles**, not surveyed/official city polygons,
province-wide scans, or geocoded neighborhood filters. They are enforced on
output coordinates by the existing crawler. They are also intersected with the
existing approximate Tehran province, Dubai emirate and Istanbul region polygons
to exclude neighboring administrative areas that overlap a rectangle.

| City | West | South | East | North | Ranking center latitude, longitude |
| --- | ---: | ---: | ---: | ---: | --- |
| Tehran | 51.23 | 35.56 | 51.63 | 35.84 | 35.70, 51.42 |
| Dubai | 54.88 | 24.80 | 55.50 | 25.35 | 25.20, 55.27 |
| Istanbul | 28.55 | 40.80 | 29.45 | 41.35 | 41.01, 28.98 |

Edit `CITIES` in `telegram_app.py` if narrower boundaries are required. The three
allowlisted city IDs are enforced; clients cannot supply arbitrary bounds,
source budgets, CDP URLs, files or crawler flags.

## Credentials and authentication

The bot token is only in:

```text
~/.config/neshan-telegram/bot.env
```

The directory is mode 700 and the environment file is mode 600. It is outside
the project and never delivered as an asset. Unit files refer to it without
including its contents. Request access logging is disabled; bot transport
errors are sanitized to avoid token-bearing URLs.
The bot uses direct HTTPS rather than the system proxy, which was observed to
replay old menu API responses. Calls use unique request IDs and `no-store`
headers; menu changes are verified with a read from Telegram.

Example configuration, with a placeholder rather than a real credential:

```dotenv
TELEGRAM_BOT_TOKEN=replace-with-your-bot-token
MINIAPP_PORT=8787
MINIAPP_CDP_URL=http://127.0.0.1:9339
```

Telegram `initData` is checked using Telegram's HMAC scheme, an authentication
age limit of one hour, duplicate-field rejection and a signed positive user ID.
The application does not trust `initDataUnsafe` or a caller-supplied user ID.
Sessions expire after 12 hours and use random hashed session IDs in the database
and Secure, HttpOnly, SameSite Strict cookies. Mutations require a CSRF token;
foreign browser origins are rejected. A browser guest can see the launch page
but cannot crawl or read results. There is no production authentication bypass.

## Deployment and operations

Dependencies are the project's existing `aiohttp` and `playwright` packages.
The deployment also uses `/usr/bin/google-chrome`, user systemd and the selected
tunnel binary: `~/.local/bin/cloudflared` by default or `tailscale` on PATH
(`TAILSCALE_BIN` can set its absolute path). Static assets ship with the Python
package.

```bash
.venv/bin/python -m pip install -e .
.venv/bin/python scripts/deploy_telegram.py --start --with-browser
systemctl --user status neshan-telegram neshan-telegram-tunnel neshan-telegram-chrome
curl http://127.0.0.1:8787/api/health
```

Use `--with-browser` only when you intend to manage the configured operator
profile. If a manually started Chrome already owns port 9339, keep it and omit
that flag. The managed profile is the one provided for this project:
`~/.local/state/coinglass-legend/cdp-profile`. CDP binds only to loopback.
The existing crawler creates/closes its owned page and keeps the operator tabs.

```bash
systemctl --user restart neshan-telegram
journalctl --user -u neshan-telegram -n 50
journalctl --user -u neshan-telegram-tunnel -n 20
systemctl --user stop neshan-telegram-tunnel neshan-telegram neshan-telegram-chrome
```

The last stop command closes the Chrome instance managed by this deployment.
Cloudflare Quick Tunnel is selected when `MINIAPP_TUNNEL_PROVIDER` is unset or
set to `cloudflare-quick`. Restarting it may produce a different hostname. The
supervisor publishes `{"url":"https://…trycloudflare.com","temporary":true}`
and the bot updates its menu. Existing pinned URLs and old inline buttons can
become stale; use the current bot menu or send `/start` again.

### Tailscale Funnel provider

See Tailscale's [Funnel requirements and limits](https://tailscale.com/docs/features/tailscale-funnel),
[CLI command reference](https://tailscale.com/docs/reference/tailscale-cli/funnel)
and [Linux operator permission guide](https://tailscale.com/docs/reference/troubleshooting/linux/linux-operator-permission).

One-time owner setup, outside this repository's deployment script:

1. Install Tailscale on the host and sign in with `tailscale up`.
2. In the Tailscale admin console, enable MagicDNS, HTTPS certificates and
   Funnel for the tailnet/node. The CLI may offer an enablement link on first
   use; the owner approves that request.
3. Grant the local account permission to operate Tailscale with
   `sudo tailscale set --operator=$USER` (run as the account that owns the user
   service). Do not place Tailscale auth keys in the Mini App environment file.

The controller then adds these lines to the protected `bot.env` used by the
existing tunnel unit and restarts **only** `neshan-telegram-tunnel`:

```dotenv
MINIAPP_TUNNEL_PROVIDER=tailscale-funnel
TAILSCALE_BIN=/usr/bin/tailscale
```

`TAILSCALE_BIN` is optional when `tailscale` is on the unit's PATH.
`MINIAPP_PORT=8787` remains the local Mini App target. The supervisor reads the
node DNS name from `tailscale status --json`, runs `tailscale funnel 8787` in
the foreground, and publishes `{"url":"https://<node>.ts.net","temporary":false}`
only after the CLI reports serving that hostname. It removes the record when
the child exits and retries without switching to Cloudflare. The bot's normal
menu update publishes the new URL; check it with a fresh `/start` reply and the
provider-neutral public smoke checks after the controller's restart.

Funnel exposes the Mini App to the public internet over HTTPS. The Mini App's
WebSocket route uses the same reverse proxy path; verify its public upgrade
during the controller's smoke check. Funnel's **public** listening
port can only be 443, 8443 or 10000; the default HTTPS URL uses 443. It proxies
to local port 8787, which remains bound to loopback. This is the same restricted
Mini App surface exposed by the current tunnel; unrestricted Maps APIs and CDP
remain on loopback. Funnel depends on the host, network, Tailscale daemon,
tailnet permissions and user service. A stable hostname is not an uptime
guarantee.

For the existing user unit, the suggested description is
`Description=Naghsheh Mini App HTTPS tunnel` in place of `temporary HTTPS tunnel`.
The controller updates that installed unit and runs `systemctl --user daemon-reload`;
this repository change does not edit `~/.config/systemd/user/*` or `bot.env`.

To roll back, set `MINIAPP_TUNNEL_PROVIDER=cloudflare-quick` in the protected
environment file and restart only `neshan-telegram-tunnel`. The next Quick
Tunnel URL will be published with `temporary:true`, then picked up by the bot.

Bot polling preserves an existing webhook rather than deleting it. If health
reports `existing_webhook`, resolve which integration should own the bot before
changing its webhook. A prominent Telegram profile **Launch App** button can
be configured later in BotFather; the deployed menu and `/start` inline button
already launch the app without that additional setting.

## Checks

```bash
.venv/bin/python -m unittest tests.test_telegram_app -v
.venv/bin/python -m unittest discover -s tests
.venv/bin/python scripts/check_telegram_ui.py
.venv/bin/python scripts/check_telegram_live.py
.venv/bin/python scripts/check_telegram_public.py
```

The UI check is an isolated loopback test with explicitly fake records. The
city smoke check makes real Google requests with smaller diagnostic budgets.
The public check uses an operator-signed **test identity**, exercises actual
HTTPS, cookies, ownership, the bot menu, WebSockets, crawling and demo download restrictions; it
is not an automated interaction with a real Telegram user account. It spends
that test identity's normal quota. A human opening the bot is still needed to
confirm native Telegram-client behavior on their phone.

Evidence is under `var/health/telegram-ui`, `telegram-live`, `telegram-public`
and `var/health/telegram-tests.log`. No fake records are seeded into customer
results. Real searches can be partial, rate limited, stopped by a Google
challenge or affected by source layout changes; the app preserves and labels
the available results.

## Primary references

- [Telegram Mini Apps and validation](https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app)
- [Telegram menu button API](https://core.telegram.org/bots/api#setchatmenubutton)
- [Cloudflare Quick Tunnel limitations](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/#limitations)
