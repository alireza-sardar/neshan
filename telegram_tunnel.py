"""Supervise the selected public HTTPS tunnel and publish its current URL."""

import asyncio
import json
import logging
import os
import re
import signal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG = logging.getLogger("miniapp.tunnel")
PROVIDERS = {"cloudflare-quick", "tailscale-funnel"}
STATUS_MAX_BYTES = 1024 * 1024
FUNNEL_START_TIMEOUT = 90


class TunnelUnavailable(Exception):
    """A safe reason code; never include upstream CLI output or credentials."""


def selected_provider():
    provider = os.environ.get("MINIAPP_TUNNEL_PROVIDER", "cloudflare-quick")
    if provider not in PROVIDERS:
        raise ValueError("MINIAPP_TUNNEL_PROVIDER must be cloudflare-quick or tailscale-funnel")
    return provider


def tailscale_dns_name(data):
    """Use only the local node's tailnet DNS name, not peer or CLI text."""
    try:
        name = data["Self"]["DNSName"]
    except (TypeError, KeyError):
        raise TunnelUnavailable("dns_unavailable") from None
    if not isinstance(name, str):
        raise TunnelUnavailable("dns_unavailable")
    name = name.removesuffix(".").lower()
    if len(name) > 253 or not name.endswith(".ts.net") or not all(
        re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
        for label in name.split(".")
    ):
        raise TunnelUnavailable("dns_unavailable")
    return name


def publish_url(target, url, *, temporary):
    """Keep the existing local JSON contract and atomic temp/replace update."""
    temp = target.with_suffix(".tmp")
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(temp, flags, 0o600)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump({"url": url, "temporary": temporary}, stream)
        os.chmod(temp, 0o600)
        temp.replace(target)
    except BaseException:
        temp.unlink(missing_ok=True)
        raise


async def stop_child(process):
    if process.returncode is not None:
        return
    try:
        process.terminate()
    except ProcessLookupError:
        pass
    try:
        await asyncio.wait_for(process.wait(), 10)
    except asyncio.TimeoutError:
        process.kill()
        await process.wait()


async def node_dns_name(binary):
    """Read bounded status output without retaining or logging peer details."""
    try:
        process = await asyncio.create_subprocess_exec(
            binary, "status", "--json", stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
        )
    except OSError:
        raise TunnelUnavailable("status_unavailable") from None
    chunks = []
    length = 0
    deadline = asyncio.get_running_loop().time() + 10
    try:
        while True:
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                raise TunnelUnavailable("status_unavailable")
            try:
                chunk = await asyncio.wait_for(process.stdout.read(65536), remaining)
            except asyncio.TimeoutError:
                raise TunnelUnavailable("status_unavailable") from None
            if not chunk:
                break
            length += len(chunk)
            if length > STATUS_MAX_BYTES:
                raise TunnelUnavailable("status_unavailable")
            chunks.append(chunk)
        try:
            await asyncio.wait_for(process.wait(), max(0.1, deadline - asyncio.get_running_loop().time()))
        except asyncio.TimeoutError:
            raise TunnelUnavailable("status_unavailable") from None
        if process.returncode != 0:
            raise TunnelUnavailable("status_unavailable")
        try:
            return tailscale_dns_name(json.loads(b"".join(chunks)))
        except (ValueError, UnicodeError):
            raise TunnelUnavailable("dns_unavailable") from None
    finally:
        await stop_child(process)


def funnel_error(line):
    lower = line.lower()
    if ("funnel is not enabled" in lower or "funnel not enabled" in lower
            or "enable funnel" in lower or "login.tailscale.com/admin" in lower):
        return "funnel_not_enabled"
    if any(token in lower for token in (
        "access denied", "permission denied", "not permitted", "not authorized", "not allowed"
    )):
        return "funnel_access_denied"
    return None


def advertised_node_url(line, expected_url):
    return any(
        match.rstrip("/.,") == expected_url
        for match in re.findall(r"https://[^\s|]+", line)
    )


