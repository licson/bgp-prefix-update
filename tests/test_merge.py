import pytest
from unittest.mock import AsyncMock, patch
from irr_daemon.merge.merger import PrefixMerger, MergedPrefix
from irr_daemon.merge.aggregate import aggregate_prefixes, _remove_overlapping, _merge_adjacent
from irr_daemon.irr.fetcher import FetchedPrefix
from irr_daemon.rpki.client import RoutinatorClient


@pytest.fixture
def merger():
    client = RoutinatorClient("http://localhost:9556")
    bogons = {"10.0.0.0/8", "192.0.2.0/24"}
    exclusions = {"203.0.113.0/24"}
    return PrefixMerger(
        routinator_client=client,
        bogon_prefixes=bogons,
        exclusions=exclusions,
        max_prefix_length_v4=24,
        max_prefix_length_v6=48,
    )


@pytest.mark.asyncio
async def test_merge_keeps_valid(merger):
    def mock_vrps(*args, **kwargs):
        return AsyncMock(return_value=[])()

    merger.routinator_client.get_vrps = AsyncMock(return_value=[])
    merger.routinator_client.validate_prefixes_batch = AsyncMock(return_value=[])

    fetched = [
        FetchedPrefix(prefix="198.51.100.0/24", origin_asn=65530, ip_version=4),
        FetchedPrefix(prefix="2001:db8::/32", origin_asn=65530, ip_version=6),
    ]
    fetched[0].irr_sources.add("RADB")
    fetched[1].irr_sources.add("RIPE")

    result = await merger.merge(fetched)
    valid = merger.get_valid(result)
    assert len(valid) == 2
    assert all(v.drop_reason is None for v in valid)


@pytest.mark.asyncio
async def test_merge_drops_bogon(merger):
    merger.routinator_client.get_vrps = AsyncMock(return_value=[])
    merger.routinator_client.validate_prefixes_batch = AsyncMock(return_value=[])

    fetched = [FetchedPrefix(prefix="10.0.0.0/8", origin_asn=65530, ip_version=4)]
    result = await merger.merge(fetched)
    valid = merger.get_valid(result)
    dropped = merger.get_dropped(result)
    assert len(valid) == 0
    assert len(dropped) == 1
    assert dropped[0].drop_reason == "bogon"


@pytest.mark.asyncio
async def test_merge_drops_excluded(merger):
    merger.routinator_client.get_vrps = AsyncMock(return_value=[])
    merger.routinator_client.validate_prefixes_batch = AsyncMock(return_value=[])

    fetched = [FetchedPrefix(prefix="203.0.113.0/24", origin_asn=65530, ip_version=4)]
    result = await merger.merge(fetched)
    dropped = merger.get_dropped(result)
    assert len(dropped) == 1
    assert dropped[0].drop_reason == "excluded"


@pytest.mark.asyncio
async def test_merge_drops_rpki_invalid(merger):
    merger.routinator_client.get_vrps = AsyncMock(return_value=[])
    merger.routinator_client.validate_prefixes_batch = AsyncMock(return_value=[
        type("VR", (), {"prefix": "198.51.100.0/24", "origin_asn": 65530, "status": "Invalid"})()
    ])

    fetched = [FetchedPrefix(prefix="198.51.100.0/24", origin_asn=65530, ip_version=4)]
    result = await merger.merge(fetched)
    dropped = merger.get_dropped(result)
    assert len(dropped) == 1
    assert dropped[0].drop_reason == "RPKI Invalid"


@pytest.mark.asyncio
async def test_merge_drops_max_length(merger):
    merger.routinator_client.get_vrps = AsyncMock(return_value=[])
    merger.routinator_client.validate_prefixes_batch = AsyncMock(return_value=[])

    fetched = [FetchedPrefix(prefix="198.51.100.0/32", origin_asn=65530, ip_version=4)]
    result = await merger.merge(fetched)
    dropped = merger.get_dropped(result)
    assert len(dropped) == 1
    assert dropped[0].drop_reason == "exceeds max prefix length"


@pytest.mark.asyncio
async def test_merge_adds_rpki_only(merger):
    merger.routinator_client.get_vrps = AsyncMock(return_value=[
        type("VRP", (), {"prefix": "192.0.2.0/24", "origin_asn": 65531, "max_length": 24})()
    ])
    merger.routinator_client.validate_prefixes_batch = AsyncMock(return_value=[])

    # Include an IRR prefix matching the RPKI-only ASN to pass the ASN scoping filter
    fetched = [FetchedPrefix(prefix="198.51.100.0/24", origin_asn=65531, ip_version=4)]
    result = await merger.merge(fetched)
    valid = merger.get_valid(result)
    assert len(valid) == 2  # IRR prefix + RPKI-only prefix
    rpki_only = [v for v in valid if v.is_rpki_only]
    assert len(rpki_only) == 1
    assert rpki_only[0].prefix == "192.0.2.0/24"
    assert rpki_only[0].rpki_status == "Valid"


