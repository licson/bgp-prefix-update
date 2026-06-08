import asyncio
import ipaddress
from concurrent.futures import ProcessPoolExecutor
from typing import List
from dataclasses import dataclass, field

from irr_daemon.merge.merger import MergedPrefix


@dataclass
class AggregatedPrefix:
    prefix: str
    origin_asn: int
    ip_version: int
    irr_sources: set = field(default_factory=set)


def _prefix_to_int(net: ipaddress.IPv4Network | ipaddress.IPv6Network) -> int:
    return int(net.network_address)


def _network_sort_key(net: ipaddress.IPv4Network | ipaddress.IPv6Network):
    return (net.prefixlen, _prefix_to_int(net))


def _remove_overlapping(nets: List) -> List:
    if not nets:
        return []
    sorted_nets = sorted(nets, key=lambda n: (int(n.network_address), n.prefixlen))
    result = [sorted_nets[0]]
    for net in sorted_nets[1:]:
        if net.subnet_of(result[-1]):
            continue
        result.append(net)
    return result


def _merge_adjacent(nets: List) -> List:
    if not nets:
        return []
    changed = True
    while changed:
        changed = False
        sorted_nets = sorted(nets, key=_network_sort_key)
        new_nets = []
        i = 0
        while i < len(sorted_nets):
            if i + 1 < len(sorted_nets):
                a = sorted_nets[i]
                b = sorted_nets[i + 1]
                if a.prefixlen == b.prefixlen:
                    try:
                        super_a = a.supernet(new_prefix=a.prefixlen - 1)
                        super_b = b.supernet(new_prefix=b.prefixlen - 1)
                        if super_a == super_b:
                            new_nets.append(super_a)
                            i += 2
                            changed = True
                            continue
                    except ValueError:
                        pass
            new_nets.append(sorted_nets[i])
            i += 1
        nets = new_nets if changed else nets
    return nets


def _aggregate_prefixes_sync(valid_prefixes: List[MergedPrefix]) -> List[AggregatedPrefix]:
    by_asn: dict = {}
    for mp in valid_prefixes:
        if mp.ip_version not in by_asn:
            by_asn[mp.ip_version] = {}
        if mp.origin_asn not in by_asn[mp.ip_version]:
            by_asn[mp.ip_version][mp.origin_asn] = []
        by_asn[mp.ip_version][mp.origin_asn].append(mp)

    results: List[AggregatedPrefix] = []

    for ip_version, asn_map in by_asn.items():
        for origin_asn, prefixes in asn_map.items():
            try:
                if ip_version == 4:
                    nets = [ipaddress.IPv4Network(p.prefix) for p in prefixes]
                else:
                    nets = [ipaddress.IPv6Network(p.prefix) for p in prefixes]
            except (ValueError, ipaddress.AddressValueError):
                nets = [p.prefix for p in prefixes]

            if nets and isinstance(nets[0], (ipaddress.IPv4Network, ipaddress.IPv6Network)):
                deduped = _remove_overlapping(nets)
                aggregated = _merge_adjacent(deduped)
                # Build union of irr_sources for the aggregated group
                group_sources = set()
                for p in prefixes:
                    group_sources.update(p.irr_sources)
                for net in aggregated:
                    results.append(AggregatedPrefix(
                        prefix=str(net),
                        origin_asn=origin_asn,
                        ip_version=ip_version,
                        irr_sources=group_sources,
                    ))
            else:
                for p in prefixes:
                    results.append(AggregatedPrefix(
                        prefix=p.prefix,
                        origin_asn=origin_asn,
                        ip_version=ip_version,
                        irr_sources=set(p.irr_sources),
                    ))

    return results


async def aggregate_prefixes(valid_prefixes: List[MergedPrefix]) -> List[AggregatedPrefix]:
    loop = asyncio.get_running_loop()
    with ProcessPoolExecutor() as executor:
        return await loop.run_in_executor(executor, _aggregate_prefixes_sync, valid_prefixes)
