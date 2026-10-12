import asyncio
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from unittest.mock import AsyncMock

from travel_crawlers.base import BaseTravelCrawler
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.catalog_verify import verify_catalog
from travel_crawlers.domain import CrawlBudget, CrawlScope, Party, QuoteRequest, TourReference, Traveler
from travel_crawlers.registry import create_crawler
from travel_crawlers.agencies.hipersia.config import ORIGIN, SEEDS
from travel_crawlers.agencies.hipersia.crawl import MAX_BYTES, PublicHTTP, collect
from travel_crawlers.agencies.hipersia.extract import clean, parse_detail, parse_listing, scoped_url
from travel_crawlers.agencies.hipersia.normalize import date_value, price_components, program
from travel_crawlers.agencies.hipersia.provider import HipersiaCrawler
from travel_crawlers.agencies.hipersia.store import Store, digest, writer_lock

FIXTURES = Path(__file__).parent / "fixtures" / "hipersia"


def fixture(name):
    return (FIXTURES / name).read_text()


def seed_archive(path):
    with Store(path) as store:
        for menu in (5, 7):
            url = ORIGIN + f"/servicelist?menuId={menu}"
            facts, html = parse_listing(fixture(f"listing-{menu}.html"), url)
            snap = store.snapshot(url, "category_card", html, facts, digest(html), "2026-10-11T14:00:00+00:00")
            cards = {c["service_id"]: c for c in facts["cards"]}
            store.membership(url, cards, {sid: snap for sid in cards}, complete=True)
        for sid in ("90907", "109102", "92431", "111689"):
            facts, html = parse_detail(fixture(f"detail-{sid}.html"), sid)
            snap = store.snapshot(ORIGIN + "/service/" + sid, "detail_page", html, facts, digest(html), "2026-10-11T14:00:00+00:00")
            store.detail(sid, snap)
        # Fixture archive contains only these four successful observations.
        store.db.execute("DELETE FROM details WHERE snapshot_id IS NULL")
        store.db.commit()