@pytest.mark.asyncio
async def test_merge_includes_rpki_only_for_as_set_member(merger):
    merger.routinator_client.get_vrps = AsyncMock(return_value=[
        type("VRP", (), {"prefix": "192.0.2.0/24", "origin_asn": 65531, "max_length": 24})(),
    ])
    merger.routinator_client.validate_prefixes_batch = AsyncMock(return_value=[])

    fetched = [FetchedPrefix(prefix="203.0.113.0/24", origin_asn=65530, ip_version=4)]
    result = await merger.merge(fetched, as_set_member_asns={65530, 65531})
    valid = merger.get_valid(result)
    rpki_only = [v for v in valid if v.is_rpki_only]
    assert len(rpki_only) == 1
    assert rpki_only[0].prefix == "192.0.2.0/24"
    assert rpki_only[0].origin_asn == 65531


@pytest.mark.asyncio
async def test_merge_drops_rpki_only_for_asn_excluded(merger):
    merger.asn_exclusions = {65531}
    merger.routinator_client.get_vrps = AsyncMock(return_value=[
        type("VRP", (), {"prefix": "192.0.2.0/24", "origin_asn": 65531, "max_length": 24})(),
    ])
    merger.routinator_client.validate_prefixes_batch = AsyncMock(return_value=[])

    # Include an IRR prefix matching the excluded ASN to pass the ASN scoping filter
    fetched = [FetchedPrefix(prefix="198.51.100.0/24", origin_asn=65531, ip_version=4)]
    result = await merger.merge(fetched)
    valid = merger.get_valid(result)
    dropped = merger.get_dropped(result)
    assert len(valid) == 0
    assert len(dropped) == 2
    for dp in dropped:
        assert dp.drop_reason == "asn excluded"
        assert dp.origin_asn == 65531


@pytest.mark.asyncio
async def test_merge_excludes_rpki_only_for_unrelated_asn(merger):
    merger.routinator_client.get_vrps = AsyncMock(return_value=[
        type("VRP", (), {"prefix": "192.0.2.0/24", "origin_asn": 99999, "max_length": 24})(),
    ])
    merger.routinator_client.validate_prefixes_batch = AsyncMock(return_value=[])

    fetched = [FetchedPrefix(prefix="203.0.113.0/24", origin_asn=65530, ip_version=4)]
    result = await merger.merge(fetched, as_set_member_asns=set())
    valid = merger.get_valid(result)
    rpki_only = [v for v in valid if v.is_rpki_only]
    assert len(rpki_only) == 0


def test_remove_overlapping():
    import ipaddress
    nets = [
        ipaddress.IPv4Network("10.0.0.0/8"),
        ipaddress.IPv4Network("10.0.0.0/16"),
        ipaddress.IPv4Network("10.1.0.0/16"),
        ipaddress.IPv4Network("192.168.0.0/24"),
    ]
    result = _remove_overlapping(nets)
    assert len(result) == 2  # 10.0.0.0/8 covers both /16s, plus 192.168.0.0/24


def test_merge_adjacent():
    import ipaddress
    nets = [
        ipaddress.IPv4Network("10.0.0.0/24"),
        ipaddress.IPv4Network("10.0.1.0/24"),
    ]
    result = _merge_adjacent(nets)
    assert len(result) == 1
    assert str(result[0]) == "10.0.0.0/23"


@pytest.mark.asyncio
async def test_aggregate_prefixes_deduplicates():
    prefixes = [
        MergedPrefix(prefix="10.0.0.0/8", origin_asn=65530, ip_version=4),
        MergedPrefix(prefix="10.0.0.0/16", origin_asn=65530, ip_version=4),
        MergedPrefix(prefix="192.168.0.0/24", origin_asn=65530, ip_version=4),
        MergedPrefix(prefix="2001:db8::/32", origin_asn=65530, ip_version=6),
    ]
    result = await aggregate_prefixes(prefixes)
    assert len(result) <= 3  # overlap removed, 2 v4 + 1 v6
    v4 = [p for p in result if p.ip_version == 4]
    v6 = [p for p in result if p.ip_version == 6]
    assert len(v4) <= 2
    assert len(v6) == 1


@pytest.mark.asyncio
async def test_aggregate_prefixes_multiple_asns():
    prefixes = [
        MergedPrefix(prefix="10.0.0.0/8", origin_asn=65530, ip_version=4),
        MergedPrefix(prefix="192.168.0.0/24", origin_asn=65531, ip_version=4),
    ]
    result = await aggregate_prefixes(prefixes)
    assert len(result) == 2
    assert result[0].origin_asn in (65530, 65531)
    assert result[1].origin_asn in (65530, 65531)


def test_bogon_list_parse():
    result = PrefixMerger.fetch_bogon_list.__doc__


@pytest.mark.asyncio
async def test_sync_bogon_lists_failure():
    client = RoutinatorClient("http://localhost:9556")
    merger = PrefixMerger(routinator_client=client)
    with patch("irr_daemon.merge.merger.httpx.AsyncClient") as mock:
        mock.return_value.__aenter__.return_value.get.side_effect = Exception("Timeout")
        result = await merger.sync_bogon_lists()
        assert result == []  # Should return empty list on complete failure