import re
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from irr_daemon.web.auth import hash_password, verify_password, create_token, get_current_user, require_role


def register_auth_routes(app, pool, audit_logger):
    router = APIRouter(prefix="/api/auth", tags=["auth"])

    EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")

    class BootstrapResponse(BaseModel):
        needsSetup: bool
        display_name: str
        ui_theme: str = "auto"
        timezone: str = "UTC"

    @router.get("/bootstrap")
    async def bootstrap():
        async with pool.acquire() as conn:
            count = await conn.fetchval("SELECT COUNT(*) FROM users")
            row = await conn.fetchrow("SELECT value FROM system_settings WHERE key = 'display_name'")
            display_name = row["value"] if row and row["value"] else "IRR/RPKI Router Sync"
            theme_row = await conn.fetchrow("SELECT value FROM system_settings WHERE key = 'ui_theme'")
            ui_theme = theme_row["value"] if theme_row and theme_row["value"] else "auto"
            tz_row = await conn.fetchrow("SELECT value FROM system_settings WHERE key = 'timezone'")
            timezone = tz_row["value"] if tz_row and tz_row["value"] else "UTC"
            return BootstrapResponse(needsSetup=count == 0, display_name=display_name, ui_theme=ui_theme, timezone=timezone)

    class SetupRequest(BaseModel):
        username: str = Field(min_length=1)
        password: str = Field(min_length=8)

    class LoginRequest(BaseModel):
        username: str
        password: str

    class LoginResponse(BaseModel):
        token: str
        user_id: int
        username: str
        role: str
        full_name: str | None = None
        email: str | None = None

    class CreateUserRequest(BaseModel):
        username: str
        password: str
        role: str = "viewer"
        full_name: str | None = None
        email: str | None = None

    class UserResponse(BaseModel):
        id: int
        username: str
        role: str
        full_name: str | None = None
        email: str | None = None

    @router.post("/setup", status_code=201)
    async def setup(req: SetupRequest):
        async with pool.acquire() as conn:
            async with conn.transaction():
                count = await conn.fetchval("SELECT COUNT(*) FROM users")
                if count > 0:
                    raise HTTPException(status_code=409, detail="Setup has already been completed")
                pwd_hash = hash_password(req.password)
                row = await conn.fetchrow(
                    "INSERT INTO users (username, password_hash, role, created_at, updated_at) VALUES ($1, $2, $3, $4, $5) RETURNING id, username, role",
                    req.username, pwd_hash, "admin", datetime.utcnow(), datetime.utcnow(),
                )
            await audit_logger.log(row["id"], row["username"], "setup_complete", role="admin")
            return UserResponse(id=row["id"], username=row["username"], role=row["role"])

    @router.post("/login")
    async def login(req: LoginRequest):
        async with pool.acquire() as conn:
            row = await conn.fetchrow("SELECT id, username, password_hash, role, full_name, email FROM users WHERE username = $1", req.username)
            if not row or not verify_password(req.password, row["password_hash"]):
                await audit_logger.log(None, req.username, "login_failed", role=None)
                raise HTTPException(status_code=401, detail="Invalid credentials")
            token = create_token(row["id"], row["username"], row["role"])
            await audit_logger.log(row["id"], row["username"], "login", role=row["role"])
            return LoginResponse(token=token, user_id=row["id"], username=row["username"], role=row["role"], full_name=row.get("full_name"), email=row.get("email"))

    @router.get("/me")
    async def get_me(current_user: dict = Depends(get_current_user)):
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT id, username, role, full_name, email, created_at, updated_at FROM users WHERE id = $1",
                int(current_user["sub"]),
            )
            if not row:
                raise HTTPException(status_code=404, detail="User not found")
            return dict(row)

    @router.get("/users")
    async def list_users(current_user: dict = Depends(require_role("admin"))):
        async with pool.acquire() as conn:
            rows = await conn.fetch("SELECT id, username, role, full_name, email, created_at FROM users ORDER BY username")
            return [dict(r) for r in rows]

    @router.post("/users")
    async def create_user(req: CreateUserRequest, current_user: dict = Depends(require_role("admin"))):
        email = req.email or None
        full_name = req.full_name or None
        if email and not EMAIL_RE.match(email):
            raise HTTPException(status_code=422, detail="Invalid email format")
        async with pool.acquire() as conn:
            existing = await conn.fetchrow("SELECT id FROM users WHERE username = $1", req.username)
            if existing:
                raise HTTPException(status_code=409, detail="User already exists")
            pwd_hash = hash_password(req.password)
            row = await conn.fetchrow(
                "INSERT INTO users (username, password_hash, role, full_name, email, created_at, updated_at) VALUES ($1, $2, $3, $4, $5, $6, $7) RETURNING id, username, role, full_name, email",
                req.username, pwd_hash, req.role, full_name, email, datetime.utcnow(), datetime.utcnow(),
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

    class UserUpdate(BaseModel):
        full_name: str | None = None
        email: str | None = None
        role: str | None = None

    @router.put("/users/{user_id}")
    async def update_user(user_id: int, req: UserUpdate, current_user: dict = Depends(require_role("admin"))):
        email = req.email or None
        if email is not None and not EMAIL_RE.match(email):
            raise HTTPException(status_code=422, detail="Invalid email format")
        fields = []
        values = []
        idx = 1
        raw = req.model_dump(exclude_none=True)
        if "email" in raw:
            raw["email"] = email
        if "full_name" in raw:
            raw["full_name"] = raw["full_name"] or None
        for field, value in raw.items():
            fields.append(f"{field} = ${idx}")
            values.append(value)
            idx += 1
        if not fields:
            raise HTTPException(400, "No fields to update")
        values.append(datetime.utcnow())
        values.append(user_id)
        query = f"UPDATE users SET {', '.join(fields)}, updated_at = ${idx} WHERE id = ${idx + 1} RETURNING id, username, role, full_name, email"
        async with pool.acquire() as conn:
            row = await conn.fetchrow("SELECT id FROM users WHERE id = $1", user_id)
            if not row:
                raise HTTPException(status_code=404, detail="User not found")
            result = await conn.fetchrow(query, *values)
            await audit_logger.log(current_user["sub"], current_user["username"], "update_user", "user", str(user_id), role=current_user.get("role"))
            return dict(result)

    class SelfUpdate(BaseModel):
        full_name: str | None = None
        email: str | None = None

    @router.put("/auth/me")
    async def update_self(req: SelfUpdate, current_user: dict = Depends(get_current_user)):
        email = req.email or None
        if email is not None and not EMAIL_RE.match(email):
            raise HTTPException(status_code=422, detail="Invalid email format")
        fields = []
        values = []
        idx = 1
        raw = req.model_dump(exclude_none=True)
        if "email" in raw:
            raw["email"] = email
        if "full_name" in raw:
            raw["full_name"] = raw["full_name"] or None
        for field, value in raw.items():
            fields.append(f"{field} = ${idx}")
            values.append(value)
            idx += 1
        if not fields:
            raise HTTPException(400, "No fields to update")
        user_id = int(current_user["sub"])
        values.append(datetime.utcnow())
        values.append(user_id)
        query = f"UPDATE users SET {', '.join(fields)}, updated_at = ${idx} WHERE id = ${idx + 1} RETURNING id, username, role, full_name, email"
        async with pool.acquire() as conn:
            result = await conn.fetchrow(query, *values)
            if not result:
                raise HTTPException(status_code=404, detail="User not found")
            await audit_logger.log(
                current_user["sub"], current_user["username"],
                "update_profile", "user", str(user_id),
                details=f"Updated profile fields: {', '.join(fields)}",
                role=current_user.get("role"),
            )
            return dict(result)

    @router.delete("/users/{user_id}")
    async def delete_user(user_id: int, current_user: dict = Depends(require_role("admin"))):
        async with pool.acquire() as conn:
            target = await conn.fetchrow("SELECT id, role FROM users WHERE id = $1", user_id)
            if not target:
                raise HTTPException(status_code=404, detail="User not found")
            if target["role"] == "admin":
                admin_count = await conn.fetchval("SELECT COUNT(*) FROM users WHERE role = 'admin'")
                if admin_count <= 1:
                    raise HTTPException(status_code=409, detail="Cannot delete the last admin user")
            await conn.execute("DELETE FROM users WHERE id = $1", user_id)
            await audit_logger.log(current_user["sub"], current_user["username"], "delete_user", "user", str(user_id), role=current_user.get("role"))
            return {"deleted": target["username"]}

    app.include_router(router)