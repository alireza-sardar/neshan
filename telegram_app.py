"""Authenticated, bounded Telegram Mini App over the existing Chrome crawler."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
import math
import os
import secrets
import sqlite3
import time
import unicodedata
from contextlib import suppress
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from aiohttp import ClientError, ClientSession, ClientTimeout, WSMsgType, web
from pydantic import ValidationError

from google_maps_ranking import rank_result
from google_maps_search import search_browser, snapshot
from neshan_search import Bounds
from neshan_store import CrawlStore
from travel_crawlers.catalog import DEFAULT_CATALOG
from travel_crawlers.miniapp import BrowseFilters, MiniAppTours

LOG = logging.getLogger("miniapp")
APP_STATE = web.AppKey("miniapp_state", dict)
ROOT = Path(__file__).resolve().parent
COOLDOWN = 600
SEARCH_LIMIT = 5
CRAWL_TIMEOUT = 900
NO_NEW_RESULTS_TIMEOUT = 300
TERMINAL = {"done", "partial", "failed", "interrupted", "stopped"}
# Urban search rectangles, not official administrative boundaries.
CITIES = {
    "tehran": {
        "id": "tehran",
        "name": "تهران",
        "english": "Tehran",
        "country": "ایران",
        "bbox": [51.23, 35.56, 51.63, 35.84],
        "center": [35.70, 51.42],
    },
    "dubai": {
        "id": "dubai",
        "name": "دبی",
        "english": "Dubai",
        "country": "امارات",
        "bbox": [54.88, 24.80, 55.50, 25.35],
        "center": [25.20, 55.27],
    },
    "istanbul": {
        "id": "istanbul",
        "name": "استانبول",
        "english": "Istanbul",
        "country": "ترکیه",
        "bbox": [28.55, 40.80, 29.45, 41.35],
        "center": [41.01, 28.98],
    },
}
ALIASES = {
    "تهران": "tehran",
    "دبی": "dubai",
    "دوبی": "dubai",
    "istanbul": "istanbul",
    "استانبول": "istanbul",
    "İstanbul": "istanbul",
}


def city_id(value):
    if not isinstance(value, str):
        return None
    value = (
        unicodedata.normalize("NFKC", value).strip().replace("ي", "ی").replace("ك", "ک")
    )
    return value.casefold() if value.casefold() in CITIES else ALIASES.get(value)


def validate_init_data(raw, token, *, now=None):
    """Telegram HMAC validation; never trust initDataUnsafe or client user IDs."""
    now = time.time() if now is None else now
    if not isinstance(raw, str) or not 1 <= len(raw) <= 16384:
        raise ValueError("invalid authentication")
    pairs = parse_qsl(raw, keep_blank_values=True, strict_parsing=True)
    data = dict(pairs)
    if len(pairs) != len(data):
        raise ValueError("duplicate authentication fields")
    supplied = data.pop("hash", "")
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    check = "\n".join(f"{key}={value}" for key, value in sorted(data.items()))
    expected = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, supplied):
        raise ValueError("invalid authentication")
    auth_date = int(data.get("auth_date", "0"))
    if now - auth_date > 3600 or auth_date > now + 30:
        raise ValueError("expired authentication")
    user = json.loads(data.get("user", "{}"))
    if (
        not isinstance(user, dict)
        or type(user.get("id")) is not int
        or not 0 < user["id"] < 2**53
    ):
        raise ValueError("invalid user")
    return {"id": user["id"], "first_name": str(user.get("first_name", ""))[:80]}


def public_export(result):
    result = dict(result)
    result.pop("checkpoint", None)
    return result


def crawl_options(city, query):
    options = {
        "query": query,
        "scope": "bounds",
        "bounds": Bounds(*CITIES[city]["bbox"]),
        "min_depth": 1,
        "max_depth": 3,
        "max_requests": 100,
        "enrich_requests": 400,
        "enrichment": "full",
        "max_pages": 2,
        "max_scrolls": 5,
        "review_pages": 2,
        "photo_pages": 2,
        "max_reviews": 10,
        "max_photos": 6,
        "language": "fa",
        "ranking": "reputation",
        "retry_wait": 15,
        "delay_seconds": 3,
    }
    # Restrict overlapping rectangles to the existing administrative polygons.
    selectors = {
        "tehran": {"scope": "iran", "province": "Tehran"},
        "dubai": {
            "scope": "country",
            "country": "United Arab Emirates",
            "region": "Dubai",
        },
        "istanbul": {"scope": "country", "country": "Turkey", "region": "Istanbul"},
    }
    options.update(selectors[city])
    return options


class ReadOnlyCheckpoint(CrawlStore):
    """Read one consistent snapshot without taking the crawler's writer lock.

    Uses only the base store's read methods; schema creation and checkpoint
    migration remain exclusively with the crawler. The URI prevents writes.
    """

    def __init__(self, path):
        self.db = sqlite3.connect(
            Path(path).resolve().as_uri() + "?mode=ro", uri=True, timeout=1
        )
        self.db.row_factory = sqlite3.Row
        self.db.execute("BEGIN")
        self.config = self.get_meta("config")
        if not self.config or not str(self.config.get("version", "")).startswith(
            "google-maps-ui-"
        ):
            self.close()
            raise ValueError("invalid Google Maps checkpoint")

    def close(self):
        self.db.close()


class Jobs:
    def __init__(
        self,
        directory,
        searcher,
        cdp_url,
        *,
        clock=time.time,
        timeout=CRAWL_TIMEOUT,
        idle_timeout=NO_NEW_RESULTS_TIMEOUT,
    ):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.db = sqlite3.connect(self.directory / "miniapp.sqlite3")
        os.chmod(self.directory / "miniapp.sqlite3", 0o600)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, next_at REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS sessions(hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL,
              name TEXT, csrf TEXT NOT NULL, expires REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, user_id INTEGER NOT NULL,
              city TEXT NOT NULL, query TEXT NOT NULL, status TEXT NOT NULL,
              created REAL NOT NULL, updated REAL NOT NULL, progress TEXT NOT NULL,
              message TEXT NOT NULL DEFAULT '');
            CREATE INDEX IF NOT EXISTS jobs_user ON jobs(user_id,created DESC);
            CREATE TABLE IF NOT EXISTS saved_searches(id TEXT PRIMARY KEY, city TEXT NOT NULL,
              query TEXT NOT NULL, created REAL NOT NULL, saved REAL NOT NULL, count INTEGER NOT NULL);
        """)
        # Migrate once: historical accepted jobs count toward the lifetime limit.
        # Keep this counter even when old job records are removed by retention.
        if "search_count" not in {
            row["name"] for row in self.db.execute("PRAGMA table_info(users)")
        }:
            self.db.execute("BEGIN IMMEDIATE")
            self.db.execute(
                "ALTER TABLE users ADD COLUMN search_count INTEGER NOT NULL DEFAULT 0"
            )
            self.db.execute("""
                UPDATE users SET search_count=(
                    SELECT COUNT(*) FROM jobs WHERE user_id=users.id
                )
            """)
        self.db.commit()
        self.searcher, self.cdp_url, self.clock, self.timeout = (
            searcher,
            cdp_url,
            clock,
            timeout,
        )
        self.changed = asyncio.Event()
        self.revision = 0
        self.task = None
        self.idle_timeout = idle_timeout
        self.active_id = None
        self.stop_event = None

    def notify(self):
        self.revision += 1
        self.changed.set()

    def get(self, ident, owner=None):
        row = self.db.execute("SELECT * FROM jobs WHERE id=?", (ident,)).fetchone()
        if row is None or owner is not None and row["user_id"] != owner:
            raise web.HTTPNotFound(text="نتیجه پیدا نشد.")
        return row

    def next_at(self, owner):
        row = self.db.execute(
            "SELECT next_at FROM users WHERE id=?", (owner,)
        ).fetchone()
        return row["next_at"] if row else 0

    def quota(self, owner):
        row = self.db.execute(
            "SELECT search_count FROM users WHERE id=?", (owner,)
        ).fetchone()
        count = row["search_count"] if row else 0
        return {
            "search_count": count,
            "search_limit": SEARCH_LIMIT,
            "remaining_searches": max(0, SEARCH_LIMIT - count),
        }

    def submit(self, owner, city, query):
        now = self.clock()
        self.db.execute("BEGIN IMMEDIATE")
        try:
            active = self.db.execute(
                "SELECT id FROM jobs WHERE user_id=? AND status IN ('queued','running')",
                (owner,),
            ).fetchone()
            if active:
                self.db.rollback()
                return {
                    "error": "active_search",
                    "message": "جست‌وجوی قبلی شما هنوز در حال انجام است.",
                    "job_id": active["id"],
                }, 409
            quota = self.quota(owner)
            if quota["remaining_searches"] == 0:
                self.db.rollback()
                return {
                    "error": "search_limit",
                    "message": "سقف ۵ جست‌وجوی شما تکمیل شده است. نتایج قبلی همچنان در دسترس هستند.",
                    **quota,
                }, 403
            remaining = math.ceil(self.next_at(owner) - now)
            if remaining > 0:
                self.db.rollback()
                return {
                    "error": "cooldown",
                    "message": "هر ۱۰ دقیقه می‌توانید یک جست‌وجو انجام دهید.",
                    "retry_after": remaining,
                    "next_at": now + remaining,
                }, 429
            total = self.db.execute(
                "SELECT COUNT(*) FROM jobs WHERE status IN ('queued','running')"
            ).fetchone()[0]
            if total >= 4:
                self.db.rollback()
                return {
                    "error": "busy",
                    "message": "ظرفیت جست‌وجو فعلاً پر است. کمی بعد دوباره تلاش کنید.",
                    "retry_after": 30,
                }, 503
            ident = secrets.token_hex(16)
            self.db.execute(
                "INSERT INTO users(id,next_at,search_count) VALUES(?,?,1) "
                "ON CONFLICT(id) DO UPDATE SET next_at=excluded.next_at, "
                "search_count=users.search_count+1",
                (owner, now + COOLDOWN),
            )
            self.db.execute(
                "INSERT INTO jobs(id,user_id,city,query,status,created,updated,progress) VALUES(?,?,?,?,?,?,?,?)",
                (ident, owner, city, query, "queued", now, now, "{}"),
            )
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
        self.notify()
        return {"job_id": ident, "next_at": now + COOLDOWN, **self.quota(owner)}, 202

    def update(self, ident, *, status=None, progress=None, message=None):
        row = self.get(ident)
        p = json.loads(row["progress"])
        p.update(progress or {})
        self.db.execute(
            "UPDATE jobs SET status=?,updated=?,progress=?,message=? WHERE id=?",
            (
                status or row["status"],
                self.clock(),
                json.dumps(p),
                message if message is not None else row["message"],
                ident,
            ),
        )
        self.db.commit()
        self.notify()

    def checkpoint(self, ident):
        return self.directory / (ident + ".sqlite3")

    def result_path(self, ident):
        return self.directory / (ident + ".json")

    def checkpoint_result(self, row):
        path = self.checkpoint(row["id"])
        if not path.exists():
            return None
        try:
            with suppress(sqlite3.Error):
                store = ReadOnlyCheckpoint(path)
                try:
                    result = rank_result(snapshot(store))
                    result["source"] = "Google Maps"
                    return result
                finally:
                    store.close()
        except (ValueError, RuntimeError):
            pass
        return None

    def view(self, ident, owner):
        row = self.get(ident, owner)
        result = None
        path = self.result_path(ident)
        if path.exists():
            result = json.loads(path.read_text())
        elif row["status"] != "queued":
            result = self.checkpoint_result(row)
        queued_before = self.db.execute(
            "SELECT COUNT(*) FROM jobs WHERE status IN ('queued','running') AND created<?",
            (row["created"],),
        ).fetchone()[0]
        return {
            "id": ident,
            "city": row["city"],
            "query": row["query"],
            "status": row["status"],
            "created_at": row["created"],
            "updated_at": row["updated"],
            "progress": json.loads(row["progress"]),
            "message": row["message"],
            "queue_position": queued_before + 1 if row["status"] == "queued" else 0,
            "result": public_export(result) if result else None,
            "server_time": self.clock(),
            "next_at": self.next_at(owner),
            **self.quota(owner),
        }

    def save_result(self, ident, result):
        path = self.result_path(ident)
        temporary = path.with_suffix(".tmp")
        with temporary.open("w", encoding="utf-8") as f:
            json.dump(public_export(result), f, ensure_ascii=False, allow_nan=False)
        os.chmod(temporary, 0o600)
        temporary.replace(path)

    def release_cooldown(self, owner):
        self.db.execute("UPDATE users SET next_at=? WHERE id=?", (self.clock(), owner))
        self.db.commit()

    def stop(self, ident, owner):
        row = self.get(ident, owner)
        if row["status"] in TERMINAL:
            return self.view(ident, owner)
        if row["status"] == "queued":
            self.release_cooldown(owner)
            self.update(
                ident,
                status="stopped",
                progress={"stop_reason": "user"},
                message="جست‌وجو پیش از شروع متوقف شد. می‌توانید عبارت دیگری جست‌وجو کنید.",
            )
        elif self.active_id == ident and self.stop_event:
            self.update(
                ident,
                progress={"stop_requested": True},
                message="در حال توقف و ذخیرهٔ نتایج موجود…",
            )
            self.stop_event.set()
        return self.view(ident, owner)

    def publish_travel_agencies(self, row):
        # Only this explicitly requested public search is shared between users.
        query = " ".join(row["query"].replace("\u200c", " ").split()).casefold()
        if row["city"] != "tehran" or query not in {
            "آژانس مسافرتی",
            "travel agency",
            "travel agencies",
        }:
            return
        if row["status"] not in {"done", "partial", "stopped"}:
            return
        result = self.view(row["id"], row["user_id"])["result"]
        if not result or not result.get("count"):
            return
        key = "travel-agency-tehran"
        existing = self.db.execute(
            "SELECT saved FROM saved_searches WHERE id=?", (key,)
        ).fetchone()
        if existing and existing["saved"] >= row["updated"]:
            return
        self.save_result(key, result)
        self.db.execute(
            "INSERT OR REPLACE INTO saved_searches VALUES(?,?,?,?,?,?)",
            (
                key,
                row["city"],
                row["query"],
                row["created"],
                row["updated"],
                result["count"],
            ),
        )
        self.db.commit()

    def saved_searches(self):
        return [
            dict(row)
            for row in self.db.execute(
                "SELECT id,city,query,saved AS saved_at,count FROM saved_searches ORDER BY saved DESC"
            )
            if self.result_path(row["id"]).exists()
        ]

    def saved_view(self, key, owner):
        row = self.db.execute(
            "SELECT * FROM saved_searches WHERE id=?", (key,)
        ).fetchone()
        if not row:
            raise web.HTTPNotFound(text="نتیجهٔ ذخیره‌شده پیدا نشد.")
        try:
            result = json.loads(self.result_path(row["id"]).read_text())
        except (OSError, ValueError):
            raise web.HTTPNotFound(text="نتیجهٔ ذخیره‌شده موقتاً در دسترس نیست.") from None
        return {
            "id": row["id"],
            "city": row["city"],
            "query": row["query"],
            "status": "done",
            "saved_search": True,
            "saved_at": row["saved"],
            "created_at": row["created"],
            "updated_at": row["saved"],
            "progress": {"locations": row["count"]},
            "queue_position": 0,
            "message": "فهرست ذخیره‌شده؛ ارتباط هر نتیجه با عبارت موردنظر را بررسی کنید.",
            "result": public_export(result),
            "server_time": self.clock(),
            "next_at": self.next_at(owner),
            **self.quota(owner),
        }

    def finish_bounded(self, row, reason):
        ident = row["id"]
        result = self.view(ident, row["user_id"])["result"]
        if result:
            result["demo_stop_reason"] = reason
            result["status"] = "partial_stopped"
            result.setdefault("coverage", {})["exhaustive"] = False
            self.save_result(ident, result)
        messages = {
            "user": "جست‌وجو متوقف شد؛ نتایج موجود حفظ شده‌اند. می‌توانید عبارت دیگری جست‌وجو کنید.",
            "no_new_results": "۵ دقیقه مکان جدیدی پیدا نشد؛ جست‌وجو پایان یافت و نتایج موجود حفظ شدند.",
            "time_limit": "سقف ۱۵ دقیقهٔ جست‌وجو به پایان رسید؛ نتایج موجود حفظ شده‌اند.",
        }
        self.release_cooldown(row["user_id"])
        self.update(
            ident,
            status="stopped" if reason == "user" else "partial",
            progress={"stop_requested": False, "stop_reason": reason},
            message=messages[reason],
        )

    async def cancel_search(self, task):
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        except Exception as exc:  # noqa: BLE001 - don't lose partial data to cleanup errors
            LOG.warning("Search cleanup failed: %s", type(exc).__name__)

    async def run_job(self, row):
        ident = row["id"]
        self.active_id, self.stop_event = ident, asyncio.Event()
        self.update(ident, status="running", message="در حال جست‌وجو در گوگل‌مپ")
        started = last_new = time.monotonic()
        found = 0

        def progress(info):
            nonlocal last_new, found
            count = info.get("locations", 0)
            if isinstance(count, (int, float)) and count > found:
                found, last_new = count, time.monotonic()
            phase = info.get("phase", "discovery")
            actions_key = (
                "discovery_actions" if phase == "discovery" else "enrichment_actions"
            )
            self.update(
                ident,
                progress={**info, actions_key: info.get("actions", 0)},
                message="در حال یافتن مکان‌ها"
                if phase == "discovery"
                else "در حال تکمیل جزئیات مکان‌ها",
            )

        search_task = asyncio.create_task(
            self.searcher(
                **crawl_options(row["city"], row["query"]),
                cdp_url=self.cdp_url,
                checkpoint=self.checkpoint(ident),
                progress=progress,
                note=lambda _: None,
            )
        )
        stop_task = asyncio.create_task(self.stop_event.wait())
        try:
            reason = None
            while True:
                now = time.monotonic()
                wait = max(
                    0, min(started + self.timeout, last_new + self.idle_timeout) - now
                )
                done, _ = await asyncio.wait(
                    {search_task, stop_task},
                    timeout=wait,
                    return_when=asyncio.FIRST_COMPLETED,
                )
                # A completed result wins a simultaneous Stop; no data is discarded.
                if search_task in done:
                    result = search_task.result()
                    self.save_result(ident, result)
                    self.update(
                        ident,
                        status="partial" if result.get("error") else "done",
                        message="نتایج موجود ذخیره شد؛ منبع موقتاً در دسترس نیست."
                        if result.get("error")
                        else "نتایج آماده است. پوشش جست‌وجو محدود است.",
                    )
                    break
                now = time.monotonic()
                reason = (
                    "user"
                    if stop_task in done
                    else "time_limit"
                    if now >= started + self.timeout
                    else "no_new_results"
                    if now >= last_new + self.idle_timeout
                    else None
                )
                if reason:
                    self.update(
                        ident,
                        progress={"stop_requested": True},
                        message="در حال توقف و ذخیرهٔ نتایج موجود…",
                    )
                    # Await the crawler's finally blocks: closes only its owned page,
                    # releases the CDP lane and flushes its checkpoint before another job.
                    await self.cancel_search(search_task)
                    self.finish_bounded(row, reason)
                    break
            self.publish_travel_agencies(self.get(ident))
        except asyncio.CancelledError:
            await self.cancel_search(search_task)
            self.update(
                ident,
                status="interrupted",
                message="سرویس دوباره راه‌اندازی شد؛ نتایج موجود حفظ شده‌اند.",
            )
            raise
        except Exception as exc:  # noqa: BLE001 - isolate failed jobs, sanitize URLs
            LOG.warning("Search stopped: %s", type(exc).__name__)
            self.update(
                ident,
                status="failed",
                message="این جست‌وجو به پایان نرسید. نتایج موجود حفظ شده‌اند؛ کمی بعد دوباره تلاش کنید.",
            )
        finally:
            stop_task.cancel()
            with suppress(asyncio.CancelledError):
                await stop_task
            if not search_task.done():
                await self.cancel_search(search_task)
            self.active_id, self.stop_event = None, None

    async def worker(self):
        while True:
            row = self.db.execute(
                "SELECT * FROM jobs WHERE status='queued' ORDER BY created LIMIT 1"
            ).fetchone()
            if row:
                await self.run_job(row)
            else:
                self.changed.clear()
                await self.changed.wait()

    async def start(self):
        # Never silently restart a partly spent crawl with a fresh action budget.
        self.db.execute(
            "UPDATE jobs SET status='interrupted',message='اجرا متوقف شد؛ داده‌های موجود حفظ شده‌اند.' WHERE status='running'"
        )
        self.db.execute("DELETE FROM sessions WHERE expires<?", (self.clock(),))
        # Copy the latest requested search before job retention can remove it.
        for row in self.db.execute(
            "SELECT * FROM jobs WHERE city='tehran' AND status IN ('done','partial','stopped') ORDER BY updated DESC"
        ).fetchall():
            self.publish_travel_agencies(row)
        cutoff = self.clock() - 7 * 86400
        old = self.db.execute(
            "SELECT id FROM jobs WHERE created<? AND status NOT IN ('queued','running')",
            (cutoff,),
        ).fetchall()
        for row in old:
            for suffix in (".json", ".sqlite3", ".sqlite3-wal", ".sqlite3-shm"):
                (self.directory / (row["id"] + suffix)).unlink(missing_ok=True)
        self.db.execute(
            "DELETE FROM jobs WHERE created<? AND status NOT IN ('queued','running')",
            (cutoff,),
        )
        self.db.commit()
        self.task = asyncio.create_task(self.worker())

    async def close(self):
        if self.task:
            self.task.cancel()
            with suppress(asyncio.CancelledError):
                await self.task
        self.db.close()


