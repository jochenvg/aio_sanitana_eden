"""Rejoin a Sanitana Eden to the home WiFi after it fell back to its own AP.

Run this from a machine joined to the shower's own WiFi network.

    python configure_wifi.py status [--scan]
    python configure_wifi.py join --credentials wifi.txt

The credentials file has the SSID on the first line and the password on the
second. Without --credentials, SANITANA_WIFI_SSID / SANITANA_WIFI_PASSWORD are
used, and the password is prompted for if neither is set. The password is
never printed.
"""

import argparse
import asyncio
import getpass
import os
import sys
from pathlib import Path

from aio_sanitana_eden import (
    DeviceConnectionError,
    async_configure_wifi,
    async_get_wifi_status,
)
from aio_sanitana_eden.wifi import DEFAULT_AP_HOST


def credentials(path: Path | None) -> tuple[str, str]:
    """Return (ssid, password) from a file, the environment or a prompt."""
    if path is not None:
        lines = path.read_text().splitlines()
        if len(lines) < 2:
            sys.exit(f"{path}: expected the SSID and the password on two lines")
        return lines[0], lines[1]
    ssid = os.environ.get("SANITANA_WIFI_SSID") or input("SSID: ")
    password = os.environ.get("SANITANA_WIFI_PASSWORD") or getpass.getpass()
    return ssid, password


async def main() -> None:
    """Parse arguments and run the chosen command."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["status", "join"])
    parser.add_argument("--host", default=DEFAULT_AP_HOST)
    parser.add_argument("--credentials", type=Path)
    parser.add_argument(
        "--scan", action="store_true", help="status: also list visible networks"
    )
    args = parser.parse_args()
    try:
        if args.command == "status":
            status = await async_get_wifi_status(args.host, scan=args.scan)
            for key, value in status.items():
                lines = value.splitlines() or [""]
                print(f"{key:7} {lines[0]}")
                for line in lines[1:]:
                    print(f"{'':7} {line}")
        else:
            ssid, password = credentials(args.credentials)
            await async_configure_wifi(ssid, password, args.host)
            print(f"Sent settings for {ssid!r}; the module is restarting.")
    except (DeviceConnectionError, ValueError) as err:
        sys.exit(f"Error: {err}")


if __name__ == "__main__":
    asyncio.run(main())
