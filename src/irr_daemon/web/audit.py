from datetime import datetime
from typing import Optional


class AuditLogger:
    def __init__(self, pool):
        self.pool = pool

    async def log(
        self,
        user_id: Optional[int],
        username: str,
        action: str,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        details: Optional[str] = None,
        ip_address: Optional[str] = None,
        role: Optional[str] = None,
    ):
        if user_id is not None:
            user_id = int(user_id)
        async with self.pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO audit_logs (user_id, username, role, action, resource_type, resource_id, details, ip_address, created_at)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                """,
                user_id, username, role, action, resource_type, resource_id, details, ip_address, datetime.utcnow(),
            )

    async def list_logs(
        self,
        username: Optional[str] = None,
        action: Optional[str] = None,
        resource_type: Optional[str] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> dict:
        conditions = []
        params = []
        idx = 1
        if username:
            conditions.append(f"username = ${idx}")
            params.append(username)
            idx += 1
        if action:
            conditions.append(f"action = ${idx}")
            params.append(action)
            idx += 1
        if resource_type:
            conditions.append(f"resource_type = ${idx}")
            params.append(resource_type)
            idx += 1
        if date_from:
            conditions.append(f"created_at >= ${idx}")
            params.append(date_from)
            idx += 1
        if date_to:
            conditions.append(f"created_at <= ${idx}")
            params.append(date_to)
            idx += 1

        where = ""
        if conditions:
            where = "WHERE " + " AND ".join(conditions)

        async with self.pool.acquire() as conn:
            total_row = await conn.fetchrow(f"SELECT COUNT(*) as cnt FROM audit_logs {where}", *params)
            total = total_row["cnt"] if total_row else 0

            query = f"SELECT * FROM audit_logs {where} ORDER BY created_at DESC LIMIT ${idx} OFFSET ${idx + 1}"
            query_params = [*params, limit, offset]
            rows = await conn.fetch(query, *query_params)
            return {
                "items": [dict(r) for r in rows],
                "total": total,
                "limit": limit,
                "offset": offset,
            }
