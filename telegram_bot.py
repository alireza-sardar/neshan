"""Minimal long-poll bot; responds only to incoming private-chat requests."""

import asyncio
import json
import logging
import secrets
import time
import re
from pathlib import Path
from urllib.parse import urlsplit

from aiohttp import ClientSession, ClientTimeout

LOG = logging.getLogger("miniapp.bot")

# Some Android clients position Persian menu text outside the native button.
# A compact icon avoids RTL text measurement in Telegram's message composer.
MENU_TEXT = "🔎"


def public_url(state_dir):
    try:
        value = json.loads((state_dir / "public-url.json").read_text())["url"]
        p = urlsplit(value)
        if p.scheme == "https" and p.hostname and not p.username and not p.password:
            return value
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def pending_tunnel_alert(state_dir):
    """Read only the tunnel supervisor's private, owner-targeted event file."""
    path = Path(state_dir) / "tunnel-alert.json"
    try:
        value = json.loads(path.read_text())
        target = str(value["chat_id"])
        kind = str(value["kind"])
        if not re.fullmatch(r"-?[0-9]{1,20}", target) or kind not in {
            "tunnel_recovery", "tunnel_recovery_cooldown"
        }:
            return None
        return path, target, kind
    except (OSError, ValueError, KeyError, TypeError):
        return None


class TelegramAPI:
    def __init__(self, session, token):
        self.session, self.base = session, "https://api.telegram.org/bot" + token + "/"

    async def call(self, method, **body):
        # Intermediaries can cache POST responses by URL despite different bodies.
        # Unique URLs prevent stale menu writes and replayed getUpdates batches.
        async with self.session.post(
            self.base + method,
            params={"request_id": secrets.token_hex(12)},
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json", "Cache-Control": "no-store"},
        ) as response:
            result = await response.json()
            if not result.get("ok"):
                # Do not log aiohttp exception URLs, which contain the bot token.
                raise RuntimeError(
                    "Telegram operation failed: "
                    + method
                    + " ("
                    + str(response.status)
                    + ")"
                )
            return result["result"]


async def poll_bot(app):
    db = app["jobs"].db
    db.execute("CREATE TABLE IF NOT EXISTS bot_state(key TEXT PRIMARY KEY,value TEXT)")
    db.commit()

    def state(key, default=None):
        row = db.execute("SELECT value FROM bot_state WHERE key=?", (key,)).fetchone()
        return row[0] if row else default

    def save(key, value):
        db.execute(
            "INSERT INTO bot_state VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, str(value)),
        )
        db.commit()

    offset = int(state("offset", "0"))
    configured = False
    async with ClientSession(
        # The configured system proxy replayed old successful menu responses.
        # Direct HTTPS reaches Telegram and is available on this deployment.
        timeout=ClientTimeout(total=40),
        trust_env=False,
    ) as session:
        api = TelegramAPI(session, app["token"])
        failures = 0
        while True:
            try:
                if not configured:
                    me = await api.call("getMe")
                    app["bot_username"] = me["username"]
                    webhook = await api.call("getWebhookInfo")
                    if webhook.get("url"):
                        app["bot_status"] = "existing_webhook"
                        LOG.warning(
                            "Existing Telegram webhook prevents long polling; webhook preserved"
                        )
                        await asyncio.sleep(30)
                        continue
                    await api.call(
                        "setMyCommands",
                        commands=[
                            {
                                "command": "start",
                                "description": "باز کردن نقشه خوان",
                            },
                            {"command": "help", "description": "راهنمای استفاده"},
                        ],
                    )
                    if me.get("first_name") != "نقشه خوان":
                        await api.call("setMyName", name="نقشه خوان")
                    await api.call(
                        "setMyDescription",
                        description="نقشه خوان؛ از جست‌وجو تا شناخت",
                    )
                    await api.call(
                        "setMyShortDescription",
                        short_description="جست‌وجوی مکان و مرور تورهای طاهاگشت با نقشه خوان",
                    )
                    configured = True
                url = public_url(app["state_dir"])
                menu_text = MENU_TEXT
                if url and (
                    state("menu_url") != url or state("menu_text") != menu_text
                ):
                    await api.call(
                        "setChatMenuButton",
                        menu_button={
                            "type": "web_app",
                            "text": menu_text,
                            "web_app": {"url": url},
                        },
                    )
                    save("menu_url", url)
                    save("menu_text", menu_text)
                    LOG.info("Telegram app menu configured")
                alert = pending_tunnel_alert(app["state_dir"])
                if alert:
                    path, target, kind = alert
                    text = (
                        "بازیابی خودکار تونل مینی‌اپ آغاز شد؛ در صورت موفقیت پیوند منو به‌روزرسانی می‌شود."
                        if kind == "tunnel_recovery"
                        else "بازیابی خودکار تونل مینی‌اپ به سقف تلاش رسید و در دوره انتظار است."
                    )
                    await api.call("sendMessage", chat_id=target, text=text)
                    path.unlink(missing_ok=True)
                    LOG.warning("Tunnel owner alert delivered (%s, id=***%s)", kind, target[-3:])
                app["bot_status"] = "polling"
                updates = await api.call(
                    "getUpdates", offset=offset, timeout=25, allowed_updates=["message"]
                )
                for update in updates:
                    message = update.get("message", {})
                    chat = message.get("chat", {})
                    if (
                        chat.get("type") == "private"
                        and message.get("text")
                        and not message.get("from", {}).get("is_bot")
                    ):
                        # Bound repeated bot replies independently from crawl quotas.
                        key = "reply:" + str(chat["id"])
                        if time.time() - float(state(key, "0")) >= 3:
                            url = public_url(app["state_dir"])
                            text = (
                                "به نقشه خوان خوش آمدید 🌍\n\n"
                                "نام دقیق مکان یا هر عبارتی که می‌خواهید پیدا کنید را بنویسید.\n"
                                "شهرهای فعال: تهران، دبی و استانبول\n"
                                "هر کاربر حداکثر ۵ جست‌وجو دارد؛ هر ۱۰ دقیقه یک نوبت.\n"
                                "پیشرفت و نتایج را داخل برنامه خواهید دید.\n\n"
                                "در بخش «تورهای طاهاگشت»، پیشنهادهای سفر را با فیلترهای مقصد، هتل، تاریخ و قیمت ببینید. "
                                "مرور تورهای ذخیره‌شده از سهمیهٔ جست‌وجوی مکان کم نمی‌کند."
                            )
                            kwargs = (
                                {
                                    "reply_markup": {
                                        "inline_keyboard": [
                                            [
                                                {
                                                    "text": "🔎 باز کردن نقشه خوان",
                                                    "web_app": {"url": url},
                                                }
                                            ]
                                        ]
                                    }
                                }
                                if url
                                else {}
                            )
                            if not url:
                                text += "\n\nبرنامه در حال اتصال است؛ کمی بعد /start را دوباره بزنید."
                            await api.call(
                                "sendMessage", chat_id=chat["id"], text=text, **kwargs
                            )
                            save(key, time.time())
                    offset = update["update_id"] + 1
                    save("offset", offset)
                failures = 0
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001 - recover transport failures without leaking token-bearing URLs
                failures += 1
                app["bot_status"] = "reconnecting"
                LOG.warning("Telegram reconnecting (%s)", type(exc).__name__)
                await asyncio.sleep(min(30, 2 ** min(failures, 5)))
