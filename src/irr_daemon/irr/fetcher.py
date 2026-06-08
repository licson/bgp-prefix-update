import asyncio
import logging
from typing import Dict, List, Tuple, Optional, Set
from dataclasses import dataclass, field

from irr_daemon.irr.client import IRRdClient

log = logging.getLogger(__name__)

IRR_DATABASES: Dict[str, Tuple[str, int]] = {
    "RADB": ("whois.radb.net", 43),
    "APNIC": ("whois.apnic.net", 43),
    "RIPE": ("whois.ripe.net", 43),
    "ARIN": ("whois.arin.net", 43),
    "LACNIC": ("whois.lacnic.net", 43),
    "AfriNIC": ("whois.afrinic.net", 43),
    "LEVEL3": ("whois.level3.net", 43),
    "NTTCOM": ("whois.ntt.net", 43),
    "ALTDB": ("whois.altdb.net", 43),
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

    async def _cached_get_routes_v4(self, client: IRRdClient, db_name: str, asn: int) -> List[str]:
        key = self._cache_key(db_name, "v4", str(asn))
        if key in self._response_cache:
            return self._response_cache[key]
        result = await client.get_routes_v4(asn)
        self._response_cache[key] = result
        return result

    async def _cached_get_routes_v6(self, client: IRRdClient, db_name: str, asn: int) -> List[str]:
        key = self._cache_key(db_name, "v6", str(asn))
        if key in self._response_cache:
            return self._response_cache[key]
        result = await client.get_routes_v6(asn)
        self._response_cache[key] = result
        return result

    async def _query_single_db(
        self, db_name: str, asn: int, as_set: Optional[str]
    ) -> Tuple[str, List[FetchedPrefix], List[str]]:
        host, port = IRR_DATABASES[db_name]
        errors: List[str] = []
        prefixes_dict: Dict[Tuple[str, int], FetchedPrefix] = {}
        visited_sets: Set[str] = set()

        try:
            async with IRRdClient(host, port, name=db_name) as client:
                await client.set_source(db_name)
                v4 = await self._cached_get_routes_v4(client, db_name, asn)
                v6 = await self._cached_get_routes_v6(client, db_name, asn)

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
                    try:
                        members = await client.get_set_members(as_set)
                        for member in members:
                            member_prefixes = await self._expand_as_set_member(
                                client, member, db_name, asn, visited_sets, 0
                            )
                            for fp in member_prefixes:
                                key = (fp.prefix, fp.origin_asn)
                                if key not in prefixes_dict:
                                    prefixes_dict[key] = fp
                                prefixes_dict[key].irr_sources.add(db_name)
                    except Exception as e:
                        errors.append(f"{db_name}: AS-SET expansion failed: {e}")

        except Exception as e:
            log.warning("IRR DB %s unreachable: %s", db_name, e)
            errors.append(f"{db_name}: {e}")

        return db_name, list(prefixes_dict.values()), errors

    async def _expand_as_set_member(
        self,
        client: IRRdClient,
        member: str,
        db_name: str,
        origin_asn: int,
        visited_sets: Set[str],
        depth: int,
    ) -> List[FetchedPrefix]:
        if depth >= self.max_recursion:
            log.warning("Max recursion depth exceeded for AS-SET member: %s at depth %d", member, depth)
            return []

        member_upper = member.upper()
        if member_upper in visited_sets:
            log.warning("Circular AS-SET reference detected: %s", member)
            return []

        # Route-set detection: entries with '.' and no 'AS' prefix are direct prefixes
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
                asn_str = member_upper.replace("AS", "").split("-")[0]
                asn = int(asn_str)
                v4 = await self._cached_get_routes_v4(client, db_name, asn)
                for p in v4:
                    results.append(FetchedPrefix(prefix=p, origin_asn=asn, ip_version=4, irr_sources={db_name}))
                v6 = await self._cached_get_routes_v6(client, db_name, asn)
                for p in v6:
                    results.append(FetchedPrefix(prefix=p, origin_asn=asn, ip_version=6, irr_sources={db_name}))
            except ValueError:
                pass

            # Only expand further if this looks like an AS-SET (contains non-digit chars after AS)
            # or if it has a hyphen indicating AS-SET notation (AS-NAME)
            if not member_upper[2:].isdigit():
                try:
                    sub_members = await client.get_set_members(member)
                    for sub in sub_members:
                        sub_results = await self._expand_as_set_member(
                            client, sub, db_name, origin_asn, visited_sets, depth + 1
                        )
                        results.extend(sub_results)
                except Exception as e:
                    log.warning("AS-SET expansion failed for %s: %s", member, e)

        return results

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

        for result in done:
            if isinstance(result, Exception):
                all_errors.append(str(result))
                continue
            db_name, prefixes, errors = result
            if errors and not prefixes:
                # Heuristic: if only errors and no prefixes, consider DB unreachable
                unreachable_dbs.append(db_name)
            db_count += 1
            all_errors.extend(errors)
            for fp in prefixes:
                key = (fp.prefix, fp.origin_asn)
                if key in all_prefixes:
                    all_prefixes[key].irr_sources.update(fp.irr_sources)
                else:
                    all_prefixes[key] = fp

        return FetchResult(
            asn=asn,
            prefixes=list(all_prefixes.values()),
            errors=all_errors,
            db_results=db_count,
            unreachable_dbs=unreachable_dbs,
        )
