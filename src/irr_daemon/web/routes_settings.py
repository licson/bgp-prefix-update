import os
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException

from irr_daemon.web.auth import require_role

_ENV_OVERRIDES = {
    "routinator_url": "ROUTINATOR_URL",
    "display_name": "DISPLAY_NAME",
    "audit_log_retention_days": "AUDIT_LOG_RETENTION_DAYS",
    "timezone": "TIMEZONE",
    "smtp_host": "SMTP_HOST",
    "smtp_port": "SMTP_PORT",
    "smtp_user": "SMTP_USER",
    "smtp_password": "SMTP_PASSWORD",
}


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