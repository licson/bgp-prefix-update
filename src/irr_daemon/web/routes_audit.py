from datetime import datetime
from fastapi import APIRouter, Depends
from typing import Optional

from irr_daemon.web.auth import get_current_user
from irr_daemon.web.audit import AuditLogger


def register_audit_routes(app, pool):
    router = APIRouter(prefix="/api/audit-logs", tags=["audit"])

    @router.get("")
    async def list_audit_logs(
        username: Optional[str] = None,
        action: Optional[str] = None,
        resource_type: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
        current_user: dict = Depends(get_current_user),
    ):
        audit = AuditLogger(pool)
        logs = await audit.list_logs(
            username=username,
            action=action,
            resource_type=resource_type,
            limit=limit,
            offset=offset,
        )
        return logs

    @router.get("/actions")
    async def list_action_types(current_user: dict = Depends(get_current_user)):
        async with pool.acquire() as conn:
            rows = await conn.fetch("SELECT DISTINCT action FROM audit_logs ORDER BY action")
            return [r["action"] for r in rows]

    app.include_router(router)
