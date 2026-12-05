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

## API

| Object | What it does |
| -- | -- |
| `async_get_info(host)` | Queries the WiFi module over UDP and returns a `SanitanaEdenInfo` (TCP `port`, `mac_ap`, `mac_sta`, `model`, ...). |
| `SanitanaEden(host, port, reconnect_interval=30, poll_interval=2, read_timeout=None)` | Client for one shower. |
| `await eden.async_setup()` / `await eden.async_shutdown()` | Start and stop the background connection task. |
| `eden.add_listener(callback)` | Calls `callback()` whenever the state or availability changes. Returns a function that removes the listener. |
| `eden.available` | `True` while connected and receiving state. |
| `eden.state` | Last `SanitanaEdenState` (a named tuple of the 12 raw fields). |
| `eden.radio` | `is_on`, `frequency` (MHz), `volume`; `async_turn_on/off()`, `async_set_frequency()`, `async_set_volume()`. |
| `eden.bluetooth` | `is_on`; `async_turn_on/off()`. |
| `eden.light` | `is_on`, `brightness` (0-255), `rgb_color`; `async_turn_on(rgb_color=..., brightness=...)`, `async_turn_off()`. |
| `eden.steam` | `is_on`, `current_temperature`, `remaining` (fraction 0-1), `temperature` and `duration` (settings for the next program); `async_set_temperature()`, `async_set_duration()`, `async_turn_on()`, `async_turn_off()`. |

### Errors

- `DeviceConnectionError` is raised by `async_get_info()` when the module can't be
  reached or answers incompletely, and by every command while the shower is not
  connected or a send fails.
- The background task never raises: it logs, marks the client unavailable and
  reconnects.

### Behaviour to know about

- Commands return once sent. The new state arrives through the next state frame
  (within the poll interval), so read it from a listener.
- `steam.temperature` and `steam.duration` live only in this object. They reset to
  35 °C and 10 minutes when it is recreated, and only take effect when the steam
  program is next started.

## Rejoining the home WiFi

After a power loss the shower may come back on its own WiFi only. From a machine
joined to that network:

```
python examples/configure_wifi.py status --scan                # read-only; run this first
python examples/configure_wifi.py join --credentials wifi.txt  # SSID and password on two lines
```

or call `async_configure_wifi(ssid, password)` directly. Keep the credentials
file out of version control. To read the `status` output, see
[Diagnosing a failed rejoin](docs/protocol.md#diagnosing-a-failed-rejoin-after-a-power-loss).

## Protocol

See [docs/protocol.md](docs/protocol.md) for the frame format, commands, state
fields and discovery exchange.

## Development

```
pip install -e '.[dev]'
ruff check . && mypy && pytest
```
