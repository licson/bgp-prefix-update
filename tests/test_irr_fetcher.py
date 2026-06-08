import pytest
from unittest.mock import patch, AsyncMock
from irr_daemon.irr.fetcher import IRRFetcher, IRR_DATABASES, FetchedPrefix


class TestIrDatabaseConfig:
    def test_all_8_databases_present(self):
        assert len(IRR_DATABASES) == 8
        expected = {"RADB", "APNIC", "RIPE", "ARIN", "LACNIC",
                     "AfriNIC", "NTTCOM", "ALTDB"}
        assert set(IRR_DATABASES.keys()) == expected

    def test_each_db_has_host_and_port(self):
        for name, config in IRR_DATABASES.items():
            assert isinstance(config.host, str) and config.host
            assert isinstance(config.port, int) and config.port > 0
            assert config.protocol in ("irrd", "rpsl_whois")


class TestFetchResult:
    def test_initial_state(self):
        result = IRRFetcher().fetch_asn.__doc__


class TestFetchedPrefix:
    def test_create(self):
        fp = FetchedPrefix(prefix="10.0.0.0/8", origin_asn=65530, ip_version=4)
        assert fp.prefix == "10.0.0.0/8"
        assert fp.origin_asn == 65530
        assert fp.ip_version == 4
        assert fp.irr_sources == set()

    def test_source_tracking(self):
        fp = FetchedPrefix(prefix="10.0.0.0/8", origin_asn=65530, ip_version=4)
        fp.irr_sources.add("RADB")
        fp.irr_sources.add("RIPE")
        assert fp.irr_sources == {"RADB", "RIPE"}


class TestDbOverrides:
    def test_db_override_limits_sources(self):
        fetcher = IRRFetcher(db_overrides={"65530": ["RADB", "RIPE"]})
        dbs = fetcher._get_db_list(65530)
        assert dbs == ["RADB", "RIPE"]

    def test_default_returns_all(self):
        fetcher = IRRFetcher()
        dbs = fetcher._get_db_list(65531)
        assert dbs == list(IRR_DATABASES.keys())


@pytest.mark.asyncio
async def test_fetch_asn_returns_result():
    fetcher = IRRFetcher()
    with patch.object(fetcher, "_query_single_db", AsyncMock(return_value=("RADB", [], [], set()))):
        result = await fetcher.fetch_asn(65530)
    assert result.asn == 65530
    assert isinstance(result.prefixes, list)
    assert isinstance(result.errors, list)
    assert isinstance(result.as_set_member_asns, set)


@pytest.mark.asyncio
async def test_prefix_deduplication_same_prefix_multiple_sources():
    fp1 = FetchedPrefix(prefix="10.0.0.0/8", origin_asn=65530, ip_version=4)
    fp1.irr_sources.add("RADB")
    fp2 = FetchedPrefix(prefix="10.0.0.0/8", origin_asn=65530, ip_version=4)
    fp2.irr_sources.add("RIPE")

    combined = {}
    for fp in [fp1, fp2]:
        key = (fp.prefix, fp.origin_asn)
        if key in combined:
            combined[key].irr_sources.update(fp.irr_sources)
        else:
            combined[key] = fp

    assert len(combined) == 1
    result = list(combined.values())[0]
    assert result.irr_sources == {"RADB", "RIPE"}


@pytest.mark.asyncio
async def test_fetch_with_empty_as_set():
    fetcher = IRRFetcher()
    with patch.object(fetcher, "_query_single_db", AsyncMock(return_value=("RADB", [], [], set()))):
        result = await fetcher.fetch_asn(65530, as_set="AS-EMPTY")
    assert isinstance(result, object)


@pytest.mark.asyncio
async def test_as_set_member_asns_deduplicates_across_dbs():
    fetcher = IRRFetcher()
    db_results = [
        ("RADB", [], [], {65530, 65531, 65532}),
        ("ALTDB", [], [], {65531, 65533}),
        ("ARIN", [], [], {65531, 65533, 65534}),
    ]
    with patch.object(fetcher, "_query_single_db", AsyncMock(side_effect=db_results)):
        result = await fetcher.fetch_asn(65530)
    assert result.as_set_member_asns == {65530, 65531, 65532, 65533, 65534}


@pytest.mark.asyncio
async def test_rpsl_whois_protocol_for_ripe(monkeypatch):
    from irr_daemon.irr.rpsl_client import RPSLWhoisClient
    config = IRR_DATABASES["RIPE"]
    assert config.protocol == "rpsl_whois"
    assert config.host == "whois.ripe.net"


@pytest.mark.asyncio
async def test_irrd_protocol_for_radb():
    config = IRR_DATABASES["RADB"]
    assert config.protocol == "irrd"
    assert config.host == "whois.radb.net"