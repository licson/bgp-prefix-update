from typing import List


async def get_asns_for_router(conn, router_id: int) -> List[dict]:
    """Return enabled ASNs that should be deployed to the given router.

    Rules:
    - ASNs with NO deploy targets → included (all routers)
    - ASNs with deploy targets → included only if router is directly targeted
      or router belongs to a targeted group.
    """
    asns = await conn.fetch(
        "SELECT a.*, "
        "EXISTS(SELECT 1 FROM asn_deploy_targets adt WHERE adt.asn_id = a.id) as has_targets "
        "FROM asns a WHERE a.enabled = true ORDER BY a.asn"
    )

    router_group_ids = {
        r["group_id"]
        for r in await conn.fetch(
            "SELECT group_id FROM router_group_members WHERE router_id = $1", router_id
        )
    }

    result = []
    for asn in asns:
        if not asn["has_targets"]:
            result.append(asn)
            continue

        targets = await conn.fetch(
            "SELECT target_type, target_id FROM asn_deploy_targets WHERE asn_id = $1",
            asn["id"],
        )
        for t in targets:
            if t["target_type"] == "router" and t["target_id"] == router_id:
                result.append(asn)
                break
            if t["target_type"] == "group" and t["target_id"] in router_group_ids:
                result.append(asn)
                break

    return result


async def get_router_ids_for_asn(conn, asn_id: int) -> List[int]:
    """Return router IDs where this ASN should be deployed.

    If the ASN has no deploy targets, returns all enabled router IDs.
    """
    has_targets = await conn.fetchval(
        "SELECT EXISTS(SELECT 1 FROM asn_deploy_targets WHERE asn_id = $1)", asn_id
    )
    if has_targets:
        # Get routers targeted directly
        direct = {
            r["target_id"]
            for r in await conn.fetch(
                "SELECT target_id FROM asn_deploy_targets "
                "WHERE asn_id = $1 AND target_type = 'router'", asn_id
            )
        }
        # Get routers in targeted groups
        group_ids = [
            r["target_id"]
            for r in await conn.fetch(
                "SELECT target_id FROM asn_deploy_targets "
                "WHERE asn_id = $1 AND target_type = 'group'", asn_id
            )
        ]
        if group_ids:
            group_routers = await conn.fetch(
                "SELECT router_id FROM router_group_members WHERE group_id = ANY($1::int[])",
                group_ids,
            )
            group_router_ids = {r["router_id"] for r in group_routers}
        else:
            group_router_ids = set()

        all_ids = direct | group_router_ids
        return list(all_ids)
    else:
        rows = await conn.fetch(
            "SELECT id FROM routers WHERE enabled = true AND NOT dry_run"
        )
        return [r["id"] for r in rows]