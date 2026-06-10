import logging
from datetime import datetime
from typing import Dict, List, Tuple

from irr_daemon.merge.aggregate import AggregatedPrefix
from irr_daemon.merge.merger import MergedPrefix

log = logging.getLogger(__name__)


async def record_prefix_changes(
    conn,
    asn_id: int,
    sync_run_id: int,
    aggregated: List[AggregatedPrefix],
    dropped: List[MergedPrefix],
    old_prefixes: List[Dict],
) -> Tuple[int, int]:
    old_map: Dict[Tuple[str, int], dict] = {}
    for r in old_prefixes:
        key = (r["prefix"], r["origin_asn"])
        old_map[key] = r

    new_map: Dict[Tuple[str, int], AggregatedPrefix] = {}
    for a in aggregated:
        key = (a.prefix, a.origin_asn)
        new_map[key] = a

    old_keys = set(old_map.keys())
    new_keys = set(new_map.keys())
    added_keys = new_keys - old_keys
    removed_keys = old_keys - new_keys

    added_count = 0
    removed_count = 0

    for key in added_keys:
        a = new_map[key]
        await conn.execute(
            "INSERT INTO prefix_history (asn_id, prefix, origin_asn, ip_version, action, irr_sources, sync_run_id, changed_at) "
            "VALUES ($1, $2, $3, $4, 'added', $5, $6, $7)",
            asn_id, a.prefix, a.origin_asn, a.ip_version,
            ",".join(sorted(a.irr_sources)), sync_run_id, datetime.utcnow(),
        )
        added_count += 1

    for key in removed_keys:
        old = old_map[key]
        await conn.execute(
            "INSERT INTO prefix_history (asn_id, prefix, origin_asn, ip_version, action, irr_sources, sync_run_id, changed_at) "
            "VALUES ($1, $2, $3, $4, 'removed', $5, $6, $7)",
            asn_id, old["prefix"], old["origin_asn"], old["ip_version"],
            old["irr_sources"] or "", sync_run_id, datetime.utcnow(),
        )
        await conn.execute(
            "DELETE FROM prefixes WHERE asn_id = $1 AND prefix = $2 AND origin_asn = $3",
            asn_id, old["prefix"], old["origin_asn"],
        )
        removed_count += 1

    if dropped:
        prev_actions = await _get_previous_actions(conn, asn_id, dropped)

        for dp in dropped:
            key = (dp.prefix, dp.origin_asn)
            if prev_actions.get(key) == "dropped":
                continue
            await conn.execute(
                "INSERT INTO prefix_history (asn_id, prefix, origin_asn, ip_version, action, irr_sources, rpki_status, sync_run_id, changed_at) "
                "VALUES ($1, $2, $3, $4, 'dropped', $5, $6, $7, $8)",
                asn_id, dp.prefix, dp.origin_asn, dp.ip_version,
                ",".join(sorted(dp.irr_sources)), dp.rpki_status, sync_run_id, datetime.utcnow(),
            )

    return added_count, removed_count


async def _get_previous_actions(
    conn, asn_id: int, dropped: List[MergedPrefix]
) -> Dict[Tuple[str, int], str]:
    if not dropped:
        return {}
    prefixes = [dp.prefix for dp in dropped]
    origin_asns = [dp.origin_asn for dp in dropped]
    rows = await conn.fetch(
        """
        SELECT DISTINCT ON (prefix, origin_asn) prefix, origin_asn, action
        FROM prefix_history
        WHERE asn_id = $1 AND prefix = ANY($2::text[]) AND origin_asn = ANY($3::bigint[])
        ORDER BY prefix, origin_asn, changed_at DESC
        """,
        asn_id, prefixes, origin_asns,
    )
    return {(r["prefix"], r["origin_asn"]): r["action"] for r in rows}