from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional

from irr_daemon.web.auth import get_current_user, require_role
from irr_daemon.web.pagination import paginated_response


def register_vault_routes(app, pool, audit_logger, vault_manager):
    router = APIRouter(prefix="/api/vault", tags=["vault"])

    class VaultCreate(BaseModel):
        router_id: int
        username: str
        password: Optional[str] = None
        private_key: Optional[str] = None

    @router.get("")
    async def list_vault(
        limit: int = 25,
        offset: int = 0,
        current_user: dict = Depends(require_role("admin")),
    ):
        if limit < 1:
            limit = 1
        if limit > 500:
            limit = 500
        if offset < 0:
            offset = 0
        async with pool.acquire() as conn:
            total_row = await conn.fetchrow("SELECT COUNT(*) as cnt FROM vault_entries")
            rows = await conn.fetch(
                "SELECT v.id, v.router_id, v.username, r.name as router_name, v.created_at "
                "FROM vault_entries v LEFT JOIN routers r ON v.router_id = r.id ORDER BY r.name LIMIT $1 OFFSET $2",
                limit, offset,
            )
            return paginated_response(
                items=[dict(r) for r in rows],
                total=total_row["cnt"] if total_row else 0,
                limit=limit,
                offset=offset,
            )

    @router.post("")
    async def create_vault_entry(req: VaultCreate, current_user: dict = Depends(require_role("admin"))):
        encrypted = {}
        if req.password:
            encrypted["encrypted_password"] = vault_manager.encrypt(req.password)
        if req.private_key:
            encrypted["encrypted_private_key"] = vault_manager.encrypt(req.private_key)

        async with pool.acquire() as conn:
            existing = await conn.fetchrow("SELECT id FROM vault_entries WHERE router_id = $1", req.router_id)
            if existing:
                raise HTTPException(status_code=409, detail="Vault entry already exists for this router")
            row = await conn.fetchrow(
                "INSERT INTO vault_entries (router_id, username, encrypted_password, encrypted_private_key, created_at, updated_at) "
                "VALUES ($1, $2, $3, $4, $5, $6) RETURNING id",
                req.router_id, req.username,
                encrypted.get("encrypted_password"), encrypted.get("encrypted_private_key"),
                datetime.utcnow(), datetime.utcnow(),
            )
            await audit_logger.log(current_user["sub"], current_user["username"], "create_vault", "vault", str(row["id"]), role=current_user.get("role"))
            return {"id": row["id"], "router_id": req.router_id}

    @router.put("/{entry_id}")
    async def update_vault_entry(entry_id: int, req: VaultCreate, current_user: dict = Depends(require_role("admin"))):
        encrypted = {}
        if req.password:
            encrypted["encrypted_password"] = vault_manager.encrypt(req.password)
        if req.private_key:
            encrypted["encrypted_private_key"] = vault_manager.encrypt(req.private_key)

        async with pool.acquire() as conn:
            fields = ["username = $2"]
            values = [entry_id, req.username]
            idx = 3
            if "encrypted_password" in encrypted:
                fields.append(f"encrypted_password = ${idx}")
                values.append(encrypted["encrypted_password"])
                idx += 1
            if "encrypted_private_key" in encrypted:
                fields.append(f"encrypted_private_key = ${idx}")
                values.append(encrypted["encrypted_private_key"])
                idx += 1
            values.append(datetime.utcnow())
            query = f"UPDATE vault_entries SET {', '.join(fields)}, updated_at = ${idx} WHERE id = $1"
            await conn.execute(query, *values)
            await audit_logger.log(current_user["sub"], current_user["username"], "update_vault", "vault", str(entry_id), role=current_user.get("role"))
            return {"updated": True}

    @router.delete("/{entry_id}")
    async def delete_vault_entry(entry_id: int, current_user: dict = Depends(require_role("admin"))):
        async with pool.acquire() as conn:
            row = await conn.fetchrow("DELETE FROM vault_entries WHERE id = $1 RETURNING id", entry_id)
            if not row:
                raise HTTPException(status_code=404, detail="Vault entry not found")
            await audit_logger.log(current_user["sub"], current_user["username"], "delete_vault", "vault", str(entry_id), role=current_user.get("role"))
            return {"deleted": entry_id}

    app.include_router(router)