from pathlib import Path

from travel_crawlers.base import BaseTravelCrawler
from travel_crawlers.core.browser import DEFAULT_CDP_URL, validate_cdp_url
from travel_crawlers.domain import CrawlerCapabilities, RawTourObservation, TourReference

from .config import IDENTITY, ORIGIN, SLUG, default_archive
from .crawl import CollectionLimits, collect
from .normalize import VERSION, normalize
from .extract import scoped_url
from .store import Store, writer_lock


class HipersiaCrawler(BaseTravelCrawler):
    normalizer_version = VERSION

    def __init__(self, *, archive_db=None, cdp_url=DEFAULT_CDP_URL, limits=None):
        self.archive_db = Path(archive_db) if archive_db else default_archive()
        self.cdp_url = validate_cdp_url(cdp_url)
        self._report = None
        self.limits = limits or CollectionLimits()

    @property
    def agency(self):
        return IDENTITY.model_copy(deep=True)

    @property
    def capabilities(self):
        return CrawlerCapabilities(fixed_departures=True, date_windows=True, hotel_options=True,
                                   transport_details=True, cancellation_rules=True, refresh_supported=True)

    async def refresh(self, scope, budget):
        if scope.archive_only:
            self._report = None
            if not self.archive_db.is_file():
                raise FileNotFoundError("Hipersia archive does not exist; collect first")
            with writer_lock(self.archive_db), Store(self.archive_db) as store:
                store.reprocess()
        else:
            self._report = await collect(self.archive_db, budget=budget, seeds=scope.urls or None, refresh=True, limits=self.limits)

    def coverage(self):
        if self._report is not None:
            return self._report
        with Store(self.archive_db, readonly=True) as store:
            status = store.status()
        return {"scope": "archived native Hipersia list tours", "completeness": "archive_only",
                "last_collection": status["last_run"]}

    async def discover_tours(self, scope):
        seeds = {scoped_url(url) for url in scope.urls}
        with Store(self.archive_db, readonly=True) as store:
            for row in store.references(include_unlisted=scope.include_unlisted):
                sid = row["service_id"]
                if seeds and not any(store.db.execute("SELECT 1 FROM members WHERE service_id=? AND seed=?", (sid, seed)).fetchone() for seed in seeds):
                    continue
                if self._report is not None and sid not in self._report["selected_ids"]:
                    continue
                yield TourReference(id=f"{SLUG}:{sid}", agency_id=SLUG, source_url=f"{ORIGIN}/service/{sid}",
                                    source_kind="public_tour", source_key=sid)

    async def collect_tour(self, reference):
        if reference.agency_id != SLUG or reference.id != f"{SLUG}:{reference.source_key}" or reference.source_url != f"{ORIGIN}/service/{reference.source_key}":
            raise ValueError("Reference does not belong to Hipersia")
        with Store(self.archive_db, readonly=True) as store:
            value = store.observation(reference.source_key)
        if self._report is not None and value["detail_status"] == "failed":
            raise RuntimeError("Hipersia live detail refresh failed; previous snapshot remains archived")
        return RawTourObservation(reference=reference, observed_at=value["detail"]["observed_at"], payload=value)

    def normalize_tour(self, observation):
        if observation.reference.agency_id != SLUG or observation.payload["detail"]["facts"]["service_id"] != observation.reference.source_key:
            raise ValueError("Observation does not belong to Hipersia")
        return normalize(observation, self.archive_db.resolve())
