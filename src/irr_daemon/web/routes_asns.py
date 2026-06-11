import asyncio
import logging
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, List

from irr_daemon.web.auth import get_current_user, require_role
from irr_daemon.sync.history import record_prefix_changes
from irr_daemon.web.pagination import paginated_response
from irr_daemon.web.tasks import get_task_manager
from irr_daemon.web.notifications import NotificationService
from irr_daemon.web.routes_settings import resolve_setting
from irr_daemon.router.targets import get_router_ids_for_asn
from irr_daemon.config import settings

log = logging.getLogger(__name__)


def _make_progress_cb(task_manager, task_id: int):
    async def cb(current: int, total: int, message: str, step: Optional[str] = None):
        progress = int((current / total) * 100) if total > 0 else 0
        await task_manager.update_progress(task_id, progress, message, step=step)
    return cb


async def _run_single_asn_fetch_bg(pool, task_id: int, asn_id: int, triggered_by: str):
    task_manager = get_task_manager(pool)
    await task_manager.start_task(task_id)
    from irr_daemon.vault.manager import VaultManager
    vault_key = settings.effective_vault_key
    vault_manager = VaultManager(vault_key) if vault_key else None
    from irr_daemon.sync_runner import SyncRunner
    runner = SyncRunner(pool, await resolve_setting(pool, "routinator_url"), vault_manager)

    try:
        async with pool.acquire() as conn:
            asn_row = await conn.fetchrow("SELECT * FROM asns WHERE id = $1", asn_id)
            if not asn_row:
                await task_manager.fail_task(task_id, "ASN not found")
                return
            bogon_rows = await conn.fetch("SELECT prefix FROM bogon_prefixes")
            bogons = {r["prefix"] for r in bogon_rows}
            exclusion_rows = await conn.fetch("SELECT prefix FROM custom_exclusions")
            exclusions = {r["prefix"] for r in exclusion_rows}
            asn_excl_rows = await conn.fetch("SELECT asn FROM asn_exclusions")
            asn_exclusions = {r["asn"] for r in asn_excl_rows}

        async with pool.acquire() as conn:
            sync_run = await conn.fetchrow(
                "INSERT INTO sync_runs (sync_type, status, triggered_by, started_at) "
                "VALUES ('fetch', 'running', $1, $2) RETURNING id",
                triggered_by, datetime.utcnow(),
            )
        sync_run_id = sync_run["id"]

        asn_number = asn_row["asn"]
        as_set = asn_row["as_set"]
        db_overrides = {}
        if asn_row.get("irr_sources"):
            db_overrides[str(asn_number)] = asn_row["irr_sources"].split(",")

        await task_manager.update_progress(task_id, 10, f"Fetching AS{asn_number} from IRR databases", step="fetching")

        from irr_daemon.irr.fetcher import IRRFetcher
        fetcher = IRRFetcher(db_overrides=db_overrides)
        fetch_result = await fetcher.fetch_asn(asn_number, as_set)

        await task_manager.update_progress(task_id, 40, f"Validating {len(fetch_result.prefixes)} prefixes with RPKI", step="merging")

        from irr_daemon.merge.merger import PrefixMerger
        from irr_daemon.rpki.client import RoutinatorClient
        merger = PrefixMerger(
            routinator_client=RoutinatorClient(await resolve_setting(pool, "routinator_url")),
            bogon_prefixes=bogons,
            exclusions=exclusions,
            asn_exclusions=asn_exclusions,
            max_prefix_length_v4=asn_row.get("max_prefix_length_v4", 24),
            max_prefix_length_v6=asn_row.get("max_prefix_length_v6", 48),
        )
        merged = await merger.merge(fetch_result.prefixes, as_set_member_asns=fetch_result.as_set_member_asns)
        valid = merger.get_valid(merged)
        dropped = merger.get_dropped(merged)

        await task_manager.update_progress(task_id, 70, f"Aggregating {len(valid)} valid prefixes", step="aggregating")

        from irr_daemon.merge.aggregate import aggregate_prefixes
        aggregated = await aggregate_prefixes(valid)

        async with pool.acquire() as conn:
            old_prefixes = await conn.fetch(
                "SELECT prefix, origin_asn, ip_version, irr_sources, rpki_status "
                "FROM prefixes WHERE asn_id = $1", asn_row["id"]
            )

            added_count, removed_count = await record_prefix_changes(
                conn, asn_row["id"], sync_run_id,
                aggregated, dropped, [dict(r) for r in old_prefixes],
            )

            for a in aggregated:
                rpki_status = None
                is_rpki_only = False
                for mp in valid:
                    if mp.prefix == a.prefix and mp.origin_asn == a.origin_asn:
                        rpki_status = mp.rpki_status
                        is_rpki_only = mp.is_rpki_only
                        break
                await conn.execute(
                    "INSERT INTO prefixes (asn_id, prefix, origin_asn, ip_version, irr_sources, rpki_status, is_rpki_only, first_seen, last_seen) "
                    "VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $8) "
                    "ON CONFLICT ON CONSTRAINT unique_prefix DO UPDATE SET "
                    "last_seen = $8, irr_sources = $5, rpki_status = $6, is_rpki_only = $7",
                    asn_row["id"], a.prefix, a.origin_asn, a.ip_version,
                    ",".join(sorted(a.irr_sources)),
                    rpki_status, is_rpki_only, datetime.utcnow(),
                )

        status = "success"
        errors_text = None
        if fetch_result.errors:
            status = "partial"
            errors_text = "\n".join(fetch_result.errors)

        async with pool.acquire() as conn:
            await conn.execute(
                "UPDATE sync_runs SET status = $1, completed_at = $2, asns_queried = 1, "
                "prefixes_before = $3, prefixes_after = $4, prefixes_added = $5, "
                "prefixes_removed = $6, errors = $7 WHERE id = $8",
                status, datetime.utcnow(), len(old_prefixes), len(aggregated),
                added_count, removed_count, errors_text, sync_run_id,
            )

        await task_manager.complete_task(task_id, {
            "asn": asn_number,
            "total_prefixes": len(aggregated),
            "added": added_count,
            "removed": removed_count,
            "errors": fetch_result.errors,
        })
    except Exception as e:
        log.error("Single ASN fetch task %d failed: %s", task_id, e, exc_info=True)
        error_msg = str(e) or f"{e.__class__.__name__}"
        await task_manager.fail_task(task_id, error_msg)
        ns = NotificationService(pool)
        await ns.create("error", f"ASN fetch failed: {error_msg}")


