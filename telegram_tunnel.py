"""Supervise a temporary HTTPS tunnel and publish its current URL locally."""

import asyncio
import json
import logging
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG = logging.getLogger("miniapp.tunnel")


async def run():
    directory = Path(os.environ.get("MINIAPP_STATE_DIR", ROOT / "var/telegram"))
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    target = directory / "public-url.json"
    binary = os.environ.get(
        "CLOUDFLARED_BIN", str(Path.home() / ".local/bin/cloudflared")
    )
    port = int(os.environ.get("MINIAPP_PORT", "8787"))
    while True:
        process = await asyncio.create_subprocess_exec(
            binary,
            "tunnel",
            "--no-autoupdate",
            "--protocol",
            "http2",
            "--url",
            f"http://127.0.0.1:{port}",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        try:
            async for raw in process.stdout:
                line = raw.decode(errors="replace")
                match = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line)
                if match:
                    temp = target.with_suffix(".tmp")
                    temp.write_text(
                        json.dumps({"url": match.group(), "temporary": True})
                    )
                    os.chmod(temp, 0o600)
                    temp.replace(target)
                    LOG.info("Public app URL: %s", match.group())
                elif "Registered tunnel connection" in line:
                    LOG.info("HTTPS tunnel connected")
                elif "ERR" in line:
                    LOG.warning("Tunnel connection retry")
            await process.wait()
        finally:
            if process.returncode is None:
                process.terminate()
                try:
                    await asyncio.wait_for(process.wait(), 10)
                except asyncio.TimeoutError:
                    process.kill()
                    await process.wait()
        target.unlink(missing_ok=True)
        await asyncio.sleep(5)


if __name__ == "__main__":
    os.umask(0o077)
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run())
