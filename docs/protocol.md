# Sanitana Eden protocol

This describes what `aio_sanitana_eden` sends and expects. It was worked out by
observing the device, not from a manufacturer specification, so treat anything
marked *unknown* as unknown.

## Hardware

The shower's controller is connected to a USR-WIFI232 serial-to-WiFi module
(one unit reports itself as `USR-WIFI232-G2`). The module exposes two services:

| Port | Transport | Purpose |
| -- | -- | -- |
| 48899 | UDP | Module configuration ("AT" commands). Used once to discover the TCP port and MAC addresses. |
| 2000 (typical) | TCP | Transparent bridge to the shower's controller. All control and state traffic. |

## Discovery (UDP 48899)

`async_get_info()` sends these datagrams in order. Replies are ASCII terminated
by `\r\n`; replies to `AT` commands start with `+ok=` (success) or `+ERR=`.

| Send | Reply example | Used for |
| -- | -- | -- |
| `HF-A11ASSISTHREAD` | `192.168.1.5,ACCF23AABBCC,USR-WIFI232-G2` | MAC in use, module model |
| `+ok` | *(none expected)* | Enters AT command mode |
| `AT+NETP\r` | `+ok=TCP,Server,2000,192.168.1.5` | Protocol, mode and **TCP port** |
| `AT+WAMAC\r` | `+ok=AC:CF:23:AA:BB:CC` | Access-point MAC (used as the unique ID) |
| `AT+WSMAC\r` | `+ok=AC:CF:23:AA:BB:CD` | Station MAC |

The whole exchange times out after 3 seconds.

## Joining the home network

Out of the box, and after some power losses, the module runs only its own
access point. On that network the module is at `192.168.1.1` and still serves
port 2000, but Home Assistant on the home network can't reach it. Joining it to
the home WiFi takes these commands, after the `HF-A11ASSISTHREAD` / `+ok`
handshake above:

| Send | Effect |
| -- | -- |
| `AT+WSSSID=<SSID>\r` | Home network name |
| `AT+WSKEY=WPA2PSK,AES,<PASSWORD>\r` | Home network security and password |
| `AT+WMODE=APSTA\r` | Join the home network *and* keep the module's own AP |
| `AT+Z\r` | Restart the module (it may not answer) |

`async_configure_wifi()` sends exactly this; `async_get_wifi_status()` reads
`WMODE`, `WSSSID`, `WSLK` (link status), `WANN` (IP settings) and `MDCH`
without touching anything (it never reads `WSKEY`, which returns the password).
`examples/configure_wifi.py` wraps both for the command line.

### Why the setting may not survive a power loss

*Not yet confirmed.* Two candidates, from the module's AT command set:

- **Automatic fallback (`AT+MDCH`).** If the module can't join the home network
  within some time it may switch back to AP-only mode. After a power cut the
  router may boot more slowly than the shower.
- **Factory reset at power-up.** The shower's controller may reset the module.
  `AT+CFGTF` copies the current settings into the factory defaults so they
  survive that; it overwrites the factory defaults, so only use it once this is
  confirmed.

To tell them apart, run `configure_wifi.py status` the next time the shower is
on its own AP, before rejoining it: if `WSSSID` still shows the home network and
`WMODE` is `APSTA`, the settings survived and fallback is the likely cause; if
they are empty or `AP`, the module was reset. `AT+H` lists the exact commands
the module supports.

## Frames (TCP)

Both directions use newline-terminated ASCII frames:

```
@ <MAC> <MAC0> <cmd> [<arg> <arg> ...] *&\n
```

- `@`: frame start.
- `<MAC>`: 17 characters, always `11:22:33:44:55:66`. A placeholder: the
  controller accepts it and does not appear to check it.
- `<MAC0>`: 17 characters, always `00:00:00:00:00:00`.
- `<cmd>`: one byte at offset 35.
- Arguments: decimal integers separated by single spaces, preceded by one space
  when present.
- `*&\n`: frame end.

Example, turning the light red at full brightness:

```
@11:22:33:44:55:6600:00:00:00:00:00m 255 0 0*&\n
```

Frames that don't start with `@` and end with `*&\n` are ignored, as are frames
whose arguments aren't integers.

## Commands (client to shower)

| Cmd | Arguments | Meaning |
| -- | -- | -- |
| `o` | none | Request state. Sent every 2 seconds by default. |
| `j` | `on frequency volume` | Radio. `on` is 0/1, `frequency` is in hundredths of a MHz (8750-10800), `volume` is 0-63. All three are always sent, so changing one resends the others from the last known state. |
| `r` | `on` | Bluetooth audio, 0/1. |
| `m` | `red green blue` | Light, each 0-255. `0 0 0` is off. There is no separate brightness: the library scales the colour. |
| `n` | `temperature duration` | Steam. Starts a program at `temperature` °C (35-50) for `duration` minutes (10-30). `0 0` stops it. |

## State (shower to client)

The controller answers with a frame carrying 12 integer arguments. The library
accepts any command byte for this, since only the argument count identifies a
state frame.

| # | Field | Meaning |
| -- | -- | -- |
| 1 | `radio_on` | 0/1 |
| 2 | `radio_frequency` | Hundredths of a MHz |
| 3 | `radio_volume` | 0-63 |
| 4 | `bluetooth_on` | 0/1 |
| 5-7 | `light_red`, `light_green`, `light_blue` | 0-255 each |
| 8 | `steam_temperature` | Current steam temperature, °C; 0 when off |
| 9 | `steam_remaining` | Counts down from 1024 to 0 over the program |
| 10-12 | `reserved1-3` | *Unknown*; always 0 so far |

The steam generator counts as on when either field 8 or field 9 is non-zero.

Frames with command `A` carry `#`-separated text instead of integers. Their
meaning is *unknown*; the library ignores them.

## Connection handling

- The client keeps one TCP connection open and polls with `o`.
- If no frame arrives for `max(10, 5 × poll interval)` seconds (10 s by
  default), or the shower closes the connection, the client disconnects, marks
  itself unavailable and retries every 30 seconds.
- Target temperature and duration are not stored on the shower; the client
  keeps them in memory (defaults 35 °C, 10 minutes) and sends them with `n`.
