import asyncio
import logging
import re
import ipaddress
from typing import List, Tuple

log = logging.getLogger(__name__)


class IRRdError(Exception):
    pass


class IRRdTimeoutError(IRRdError):
    pass


class IRRdProtocolError(IRRdError):
    pass


PREFIX_WITHOUT_LEN_RE = re.compile(
    r"^(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})(?:\s+\d+\s+\d+\s+\d+\s+\d+)?$"
)
IPV6_ADDR_RE = re.compile(r"^([0-9a-fA-F:]+)$")


def _classful_to_cidr(prefix: str) -> str:
    m = PREFIX_WITHOUT_LEN_RE.match(prefix)
    if not m:
        return prefix
    first_octet = int(m.group(1).split(".")[0])
    if first_octet < 128:
        plen = 8
    elif first_octet < 192:
        plen = 16
    else:
        plen = 24
    return f"{m.group(1)}/{plen}"


def _compress_ipv6(prefix: str) -> str:
    parts = prefix.split("/")
    if len(parts) != 2:
        return prefix
    try:
        addr = ipaddress.IPv6Address(parts[0])
        return f"{addr.compressed}/{parts[1]}"
    except ipaddress.AddressValueError:
        return prefix


class IRRdClient:
    def __init__(self, host: str, port: int = 43, name: str = ""):
        self.host = host
        self.port = port
        self.name = name or host
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._connect_timeout = 15
        self._command_timeout = 10
        self._source: str | None = None

    async def connect(self):
        try:
            self._reader, self._writer = await asyncio.wait_for(
                asyncio.open_connection(self.host, self.port),
                timeout=self._connect_timeout,
            )
            log.debug("Connected to %s (%s:%d)", self.name, self.host, self.port)
        except asyncio.TimeoutError:
            raise IRRdTimeoutError(f"Connection timeout to {self.name} ({self.host}:{self.port})")

    async def disconnect(self):
        if self._writer:
            self._writer.close()
            try:
                await self._writer.wait_closed()
            except Exception:
                pass
            self._reader = None
            self._writer = None

    async def set_source(self, source: str):
        self._source = source
        await self._send(f"!s{source}")

    async def _send(self, command: str):
        if not self._writer:
            raise IRRdError("Not connected")
        data = (command + "\n").encode()
        self._writer.write(data)
        await self._writer.drain()

    async def _readline(self) -> str:
        if not self._reader:
            raise IRRdError("Not connected")
        try:
            line_bytes = await asyncio.wait_for(self._reader.readline(), timeout=self._command_timeout)
        except asyncio.TimeoutError:
            raise IRRdTimeoutError(f"Read timeout on {self.name}")
        return line_bytes.decode("utf-8", errors="replace").rstrip("\r\n")

    async def _read_response(self) -> Tuple[str, List[str]]:
        lines: List[str] = []
        code = ""
        while True:
            line = await self._readline()
            if not line:
                # EOF reached without termination marker
                break
            code = line[0] if line else ""
            if code == "A":
                rest = line[1:].strip()
                if rest:
                    lines.append(rest)
            elif code == "D":
                raise IRRdProtocolError(f"IRRd error: {line[1:].strip()}")
            elif code == "F":
                raise IRRdProtocolError(f"IRRd failure: {line[1:].strip()}")
            elif code == "C":
                rest = line[1:].strip()
                if rest:
                    lines.append(rest)
            elif code == "E":
                break
            else:
                lines.append(line.strip())
        return code, lines

    async def get_routes_v4(self, asn: int) -> List[str]:
        if self._source:
            await self.set_source(self._source)
        await self._send(f"!gAS{asn}")
        _, lines = await self._read_response()
        prefixes = []
        for line in lines:
            p = _classful_to_cidr(line)
            if "/" in p:
                prefixes.append(p)
        return prefixes

    async def get_routes_v6(self, asn: int) -> List[str]:
        if self._source:
            await self.set_source(self._source)
        await self._send(f"!6AS{asn}")
        _, lines = await self._read_response()
        prefixes = []
        for line in lines:
            p = _compress_ipv6(line)
            if "/" in p:
                prefixes.append(p)
        return prefixes

    async def get_set_members(self, set_name: str) -> List[str]:
        if self._source:
            await self.set_source(self._source)
        await self._send(f"!i{set_name},1")
        _, lines = await self._read_response()
        members = []
        for line in lines:
            parts = line.split()
            if parts:
                members.append(parts[0])
        return members

    async def __aenter__(self):
        await self.connect()
        return self

    async def __aexit__(self, *args):
        await self.disconnect()