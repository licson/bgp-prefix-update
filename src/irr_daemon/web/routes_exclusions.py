import asyncio
import logging
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from irr_daemon.web.auth import get_current_user, require_role
from irr_daemon.web.tasks import get_task_manager
from irr_daemon.web.notifications import NotificationService
from irr_daemon.web.routes_settings import resolve_setting
from irr_daemon.sync_runner import SyncRunner
from irr_daemon.config import settings

log = logging.getLogger(__name__)


class ExclusionCreate(BaseModel):
    prefix: str
    ip_version: int = 4


class ASNExclusionCreate(BaseModel):
    asn: int


def _make_progress_cb(task_manager, task_id: int):
    async def cb(current: int, total: int, message: str, step: Optional[str] = None):
        progress = int((current / total) * 100) if total > 0 else 0
        await task_manager.update_progress(task_id, progress, message, step=step)
    return cb


async def _run_fetch_cycle_bg(pool, task_id: int, triggered_by: str):
    task_manager = get_task_manager(pool)
    await task_manager.start_task(task_id)
    from irr_daemon.vault.manager import VaultManager
    vault_key = settings.effective_vault_key
    vault_manager = VaultManager(vault_key) if vault_key else None
    runner = SyncRunner(pool, await resolve_setting(pool, "routinator_url"), vault_manager)
    try:
        results = await runner.run_fetch_cycle(progress_cb=_make_progress_cb(task_manager, task_id))
        await task_manager.complete_task(task_id, results)
    except Exception as e:
        log.error("Fetch cycle task %d failed: %s", task_id, e, exc_info=True)
        error_msg = str(e) or f"{e.__class__.__name__}"
        await task_manager.fail_task(task_id, error_msg)
        ns = NotificationService(pool)
        await ns.create("error", f"Fetch cycle failed: {error_msg}")


async def _run_push_cycle_bg(pool, task_id: int, triggered_by: str):
    task_manager = get_task_manager(pool)
    await task_manager.start_task(task_id)
    from irr_daemon.vault.manager import VaultManager
    vault_key = settings.effective_vault_key
    vault_manager = VaultManager(vault_key) if vault_key else None
    runner = SyncRunner(pool, await resolve_setting(pool, "routinator_url"), vault_manager)
    try:
        results = await runner.run_push_cycle(progress_cb=_make_progress_cb(task_manager, task_id))
        await task_manager.complete_task(task_id, results)
    except Exception as e:
        log.error("Push cycle task %d failed: %s", task_id, e, exc_info=True)
        error_msg = str(e) or f"{e.__class__.__name__}"
        await task_manager.fail_task(task_id, error_msg)
        ns = NotificationService(pool)
        await ns.create("error", f"Push cycle failed: {error_msg}")


async def _run_bogon_sync_bg(pool, task_id: int, triggered_by: str):
    task_manager = get_task_manager(pool)
    await task_manager.start_task(task_id)
    from irr_daemon.merge.merger import PrefixMerger
    from irr_daemon.rpki.client import RoutinatorClient
    merger = PrefixMerger(routinator_client=RoutinatorClient(await resolve_setting(pool, "routinator_url")))
    try:
        await task_manager.update_progress(task_id, 5, "Downloading bogon lists...", step="downloading")
        prefixes = await merger.sync_bogon_lists()

        total = len(prefixes)
        await task_manager.update_progress(task_id, 20, f"Downloaded {total} bogon prefixes", step="downloading")

        async with pool.acquire() as conn:
            await task_manager.update_progress(task_id, 30, "Clearing existing bogon prefixes...", step="clearing")
            await conn.execute("DELETE FROM bogon_prefixes")

            if total == 0:
                await task_manager.update_progress(task_id, 95, "No prefixes to insert", step="inserting")
            else:
                await task_manager.update_progress(task_id, 40, f"Inserting {total} prefixes...", step="inserting")

                batch_size = 500
                rows = [(prefix, 6 if ":" in prefix else 4, datetime.utcnow()) for prefix in prefixes]
                for i in range(0, total, batch_size):
                    batch = rows[i:i + batch_size]
                    await conn.executemany(
                        "INSERT INTO bogon_prefixes (prefix, ip_version, synced_at) VALUES ($1, $2, $3)",
                        batch,
                    )
                    inserted = min(i + batch_size, total)
                    pct = 40 + int((inserted / total) * 55)
                    await task_manager.update_progress(task_id, pct, f"Inserted {inserted}/{total} prefixes", step="inserting")

        await task_manager.complete_task(task_id, {"count": total})
    except Exception as e:
        log.error("Bogon sync task %d failed: %s", task_id, e, exc_info=True)
        error_msg = str(e) or f"{e.__class__.__name__}"
        await task_manager.fail_task(task_id, error_msg)
        ns = NotificationService(pool)
        await ns.create("error", f"Bogon sync failed: {error_msg}")


