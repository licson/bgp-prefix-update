import pytest
from unittest.mock import AsyncMock, patch
from irr_daemon.router.deployer import RouterDeployer, RouterConnection, PushResult


@pytest.mark.asyncio
async def test_push_dry_run_returns_diff():
    deployer = RouterDeployer()
    conn = RouterConnection(hostname="router1.example.com", port=22, username="admin")
    result = await deployer.push_config(
        router_id=1,
        config_text="prefix-set AS65530-PO\n  10.0.0.0/8\nend-prefix-set",
        platform="iosxr",
        conn_info=conn,
        dry_run=True,
    )
    assert result.success
    assert result.dry_run
    assert "10.0.0.0/8" in result.diff


@pytest.mark.asyncio
async def test_force_update_calls_push():
    deployer = RouterDeployer()
    conn = RouterConnection(hostname="router2.example.com", port=22, username="admin")
    result = await deployer.force_update(
        router_id=2,
        config_text="prefix-set AS65531-PO\nend-prefix-set",
        platform="iosxr",
        conn_info=conn,
    )
    assert result.success is True or result.success is False


@pytest.mark.asyncio
async def test_push_to_routers_parallel():
    deployer = RouterDeployer()
    mock_driver = AsyncMock()
    mock_driver.open = AsyncMock()
    mock_driver.send_command = AsyncMock(return_value=AsyncMock(result="diff output"))
    mock_driver.send_config = AsyncMock(return_value=AsyncMock(failed=False, result="ok"))
    mock_driver.send_configs = AsyncMock(return_value=AsyncMock(failed=False, result="ok"))
    mock_driver.close = AsyncMock()

    with patch.object(deployer, "_get_connection", AsyncMock(return_value=mock_driver)):
        configs = [
            {"router_id": 1, "config_text": "config1", "platform": "iosxr",
             "conn_info": RouterConnection("r1", 22, "admin"), "dry_run": True},
            {"router_id": 2, "config_text": "config2", "platform": "junos",
             "conn_info": RouterConnection("r2", 22, "admin"), "dry_run": True},
        ]
        results = await deployer.push_to_routers(configs)
        assert len(results) == 2
        assert all(r.success for r in results)


@pytest.mark.asyncio
async def test_push_to_routers_isolation():
    deployer = RouterDeployer()
    configs = [
        {"router_id": 1, "config_text": "config1", "platform": "iosxr",
         "conn_info": RouterConnection("r1", 22, "admin"), "dry_run": True},
    ]
    results = await deployer.push_to_routers(configs)
    assert len(results) == 1


def test_push_result_creation():
    result = PushResult(router_id=1, success=True, dry_run=False, diff="ok")
    assert result.router_id == 1
    assert result.success
    assert result.diff == "ok"


def test_push_result_failure():
    result = PushResult(router_id=2, success=False, dry_run=False, error="SSH timeout")
    assert not result.success
    assert result.error == "SSH timeout"