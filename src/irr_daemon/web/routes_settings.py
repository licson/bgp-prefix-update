import os
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException

from irr_daemon.web.auth import require_role
from irr_daemon.web.notifications import NotificationService
from irr_daemon.config import settings

_ENV_OVERRIDES = {
    "routinator_url": "ROUTINATOR_URL",
    "display_name": "DISPLAY_NAME",
    "audit_log_retention_days": "AUDIT_LOG_RETENTION_DAYS",
    "timezone": "TIMEZONE",
    "smtp_host": "SMTP_HOST",
    "smtp_port": "SMTP_PORT",
    "smtp_user": "SMTP_USER",
    "smtp_password": "SMTP_PASSWORD",
    "ui_theme": "",
}


async def resolve_setting(pool, key: str, default: str | None = None) -> str | None:
    """Resolve a setting value from DB, then env var, then pydantic settings default."""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("SELECT value FROM system_settings WHERE key = $1", key)
        if row and row["value"]:
            return row["value"]
    env_name = _ENV_OVERRIDES.get(key)
    if env_name:
        env_val = os.environ.get(env_name)
        if env_val:
            return env_val
    return getattr(settings, key, default)


async def _run_audit_log_cleanup_bg(pool, task_id: int, triggered_by: str):
    from irr_daemon.web.tasks import get_task_manager
    task_manager = get_task_manager(pool)
    await task_manager.start_task(task_id)
    try:
        retention_days_str = await resolve_setting(pool, "audit_log_retention_days")
        retention_days = int(retention_days_str) if retention_days_str else 0
        if retention_days <= 0:
            await task_manager.complete_task(task_id, {"skipped": True, "reason": "retention disabled"})
            return
        cutoff = datetime.utcnow() - timedelta(days=retention_days)
        async with pool.acquire() as conn:
            result = await conn.execute(
                "DELETE FROM audit_logs WHERE created_at < $1",
                cutoff,
            )
        # asyncpg returns a status string like "DELETE 42"
        deleted = int(result.split()[-1]) if result.split() else 0
        await task_manager.complete_task(task_id, {"deleted": deleted, "retention_days": retention_days})
    except Exception as e:
        error_msg = str(e) or f"{e.__class__.__name__}"
        await task_manager.fail_task(task_id, error_msg)
        ns = NotificationService(pool)
        await ns.create("error", f"Audit log cleanup failed: {error_msg}")


def register_settings_routes(app, pool, audit_logger):
    router = APIRouter(prefix="/api/settings", tags=["settings"])

    @router.get("")
    async def get_settings(current_user: dict = Depends(require_role("admin"))):
        async with pool.acquire() as conn:
            rows = await conn.fetch("SELECT * FROM system_settings ORDER BY key")
            settings = {}
            for row in rows:
                settings[row["key"]] = {
                    "value": row["value"],
                    "source": "db",
                    "updated_at": row["updated_at"].isoformat() if row["updated_at"] else None,
                }
            for key, env_name in _ENV_OVERRIDES.items():
                env_val = os.environ.get(env_name)
                if env_val:
                    settings[key] = {
                        "value": env_val,
                        "source": "env",
                        "updated_at": None,
                    }
            return settings

    @router.put("")
    async def update_settings(
        payload: dict,
        current_user: dict = Depends(require_role("admin")),
    ):
        unknown_keys = set(payload.keys()) - _ENV_OVERRIDES.keys()
        if unknown_keys:
            raise HTTPException(
                status_code=422,
                detail=f"Unknown settings keys: {', '.join(sorted(unknown_keys))}",
            )
        async with pool.acquire() as conn:
            for key, value in payload.items():
                await conn.execute(
                    "INSERT INTO system_settings (key, value, updated_at) VALUES ($1, $2, $3) "
                    "ON CONFLICT (key) DO UPDATE SET value = $2, updated_at = $3",
                    key, str(value) if value is not None else None, datetime.utcnow(),
                )
                await audit_logger.log(
                    current_user["sub"], current_user["username"],
                    "update_settings", "settings", key,
                    details=f"Setting '{key}' changed",
                    role=current_user.get("role"),
                )
        return {"updated": True}

    app.include_router(router)