import pytest
from irr_daemon.config.generator import ConfigGenerator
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


def test_iosxr_generation(generator, sample_prefixes):
    result = generator.generate("iosxr", 65530, sample_prefixes)
    assert "prefix-set AS65530-PO" in result
    assert "prefix-set AS65530-PO-v6" in result
    assert "10.0.0.0/8" in result
    assert "2001:db8::/32" in result
    assert "end-prefix-set" in result


def test_junos_generation(generator, sample_prefixes):
    result = generator.generate("junos", 65530, sample_prefixes)
    assert "prefix-list AS65530-PO" in result
    assert "prefix-list AS65530-PO-v6" in result
    assert "10.0.0.0/8" in result
    assert "2001:db8::/32" in result


def test_eos_generation(generator, sample_prefixes):
    result = generator.generate("eos", 65530, sample_prefixes)
    assert "ip prefix-list AS65530-PO" in result
    assert "ipv6 prefix-list AS65530-PO-v6" in result
    assert "10.0.0.0/8" in result
    assert "2001:db8::/32" in result


def test_custom_naming_format(generator, sample_prefixes):
    result = generator.generate("iosxr", 65530, sample_prefixes,
                                naming_format_v4="CUSTOM-AS%d-V4",
                                naming_format_v6="CUSTOM-AS%d-V6")
    assert "prefix-set CUSTOM-AS65530-V4" in result
    assert "prefix-set CUSTOM-AS65530-V6" in result


def test_unsupported_platform(generator, sample_prefixes):
    with pytest.raises(ValueError, match="Unsupported platform"):
        generator.generate("cisco_ios", 65530, sample_prefixes)


def test_preview_returns_same_as_generate(generator, sample_prefixes):
    generate_result = generator.generate("iosxr", 65530, sample_prefixes)
    preview_result = generator.generate_preview("iosxr", 65530, sample_prefixes)
    assert generate_result == preview_result


def test_no_v6_prefixes(generator):
    prefixes = [
        AggregatedPrefix(prefix="10.0.0.0/8", origin_asn=65530, ip_version=4, irr_sources={"RADB"}),
    ]
    result = generator.generate("iosxr", 65530, prefixes)
    assert "prefix-set AS65530-PO" in result
    assert "prefix-set AS65530-PO-v6" not in result


def test_no_v4_prefixes(generator):
    prefixes = [
        AggregatedPrefix(prefix="2001:db8::/32", origin_asn=65530, ip_version=6, irr_sources={"RIPE"}),
    ]
    result = generator.generate("iosxr", 65530, prefixes)
    assert "prefix-set AS65530-PO-v6" in result
