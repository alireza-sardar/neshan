"""Paced anonymous collection of the observed public HTML templates."""

import asyncio
import hashlib
import resource
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import aiohttp

from travel_crawlers.core.pacing import Pacer
from travel_crawlers.core.robots import PublicRobots
from travel_crawlers.domain import CrawlBudget

from .config import ORIGIN, SEEDS
from .extract import parse_detail, parse_listing, scoped_url
from .store import Store, writer_lock

MAX_BYTES = 2 * 1024 * 1024
MAX_PAGES = 20
MAX_TOURS = 2000


def memory_metrics():
    # Linux's VmHWM is reset at exec; ru_maxrss can inherit a tool runner's pre-exec peak.
    try:
        fields = dict(line.split(":", 1) for line in Path("/proc/self/status").read_text().splitlines() if ":" in line)
        return {"process_peak_rss_kib": int(fields["VmHWM"].split()[0]),
                "process_rss_kib": int(fields["VmRSS"].split()[0]), "memory_measurement": "Linux /proc/self/status VmHWM"}
    except (OSError, KeyError, ValueError):
        return {"process_peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                "memory_measurement": "getrusage ru_maxrss; platform units and inherited peak may differ"}


class PublicHTTP:
    def __init__(self, session, budget, metrics):
        self.session, self.metrics = session, metrics
        self.pacer = Pacer(budget.delay)
        self.robots = PublicRobots()

    async def get(self, url, *, robots=False):
        if not robots and not self.robots.can_fetch("*", url):
            raise ValueError("Public robots rules prohibit requested source")
        for attempt in range(3):
            await self.pacer.wait()
            try:
                # Validate every redirect before making it; do not forward identity to another origin.
                target = url
                for redirect in range(4):
                    self.metrics["requests"] += 1
                    async with self.session.get(target, allow_redirects=False) as response:
                        if response.status in (301, 302, 303, 307, 308):
                            dest = urljoin(target, response.headers.get("Location", ""))
                            p = urlsplit(dest)
                            if p.scheme != "https" or p.netloc != urlsplit(ORIGIN).netloc or p.username or p.password:
                                raise ValueError("Unexpected Hipersia redirect origin")
                            if robots and p.path != "/robots.txt":
                                raise ValueError("Unexpected robots redirect path")
                            if not robots:
                                scoped_url(dest, detail=urlsplit(url).path.startswith("/service/"))
                            if not robots and not self.robots.can_fetch("*", dest):
                                raise ValueError("Redirect prohibited by public robots rules")
                            target = dest
                            await self.pacer.wait()
                            continue
                        if response.status == 429 or response.status >= 500:
                            raise aiohttp.ClientConnectionError(f"HTTP {response.status}")
                        if response.status != 200:
                            raise ValueError(f"Hipersia HTTP {response.status}")
                        if not robots and "text/html" not in response.headers.get("Content-Type", ""):
                            raise ValueError("Unexpected Hipersia content type")
                        body = bytearray()
                        async for chunk in response.content.iter_chunked(65536):
                            self.metrics["response_bytes"] += len(chunk)
                            body.extend(chunk)
                            if len(body) > MAX_BYTES:
                                raise ValueError("Hipersia response exceeded 2 MiB cap")
                        return body.decode("utf-8"), hashlib.sha256(body).hexdigest()
                raise ValueError("Hipersia redirect limit exceeded")
            except (aiohttp.ClientError, asyncio.TimeoutError):
                if attempt == 2:
                    raise RuntimeError("Hipersia request failed after three attempts") from None
                await asyncio.sleep(min(2 ** attempt, 4))


async def collect(path, *, budget=None, seeds=None, refresh=False):
    budget = budget or CrawlBudget()
    seeds = list(dict.fromkeys(scoped_url(u) for u in (seeds or SEEDS)))
    selected = seeds[:budget.max_seeds] if budget.max_seeds else seeds
    start, cpu = time.monotonic(), time.process_time()
    metrics = {"requests": 0, "response_bytes": 0, "workers": budget.workers,
               "max_concurrency": 0, "delay": budget.delay, "response_cap_bytes": MAX_BYTES}
    report = {"scope": "selected native outbound/inbound Iran tour lists; not entire website",
              "lists": [], "saved": 0, "skipped": 0, "failed": 0, "errors": [],
              "budget_exhausted": len(selected) < len(seeds), "metrics": metrics}
    with writer_lock(path), Store(path) as store:
        run = store.start()
        try:
            async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(limit=budget.workers),
                    timeout=aiohttp.ClientTimeout(total=30), cookie_jar=aiohttp.DummyCookieJar(),
                    headers={"User-Agent": "Neshan-HipersiaPublicCrawler/1.0"}) as session:
                http = PublicHTTP(session, budget, metrics)
                robots_text, _ = await http.get(ORIGIN + "/robots.txt", robots=True)
                http.robots.parse(robots_text.splitlines())
                references = {}
                for seed in selected:
                    queue, seen, cards, source_for = [seed], set(), {}, {}
                    totals, errors, unknown = set(), [], False
                    while queue:
                        url = queue.pop(0)
                        if url in seen:
                            continue
                        if len(seen) >= MAX_PAGES:
                            errors.append("20-page cap reached")
                            break
                        seen.add(url)
                        try:
                            html, checksum = await http.get(url)
                            facts, snapshot = parse_listing(html, url)
                            snap = store.snapshot(url, "category_card", snapshot, facts, checksum)
                            if facts["total"] is not None:
                                totals.add(facts["total"])
                            unknown |= facts["unknown_paging"]
                            for card in facts["cards"]:
                                sid = card["service_id"]
                                if sid not in cards and len(cards) >= MAX_TOURS:
                                    errors.append("2000-tour cap reached")
                                    break
                                cards[sid], source_for[sid] = card, snap
                            queue.extend(u for u in facts["pages"] if u not in seen and u not in queue)
                        except Exception as exc:
                            errors.append(f"{type(exc).__name__}: source page unavailable or unrecognized")
                        if errors:
                            break
                    complete = not errors and not queue and not unknown and len(totals) == 1 and len(cards) == next(iter(totals))
                    store.membership(seed, cards, source_for, complete=complete)
                    report["lists"].append({"seed": seed, "pages": len(seen), "declared_totals": sorted(totals),
                                            "tours": len(cards), "completeness": "complete" if complete else "partial" if totals or errors else "unknown",
                                            "errors": errors})
                    for sid, card in cards.items():
                        if sid not in references and len(references) >= MAX_TOURS:
                            report["budget_exhausted"] = True
                            break
                        references[sid] = card
                statuses = {sid: store.db.execute("SELECT status FROM details WHERE service_id=?", (sid,)).fetchone()[0]
                            for sid in references}
                cached = [sid for sid in references if not refresh and statuses.get(sid) == "complete"]
                report["skipped"] = len(cached)
                cached_set = set(cached)
                items = sorted(sid for sid in references if sid not in cached_set)
                limit = min(budget.max_tours or MAX_TOURS, MAX_TOURS)
                if len(items) > limit:
                    report["budget_exhausted"] = True
                    items = items[:limit]
                report["selected_ids"] = sorted([*cached, *items])
                # At most workers tasks and bodies, rather than one task per product.
                index, active = 0, 0

                async def worker():
                    nonlocal index, active
                    while index < len(items):
                        sid = items[index]
                        index += 1
                        active += 1
                        metrics["max_concurrency"] = max(metrics["max_concurrency"], active)
                        try:
                            url = references[sid]["url"]
                            html, checksum = await http.get(url)
                            facts, snapshot = parse_detail(html, sid)
                            snap = store.snapshot(url, "detail_page", snapshot, facts, checksum)
                            store.detail(sid, snap)
                            report["saved"] += 1
                        except Exception as exc:
                            error = f"{type(exc).__name__}: detail unavailable or unrecognized"
                            store.detail(sid, error=error)
                            report["failed"] += 1
                            report["errors"].append({"service_id": sid, "error": error})
                        finally:
                            active -= 1

                await asyncio.gather(*(worker() for _ in range(budget.workers)))
            report["completeness"] = "complete" if (report["lists"] and all(x["completeness"] == "complete" for x in report["lists"])
                                    and not report["failed"] and not report["budget_exhausted"]) else "partial"
            return report
        except BaseException as exc:
            report["completeness"] = "partial"
            report["errors"].append({"error": f"{type(exc).__name__}: collection interrupted"})
            raise
        finally:
            metrics.update(elapsed_seconds=round(time.monotonic() - start, 3),
                           cpu_seconds=round(time.process_time() - cpu, 3),
                           **memory_metrics())
            store.finish(run, report)