async def _run_single_asn_push_bg(pool, task_id: int, asn_id: int, triggered_by: str):
    task_manager = get_task_manager(pool)
    await task_manager.start_task(task_id)
    from irr_daemon.vault.manager import VaultManager, VaultError
    vault_key = settings.effective_vault_key
    vault_manager = VaultManager(vault_key) if vault_key else None

    try:
        await task_manager.update_progress(task_id, 5, "Preparing ASN data", step="preparing")

        async with pool.acquire() as conn:
            asn_row = await conn.fetchrow("SELECT * FROM asns WHERE id = $1", asn_id)
            if not asn_row:
                await task_manager.fail_task(task_id, "ASN not found")
                return
            router_ids = await get_router_ids_for_asn(conn, asn_id)
            if not router_ids:
                router_ids = [0]
            routers = await conn.fetch(
                "SELECT * FROM routers WHERE enabled = true AND NOT dry_run AND id = ANY($1::int[])",
                router_ids,
            )

        async with pool.acquire() as conn:
            sync_run = await conn.fetchrow(
                "INSERT INTO sync_runs (sync_type, status, triggered_by, started_at) "
                "VALUES ('push', 'running', $1, $2) RETURNING id",
                triggered_by, datetime.utcnow(),
            )
        sync_run_id = sync_run["id"]

        from irr_daemon.merge.aggregate import AggregatedPrefix
        from irr_daemon.config.generator import AsnConfig, ConfigGenerator

        asn_configs = [
            AsnConfig(
                asn=asn_row["asn"],
                naming_format_v4=asn_row.get("naming_format_v4", "AS%d-PO"),
                naming_format_v6=asn_row.get("naming_format_v6", "AS%d-PO-v6"),
                max_prefix_length_v4=asn_row.get("max_prefix_length_v4", 24),
                max_prefix_length_v6=asn_row.get("max_prefix_length_v6", 48),
            )
        ]

        async with pool.acquire() as conn:
            prefix_rows = await conn.fetch(
                "SELECT * FROM prefixes WHERE asn_id = $1", asn_id
            )

        asn_number = asn_row["asn"]
        prefixes_by_asn = {asn_number: []}
        for pr in prefix_rows:
            irr_sources = set((pr["irr_sources"] or "").split(","))
            prefixes_by_asn[asn_number].append(AggregatedPrefix(
                prefix=pr["prefix"],
                origin_asn=pr["origin_asn"],
                ip_version=pr["ip_version"],
                irr_sources=irr_sources,
            ))

        generator = ConfigGenerator()
        from irr_daemon.router.deployer import RouterDeployer, RouterConnection, PushResult

        total_routers = len(routers)
        results = {"routers_pushed": 0, "succeeded": 0, "failed": 0, "errors": []}

        for idx, router in enumerate(routers, start=1):
            router_name = router.get("name", f"router-{router['id']}")
            pct = 10 + int((idx / total_routers) * 70)
            await task_manager.update_progress(
                task_id, pct,
                f"Generating config for {router_name} ({idx}/{total_routers})",
                step="generating",
            )

            config_text = generator.generate(
                router["platform"], asn_configs, prefixes_by_asn
            )

            conn_info = None
            if vault_manager:
                async with pool.acquire() as conn:
                    vault_row = await conn.fetchrow(
                        "SELECT * FROM vault_entries WHERE router_id = $1", router["id"]
                    )
                if vault_row:
                    try:
                        encrypted = {
                            "password": vault_row.get("encrypted_password"),
                            "private_key": vault_row.get("encrypted_private_key"),
                        }
                        decrypted = vault_manager.retrieve(encrypted)
                        conn_info = RouterConnection(
                            hostname=router["hostname"],
                            port=router["port"],
                            username=vault_row.get("username", ""),
                            password=decrypted.get("password"),
                            private_key=decrypted.get("private_key"),
                        )
                        VaultManager.discard(decrypted)
                    except VaultError as e:
                        log.error("Vault error for router %s: %s", router_name, e)
                        results["errors"].append(f"Router {router_name}: {e}")
                        continue

            if not conn_info:
                log.warning("No vault credentials for router %s; skipping", router_name)
                results["errors"].append(f"Router {router_name}: no credentials")
                continue

            deployer = RouterDeployer()
            result = await deployer.push_config(
                router_id=router["id"],
                config_text=config_text,
                platform=router["platform"],
                conn_info=conn_info,
                dry_run=False,
            )

            results["routers_pushed"] += 1
            if result.success:
                results["succeeded"] += 1
            else:
                results["failed"] += 1

            async with pool.acquire() as conn:
                await conn.execute(
                    "UPDATE routers SET last_push_at = $1, last_push_result = $2, last_push_error = $3 WHERE id = $4",
                    datetime.utcnow(),
                    "success" if result.success else "failure",
                    result.error,
                    router["id"],
                )

        status = "success" if results["failed"] == 0 else "partial"
        errors_text = "\n".join(results["errors"]) if results["errors"] else None
        async with pool.acquire() as conn:
            await conn.execute(
                "UPDATE sync_runs SET status = $1, completed_at = $2, routers_pushed = $3, "
                "routers_succeeded = $4, routers_failed = $5, errors = $6 WHERE id = $7",
                status, datetime.utcnow(), results["routers_pushed"],
                results["succeeded"], results["failed"], errors_text, sync_run_id,
            )

        await task_manager.complete_task(task_id, results)
    except Exception as e:
        log.error("Single ASN push task %d failed: %s", task_id, e, exc_info=True)
        error_msg = str(e) or f"{e.__class__.__name__}"
        await task_manager.fail_task(task_id, error_msg)
        ns = NotificationService(pool)
        await ns.create("error", f"ASN push failed: {error_msg}")


