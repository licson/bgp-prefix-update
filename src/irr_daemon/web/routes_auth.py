from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from irr_daemon.web.auth import hash_password, verify_password, create_token, get_current_user, require_role


def register_auth_routes(app, pool, audit_logger):
    router = APIRouter(prefix="/api/auth", tags=["auth"])

    class LoginRequest(BaseModel):
        username: str
        password: str

    class LoginResponse(BaseModel):
        token: str
        user_id: int
        username: str
        role: str

    class CreateUserRequest(BaseModel):
        username: str
        password: str
        role: str = "viewer"

    class UserResponse(BaseModel):
        id: int
        username: str
        role: str

    @router.post("/login")
    async def login(req: LoginRequest):
        async with pool.acquire() as conn:
            row = await conn.fetchrow("SELECT id, username, password_hash, role FROM users WHERE username = $1", req.username)
            if not row or not verify_password(req.password, row["password_hash"]):
                await audit_logger.log(None, req.username, "login_failed", role=None)
                raise HTTPException(status_code=401, detail="Invalid credentials")
            token = create_token(row["id"], row["username"], row["role"])
            await audit_logger.log(row["id"], row["username"], "login", role=row["role"])
            return LoginResponse(token=token, user_id=row["id"], username=row["username"], role=row["role"])

    @router.get("/me")
    async def get_me(current_user: dict = Depends(get_current_user)):
        return current_user

    @router.get("/users")
    async def list_users(current_user: dict = Depends(require_role("admin"))):
        async with pool.acquire() as conn:
            rows = await conn.fetch("SELECT id, username, role FROM users ORDER BY username")
            return [dict(r) for r in rows]

    @router.post("/users")
    async def create_user(req: CreateUserRequest, current_user: dict = Depends(require_role("admin"))):
        async with pool.acquire() as conn:
            existing = await conn.fetchrow("SELECT id FROM users WHERE username = $1", req.username)
            if existing:
                raise HTTPException(status_code=409, detail="User already exists")
            pwd_hash = hash_password(req.password)
            row = await conn.fetchrow(
                "INSERT INTO users (username, password_hash, role, created_at, updated_at) VALUES ($1, $2, $3, $4, $5) RETURNING id, username, role",
                req.username, pwd_hash, req.role, datetime.utcnow(), datetime.utcnow(),
            )
            await audit_logger.log(current_user["sub"], current_user["username"], "create_user", "user", str(row["id"]), role=current_user.get("role"))
            return dict(row)

    class ChangePasswordRequest(BaseModel):
        password: str

    @router.put("/users/{user_id}/password")
    async def change_password(user_id: int, req: ChangePasswordRequest, current_user: dict = Depends(require_role("admin"))):
        async with pool.acquire() as conn:
            user_row = await conn.fetchrow("SELECT id FROM users WHERE id = $1", user_id)
            if not user_row:
                raise HTTPException(status_code=404, detail="User not found")
            pwd_hash = hash_password(req.password)
            await conn.execute(
                "UPDATE users SET password_hash = $1, updated_at = $2 WHERE id = $3",
                pwd_hash, datetime.utcnow(), user_id,
            )
            await audit_logger.log(current_user["sub"], current_user["username"], "change_password", "user", str(user_id), role=current_user.get("role"))
            return {"updated": user_id}

    @router.delete("/users/{user_id}")
    async def delete_user(user_id: int, current_user: dict = Depends(require_role("admin"))):
        async with pool.acquire() as conn:
            row = await conn.fetchrow("DELETE FROM users WHERE id = $1 RETURNING id, username", user_id)
            if not row:
                raise HTTPException(status_code=404, detail="User not found")
            await audit_logger.log(current_user["sub"], current_user["username"], "delete_user", "user", str(user_id), role=current_user.get("role"))
            return {"deleted": row["username"]}

    app.include_router(router)