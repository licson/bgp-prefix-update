import asyncio
import logging
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Set

from irr_daemon.irr.client import IRRdClient
from irr_daemon.irr.rpsl_client import RPSLWhoisClient

log = logging.getLogger(__name__)


@dataclass
class IRRServerConfig:
    host: str
    port: int = 43
    protocol: str = "irrd"


IRR_DATABASES: Dict[str, IRRServerConfig] = {
    "AfriNIC": IRRServerConfig(host="whois.afrinic.net", port=43, protocol="rpsl_whois"),
    "ALTDB":   IRRServerConfig(host="whois.altdb.net", port=43, protocol="irrd"),
    "APNIC":   IRRServerConfig(host="whois.apnic.net", port=43, protocol="rpsl_whois"),
    "ARIN":    IRRServerConfig(host="rr.arin.net", port=43, protocol="irrd"),
    "NTTCOM":  IRRServerConfig(host="rr.ntt.net", port=43, protocol="irrd"),
    "LACNIC":  IRRServerConfig(host="irr.lacnic.net", port=43, protocol="rpsl_whois"),
    "RADB":    IRRServerConfig(host="whois.radb.net", port=43, protocol="irrd"),
    "RIPE":    IRRServerConfig(host="whois.ripe.net", port=43, protocol="rpsl_whois"),
}


@dataclass
class FetchedPrefix:
    prefix: str
    origin_asn: int
    ip_version: int
    irr_sources: Set[str] = field(default_factory=set)


@dataclass
class FetchResult:
    asn: int
    prefixes: List[FetchedPrefix]
    errors: List[str] = field(default_factory=list)
    db_results: int = 0
    unreachable_dbs: List[str] = field(default_factory=list)
    as_set_member_asns: Set[int] = field(default_factory=set)


