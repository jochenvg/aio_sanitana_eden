"""Configure the shower's WiFi module (USR-WIFI232) to join a home network.

After a power loss the module can come back up on its own access point only.
These helpers talk to it over UDP port 48899, so they must run on a machine that
can reach the module, usually one joined to the shower's own WiFi network
(where the module is at 192.168.1.1).
"""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import AsyncIterator, Awaitable, Callable

from .exceptions import DeviceConnectionError
from .protocols import _QueuedDatagramProtocol

AT_PORT = 48899
DEFAULT_AP_HOST = "192.168.1.1"

# Read-only queries that are useful to diagnose why the module is not on the
# home network. AT+WSKEY is deliberately left out: its answer contains the
# WiFi password.
STATUS_COMMANDS = ("WMODE", "WSSSID", "WSLK", "WANN", "MDCH")

type _Command = Callable[[str], Awaitable[str]]


@contextlib.asynccontextmanager
async def _at_session(host: str, timeout: float) -> AsyncIterator[_Command]:
    """Open an AT command session; yield a function that sends one command."""
    loop = asyncio.get_running_loop()
    disconnect: asyncio.Future[bool] = loop.create_future()
    async with asyncio.TaskGroup() as tg:
        try:
            transport, protocol = await loop.create_datagram_endpoint(
                lambda: _QueuedDatagramProtocol(tg, disconnect),
                remote_addr=(host, AT_PORT),
            )
        except OSError as err:
            raise DeviceConnectionError(f"Cannot open UDP socket to {host}") from err
        try:
            async with asyncio.timeout(timeout):
                await protocol.send_receive(b"HF-A11ASSISTHREAD")
                # Enter command mode; the module does not always answer this.
                with contextlib.suppress(TimeoutError):
                    async with asyncio.timeout(0.1):
                        await protocol.send(b"+ok")
                        await protocol.receive()

                async def command(cmd: str) -> str:
                    data, _ = await protocol.send_receive(f"AT+{cmd}\r".encode())
                    reply = data.decode(errors="replace").strip()
                    if not reply.startswith("+ok"):
                        # Don't echo the command: it may contain the password.
                        name = cmd.split("=", 1)[0]
                        raise DeviceConnectionError(f"AT+{name} failed: {reply}")
                    return reply.removeprefix("+ok").removeprefix("=")

                yield command
        except TimeoutError as err:
            raise DeviceConnectionError(f"No answer from {host}:{AT_PORT}") from err
        finally:
            transport.close()
            with contextlib.suppress(OSError):
                await disconnect


async def _unwrap[T](coro: Awaitable[T]) -> T:
    """Raise DeviceConnectionError instead of an ExceptionGroup."""
    try:
        return await coro
    except* DeviceConnectionError as group:
        raise group.exceptions[0] from None


async def async_get_wifi_status(
    host: str = DEFAULT_AP_HOST, *, timeout: float = 5.0
) -> dict[str, str]:
    """Return the module's raw answers to the read-only STATUS_COMMANDS.

    Example result: ``{"WMODE": "APSTA", "WSSSID": "home", "WSLK": "Disconnected",
    ...}``. Never includes the WiFi password.
    """

    async def run() -> dict[str, str]:
        async with _at_session(host, timeout) as command:
            return {cmd: await command(cmd) for cmd in STATUS_COMMANDS}

    return await _unwrap(run())


async def async_configure_wifi(
    ssid: str,
    password: str,
    host: str = DEFAULT_AP_HOST,
    *,
    mode: str = "APSTA",
    timeout: float = 5.0,
) -> None:
    """Make the module join ``ssid`` (WPA2-PSK/AES) and restart it.

    ``mode`` ``"APSTA"`` keeps the module's own access point available next to
    the home network connection, so it stays reachable for recovery.
    The credentials are only sent to the module; they are never logged.

    Raises:
        ValueError: if a value contains characters the AT protocol can't carry.
        DeviceConnectionError: if the module doesn't answer or rejects a setting.
    """
    for name, value in (("ssid", ssid), ("password", password), ("mode", mode)):
        if not value or any(c in value for c in "\r\n"):
            raise ValueError(f"{name} must be non-empty and on one line")
    if "," in password:
        # The module splits AT+WSKEY on commas.
        raise ValueError("password must not contain a comma")

    async def run() -> None:
        async with _at_session(host, timeout) as command:
            await command(f"WSSSID={ssid}")
            await command(f"WSKEY=WPA2PSK,AES,{password}")
            await command(f"WMODE={mode}")
            # AT+Z restarts the module, which may drop the reply.
            with contextlib.suppress(TimeoutError):
                async with asyncio.timeout(1):
                    await command("Z")

    await _unwrap(run())
