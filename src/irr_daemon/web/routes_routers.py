import asyncio
import logging
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Set

from irr_daemon.web.auth import get_current_user, require_role
from irr_daemon.web.tasks import get_task_manager
from irr_daemon.web.notifications import NotificationService
from irr_daemon.web.pagination import paginated_response
from irr_daemon.web.routes_settings import resolve_setting
from irr_daemon.router.targets import get_asns_for_router
from irr_daemon.router.deployer import RouterDeployer, RouterConnection
from irr_daemon.config.generator import AsnConfig, compute_expected_prefix_list_names
from irr_daemon.sync_runner import SyncRunner
from irr_daemon.config import settings

log = logging.getLogger(__name__)

_generator: Optional['ConfigGenerator'] = None


def _get_generator():
    from irr_daemon.config.generator import ConfigGenerator
    global _generator
    if _generator is None:
        _generator = ConfigGenerator()
    assert _generator is not None
    return _generator


def _make_progress_cb(task_manager, task_id: int):
    async def cb(current: int, total: int, message: str, step: Optional[str] = None):
        progress = int((current / total) * 100) if total > 0 else 0
        await task_manager.update_progress(task_id, progress, message, step=step)
    return cb


async def _run_force_update_bg(pool, task_id: int, router_id: int, triggered_by: str):
    task_manager = get_task_manager(pool)
    await task_manager.start_task(task_id)
    from irr_daemon.vault.manager import VaultManager
    vault_key = settings.effective_vault_key
    vault_manager = VaultManager(vault_key) if vault_key else None
    runner = SyncRunner(pool, await resolve_setting(pool, "routinator_url"), vault_manager)
    try:
        result = await runner.push_single_router(router_id, force=True, progress_cb=_make_progress_cb(task_manager, task_id))
        if result.get("error"):
            await task_manager.fail_task(task_id, result["error"])
        else:
            await task_manager.complete_task(task_id, result)
    except Exception as e:
        log.error("Force update task %d failed: %s", task_id, e, exc_info=True)
        error_msg = str(e) or f"{e.__class__.__name__}"
        await task_manager.fail_task(task_id, error_msg)
        ns = NotificationService(pool)
        await ns.create("error", f"Force update failed for router {router_id}: {error_msg}")


