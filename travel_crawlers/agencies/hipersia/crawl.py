"""Bounded anonymous capture with durable discovery and explicit client ownership."""

import asyncio
import hashlib
import resource
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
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


@dataclass(frozen=True)
class CollectionLimits:
    max_requests: int = 100
    operation_seconds: float = 300
    max_pages: int = MAX_PAGES
    max_pending_pages: int = 20

    def __post_init__(self):
        for name in ('max_requests', 'max_pages', 'max_pending_pages'):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise ValueError(f'{name} must be a positive integer')
        if not 0 < self.operation_seconds <= 3600:
            raise ValueError('operation_seconds must be positive and at most 3600')
        if self.max_pages > MAX_PAGES or self.max_pending_pages > MAX_PAGES:
            raise ValueError('Hipersia page/frontier cap is 20 per native list')


class BudgetStop(Exception):
    """Admission interruption is pending work, not a source failure."""


def memory_metrics():
    # Linux's VmHWM is reset at exec; ru_maxrss can inherit the runner's pre-exec peak.
    try:
        fields = dict(line.split(':', 1) for line in Path('/proc/self/status').read_text().splitlines() if ':' in line)
        return {'process_peak_rss_kib': int(fields['VmHWM'].split()[0]),
                'process_rss_kib': int(fields['VmRSS'].split()[0]), 'memory_measurement': 'Linux /proc/self/status VmHWM'}
    except (OSError, KeyError, ValueError):
        return {'process_peak_rss_kib': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                'memory_measurement': 'getrusage ru_maxrss; platform units and inherited peak may differ'}


