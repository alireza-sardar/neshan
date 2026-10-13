"""The tunnel supervisor is tested without opening public tunnels or reading secrets."""

import asyncio
import json
import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import telegram_tunnel as tunnel
from telegram_bot import public_url


class FakeOutput:
    def __init__(self, lines):
        self.lines = iter([line.encode() for line in lines])

    async def readline(self):
        return next(self.lines, b"")

    def __aiter__(self):
        return self

    async def __anext__(self):
        line = await self.readline()
        if not line:
            raise StopAsyncIteration
        return line


class FakeProcess:
    def __init__(self, lines, *, returncode=0):
        self.stdout = FakeOutput(lines)
        self.returncode = returncode
        self.terminated = False

    async def wait(self):
        return self.returncode

    def terminate(self):
        self.terminated = True
        self.returncode = -15

    def kill(self):
        self.returncode = -9


class TunnelUnitTests(unittest.TestCase):
    def test_provider_selection_defaults_to_cloudflare(self):
        with patch.dict(os.environ, {"MINIAPP_TUNNEL_PROVIDER": ""}):
            with self.assertRaises(ValueError):
                tunnel.selected_provider()
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(tunnel.selected_provider(), "cloudflare-quick")
        with patch.dict(os.environ, {"MINIAPP_TUNNEL_PROVIDER": "tailscale-funnel"}):
            self.assertEqual(tunnel.selected_provider(), "tailscale-funnel")
        with patch.dict(os.environ, {"MINIAPP_TUNNEL_PROVIDER": "other"}):
            with self.assertRaises(ValueError):
                tunnel.selected_provider()

    def test_dns_name_is_self_only_and_validated(self):
        self.assertEqual(
            tunnel.tailscale_dns_name({"Self": {"DNSName": "sapo-nuc14rvk-b.tailc5f111.ts.net."}}),
            "sapo-nuc14rvk-b.tailc5f111.ts.net",
        )
        for value in ("example.com", "-bad.tail.ts.net.", "bad..tail.ts.net.", "tail.ts.net..", None):
            with self.subTest(value=value), self.assertRaises(tunnel.TunnelUnavailable):
                tunnel.tailscale_dns_name({"Self": {"DNSName": value}})
        with self.assertRaises(tunnel.TunnelUnavailable):
            tunnel.tailscale_dns_name({"Peer": {"DNSName": "peer.tail.ts.net."}})

    def test_atomic_publication_is_private_and_provider_neutral(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            target = directory / "public-url.json"
            url = "https://node.tail.ts.net"
            tunnel.publish_url(target, url, temporary=False)
            self.assertEqual(json.loads(target.read_text()), {"url": url, "temporary": False})
            self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)
            self.assertEqual(public_url(directory), url)
            self.assertFalse(target.with_suffix(".tmp").exists())

    def test_funnel_error_is_classified_without_exposing_enable_url(self):
        self.assertEqual(tunnel.funnel_error("Funnel is not enabled: https://login.tailscale.com/admin/x"),
                         "funnel_not_enabled")
        self.assertEqual(tunnel.funnel_error("Access denied for operator"), "funnel_access_denied")
        self.assertIsNone(tunnel.funnel_error("Available on the internet:"))