async def _run_router_scan_bg(pool, task_id: int, router_id: int, triggered_by: str):
    task_manager = get_task_manager(pool)
    await task_manager.start_task(task_id)
    from irr_daemon.vault.manager import VaultManager
    vault_key = settings.effective_vault_key
    vault_manager = VaultManager(vault_key) if vault_key else None

    try:
        await task_manager.update_progress(task_id, 10, "Connecting to router...", step="connecting")

        async with pool.acquire() as conn:
            router = await conn.fetchrow("SELECT * FROM routers WHERE id = $1", router_id)
            if not router:
                await task_manager.fail_task(task_id, "Router not found")
                return
            vault_row = await conn.fetchrow("SELECT * FROM vault_entries WHERE router_id = $1", router_id)

        if not vault_manager or not vault_row:
            await task_manager.fail_task(task_id, "No vault credentials for router")
            return

        encrypted = {"password": vault_row.get("encrypted_password"), "private_key": vault_row.get("encrypted_private_key")}
        decrypted = vault_manager.retrieve(encrypted)
        conn_info = RouterConnection(
            hostname=router["hostname"], port=router["port"],
            username=vault_row.get("username", ""),
            password=decrypted.get("password"), private_key=decrypted.get("private_key"),
        )
        VaultManager.discard(decrypted)

        await task_manager.update_progress(task_id, 30, "Discovering prefix lists...", step="scanning")

        deployer = RouterDeployer()
        discovered = await deployer.discover_prefix_lists(router["platform"], conn_info)

        await task_manager.update_progress(task_id, 60, "Computing expected names...", step="comparing")

        async with pool.acquire() as conn:
            asns = await get_asns_for_router(conn, router_id)
        asn_configs = [AsnConfig(asn=a["asn"], naming_format_v4=a.get("naming_format_v4", "AS%d-PO"), naming_format_v6=a.get("naming_format_v6", "AS%d-PO-v6")) for a in asns]
        expected = compute_expected_prefix_list_names(asn_configs)
        stale = discovered - expected

        await task_manager.update_progress(task_id, 80, "Storing scan results...", step="storing")

        async with pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO router_prefix_list_scans (router_id, managed_count, stale_count, stale_names, scanned_at) "
                "VALUES ($1, $2, $3, $4, $5) "
                "ON CONFLICT (router_id) DO UPDATE SET "
                "managed_count = $2, stale_count = $3, stale_names = $4, scanned_at = $5, error_message = NULL",
                router_id, len(expected), len(stale), list(stale), datetime.utcnow(),
            )

        await task_manager.complete_task(task_id, {
            "managed_count": len(expected), "stale_count": len(stale), "stale_names": list(stale),
        })
    except Exception as e:
        log.error("Router scan task %d failed: %s", task_id, e, exc_info=True)
        try:
            async with pool.acquire() as conn:
                await conn.execute(
                    "INSERT INTO router_prefix_list_scans (router_id, managed_count, stale_count, stale_names, scanned_at, error_message) "
                    "VALUES ($1, 0, 0, $2, $3, $4) "
                    "ON CONFLICT (router_id) DO UPDATE SET error_message = $4",
                    router_id, [], datetime.utcnow(), str(e),
                )
        except Exception:
            pass
        error_msg = str(e) or f"{e.__class__.__name__}"
        await task_manager.fail_task(task_id, error_msg)
        ns = NotificationService(pool)
        await ns.create("error", f"Router scan failed for router {router_id}: {error_msg}")


async def _run_remove_stale_bg(pool, task_id: int, router_id: int, triggered_by: str):
    task_manager = get_task_manager(pool)
    await task_manager.start_task(task_id)
    from irr_daemon.vault.manager import VaultManager
    vault_key = settings.effective_vault_key
    vault_manager = VaultManager(vault_key) if vault_key else None

    try:
        await task_manager.update_progress(task_id, 10, "Connecting to router...", step="connecting")

        async with pool.acquire() as conn:
            router = await conn.fetchrow("SELECT * FROM routers WHERE id = $1", router_id)
            if not router:
                await task_manager.fail_task(task_id, "Router not found")
                return
            vault_row = await conn.fetchrow("SELECT * FROM vault_entries WHERE router_id = $1", router_id)

        if not vault_manager or not vault_row:
            await task_manager.fail_task(task_id, "No vault credentials for router")
            return

        encrypted = {"password": vault_row.get("encrypted_password"), "private_key": vault_row.get("encrypted_private_key")}
        decrypted = vault_manager.retrieve(encrypted)
        conn_info = RouterConnection(
            hostname=router["hostname"], port=router["port"],
            username=vault_row.get("username", ""),
            password=decrypted.get("password"), private_key=decrypted.get("private_key"),
        )
        VaultManager.discard(decrypted)

        await task_manager.update_progress(task_id, 30, "Discovering stale prefix lists...", step="scanning")

        async with pool.acquire() as conn:
            asns = await get_asns_for_router(conn, router_id)
        asn_configs = [AsnConfig(asn=a["asn"], naming_format_v4=a.get("naming_format_v4", "AS%d-PO"), naming_format_v6=a.get("naming_format_v6", "AS%d-PO-v6")) for a in asns]
        expected = compute_expected_prefix_list_names(asn_configs)

        deployer = RouterDeployer()
        result = await deployer.push_config_with_cleanup(
            router_id=router_id, config_text="",
            platform=router["platform"], conn_info=conn_info,
            expected_names=expected, dry_run=False,
        )

        await task_manager.update_progress(task_id, 80, "Updating scan record...", step="storing")

        async with pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO router_prefix_list_scans (router_id, managed_count, stale_count, stale_names, scanned_at) "
                "VALUES ($1, $2, $3, $4, $5) "
                "ON CONFLICT (router_id) DO UPDATE SET "
                "managed_count = $2, stale_count = $3, stale_names = $4, scanned_at = $5, error_message = NULL",
                router_id, len(expected), result.stale_count, result.stale_names or [], datetime.utcnow(),
            )

        if result.success:
            await task_manager.complete_task(task_id, {
                "stale_removed": result.stale_count, "stale_names": result.stale_names,
            })
        else:
            await task_manager.fail_task(task_id, result.error or "Stale removal failed")
    except Exception as e:
        log.error("Remove stale task %d failed: %s", task_id, e, exc_info=True)
        error_msg = str(e) or f"{e.__class__.__name__}"
        await task_manager.fail_task(task_id, error_msg)
        ns = NotificationService(pool)
        await ns.create("error", f"Stale prefix removal failed for router {router_id}: {error_msg}")


