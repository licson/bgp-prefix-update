import pytest
from irr_daemon.config.generator import ConfigGenerator, AsnConfig
from irr_daemon.merge.aggregate import AggregatedPrefix


@pytest.fixture
def generator():
    return ConfigGenerator()


@pytest.fixture
def sample_prefixes():
    return [
        AggregatedPrefix(prefix="10.0.0.0/8", origin_asn=65530, ip_version=4, irr_sources={"RADB"}),
        AggregatedPrefix(prefix="192.168.0.0/24", origin_asn=65530, ip_version=4, irr_sources={"RIPE"}),
        AggregatedPrefix(prefix="2001:db8::/32", origin_asn=65530, ip_version=6, irr_sources={"RIPE"}),
    ]


def _make_asn_config(asn=65530):
    return AsnConfig(asn=asn, max_prefix_length_v4=24, max_prefix_length_v6=48)


def _make_data(prefixes):
    return [_make_asn_config()], {65530: prefixes}


def test_iosxr_generation(generator, sample_prefixes):
    asn_configs, prefixes_by_asn = _make_data(sample_prefixes)
    result = generator.generate("iosxr", asn_configs, prefixes_by_asn)
    # Config mode wrapper
    assert "conf\n" in result
    assert "commit\n" in result
    assert result.endswith("exit")
    # Removal commands first
    assert "no prefix-set AS65530-PO\n" in result
    assert "no prefix-set AS65530-PO-v6\n" in result
    # Prefix-set definitions
    assert "prefix-set AS65530-PO\n" in result
    assert "prefix-set AS65530-PO-v6\n" in result
    assert "10.0.0.0/8 le 24," in result
    assert "192.168.0.0/24" in result
    assert "2001:db8::/32 le 48" in result
    assert "end-prefix-set" in result
    # Last entry must NOT have a trailing comma
    assert "24,\nend-prefix-set" not in result
    assert "48,\nend-prefix-set" not in result


def test_junos_generation(generator, sample_prefixes):
    asn_configs, prefixes_by_asn = _make_data(sample_prefixes)
    result = generator.generate("junos", asn_configs, prefixes_by_asn)
    assert "replace: policy-statement AS65530-PO" in result
    assert "replace: policy-statement AS65530-PO-v6" in result
    assert "route-filter 10.0.0.0/8 upto /24;" in result
    assert "route-filter 192.168.0.0/24 exact;" in result
    assert "route-filter 2001:db8::/32 prefix-length-range /32-/48;" in result
    assert "then next policy;" in result
    assert "then reject;" in result
    # Must NOT use old prefix-list syntax
    assert "prefix-list AS65530-PO" not in result


def test_eos_generation(generator, sample_prefixes):
    asn_configs, prefixes_by_asn = _make_data(sample_prefixes)
    result = generator.generate("eos", asn_configs, prefixes_by_asn)
    # Config mode wrapper
    assert "conf t\n" in result
    assert "end\n" in result
    assert result.endswith("write mem")
    # Removal commands first
    assert "no ip prefix-list AS65530-PO\n" in result
    assert "no ipv6 prefix-list AS65530-PO-v6\n" in result
    # IPv4: single-line format
    assert "ip prefix-list AS65530-PO seq 5 permit 10.0.0.0/8 le 24" in result
    assert "ip prefix-list AS65530-PO seq 10 permit 192.168.0.0/24" in result
    # IPv6: block format with header line + indented entries
    assert "ipv6 prefix-list AS65530-PO-v6" in result
    assert "    seq 5 permit 2001:db8::/32 le 48" in result


def test_custom_naming_format(generator, sample_prefixes):
    asn_configs = [AsnConfig(asn=65530, naming_format_v4="CUSTOM-AS%d-V4", naming_format_v6="CUSTOM-AS%d-V6")]
    prefixes_by_asn = {65530: sample_prefixes}
    result = generator.generate("iosxr", asn_configs, prefixes_by_asn)
    assert "prefix-set CUSTOM-AS65530-V4" in result
    assert "prefix-set CUSTOM-AS65530-V6" in result


def test_unsupported_platform(generator, sample_prefixes):
    with pytest.raises(ValueError, match="Unsupported platform"):
        generator.generate("cisco_ios", [_make_asn_config()], {65530: sample_prefixes})


