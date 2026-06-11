import asyncio
import logging
import re
from typing import Optional, List, Dict, Any, Set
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
    stale_count: int = 0
    stale_names: Optional[List[str]] = None


PLATFORM_MAP = {
    "iosxr": "cisco_iosxr",
    "junos": "juniper_junos",
    "eos": "arista_eos",
}

DISCOVERY_COMMANDS = {
    "iosxr": "sh run | include prefix-set | include AS[0-9]+-PO | utility no-more",
    "junos": "show configuration policy-options | grep policy-statement | match AS[0-9]+-PO | no-more",
    "eos": "sh run | include (ip|ipv6) prefix-list AS[0-9]+-PO",
}

DISCOVERY_PATTERNS = {
    "iosxr": re.compile(r"prefix-set\s+(AS\d+-PO(?:-v6)?)"),
    "junos": re.compile(r"policy-statement\s+(AS\d+-PO(?:-v6)?)\s\{"),
    "eos": re.compile(r"(?:ip|ipv6)\s+prefix-list\s+(AS\d+-PO(?:-v6)?)"),
}

STALE_REMOVAL_TEMPLATES = {
    "iosxr": lambda name: f"no prefix-set {name}",
    "junos": lambda name: f"delete policy-options policy-statement {name}",
    "eos": lambda name: f"no {'ipv6' if name.endswith('-v6') else 'ip'} prefix-list {name}",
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

            extra = {}
            if platform == "junos":
                async def _junos_on_open(conn):
                    # Root login drops into FreeBSD shell; send 'cli' to enter Junos CLI
                    await conn.channel.send_input(channel_input="cli")
                    await conn.acquire_priv(desired_priv=conn.default_desired_privilege_level)
                    await conn.send_command(command="set cli screen-length 0")
                    await conn.send_command(command="set cli screen-width 511")
                    await conn.send_command(command="set cli complete-on-space off")

                async def _junos_on_close(conn):
                    # Just send exit; don't acquire_priv since we may have already
                    # exited config mode via commit and-quit
                    conn.channel.write(channel_input="exit")
                    conn.channel.send_return()

                extra["on_open"] = _junos_on_open
                extra["on_close"] = _junos_on_close

            driver = AsyncScrapli(
                platform=scrapli_platform,
                host=conn_info.hostname,
                port=conn_info.port,
                **auth,
                transport="asyncssh",
                auth_strict_key=False,
                timeout_socket=10,
                timeout_transport=120 if platform == "junos" else 10,
                timeout_ops=120 if platform == "junos" else 30,
                **extra,
            )
            return driver
        except ImportError:
            log.warning("scrapli not installed; using mock SSH")
            return None

    async def _run_command(self, platform: str, driver: Any, command: str) -> str:
        try:
            result = await driver.send_command(command)
            return result.result if hasattr(result, "result") else str(result)
        except Exception as e:
            log.warning("Command failed on %s: %s", platform, e)
            return ""

    async def discover_prefix_lists(self, platform: str, conn_info: RouterConnection) -> Set[str]:
        """SSH to a router, run the platform-specific show command, and return discovered prefix list names."""
        names: Set[str] = set()
        try:
            driver = await self._get_connection(platform, 0, conn_info)
            if not driver:
                return names
            await driver.open()
            command = DISCOVERY_COMMANDS.get(platform)
            if not command:
                log.warning("No discovery command for platform %s", platform)
                await driver.close()
                return names
            output = await self._run_command(platform, driver, command)
            pattern = DISCOVERY_PATTERNS.get(platform)
            if pattern:
                for match in pattern.finditer(output):
                    names.add(match.group(1))
            await driver.close()
        except Exception as e:
            log.error("Prefix list discovery failed for %s: %s", conn_info.hostname, e)
            raise
        return names

    @staticmethod
    def generate_stale_removal_block(platform: str, stale_names: Set[str]) -> str:
        lines = []
        tmpl = STALE_REMOVAL_TEMPLATES.get(platform)
        if not tmpl:
            return ""
        for name in sorted(stale_names):
            lines.append(tmpl(name))
        return "\n".join(lines)

    async def push_config_with_cleanup(
        self,
        router_id: int,
        config_text: str,
        platform: str,
        conn_info: RouterConnection,
        expected_names: Set[str],
        dry_run: bool = False,
    ) -> PushResult:
        """Push config with stale prefix list cleanup in a single SSH session."""
        log.info("Pushing config with cleanup to router %d (%s) dry_run=%s", router_id, conn_info.hostname, dry_run)

        if dry_run:
            return PushResult(
                router_id=router_id,
                success=True,
                dry_run=True,
                diff=config_text,
            )

        stale_names: Set[str] = set()
        try:
            driver = await self._get_connection(platform, router_id, conn_info)
            if not driver:
                return PushResult(
                    router_id=router_id, success=True, dry_run=False,
                    diff="(mock) config applied",
                )

            await driver.open()

            command = DISCOVERY_COMMANDS.get(platform)
            if command:
                output = await self._run_command(platform, driver, command)
                pattern = DISCOVERY_PATTERNS.get(platform)
                if pattern:
                    discovered = {m.group(1) for m in pattern.finditer(output)}
                    stale_names = discovered - expected_names

            removal_block = self.generate_stale_removal_block(platform, stale_names)
            combined_config = removal_block + "\n" + config_text if removal_block else config_text

            if platform == "iosxr":
                result = await driver.send_configs(combined_config.splitlines())
                if result.failed:
                    raise RuntimeError(result.result)
                commit_result = await driver.send_configs(["commit"])
                if commit_result.failed:
                    raise RuntimeError(commit_result.result)
                diff = commit_result.result
            elif platform == "junos":
                await driver.send_command("configure")

                for line in removal_block.splitlines():
                    driver.channel.write(channel_input=line)
                    driver.channel.send_return()
                    await asyncio.sleep(0.05)
                if removal_block:
                    rem_output = await driver.channel._read_until_prompt()
                    rem_text = rem_output.decode()
                    if "error:" in rem_text:
                        log.error("JunOS removal errors for router %d: %s", router_id, rem_text[:500])
                        raise RuntimeError(f"JunOS config removal failed: {rem_text[:200]}")

                if config_text:
                    driver.channel.write(channel_input="load merge terminal")
                    driver.channel.send_return()
                    await asyncio.sleep(0.5)
                    chunk_size = 16384
                    for i in range(0, len(config_text), chunk_size):
                        driver.channel.write(channel_input=config_text[i:i + chunk_size])
                        await asyncio.sleep(0.1)
                    driver.channel.write(channel_input="\x04")
                    load_output = await driver.channel._read_until_prompt()
                    load_text = load_output.decode()
                    if "error:" in load_text:
                        log.error("JunOS load errors for router %d: %s", router_id, load_text[:500])
                        raise RuntimeError(f"JunOS config load failed: {load_text[:200]}")

                driver.channel.write(channel_input="commit and-quit")
                driver.channel.send_return()
                commit_output = await driver.channel._read_until_prompt()
                commit_text = commit_output.decode()
                if "error:" in commit_text:
                    log.error("JunOS commit errors for router %d: %s", router_id, commit_text[:500])
                    raise RuntimeError(f"JunOS commit failed: {commit_text[:200]}")
                diff = commit_text
            elif platform == "eos":
                result = await driver.send_configs(combined_config.splitlines(), eager=True)
                if result.failed:
                    raise RuntimeError(result.result)
                commit_result = await driver.send_command("write memory")
                diff = commit_result.result
            else:
                raise ValueError(f"Unsupported platform: {platform}")

            await driver.close()
            return PushResult(
                router_id=router_id, success=True, dry_run=False, diff=diff,
                stale_count=len(stale_names), stale_names=list(stale_names) if stale_names else None,
            )

        except Exception as e:
            log.error("Router push with cleanup failed for router %d: %s", router_id, e)
            return PushResult(
                router_id=router_id, success=False, dry_run=False, error=str(e),
                stale_count=len(stale_names),
            )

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
                    result = await driver.send_configs(config_text.splitlines())
                    if result.failed:
                        raise RuntimeError(result.result)
                    commit_result = await driver.send_configs(["commit"])
                    if commit_result.failed:
                        raise RuntimeError(commit_result.result)
                    diff = commit_result.result
                elif platform == "junos":
                    await driver.send_command("configure")
                    if config_text:
                        driver.channel.write(channel_input="load merge terminal")
                        driver.channel.send_return()
                        await asyncio.sleep(0.5)
                        chunk_size = 16384
                        for i in range(0, len(config_text), chunk_size):
                            driver.channel.write(channel_input=config_text[i:i + chunk_size])
                            await asyncio.sleep(0.1)
                        driver.channel.write(channel_input="\x04")
                        load_output = await driver.channel._read_until_prompt()
                        load_text = load_output.decode()
                        if "error:" in load_text:
                            log.error("JunOS load errors for router %d: %s", router_id, load_text[:500])
                            raise RuntimeError(f"JunOS config load failed: {load_text[:200]}")
                    driver.channel.write(channel_input="commit and-quit")
                    driver.channel.send_return()
                    commit_output = await driver.channel._read_until_prompt()
                    commit_text = commit_output.decode()
                    if "error:" in commit_text:
                        log.error("JunOS commit errors for router %d: %s", router_id, commit_text[:500])
                        raise RuntimeError(f"JunOS commit failed: {commit_text[:200]}")
                    diff = commit_text
                elif platform == "eos":
                    result = await driver.send_configs(config_text.splitlines(), eager=True)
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