"""Shared abstract provider contract and resumable normalization orchestration."""

from abc import ABC, abstractmethod
from contextlib import nullcontext
from collections.abc import AsyncIterator

from travel_crawlers.catalog import TourCatalog, content_hash
from travel_crawlers.domain import (
    AgencyIdentity,
    CrawlBudget,
    CrawlerCapabilities,
    CrawlEvent,
    CrawlScope,
    NormalizedTourBundle,
    QuoteRequest,
    QuoteResult,
    RawTourObservation,
    TourReference,
)


class BaseTravelCrawler(ABC):
    normalizer_version = "1"

    @property
    @abstractmethod
    def agency(self) -> AgencyIdentity:
        """Stable identity; accessing it must not start collection."""

    @property
    @abstractmethod
    def capabilities(self) -> CrawlerCapabilities:
        """Features this implementation can collect; individual values may be missing."""

    @abstractmethod
    def discover_tours(self, scope: CrawlScope) -> AsyncIterator[TourReference]:
        """Yield agency-scoped references, preserving explicit discovery coverage."""

    @abstractmethod
    async def collect_tour(self, reference: TourReference) -> RawTourObservation:
        """Collect source data without discarding unmapped fields."""

    @abstractmethod
    def normalize_tour(self, observation: RawTourObservation) -> NormalizedTourBundle:
        """Map source evidence to the shared validated contract."""

    async def refresh(self, scope: CrawlScope, budget: CrawlBudget):
        if not scope.archive_only:
            raise NotImplementedError(f"{self.agency.id} does not support live refresh")

    def coverage(self):
        return {"scope": "provider-discovered tours", "completeness": "unknown"}

    async def quote(self, request: QuoteRequest) -> QuoteResult:
        return QuoteResult(status="unsupported", request=request,
                           errors=[f"Live package quotes are not implemented for {self.agency.id}"])

    def validate(self, bundle: NormalizedTourBundle) -> NormalizedTourBundle:
        validated = NormalizedTourBundle.model_validate(bundle.model_dump(mode="json"))
        if validated.agency.id != self.agency.id:
            raise ValueError("Crawler emitted another agency's tour")
        return validated

    async def crawl(self, catalog: TourCatalog, scope=None, budget=None, *, force=False) -> AsyncIterator[CrawlEvent]:
        scope = scope or CrawlScope()
        budget = budget or CrawlBudget()
        run_id = catalog.start_run(self.agency.id)
        counts = {"discovered": 0, "saved": 0, "skipped": 0, "failed": 0}
        exhausted = False
        yield CrawlEvent(kind="started", run_id=run_id, agency_id=self.agency.id)
        try:
            await self.refresh(scope, budget)
            seen = set()
            batch_operations = int(getattr(self, "catalog_write_batch_operations", 0) or 0)
            write_scope = catalog.write_batch(batch_operations) if batch_operations else nullcontext()
            with write_scope:
                async for reference in self.discover_tours(scope):
                    if reference.id in seen:
                        continue
                    seen.add(reference.id)
                    if budget.max_tours and counts["discovered"] >= budget.max_tours:
                        exhausted = True
                        break
                    counts["discovered"] += 1
                    fingerprint = None
                    try:
                        if reference.agency_id != self.agency.id:
                            raise ValueError("Discovery returned another agency's reference")
                        raw = await self.collect_tour(reference)
                        if raw.reference != reference:
                            raise ValueError("Collected observation does not match its discovery reference")
                        fingerprint = content_hash(raw.model_dump(mode="json"))
                        previous = catalog.checkpoint(self.agency.id, reference.id)
                        if (not force and previous and previous["status"] == "complete"
                                and previous["input_hash"] == fingerprint and previous["normalizer_version"] == self.normalizer_version
                                and catalog.get_tour(previous["tour_id"]) is not None):
                            counts["skipped"] += 1
                            yield CrawlEvent(kind="skipped", run_id=run_id, agency_id=self.agency.id,
                                             tour_id=previous["tour_id"], **counts)
                            continue
                        bundle = self.validate(self.normalize_tour(raw))
                        catalog.save_bundle(bundle)
                        catalog.save_checkpoint(self.agency.id, reference.id, fingerprint, self.normalizer_version, "complete", bundle.product.id)
                        counts["saved"] += 1
                        yield CrawlEvent(kind="saved", run_id=run_id, agency_id=self.agency.id, tour_id=bundle.product.id, **counts)
                    except Exception as exc:  # noqa: BLE001 - provider failure must be checkpointed and reported
                        error = f"{type(exc).__name__}: {exc}"
                        catalog.save_checkpoint(self.agency.id, reference.id, fingerprint, self.normalizer_version, "failed", error=error)
                        counts["failed"] += 1
                        yield CrawlEvent(kind="failed", run_id=run_id, agency_id=self.agency.id, tour_id=reference.id, error=error, **counts)
            event = CrawlEvent(kind="finished", run_id=run_id, agency_id=self.agency.id, **counts,
                               coverage={**self.coverage(), "budget_exhausted": exhausted})
            catalog.finish_run(run_id, event.model_dump(mode="json"))
            yield event
        except BaseException as exc:
            catalog.finish_run(run_id, {**counts, "failed": counts["failed"] + 1, "error": type(exc).__name__})
            raise
