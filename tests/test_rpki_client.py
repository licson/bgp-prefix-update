import pytest
import httpx
from unittest.mock import patch, AsyncMock
from irr_daemon.rpki.client import RoutinatorClient, RPKIValidation, RoutinatorUnavailable


@pytest.mark.asyncio
async def test_validate_prefix_valid():
    client = RoutinatorClient("http://localhost:9556")
    mock_data = {"validated_route": {"validity": {"state": "valid"}}}
    with patch.object(client, "_get", AsyncMock(return_value=mock_data)):
        result = await client.validate_prefix("10.0.0.0/8", 65530)
        assert result.status == "Valid"
        assert result.prefix == "10.0.0.0/8"
        assert result.origin_asn == 65530


@pytest.mark.asyncio
async def test_validate_prefix_invalid():
    client = RoutinatorClient("http://localhost:9556")
    mock_data = {"validated_route": {"validity": {"state": "invalid"}}}
    with patch.object(client, "_get", AsyncMock(return_value=mock_data)):
        result = await client.validate_prefix("10.0.0.0/8", 65530)
        assert result.status == "Invalid"


@pytest.mark.asyncio
async def test_validate_prefix_not_found():
    client = RoutinatorClient("http://localhost:9556")
    mock_data = {"validated_route": {"validity": {"state": "not_found"}}}
    with patch.object(client, "_get", AsyncMock(return_value=mock_data)):
        result = await client.validate_prefix("10.0.0.0/8", 65530)
        assert result.status == "NotFound"


@pytest.mark.asyncio
async def test_validate_prefix_raises_on_connection_error():
    client = RoutinatorClient("http://localhost:9556")
    with patch.object(client, "_get", AsyncMock(side_effect=httpx.ConnectError("Connection refused"))):
        with pytest.raises(RoutinatorUnavailable):
            await client.validate_prefix("10.0.0.0/8", 65530)


@pytest.mark.asyncio
async def test_batch_validation_returns_results():
    client = RoutinatorClient("http://localhost:9556")
    prefixes = [("10.0.0.0/8", 65530), ("192.168.0.0/16", 65531)]
    mock_data = {"validated_route": {"validity": {"state": "valid"}}}
    with patch.object(client, "_get", AsyncMock(return_value=mock_data)):
        results = await client.validate_prefixes_batch(prefixes)
        assert len(results) == 2
        assert all(r.status == "Valid" for r in results)


@pytest.mark.asyncio
async def test_batch_validation_raises_on_failure():
    client = RoutinatorClient("http://localhost:9556")
    prefixes = [("10.0.0.0/8", 65530)]
    with patch.object(client, "_get", AsyncMock(side_effect=Exception("Timeout"))):
        with pytest.raises(RoutinatorUnavailable):
            await client.validate_prefixes_batch(prefixes)


@pytest.mark.asyncio
async def test_get_vrps_parses_roas():
    client = RoutinatorClient("http://localhost:9556")
    mock_vrps = {
        "roas": [
            {"prefix": "10.0.0.0/8", "maxLength": 8, "asn": "AS65530"},
            {"prefix": "2001:db8::/32", "maxLength": 48, "asn": "AS65531"},
        ]
    }
    with patch.object(client, "_get", AsyncMock(return_value=mock_vrps)):
        roas = await client.get_vrps()
        assert len(roas) == 2
        assert roas[0].prefix == "10.0.0.0/8"
        assert roas[0].origin_asn == 65530
        assert roas[0].max_length == 8
        assert roas[1].prefix == "2001:db8::/32"


@pytest.mark.asyncio
async def test_check_health_returns_true_when_ok():
    client = RoutinatorClient("http://localhost:9556")
    with patch.object(client, "_get", AsyncMock(return_value={})):
        assert await client.check_health() is True


@pytest.mark.asyncio
async def test_check_health_returns_false_on_error():
    client = RoutinatorClient("http://localhost:9556")
    with patch.object(client, "_get", AsyncMock(side_effect=Exception("Error"))):
        assert await client.check_health() is False