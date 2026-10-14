"""Diagnostic regressions: nested launch encoding, isolated resources and secret-safe errors."""
import json
import unittest
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

from scripts import check_telegram_launch_hash_ui as check


class LaunchUrlTests(unittest.TestCase):
    def test_nested_signed_data_survives_fragment_round_trip(self):
        signed = "auth_date=123&user=%7B%22name%22%3A%22A%2BB%20%D8%B9%22%7D&hash=opaque"
        params = parse_qs(urlsplit(check.launch_url("https://example.test", signed)).fragment)
        self.assertEqual(params["tgWebAppData"], [signed])
        self.assertEqual(params["tgWebAppVersion"], ["8.0"])
        self.assertEqual(parse_qs(params["tgWebAppData"][0]), parse_qs(signed))

    def test_rejects_unsafe_public_urls(self):
        for url in ("http://example.test", "https://user:password@example.test",
                    "https://example.test/#secret", "https://example.test/?secret=1"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                check.launch_url(url, "dummy")

    def test_blocks_maps_and_noncheck_actions(self):
        origin = "https://example.test"
        for method, path in check.ALLOWED:
            self.assertTrue(check.permitted(method, origin + path, origin))
        for method, url in (("GET", origin + "/api/jobs/private"),
                            ("GET", origin + "/api/saved-searches"),
                            ("POST", origin + "/api/search"),
                            ("POST", origin + "/api/tours/id/quote"),
                            ("POST", "https://other.test/api/session"),
                            ("GET", origin + "/api/me?secret=1")):
            self.assertFalse(check.permitted(method, url, origin))


class LaunchCheckTests(unittest.IsolatedAsyncioTestCase):
    async def test_sdk_failure_sanitizes_signed_url_and_closes_only_owned_context(self):
        private = "auth_date=1&hash=PRIVATE-TEST-SIGNATURE"
        closed, visited = [], []

        class Page:
            def on(self, _event, _handler):
                pass

            async def goto(self, url, **_kwargs):
                visited.append(url)

            async def wait_for_function(self, _expression, **_kwargs):
                raise RuntimeError("Failed at " + visited[0])

        class Context:
            pages = []

            async def route(self, pattern, handler):
                self.pattern, self.guard = pattern, handler

            async def new_page(self):
                return Page()

            async def close(self):
                closed.append("owned")

        owned = Context()
        operator_page = SimpleNamespace(is_closed=lambda: False)

        class Browser:
            contexts = [SimpleNamespace(pages=[operator_page])]

            async def new_context(self, **kwargs):
                self.options = kwargs
                return owned

        browser = Browser()

        class Chrome:
            async def connect_over_cdp(self, _url, **_kwargs):
                return browser

        class Playwright:
            async def __aenter__(self):
                return SimpleNamespace(chromium=Chrome())

            async def __aexit__(self, *_args):
                pass

        class Lane:
            def __init__(self, *_args):
                pass

            def close(self):
                closed.append("lane")

        report = await check.run_check("https://example.test", signer=lambda: private,
                                       playwright=Playwright, lane_factory=Lane)
        self.assertFalse(report["passed"])
        self.assertEqual(report["stage"], "sdk-and-login")
        self.assertEqual(report["error_type"], "RuntimeError")
        self.assertNotIn("PRIVATE-TEST-SIGNATURE", json.dumps(report))
        self.assertNotIn("tgWebAppData", json.dumps(report))
        self.assertTrue(report["operator_tabs_preserved"])
        self.assertEqual(closed, ["owned", "lane"])
        self.assertEqual(browser.options["viewport"]["width"], 390)
        self.assertEqual(parse_qs(urlsplit(visited[0]).fragment)["tgWebAppData"], [private])

        continued, aborted = [], []
        class Route:
            request = SimpleNamespace(method="POST", url="https://example.test/api/session")

            async def abort(self):
                aborted.append(True)

            async def continue_(self):
                continued.append(True)

        route = Route()
        await owned.guard(route)
        await owned.guard(route)
        route.request = SimpleNamespace(method="GET", url="https://example.test/api/jobs/private")
        await owned.guard(route)
        self.assertEqual(continued, [True])
        self.assertEqual(aborted, [True, True])


if __name__ == "__main__":
    unittest.main()
