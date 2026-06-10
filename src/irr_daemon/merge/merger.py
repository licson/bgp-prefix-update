import asyncio
import logging
from typing import List, Dict, Tuple, Set, Optional
from dataclasses import dataclass, field
import ipaddress

import httpx

from irr_daemon.irr.fetcher import FetchedPrefix
from irr_daemon.rpki.client import RPKIValidation, RoutinatorClient, RoutinatorUnavailable

log = logging.getLogger(__name__)


BOGON_V4_URL = "https://www.team-cymru.org/Services/Bogons/fullbogons-ipv4.txt"
BOGON_V6_URL = "https://www.team-cymru.org/Services/Bogons/fullbogons-ipv6.txt"


@dataclass
class MergedPrefix:
    prefix: str
    origin_asn: int
    ip_version: int
    irr_sources: Set[str] = field(default_factory=set)
    rpki_status: Optional[str] = None
    is_rpki_only: bool = False
    drop_reason: Optional[str] = None


class PrefixMerger:
    def __init__(
        self,
        routinator_client: RoutinatorClient,
        bogon_prefixes: Optional[Set[str]] = None,
        exclusions: Optional[Set[str]] = None,
        asn_exclusions: Optional[Set[int]] = None,
        max_prefix_length_v4: int = 24,
        max_prefix_length_v6: int = 48,
    ):
        self.routinator_client = routinator_client
        self.bogon_prefixes = bogon_prefixes or set()
        self.exclusions = exclusions or set()
        self.asn_exclusions = asn_exclusions or set()
        self.max_prefix_length_v4 = max_prefix_length_v4
        self.max_prefix_length_v6 = max_prefix_length_v6

    @staticmethod
    async def fetch_bogon_list(url: str) -> List[str]:
        prefixes = []
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                r = await client.get(url)
                r.raise_for_status()
                for line in r.text.splitlines():
                    line = line.strip()
                    if line and not line.startswith("#"):
                        prefixes.append(line)
        except Exception as e:
            log.warning("Bogon fetch failed from %s: %s", url, e)
            raise
        return prefixes

    async def sync_bogon_lists(self) -> List[str]:
        v4_task = self.fetch_bogon_list(BOGON_V4_URL)
        v6_task = self.fetch_bogon_list(BOGON_V6_URL)
        v4, v6 = await asyncio.gather(v4_task, v6_task, return_exceptions=True)
        results = []
        if isinstance(v4, Exception):
            log.warning("IPv4 bogon sync failed: %s", v4)
        else:
            results.extend(v4)
        if isinstance(v6, Exception):
            log.warning("IPv6 bogon sync failed: %s", v6)
        else:
            results.extend(v6)
        return results

    def _is_bogon(self, prefix: str) -> bool:
        return prefix in self.bogon_prefixes

    def _is_excluded(self, prefix: str) -> bool:
        return prefix in self.exclusions

    def _is_asn_excluded(self, origin_asn: int) -> bool:
        return origin_asn in self.asn_exclusions

    def _exceeds_max_length(self, prefix: str, ip_version: int) -> bool:
        parts = prefix.split("/")
        if len(parts) != 2:
            return False
        try:
            plen = int(parts[1])
        except ValueError:
            return False
        if ip_version == 4:
            return plen > self.max_prefix_length_v4
        return plen > self.max_prefix_length_v6

    async def merge(
        self,
        fetched_prefixes: List[FetchedPrefix],
        as_set_member_asns: Optional[Set[int]] = None,
    ) -> List[MergedPrefix]:
        rpki_map: Dict[Tuple[str, int], str] = {}
        rpki_only_map: Dict[Tuple[str, int], MergedPrefix] = {}

        try:
            vrps = await self.routinator_client.get_vrps()
            for vrp in vrps:
                key = (vrp.prefix, vrp.origin_asn)
                ip_version = 4 if "." in vrp.prefix else 6
                rpki_only_map[key] = MergedPrefix(
                    prefix=vrp.prefix,
                    origin_asn=vrp.origin_asn,
                    ip_version=ip_version,
                    rpki_status="Valid",
                    is_rpki_only=True,
                )

            irr_asns = set(fp.origin_asn for fp in fetched_prefixes)
            scoped_asns = irr_asns | (as_set_member_asns or set())

            batch_items = [(fp.prefix, fp.origin_asn) for fp in fetched_prefixes]
            validations = await self.routinator_client.validate_prefixes_batch(batch_items)
            for v in validations:
                rpki_map[(v.prefix, v.origin_asn)] = v.status

            rpki_only_map = {
                k: v for k, v in rpki_only_map.items()
                if k[1] in scoped_asns
            }
        except RoutinatorUnavailable:
            log.warning("Routinator unavailable; proceeding with IRR-only mode")

        results: Dict[Tuple[str, int], MergedPrefix] = {}

        for fp in fetched_prefixes:
            key = (fp.prefix, fp.origin_asn)
            rpki_status = rpki_map.get(key)

            if rpki_status == "Invalid":
                if key in results:
                    results[key].irr_sources.update(fp.irr_sources)
                else:
                    results[key] = MergedPrefix(
                        prefix=fp.prefix,
                        origin_asn=fp.origin_asn,
                        ip_version=fp.ip_version,
                        irr_sources=set(fp.irr_sources),
                        rpki_status="Invalid",
                        drop_reason="RPKI Invalid",
                    )
                continue

            if self._is_bogon(fp.prefix):
                if key in results:
                    results[key].irr_sources.update(fp.irr_sources)
                else:
                    results[key] = MergedPrefix(
                        prefix=fp.prefix,
                        origin_asn=fp.origin_asn,
                        ip_version=fp.ip_version,
                        irr_sources=set(fp.irr_sources),
                        rpki_status=rpki_status,
                        drop_reason="bogon",
                    )
                continue

            if self._is_asn_excluded(fp.origin_asn):
                if key in results:
                    results[key].irr_sources.update(fp.irr_sources)
                else:
                    results[key] = MergedPrefix(
                        prefix=fp.prefix,
                        origin_asn=fp.origin_asn,
                        ip_version=fp.ip_version,
                        irr_sources=set(fp.irr_sources),
                        rpki_status=rpki_status,
                        drop_reason="asn excluded",
                    )
                continue

            if self._is_excluded(fp.prefix):
                if key in results:
                    results[key].irr_sources.update(fp.irr_sources)
                else:
                    results[key] = MergedPrefix(
                        prefix=fp.prefix,
                        origin_asn=fp.origin_asn,
                        ip_version=fp.ip_version,
                        irr_sources=set(fp.irr_sources),
                        rpki_status=rpki_status,
                        drop_reason="excluded",
                    )
                continue

            if self._exceeds_max_length(fp.prefix, fp.ip_version):
                if key in results:
                    results[key].irr_sources.update(fp.irr_sources)
                else:
                    results[key] = MergedPrefix(
                        prefix=fp.prefix,
                        origin_asn=fp.origin_asn,
                        ip_version=fp.ip_version,
                        irr_sources=set(fp.irr_sources),
                        rpki_status=rpki_status,
                        drop_reason="exceeds max prefix length",
                    )
                continue

            if key in results:
                results[key].irr_sources.update(fp.irr_sources)
                if rpki_status:
                    results[key].rpki_status = rpki_status
            else:
                results[key] = MergedPrefix(
                    prefix=fp.prefix,
                    origin_asn=fp.origin_asn,
                    ip_version=fp.ip_version,
                    irr_sources=set(fp.irr_sources),
                    rpki_status=rpki_status,
                    is_rpki_only=False,
                )

        for key, mp in rpki_only_map.items():
            if key not in results:
                if self._is_asn_excluded(mp.origin_asn):
                    mp.drop_reason = "asn excluded"
                results[key] = mp

        return list(results.values())

    def get_dropped(self, merged: List[MergedPrefix]) -> List[MergedPrefix]:
        return [m for m in merged if m.drop_reason is not None]

    def get_valid(self, merged: List[MergedPrefix]) -> List[MergedPrefix]:
        return [m for m in merged if m.drop_reason is None]
