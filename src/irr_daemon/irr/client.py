import asyncio
import logging
import re
import ipaddress
from typing import List, Optional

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
            await self._send("!!")
            try:
                greeting = await self._read_response()
                log.debug("IRRd %s greeting: %s", self.name, greeting)
            except IRRdTimeoutError:
                log.debug("IRRd %s: no greeting for !! (multi-query enabled silently)", self.name)
        except asyncio.TimeoutError:
            raise IRRdTimeoutError(f"Connection timeout to {self.name} ({self.host}:{self.port})")

    async def disconnect(self):
        if self._writer:
            try:
                await self._send("!q")
            except Exception:
                pass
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
        await self._read_response()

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
            line_bytes = await asyncio.wait_for(
                self._reader.readline(), timeout=self._command_timeout
            )
        except asyncio.TimeoutError:
            raise IRRdTimeoutError(f"Read timeout on {self.name}")
        return line_bytes.decode("utf-8", errors="replace").rstrip("\r\n")

    async def _read_response(self) -> Optional[str]:
        header = await self._readline()
        if not header:
            return None

        code = header[0]

        if code == "A":
            try:
                byte_count = int(header[1:])
            except ValueError:
                log.warning("IRRd %s: malformed A header: %s", self.name, header)
                return None
            data = b""
            while len(data) < byte_count:
                chunk = await asyncio.wait_for(
                    self._reader.read(byte_count - len(data)),
                    timeout=self._command_timeout,
                )
                if not chunk:
                    break
                data += chunk
            footer = await self._readline()
            if footer != "C":
                log.warning(
                    "IRRd %s: expected 'C' footer after data, got '%s'",
                    self.name, footer,
                )
            return data.decode("utf-8", errors="replace")
        elif code == "C":
            return ""
        elif code == "D":
            return None
        elif code == "E":
            return ""
        elif code == "F":
            raise IRRdProtocolError(f"IRRd failure on {self.name}: {header[1:].strip()}")
        else:
            log.warning("IRRd %s: unexpected response header: %s", self.name, header)
            return None

    async def get_routes_v4(self, asn: int) -> List[str]:
        await self._send(f"!gAS{asn}")
        data = await self._read_response()
        if not data:
            return []
        prefixes = data.strip().split()
        result = []
        for p in prefixes:
            fixed = _classful_to_cidr(p)
            if "/" in fixed:
                result.append(fixed)
        return result

    async def get_routes_v6(self, asn: int) -> List[str]:
        await self._send(f"!6AS{asn}")
        data = await self._read_response()
        if not data:
            return []
        prefixes = data.strip().split()
        result = []
        for p in prefixes:
            compressed = _compress_ipv6(p)
            if "/" in compressed:
                result.append(compressed)
        return result

    async def get_set_members(self, set_name: str) -> List[str]:
        await self._send(f"!i{set_name},1")
        data = await self._read_response()
        if not data:
            return []
        members = data.strip().split()
        return members

    async def __aenter__(self):
        await self.connect()
        return self

    async def __aexit__(self, *args):
        await self.disconnect()