async def run_tailscale_once(target, binary, port):
    dns = await node_dns_name(binary)
    url = "https://" + dns
    try:
        process = await asyncio.create_subprocess_exec(
            binary, "funnel", str(port), stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
        )
    except OSError:
        raise TunnelUnavailable("funnel_unavailable") from None
    advertised = ready = False
    deadline = asyncio.get_running_loop().time() + FUNNEL_START_TIMEOUT
    try:
        while True:
            try:
                if ready:
                    raw = await process.stdout.readline()
                else:
                    remaining = deadline - asyncio.get_running_loop().time()
                    if remaining <= 0:
                        raise TunnelUnavailable("startup_timeout")
                    raw = await asyncio.wait_for(process.stdout.readline(), remaining)
            except asyncio.TimeoutError:
                raise TunnelUnavailable("startup_timeout") from None
            except ValueError:
                raise TunnelUnavailable("funnel_unavailable") from None
            if not raw:
                break
            line = raw.decode(errors="replace").strip()
            error = funnel_error(line)
            if error:
                raise TunnelUnavailable(error)
            if "Available on the internet" in line:
                advertised = True
            if not ready and advertised and advertised_node_url(line, url):
                publish_url(target, url, temporary=False)
                LOG.info("Tailscale Funnel serving %s", url)
                ready = True
        await process.wait()
        if not ready:
            raise TunnelUnavailable("funnel_not_serving")
        LOG.warning("Tailscale Funnel exited; retrying")
        return True
    finally:
        await stop_child(process)
        target.unlink(missing_ok=True)


async def run_cloudflare_once(target, binary, port):
    process = await asyncio.create_subprocess_exec(
        binary, "tunnel", "--no-autoupdate", "--protocol", "http2", "--url",
        f"http://127.0.0.1:{port}", stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    try:
        async for raw in process.stdout:
            line = raw.decode(errors="replace")
            match = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line)
            if match:
                publish_url(target, match.group(), temporary=True)
                LOG.info("Public app URL: %s", match.group())
            elif "Registered tunnel connection" in line:
                LOG.info("HTTPS tunnel connected")
            elif "ERR" in line:
                LOG.warning("Tunnel connection retry")
        await process.wait()
    finally:
        await stop_child(process)
        target.unlink(missing_ok=True)


WARNINGS = {
    "dns_unavailable": "Tailscale node DNS name is unavailable; retrying",
    "status_unavailable": "Tailscale status is unavailable; retrying",
    "funnel_unavailable": "Tailscale Funnel could not start; retrying",
    "funnel_not_enabled": "Tailscale Funnel is not enabled; enable HTTPS/Funnel in tailnet admin, then retrying",
    "funnel_access_denied": "Tailscale Funnel access denied; grant this node/operator permission, then retrying",
    "startup_timeout": "Tailscale Funnel did not report serving before the startup timeout; retrying",
    "funnel_not_serving": "Tailscale Funnel exited without a serving URL; retrying",
}


async def run():
    directory = Path(os.environ.get("MINIAPP_STATE_DIR", ROOT / "var/telegram"))
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    target = directory / "public-url.json"
    provider = selected_provider()
    binary = (os.environ.get("TAILSCALE_BIN", "tailscale") if provider == "tailscale-funnel"
              else os.environ.get("CLOUDFLARED_BIN", str(Path.home() / ".local/bin/cloudflared")))
    port = int(os.environ.get("MINIAPP_PORT", "8787"))
    if not 1 <= port <= 65535:
        raise ValueError("MINIAPP_PORT must be between 1 and 65535")
    if provider == "tailscale-funnel":
        target.unlink(missing_ok=True)
    delay = 5
    try:
        while True:
            ready = False
            try:
                if provider == "tailscale-funnel":
                    ready = await run_tailscale_once(target, binary, port)
                else:
                    await run_cloudflare_once(target, binary, port)
            except TunnelUnavailable as exc:
                LOG.warning(WARNINGS.get(str(exc), "Tailscale Funnel unavailable; retrying"))
            except OSError:
                LOG.warning("HTTPS tunnel process unavailable; retrying")
            finally:
                target.unlink(missing_ok=True)
            await asyncio.sleep(delay)
            if provider == "tailscale-funnel":
                delay = 5 if ready else min(delay * 2, 60)
    finally:
        target.unlink(missing_ok=True)


async def main():
    task = asyncio.create_task(run())
    loop = asyncio.get_running_loop()
    for signum in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(signum, task.cancel)
        except NotImplementedError:
            pass
    try:
        await task
    except asyncio.CancelledError:
        pass
    finally:
        for signum in (signal.SIGTERM, signal.SIGINT):
            loop.remove_signal_handler(signum)


if __name__ == "__main__":
    os.umask(0o077)
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
