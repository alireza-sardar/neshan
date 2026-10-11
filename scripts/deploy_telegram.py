"""Install user services for this checkout; never puts bot credentials in units."""

import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", action="store_true")
    parser.add_argument(
        "--with-browser",
        action="store_true",
        help="Manage the authorized Chrome CDP profile on port 9339",
    )
    args = parser.parse_args()
    directory = Path.home() / ".config/systemd/user"
    directory.mkdir(parents=True, exist_ok=True)
    env = Path.home() / ".config/neshan-telegram/bot.env"
    if not env.exists():
        raise SystemExit(
            "Create the private bot.env using docs/TELEGRAM_MINIAPP.md first"
        )
    for name, module in (
        ("neshan-telegram", "telegram_app.py"),
        ("neshan-telegram-tunnel", "telegram_tunnel.py"),
    ):
        contents = f"""[Unit]
Description=Naghsheh Google Maps {"Mini App" if module == "telegram_app.py" else "temporary HTTPS tunnel"}
After=network-online.target

[Service]
Type=simple
WorkingDirectory={ROOT}
EnvironmentFile={env}
ExecStart={ROOT}/.venv/bin/python {ROOT}/{module}
Restart=on-failure
RestartSec=5
TimeoutStopSec=30
UMask=0077
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=default.target
"""
        (directory / (name + ".service")).write_text(contents)
    subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
    if args.with_browser:
        profile = Path.home() / ".local/state/coinglass-legend/cdp-profile"
        (directory / "neshan-telegram-chrome.service").write_text(f"""[Unit]
Description=Operator Chrome for Naghsheh Google Maps
After=graphical-session.target

[Service]
Type=simple
Environment=DISPLAY=:0
Environment=WAYLAND_DISPLAY=wayland-0
ExecStart=/usr/bin/google-chrome --user-data-dir={profile} --remote-debugging-address=127.0.0.1 --remote-debugging-port=9339 --new-window https://www.google.com/maps
Restart=on-failure
RestartSec=10
TimeoutStopSec=30

[Install]
WantedBy=default.target
""")
        subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
        if args.start:
            subprocess.run(
                [
                    "systemctl",
                    "--user",
                    "enable",
                    "--now",
                    "neshan-telegram-chrome.service",
                ],
                check=True,
            )
    if args.start:
        subprocess.run(
            [
                "systemctl",
                "--user",
                "enable",
                "--now",
                "neshan-telegram.service",
                "neshan-telegram-tunnel.service",
            ],
            check=True,
        )
    print(
        "User services installed; bot credentials remain in the private environment file"
    )


if __name__ == "__main__":
    main()