class SourceTests(unittest.TestCase):
    def test_native_lists_ignore_navigation_and_deduplicate(self):
        facts, html = parse_listing(fixture("listing-5.html") + '<h2><a href="/service/100550">ویزای ژاپن</a></h2>', SEEDS[0])
        self.assertEqual(facts["total"], 6)
        self.assertEqual(len(facts["cards"]), 6)
        self.assertNotIn("100550", [c["service_id"] for c in facts["cards"]])
        self.assertEqual(next(c for c in facts["cards"] if c["service_id"] == "90907")["price"], "435,000,000ریال + $2,840")
        self.assertFalse(facts["pages"])
        self.assertNotIn("ویزای ژاپن", html)

    def test_scope_rejects_foreign_visa_and_sensitive_parameters(self):
        for url in ("https://evil.test/servicelist?menuId=5", "/servicelist?menuId=3", "/servicelist?menuId=5&token=x",
                    "/servicelist?menuId=5&menuId=7", "https://user:pass@www.hipersia.com/servicelist?menuId=5", "/rasa"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                scoped_url(url)
        self.assertEqual(scoped_url("https://hipersia.com/service/90907/تور", detail=True), ORIGIN + "/service/90907")
        with self.assertRaises(ValueError):
            scoped_url("/service/90907?session=x", detail=True)

    def test_paging_is_observed_and_same_menu_only(self):
        facts, _ = parse_listing(fixture("listing-5.html") + '<a href="/servicelist?menuId=5&page=2">بعد</a><a href="/servicelist?menuId=7&page=2">other</a>', SEEDS[0])
        self.assertEqual(facts["pages"], [ORIGIN + "/servicelist?menuId=5&page=2"])

    def test_public_snapshot_excludes_private_and_payment_content(self):
        html = fixture("detail-111689.html").replace('<h1', '<script>secret cookie</script><form><input name="csrf" value="private"></form><table><tr><td>شماره حساب</td><td>private-bank</td></tr></table><h1', 1)
        facts, snapshot = parse_detail(html, "111689")
        for forbidden in ("<script", "csrf", "private-bank", "secret cookie", "شماره شبا", "data-start"):
            self.assertNotIn(forbidden, snapshot)
            self.assertNotIn(forbidden, facts["text"])
        with self.assertRaises(ValueError):
            parse_detail(html, "123")
        with self.assertRaises(ValueError):
            parse_detail("<h1>challenge</h1>", "111689")

    def test_dates_prices_and_repeated_stays(self):
        self.assertEqual(date_value("پنج شنبه 1401/11/20")[1][0].iso_date, "2023-02-09")
        self.assertIsNone(date_value("20 بهمن")[1][0].iso_date)
        self.assertFalse(date_value("20 بهمن")[1][0].year_known)
        self.assertIsNone(date_value("1401/13/99")[1][0].iso_date)
        c = price_components("۰ ریال + $1,250", "offer", "source", "unknown")
        self.assertEqual([(x.currency_code, x.amount_decimal) for x in c], [("IRR", "0"), ("USD", "1250")])
        self.assertEqual(price_components("نامشخص", "offer", "source", "unknown"), [])
        _, stops = program("برنامه سفر\nروز اول (پکن): اقامت\nروز دوم (شانگهای): اقامت\nروز سوم (پکن): اقامت\nخدمات تور\nflight")
        self.assertEqual([x.name for x in stops], ["پکن", "شانگهای", "پکن"])

    def test_readonly_absence_and_writer_lock(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "absent.sqlite3"
            with self.assertRaises(Exception):
                Store(path, readonly=True)
            self.assertFalse(path.exists())
            with writer_lock(path), self.assertRaises(RuntimeError), writer_lock(path):
                pass


class IntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "archive.sqlite3"
        seed_archive(self.path)
        self.crawler = HipersiaCrawler(archive_db=self.path)

    async def asyncTearDown(self):
        self.tmp.cleanup()

    async def bundle(self, sid):
        ref = TourReference(id="hipersia:" + sid, agency_id="hipersia", source_url=ORIGIN + "/service/" + sid,
                            source_kind="public_tour", source_key=sid)
        return self.crawler.validate(self.crawler.normalize_tour(await self.crawler.collect_tour(ref)))

    async def test_retained_abc_and_archive_help_without_io(self):
        self.assertIsInstance(self.crawler, BaseTravelCrawler)
        self.assertEqual(self.crawler.agency.id, "hipersia")
        self.assertFalse(self.crawler.capabilities.dynamic_quotes)
        from travel_crawlers.agencies.hipersia.cli import main as archive_main
        with patch("sqlite3.connect", side_effect=AssertionError("Help opened DB")), patch("aiohttp.ClientSession", side_effect=AssertionError("Help started HTTP")):
            for command in ("crawl", "status", "verify"):
                with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as exc:
                    archive_main([command, "--help"])
                self.assertEqual(exc.exception.code, 0)
            with self.assertRaises(ValueError):
                create_crawler("hipersia")
        request = QuoteRequest(agency_id="hipersia", tour_id="x", party=Party(travelers=[Traveler(id="a", category="adult")]))
        result = await self.crawler.quote(request)
        self.assertEqual(result.status, "unsupported")
        self.assertEqual(result.request, request)

    async def test_archived_status_and_verify_are_read_only(self):
        from travel_crawlers.agencies.hipersia.cli import main as archive_main

        with patch("aiohttp.ClientSession", side_effect=AssertionError("Archive inspection started HTTP")):
            for command in ("status", "verify"):
                output = io.StringIO()
                with self.subTest(command=command), contextlib.redirect_stdout(output):
                    self.assertEqual(archive_main([command, "--db", str(self.path)]), 0)
                self.assertIsInstance(json.loads(output.getvalue()), dict)

    async def test_source_based_bundles(self):
        brazil = await self.bundle("90907")
        self.assertEqual(len(brazil.product.itinerary), 12)
        self.assertEqual([x.name for x in brazil.product.destination_stops], ["سائوپائولو", "مانائوس", "ایگواسو", "ریودوژانیرو"])
        self.assertEqual(brazil.product.origin_options[0].name, "فرودگاه امام خمینی")
        self.assertEqual(brazil.departures[0].availability_status, "expired")
        self.assertEqual(len(brazil.offers), 3)
        self.assertEqual([c.amount_decimal for c in brazil.offers[1].price_lines[0].components], ["235000000", "2700"])
        self.assertEqual(brazil.offers[0].price_lines[0].traveler_category, "unspecified")
        self.assertEqual(brazil.offers[0].price_lines[0].charge_basis, "per_person")
        self.assertIsNone(brazil.product.currently_offered)
        china = await self.bundle("109102")
        self.assertEqual(china.product.duration.nights, 8)
        self.assertEqual(len(china.product.itinerary), 9)
        self.assertEqual([x.name for x in china.product.destination_stops], ["پکن", "شانگهای"])
        self.assertEqual([x.name for x in china.hotels], ["MERCURE WANSHANG", "SAN WANT"])
        self.assertEqual([s.nights for s in china.accommodation_options[0].stay_items], [4, 4])
        self.assertEqual(china.offers[0].price_kind, "unknown")
        self.assertTrue(china.offers[0].policies.cancellation_rules)
        iran = await self.bundle("92431")
        self.assertEqual(len(iran.product.itinerary), 14)
        self.assertEqual([x.name for x in iran.product.destination_stops], ["تهران", "کاشان", "اصفهان", "یزد", "شیراز"])
        self.assertEqual(iran.departures[0].schedule_type, "on_request")
        self.assertIsNone(iran.departures[0].start.iso_date)
        rey = await self.bundle("111689")
        self.assertEqual(len(rey.product.itinerary), 1)
        self.assertFalse(rey.product.origin_options)
        self.assertFalse(rey.product.destination_stops)
        self.assertTrue(rey.product.itinerary[0].description)
        for bundle in (brazil, china, iran, rey):
            self.assertTrue(bundle.evidence)
            self.assertTrue(all(o.requires_confirmation and o.capacity is None for o in bundle.offers))

    async def test_offline_checkpoint_resume_and_version_retry(self):
        catalog_path = Path(self.tmp.name) / "catalog.sqlite3"
        with patch("aiohttp.ClientSession", side_effect=AssertionError("Offline import used network")), TourCatalog(catalog_path) as catalog:
            first = [e async for e in self.crawler.crawl(catalog)]
            self.assertEqual(first[-1].saved, 4)
            self.assertEqual(first[-1].failed, 0)
            again = [e async for e in self.crawler.crawl(catalog)]
            self.assertEqual(again[-1].skipped, 4)
            self.assertTrue(verify_catalog(catalog)["passed"])
            self.crawler.normalizer_version += "-test"
            changed = [e async for e in self.crawler.crawl(catalog)]
            self.assertEqual(changed[-1].saved, 4)
            catalog.save_checkpoint("hipersia", "hipersia:90907", None, "failed", "failed")
            retry = [e async for e in self.crawler.crawl(catalog)]
            self.assertEqual(retry[-1].saved, 1)
        self.assertNotEqual(catalog_path, self.path)

    async def test_cross_agency_and_corrupt_snapshot_rejected(self):
        ref = TourReference(id="x", agency_id="other", source_url=ORIGIN, source_kind="tour", source_key="90907")
        with self.assertRaises(ValueError):
            await self.crawler.collect_tour(ref)
        with Store(self.path) as store:
            store.db.execute("UPDATE snapshots SET html=html||'corrupt' WHERE kind='detail_page'")
            store.db.commit()
            self.assertFalse(store.verify()["passed"])
        with self.assertRaises(ValueError):
            await self.bundle("90907")

    async def test_optional_program_source_typos_and_generic_hotels(self):
        with Store(self.path) as store:
            for sid in ("119012", "92388", "90944", "90945"):
                facts, html = parse_detail(fixture(f"detail-{sid}.html"), sid)
                snap = store.snapshot(ORIGIN + "/service/" + sid, "detail_page", html, facts, digest(html))
                store.detail(sid, snap)
        shiraz = await self.bundle("119012")
        self.assertEqual(len(shiraz.product.itinerary), 6)
        self.assertTrue(shiraz.product.duration.flexible)
        self.assertFalse(shiraz.product.destination_stops)
        self.assertIsNone(shiraz.product.route_order_known)
        self.assertIn("3 روز", shiraz.product.extra_attributes["itinerary_selection_text"])
        classic = await self.bundle("92388")
        self.assertEqual(len(classic.product.itinerary), 14)
        self.assertIn("non_monotonic_source_day_labels", classic.product.quality_flags)
        self.assertEqual([x.name for x in classic.product.destination_stops], ["تهران", "اصفهان", "شیراز", "کرمان", "یزد", "تهران"])
        self.assertIsNone(classic.product.itinerary[-2].location)
        peru = await self.bundle("90944")
        self.assertEqual(peru.product.destination_stops[-1].name, "لیما")
        self.assertFalse((await self.bundle("90945")).product.itinerary)

    async def test_failed_live_refresh_retains_archive_but_emits_failure(self):
        with Store(self.path) as store:
            previous = store.observation("90907")["detail"]["id"]
            store.detail("90907", error="fixture refresh failed")
            self.assertEqual(store.observation("90907")["detail"]["id"], previous)
        report = {"selected_ids": ["90907"], "completeness": "partial", "failed": 1}
        with patch("travel_crawlers.agencies.hipersia.provider.collect", new=AsyncMock(return_value=report)), TourCatalog(Path(self.tmp.name) / "failed-catalog.sqlite3") as catalog:
            events = [e async for e in self.crawler.crawl(catalog, CrawlScope(archive_only=False))]
            self.assertEqual(events[-1].failed, 1)
            self.assertEqual(events[-1].saved, 0)
            offline = [e async for e in self.crawler.crawl(catalog)]
            self.assertEqual(offline[-1].saved, 4)
            self.assertEqual(offline[-1].failed, 0)
        refs = [r.source_key async for r in self.crawler.discover_tours(CrawlScope(urls=[SEEDS[0]]))]
        self.assertEqual(refs, ["109102", "90907"])


class CollectionTests(unittest.IsolatedAsyncioTestCase):
    async def test_http_retries_body_cap_and_robots_fail_closed(self):
        class Response:
            def __init__(self, status, body):
                self.status, self.body, self.content = status, body, self
                self.headers = {"Content-Type": "text/html"}

            async def __aenter__(self):
                return self

            async def __aexit__(self, *_):
                pass

            async def iter_chunked(self, size):
                for i in range(0, len(self.body), size):
                    yield self.body[i:i + size]

        class Session:
            def __init__(self, responses):
                self.responses, self.calls = list(responses), 0

            def get(self, *_args, **_kwargs):
                self.calls += 1
                return self.responses.pop(0)

        metrics = {"requests": 0, "response_bytes": 0}
        session = Session([Response(503, b""), Response(429, b""), Response(200, b"public")])
        http = PublicHTTP(session, CrawlBudget(), metrics)
        with self.assertRaises(ValueError):
            await http.get(ORIGIN + "/service/90907")
        self.assertEqual(session.calls, 0)
        http.robots.parse(["User-agent: *", "Disallow: /rasa"])
        with patch.object(http.pacer, "wait", new=AsyncMock()), patch("asyncio.sleep", new=AsyncMock()):
            body, _ = await http.get(ORIGIN + "/service/90907")
            self.assertEqual(body, "public")
            self.assertEqual(metrics["requests"], 3)
            with self.assertRaises(ValueError):
                await http.get(ORIGIN + "/rasa/file")
            session.responses.append(Response(200, b"x" * (MAX_BYTES + 1)))
            with self.assertRaisesRegex(ValueError, "cap"):
                await http.get(ORIGIN + "/service/90907")

    async def test_cutoff_failure_resume_and_partial_inventory_retention(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "archive.sqlite3"
            calls, failures = [], {"90493"}

            async def fake(http, url, *, robots=False):
                calls.append(url)
                http.metrics["requests"] += 1
                if robots:
                    return "User-agent: *\nDisallow: /rasa\nDisallow: /tools", "robots"
                if "servicelist" in url:
                    body = fixture("listing-5.html")
                else:
                    sid = url.rsplit("/", 1)[1]
                    if sid in failures:
                        raise RuntimeError("fixture detail failure")
                    body = fixture("detail-109102.html") if sid == "109102" else fixture("detail-90907.html").replace("90907", sid)
                return body, digest(body)

            with patch("travel_crawlers.agencies.hipersia.crawl.PublicHTTP.get", new=fake):
                # Numeric-string order starts with China then the aurora tour.
                first = await collect(path, seeds=[SEEDS[0]], budget=CrawlBudget(max_tours=2))
                self.assertEqual((first["saved"], first["failed"]), (1, 1))
                self.assertEqual(first["completeness"], "partial")
                with Store(path) as store:
                    before = store.db.execute("SELECT snapshot_id FROM details WHERE service_id='109102'").fetchone()[0]
                failures.clear()
                second = await collect(path, seeds=[SEEDS[0]], budget=CrawlBudget(max_tours=1))
                self.assertEqual((second["saved"], second["skipped"]), (1, 1))
                with Store(path) as store:
                    self.assertEqual(before, store.db.execute("SELECT snapshot_id FROM details WHERE service_id='109102'").fetchone()[0])
                    self.assertTrue(store.verify()["passed"])
            partial_html = fixture("listing-5.html").replace("6 رکورد یافت شد", "99 رکورد یافت شد")
            async def partial(http, url, *, robots=False):
                return ("User-agent: *", "robots") if robots else (partial_html, digest(partial_html))
            with patch("travel_crawlers.agencies.hipersia.crawl.PublicHTTP.get", new=partial):
                third = await collect(path, seeds=[SEEDS[0]], budget=CrawlBudget(max_tours=1), refresh=True)
                self.assertEqual(third["lists"][0]["completeness"], "partial")
            with Store(path, readonly=True) as store:
                self.assertEqual(store.status()["visible_tours"], 6)
                self.assertEqual(store.db.execute("SELECT COUNT(*) FROM details WHERE snapshot_id IS NOT NULL").fetchone()[0], 2)


if __name__ == "__main__":
    unittest.main()
