import pytest
from datetime import datetime

from irr_daemon.web.audit import AuditLogger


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

    def acquire(self):
        return self.MockAcquireContext(self.MockConn())


@pytest.mark.asyncio
async def test_audit_log_creates_entry():
    pool = MockPool()
    logger = AuditLogger(pool)
    await logger.log(user_id=1, username="jane", action="test_action",
                     resource_type="test", resource_id="1", details="test")


@pytest.mark.asyncio
async def test_audit_list_logs():
    pool = MockPool()
    logger = AuditLogger(pool)
    result = await logger.list_logs()
    assert isinstance(result, list)


def test_audit_logger_init():
    logger = AuditLogger(None)
    assert logger.pool is None