def register_exclusion_routes(app, pool, audit_logger):
    router = APIRouter(prefix="/api", tags=["exclusions-schedule"])
    task_manager = get_task_manager(pool)

    @router.get("/exclusions")
    async def list_exclusions(current_user: dict = Depends(get_current_user)):
        async with pool.acquire() as conn:
            rows = await conn.fetch("SELECT id, prefix, ip_version, added_by, added_at FROM custom_exclusions ORDER BY prefix")
            return [dict(r) for r in rows]

    @router.post("/exclusions")
    async def create_exclusion(req: ExclusionCreate, current_user: dict = Depends(require_role("operator"))):
        async with pool.acquire() as conn:
            try:
                row = await conn.fetchrow(
                    "INSERT INTO custom_exclusions (prefix, ip_version, added_by, added_at) "
                    "VALUES ($1, $2, $3, $4) RETURNING id",
                    req.prefix, req.ip_version, current_user["username"], datetime.utcnow(),
                )
            except Exception as e:
                if "unique" in str(e).lower():
                    raise HTTPException(status_code=409, detail="Exclusion already exists")
                raise
            await audit_logger.log(current_user["sub"], current_user["username"], "add_exclusion", "exclusion", req.prefix, role=current_user.get("role"))
            return {"id": row["id"], "prefix": req.prefix}

    @router.get("/exclusions/asns")
    async def list_asn_exclusions(current_user: dict = Depends(get_current_user)):
        async with pool.acquire() as conn:
            rows = await conn.fetch("SELECT id, asn, added_by, added_at FROM asn_exclusions ORDER BY asn")
            return [dict(r) for r in rows]

    @router.post("/exclusions/asns")
    async def create_asn_exclusion(req: ASNExclusionCreate, current_user: dict = Depends(require_role("operator"))):
        if req.asn < 1 or req.asn > 4294967295:
            raise HTTPException(status_code=422, detail="ASN must be between 1 and 4294967295")
        async with pool.acquire() as conn:
            try:
                row = await conn.fetchrow(
                    "INSERT INTO asn_exclusions (asn, added_by, added_at) "
                    "VALUES ($1, $2, $3) RETURNING id",
                    req.asn, current_user["username"], datetime.utcnow(),
                )
            except Exception as e:
                if "unique" in str(e).lower():
                    raise HTTPException(status_code=409, detail="ASN exclusion already exists")
                raise
            await audit_logger.log(current_user["sub"], current_user["username"], "add_asn_exclusion", "asn_exclusion", str(req.asn), role=current_user.get("role"))
            return {"id": row["id"], "asn": req.asn}

    @router.delete("/exclusions/asns/{asn}")
    async def delete_asn_exclusion(asn: int, current_user: dict = Depends(require_role("operator"))):
        if asn < 1 or asn > 4294967295:
            raise HTTPException(status_code=422, detail="ASN must be between 1 and 4294967295")
        async with pool.acquire() as conn:
            row = await conn.fetchrow("DELETE FROM asn_exclusions WHERE asn = $1 RETURNING asn", asn)
            if not row:
                raise HTTPException(status_code=404, detail="ASN exclusion not found")
            await audit_logger.log(current_user["sub"], current_user["username"], "delete_asn_exclusion", "asn_exclusion", str(asn), role=current_user.get("role"))
            return {"deleted": row["asn"]}

    @router.delete("/exclusions/{exclusion_id}")
    async def delete_exclusion(exclusion_id: int, current_user: dict = Depends(require_role("operator"))):
        async with pool.acquire() as conn:
            row = await conn.fetchrow("DELETE FROM custom_exclusions WHERE id = $1 RETURNING prefix", exclusion_id)
            if not row:
                raise HTTPException(status_code=404, detail="Exclusion not found")
            await audit_logger.log(current_user["sub"], current_user["username"], "delete_exclusion", "exclusion", row["prefix"], role=current_user.get("role"))
            return {"deleted": row["prefix"]}

    @router.get("/bogons/status")
    async def bogon_status(current_user: dict = Depends(get_current_user)):
        async with pool.acquire() as conn:
            row = await conn.fetchrow("SELECT COUNT(*) as count, MAX(synced_at) as last_sync FROM bogon_prefixes")
            return {"count": row["count"], "last_sync": row["last_sync"].isoformat() if row["last_sync"] else None}

    @router.post("/bogons/sync")
    async def trigger_bogon_sync(current_user: dict = Depends(require_role("operator"))):
        if await task_manager.is_running("bogon_sync"):
            raise HTTPException(status_code=409, detail="Bogon sync is already running")
        task_id = await task_manager.create_task("bogon_sync", triggered_by=current_user["username"])
        asyncio.create_task(_run_bogon_sync_bg(pool, task_id, current_user["username"]))
        await audit_logger.log(current_user["sub"], current_user["username"], "trigger_bogon_sync", "system", role=current_user.get("role"))
        return {"task_id": task_id}

    @router.get("/schedule")
    async def get_schedule(current_user: dict = Depends(get_current_user)):
        async with pool.acquire() as conn:
            rows = await conn.fetch("SELECT * FROM schedule_config ORDER BY job_type")
            result = []
            for row in rows:
                item = dict(row)
                if row["job_type"] in ("fetch", "push"):
                    last_run = await conn.fetchrow(
                        "SELECT status, completed_at FROM sync_runs WHERE sync_type = $1 ORDER BY started_at DESC LIMIT 1",
                        row["job_type"],
                    )
                    if last_run:
                        item["last_run_status"] = last_run["status"]
                        item["last_run_at"] = last_run["completed_at"].isoformat() if last_run["completed_at"] else None
                    else:
                        item["last_run_status"] = None
                        item["last_run_at"] = None
                else:
                    item["last_run_status"] = None
                    item["last_run_at"] = None
                result.append(item)
        return result

    @router.put("/schedule/{job_type}")
    async def update_schedule(job_type: str, cron_expression: str, enabled: bool = True,
                              current_user: dict = Depends(require_role("admin"))):
        from apscheduler.triggers.cron import CronTrigger
        try:
            CronTrigger.from_crontab(cron_expression)
        except Exception:
            raise HTTPException(status_code=422, detail="Invalid cron expression")
        async with pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO schedule_config (job_type, cron_expression, enabled, updated_at) "
                "VALUES ($1, $2, $3, $4) "
                "ON CONFLICT (job_type) DO UPDATE SET cron_expression = $2, enabled = $3, updated_at = $4",
                job_type, cron_expression, enabled, datetime.utcnow(),
            )
            await audit_logger.log(current_user["sub"], current_user["username"], "update_schedule", "schedule", job_type, role=current_user.get("role"))
        return {"updated": True}

    @router.post("/schedule/trigger-fetch")
    async def trigger_fetch(current_user: dict = Depends(require_role("operator"))):
        if await task_manager.is_running("fetch"):
            raise HTTPException(status_code=409, detail="Fetch cycle is already running")
        task_id = await task_manager.create_task("fetch", triggered_by=current_user["username"])
        asyncio.create_task(_run_fetch_cycle_bg(pool, task_id, current_user["username"]))
        await audit_logger.log(current_user["sub"], current_user["username"], "trigger_fetch", "system", role=current_user.get("role"))
        return {"task_id": task_id}

    @router.post("/schedule/trigger-push")
    async def trigger_push(current_user: dict = Depends(require_role("operator"))):
        if await task_manager.is_running("push"):
            raise HTTPException(status_code=409, detail="Push cycle is already running")
        task_id = await task_manager.create_task("push", triggered_by=current_user["username"])
        asyncio.create_task(_run_push_cycle_bg(pool, task_id, current_user["username"]))
        await audit_logger.log(current_user["sub"], current_user["username"], "trigger_push", "system", role=current_user.get("role"))
        return {"task_id": task_id}

    app.include_router(router)