class IRRFetcher:
    def __init__(self, db_overrides: Optional[Dict[str, List[str]]] = None):
        self.db_overrides = db_overrides or {}
        self._response_cache: Dict[str, List[str]] = {}
        self.max_recursion = 20
        self.per_db_timeout = 10

    def _get_db_list(self, asn: int) -> List[str]:
        asn_key = str(asn)
        if asn_key in self.db_overrides:
            return self.db_overrides[asn_key]
        return list(IRR_DATABASES.keys())

    def _cache_key(self, db_name: str, query_type: str, arg: str) -> str:
        return f"{db_name}:{query_type}:{arg}"

    async def _cached_get_routes_v4(self, client, db_name: str, asn: int) -> List[str]:
        key = self._cache_key(db_name, "v4", str(asn))
        if key in self._response_cache:
            return self._response_cache[key]
        result = await client.get_routes_v4(asn)
        self._response_cache[key] = result
        return result

    async def _cached_get_routes_v6(self, client, db_name: str, asn: int) -> List[str]:
        key = self._cache_key(db_name, "v6", str(asn))
        if key in self._response_cache:
            return self._response_cache[key]
        result = await client.get_routes_v6(asn)
        self._response_cache[key] = result
        return result

    async def _query_single_db(
        self, db_name: str, asn: int, as_set: Optional[str]
    ) -> Tuple[str, List[FetchedPrefix], List[str], Set[int]]:
        config = IRR_DATABASES[db_name]
        errors: List[str] = []
        prefixes_dict: Dict[Tuple[str, int], FetchedPrefix] = {}
        visited_sets: Set[str] = set()
        as_set_member_asns: Set[int] = set()

        try:
            if config.protocol == "irrd":
                v4, v6, members = await self._query_irrd(db_name, config, asn, as_set, visited_sets, as_set_member_asns)
            else:
                v4, v6, members = await self._query_rpsl_whois(db_name, config, asn, as_set, visited_sets, as_set_member_asns)

            for p in v4:
                key = (p, asn)
                if key not in prefixes_dict:
                    prefixes_dict[key] = FetchedPrefix(prefix=p, origin_asn=asn, ip_version=4)
                prefixes_dict[key].irr_sources.add(db_name)

            for p in v6:
                key = (p, asn)
                if key not in prefixes_dict:
                    prefixes_dict[key] = FetchedPrefix(prefix=p, origin_asn=asn, ip_version=6)
                prefixes_dict[key].irr_sources.add(db_name)

            if as_set and not (v4 or v6):
                for member in members:
                    member_prefixes = await self._expand_as_set_member(
                        None, member, db_name, asn, visited_sets, 0, as_set_member_asns
                    )
                    for fp in member_prefixes:
                        key = (fp.prefix, fp.origin_asn)
                        if key not in prefixes_dict:
                            prefixes_dict[key] = fp
                        prefixes_dict[key].irr_sources.add(db_name)

        except Exception as e:
            log.warning("IRR DB %s unreachable: %s", db_name, e)
            errors.append(f"{db_name}: {e}")

        return db_name, list(prefixes_dict.values()), errors, as_set_member_asns

    async def _query_irrd(self, db_name, config, asn, as_set, visited_sets, as_set_member_asns):
        async with IRRdClient(config.host, config.port, name=db_name) as client:
            await client.set_source(db_name)
            v4 = await self._cached_get_routes_v4(client, db_name, asn)
            v6 = await self._cached_get_routes_v6(client, db_name, asn)
            members = []
            if as_set:
                try:
                    raw_members = await client.get_set_members(as_set)
                    for m in raw_members:
                        as_set_member_asns.add(_parse_asn(m))
                    members = raw_members
                except Exception as e:
                    log.warning("%s: AS-SET expansion failed: %s", db_name, e)
            return v4, v6, members

    async def _query_rpsl_whois(self, db_name, config, asn, as_set, visited_sets, as_set_member_asns):
        client = RPSLWhoisClient(config.host, config.port, name=db_name)
        v4 = await client.get_routes_v4(asn)
        v6 = await client.get_routes_v6(asn)
        members = []
        if as_set:
            try:
                raw_members = await client.get_set_members(as_set)
                for m in raw_members:
                    as_set_member_asns.add(_parse_asn(m))
                members = raw_members
            except Exception as e:
                log.warning("%s: AS-SET expansion failed: %s", db_name, e)
        return v4, v6, members

    async def _expand_as_set_member(
        self,
        client,
        member: str,
        db_name: str,
        origin_asn: int,
        visited_sets: Set[str],
        depth: int,
        as_set_member_asns: Set[int],
    ) -> List[FetchedPrefix]:
        if depth >= self.max_recursion:
            log.warning("Max recursion depth exceeded for AS-SET member: %s at depth %d", member, depth)
            return []

        member_upper = member.upper()
        if member_upper in visited_sets:
            log.warning("Circular AS-SET reference detected: %s", member)
            return []

        if "." in member and "AS" not in member_upper:
            if "/" in member:
                ip_version = 6 if ":" in member else 4
                return [FetchedPrefix(
                    prefix=member, origin_asn=origin_asn, ip_version=ip_version, irr_sources={db_name}
                )]
            return []

        visited_sets.add(member_upper)

        results: List[FetchedPrefix] = []

        if member_upper.startswith("AS"):
            try:
                asn = _parse_asn(member_upper)
                if asn:
                    as_set_member_asns.add(asn)

                    config = IRR_DATABASES[db_name]
                    if config.protocol == "irrd":
                        async with IRRdClient(config.host, config.port, name=db_name) as sub_client:
                            await sub_client.set_source(db_name)
                            v4 = await self._cached_get_routes_v4(sub_client, db_name, asn)
                            v6 = await self._cached_get_routes_v6(sub_client, db_name, asn)
                            sub_members = await self._resolve_sub_members(sub_client, member_upper)
                    else:
                        sub_client = RPSLWhoisClient(config.host, config.port, name=db_name)
                        v4 = await sub_client.get_routes_v4(asn)
                        v6 = await sub_client.get_routes_v6(asn)
                        sub_members = await self._resolve_sub_members(sub_client, member_upper)

                    for p in v4:
                        results.append(FetchedPrefix(prefix=p, origin_asn=asn, ip_version=4, irr_sources={db_name}))
                    for p in v6:
                        results.append(FetchedPrefix(prefix=p, origin_asn=asn, ip_version=6, irr_sources={db_name}))

                    for sub in sub_members:
                        sub_results = await self._expand_as_set_member(
                            sub_client if config.protocol == "irrd" else sub_client,
                            sub, db_name, origin_asn, visited_sets, depth + 1, as_set_member_asns,
                        )
                        results.extend(sub_results)
            except ValueError:
                pass

        return results

    async def _resolve_sub_members(self, client, member_upper: str):
        if not member_upper[2:].isdigit():
            try:
                return await client.get_set_members(member_upper)
            except Exception as e:
                log.warning("AS-SET expansion failed for %s: %s", member_upper, e)
        return []

    async def fetch_asn(self, asn: int, as_set: Optional[str] = None) -> FetchResult:
        dbs = self._get_db_list(asn)
        self._response_cache.clear()

        tasks = []
        for db_name in dbs:
            task = asyncio.create_task(self._query_single_db(db_name, asn, as_set))
            tasks.append(task)

        done = await asyncio.gather(*tasks, return_exceptions=True)

        all_prefixes: Dict[Tuple[str, int], FetchedPrefix] = {}
        all_errors: List[str] = []
        unreachable_dbs: List[str] = []
        db_count = 0
        all_as_set_member_asns: Set[int] = set()

        for result in done:
            if isinstance(result, Exception):
                all_errors.append(str(result))
                continue
            db_name, prefixes, errors, asn_set_members = result
            if errors and not prefixes:
                unreachable_dbs.append(db_name)
            db_count += 1
            all_errors.extend(errors)
            for fp in prefixes:
                key = (fp.prefix, fp.origin_asn)
                if key in all_prefixes:
                    all_prefixes[key].irr_sources.update(fp.irr_sources)
                else:
                    all_prefixes[key] = fp
            all_as_set_member_asns.update(asn_set_members)

        return FetchResult(
            asn=asn,
            prefixes=list(all_prefixes.values()),
            errors=all_errors,
            db_results=db_count,
            unreachable_dbs=unreachable_dbs,
            as_set_member_asns=all_as_set_member_asns,
        )


def _parse_asn(member: str) -> Optional[int]:
    upper = member.upper().strip()
    if not upper.startswith("AS"):
        return None
    asn_str = upper[2:].split("-")[0]
    try:
        return int(asn_str)
    except ValueError:
        return None