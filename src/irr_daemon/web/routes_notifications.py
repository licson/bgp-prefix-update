from fastapi import APIRouter, Depends

from irr_daemon.web.auth import get_current_user


def register_notification_routes(app, pool):
    from irr_daemon.web.notifications import NotificationService
    ns = NotificationService(pool)
    router = APIRouter(prefix="/api/notifications", tags=["notifications"])

    @router.get("")
    async def list_notifications(current_user: dict = Depends(get_current_user)):
        return await ns.list_recent()

    @router.post("/{notification_id}/dismiss")
    async def dismiss_notification(notification_id: int, current_user: dict = Depends(get_current_user)):
        await ns.dismiss(notification_id)
        return {"dismissed": True}

    app.include_router(router)