class PublicHTTP:
    def __init__(self, session, budget, metrics, limits=None):
        # A supplied session is borrowed (test/integration callers retain ownership).
        self.session, self.metrics, self.budget = session, metrics, budget
        self.owned = session is None
        self.limits = limits or CollectionLimits()
        self.deadline = time.monotonic() + self.limits.operation_seconds
        self.pacer = Pacer(budget.delay)
        self.robots = PublicRobots()
        self.robots_loaded = False
        self.robots_lock = asyncio.Lock()
        self.active = 0
        for name in ('requests', 'response_bytes', 'max_concurrency', 'clients_created', 'clients_closed'):
            metrics.setdefault(name, 0)

    def check_budget(self):
        if time.monotonic() >= self.deadline:
            raise BudgetStop('overall time budget reached')
        if self.metrics['requests'] >= self.limits.max_requests:
            raise BudgetStop('request attempt budget reached')

    def client(self):
        if self.session is None:
            self.session = aiohttp.ClientSession(connector=aiohttp.TCPConnector(limit=self.budget.workers,
                limit_per_host=self.budget.workers), timeout=aiohttp.ClientTimeout(total=30),
                cookie_jar=aiohttp.DummyCookieJar(), headers={'User-Agent': 'Neshan-HipersiaPublicCrawler/1.0'})
            self.metrics['clients_created'] += 1
        return self.session

    async def close(self):
        if self.owned and self.session is not None:
            await self.session.close()
            self.metrics['clients_closed'] += 1
            self.session = None

    async def fetch(self, url):
        async with self.robots_lock:
            if not self.robots_loaded:
                text, _ = await self.get(ORIGIN + '/robots.txt', robots=True)
                self.robots.parse(text.splitlines())
                self.robots_loaded = True
        return await self.get(url)

    @staticmethod
    def retry_after(value):
        if not value:
            return 0
        try:
            seconds = float(value)
        except ValueError:
            try:
                seconds = (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds()
            except (ValueError, TypeError, OverflowError):
                return 0
        # Do not violate a long source pause to fit this short operation.
        if seconds > 30:
            raise BudgetStop('source Retry-After exceeds bounded retry wait')
        return max(0, seconds)

    async def get(self, url, *, robots=False):
        if robots:
            if url != ORIGIN + '/robots.txt':
                raise ValueError('Unexpected Hipersia robots URL')
        else:
            url = scoped_url(url, detail=urlsplit(url).path.startswith('/service/'))
            if not self.robots.can_fetch('*', url):
                raise ValueError('Public robots rules prohibit requested source')
        for attempt in range(3):
            backoff = min(2 ** attempt, 4)
            try:
                target = url
                for _ in range(4):
                    self.check_budget()
                    await self.pacer.wait()
                    self.check_budget()
                    self.metrics['requests'] += 1
                    self.active += 1
                    self.metrics['max_concurrency'] = max(self.metrics['max_concurrency'], self.active)
                    try:
                        async with self.client().get(target, allow_redirects=False) as response:
                            if response.status in (301, 302, 303, 307, 308):
                                dest = urljoin(target, response.headers.get('Location', ''))
                                p = urlsplit(dest)
                                if p.scheme != 'https' or p.netloc != urlsplit(ORIGIN).netloc or p.username or p.password:
                                    raise ValueError('Unexpected Hipersia redirect origin')
                                if robots:
                                    if dest != ORIGIN + '/robots.txt':
                                        raise ValueError('Unexpected robots redirect path')
                                else:
                                    scoped_url(dest, detail=urlsplit(url).path.startswith('/service/'))
                                    if not self.robots.can_fetch('*', dest):
                                        raise ValueError('Redirect prohibited by public robots rules')
                                target = dest
                                continue
                            if response.status == 429 or response.status >= 500:
                                backoff = max(backoff, self.retry_after(response.headers.get('Retry-After')))
                                # Pause all workers' future starts, not only the throttled worker.
                                self.pacer.next = max(self.pacer.next, time.monotonic() + backoff)
                                raise aiohttp.ClientConnectionError(f'HTTP {response.status}')
                            if response.status != 200:
                                raise ValueError(f'Hipersia HTTP {response.status}')
                            if not robots and 'text/html' not in response.headers.get('Content-Type', '').lower():
                                raise ValueError('Unexpected Hipersia content type')
                            body = bytearray()
                            async for chunk in response.content.iter_chunked(65536):
                                self.metrics['response_bytes'] += len(chunk)
                                if len(body) + len(chunk) > MAX_BYTES:
                                    raise ValueError('Hipersia response exceeded 2 MiB cap')
                                body.extend(chunk)
                            return body.decode('utf-8'), hashlib.sha256(body).hexdigest()
                    finally:
                        self.active -= 1
                raise ValueError('Hipersia redirect limit exceeded')
            except (aiohttp.ClientError, asyncio.TimeoutError):
                if attempt == 2:
                    raise RuntimeError('Hipersia request failed after three attempts') from None
                self.check_budget()
                await asyncio.sleep(backoff)


async def collect(path, *, budget=None, seeds=None, refresh=False, limits=None):
    budget, limits = budget or CrawlBudget(), limits or CollectionLimits()
    seeds = list(dict.fromkeys(scoped_url(u) for u in (seeds or SEEDS)))
    # Only the two evidenced native filter roots, not speculative pagination seeds.
    if len(seeds) > 2 or any(urlsplit(s).query not in ('menuId=5', 'menuId=7') for s in seeds):
        raise ValueError('Select at most the two native Hipersia root lists')
    selected = seeds[:budget.max_seeds] if budget.max_seeds else seeds
    start, cpu = time.monotonic(), time.process_time()
    metrics = {'requests': 0, 'response_bytes': 0, 'workers': budget.workers,
               'max_concurrency': 0, 'max_active_workers': 0, 'delay': budget.delay,
               'response_cap_bytes': MAX_BYTES, 'limits': asdict(limits)}
    report = {'scope': 'selected native outbound/inbound Iran tour lists; not entire website',
              'lists': [], 'saved': 0, 'skipped': 0, 'failed': 0, 'errors': [], 'selected_ids': [],
              'budget_exhausted': len(selected) < len(seeds), 'metrics': metrics}
    with writer_lock(path), Store(path) as store:
        run = store.start()
        http = PublicHTTP(None, budget, metrics, limits)

        async def work():
            report['reprocessed'] = store.reprocess(deadline=http.deadline)
            for seed in selected:
                cached = store.discovery(seed, refresh=refresh)
                if cached:
                    report['lists'].append(cached)
                    continue
                errors = []
                while (page := store.next_page(seed)) is not None:
                    url = page[0]
                    try:
                        html, checksum = await http.fetch(url)
                        facts, fragment = parse_listing(html, url)
                        snap = store.snapshot(url, 'category_card', fragment, facts, checksum)
                        store.stage_page(seed, url, snap, facts, max_pages=limits.max_pages,
                            max_pending=limits.max_pending_pages, max_tours=MAX_TOURS)
                    except BudgetStop as exc:
                        report['budget_exhausted'] = True
                        errors.append(str(exc))
                        break
                    except Exception as exc:
                        if isinstance(exc, ValueError) and 'discovery admission cap' in str(exc):
                            report['budget_exhausted'] = True
                            errors.append('discovery admission cap reached; page remains pending')
                            break
                        error = f'{type(exc).__name__}: source page unavailable, unrecognized or admission cap exceeded'
                        store.page_failed(seed, url, error)
                        errors.append(error)
                        break
                report['lists'].append(store.finish_discovery(seed, errors))
            # Cursor admission and fixed workers: no task or full body per discovered URL.
            references = iter(store.collection_references(selected))
            admitted, active = 0, 0
            limit = min(budget.max_tours or MAX_TOURS, MAX_TOURS)
            stop = False

            async def worker():
                nonlocal admitted, active, stop
                while not stop:
                    if time.monotonic() >= http.deadline:
                        report['budget_exhausted'] = True
                        stop = True
                        return
                    row = next(references, None)
                    if row is None:
                        return
                    sid = row['service_id']
                    if len(report['selected_ids']) >= MAX_TOURS:
                        report['budget_exhausted'] = True
                        return
                    if not refresh and row['status'] == 'complete':
                        report['skipped'] += 1
                        report['selected_ids'].append(sid)
                        continue
                    if admitted >= limit:
                        report['budget_exhausted'] = True
                        continue
                    admitted += 1
                    active += 1
                    metrics['max_active_workers'] = max(metrics['max_active_workers'], active)
                    try:
                        url = ORIGIN + '/service/' + sid
                        html, checksum = await http.fetch(url)
                        facts, fragment = parse_detail(html, sid)
                        snap = store.snapshot(url, 'detail_page', fragment, facts, checksum)
                        store.detail(sid, snap)
                        report['saved'] += 1
                        report['selected_ids'].append(sid)
                    except BudgetStop as exc:
                        stop = True
                        report['budget_exhausted'] = True
                        report['errors'].append({'error': str(exc)})
                    except Exception as exc:
                        error = f'{type(exc).__name__}: detail unavailable or unrecognized'
                        store.detail(sid, error=error)
                        report['failed'] += 1
                        report['selected_ids'].append(sid)
                        report['errors'].append({'service_id': sid, 'error': error})
                    finally:
                        active -= 1
            tasks = [asyncio.create_task(worker()) for _ in range(budget.workers)]
            try:
                await asyncio.gather(*tasks)
            finally:
                for task in tasks:
                    if not task.done():
                        task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
                references.close()

        try:
            try:
                await asyncio.wait_for(work(), timeout=limits.operation_seconds)
            except asyncio.TimeoutError:
                report['budget_exhausted'] = True
                report['errors'].append({'error': 'overall time budget reached; work remains pending'})
            report['completeness'] = 'complete' if (len(report['lists']) == len(selected) and
                all(x['completeness'] == 'complete' for x in report['lists']) and
                not report['failed'] and not report['budget_exhausted']) else 'partial'
            return report
        except BaseException as exc:
            report['completeness'] = 'partial'
            report['errors'].append({'error': f'{type(exc).__name__}: collection interrupted; work remains pending'})
            raise
        finally:
            await http.close()
            report['collection_budget_exhausted'] = report['budget_exhausted']
            metrics.update(elapsed_seconds=round(time.monotonic() - start, 3),
                cpu_seconds=round(time.process_time() - cpu, 3), **memory_metrics())
            metrics['rss_after_client_close_kib'] = metrics.get('process_rss_kib')
            store.finish(run, report)
