"""Loopback boot preview and controlled benchmark cases; never used by deployment.

Uses the existing disposable preview session, real public Tours catalog, and a
synthetic 89 KB Maps restore view. Benchmark SDK traffic is a 30 KB local shim.
"""
import argparse
import asyncio
import json
import tempfile
import time
from pathlib import Path

from aiohttp import web

from serve_unified_tours_preview import create_preview_app


WEB = Path(__file__).resolve().parents[1] / "telegram_web"


def create_boot_preview(catalog, archive, state_dir, baseline):
    app = create_preview_app(catalog, archive, state_dir)
    timed_out_once = False

    @web.middleware
    async def benchmark_case(request, handler):
        nonlocal timed_out_once
        if request.remote not in {"127.0.0.1", "::1"}:
            raise web.HTTPForbidden(text="Loopback preview only")
        case = request.cookies.get("boot_preview_case", "")
        if case and request.path == "/api/session":
            return web.json_response({"ok": True})  # Only the local SDK shim uses synthetic initData.
        if case and request.path == "/api/meta":
            if case == "slow":
                await asyncio.sleep(14)
            elif case == "timeout" and not timed_out_once:
                timed_out_once = True
                await asyncio.sleep(35)
            elif case == "error":
                response = web.json_response({"message": "ارتباط برقرار نشد. دوباره تلاش کنید."}, status=503)
                response.set_cookie("boot_preview_case", "normal", samesite="Strict")
                return response
        if case and request.path == "/api/me":
            if case == "guest":
                return web.json_response({"message": "برای ورود، برنامه را از تلگرام باز کنید."}, status=401)
            response = await handler(request)
            data = json.loads(response.body)
            if response.status == 200:
                data["last_job_id"] = "synthetic-boot-job"
                if case == "v1":
                    data["features"]["tours_v2_enabled"] = False
                return web.json_response(data)
            return response
        if case and request.path == "/api/jobs/synthetic-boot-job":
            now = time.time()
            data = {"id": "synthetic-boot-job", "city": "tehran", "query": "نمونهٔ آزمایشی",
                    "status": "done", "created_at": now, "updated_at": now, "server_time": now,
                    "message": "نمونهٔ بازیابی؛ بدون دادهٔ کاربر", "progress": {},
                    "result": {"locations": [], "count": 0}, "padding": "x" * 88000}
            return web.json_response(data)
        response = await handler(request)
        if request.path == "/":
            response.del_cookie("boot_preview_case")
        return response

    app.middlewares.insert(0, benchmark_case)

    async def benchmark(request):
        nonlocal timed_out_once
        version = request.match_info["version"]
        if version not in {"before", "after"}:
            raise web.HTTPNotFound()
        case = request.query.get("case", "normal")
        if case not in {"normal", "slow", "sdk-slow", "timeout", "error", "guest", "v1"}:
            raise web.HTTPBadRequest()
        if case == "timeout":
            timed_out_once = False
        text = ((baseline if version == "before" else WEB) / "index.html").read_text()
        text = text.replace("https://telegram.org/js/telegram-web-app.js?64", "/boot-preview-sdk.js")
        if version == "before":
            text = text.replace('"/assets/', '"/before/assets/')
        response = web.Response(text=text, content_type="text/html", headers={"Cache-Control": "no-store"})
        response.set_cookie("boot_preview_case", case, samesite="Strict")
        return response

    async def sdk(request):
        if request.cookies.get("boot_preview_case") == "sdk-slow":
            await asyncio.sleep(14)
        guest = request.cookies.get("boot_preview_case") == "guest"
        body = "window.Telegram={WebApp:{initData:" + json.dumps("" if guest else "synthetic-local-preview") + ",ready(){},expand(){},onEvent(){},BackButton:{show(){},hide(){},onClick(){}}}};"
        return web.Response(text=body + "/*" + "x" * (30000 - len(body) - 4) + "*/", content_type="application/javascript")

    app.router.add_get("/benchmark/{version}", benchmark)
    app.router.add_get("/boot-preview-sdk.js", sdk)
    app.router.add_static("/before/assets/", baseline / "assets", show_index=False)
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--baseline-web", type=Path, required=True)
    parser.add_argument("--port", type=int, default=8793)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="neshan-boot-preview-") as state:
        web.run_app(create_boot_preview(args.catalog, args.archive, Path(state), args.baseline_web),
                    host="127.0.0.1", port=args.port, access_log=None, print=None)


if __name__ == "__main__":
    main()