async def _build_router_config(pool, router_id: int) -> str:
    from irr_daemon.merge.aggregate import AggregatedPrefix

    async with pool.acquire() as conn:
        router = await conn.fetchrow("SELECT * FROM routers WHERE id = $1", router_id)
        if not router:
            raise HTTPException(status_code=404, detail="Router not found")
        asns = await get_asns_for_router(conn, router_id)

    if not asns:
        return ""

    asn_ids = [a["id"] for a in asns]
    async with pool.acquire() as conn:
        batch_prefixes = await conn.fetch(
            "SELECT * FROM prefixes WHERE asn_id = ANY($1::int[])", asn_ids
        )
    prefixes_by_asn: dict = {}
    for pr in batch_prefixes:
        asn_id = pr["asn_id"]
        asn_row = next((a for a in asns if a["id"] == asn_id), None)
        irr_sources = set((pr["irr_sources"] or "").split(",")) if asn_row else set()
        real_asn = asn_row["asn"] if asn_row else 0
        if real_asn not in prefixes_by_asn:
            prefixes_by_asn[real_asn] = []
        prefixes_by_asn[real_asn].append(AggregatedPrefix(
            prefix=pr["prefix"],
            origin_asn=pr["origin_asn"],
            ip_version=pr["ip_version"],
            irr_sources=irr_sources,
        ))

    asn_configs = [
        AsnConfig(
            asn=a["asn"],
            naming_format_v4=a.get("naming_format_v4", "AS%d-PO"),
            naming_format_v6=a.get("naming_format_v6", "AS%d-PO-v6"),
            max_prefix_length_v4=a.get("max_prefix_length_v4", 24),
            max_prefix_length_v6=a.get("max_prefix_length_v6", 48),
        )
        for a in asns
    ]

    generator = _get_generator()
    return generator.generate(
        router["platform"], asn_configs, prefixes_by_asn
    )


