import json
import asyncio
import logging
from datetime import datetime
from typing import Optional, Any, AsyncIterator

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from irr_daemon.web.auth import get_current_user, require_role
from irr_daemon.web.tasks import get_task_manager

log = logging.getLogger(__name__)


def register_task_routes(app, pool):
    router = APIRouter(prefix="/api/tasks", tags=["tasks"])
    task_manager = get_task_manager(pool)

    @router.get("")
    async def list_tasks(task_type: Optional[str] = None, status: Optional[str] = None, limit: int = 50,
                         current_user: dict = Depends(get_current_user)):
        return await task_manager.list_tasks(task_type=task_type, status=status, limit=limit)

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

        if task["status"] in ("succeeded", "failed"):
            payload = {
                "id": task["id"], "status": task["status"],
                "progress": task["progress"], "message": task["message"],
                "step": None, "result": task["result"], "error": task["error"],
            }
            async def done_stream():
                yield f"data: {json.dumps(payload)}\n\n"
            return StreamingResponse(done_stream(), media_type="text/event-stream")

        queue = await task_manager.subscribe(task_id)
        # Re-read task state: may have completed between initial fetch and subscribe
        task = await task_manager.get_task(task_id)
        if task["status"] in ("succeeded", "failed"):
            try:
                queue.put_nowait({
                    "id": task["id"], "status": task["status"],
                    "progress": task["progress"], "message": task["message"],
                    "step": None, "result": task["result"], "error": task["error"],
                })
            except asyncio.QueueFull:
                pass
        elif task["status"] == "running":
            try:
                queue.put_nowait({
                    "id": task["id"], "status": "running",
                    "progress": task["progress"], "message": task["message"],
                    "step": None, "result": task["result"], "error": task["error"],
                })
            except asyncio.QueueFull:
                pass

        async def event_stream() -> AsyncIterator[str]:
            try:
                while True:
                    try:
                        event = await asyncio.wait_for(queue.get(), timeout=1.0)
                        payload = {
                            "id": event["id"], "status": event["status"],
                            "progress": event["progress"], "message": event["message"],
                            "step": event.get("step"), "result": event.get("result"),
                            "error": event.get("error"),
                        }
                        yield f"data: {json.dumps(payload)}\n\n"
                        if event["status"] in ("succeeded", "failed"):
                            return
                    except asyncio.TimeoutError:
                        yield ": keepalive\n\n"
            finally:
                task_manager.unsubscribe(task_id, queue)

        return StreamingResponse(event_stream(), media_type="text/event-stream")

    app.include_router(router)
    return task_manager