def register_asn_routes(app, pool, audit_logger):
    router = APIRouter(prefix="/api/asns", tags=["asns"])
    task_manager = get_task_manager(pool)

    class ASNCreate(BaseModel):
        asn: int
        as_set: str
        irr_sources: Optional[str] = None
        max_prefix_length_v4: int = 24
        max_prefix_length_v6: int = 48
        naming_format_v4: str = "AS%d-PO"
        naming_format_v6: str = "AS%d-PO-v6"

    class ASNUpdate(BaseModel):
        as_set: Optional[str] = None
        irr_sources: Optional[str] = None
        max_prefix_length_v4: Optional[int] = None
        max_prefix_length_v6: Optional[int] = None
        naming_format_v4: Optional[str] = None
        naming_format_v6: Optional[str] = None
        enabled: Optional[bool] = None

    @router.get("")
    async def list_asns(
        limit: int = 25,
        offset: int = 0,
        search: Optional[str] = None,
        current_user: dict = Depends(get_current_user),
    ):
        if limit < 1:
            limit = 1
        if limit > 500:
            limit = 500
        if offset < 0:
            offset = 0
        async with pool.acquire() as conn:
            if search:
                pattern = f"%{search}%"
                total_row = await conn.fetchrow(
                    "SELECT COUNT(*) as cnt FROM asns WHERE asn::text ILIKE $1 OR as_set ILIKE $1",
                    pattern,
                )
                rows = await conn.fetch(
                    "SELECT a.*, EXISTS(SELECT 1 FROM asn_deploy_targets adt WHERE adt.asn_id = a.id) as has_targets "
                    "FROM asns a WHERE a.asn::text ILIKE $1 OR a.as_set ILIKE $1 ORDER BY a.asn LIMIT $2 OFFSET $3",
                    pattern, limit, offset,
                )
            else:
                total_row = await conn.fetchrow("SELECT COUNT(*) as cnt FROM asns")
                rows = await conn.fetch(
                    "SELECT a.*, EXISTS(SELECT 1 FROM asn_deploy_targets adt WHERE adt.asn_id = a.id) as has_targets "
                    "FROM asns a ORDER BY a.asn LIMIT $1 OFFSET $2",
                    limit, offset,
                )
            return paginated_response(
                items=[dict(r) for r in rows],
                total=total_row["cnt"] if total_row else 0,
                limit=limit,
                offset=offset,
            )

    @router.post("")
    async def create_asn(req: ASNCreate, current_user: dict = Depends(require_role("operator"))):
        async with pool.acquire() as conn:
            existing = await conn.fetchrow("SELECT id FROM asns WHERE asn = $1", req.asn)
            if existing:
                raise HTTPException(status_code=409, detail="ASN already tracked")
            row = await conn.fetchrow(
                "INSERT INTO asns (asn, as_set, irr_sources, max_prefix_length_v4, max_prefix_length_v6, "
                "naming_format_v4, naming_format_v6, enabled, created_at, updated_at) "
                "VALUES ($1, $2, $3, $4, $5, $6, $7, true, $8, $9) RETURNING id",
                req.asn, req.as_set, req.irr_sources, req.max_prefix_length_v4,
                req.max_prefix_length_v6, req.naming_format_v4, req.naming_format_v6,
                datetime.utcnow(), datetime.utcnow(),
            )
            await audit_logger.log(current_user["sub"], current_user["username"], "create_asn", "asn", str(req.asn), role=current_user.get("role"))
            return {"id": row["id"], "asn": req.asn}

    @router.put("/{asn_id}")
    async def update_asn(asn_id: int, req: ASNUpdate, current_user: dict = Depends(require_role("operator"))):
        if req.max_prefix_length_v4 is not None and (req.max_prefix_length_v4 < 1 or req.max_prefix_length_v4 > 32):
            raise HTTPException(status_code=422, detail="max_prefix_length_v4 must be between 1 and 32")
        if req.max_prefix_length_v6 is not None and (req.max_prefix_length_v6 < 1 or req.max_prefix_length_v6 > 128):
            raise HTTPException(status_code=422, detail="max_prefix_length_v6 must be between 1 and 128")
        fields = []
        values = []
        idx = 1
        for field, value in req.model_dump(exclude_none=True).items():
            fields.append(f"{field} = ${idx}")
            values.append(value)
            idx += 1
        if not fields:
            raise HTTPException(status_code=400, detail="No fields to update")
        fields.append(f"updated_at = ${idx}")
        values.append(datetime.utcnow())
        values.append(asn_id)
        query = f"UPDATE asns SET {', '.join(fields)} WHERE id = ${idx + 1}"
        async with pool.acquire() as conn:
            await conn.execute(query, *values)
            await audit_logger.log(current_user["sub"], current_user["username"], "update_asn", "asn", str(asn_id), role=current_user.get("role"))
            return {"updated": True}

    @router.delete("/{asn_id}")
    async def delete_asn(asn_id: int, current_user: dict = Depends(require_role("operator"))):
        async with pool.acquire() as conn:
            row = await conn.fetchrow("DELETE FROM asns WHERE id = $1 RETURNING asn", asn_id)
            if not row:
                raise HTTPException(status_code=404, detail="ASN not found")
            await audit_logger.log(current_user["sub"], current_user["username"], "delete_asn", "asn", str(row["asn"]), role=current_user.get("role"))
            return {"deleted": row["asn"]}

    @router.get("/{asn_id}")
    async def get_asn(asn_id: int, current_user: dict = Depends(get_current_user)):
        async with pool.acquire() as conn:
            row = await conn.fetchrow("SELECT * FROM asns WHERE id = $1", asn_id)
            if not row:
                raise HTTPException(status_code=404, detail="ASN not found")
            return dict(row)

    class DeployTargetItem(BaseModel):
        target_type: str
        target_id: int

    class DeployTargetsUpdate(BaseModel):
        targets: List[DeployTargetItem]

    @router.get("/{asn_id}/targets")
    async def get_deploy_targets(asn_id: int, current_user: dict = Depends(get_current_user)):
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT target_type, target_id FROM asn_deploy_targets WHERE asn_id = $1",
                asn_id,
            )
            return {"targets": [dict(r) for r in rows]}

    @router.put("/{asn_id}/targets")
    async def update_deploy_targets(asn_id: int, req: DeployTargetsUpdate, current_user: dict = Depends(require_role("operator"))):
        async with pool.acquire() as conn:
            asn_row = await conn.fetchrow("SELECT id FROM asns WHERE id = $1", asn_id)
            if not asn_row:
                raise HTTPException(status_code=404, detail="ASN not found")
            for t in req.targets:
                if t.target_type not in ("router", "group"):
                    raise HTTPException(status_code=422, detail=f"Invalid target_type: {t.target_type}")
                if t.target_type == "router":
                    exists = await conn.fetchval("SELECT EXISTS(SELECT 1 FROM routers WHERE id = $1)", t.target_id)
                else:
                    exists = await conn.fetchval("SELECT EXISTS(SELECT 1 FROM device_groups WHERE id = $1)", t.target_id)
                if not exists:
                    raise HTTPException(status_code=422, detail=f"{t.target_type} {t.target_id} not found")
            async with conn.transaction():
                await conn.execute("DELETE FROM asn_deploy_targets WHERE asn_id = $1", asn_id)
                for t in req.targets:
                    await conn.execute(
                        "INSERT INTO asn_deploy_targets (asn_id, target_type, target_id) VALUES ($1, $2, $3)",
                        asn_id, t.target_type, t.target_id,
                    )
            await audit_logger.log(current_user["sub"], current_user["username"], "update_asn_targets", "asn", str(asn_id), role=current_user.get("role"))
            return {"updated": True}

    @router.post("/{asn_id}/fetch")
    async def trigger_single_asn_fetch(asn_id: int, current_user: dict = Depends(require_role("operator"))):
        async with pool.acquire() as conn:
            row = await conn.fetchrow("SELECT id FROM asns WHERE id = $1", asn_id)
            if not row:
                raise HTTPException(status_code=404, detail="ASN not found")
        task_type = "fetch_single"
        if await task_manager.is_running(task_type):
            raise HTTPException(status_code=409, detail="Single-ASN fetch is already running")
        task_id = await task_manager.create_task(task_type, triggered_by=current_user["username"])
        asyncio.create_task(_run_single_asn_fetch_bg(pool, task_id, asn_id, current_user["username"]))
        await audit_logger.log(current_user["sub"], current_user["username"], "trigger_single_asn_fetch", "asn", str(asn_id), role=current_user.get("role"))
        return {"task_id": task_id}

    @router.post("/{asn_id}/push")
    async def trigger_single_asn_push(asn_id: int, current_user: dict = Depends(require_role("operator"))):
        async with pool.acquire() as conn:
            row = await conn.fetchrow("SELECT id FROM asns WHERE id = $1", asn_id)
            if not row:
                raise HTTPException(status_code=404, detail="ASN not found")
        task_type = "push_single"
        if await task_manager.is_running(task_type):
            raise HTTPException(status_code=409, detail="Single-ASN push is already running")
        task_id = await task_manager.create_task(task_type, triggered_by=current_user["username"])
        asyncio.create_task(_run_single_asn_push_bg(pool, task_id, asn_id, current_user["username"]))
        await audit_logger.log(current_user["sub"], current_user["username"], "trigger_single_asn_push", "asn", str(asn_id), role=current_user.get("role"))
        return {"task_id": task_id}

    @router.get("/{asn_id}/status")
    async def get_asn_status(asn_id: int, current_user: dict = Depends(get_current_user)):
        async with pool.acquire() as conn:
            last_run = await conn.fetchrow(
                "SELECT id, completed_at FROM sync_runs WHERE sync_type = 'fetch' AND status IN ('success', 'partial') ORDER BY started_at DESC LIMIT 1"
            )

            rpki_counts = await conn.fetch(
                "SELECT rpki_status, COUNT(*) as cnt FROM prefixes WHERE asn_id = $1 GROUP BY rpki_status",
                asn_id,
            )

            invalid_count = 0
            if last_run:
                invalid_row = await conn.fetchrow(
                    "SELECT COUNT(*) as cnt FROM prefix_history WHERE asn_id = $1 AND action = 'dropped' AND rpki_status = 'Invalid' AND sync_run_id = $2",
                    asn_id, last_run["id"],
                )
                invalid_count = invalid_row["cnt"] if invalid_row else 0

            prefix_rows = await conn.fetch(
                "SELECT irr_sources FROM prefixes WHERE asn_id = $1",
                asn_id,
            )

            irr_source_counts = {
                "RADB": 0, "APNIC": 0, "RIPE": 0, "ARIN": 0,
                "LACNIC": 0, "AfriNIC": 0, "LEVEL3": 0, "NTTCOM": 0, "ALTDB": 0,
            }
            for row in prefix_rows:
                if row["irr_sources"]:
                    for source in row["irr_sources"].split(","):
                        source = source.strip()
                        if source in irr_source_counts:
                            irr_source_counts[source] += 1

            total_prefixes = len(prefix_rows)
            rpki = {"valid": 0, "invalid": invalid_count, "not_found": 0, "rpki_only": 0}
            for row in rpki_counts:
                status = row["rpki_status"]
                cnt = row["cnt"]
                if status == "Valid":
                    rpki["valid"] = cnt
                elif status == "NotFound":
                    rpki["not_found"] = cnt

            rpki_only_row = await conn.fetchrow(
                "SELECT COUNT(*) as cnt FROM prefixes WHERE asn_id = $1 AND is_rpki_only = true",
                asn_id,
            )
            rpki["rpki_only"] = rpki_only_row["cnt"] if rpki_only_row else 0

            return {
                "last_updated": last_run["completed_at"].isoformat() if last_run and last_run["completed_at"] else None,
                "total_prefixes": total_prefixes,
                "rpki": rpki,
                "irr_sources": irr_source_counts,
            }

    @router.get("/{asn_id}/prefixes")
    async def get_prefixes(asn_id: int, limit: int = 50, offset: int = 0, current_user: dict = Depends(get_current_user)):
        if limit < 1:
            limit = 1
        if limit > 500:
            limit = 500
        if offset < 0:
            offset = 0
        async with pool.acquire() as conn:
            total_row = await conn.fetchrow(
                "SELECT COUNT(*) as cnt FROM prefixes WHERE asn_id = $1", asn_id
            )
            rows = await conn.fetch(
                "SELECT * FROM prefixes WHERE asn_id = $1 ORDER BY ip_version ASC, prefix ASC LIMIT $2 OFFSET $3",
                asn_id, limit, offset,
            )
            return {
                "items": [dict(r) for r in rows],
                "total": total_row["cnt"] if total_row else 0,
                "limit": limit,
                "offset": offset,
            }

    @router.get("/{asn_id}/diff")
    async def get_diff(asn_id: int, current_user: dict = Depends(get_current_user)):
        async with pool.acquire() as conn:
            last_run = await conn.fetchrow(
                "SELECT id FROM sync_runs WHERE sync_type = 'fetch' ORDER BY started_at DESC LIMIT 1"
            )
            if not last_run:
                return {"added": [], "removed": [], "unchanged": []}
            rows = await conn.fetch(
                "SELECT * FROM prefix_history WHERE asn_id = $1 AND sync_run_id = $2 ORDER BY changed_at DESC",
                asn_id, last_run["id"],
            )
            added = [dict(r) for r in rows if r["action"] == "added"]
            removed = [dict(r) for r in rows if r["action"] == "removed"]
            return {"added": added, "removed": removed}

    @router.get("/{asn_id}/history")
    async def get_history(asn_id: int, limit: int = 100, offset: int = 0, current_user: dict = Depends(get_current_user)):
        if limit < 1:
            limit = 1
        if limit > 1000:
            limit = 1000
        if offset < 0:
            offset = 0
        async with pool.acquire() as conn:
            total_row = await conn.fetchrow(
                "SELECT COUNT(*) as cnt FROM prefix_history WHERE asn_id = $1", asn_id
            )
            rows = await conn.fetch(
                "SELECT * FROM prefix_history WHERE asn_id = $1 ORDER BY changed_at DESC LIMIT $2 OFFSET $3",
                asn_id, limit, offset,
            )
            return {
                "items": [dict(r) for r in rows],
                "total": total_row["cnt"] if total_row else 0,
                "limit": limit,
                "offset": offset,
            }

    app.include_router(router)