def register_router_routes(app, pool, audit_logger):
    router = APIRouter(prefix="/api/routers", tags=["routers"])
    task_manager = get_task_manager(pool)

    class RouterCreate(BaseModel):
        name: str
        hostname: str
        port: int = 22
        platform: str
        dry_run: bool = True

    class RouterUpdate(BaseModel):
        name: Optional[str] = None
        hostname: Optional[str] = None
        port: Optional[int] = None
        platform: Optional[str] = None
        dry_run: Optional[bool] = None

    @router.get("")
    async def list_routers(
        limit: int = 25,
        offset: int = 0,
        current_user: dict = Depends(get_current_user),
    ):
        if limit < 1:
            limit = 1
        if limit > 500:
            limit = 500
        if offset < 0:
            offset = 0
        async with pool.acquire() as conn:
            total_row = await conn.fetchrow("SELECT COUNT(*) as cnt FROM routers")
            rows = await conn.fetch(
                "SELECT * FROM routers ORDER BY name LIMIT $1 OFFSET $2",
                limit, offset,
            )
            router_ids = [r["id"] for r in rows]
            groups_by_router: dict[int, list[str]] = {}
            if router_ids:
                group_rows = await conn.fetch(
                    "SELECT rgm.router_id, dg.name FROM device_groups dg "
                    "JOIN router_group_members rgm ON dg.id = rgm.group_id "
                    "WHERE rgm.router_id = ANY($1::int[]) ORDER BY dg.name",
                    router_ids,
                )
                for gr in group_rows:
                    gid = gr["router_id"]
                    if gid not in groups_by_router:
                        groups_by_router[gid] = []
                    groups_by_router[gid].append(gr["name"])
            items = []
            for r in rows:
                rd = dict(r)
                group_names = groups_by_router.get(r["id"])
                rd["groups"] = ", ".join(group_names) if group_names else None
                items.append(rd)
            return paginated_response(
                items=items,
                total=total_row["cnt"] if total_row else 0,
                limit=limit,
                offset=offset,
            )

    @router.post("")
    async def create_router(req: RouterCreate, current_user: dict = Depends(require_role("operator"))):
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                "INSERT INTO routers (name, hostname, port, platform, dry_run, enabled, created_at, updated_at) "
                "VALUES ($1, $2, $3, $4, $5, true, $6, $7) RETURNING id",
                req.name, req.hostname, req.port, req.platform, req.dry_run,
                datetime.utcnow(), datetime.utcnow(),
            )
            await audit_logger.log(current_user["sub"], current_user["username"], "create_router", "router", str(row["id"]), role=current_user.get("role"))
            return {"id": row["id"], "name": req.name}

    @router.put("/{router_id}")
    async def update_router(router_id: int, req: RouterUpdate, current_user: dict = Depends(require_role("operator"))):
        fields = []
        values = []
        idx = 1
        for field, value in req.model_dump(exclude_none=True).items():
            if field in ("name", "hostname", "port", "platform", "dry_run"):
                fields.append(f"{field} = ${idx}")
                values.append(value)
                idx += 1
        if not fields:
            raise HTTPException(status_code=400, detail="No fields to update")
        fields.append(f"updated_at = ${idx}")
        values.append(datetime.utcnow())
        values.append(router_id)
        query = f"UPDATE routers SET {', '.join(fields)} WHERE id = ${idx + 1}"
        async with pool.acquire() as conn:
            result = await conn.execute(query, *values)
            if result == "UPDATE 0":
                raise HTTPException(status_code=404, detail="Router not found")
            await audit_logger.log(current_user["sub"], current_user["username"], "update_router", "router", str(router_id), role=current_user.get("role"))
            return {"updated": True}

    @router.delete("/{router_id}")
    async def delete_router(router_id: int, current_user: dict = Depends(require_role("operator"))):
        async with pool.acquire() as conn:
            row = await conn.fetchrow("DELETE FROM routers WHERE id = $1 RETURNING name", router_id)
            if not row:
                raise HTTPException(status_code=404, detail="Router not found")
            await audit_logger.log(current_user["sub"], current_user["username"], "delete_router", "router", str(router_id), role=current_user.get("role"))
            return {"deleted": row["name"]}

    @router.get("/{router_id}/status")
    async def get_router_status(router_id: int, current_user: dict = Depends(get_current_user)):
        async with pool.acquire() as conn:
            row = await conn.fetchrow("SELECT * FROM routers WHERE id = $1", router_id)
            if not row:
                raise HTTPException(status_code=404, detail="Router not found")
            return dict(row)

    @router.post("/{router_id}/dry-run")
    async def toggle_dry_run(router_id: int, dry_run: bool, current_user: dict = Depends(require_role("operator"))):
        async with pool.acquire() as conn:
            await conn.execute(
                "UPDATE routers SET dry_run = $1, updated_at = $2 WHERE id = $3",
                dry_run, datetime.utcnow(), router_id,
            )
            await audit_logger.log(current_user["sub"], current_user["username"], "toggle_dry_run", "router", str(router_id), role=current_user.get("role"))
            return {"dry_run": dry_run}

    @router.get("/{router_id}/preview")
    async def get_config_preview(router_id: int, current_user: dict = Depends(get_current_user)):
        config_text = await _build_router_config(pool, router_id)
        await audit_logger.log(current_user["sub"], current_user["username"], "preview_config", "router", str(router_id), role=current_user.get("role"))
        return {"preview": config_text, "router_id": router_id}

    @router.post("/{router_id}/force-update")
    async def force_update(router_id: int, current_user: dict = Depends(require_role("operator"))):
        async with pool.acquire() as conn:
            router = await conn.fetchrow("SELECT * FROM routers WHERE id = $1", router_id)
            if not router:
                raise HTTPException(status_code=404, detail="Router not found")

        if router["dry_run"]:
            raise HTTPException(
                status_code=400,
                detail="Router is in dry-run mode. Use GET /api/routers/{id}/preview to view the config preview.",
            )

        task_id = await task_manager.create_task("force_update", triggered_by=current_user["username"])
        asyncio.create_task(_run_force_update_bg(pool, task_id, router_id, current_user["username"]))
        await audit_logger.log(current_user["sub"], current_user["username"], "force_update", "router", str(router_id), role=current_user.get("role"))
        return {"task_id": task_id}

    @router.post("/{router_id}/scan")
    async def scan_router(router_id: int, current_user: dict = Depends(require_role("operator"))):
        async with pool.acquire() as conn:
            router = await conn.fetchrow("SELECT id FROM routers WHERE id = $1", router_id)
            if not router:
                raise HTTPException(status_code=404, detail="Router not found")
        task_id = await task_manager.create_task("router_scan", triggered_by=current_user["username"])
        asyncio.create_task(_run_router_scan_bg(pool, task_id, router_id, current_user["username"]))
        await audit_logger.log(current_user["sub"], current_user["username"], "scan_router", "router", str(router_id), role=current_user.get("role"))
        return {"task_id": task_id}

    @router.get("/{router_id}/stale-preview")
    async def stale_preview(router_id: int, current_user: dict = Depends(get_current_user)):
        async with pool.acquire() as conn:
            scan = await conn.fetchrow(
                "SELECT managed_count, stale_count, stale_names, scanned_at, error_message "
                "FROM router_prefix_list_scans WHERE router_id = $1",
                router_id,
            )
            router = await conn.fetchrow("SELECT platform FROM routers WHERE id = $1", router_id)
            if not router:
                raise HTTPException(status_code=404, detail="Router not found")
        managed = scan["managed_count"] if scan else 0
        stale = scan["stale_count"] if scan else 0
        stale_names = scan["stale_names"] if scan and scan["stale_names"] else []
        scanned_at = scan["scanned_at"].isoformat() if scan and scan["scanned_at"] else None
        error_message = scan["error_message"] if scan else None

        preview = ""
        if stale_names and router:
            from irr_daemon.config.generator import ConfigGenerator
            gen = ConfigGenerator()
            preview = gen.generate_stale_removal(router["platform"], stale_names)

        return {
            "preview": preview,
            "managed_count": managed,
            "stale_count": stale,
            "scanned_at": scanned_at,
            "error_message": error_message,
        }

    @router.post("/{router_id}/remove-stale")
    async def remove_stale(router_id: int, current_user: dict = Depends(require_role("operator"))):
        async with pool.acquire() as conn:
            router = await conn.fetchrow("SELECT * FROM routers WHERE id = $1", router_id)
            if not router:
                raise HTTPException(status_code=404, detail="Router not found")
        if router["dry_run"]:
            raise HTTPException(status_code=400, detail="Router is in dry-run mode. Use GET stale-preview to view removal commands.")
        task_id = await task_manager.create_task("remove_stale", triggered_by=current_user["username"])
        asyncio.create_task(_run_remove_stale_bg(pool, task_id, router_id, current_user["username"]))
        await audit_logger.log(current_user["sub"], current_user["username"], "remove_stale", "router", str(router_id), role=current_user.get("role"))
        return {"task_id": task_id}

    app.include_router(router)
