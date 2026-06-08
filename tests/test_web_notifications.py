import pytest
from datetime import datetime
from irr_daemon.web.notifications import NotificationService


class MockPool:
    class MockAcquireContext:
        def __init__(self, conn):
            self._conn = conn

        async def __aenter__(self):
            return self._conn

        async def __aexit__(self, *args):
            pass

    class MockConn:
        async def execute(self, query, *args):
            pass

        async def fetch(self, query, *args):
            return []

        async def fetchrow(self, query, *args):
            return {"id": 1, "notif_type": "info", "message": "test", "dismissed": False, "created_at": datetime.utcnow()}

    def acquire(self):
        return self.MockAcquireContext(self.MockConn())


@pytest.mark.asyncio
async def test_notification_create():
    pool = MockPool()
    ns = NotificationService(pool)
    await ns.create("info", "Test notification")


@pytest.mark.asyncio
async def test_notification_list():
    pool = MockPool()
    ns = NotificationService(pool)
    result = await ns.list_recent()
    assert isinstance(result, list)


@pytest.mark.asyncio
async def test_notification_dismiss():
    pool = MockPool()
    ns = NotificationService(pool)
    await ns.dismiss(1)
