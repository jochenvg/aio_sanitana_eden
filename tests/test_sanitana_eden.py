"""Tests for the Sanitana Eden client."""

import asyncio

import pytest

from aio_sanitana_eden import DeviceConnectionError, SanitanaEden, SanitanaEdenState

STATE = (1, 8750, 10, 1, 255, 128, 64, 35, 1024, 0, 0, 0)


@pytest.fixture
def eden() -> SanitanaEden:
    return SanitanaEden("127.0.0.1", 1234, reconnect_interval=0.05, poll_interval=0)


def frame(eden: SanitanaEden, cmd: bytes = b"o", *args: int) -> bytes:
    return eden._encode(cmd, *args)


def test_decode_roundtrip(eden):
    assert eden._decode(frame(eden, b"j", *STATE)) == (b"j", STATE)


@pytest.mark.parametrize("data", [b"", b"invalid", b"@short*&\n"])
def test_decode_invalid(eden, data):
    assert eden._decode(data)[0] in (None, b"")


def test_decode_non_numeric_payload_is_ignored(eden):
    data = frame(eden, b"o")[:-3] + b" 1 x 3*&\n"
    assert eden._decode(data) == (None, ())


def test_decode_cmd_a_returns_strings(eden):
    data = frame(eden, b"A")[:-3] + b"1#2#3#*&\n"
    assert eden._decode(data) == (b"A", ("1", "2", "3"))


def test_listener_notified_once_and_isolated(eden):
    calls = []

    def bad():
        raise RuntimeError

    eden.add_listener(bad)
    remove = eden.add_listener(lambda: calls.append(1))
    eden._setattr_if_changed("_available", True)
    eden._update_listeners()
    eden._update_listeners()
    assert calls == [1]
    remove()
    eden._setattr_if_changed("_available", False)
    eden._update_listeners()
    assert calls == [1]


async def test_write_when_disconnected_raises(eden):
    with pytest.raises(DeviceConnectionError):
        await eden.radio.async_turn_on()


async def test_radio_frequency_is_rounded_not_truncated(eden):
    sent = []

    async def fake_write(cmd, *args):
        sent.append((cmd, args))

    eden._write = fake_write
    eden._state = SanitanaEdenState(radio_on=1, radio_volume=5)
    await eden.radio.async_set_frequency(98.1)  # 98.1 * 100 == 9809.999...
    assert sent[-1] == (b"j", (1, 9810, 5))


def test_light_rgb_and_brightness(eden):
    eden._state = SanitanaEdenState(light_red=128, light_green=64, light_blue=32)
    assert eden.light.brightness == 128
    assert eden.light.rgb_color == (255, 127, 63)
    eden._state = SanitanaEdenState()
    assert not eden.light.is_on
    assert eden.light.rgb_color == (255, 255, 255)


def test_steam_remaining_fraction(eden):
    eden._state = SanitanaEdenState(steam_temperature=40, steam_remaining=512)
    assert eden.steam.is_on
    assert eden.steam.remaining == 0.5


class FakeDevice:
    """TCP server that pushes frames and can close or go silent."""

    def __init__(self, eden: SanitanaEden, script):
        self.eden = eden
        self.script = script
        self.connections = 0

    async def handle(self, reader, writer):
        self.connections += 1
        await self.script(self, writer)
        writer.close()

    async def __aenter__(self):
        self.server = await asyncio.start_server(self.handle, "127.0.0.1", 0)
        return self.server.sockets[0].getsockname()[1]

    async def __aexit__(self, *exc):
        self.server.close()
        await self.server.wait_closed()


async def wait_for(predicate, timeout=3.0):
    async with asyncio.timeout(timeout):
        while not predicate():
            await asyncio.sleep(0.01)


async def test_receives_state_then_reconnects_after_eof(eden):
    async def script(dev, writer):
        writer.write(frame(dev.eden, b"o", *STATE))
        await writer.drain()
        await asyncio.sleep(0.1)  # then close -> EOF at the client

    async with FakeDevice(eden, script) as port:
        eden._port = port
        await eden.async_setup()
        try:
            await wait_for(lambda: eden.available)
            assert eden.state == SanitanaEdenState(*STATE)
            await wait_for(lambda: not eden.available)  # EOF detected
            await wait_for(lambda: eden.available)  # reconnected
        finally:
            await eden.async_shutdown()


async def test_event_loop_stays_responsive_on_eof(eden):
    """Regression: EOF used to spin forever without yielding."""

    async def script(dev, writer):
        return  # close immediately

    async with FakeDevice(eden, script) as port:
        eden._port = port
        await eden.async_setup()
        try:
            ticks = 0
            for _ in range(10):
                await asyncio.sleep(0.01)
                ticks += 1
            assert ticks == 10
        finally:
            await eden.async_shutdown()


async def test_silent_device_times_out_and_reconnects():
    eden = SanitanaEden(
        "127.0.0.1", 0, reconnect_interval=0.05, poll_interval=0, read_timeout=0.1
    )

    async def script(dev, writer):
        await asyncio.sleep(2)

    dev = FakeDevice(eden, script)
    async with dev as port:
        eden._port = port
        await eden.async_setup()
        try:
            await wait_for(lambda: dev.connections >= 2)
        finally:
            await eden.async_shutdown()


async def test_shutdown_is_idempotent(eden):
    await eden.async_shutdown()
    await eden.async_setup()
    await eden.async_shutdown()
    await eden.async_shutdown()
    assert eden._task is None
