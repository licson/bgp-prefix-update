import asyncio
import logging
from datetime import datetime
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import asyncpg

from irr_daemon.config import settings
from irr_daemon.db.connection import create_pool, wait_for_db
from irr_daemon.db.migrations import run_migrations
from irr_daemon.vault.manager import VaultManager
from irr_daemon.web.routes_settings import resolve_setting
from irr_daemon.scheduler.manager import SchedulerManager

logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
log = logging.getLogger(__name__)

pool: asyncpg.Pool | None = None
vault_manager: VaultManager | None = None
scheduler_manager: SchedulerManager | None = None
SPA_DIR = Path("/app/web/dist")


@asynccontextmanager
async def lifespan(app: FastAPI):
    global pool, vault_manager, scheduler_manager
    log.info("Starting irr-rpki-router-sync-daemon...")
    pool = await create_pool()
    await wait_for_db(pool)
    await run_migrations()

    vault_key = settings.effective_vault_key
    if vault_key:
        vault_manager = VaultManager(vault_key)
    else:
        log.warning("No VAULT_MASTER_KEY set; vault unavailable")

    # Register routes after pool/vault are initialized
    from irr_daemon.web.audit import AuditLogger
    from irr_daemon.web.routes_auth import register_auth_routes
    from irr_daemon.web.routes_audit import register_audit_routes
    from irr_daemon.web.routes_asns import register_asn_routes
    from irr_daemon.web.routes_routers import register_router_routes
    from irr_daemon.web.routes_vault import register_vault_routes
    from irr_daemon.web.routes_exclusions import register_exclusion_routes
    from irr_daemon.web.routes_device_groups import register_device_group_routes
    from irr_daemon.web.routes_notifications import register_notification_routes
    from irr_daemon.web.routes_settings import register_settings_routes
    from irr_daemon.web.routes_tasks import register_task_routes

    def _get_audit():
        return AuditLogger(pool)

    audit = _get_audit()
    from irr_daemon.web import auth
    auth.set_audit_logger(audit)

    register_auth_routes(app, pool, audit)
    register_audit_routes(app, pool)
    register_asn_routes(app, pool, _get_audit())
    register_router_routes(app, pool, _get_audit())
    register_vault_routes(app, pool, _get_audit(), vault_manager)
    register_device_group_routes(app, pool, _get_audit())
    register_exclusion_routes(app, pool, _get_audit())
    register_notification_routes(app, pool)
    register_settings_routes(app, pool, _get_audit())
    register_task_routes(app, pool)

    # Register SPA catch-all AFTER API routes so API routes take priority
    if SPA_DIR.exists() and (SPA_DIR / "index.html").exists():
        app.mount("/assets", StaticFiles(directory=str(SPA_DIR / "assets")), name="spa_assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        async def serve_spa(full_path: str):
            if full_path.startswith("api/"):
                raise HTTPException(status_code=404)
            # Serve real files from the dist root (Vite public/ assets such
            # as banner.jpg or favicon.ico) before the SPA fallback.
            candidate = (SPA_DIR / full_path).resolve()
            if candidate.is_file() and SPA_DIR.resolve() in candidate.parents:
                return FileResponse(str(candidate))
            index = SPA_DIR / "index.html"
            if not index.exists():
                raise HTTPException(status_code=404)
            return FileResponse(str(index))

    # Mark stale background tasks as failed on startup
    if pool:
        async with pool.acquire() as conn:
            await conn.execute(
                "UPDATE background_tasks SET status = 'failed', completed_at = $1, error = $2 "
                "WHERE status IN ('pending', 'running')",
                datetime.utcnow(), "Daemon restarted before task completed",
            )

    # Start scheduler
    if pool:
        async with pool.acquire() as conn:
            tz_row = await conn.fetchrow("SELECT value FROM system_settings WHERE key = 'timezone'")
        tz = tz_row["value"] if tz_row and tz_row["value"] else settings.timezone
        scheduler_manager = SchedulerManager(pool, timezone=tz)
        await scheduler_manager.load_from_db()
        scheduler_manager.start()

    yield
    if scheduler_manager:
        scheduler_manager.shutdown()
    if pool:
        await pool.close()
    log.info("Shutdown complete.")


app = FastAPI(title="IRR/RPKI Router Sync Daemon", lifespan=lifespan)


@app.get("/health")
async def health():
    global pool
    status = {"database": "unreachable", "routinator": "unreachable", "status": "degraded"}
    if pool:
        try:
            async with pool.acquire() as conn:
                await conn.execute("SELECT 1")
            status["database"] = "ok"
        except Exception:
            pass
    import httpx
    try:
        routinator_url = await resolve_setting(pool, "routinator_url")
        async with httpx.AsyncClient(timeout=5) as client:
            r = await client.get(f"{routinator_url}/api/v1/status")
            if r.status_code == 200:
                status["routinator"] = "ok"
    except Exception:
        pass
    if status["database"] == "ok" and status["routinator"] == "ok":
        status["status"] = "ok"
    return status


def main():
    import uvicorn
    uvicorn.run("irr_daemon.main:app", host="0.0.0.0", port=settings.listen_port, log_level=settings.log_level)


if __name__ == "__main__":
    main()