def create_app(
    *,
    token,
    state_dir=ROOT / "var/telegram",
    cdp_url="http://127.0.0.1:9339",
    searcher=search_browser,
    secure_cookies=True,
    clock=time.time,
    bot_enabled=False,
    catalog_db=DEFAULT_CATALOG,
    tour_quote_service=None,
    tours_v2_enabled=None,
):
    if tours_v2_enabled is None:
        tours_v2_enabled = os.environ.get('TELEGRAM_TOURS_V2_ENABLED', '').lower() in {'1', 'true', 'yes'}
    jobs = Jobs(state_dir, searcher, cdp_url, clock=clock)
    from travel_crawlers.agencies.tahagasht.quotes import LiveQuotes
    quote_service = tour_quote_service or LiveQuotes()
    tours = MiniAppTours(catalog_db, quotes=quote_service)
    from travel_crawlers.search_v2 import UnifiedTours, SearchFilters, DetailFilters, OptionFilters, CatalogChanged, ProjectionRebuildNeeded
    unified_tours = UnifiedTours(catalog_db, quotes=quote_service)
    app = web.Application(client_max_size=20 * 1024)
    state = {
        "jobs": jobs,
        "bot_username": "Naghshehbot",
        "token": token,
        "state_dir": Path(state_dir),
        "bot_status": "disabled",
    }
    app[APP_STATE] = state

    def response(data, status=200):
        return web.json_response(
            data,
            status=status,
            dumps=lambda x: json.dumps(x, ensure_ascii=False, allow_nan=False),
        )

    def origin_check(request):
        origin = request.headers.get("Origin")
        if origin and (
            urlsplit(origin).netloc != request.host
            or urlsplit(origin).scheme not in ("https", "http")
        ):
            raise web.HTTPForbidden(text="درخواست نامعتبر است.")

    def auth(request, *, write=False):
        raw = request.cookies.get("mini_session", "")
        row = jobs.db.execute(
            "SELECT * FROM sessions WHERE hash=? AND expires>?",
            (hashlib.sha256(raw.encode()).hexdigest(), clock()),
        ).fetchone()
        if not row:
            raise web.HTTPUnauthorized(text="لطفاً برنامه را از تلگرام باز کنید.")
        if write:
            origin_check(request)
            if not hmac.compare_digest(
                request.headers.get("X-CSRF-Token", ""), row["csrf"]
            ):
                raise web.HTTPForbidden(text="درخواست نامعتبر است.")
        return row

    async def index(request):
        return web.FileResponse(ROOT / "telegram_web/index.html")

    async def meta(request):
        return response(
            {
                "cities": [
                    {k: v for k, v in city.items() if k != "bbox"}
                    for city in CITIES.values()
                ],
                "bot_username": state["bot_username"],
                "cooldown_seconds": COOLDOWN,
                "search_limit": SEARCH_LIMIT,
                "downloads_enabled": False,
                "tours_enabled": True,
                "stop_enabled": True,
                "saved_searches_enabled": True,
                "search_timeout_seconds": CRAWL_TIMEOUT,
                "no_new_results_seconds": NO_NEW_RESULTS_TIMEOUT,
            }
        )

    async def login(request):
        origin_check(request)
        try:
            body = await request.json()
            user = validate_init_data(
                body.get("init_data") if isinstance(body, dict) else None,
                token,
                now=clock(),
            )
        except (ValueError, TypeError, AttributeError, KeyError):
            return response(
                {
                    "error": "auth",
                    "message": "برای جست‌وجو، برنامه را دوباره از داخل تلگرام باز کنید.",
                },
                401,
            )
        session, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(24)
        jobs.db.execute("DELETE FROM sessions WHERE expires<?", (clock(),))
        jobs.db.execute(
            "INSERT INTO sessions VALUES(?,?,?,?,?)",
            (
                hashlib.sha256(session.encode()).hexdigest(),
                user["id"],
                user["first_name"],
                csrf,
                clock() + 12 * 3600,
            ),
        )
        jobs.db.commit()
        r = response({"ok": True})
        r.set_cookie(
            "mini_session",
            session,
            httponly=True,
            secure=secure_cookies,
            samesite="Strict",
            max_age=12 * 3600,
            path="/",
        )
        return r

    async def me(request):
        session = auth(request)
        latest = jobs.db.execute(
            "SELECT id FROM jobs WHERE user_id=? ORDER BY created DESC LIMIT 1",
            (session["user_id"],),
        ).fetchone()
        return response(
            {
                "first_name": session["name"],
                "csrf": session["csrf"],
                "next_at": jobs.next_at(session["user_id"]),
                "server_time": clock(),
                "features": {"tours_v2_enabled": bool(tours_v2_enabled)},
                "last_job_id": latest["id"] if latest else None,
                **jobs.quota(session["user_id"]),
            }
        )

    async def submit(request):
        session = auth(request, write=True)
        try:
            body = await request.json()
            if not isinstance(body, dict) or set(body) - {"city", "query"}:
                raise ValueError()
            city = city_id(body.get("city"))
            query = body.get("query")
            if city is None:
                return response(
                    {
                        "error": "under_construction",
                        "message": "جست‌وجو در این شهر در دست ساخت است. فعلاً تهران، دبی و استانبول فعال هستند.",
                    },
                    501,
                )
            if (
                not isinstance(query, str)
                or not 1 <= len(query.strip()) <= 200
                or any(unicodedata.category(c) == "Cc" for c in query)
            ):
                raise ValueError()
        except (ValueError, TypeError):
            return response(
                {
                    "error": "invalid_query",
                    "message": "عبارت جست‌وجو باید بین ۱ تا ۲۰۰ نویسه باشد.",
                },
                400,
            )
        data, status = jobs.submit(session["user_id"], city, query.strip())
        r = response(data, status)
        if data.get("retry_after"):
            r.headers["Retry-After"] = str(data["retry_after"])
        return r

    def ranked_view(view, request):
        mode = request.query.get("ranking", "reputation")
        if mode not in ("reputation", "visibility", "nearby", "title"):
            raise web.HTTPBadRequest(text="روش رتبه‌بندی معتبر نیست.")
        if view["result"] and mode != "reputation":
            view["result"] = rank_result(
                view["result"],
                ranking=mode,
                origin=CITIES[view["city"]]["center"] if mode == "nearby" else None,
            )
        return view

    async def job(request):
        session = auth(request)
        return response(
            ranked_view(
                jobs.view(request.match_info["id"], session["user_id"]), request
            )
        )

    async def stop_job(request):
        session = auth(request, write=True)
        return response(jobs.stop(request.match_info["id"], session["user_id"]), 202)

    async def saved_searches(request):
        session = auth(request)
        key = request.match_info.get("id")
        if key:
            return response(
                ranked_view(jobs.saved_view(key, session["user_id"]), request)
            )
        return response({"searches": jobs.saved_searches()})

    async def download(request):
        session = auth(request)
        ident = request.match_info["id"]
        jobs.get(ident, session["user_id"])
        return response(
            {
                "error": "demo_download_disabled",
                "message": "دریافت فایل در نسخهٔ دمو غیرفعال است.",
            },
            403,
        )

    async def stream(request):
        origin_check(request)
        session = auth(request)
        ident = request.match_info["id"]
        jobs.get(ident, session["user_id"])
        ws = web.WebSocketResponse(heartbeat=20, receive_timeout=45, max_msg_size=1024)
        await ws.prepare(request)
        revision = -1
        while not ws.closed:
            if session["expires"] < clock():
                await ws.close(code=1008, message=b"Session expired")
                break
            if revision != jobs.revision:
                revision = jobs.revision
                view = jobs.view(ident, session["user_id"])
                await ws.send_json(
                    view, dumps=lambda x: json.dumps(x, ensure_ascii=False)
                )
                if view["status"] in TERMINAL:
                    await ws.close()
                    break
            try:
                message = await ws.receive(timeout=2)
                if message.type in (WSMsgType.CLOSE, WSMsgType.CLOSED, WSMsgType.ERROR):
                    break
            except asyncio.TimeoutError:
                continue
        return ws

    async def health(request):
        ready = False
        try:
            async with (
                ClientSession(timeout=ClientTimeout(total=2), trust_env=False) as s,
                s.get(cdp_url + "/json/version") as r,
            ):
                ready = r.status == 200
        except (ClientError, TimeoutError):
            ready = False
        return response(
            {
                "service": "نقشه خوان",
                "ready": ready,
                "worker": bool(jobs.task and not jobs.task.done()),
                "bot": state["bot_status"],
            }
        )

    async def healthz(request):
        return web.json_response({"ok": True})

    async def tour_catalog(request):
        auth(request, write=request.method == "POST")
        try:
            if request.method == "GET":
                await tours.ready()
                return response(tours.metadata)
            body = await request.json()
            filters = BrowseFilters.model_validate(body)
            tour_id = request.match_info.get("id")
            if tour_id:
                if len(tour_id) > 100:
                    raise ValueError("Invalid tour identifier")
                data = await tours.detail(tour_id, filters)
                if data is None:
                    return response(
                        {"message": "این تور در داده‌های ذخیره‌شده پیدا نشد."}, 404
                    )
            else:
                data = await tours.search(filters)
            return response(data)
        except (ValueError, TypeError):
            return response(
                {
                    "message": "فیلترها معتبر نیستند. تاریخ، قیمت و بازهٔ انتخاب‌شده را بررسی کنید."
                },
                400,
            )
        except (OSError, sqlite3.Error):
            LOG.warning("Tour catalog unavailable")
            return response(
                {"message": "فهرست تورها موقتاً در دسترس نیست. لطفاً دوباره تلاش کنید."},
                503,
            )

    async def tour_catalog_v2(request):
        auth(request, write=request.method == 'POST')
        if not tours_v2_enabled:
            return response({'code': 'tours_v2_disabled', 'message': 'جستجوی یکپارچه هنوز فعال نشده است.'}, 503)
        try:
            endpoint = request.match_info.get('endpoint')
            if request.method == 'GET':
                if endpoint == 'meta':
                    return response(await unified_tours.meta())
                flag = request.query.get('include_empty', '0')
                if flag not in {'0', '1'}:
                    raise ValueError('Invalid include_empty')
                return response(await unified_tours.places(request.query.get('q', ''),
                    int(request.query.get('limit', '10')), flag == '1'))
            body = await request.json()
            tour_id = request.match_info.get('tour_id')
            if tour_id:
                if request.match_info.get('operation') == 'options':
                    data = await unified_tours.options(tour_id, OptionFilters.model_validate(body))
                    return response(data, 200) if data else response({'message': 'تور فعالی پیدا نشد.'}, 404)
                data = await unified_tours.detail(tour_id, DetailFilters.model_validate(body))
                return response(data, 200) if data else response({'message': 'تور فعالی پیدا نشد.'}, 404)
            return response(await unified_tours.search(SearchFilters.model_validate(body)))
        except CatalogChanged:
            return response({'code': 'catalog_changed', 'message': 'فهرست تغییر کرده است؛ جستجو را تازه کنید.'}, 409)
        except ProjectionRebuildNeeded:
            return response({'code': 'projection_rebuild_needed', 'rebuild_needed': True,
                             'message': 'نمایه جستجوی تورها باید به‌روز شود.'}, 503)
        except ValidationError as exc:
            if any('agency_ids' in error['loc'] for error in exc.errors()):
                return response({'code': 'invalid_agency_ids',
                                 'message': 'شناسه آژانس ناشناخته یا برای تورها غیرفعال است.'}, 422)
            return response({'code': 'invalid_filters', 'message': 'فیلترها معتبر نیستند.'}, 400)
        except (ValueError, TypeError):
            return response({'code': 'invalid_filters', 'message': 'فیلترها معتبر نیستند.'}, 400)
        except (OSError, sqlite3.Error):
            return response({'code': 'catalog_unavailable', 'message': 'فهرست تورها موقتاً در دسترس نیست.'}, 503)

    async def tour_quote(request):
        auth(request, write=True)
        from travel_crawlers.domain import QuoteRequest
        try:
            body = await request.json()
            if not isinstance(body,dict) or len(request.match_info['id']) > 100:
                raise ValueError('Invalid quote request')
            body.update(tour_id=request.match_info['id'], agency_id='tahagasht')
            data = await tours.quote(QuoteRequest.model_validate(body))
            if data is None:
                return response({'message':'این تور اکنون در فهرست فعال نیست.'},404)
            return response(data)
        except (ValueError,TypeError,AttributeError):
            return response({'message':'تاریخ‌ها و مسافران هر اتاق را بررسی کنید.'},400)
        except (OSError,sqlite3.Error):
            return response({'message':'استعلام موقتاً در دسترس نیست.'},503)

    @web.middleware
    async def headers(request, handler):
        try:
            r = await handler(request)
        except web.HTTPException as exc:
            r = response({"message": exc.text}, exc.status)
        if not r.prepared:
            r.headers["X-Content-Type-Options"] = "nosniff"
            r.headers["Referrer-Policy"] = "no-referrer"
            r.headers["Cache-Control"] = (
                "no-store" if request.path.startswith("/api/") else "no-cache"
            )
            r.headers["Content-Security-Policy"] = (
                "default-src 'self'; script-src 'self' https://telegram.org; style-src 'self'; font-src 'self'; img-src 'self' https: data:; connect-src 'self' wss:; frame-ancestors https://web.telegram.org https://*.telegram.org; base-uri 'self'; form-action 'self'"
            )
        return r

    app.middlewares.append(headers)
    app.router.add_get("/", index)
    app.router.add_get("/api/meta", meta)
    app.router.add_post("/api/session", login)
    app.router.add_get("/api/me", me)
    app.router.add_post("/api/search", submit)
    app.router.add_get("/api/jobs/{id}", job)
    app.router.add_post("/api/jobs/{id}/stop", stop_job)
    app.router.add_get("/api/saved-searches", saved_searches)
    app.router.add_get("/api/saved-searches/{id}", saved_searches)
    app.router.add_get("/api/jobs/{id}/stream", stream)
    app.router.add_get("/api/jobs/{id}/download", download)
    app.router.add_get("/api/health", health)
    app.router.add_get("/healthz", healthz)
    app.router.add_get("/api/tours/meta", tour_catalog)
    app.router.add_get('/api/tours/v2/{endpoint:meta|places}', tour_catalog_v2)
    app.router.add_post('/api/tours/v2/search', tour_catalog_v2)
    app.router.add_post('/api/tours/v2/{tour_id}/{operation:options}', tour_catalog_v2)
    app.router.add_post('/api/tours/v2/{tour_id}', tour_catalog_v2)
    app.router.add_post("/api/tours/search", tour_catalog)
    app.router.add_post("/api/tours/{id}/quote", tour_quote)
    app.router.add_post("/api/tours/{id}", tour_catalog)
    app.router.add_static("/assets/", ROOT / "telegram_web/assets", show_index=False)

    async def lifecycle(application):
        await jobs.start()
        bot_task = None
        if bot_enabled:
            from telegram_bot import poll_bot

            bot_task = asyncio.create_task(poll_bot(state))
        yield
        await quote_service.close()
        if bot_task:
            bot_task.cancel()
            with suppress(asyncio.CancelledError):
                await bot_task
        await jobs.close()

    app.cleanup_ctx.append(lifecycle)
    return app


def main():
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if not token:
        raise SystemExit("TELEGRAM_BOT_TOKEN is required")
    os.umask(0o077)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    web.run_app(
        create_app(
            token=token,
            state_dir=Path(os.environ.get("MINIAPP_STATE_DIR", ROOT / "var/telegram")),
            cdp_url=os.environ.get("MINIAPP_CDP_URL", "http://127.0.0.1:9339"),
            bot_enabled=True,
            catalog_db=Path(os.environ.get("MINIAPP_TOUR_CATALOG", DEFAULT_CATALOG)),
        ),
        host="127.0.0.1",
        port=int(os.environ.get("MINIAPP_PORT", "8787")),
        access_log=None,
    )


if __name__ == "__main__":
    main()
