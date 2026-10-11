"""One browser lane, persisted pacing, and bounded retries for read-only requests."""

from __future__ import annotations

import asyncio
import hashlib
import json
import math
import os
import sqlite3
import time
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlsplit


class TransportError(RuntimeError):
    def __init__(self, message, *, status=None, retry_at=None):
        super().__init__(message)
        self.status = status
        self.retry_at = retry_at


def retry_after(value, now=None):
    now = time.time() if now is None else now
    if not isinstance(value, str):
        return None
    try:
        seconds = float(value)
        return max(0.0, seconds) if math.isfinite(seconds) else None
    except ValueError:
        try:
            return max(0.0, parsedate_to_datetime(value).timestamp() - now)
        except (ValueError, TypeError, OverflowError):
            return None


class BrowserLane:
    def __init__(self, directory: Path, cdp_url: str):
        import fcntl

        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        digest = hashlib.sha256(
            f"loopback:{urlsplit(cdp_url).port}".encode()
        ).hexdigest()[:16]
        self.fd = os.open(
            directory / (digest + ".lock"), os.O_CREAT | os.O_WRONLY, 0o600
        )
        try:
            fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            os.close(self.fd)
            self.fd = None
            raise TransportError(
                "this Chrome browser is already being used by another crawl"
            )

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None


class RateController:
    def __init__(
        self,
        path: Path,
        delay: float,
        *,
        max_retries=2,
        max_wait=90.0,
        note=None,
        clock=time.time,
        sleep=asyncio.sleep,
        provider="Neshan",
    ):
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
        os.close(fd)
        os.chmod(path, 0o600)
        self.db = sqlite3.connect(path)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS state(key TEXT PRIMARY KEY,value TEXT)"
        )
        self.delay = delay
        self.max_retries = max_retries
        self.max_wait = max_wait
        self.note = note or (lambda message: None)
        self.clock = clock
        self.sleep = sleep
        self.attempts = 0
        self.retries = 0
        self.rate_limits = 0
        self.waited = 0.0
        self.last_retry_at = None
        self.provider = provider

    def get(self, key, default):
        row = self.db.execute("SELECT value FROM state WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def set(self, key, value):
        with self.db:
            self.db.execute(
                "INSERT INTO state VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, json.dumps(value)),
            )

    async def ready(self):
        cooldown = self.get("cooldown_until", 0)
        remaining = max(0.0, cooldown - self.clock())
        if remaining > max(0.0, self.max_wait - self.waited):
            raise TransportError(
                f"{self.provider} cooldown is active; resume after retry_at",
                status=self.get("cooldown_status", 429),
                retry_at=cooldown,
            )
        if remaining:
            self.note(f"Waiting {remaining:.0f}s for {self.provider} cooldown")
            while remaining > 0:
                chunk = min(5.0, remaining)
                await self.sleep(chunk)
                self.waited += chunk
                remaining = max(0.0, cooldown - self.clock())
        spacing = max(
            0.0,
            self.get("last_attempt", 0)
            + max(self.delay, self.get("adaptive_delay", 0))
            - self.clock(),
        )
        if spacing:
            await self.sleep(spacing)

    def attempted(self):
        self.attempts += 1
        self.set("last_attempt", self.clock())

    def failed(self, status, header, attempt):
        if status == 429:
            self.rate_limits += 1
            streak = self.get("rate_limit_streak", 0) + 1
            self.set("rate_limit_streak", streak)
            wait = max(
                retry_after(header, self.clock()) or 0,
                min(3600.0, 60.0 * 2 ** min(streak - 1, 6)),
            )
            self.set(
                "adaptive_delay",
                min(60.0, max(3.0, self.get("adaptive_delay", self.delay) * 2)),
            )
        else:
            wait = max(
                retry_after(header, self.clock()) or 0, min(30.0, 2.0 * 2**attempt)
            )
        until = max(self.get("cooldown_until", 0), self.clock() + wait)
        self.set("cooldown_until", until)
        self.set("cooldown_status", status)
        self.last_retry_at = until
        self.note(
            f"{self.provider} HTTP {status or 'network failure'}; cooldown saved, retry in {wait:.0f}s"
        )
        return until

    async def request(self, operation):
        for attempt in range(self.max_retries + 1):
            await self.ready()
            self.attempted()
            if attempt:
                self.retries += 1
            try:
                response = await operation()
            except Exception:
                response = {"status": None, "retry_after": None}
            status = response.get("status")
            if status == 200:
                self.set("rate_limit_streak", 0)
                return response
            retryable = status in {None, 429, 500, 502, 503, 504}
            until = (
                self.failed(status, response.get("retry_after"), attempt)
                if retryable
                else None
            )
            if not retryable or attempt == self.max_retries:
                raise TransportError(
                    f"{self.provider} read returned HTTP {status}", status=status, retry_at=until
                )
        raise AssertionError("unreachable")

    def summary(self):
        return {
            "attempts_this_run": self.attempts,
            "retries_this_run": self.retries,
            "rate_limits_this_run": self.rate_limits,
            "cooldown_until": self.get("cooldown_until", 0),
            "effective_delay_seconds": max(self.delay, self.get("adaptive_delay", 0)),
        }

    def close(self):
        self.db.close()


class BrowserTransport:
    def __init__(self, page, rate, client_version, identity_header=None):
        self.page = page
        self.rate = rate
        self.headers = {
            "X-Client-Version": client_version,
            "Content-Type": "application/json",
        }
        if identity_header:
            self.headers["uuid"] = identity_header

    async def get(self, path, *, payload=None, parameter="body", extra_query=""):
        if not path.startswith("/maps/pwa-api/") or "?" in path or ".." in path:
            raise ValueError("unsupported browser API path")

        async def operation():
            return await asyncio.wait_for(
                self.page.evaluate(
                    """async ({path,payload,parameter,extraQuery,headers}) => {
                let url = path;
                if (payload !== null) url += '?' + parameter + '=' + encodeURIComponent(btoa(encodeURIComponent(JSON.stringify(payload))));
                if (extraQuery) url += (url.includes('?') ? '&' : '?') + extraQuery;
                const controller = new AbortController();
                const timer = setTimeout(() => controller.abort(), 30000);
                try {
                    const r = await fetch(url, {method:'GET', credentials:'include', cache:'no-store',headers,signal:controller.signal});
                    const text = await r.text();
                    return {status:r.status, retry_after:r.headers.get('Retry-After'),text:text.length<=2097152?text:null};
                } finally { clearTimeout(timer); }
            }""",
                    {
                        "path": path,
                        "payload": payload,
                        "parameter": parameter,
                        "extraQuery": extra_query,
                        "headers": self.headers,
                    },
                ),
                timeout=40,
            )

        return await self.rate.request(operation)
