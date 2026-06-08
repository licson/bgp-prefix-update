import json
import logging
from datetime import datetime
from typing import Optional, Any

log = logging.getLogger(__name__)


class TaskManager:
    def __init__(self, pool):
        self.pool = pool

    async def create_task(self, task_type: str, triggered_by: Optional[str] = None) -> int:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                "INSERT INTO background_tasks (task_type, status, progress, triggered_by, created_at) "
                "VALUES ($1, 'pending', 0, $2, $3) RETURNING id",
                task_type, triggered_by, datetime.utcnow(),
            )
        return row["id"]

    async def start_task(self, task_id: int):
        async with self.pool.acquire() as conn:
            await conn.execute(
                "UPDATE background_tasks SET status = 'running', started_at = $1 WHERE id = $2",
                datetime.utcnow(), task_id,
            )

    async def update_progress(self, task_id: int, progress: int, message: Optional[str] = None):
        async with self.pool.acquire() as conn:
            await conn.execute(
                "UPDATE background_tasks SET progress = $1, message = $2 WHERE id = $3",
                progress, message, task_id,
            )

    async def complete_task(self, task_id: int, result: Optional[Any] = None):
        result_json = json.dumps(result) if result is not None else None
        async with self.pool.acquire() as conn:
            await conn.execute(
                "UPDATE background_tasks SET status = 'succeeded', completed_at = $1, result = $2 WHERE id = $3",
                datetime.utcnow(), result_json, task_id,
            )

    async def fail_task(self, task_id: int, error: str):
        async with self.pool.acquire() as conn:
            await conn.execute(
                "UPDATE background_tasks SET status = 'failed', completed_at = $1, error = $2 WHERE id = $3",
                datetime.utcnow(), error, task_id,
            )

    async def get_task(self, task_id: int) -> Optional[dict]:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow("SELECT * FROM background_tasks WHERE id = $1", task_id)
        return dict(row) if row else None

    async def list_tasks(self, task_type: Optional[str] = None, limit: int = 50) -> list:
        async with self.pool.acquire() as conn:
            if task_type:
                rows = await conn.fetch(
                    "SELECT * FROM background_tasks WHERE task_type = $1 ORDER BY created_at DESC LIMIT $2",
                    task_type, limit,
                )
            else:
                rows = await conn.fetch(
                    "SELECT * FROM background_tasks ORDER BY created_at DESC LIMIT $1", limit,
                )
        return [dict(r) for r in rows]

    async def is_running(self, task_type: str) -> bool:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT 1 FROM background_tasks WHERE task_type = $1 AND status IN ('pending', 'running') LIMIT 1",
                task_type,
            )
        return row is not None
