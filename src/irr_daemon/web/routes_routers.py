import asyncio
import logging
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional

from irr_daemon.web.auth import get_current_user, require_role
from irr_daemon.web.tasks import get_task_manager
from irr_daemon.web.pagination import paginated_response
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
    runner = SyncRunner(pool, settings.routinator_url, vault_manager)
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


async def _build_router_config(pool, router_id: int) -> str:
    from irr_daemon.merge.aggregate import AggregatedPrefix
    from irr_daemon.config.generator import AsnConfig

    async with pool.acquire() as conn:
        router = await conn.fetchrow("SELECT * FROM routers WHERE id = $1", router_id)
        if not router:
            raise HTTPException(status_code=404, detail="Router not found")
        asns = await conn.fetch("SELECT * FROM asns WHERE enabled = true")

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
            return paginated_response(
                items=[dict(r) for r in rows],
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

    app.include_router(router)
