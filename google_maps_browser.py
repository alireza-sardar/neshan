"""Google Maps UI transport in an owned page of operator Chrome."""

from __future__ import annotations

import asyncio
import re
from collections import Counter
from urllib.parse import parse_qs, quote, unquote, urlsplit

from google_maps_fields import (
    GoogleMapsError,
    at,
    decode_payload,
    decode_rpc_payloads,
    image_key,
    is_place,
    normalize_link,
    normalize_place,
    photo_records,
    search_places,
)

EMPTY_SEARCH_PATTERN = r"No results|couldn.t find|can.t find|cannot find|نتیجه.?ای یافت|پیدا نکرد|نتوانست.*پیدا|نمی.?تواند.*پیدا کند|پیدا نشد|یافت نشد"


def empty_search(text):
    return bool(re.search(EMPTY_SEARCH_PATTERN, text, re.IGNORECASE))


class ActionBudget:
    def __init__(self, limit):
        self.limit, self.used = limit, 0

    @property
    def remaining(self):
        return self.limit - self.used

    def take(self):
        if not self.remaining:
            raise GoogleMapsError("Google Maps action budget exhausted")
        self.used += 1


class GoogleMapsBrowser:
    def __init__(self, page, rate, language="en"):
        self.page, self.rate, self.language = page, rate, language
        self.query = None
        self.phase = None
        self.records = {}
        self.detail_records = {}
        self.photos = {}
        self.resource_target = None
        self.tasks = set()
        self.batches = 0
        self.network_reads = 0
        self.warnings = set()
        self.warning_counts = Counter()
        self.capture_counts = Counter()
        self.active_place = None
        self.reused_detail_views = 0
        self.block_status = None
        self.block_retry_after = None
        self.page.on("response", self._response)

    def warn(self, message, phase=None):
        self.warnings.add(message)
        self.warning_counts[(phase or self.phase or "unknown") + ": " + message] += 1

    def _response(self, response):
        parsed = urlsplit(response.url)
        params = parse_qs(parsed.query)
        search = (
            parsed.hostname == "www.google.com"
            and parsed.path == "/search"
            and params.get("tbm") == ["map"]
            and params.get("q") == [self.query]
        )
        detail = (
            parsed.hostname == "www.google.com" and parsed.path == "/maps/preview/place"
        )
        resource_rpc = (
            parsed.hostname in ("www.google.com", "maps.google.com")
            and parsed.path.startswith(
                (
                    "/maps/rpc/",
                    "/maps/photometa",
                    "/maps/preview/",
                    "/maps/_/MapsWizUi/",
                    "/_/MapsUi/",
                )
            )
            and response.request.resource_type in ("xhr", "fetch")
        )
        if resource_rpc and response.status in (403, 429):
            self.block_status = response.status
            self.block_retry_after = response.headers.get("retry-after")
        photo_rpc = (
            parsed.hostname == "www.google.com"
            and parsed.path == "/maps/_/MapsWizUi/data/batchexecute"
            and self.phase == "photos"
        )
        if not (search or detail or photo_rpc):
            return
        self.network_reads += 1
        if response.status in (403, 429):
            self.block_status = response.status
            self.block_retry_after = response.headers.get("retry-after")
        if response.status != 200:
            return
        phase = self.phase

        async def consume():
            try:
                body = await asyncio.wait_for(response.text(), timeout=15)
                if photo_rpc and phase == "photos" and self.resource_target:
                    for method, payload in decode_rpc_payloads(body):
                        if method != "hspqX":
                            continue
                        for photo in photo_records(payload):
                            if photo.get("place_cid") == self.resource_target["cid"]:
                                self.photos[image_key(photo["url"])] = photo
                    return
                data = decode_payload(body)
                if search and phase == "search":
                    if is_place(at(data, 6)) and not isinstance(at(data, 64), list):
                        self._accept([data[6]])
                    else:
                        self._accept(search_places(data))
                    self.batches += 1
                elif detail and phase == "details" and is_place(at(data, 6)):
                    row = normalize_place(data[6], full=True)
                    self.detail_records[row["id"]] = (data[6], row)
            except GoogleMapsError as exc:
                self.warn(str(exc), phase)
            except Exception as exc:  # noqa: BLE001 - async response boundary; retain sanitized failure class
                self.warn(
                    "Google Maps response read failed (" + type(exc).__name__ + ")",
                    phase,
                )

        task = asyncio.create_task(consume())
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)

    def _accept(self, records, source="network"):
        for record in records:
            row = normalize_place(record)
            if row["id"] not in self.records:
                self.capture_counts[source + "_places"] += 1
            self.records[row["id"]] = row

    async def drain(self):
        while self.tasks:
            await asyncio.gather(*tuple(self.tasks))

    async def check_block(self):
        host = urlsplit(self.page.url).hostname or ""
        challenge = (
            host in ("consent.google.com", "sorry.google.com")
            or "/sorry/" in self.page.url
        )
        if not challenge:
            challenge = bool(
                await self.page.locator(
                    'iframe[src*="recaptcha"],form[action*="/sorry/"]'
                ).count()
            )
        if challenge or self.block_status:
            self.rate.set("google_success_streak", 0)
            status = self.block_status or 403
            until = self.rate.failed(status, self.block_retry_after, 0)
            if challenge or status == 403:
                until = max(until, self.rate.clock() + 300)
                self.rate.set("cooldown_until", until)
            raise GoogleMapsError(
                "Google Maps presented an access or consent challenge; resolve it in Chrome before resuming",
                status=status,
                retry_at=until,
            )

    async def act(self, operation, budget):
        await self.rate.ready()
        budget.take()
        self.rate.attempted()
        try:
            result = await asyncio.wait_for(operation(), timeout=60)
            await self.drain()
            await self.check_block()
            successes = self.rate.get("google_success_streak", 0) + 1
            self.rate.set("google_success_streak", successes)
            if successes >= 30:
                self.rate.set(
                    "adaptive_delay",
                    max(
                        self.rate.delay,
                        self.rate.get("adaptive_delay", self.rate.delay) * 0.8,
                    ),
                )
                self.rate.set("google_success_streak", 0)
                self.rate.set("rate_limit_streak", 0)
            return result
        except GoogleMapsError:
            raise
        except Exception as exc:
            self.rate.set("google_success_streak", 0)
            until = self.rate.failed(None, None, 0)
            raise GoogleMapsError(
                "Google Maps browser action failed (" + type(exc).__name__ + ")",
                retry_at=until,
            ) from exc

    async def _state(self):
        # Only read maps payload strings. Other initialization fields can contain
        # operator history, saved-list membership and browser identity.
        texts = await self.page.evaluate("""() => {
            const out=[]; let visited=0;
            function walk(x,depth=0) {
                if (++visited>20000 || depth>12) return;
                if (typeof x==='string' && x.startsWith(")]}'") && x.length<5000000) out.push(x);
                else if (Array.isArray(x)) x.forEach(v=>walk(v,depth+1));
                else if (x && typeof x==='object') Object.values(x).forEach(v=>walk(v,depth+1));
            }
            walk(window.APP_INITIALIZATION_STATE?.[3]); return out;
        }""")
        for text in texts:
            try:
                data = decode_payload(text)
                if self.phase == "search":
                    # Requests are also represented here; only index-64 results qualify.
                    if isinstance(at(data, 64), list):
                        self._accept(search_places(data), "initialization")
                    elif (
                        is_place(at(data, 6))
                        and not await self.page.locator('[role="feed"]').count()
                    ):
                        self._accept([data[6]], "initialization")
                elif is_place(at(data, 6)):
                    row = normalize_place(data[6], full=True)
                    self.detail_records[row["id"]] = (data[6], row)
            except GoogleMapsError:
                continue

    async def _dom_results(self):
        links = await self.page.locator(
            '[role="feed"] a[href*="/maps/place/"]'
        ).evaluate_all(
            "xs => xs.map(x=>({href:x.href,label:x.getAttribute('aria-label')}))"
        )
        for link in links:
            row = normalize_link(link)
            if row and row["id"] not in self.records:
                self.records[row["id"]] = row
                self.capture_counts["dom_link_places"] += 1
        return len(links)

    async def search(self, query, bounds, zoom, budget, *, max_pages=3, max_scrolls=30):
        await self.drain()
        self.active_place = None
        captures_before = self.capture_counts.copy()
        self.query, self.phase = query, "search"
        self.records, self.detail_records, self.warnings = {}, {}, set()
        self.batches, self.block_status = 0, None
        self.block_retry_after = None
        lng, lat = (bounds.west + bounds.east) / 2, (bounds.south + bounds.north) / 2
        url = (
            "https://www.google.com/maps/search/"
            + quote(query, safe="")
            + f"/@{lat:.7f},{lng:.7f},{zoom:.2f}z?hl={self.language}"
        )

        async def navigate():
            response = await self.page.goto(
                url, wait_until="domcontentloaded", timeout=45000
            )
            if response and response.status in (403, 429):
                self.block_status = response.status
            await self.check_block()
            await self.page.wait_for_function(
                """pattern => document.querySelector('[role=feed]') ||
                (document.querySelector('h1') && location.href.includes('!1s0x')) ||
                new RegExp(pattern,'i').test(document.body.innerText)""",
                arg=EMPTY_SEARCH_PATTERN,
                timeout=25000,
            )
            await self.page.wait_for_timeout(1000)

        await self.act(navigate, budget)
        await self._state()
        links = await self._dom_results()
        if (
            not self.records
            and not await self.page.locator('[role="feed"]').count()
            and await self.page.locator("h1").count()
        ):
            single = normalize_link(
                {
                    "href": self.page.url,
                    "label": await self.page.locator("h1").first.inner_text(),
                }
            )
            if single:
                self.records[single["id"]] = single
                self.capture_counts["single_place_link_places"] += 1
        batches = max(self.batches, 1 if self.records else 0)
        end = False
        reason = "page_limit"
        no_growth = 0
        for _ in range(max_scrolls):
            text = await self.page.locator("body").inner_text()
            if (
                "You've reached the end of the list." in text
                or "به پایان فهرست" in text
            ):
                end, reason = True, "list_end"
                break
            feed = self.page.locator('[role="feed"]').first
            if not await feed.count():
                if self.records or empty_search(text):
                    end, reason = (
                        True,
                        "single_place" if self.records else "empty_search",
                    )
                    break
                raise GoogleMapsError(
                    "Google Maps did not expose a recognized search state"
                )
            if batches >= max_pages:
                break
            if not budget.remaining:
                reason = "action_budget"
                break
            before = len(self.records)
            old_links = links

            async def scroll(feed=feed):
                await feed.evaluate(
                    "x=>{x.scrollTop=x.scrollHeight; x.dispatchEvent(new Event('scroll'));}"
                )
                await self.page.wait_for_timeout(1600)

            await self.act(scroll, budget)
            await self._state()
            links = await self._dom_results()
            batches = max(batches, self.batches)
            no_growth = (
                no_growth + 1
                if len(self.records) == before and links <= old_links
                else 0
            )
            if no_growth >= 4:
                reason = "stalled_list"
                break
        else:
            reason = "scroll_limit"
        if links and not self.records:
            raise GoogleMapsError(
                "Google Maps returned cards with no valid place identities"
            )
        return {
            "locations": list(self.records.values()),
            "list_end_observed": end,
            "stop_reason": reason,
            "batches": batches,
            "warnings": sorted(self.warnings),
            "capture_counts": dict(self.capture_counts - captures_before),
        }

    async def details(self, location, budget, *, full=False, max_pages=2):
        await self.drain()
        self.active_place = None
        self.phase, self.block_status = "details", None
        self.block_retry_after = None
        self.detail_records = {}
        # Navigation uses a public CID, avoiding authuser, psi and tracking tokens.
        url = f"https://www.google.com/maps?cid={location['cid']}&hl={self.language}"

        async def navigate():
            response = await self.page.goto(
                url, wait_until="domcontentloaded", timeout=45000
            )
            if response and response.status in (403, 429):
                self.block_status = response.status
            await self.check_block()
            await self.page.locator("h1").first.wait_for(timeout=25000)
            await self.page.wait_for_timeout(1200)

        await self.act(navigate, budget)
        await self._state()
        matching = next(
            (
                pair
                for _, pair in self.detail_records.items()
                if pair[1]["feature_id"] == location["feature_id"]
            ),
            None,
        )
        if matching is None:
            raise GoogleMapsError(
                "Google Maps details did not match the requested place"
            )
        from google_maps_enrichment import overview_fields

        record, row = matching
        row = normalize_place(record, full=True)
        row.update(await overview_fields(self.page))
        self.active_place = row
        return row

    async def resource_details(self, location, budget):
        """Reuse only this owned page's validated place while its identity agrees."""
        row = self.active_place
        url = urlsplit(self.page.url)
        feature = re.search(
            r"!1s(0x[0-9a-f]+:0x[0-9a-f]+)(?:!|$)", unquote(url.path + url.query)
        )
        same_url_identity = row and (
            feature is not None
            and feature[1] == row["feature_id"]
            or parse_qs(url.query).get("cid") == [str(row["cid"])]
        )
        tabs = self.page.get_by_role("tab")
        if (
            row
            and row["feature_id"] == location["feature_id"]
            and url.hostname == "www.google.com"
            and same_url_identity
            and await tabs.count()
        ):
            self.reused_detail_views += 1
            return row, True
        return await self.details(location, budget), False

    async def resource(self, kind, location, budget, *, pages, limit, save):
        from google_maps_enrichment import collect_resource

        return await collect_resource(
            self, kind, location, budget, pages=pages, limit=limit, save=save
        )

    async def close(self):
        self.page.remove_listener("response", self._response)
        if self.tasks:
            for task in self.tasks:
                task.cancel()
            await asyncio.gather(*tuple(self.tasks), return_exceptions=True)
