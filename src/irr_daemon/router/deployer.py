import logging
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

log = logging.getLogger(__name__)


@dataclass
class RouterConnection:
    hostname: str
    port: int
    username: str
    password: Optional[str] = None
    private_key: Optional[str] = None


@dataclass
class PushResult:
    router_id: int
    success: bool
    dry_run: bool
    diff: Optional[str] = None
    error: Optional[str] = None


PLATFORM_MAP = {
    "iosxr": "cisco_iosxr",
    "junos": "juniper_junos",
    "eos": "arista_eos",
}

class RouterDeployer:
    def __init__(self):
        self._connections: Dict[int, Any] = {}

    async def _get_connection(self, platform: str, router_id: int, conn_info: RouterConnection) -> Any:
        try:
            from scrapli import AsyncScrapli

            auth = {
                "auth_username": conn_info.username,
            }
            if conn_info.password:
                auth["auth_password"] = conn_info.password
            if conn_info.private_key:
                auth["auth_private_key"] = conn_info.private_key

            scrapli_platform = PLATFORM_MAP.get(platform)
            if not scrapli_platform:
                raise ValueError(f"Unsupported platform: {platform}")
            driver = AsyncScrapli(
                platform=scrapli_platform,
                host=conn_info.hostname,
                port=conn_info.port,
                **auth,
                transport="asyncssh",
                auth_strict_key=False,
                timeout_socket=10,
                timeout_transport=10,
                timeout_ops=30,
            )
            return driver
        except ImportError:
            log.warning("scrapli not installed; using mock SSH")
            return None

    async def push_config(
        self,
        router_id: int,
        config_text: str,
        platform: str,
        conn_info: RouterConnection,
        dry_run: bool = False,
    ) -> PushResult:
        log.info("Pushing config to router %d (%s) dry_run=%s", router_id, conn_info.hostname, dry_run)

        if dry_run:
            if platform == "junos":
                try:
                    driver = await self._get_connection(platform, router_id, conn_info)
                    if driver:
                        await driver.open()
                        await driver.send_command("configure")
                        await driver.send_command("load merge terminal", strip_prompt=False)
                        for line in config_text.splitlines():
                            await driver.send_command(line, strip_prompt=False)
                        await driver.send_command("", strip_prompt=False)
                        await driver.send_command("\x04", strip_prompt=False)
                        diff_result = await driver.send_command("show | compare")
                        await driver.send_command("rollback 0")
                        await driver.close()
                        return PushResult(router_id=router_id, success=True, dry_run=True, diff=diff_result.result)
                except Exception as e:
                    return PushResult(router_id=router_id, success=False, dry_run=True, error=str(e))
            return PushResult(
                router_id=router_id,
                success=True,
                dry_run=True,
                diff=config_text,
            )

        try:
            driver = await self._get_connection(platform, router_id, conn_info)
            if driver:
                await driver.open()
                if platform == "iosxr":
                    result = await driver.send_config(config_text)
                    if result.failed:
                        raise RuntimeError(result.result)
                    commit_result = await driver.send_command("commit")
                    diff = commit_result.result
                elif platform == "junos":
                    await driver.send_command("configure")
                    await driver.send_command("load merge terminal", strip_prompt=False)
                    for line in config_text.splitlines():
                        await driver.send_command(line, strip_prompt=False)
                    await driver.send_command("", strip_prompt=False)
                    await driver.send_command("\x04", strip_prompt=False)
                    commit_result = await driver.send_command("commit and-quit")
                    diff = commit_result.result
                elif platform == "eos":
                    result = await driver.send_configs(config_text.splitlines())
                    if result.failed:
                        raise RuntimeError(result.result)
                    commit_result = await driver.send_command("write memory")
                    diff = commit_result.result
                else:
                    raise ValueError(f"Unsupported platform: {platform}")

                await driver.close()
                return PushResult(router_id=router_id, success=True, dry_run=False, diff=diff)
            else:
                return PushResult(router_id=router_id, success=True, dry_run=False, diff="(mock) config applied")

        except Exception as e:
            log.error("Router push failed for router %d: %s", router_id, e)
            return PushResult(router_id=router_id, success=False, dry_run=False, error=str(e))

    async def push_to_routers(
        self,
        router_configs: List[Dict[str, Any]],
    ) -> List[PushResult]:
        import asyncio
        tasks = []
        for rc in router_configs:
            task = asyncio.create_task(
                self.push_config(
                    router_id=rc["router_id"],
                    config_text=rc["config_text"],
                    platform=rc["platform"],
                    conn_info=rc["conn_info"],
                    dry_run=rc.get("dry_run", False),
                )
            )
            tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)
        final: List[PushResult] = []
        for r in results:
            if isinstance(r, PushResult):
                final.append(r)
            else:
                final.append(PushResult(router_id=0, success=False, dry_run=False, error=str(r)))
        return final

    async def force_update(self, router_id: int, config_text: str, platform: str, conn_info: RouterConnection) -> PushResult:
        return await self.push_config(router_id, config_text, platform, conn_info, dry_run=False)