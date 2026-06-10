import logging
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, List

from irr_daemon.web.auth import get_current_user, require_role
from irr_daemon.web.pagination import paginated_response

log = logging.getLogger(__name__)


def register_device_group_routes(app, pool, audit_logger):
    router = APIRouter(prefix="/api/device-groups", tags=["device-groups"])

    class GroupCreate(BaseModel):
        name: str
        description: Optional[str] = None

    class GroupUpdate(BaseModel):
        name: Optional[str] = None
        description: Optional[str] = None

    @router.get("")
    async def list_groups(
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
            total_row = await conn.fetchrow("SELECT COUNT(*) as cnt FROM device_groups")
            rows = await conn.fetch(
                "SELECT * FROM device_groups ORDER BY name LIMIT $1 OFFSET $2",
                limit, offset,
            )
            group_ids = [r["id"] for r in rows]
            counts_by_group: dict[int, int] = {}
            if group_ids:
                count_rows = await conn.fetch(
                    "SELECT group_id, COUNT(*) as cnt FROM router_group_members "
                    "WHERE group_id = ANY($1::int[]) GROUP BY group_id",
                    group_ids,
                )
                for cr in count_rows:
                    counts_by_group[cr["group_id"]] = cr["cnt"]
            result = []
            for r in rows:
                group = dict(r)
                group["router_count"] = counts_by_group.get(r["id"], 0)
                result.append(group)
            return paginated_response(
                items=result,
                total=total_row["cnt"] if total_row else 0,
                limit=limit,
                offset=offset,
            )

    @router.post("")
    async def create_group(req: GroupCreate, current_user: dict = Depends(require_role("operator"))):
        async with pool.acquire() as conn:
            existing = await conn.fetchrow("SELECT id FROM device_groups WHERE name = $1", req.name)
            if existing:
                raise HTTPException(status_code=409, detail="Group name already exists")
            row = await conn.fetchrow(
                "INSERT INTO device_groups (name, description, created_at, updated_at) "
                "VALUES ($1, $2, $3, $4) RETURNING id",
                req.name, req.description, datetime.utcnow(), datetime.utcnow(),
            )
            await audit_logger.log(current_user["sub"], current_user["username"], "create_device_group", "device_group", str(row["id"]), role=current_user.get("role"))
            return {"id": row["id"], "name": req.name}

    @router.get("/{group_id}")
    async def get_group(group_id: int, current_user: dict = Depends(get_current_user)):
        async with pool.acquire() as conn:
            row = await conn.fetchrow("SELECT * FROM device_groups WHERE id = $1", group_id)
            if not row:
                raise HTTPException(status_code=404, detail="Group not found")
            members = await conn.fetch(
                "SELECT r.id, r.name, r.hostname, r.platform FROM routers r "
                "JOIN router_group_members rgm ON r.id = rgm.router_id "
                "WHERE rgm.group_id = $1 ORDER BY r.name",
                group_id,
            )
            return {
                **dict(row),
                "routers": [dict(m) for m in members],
            }

    @router.put("/{group_id}")
    async def update_group(group_id: int, req: GroupUpdate, current_user: dict = Depends(require_role("operator"))):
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
        values.append(group_id)
        query = f"UPDATE device_groups SET {', '.join(fields)} WHERE id = ${idx + 1}"
        async with pool.acquire() as conn:
            result = await conn.execute(query, *values)
            if result == "UPDATE 0":
                raise HTTPException(status_code=404, detail="Group not found")
            await audit_logger.log(current_user["sub"], current_user["username"], "update_device_group", "device_group", str(group_id), role=current_user.get("role"))
            return {"updated": True}

    @router.delete("/{group_id}")
    async def delete_group(group_id: int, current_user: dict = Depends(require_role("operator"))):
        async with pool.acquire() as conn:
            row = await conn.fetchrow("DELETE FROM device_groups WHERE id = $1 RETURNING name", group_id)
            if not row:
                raise HTTPException(status_code=404, detail="Group not found")
            await audit_logger.log(current_user["sub"], current_user["username"], "delete_device_group", "device_group", str(group_id), role=current_user.get("role"))
            return {"deleted": row["name"]}

    @router.post("/{group_id}/routers/{router_id}")
    async def add_router_to_group(group_id: int, router_id: int, current_user: dict = Depends(require_role("operator"))):
        async with pool.acquire() as conn:
            group = await conn.fetchrow("SELECT id FROM device_groups WHERE id = $1", group_id)
            if not group:
                raise HTTPException(status_code=404, detail="Group not found")
            router = await conn.fetchrow("SELECT id FROM routers WHERE id = $1", router_id)
            if not router:
                raise HTTPException(status_code=404, detail="Router not found")
            existing = await conn.fetchrow(
                "SELECT 1 FROM router_group_members WHERE router_id = $1 AND group_id = $2",
                router_id, group_id,
            )
            if existing:
                raise HTTPException(status_code=409, detail="Router already in group")
            await conn.execute(
                "INSERT INTO router_group_members (router_id, group_id) VALUES ($1, $2)",
                router_id, group_id,
            )
            await audit_logger.log(current_user["sub"], current_user["username"], "add_router_to_group", "device_group", str(group_id), role=current_user.get("role"))
            return {"added": True}

    @router.delete("/{group_id}/routers/{router_id}")
    async def remove_router_from_group(group_id: int, router_id: int, current_user: dict = Depends(require_role("operator"))):
        async with pool.acquire() as conn:
            result = await conn.execute(
                "DELETE FROM router_group_members WHERE router_id = $1 AND group_id = $2",
                router_id, group_id,
            )
            if result == "DELETE 0":
                raise HTTPException(status_code=404, detail="Membership not found")
            await audit_logger.log(current_user["sub"], current_user["username"], "remove_router_from_group", "device_group", str(group_id), role=current_user.get("role"))
            return {"removed": True}

    app.include_router(router)