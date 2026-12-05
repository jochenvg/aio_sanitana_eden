"""Print state changes of a Sanitana Eden. Usage: python poll_status.py HOST [PORT]."""

import asyncio
import contextlib
import logging
import sys

from aio_sanitana_eden import SanitanaEden


async def main(host: str, port: int) -> None:
    """Connect and log every state change until interrupted."""
    eden = SanitanaEden(host, port, reconnect_interval=5, poll_interval=1)
    eden.add_listener(
        lambda: logging.info("available=%s state=%s", eden.available, eden.state)
    )
    await eden.async_setup()
    try:
        await asyncio.Event().wait()
    finally:
        await eden.async_shutdown()


if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2000))
