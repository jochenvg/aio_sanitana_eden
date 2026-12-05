"""Tests for the WiFi configuration helpers against a fake module."""

import asyncio

import pytest

from aio_sanitana_eden import (
    DeviceConnectionError,
    async_configure_wifi,
    async_get_wifi_status,
)

STATUS = {
    b"AT+WMODE\r": b"+ok=AP\r\n\r\n",
    b"AT+WSSSID\r": b"+ok=\r\n\r\n",
    b"AT+WSLK\r": b"+ok=Disconnected\r\n\r\n",
    b"AT+WANN\r": b"+ok=DHCP,0.0.0.0,0.0.0.0,0.0.0.0\r\n\r\n",
    b"AT+MDCH\r": b"+ok=off\r\n\r\n",
}


class FakeModule(asyncio.DatagramProtocol):
    """Answers like a USR-WIFI232 and records what it received."""

    def __init__(self, reject: bytes | None = None, answer_z: bool = False):
        self.received: list[bytes] = []
        self.reject = reject
        self.answer_z = answer_z

    def connection_made(self, transport):
        self.transport = transport

    def datagram_received(self, data, addr):
        self.received.append(data)
        if data == b"HF-A11ASSISTHREAD":
            reply = b"192.168.1.1,ACCF23AABBCC,USR-WIFI232-G2"
        elif data == b"+ok":
            return
        elif self.reject and data.startswith(self.reject):
            reply = b"+ERR=-4\r\n\r\n"
        elif data in STATUS:
            reply = STATUS[data]
        elif data == b"AT+Z\r" and not self.answer_z:
            return  # restarting
        else:
            reply = b"+ok\r\n\r\n"
        self.transport.sendto(reply, addr)


@pytest.fixture
async def module(monkeypatch):
    loop = asyncio.get_running_loop()
    fake = FakeModule()
    transport, _ = await loop.create_datagram_endpoint(
        lambda: fake, local_addr=("127.0.0.1", 0)
    )
    port = transport.get_extra_info("sockname")[1]
    real = loop.create_datagram_endpoint

    async def endpoint(factory, remote_addr):
        return await real(factory, remote_addr=(remote_addr[0], port))

    monkeypatch.setattr(loop, "create_datagram_endpoint", endpoint)
    yield fake
    transport.close()


async def test_status(module):
    status = await async_get_wifi_status("127.0.0.1")
    assert status == {
        "WMODE": "AP",
        "WSSSID": "",
        "WSLK": "Disconnected",
        "WANN": "DHCP,0.0.0.0,0.0.0.0,0.0.0.0",
        "MDCH": "off",
    }
    assert not any(b"WSKEY" in d for d in module.received)


async def test_configure_sends_sequence(module):
    await async_configure_wifi("home", "secret pw", "127.0.0.1")
    assert module.received == [
        b"HF-A11ASSISTHREAD",
        b"+ok",
        b"AT+WSSSID=home\r",
        b"AT+WSKEY=WPA2PSK,AES,secret pw\r",
        b"AT+WMODE=APSTA\r",
        b"AT+Z\r",
    ]


async def test_rejected_setting_raises_without_leaking_password(module):
    module.reject = b"AT+WSKEY"
    with pytest.raises(DeviceConnectionError) as err:
        await async_configure_wifi("home", "secret pw", "127.0.0.1")
    assert "secret" not in str(err.value)
    assert "WSKEY" in str(err.value)
    assert b"AT+Z\r" not in module.received  # stops before restarting


@pytest.mark.parametrize(
    ("ssid", "password"), [("", "pw"), ("home", ""), ("ho\nme", "pw"), ("home", "a,b")]
)
async def test_invalid_values(ssid, password):
    with pytest.raises(ValueError):
        await async_configure_wifi(ssid, password, "127.0.0.1")


async def test_unreachable_raises():
    with pytest.raises(DeviceConnectionError):
        await async_get_wifi_status("127.0.0.1", timeout=0.3)
