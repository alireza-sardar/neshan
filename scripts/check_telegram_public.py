"""Public HTTPS/session/WebSocket/real-crawl check with an operator-signed test identity.

The bot secret is read from the private environment file, never logged. This is
not a substitute for a human opening the Mini App in their Telegram client.
"""

import asyncio
import hashlib
import hmac
import json
import os
import sys
import time
from pathlib import Path
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from aiohttp import ClientSession, ClientTimeout, WSMsgType

from telegram_app import CRAWL_TIMEOUT
from telegram_bot import TelegramAPI

ROOT = Path(__file__).resolve().parent.parent


async def main():
    config = dict(
        line.split("=", 1)
        for line in (Path.home() / ".config/neshan-telegram/bot.env")
        .read_text()
        .splitlines()
        if "=" in line
    )
    token = config["TELEGRAM_BOT_TOKEN"]
    url = json.loads((ROOT / "var/telegram/public-url.json").read_text())["url"]
    data = {
        "auth_date": str(int(time.time())),
        "user": json.dumps(
            {
                "id": int(os.environ.get("MINIAPP_TEST_USER_ID", "8694201882")),
                "first_name": "Deployment test",
            }
        ),
    }
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    data["hash"] = hmac.new(
        secret,
        "\n".join(f"{k}={v}" for k, v in sorted(data.items())).encode(),
        hashlib.sha256,
    ).hexdigest()
    async with ClientSession(timeout=ClientTimeout(total=35), trust_env=True) as s:
        api = TelegramAPI(s, token)
        me = await api.call("getMe")
        menu = await api.call("getChatMenuButton")
        assert menu["web_app"]["url"].rstrip("/") == url.rstrip("/")
        assert me["username"] == "Naghshehbot"
        async with s.post(
            url + "/api/session",
            json={"init_data": urlencode(data)},
            headers={"Origin": url},
        ) as r:
            assert r.status == 200
            assert (
                "Secure" in r.headers["Set-Cookie"]
                and "HttpOnly" in r.headers["Set-Cookie"]
            )
        async with s.get(url + "/api/me") as r:
            identity = await r.json()
            assert r.status == 200
        headers = {"Origin": url, "X-CSRF-Token": identity["csrf"]}
        async with s.post(
            url + "/api/search",
            json={"city": "Paris", "query": "cafe"},
            headers=headers,
        ) as r:
            assert r.status == 501
        async with s.post(
            url + "/api/search",
            json={"city": "tehran", "query": "برج میلاد"},
            headers=headers,
        ) as r:
            submission = await r.json()
            assert r.status == 202, {
                "status": r.status,
                "error": submission.get("error"),
            }
        ident = submission["job_id"]
        print(
            "Public authenticated crawl accepted; observing WebSocket progress",
            flush=True,
        )
        frames = 0
        live_cards = False
        final = None
        async with asyncio.timeout(CRAWL_TIMEOUT + 300):
            async with s.ws_connect(
                url + f"/api/jobs/{ident}/stream", headers={"Origin": url}, heartbeat=15
            ) as ws:
                async for message in ws:
                    if message.type == WSMsgType.TEXT:
                        frame = json.loads(message.data)
                        frames += 1
                        count = (frame.get("result") or {}).get("count", 0)
                        if (
                            frame["status"]
                            not in ("done", "partial", "failed", "interrupted")
                            and count
                        ):
                            live_cards = True
                        print(
                            "Live:",
                            frame["status"],
                            count,
                            frame.get("progress", {}).get("phase", "queue"),
                            flush=True,
                        )
                        if frame["status"] in (
                            "done",
                            "partial",
                            "failed",
                            "interrupted",
                        ):
                            final = frame
                            break
        assert final is not None and final["result"]["count"] > 0
        assert live_cards, "Real result cards must appear before crawl completion"
        assert final["status"] == "done", final["message"]
        async with s.get(url + f"/api/jobs/{ident}/download") as r:
            exported = await r.json()
            assert r.status == 403 and exported["error"] == "demo_download_disabled"
            assert "Content-Disposition" not in r.headers
        async with s.post(
            url + "/api/search",
            json={"city": "dubai", "query": "cafe"},
            headers=headers,
        ) as r:
            cooldown_status = r.status
            assert cooldown_status == 429
        report = {
            "ok": True,
            "public_url": url,
            "bot": me["username"],
            "menu_verified": True,
            "secure_session": True,
            "websocket_frames": frames,
            "cards_before_completion": live_cards,
            "real_crawl_count": final["result"]["count"],
            "city": "tehran",
            "status": final["status"],
            "cooldown_http_status": cooldown_status,
            "demo_download_block_verified": True,
            "identity": "operator-signed test identity; native Telegram client not automated",
        }
        output = ROOT / "var/health/telegram-public"
        output.mkdir(parents=True, exist_ok=True)
        (output / "report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2)
        )
        print(json.dumps(report, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
