"""Tests for async_get_info against a fake UDP device."""

import asyncio

import pytest

from aio_sanitana_eden import DeviceConnectionError, async_get_info
from aio_sanitana_eden import get_info as get_info_module

REPLIES = {
    b"HF-A11ASSISTHREAD": b"192.168.1.5,ACCF23AABBCC,HF-LPB100\r\n",
    b"AT+NETP\r": b"+ok=TCP,Server,2000,192.168.1.5\r\n",
    b"AT+WAMAC\r": b"+ok=AC:CF:23:AA:BB:CC\r\n",
    b"AT+WSMAC\r": b"+ok=AC:CF:23:AA:BB:CD\r\n",
}


class FakeUdp(asyncio.DatagramProtocol):
    def connection_made(self, transport):
        self.transport = transport

    def datagram_received(self, data, addr):
        if data in REPLIES:
            self.transport.sendto(REPLIES[data], addr)


async def test_get_info(monkeypatch):
    loop = asyncio.get_running_loop()
    transport, _ = await loop.create_datagram_endpoint(
        FakeUdp, local_addr=("127.0.0.1", 0)
    )
    port = transport.get_extra_info("sockname")[1]
    real = loop.create_datagram_endpoint

    async def endpoint(factory, remote_addr):
        return await real(factory, remote_addr=(remote_addr[0], port))

    monkeypatch.setattr(loop, "create_datagram_endpoint", endpoint)
    try:
        info = await async_get_info("127.0.0.1")
    finally:
        transport.close()
    assert info.model == "HF-LPB100"
    assert info.port == 2000
    assert info.mac_ap == "AC:CF:23:AA:BB:CC"
    assert info.mac_sta == "AC:CF:23:AA:BB:CD"


async def test_get_info_unreachable_raises(monkeypatch):
    real_timeout = asyncio.timeout
    monkeypatch.setattr(
        get_info_module.asyncio, "timeout", lambda _t: real_timeout(0.2)
    )
    with pytest.raises(DeviceConnectionError):
        await async_get_info("127.0.0.1")
