import json
import asyncio
import logging
from datetime import datetime
from typing import Optional, Any

log = logging.getLogger(__name__)

_task_manager_instance: Optional['TaskManager'] = None


def get_task_manager(pool=None):
    global _task_manager_instance
    if _task_manager_instance is None:
        _task_manager_instance = TaskManager(pool)
    return _task_manager_instance


class TaskManager:
    def __init__(self, pool):
        self.pool = pool
        self._subscribers: dict[int, list[asyncio.Queue]] = {}

    async def subscribe(self, task_id: int) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=10)
        self._subscribers.setdefault(task_id, []).append(q)
        return q

    def unsubscribe(self, task_id: int, queue: asyncio.Queue):
        subscribers = self._subscribers.get(task_id, [])
        if queue in subscribers:
            subscribers.remove(queue)
        if not subscribers:
            self._subscribers.pop(task_id, None)

    def _push_event(self, task: dict):
        for q in self._subscribers.get(task["id"], []):
            try:
                q.put_nowait(task)
            except asyncio.QueueFull:
                try:
                    q.get_nowait()
                except asyncio.QueueEmpty:
                    pass
                q.put_nowait(task)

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

    async def update_progress(self, task_id: int, progress: int, message: Optional[str] = None, step: Optional[str] = None):
        async with self.pool.acquire() as conn:
            await conn.execute(
                "UPDATE background_tasks SET progress = $1, message = $2 WHERE id = $3",
                progress, message, task_id,
            )
        self._push_event({
            "id": task_id, "status": "running", "progress": progress,
            "message": message, "step": step, "result": None, "error": None,
        })

    async def complete_task(self, task_id: int, result: Optional[Any] = None):
        result_json = json.dumps(result) if result is not None else None
        async with self.pool.acquire() as conn:
            await conn.execute(
                "UPDATE background_tasks SET status = 'succeeded', completed_at = $1, result = $2 WHERE id = $3",
                datetime.utcnow(), result_json, task_id,
            )
        self._push_event({
            "id": task_id, "status": "succeeded", "progress": 100,
            "message": "Complete", "result": result_json, "error": None,
        })

    async def fail_task(self, task_id: int, error: str):
        async with self.pool.acquire() as conn:
            await conn.execute(
                "UPDATE background_tasks SET status = 'failed', completed_at = $1, error = $2 WHERE id = $3",
                datetime.utcnow(), error, task_id,
            )
        self._push_event({
            "id": task_id, "status": "failed", "progress": 100,
            "message": error, "result": None, "error": error,
        })

    async def get_task(self, task_id: int) -> Optional[dict]:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow("SELECT * FROM background_tasks WHERE id = $1", task_id)
        return dict(row) if row else None

    async def list_tasks(self, task_type: Optional[str] = None, status: Optional[str] = None, limit: int = 50) -> list:
        async with self.pool.acquire() as conn:
            conditions = []
            params = []
            idx = 1
            if task_type:
                conditions.append(f"task_type = ${idx}")
                params.append(task_type)
                idx += 1
            if status:
                conditions.append(f"status = ${idx}")
                params.append(status)
                idx += 1
            where = "WHERE " + " AND ".join(conditions) if conditions else ""
            rows = await conn.fetch(
                f"SELECT * FROM background_tasks {where} ORDER BY created_at DESC LIMIT ${idx}",
                *params, limit,
            )
        return [dict(r) for r in rows]

    async def is_running(self, task_type: str) -> bool:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT 1 FROM background_tasks WHERE task_type = $1 AND status IN ('pending', 'running') LIMIT 1",
                task_type,
            )
        return row is not None