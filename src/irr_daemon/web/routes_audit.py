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
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        limit: int = 25,
        offset: int = 0,
        current_user: dict = Depends(get_current_user),
    ):
        audit = AuditLogger(pool)
        logs = await audit.list_logs(
            username=username,
            action=action,
            resource_type=resource_type,
            date_from=date_from,
            date_to=date_to,
            limit=limit,
            offset=offset,
        )
        return logs

    @router.get("/usernames")
    async def list_usernames(search: Optional[str] = None, current_user: dict = Depends(get_current_user)):
        async with pool.acquire() as conn:
            if search:
                rows = await conn.fetch("SELECT DISTINCT username FROM audit_logs WHERE username ILIKE $1 ORDER BY username LIMIT 10", f"%{search}%")
            else:
                rows = await conn.fetch("SELECT DISTINCT username FROM audit_logs ORDER BY username LIMIT 10")
            return [r["username"] for r in rows]

    @router.get("/actions")
    async def list_action_types(current_user: dict = Depends(get_current_user)):
        async with pool.acquire() as conn:
            rows = await conn.fetch("SELECT DISTINCT action FROM audit_logs ORDER BY action")
            return [r["action"] for r in rows]

    app.include_router(router)
