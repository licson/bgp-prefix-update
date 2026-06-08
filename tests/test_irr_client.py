import pytest
from unittest.mock import AsyncMock
from irr_daemon.irr.client import IRRdClient, _classful_to_cidr, _compress_ipv6


class TestClassfulToCidr:
    def test_class_a(self):
        assert _classful_to_cidr("10.0.0.0") == "10.0.0.0/8"

    def test_class_b(self):
        assert _classful_to_cidr("172.16.0.0") == "172.16.0.0/16"

    def test_class_c(self):
        assert _classful_to_cidr("192.168.1.0") == "192.168.1.0/24"

    def test_already_cidr(self):
        assert _classful_to_cidr("10.0.0.0/8") == "10.0.0.0/8"

    def test_longer_cidr(self):
        assert _classful_to_cidr("10.0.0.0/24") == "10.0.0.0/24"


class TestCompressIpv6:
    def test_compress_full(self):
        result = _compress_ipv6("2001:0db8:0000:0000:0000:0000:0000:0001/64")
        assert result == "2001:db8::1/64"

    def test_already_compressed(self):
        assert _compress_ipv6("2001:db8::1/64") == "2001:db8::1/64"

    def test_no_prefix_length(self):
        assert _compress_ipv6("2001:db8::1") == "2001:db8::1"


class MockStreamReader:
    def __init__(self, responses: list[bytes]):
        self.responses = responses
        self.idx = 0

    async def readline(self):
        if self.idx < len(self.responses):
            line = self.responses[self.idx]
            self.idx += 1
            return line
        return b""

    def at_eof(self):
        return self.idx >= len(self.responses)


class MockStreamWriter:
    def __init__(self):
        self.sent = []
        self._closed = False

    def write(self, data: bytes):
        self.sent.append(data)

    async def drain(self):
        pass

    def close(self):
        self._closed = True

    async def wait_closed(self):
        pass

    @property
    def closed(self):
        return self._closed


@pytest.mark.asyncio
async def test_get_routes_v4_parses_prefixes():
    client = IRRdClient("localhost", name="test")
    client._reader = MockStreamReader([
        b"A 10.0.0.0\n",
        b"A 192.168.0.0\n",
        b"A 172.16.0.0 0 0 0 0\n",
        b"E\n",
    ])
    client._writer = MockStreamWriter()
    prefixes = await client.get_routes_v4(65530)
    assert "10.0.0.0/8" in prefixes
    assert "192.168.0.0/24" in prefixes
    assert "172.16.0.0/16" in prefixes


@pytest.mark.asyncio
async def test_get_routes_v6_compressed():
    client = IRRdClient("localhost", name="test")
    client._reader = MockStreamReader([
        b"A 2001:0db8:0000:0000:0000:0000:0000:0001/64\n",
        b"E\n",
    ])
    client._writer = MockStreamWriter()
    prefixes = await client.get_routes_v6(65530)
    assert "2001:db8::1/64" in prefixes


@pytest.mark.asyncio
async def test_get_set_members():
    client = IRRdClient("localhost", name="test")
    client._reader = MockStreamReader([
        b"A AS65530\n",
        b"A AS65531\n",
        b"E\n",
    ])
    client._writer = MockStreamWriter()
    members = await client.get_set_members("AS-EXAMPLE")
    assert members == ["AS65530", "AS65531"]


@pytest.mark.asyncio
async def test_error_response():
    client = IRRdClient("localhost", name="test")
    client._reader = MockStreamReader([
        b"D Unknown object\n",
    ])
    client._writer = MockStreamWriter()
    with pytest.raises(Exception, match="Unknown object"):
        await client.get_routes_v4(65530)


@pytest.mark.asyncio
async def test_failure_response():
    client = IRRdClient("localhost", name="test")
    client._reader = MockStreamReader([
        b"F Internal error\n",
    ])
    client._writer = MockStreamWriter()
    with pytest.raises(Exception, match="Internal error"):
        await client.get_routes_v4(65530)


@pytest.mark.asyncio
async def test_set_source_sends_command():
    client = IRRdClient("localhost", name="test")
    client._reader = MockStreamReader([b"E\n"])
    client._writer = MockStreamWriter()
    await client.set_source("RADB")
    assert b"!sRADB\n" in client._writer.sent


@pytest.mark.asyncio
async def test_connect_timeout():
    client = IRRdClient("203.0.113.1", port=43, name="unreachable")
    client._connect_timeout = 0.1
    with pytest.raises(Exception):
        await client.connect()


@pytest.mark.asyncio
async def test_disconnect_closes_writer():
    client = IRRdClient("localhost", name="test")
    writer = MockStreamWriter()
    client._writer = writer
    await client.disconnect()
    assert writer._closed


@pytest.mark.asyncio
async def test_async_context_manager():
    client = IRRdClient("localhost", name="test")
    client._reader = MockStreamReader([])
    client._writer = MockStreamWriter()
    client.connect = AsyncMock()
    async with client:
        assert client._writer is not None