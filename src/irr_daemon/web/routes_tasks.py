import json
import asyncio
import logging
from datetime import datetime
from typing import Optional, Any, AsyncIterator

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from irr_daemon.web.auth import get_current_user, require_role
from irr_daemon.web.tasks import TaskManager

log = logging.getLogger(__name__)


def register_task_routes(app, pool):
    router = APIRouter(prefix="/api/tasks", tags=["tasks"])
    task_manager = TaskManager(pool)

    @router.get("")
    async def list_tasks(task_type: Optional[str] = None, limit: int = 50,
                         current_user: dict = Depends(get_current_user)):
        return await task_manager.list_tasks(task_type=task_type, limit=limit)

    @router.get("/{task_id}")
    async def get_task(task_id: int, current_user: dict = Depends(get_current_user)):
        task = await task_manager.get_task(task_id)
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")
        return task

    @router.get("/{task_id}/stream")
    async def stream_task(task_id: int, current_user: dict = Depends(get_current_user)):
        task = await task_manager.get_task(task_id)
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")

        async def event_stream() -> AsyncIterator[str]:
            while True:
                task = await task_manager.get_task(task_id)
                if not task:
                    break
                payload = {
                    "id": task["id"],
                    "status": task["status"],
                    "progress": task["progress"],
                    "message": task["message"],
                    "result": task["result"],
                    "error": task["error"],
                }
                yield f"data: {json.dumps(payload)}\n\n"
                if task["status"] in ("succeeded", "failed"):
                    break
                await asyncio.sleep(1)

        return StreamingResponse(event_stream(), media_type="text/event-stream")

    app.include_router(router)
    return task_manager
