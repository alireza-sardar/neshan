"""Ranking arithmetic, missing data, geographic edges and interface invariants."""

import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from aiohttp.test_utils import TestClient, TestServer

from google_maps_api import create_app, options
from google_maps_ranking import distance_km, rank_result, ranking_options
from google_maps_search import checkpoint_name, prepare_options, search_browser
from neshan_search import Bounds


def place(identity, rating=4.5, count=10, **kwargs):
    return {
        "id": identity,
        "title": identity,
        "rating": rating,
        "rating_vote_count": count,
        "latitude": 0,
        "longitude": 0,
        "first_seen_at": 100,
        "last_seen_at": 200,
        "field_observed_at": {"rating": 150},
        **kwargs,
    }


def result(*places, query="coffee"):
    return {
        "provider": "google_maps",
        "query": query,
        "count": len(places),
        "locations": list(places),
        "coverage": {"exhaustive": False},
    }


class RankingTests(unittest.TestCase):
    def test_adjusted_rating_shrinks_small_samples_and_keeps_unrated_separate(self):
        ranked = rank_result(
            result(
                place("Sparse", 5, 1),
                place("Established", 4.8, 200),
                place("Unrated", None, None),
            ),
            rating_prior=4,
            relevance_first=False,
        )
        self.assertEqual(
            [p["id"] for p in ranked["locations"]], ["Established", "Sparse", "Unrated"]
        )
        established, sparse, unrated = [p["ranking"] for p in ranked["locations"]]
        self.assertAlmostEqual(established["score"], (200 * 4.8 + 20 * 4) / 220)
        self.assertAlmostEqual(sparse["score"], (5 + 80) / 21)
        self.assertAlmostEqual(sparse["rating_weight"], 1 / 21)
        self.assertEqual(established["evidence_volume"], "high")
        self.assertIsNone(unrated["score"])
        self.assertIsNone(unrated["rank"])
        self.assertEqual(unrated["position"], 3)

    def test_auto_prior_uses_weighted_rated_candidates_only(self):
        ranked = rank_result(
            result(place("A", 4, 100), place("B", 5, 10), place("Unknown", 5, 0))
        )
        self.assertAlmostEqual(ranked["ranking"]["prior_rating_used"], 450 / 110)
        self.assertEqual(ranked["ranking"]["comparison_rating_count"], 110)
        self.assertEqual(ranked["ranking"]["groups"]["unrated"], 1)

    def test_no_ratings_never_fabricates_a_quality_score(self):
        for mode, origin in (
            ("reputation", None),
            ("visibility", None),
            ("nearby", [0, 0]),
        ):
            ranked = rank_result(
                result(place("A", None, None)), ranking=mode, origin=origin
            )
            self.assertIsNone(ranked["ranking"]["prior_rating_used"])
            self.assertIsNone(ranked["locations"][0]["ranking"]["score"])
            self.assertIsNone(ranked["locations"][0]["ranking"]["adjusted_rating"])

    def test_invalid_aggregate_values_are_not_ranked_as_good_or_bad(self):
        invalid = [
            (0, 3),
            (6, 1),
            (float("nan"), 2),
            (True, 10),
            (4, True),
            (4, -1),
            (4, 10**400),
        ]
        ranked = rank_result(
            result(*(place(str(i), r, n) for i, (r, n) in enumerate(invalid)))
        )
        self.assertEqual(ranked["ranking"]["comparison_places"], 0)
        self.assertTrue(all(p["ranking"]["score"] is None for p in ranked["locations"]))

    def test_relevance_grouping_is_explicit_and_can_be_disabled(self):
        source = result(
            place("Boardgame cafe", 4, 50),
            place("Game net", 5, 50, categories=["Boardgame club"]),
            query="بردگیم",
        )
        ranked = rank_result(source)
        self.assertEqual(ranked["locations"][0]["id"], "Boardgame cafe")
        self.assertFalse(ranked["locations"][0]["query_relevance"]["verified"])
        self.assertEqual(ranked["ranking"]["relevance_order"][1], "mixed_evidence")
        ranked = rank_result(source, relevance_first=False)
        self.assertEqual(ranked["locations"][0]["id"], "Game net")

    def test_visibility_uses_rating_count_and_not_captured_review_or_media_count(self):
        ranked = rank_result(
            result(
                place("Many ratings", 4, 100),
                place(
                    "Lots of captured media", 5, 2, photos=[{"url": "example"}] * 1000
                ),
            ),
            ranking="visibility",
            relevance_first=False,
        )
        self.assertEqual(ranked["locations"][0]["ranking"]["score"], 100)
        self.assertEqual(ranked["locations"][0]["id"], "Many ratings")

    def test_distance_across_dateline_antipodes_and_invalid_coordinates(self):
        self.assertAlmostEqual(distance_km([0, 0], 0, 1), 111.195080, places=5)
        self.assertAlmostEqual(distance_km([0, 179], 0, -179), 222.390160, places=5)
        self.assertAlmostEqual(distance_km([0, 0], 0, 180), 20015.114442, places=5)
        self.assertEqual(distance_km([0, 0], 0, 0), 0)
        self.assertIsNone(distance_km([0, 0], None, 0))
        self.assertIsNone(distance_km([0, 0], 91, 0))

    def test_visibility_can_use_known_count_without_inventing_average_rating(self):
        ranked = rank_result(
            result(place("Count only", None, 100), place("Rated", 4, 10)),
            ranking="visibility",
            relevance_first=False,
        )
        first = ranked["locations"][0]["ranking"]
        self.assertEqual(first["score"], 100)
        self.assertIsNone(first["adjusted_rating"])
        self.assertFalse(first["rating_available"])

    def test_nearby_weights_use_distance_and_explain_missing_coordinates(self):
        source = result(
            place("Far", 5, 50, longitude=1),
            place("Near", 4, 50),
            place("No coordinates", 5, 100, latitude=None),
            place("Unrated", None, None),
        )
        ranked = rank_result(
            source,
            ranking="nearby",
            origin=[0, 0],
            nearby_distance_weight=1,
            relevance_first=False,
        )
        self.assertEqual(
            [p["id"] for p in ranked["locations"]],
            ["Near", "Far", "No coordinates", "Unrated"],
        )
        self.assertEqual(ranked["locations"][0]["ranking"]["score"], 100)
        self.assertEqual(
            ranked["locations"][2]["ranking"]["group"], "missing_coordinates"
        )
        self.assertIsNone(ranked["locations"][2]["ranking"]["score"])
        ranked = rank_result(
            source,
            ranking="nearby",
            origin=[0, 0],
            nearby_distance_weight=0,
            relevance_first=False,
        )
        self.assertEqual(ranked["locations"][0]["id"], "Far")

    def test_rankings_are_deterministic_idempotent_and_preserve_source_observations(
        self,
    ):
        original = result(place("b", title="Same"), place("a", title="Same"))
        saved = copy.deepcopy(original)
        ranked = rank_result(original)
        self.assertEqual(original, saved)
        self.assertEqual([p["id"] for p in ranked["locations"]], ["a", "b"])
        self.assertEqual(rank_result(ranked), ranked)
        for p in ranked["locations"]:
            self.assertEqual(p["field_observed_at"], {"rating": 150})
            self.assertEqual(p["last_seen_at"], 200)

    def test_title_mode_preserves_alphabetical_order_without_quality_ranks(self):
        ranked = rank_result(
            result(place("B", 5, 100), place("a", None, None)), ranking="title"
        )
        self.assertEqual([p["id"] for p in ranked["locations"]], ["a", "B"])
        self.assertFalse(ranked["ranking"]["unrated_separate"])
        self.assertTrue(all(p["ranking"]["rank"] is None for p in ranked["locations"]))

    def test_invalid_policy_and_inconsistent_exports_are_rejected(self):
        for invalid in (
            {"ranking": []},
            {"ranking": "unknown"},
            {"ranking": "nearby"},
            {"origin": [91, 0]},
            {"origin": [True, 0]},
            {"origin": [10**400, 0]},
            {"origin": [0]},
            {"rating_smoothing": 0},
            {"rating_smoothing": 10**400},
            {"rating_smoothing": float("nan")},
            {"rating_prior": 0},
            {"nearby_distance_weight": 1.1},
            {"relevance_first": 1},
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                ranking_options(**invalid)
        for invalid in (
            result(place("a"), place("a")),
            {**result(place("a")), "count": 2},
            {**result(place("a")), "provider": "neshan"},
        ):
            with self.assertRaises(ValueError):
                rank_result(invalid)

    def test_ranking_policy_does_not_change_checkpoint_identity(self):
        c1, p1, _, _ = prepare_options("q", province="Isfahan")
        c2, p2, _, _ = prepare_options(
            "q",
            province="Isfahan",
            ranking="nearby",
            origin=[32.65, 51.67],
            rating_smoothing=50,
        )
        self.assertEqual(checkpoint_name(c1, p1), checkpoint_name(c2, p2))


class RankingInterfaceTests(unittest.IsolatedAsyncioTestCase):
    async def test_api_options_and_invalid_nearby_do_not_reach_searcher(self):
        calls = []

        async def searcher(**kwargs):
            calls.append(kwargs)
            return rank_result(
                result(place("A")), ranking=kwargs["ranking"], origin=kwargs["origin"]
            )

        client = TestClient(TestServer(create_app(searcher=searcher)))
        await client.start_server()
        try:
            response = await client.post(
                "/search", json={"query": "q", "ranking": "nearby"}
            )
            self.assertEqual(response.status, 400)
            self.assertFalse(calls)
            response = await client.post(
                "/search",
                json={
                    "query": "q",
                    "ranking": "nearby",
                    "origin": [0, 0],
                    "rating_smoothing": 30,
                    "relevance_first": False,
                },
            )
            self.assertEqual(response.status, 200)
            self.assertEqual((await response.json())["ranking"]["mode"], "nearby")
            self.assertEqual(calls[0]["rating_smoothing"], 30)
            self.assertFalse(calls[0]["relevance_first"])
            self.assertEqual(
                options({"query": "q", "ranking": "visibility"})["ranking"],
                "visibility",
            )
        finally:
            await client.close()

    async def test_cached_export_respects_ranking_without_browser(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cached.sqlite3"
            with patch(
                "playwright.async_api.async_playwright",
                side_effect=AssertionError("unexpected browser"),
            ):
                ranked = await search_browser(
                    "q",
                    scope="bounds",
                    bounds=Bounds(0, 0, 2, 2),
                    min_depth=0,
                    max_requests=0,
                    enrich_requests=0,
                    checkpoint=path,
                    ranking="nearby",
                    origin=[1, 1],
                )
            self.assertEqual(ranked["ranking"]["mode"], "nearby")
            self.assertEqual(ranked["ranking"]["policy"]["origin"], [1, 1])
            self.assertEqual(ranked["count"], 0)
            json.dumps(ranked, allow_nan=False)
