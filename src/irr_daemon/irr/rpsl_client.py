import asyncio
import logging
from typing import Dict, List, Tuple

log = logging.getLogger(__name__)


class RPSLError(Exception):
    pass


class RPSLTimeoutError(RPSLError):
    pass


class RPSLWhoisClient:
    def __init__(self, host: str, port: int = 43, name: str = ""):
        self.host = host
        self.port = port
        self.name = name or host
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._connect_timeout = 15
        self._command_timeout = 10
        self._route_cache: Dict[int, Tuple[List[str], List[str]]] = {}

    async def connect(self):
        try:
            self._reader, self._writer = await asyncio.wait_for(
                asyncio.open_connection(self.host, self.port),
                timeout=self._connect_timeout,
            )
            log.debug("Connected to %s (%s:%d)", self.name, self.host, self.port)
        except asyncio.TimeoutError:
            raise RPSLTimeoutError(f"Connection timeout to {self.name} ({self.host}:{self.port})")

    async def disconnect(self):
        if self._writer:
            self._writer.close()
            try:
                await self._writer.wait_closed()
            except Exception:
                pass
            self._reader = None
            self._writer = None

    async def _send_query(self, query: str) -> str:
        if not self._writer:
            raise RPSLError("Not connected")
        data = (query + "\n").encode()
        self._writer.write(data)
        await self._writer.drain()

        lines = []
        while True:
            try:
                line_bytes = await asyncio.wait_for(
                    self._reader.readline(), timeout=self._command_timeout
                )
                if not line_bytes:
                    break
                line = line_bytes.decode("utf-8", errors="replace").rstrip("\r\n")
                lines.append(line)
            except asyncio.TimeoutError:
                break

        return "\n".join(lines)

    async def _query_routes(self, asn: int) -> Tuple[List[str], List[str]]:
        if asn in self._route_cache:
            return self._route_cache[asn]

        await self.connect()
        response = await self._send_query(f"-i origin AS{asn}")
        await self.disconnect()

        v4: List[str] = []
        v6: List[str] = []

        for line in response.split("\n"):
            if line.startswith("%"):
                continue
            if line.startswith("route:"):
                prefix = line[6:].strip()
                if prefix:
                    v4.append(prefix)
            elif line.startswith("route6:"):
                prefix = line[7:].strip()
                if prefix:
                    v6.append(prefix)

        self._route_cache[asn] = (v4, v6)
        return v4, v6

    async def get_routes_v4(self, asn: int) -> List[str]:
        v4, _ = await self._query_routes(asn)
        return v4

    async def get_routes_v6(self, asn: int) -> List[str]:
        _, v6 = await self._query_routes(asn)
        return v6

    async def get_set_members(self, set_name: str) -> List[str]:
        await self.connect()
        response = await self._send_query(set_name)
        await self.disconnect()

        in_as_set = False
        for line in response.split("\n"):
            if line.startswith("%"):
                if "ERROR" in line:
                    return []
                continue
            if line.startswith("as-set:"):
                in_as_set = True
                continue
            if in_as_set and line.startswith("members:"):
                members_str = line[8:].strip()
                members = [m.strip() for m in members_str.split(",") if m.strip()]
                return members
            if in_as_set and line.strip() == "":
                in_as_set = False

        return []

    async def __aenter__(self):
        await self.connect()
        return self

    async def __aexit__(self, *args):
        await self.disconnect()