class TunnelAsyncTests(unittest.IsolatedAsyncioTestCase):
    async def test_tailscale_foreground_publishes_only_expected_advertised_url(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "public-url.json"
            output = FakeProcess([
                "Available on the internet:\n",
                "https://node.tail.ts.net\n",
                "|-- / proxy http://127.0.0.1:8787\n",
            ])
            commands = []
            writes = []
            original_publish = tunnel.publish_url

            async def create(*args, **kwargs):
                commands.append((args, kwargs))
                return output

            def publish(*args, **kwargs):
                original_publish(*args, **kwargs)
                writes.append(json.loads(target.read_text()))

            with patch.object(tunnel, "node_dns_name", return_value="node.tail.ts.net"), \
                 patch.object(tunnel.asyncio, "create_subprocess_exec", create), \
                 patch.object(tunnel, "publish_url", publish):
                self.assertTrue(await tunnel.run_tailscale_once(target, "/usr/bin/tailscale", 8787))
            self.assertEqual(commands[0][0], ("/usr/bin/tailscale", "funnel", "8787"))
            self.assertNotIn("--bg", commands[0][0])
            self.assertEqual(writes, [{"url": "https://node.tail.ts.net", "temporary": False}])
            self.assertFalse(target.exists())

    async def test_tailscale_never_publishes_url_without_serving_banner(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "public-url.json"
            async def create(*_args, **_kwargs):
                return FakeProcess(["https://node.tail.ts.net\n"])
            with patch.object(tunnel, "node_dns_name", return_value="node.tail.ts.net"), \
                 patch.object(tunnel.asyncio, "create_subprocess_exec", create):
                with self.assertRaisesRegex(tunnel.TunnelUnavailable, "funnel_not_serving"):
                    await tunnel.run_tailscale_once(target, "tailscale", 8787)
            self.assertFalse(target.exists())

    async def test_disabled_funnel_warns_retries_and_does_not_fallback(self):
        with tempfile.TemporaryDirectory() as temporary:
            calls = []
            delays = []
            async def denied(*_args):
                calls.append("tailscale")
                raise tunnel.TunnelUnavailable("funnel_not_enabled")
            async def no_cloudflare(*_args):
                calls.append("cloudflare")
            async def stop_after_sleep(delay):
                delays.append(delay)
                if len(delays) == 2:
                    raise asyncio.CancelledError
            with patch.dict(os.environ, {"MINIAPP_TUNNEL_PROVIDER": "tailscale-funnel",
                                      "MINIAPP_STATE_DIR": temporary, "TAILSCALE_BIN": "tailscale"}), \
                 patch.object(tunnel, "run_tailscale_once", denied), \
                 patch.object(tunnel, "run_cloudflare_once", no_cloudflare), \
                 patch.object(tunnel.asyncio, "sleep", stop_after_sleep), \
                 self.assertLogs("miniapp.tunnel", level="WARNING") as logs:
                with self.assertRaises(asyncio.CancelledError):
                    await tunnel.run()
            self.assertEqual(calls, ["tailscale", "tailscale"])
            self.assertEqual(delays, [5, 10])
            self.assertIn("Funnel is not enabled", logs.output[0])
            self.assertNotIn("login.tailscale.com", logs.output[0])

    async def test_cancelled_funnel_terminates_child_and_unpublishes(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "public-url.json"
            published = asyncio.Event()
            process = FakeProcess([], returncode=None)
            lines = iter([b"Available on the internet:\n", b"https://node.tail.ts.net\n"])
            async def readline():
                line = next(lines, None)
                if line is not None:
                    return line
                await asyncio.Event().wait()
            process.stdout.readline = readline
            async def create(*_args, **_kwargs):
                return process
            original_publish = tunnel.publish_url
            def publish(*args, **kwargs):
                original_publish(*args, **kwargs)
                published.set()
            with patch.object(tunnel, "node_dns_name", return_value="node.tail.ts.net"), \
                 patch.object(tunnel.asyncio, "create_subprocess_exec", create), \
                 patch.object(tunnel, "publish_url", publish):
                task = asyncio.create_task(tunnel.run_tailscale_once(target, "tailscale", 8787))
                await asyncio.wait_for(published.wait(), 1)
                self.assertTrue(target.exists())
                task.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await task
            self.assertTrue(process.terminated)
            self.assertFalse(target.exists())

    async def test_cloudflare_command_and_temporary_record_unchanged(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "public-url.json"
            output = FakeProcess(["https://some-name.trycloudflare.com\n", "Registered tunnel connection\n"])
            commands = []
            writes = []
            original_publish = tunnel.publish_url
            async def create(*args, **kwargs):
                commands.append(args)
                return output
            def publish(*args, **kwargs):
                original_publish(*args, **kwargs)
                writes.append(json.loads(target.read_text()))
            with patch.object(tunnel.asyncio, "create_subprocess_exec", create), \
                 patch.object(tunnel, "publish_url", publish):
                await tunnel.run_cloudflare_once(target, "/bin/cloudflared", 8787)
            self.assertEqual(commands[0], ("/bin/cloudflared", "tunnel", "--no-autoupdate",
                                            "--protocol", "http2", "--url", "http://127.0.0.1:8787"))
            self.assertEqual(writes, [{"url": "https://some-name.trycloudflare.com", "temporary": True}])
            self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
