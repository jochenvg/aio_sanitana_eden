# aio_sanitana_eden

Async Python library to control a Sanitana Eden steam shower. It is the
backend of the [Home Assistant integration](https://github.com/jochenvg/ha-custom-sanitana-eden).

## Usage

```python
import asyncio
from aio_sanitana_eden import SanitanaEden, async_get_info

async def main() -> None:
    info = await async_get_info("192.168.1.50")   # UDP discovery on port 48899
    eden = SanitanaEden("192.168.1.50", info.port)  # TCP, push-style updates
    eden.add_listener(lambda: print(eden.available, eden.state))
    await eden.async_setup()                        # starts the background task
    await eden.light.async_turn_on(rgb_color=(255, 0, 0), brightness=128)
    await asyncio.sleep(10)
    await eden.async_shutdown()

asyncio.run(main())
```

Commands raise `DeviceConnectionError` while the device is unreachable. The
client reconnects automatically and marks itself unavailable meanwhile.

## Protocol notes

The shower contains a USR-WIFI232 serial bridge. State is read by polling a
newline-terminated ASCII frame (`@<MAC><MAC0><cmd> args*&\n`) over TCP. The MAC
fields are fixed placeholders that the device accepts.

## Development

```
pip install -e '.[dev]'
ruff check . && mypy && pytest
```