def test_preview_returns_same_as_generate(generator, sample_prefixes):
    asn_configs, prefixes_by_asn = _make_data(sample_prefixes)
    generate_result = generator.generate("iosxr", asn_configs, prefixes_by_asn)
    preview_result = generator.generate_preview("iosxr", asn_configs, prefixes_by_asn)
    assert generate_result == preview_result


def test_no_v6_prefixes(generator):
    prefixes = [
        AggregatedPrefix(prefix="10.0.0.0/8", origin_asn=65530, ip_version=4, irr_sources={"RADB"}),
    ]
    asn_configs, prefixes_by_asn = _make_data(prefixes)
    result = generator.generate("iosxr", asn_configs, prefixes_by_asn)
    assert "prefix-set AS65530-PO\n" in result
    # v6 prefix-set definition should NOT be present, but cleanup command should
    assert "no prefix-set AS65530-PO-v6\n" in result
    assert "prefix-set AS65530-PO-v6\n  " not in result


def test_no_v4_prefixes(generator):
    prefixes = [
        AggregatedPrefix(prefix="2001:db8::/32", origin_asn=65530, ip_version=6, irr_sources={"RIPE"}),
    ]
    asn_configs, prefixes_by_asn = _make_data(prefixes)
    result = generator.generate("iosxr", asn_configs, prefixes_by_asn)
    assert "prefix-set AS65530-PO-v6\n" in result
    # v4 prefix-set definition should NOT be present, but cleanup command should
    assert "no prefix-set AS65530-PO\n" in result
    assert "prefix-set AS65530-PO\n  " not in result


def test_multi_asn_generation(generator):
    prefixes_asn1 = [
        AggregatedPrefix(prefix="10.0.0.0/8", origin_asn=65530, ip_version=4, irr_sources={"RADB"}),
    ]
    prefixes_asn2 = [
        AggregatedPrefix(prefix="192.168.0.0/16", origin_asn=65531, ip_version=4, irr_sources={"RIPE"}),
    ]
    asn_configs = [
        AsnConfig(asn=65530, max_prefix_length_v4=24, max_prefix_length_v6=48),
        AsnConfig(asn=65531, max_prefix_length_v4=24, max_prefix_length_v6=48),
    ]
    prefixes_by_asn = {65530: prefixes_asn1, 65531: prefixes_asn2}
    result = generator.generate("iosxr", asn_configs, prefixes_by_asn)
    assert "prefix-set AS65530-PO" in result
    assert "prefix-set AS65531-PO" in result
    assert "10.0.0.0/8 le 24" in result
    assert "192.168.0.0/16 le 24" in result


def test_junos_empty_prefix_list(generator):
    asn_configs = [_make_asn_config()]
    prefixes_by_asn = {65530: []}
    result = generator.generate("junos", asn_configs, prefixes_by_asn)
    assert "replace: policy-statement AS65530-PO" in result
    assert "then reject;" in result
    assert "term prefixes" not in result


def test_iosxr_empty_prefix_list_cleanup(generator):
    asn_configs = [_make_asn_config()]
    prefixes_by_asn = {65530: []}
    result = generator.generate("iosxr", asn_configs, prefixes_by_asn)
    # Empty list produces cleanup config: remove stale prefix-sets
    assert "conf\n" in result
    assert "no prefix-set AS65530-PO\n" in result
    assert "no prefix-set AS65530-PO-v6\n" in result
    assert "commit\n" in result
    assert result.endswith("exit")
    # No prefix-set definitions should be present
    assert "prefix-set AS65530-PO\n  " not in result


def test_eos_empty_prefix_list_cleanup(generator):
    asn_configs = [_make_asn_config()]
    prefixes_by_asn = {65530: []}
    result = generator.generate("eos", asn_configs, prefixes_by_asn)
    # Empty list produces cleanup config: remove stale prefix-lists
    assert "conf t\n" in result
    assert "no ip prefix-list AS65530-PO\n" in result
    assert "no ipv6 prefix-list AS65530-PO-v6\n" in result
    assert "end\n" in result
    assert result.endswith("write mem")
    # No prefix-list entries should be present
    assert "ip prefix-list AS65530-PO seq" not in result
