from datetime import datetime
from typing import Optional


class NotificationService:
    def __init__(self, pool):
        self.pool = pool

    async def create(self, notif_type: str, message: str):
        async with self.pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO notifications (notif_type, message, dismissed, created_at)
                VALUES ($1, $2, false, $3)
                """,
                notif_type, message, datetime.utcnow(),
            )

    async def list_recent(self, limit: int = 50) -> list:
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT id, notif_type, message, dismissed, created_at FROM notifications ORDER BY created_at DESC LIMIT $1",
                limit,
            )
            return [dict(r) for r in rows]

    async def dismiss(self, notification_id: int):
        async with self.pool.acquire() as conn:
            await conn.execute(
                "UPDATE notifications SET dismissed = true WHERE id = $1",
                notification_id,
            )