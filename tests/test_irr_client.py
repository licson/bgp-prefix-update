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
    def __init__(self, responses: list[bytes], data_reads: list[bytes] | None = None):
        self.responses = responses
        self.data_reads = data_reads or []
        self._resp_idx = 0
        self._data_idx = 0

    async def readline(self):
        if self._resp_idx < len(self.responses):
            line = self.responses[self._resp_idx]
            self._resp_idx += 1
            return line
        return b""

    async def read(self, n: int) -> bytes:
        if self._data_idx < len(self.data_reads):
            chunk = self.data_reads[self._data_idx]
            self._data_idx += 1
            return chunk[:n]
        return b""

    def at_eof(self):
        return self._resp_idx >= len(self.responses)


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


def _make_irrd_response(data: str) -> tuple[list[bytes], list[bytes]]:
    encoded = data.encode("utf-8")
    header = f"A{len(encoded)}\n".encode()
    footer = b"C\n"
    return [header, footer], [encoded]


@pytest.mark.asyncio
async def test_get_routes_v4_parses_prefixes():
    client = IRRdClient("localhost", name="test")
    payload = "10.0.0.0/8 192.168.0.0/24 172.16.0.0/16"
    headers_footers, data_chunks = _make_irrd_response(payload)
    client._reader = MockStreamReader(headers_footers, data_chunks)
    client._writer = MockStreamWriter()
    prefixes = await client.get_routes_v4(65530)
    assert "10.0.0.0/8" in prefixes
    assert "192.168.0.0/24" in prefixes
    assert "172.16.0.0/16" in prefixes


@pytest.mark.asyncio
async def test_get_routes_v4_classful_fix():
    client = IRRdClient("localhost", name="test")
    payload = "10.0.0.0 192.168.0.0"
    headers_footers, data_chunks = _make_irrd_response(payload)
    client._reader = MockStreamReader(headers_footers, data_chunks)
    client._writer = MockStreamWriter()
    prefixes = await client.get_routes_v4(65530)
    assert "10.0.0.0/8" in prefixes
    assert "192.168.0.0/24" in prefixes


@pytest.mark.asyncio
async def test_get_routes_v6_compressed():
    client = IRRdClient("localhost", name="test")
    payload = "2001:0db8:0000:0000:0000:0000:0000:0001/64"
    headers_footers, data_chunks = _make_irrd_response(payload)
    client._reader = MockStreamReader(headers_footers, data_chunks)
    client._writer = MockStreamWriter()
    prefixes = await client.get_routes_v6(65530)
    assert "2001:db8::1/64" in prefixes


@pytest.mark.asyncio
async def test_get_set_members():
    client = IRRdClient("localhost", name="test")
    payload = "AS65530 AS65531"
    headers_footers, data_chunks = _make_irrd_response(payload)
    client._reader = MockStreamReader(headers_footers, data_chunks)
    client._writer = MockStreamWriter()
    members = await client.get_set_members("AS-EXAMPLE")
    assert members == ["AS65530", "AS65531"]


@pytest.mark.asyncio
async def test_key_not_found_returns_empty():
    client = IRRdClient("localhost", name="test")
    client._reader = MockStreamReader([b"D\n"])
    client._writer = MockStreamWriter()
    prefixes = await client.get_routes_v4(65530)
    assert prefixes == []


@pytest.mark.asyncio
async def test_failure_response():
    client = IRRdClient("localhost", name="test")
    client._reader = MockStreamReader([b"F Internal error\n"])
    client._writer = MockStreamWriter()
    with pytest.raises(Exception, match="Internal error"):
        await client.get_routes_v4(65530)


@pytest.mark.asyncio
async def test_set_source_sends_command_and_reads_response():
    client = IRRdClient("localhost", name="test")
    headers_footers, data_chunks = _make_irrd_response("RADB")
    client._reader = MockStreamReader(headers_footers, data_chunks)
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
    client._reader = MockStreamReader([])
    await client.disconnect()
    assert writer._closed


@pytest.mark.asyncio
async def test_async_context_manager():
    client = IRRdClient("localhost", name="test")
    client._reader = MockStreamReader([b"A0\n"], [])
    client._writer = MockStreamWriter()
    client.connect = AsyncMock()
    async with client:
        assert client._writer is not None


@pytest.mark.asyncio
async def test_read_response_with_data():
    client = IRRdClient("localhost", name="test")
    payload = "hello world"
    encoded = payload.encode("utf-8")
    client._reader = MockStreamReader(
        [f"A{len(encoded)}\n".encode(), b"C\n"],
        [encoded],
    )
    client._writer = MockStreamWriter()
    result = await client._read_response()
    assert result == "hello world"


@pytest.mark.asyncio
async def test_read_response_empty_c():
    client = IRRdClient("localhost", name="test")
    client._reader = MockStreamReader([b"C\n"])
    client._writer = MockStreamWriter()
    result = await client._read_response()
    assert result == ""


@pytest.mark.asyncio
async def test_read_response_d_key_not_found():
    client = IRRdClient("localhost", name="test")
    client._reader = MockStreamReader([b"D\n"])
    client._writer = MockStreamWriter()
    result = await client._read_response()
    assert result is None
