"""Loopback-only Tours preview with a disposable synthetic Mini App session.

This runner does not change telegram_app authentication or use a real Telegram identity.
"""
import argparse
import hashlib
import secrets
import sys
import tempfile
import time
from pathlib import Path

from aiohttp import web

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from telegram_app import APP_STATE, create_app
from travel_crawlers.agencies.tahagasht.quotes import LiveQuotes


async def disabled_map_search(*_args, **_kwargs):
    raise RuntimeError("Maps search is disabled in the Tours preview")


def create_preview_app(catalog: Path, archive: Path, state_dir: Path, *, v2_enabled: bool = True):
    session = secrets.token_urlsafe(32)
    csrf = secrets.token_urlsafe(24)
    quote_service = LiveQuotes(archive_db=archive, persist=False)
    app = create_app(
        token="local-preview-only",
        state_dir=state_dir,
        searcher=disabled_map_search,
        secure_cookies=False,
        bot_enabled=False,
        catalog_db=catalog,
        tour_quote_service=quote_service,
        tours_v2_enabled=v2_enabled,
    )
    jobs = app[APP_STATE]["jobs"]
    jobs.db.execute(
        "INSERT INTO sessions(hash,user_id,name,csrf,expires) VALUES(?,?,?,?,?)",
        (hashlib.sha256(session.encode()).hexdigest(), -1, "Local preview", csrf, time.time() + 12 * 3600),
    )
    jobs.db.commit()

    @web.middleware
    async def preview_entry(request, handler):
        if request.remote not in {"127.0.0.1", "::1"}:
            raise web.HTTPForbidden(text="Loopback preview only")
        if request.path == "/api/search" or request.path.startswith("/api/jobs/"):
            raise web.HTTPForbidden(text="Maps jobs are disabled in this preview")
        response = await handler(request)
        if request.path == "/" and request.method == "GET":
            response.set_cookie(
                "mini_session", session, httponly=True, secure=False, samesite="Strict",
                max_age=12 * 3600, path="/",
            )
        return response

    app.middlewares.insert(0, preview_entry)
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--port", type=int, default=8790)
    parser.add_argument("--v2-disabled", action="store_true", help="Show the unchanged v1 Tours UI in a separate loopback preview")
    args = parser.parse_args()
    if not args.catalog.is_file() or not args.archive.is_file():
        parser.error("Existing catalog and Tahagasht archive paths are required")
    with tempfile.TemporaryDirectory(prefix="neshan-unified-tours-preview-") as state_dir:
        print(f"Unified Tours worktree preview: http://127.0.0.1:{args.port}/#tours", flush=True)
        web.run_app(
            create_preview_app(args.catalog, args.archive, Path(state_dir), v2_enabled=not args.v2_disabled),
            host="127.0.0.1", port=args.port, access_log=None, print=None,
        )


if __name__ == "__main__":
    main()
