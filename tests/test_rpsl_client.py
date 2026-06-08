import asyncio
import pytest
from unittest.mock import AsyncMock, patch
from irr_daemon.irr.rpsl_client import RPSLWhoisClient, RPSLTimeoutError


def make_mock_transport(responses: list[bytes]):
    """Returns (reader_mock, writer_mock) for asyncio.open_connection."""
    reader = AsyncMock()

    async def readline():
        if responses:
            return responses.pop(0)
        return b""

    reader.readline = readline
    reader.at_eof = lambda: len(responses) == 0

    writer = AsyncMock()
    writer.close = lambda: setattr(writer, "_closed", True)
    writer.wait_closed = AsyncMock()

    return reader, writer


V4_ONLY_RESPONSE = [
    b"route: 10.0.0.0/8\norigin: AS152179\nmnt-by: MAINT\nsource: RIPE\n\n"
    b"route: 192.168.0.0/16\norigin: AS152179\nmnt-by: MAINT\nsource: RIPE\n",
]


@pytest.mark.asyncio
async def test_get_routes_v4():
    reader, writer = make_mock_transport(V4_ONLY_RESPONSE.copy())
    with patch("asyncio.open_connection", AsyncMock(return_value=(reader, writer))):
        client = RPSLWhoisClient("whois.ripe.net", 43, name="RIPE")
        result = await client.get_routes_v4(152179)
        assert result == ["10.0.0.0/8", "192.168.0.0/16"]


@pytest.mark.asyncio
async def test_get_routes_v6():
    responses = [
        b"route6: 2001:db8::/32\norigin: AS152179\nsource: RIPE\n\n"
        b"route6: 2001:db8:1000::/36\norigin: AS152179\nsource: RIPE\n",
    ]
    reader, writer = make_mock_transport(responses)
    with patch("asyncio.open_connection", AsyncMock(return_value=(reader, writer))):
        client = RPSLWhoisClient("whois.ripe.net", 43, name="RIPE")
        result = await client.get_routes_v6(152179)
        assert result == ["2001:db8::/32", "2001:db8:1000::/36"]


@pytest.mark.asyncio
async def test_get_routes_v4_empty():
    responses = [b"%ERROR:101: no entries found\n\n"]
    reader, writer = make_mock_transport(responses)
    with patch("asyncio.open_connection", AsyncMock(return_value=(reader, writer))):
        client = RPSLWhoisClient("whois.ripe.net", 43, name="RIPE")
        result = await client.get_routes_v4(99999)
        assert result == []


@pytest.mark.asyncio
async def test_get_routes_invalid_search_key():
    responses = [b"%ERROR:115: invalid search key\n\n"]
    reader, writer = make_mock_transport(responses)
    with patch("asyncio.open_connection", AsyncMock(return_value=(reader, writer))):
        client = RPSLWhoisClient("whois.ripe.net", 43, name="RIPE")
        result = await client.get_routes_v4(99999)
        assert result == []


@pytest.mark.asyncio
async def test_get_routes_skips_comments():
    responses = [
        b"% This is a comment\n% Another comment\n"
        b"route: 10.0.0.0/8\norigin: AS152179\nsource: RIPE\n",
    ]
    reader, writer = make_mock_transport(responses)
    with patch("asyncio.open_connection", AsyncMock(return_value=(reader, writer))):
        client = RPSLWhoisClient("whois.ripe.net", 43, name="RIPE")
        result = await client.get_routes_v4(152179)
        assert result == ["10.0.0.0/8"]


@pytest.mark.asyncio
async def test_get_routes_mixed_v4_v6():
    responses = [
        b"route: 10.0.0.0/8\norigin: AS152179\nsource: RIPE\n\n"
        b"route6: 2001:db8::/32\norigin: AS152179\nsource: RIPE\n",
    ]
    reader, writer = make_mock_transport(responses)
    with patch("asyncio.open_connection", AsyncMock(return_value=(reader, writer))):
        client = RPSLWhoisClient("whois.ripe.net", 43, name="RIPE")
        v4 = await client.get_routes_v4(152179)
        v6 = await client.get_routes_v6(152179)
        assert v4 == ["10.0.0.0/8"]
        assert v6 == ["2001:db8::/32"]


@pytest.mark.asyncio
async def test_get_set_members():
    responses = [
        b"as-set: AS152179:AS-CUSTOMERS\ndescr: Customer\n"
        b"members: AS152179,AS214483,AS148996,AS215595,AS210542,AS136739,AS7361\n"
        b"source: APNIC\n\n",
    ]
    reader, writer = make_mock_transport(responses)
    with patch("asyncio.open_connection", AsyncMock(return_value=(reader, writer))):
        client = RPSLWhoisClient("whois.apnic.net", 43, name="APNIC")
        members = await client.get_set_members("AS152179:AS-CUSTOMERS")
        assert members == ["AS152179", "AS214483", "AS148996", "AS215595", "AS210542", "AS136739", "AS7361"]


@pytest.mark.asyncio
async def test_get_set_members_not_found():
    responses = [b"%ERROR:101: no entries found\n\n"]
    reader, writer = make_mock_transport(responses)
    with patch("asyncio.open_connection", AsyncMock(return_value=(reader, writer))):
        client = RPSLWhoisClient("whois.apnic.net", 43, name="APNIC")
        members = await client.get_set_members("AS99999:AS-NONEXISTENT")
        assert members == []


@pytest.mark.asyncio
async def test_get_set_members_with_other_attributes():
    responses = [
        b"as-set: AS152179:AS-CUSTOMERS\ndescr: Customer\n"
        b"tech-c: GCNL2-AP\nadmin-c: GCNL2-AP\n"
        b"mnt-by: MAINT-GCNL-HK\nlast-modified: 2025-11-12T14:57:53Z\n"
        b"members: AS152179,AS7361\nsource: APNIC\n\n",
    ]
    reader, writer = make_mock_transport(responses)
    with patch("asyncio.open_connection", AsyncMock(return_value=(reader, writer))):
        client = RPSLWhoisClient("whois.apnic.net", 43, name="APNIC")
        members = await client.get_set_members("AS152179:AS-CUSTOMERS")
        assert members == ["AS152179", "AS7361"]


@pytest.mark.asyncio
async def test_connection_timeout():
    with patch("asyncio.open_connection", AsyncMock(side_effect=asyncio.TimeoutError())):
        client = RPSLWhoisClient("192.0.2.1", 43, name="TIMEOUT_TEST")
        client._connect_timeout = 0.1
        with pytest.raises(RPSLTimeoutError):
            await client.connect()


@pytest.mark.asyncio
async def test_fresh_connection_per_query():
    reader, writer = make_mock_transport(V4_ONLY_RESPONSE.copy())
    mock_open = AsyncMock(return_value=(reader, writer))

    with patch("asyncio.open_connection", mock_open):
        client = RPSLWhoisClient("whois.ripe.net", 43, name="RIPE")
        result1 = await client.get_routes_v4(152179)
        assert result1 == ["10.0.0.0/8", "192.168.0.0/16"]

        # Second call should use cache, not open connection
        result2 = await client.get_routes_v4(152179)
        assert result2 == ["10.0.0.0/8", "192.168.0.0/16"]
        assert mock_open.call_count == 1


@pytest.mark.asyncio
async def test_cached_per_asn():
    reader1, writer1 = make_mock_transport([
        b"route: 10.0.0.0/8\norigin: AS1\nsource: RIPE\n",
    ])
    reader2, writer2 = make_mock_transport([
        b"route: 20.0.0.0/8\norigin: AS2\nsource: RIPE\n",
    ])
    mock_open = AsyncMock()
    mock_open.side_effect = [(reader1, writer1), (reader2, writer2)]

    with patch("asyncio.open_connection", mock_open):
        client = RPSLWhoisClient("whois.ripe.net", 43, name="RIPE")
        r1 = await client.get_routes_v4(1)
        assert r1 == ["10.0.0.0/8"]
        r2 = await client.get_routes_v4(2)
        assert r2 == ["20.0.0.0/8"]
        assert mock_open.call_count == 2


@pytest.mark.asyncio
async def test_connect_disconnect_cycle():
    reader, writer = make_mock_transport([b""])
    with patch("asyncio.open_connection", AsyncMock(return_value=(reader, writer))):
        client = RPSLWhoisClient("whois.ripe.net", 43, name="RIPE")
        await client.connect()
        assert writer._closed is not True
        await client.disconnect()
        assert writer._closed is True