from unittest.mock import AsyncMock, Mock, MagicMock, patch
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from irr_daemon.web.routes_auth import register_auth_routes


class _AsyncCM:
    def __init__(self, return_value):
        self.return_value = return_value

    async def __aenter__(self):
        return self.return_value

    async def __aexit__(self, *args):
        return None


@pytest.fixture
def mock_pool():
    conn = MagicMock()
    conn.transaction = Mock(return_value=_AsyncCM(None))
    conn.execute = AsyncMock()
    pool = MagicMock()
    pool.acquire.return_value = _AsyncCM(conn)
    return pool, conn


def _row(**kwargs):
    return dict(kwargs)


@pytest.fixture
def app(mock_pool):
    pool, conn = mock_pool
    app = FastAPI()
    audit_logger = AsyncMock()
    register_auth_routes(app, pool, audit_logger)
    return app


@pytest.fixture
def client(app):
    return TestClient(app)


class TestBootstrapEndpoint:
    def test_needs_setup_true(self, client, mock_pool):
        pool, conn = mock_pool
        conn.fetchval = AsyncMock(return_value=0)
        conn.fetchrow = AsyncMock(return_value=None)
        resp = client.get("/api/auth/bootstrap")
        assert resp.status_code == 200
        assert resp.json() == {
            "needsSetup": True,
            "display_name": "IRR/RPKI Router Sync",
            "timezone": "UTC",
        }

    def test_needs_setup_false(self, client, mock_pool):
        pool, conn = mock_pool
        conn.fetchval = AsyncMock(return_value=1)
        conn.fetchrow = AsyncMock(return_value=None)
        resp = client.get("/api/auth/bootstrap")
        assert resp.status_code == 200
        assert resp.json() == {
            "needsSetup": False,
            "display_name": "IRR/RPKI Router Sync",
            "timezone": "UTC",
        }


class TestSetupEndpoint:
    def test_successful_setup(self, client, mock_pool):
        pool, conn = mock_pool
        conn.fetchval = AsyncMock(return_value=0)
        conn.fetchrow = AsyncMock(return_value=_row(id=1, username="admin", role="admin"))
        resp = client.post("/api/auth/setup", json={"username": "admin", "password": "testpass123"})
        assert resp.status_code == 201
        data = resp.json()
        assert data["username"] == "admin"
        assert data["role"] == "admin"
        assert "id" in data

    def test_setup_rejected_when_users_exist(self, client, mock_pool):
        pool, conn = mock_pool
        conn.fetchval = AsyncMock(return_value=1)
        resp = client.post("/api/auth/setup", json={"username": "admin", "password": "testpass123"})
        assert resp.status_code == 409
        assert "already been completed" in resp.json()["detail"].lower()

    def test_setup_rejects_short_password(self, client, mock_pool):
        resp = client.post("/api/auth/setup", json={"username": "admin", "password": "short"})
        assert resp.status_code == 422

    def test_setup_rejects_empty_username(self, client, mock_pool):
        resp = client.post("/api/auth/setup", json={"username": "", "password": "testpass123"})
        assert resp.status_code == 422

    def test_setup_rejects_missing_fields(self, client, mock_pool):
        resp = client.post("/api/auth/setup", json={})
        assert resp.status_code == 422

    def test_concurrent_setup_first_wins(self, client, mock_pool):
        pool, conn = mock_pool
        conn.fetchval = AsyncMock(side_effect=[0, 1])
        conn.fetchrow = AsyncMock(return_value=_row(id=1, username="admin", role="admin"))
        resp1 = client.post("/api/auth/setup", json={"username": "admin", "password": "testpass123"})
        assert resp1.status_code == 201
        resp2 = client.post("/api/auth/setup", json={"username": "admin2", "password": "testpass123"})
        assert resp2.status_code == 409


class TestDeleteUserSafeguard:
    def test_delete_last_admin_rejected(self, client, mock_pool):
        pool, conn = mock_pool
        conn.fetchrow = AsyncMock(return_value=_row(id=1, role="admin"))
        conn.fetchval = AsyncMock(return_value=1)
        token = "Bearer test"
        with patch("irr_daemon.web.auth.decode_token", return_value={"sub": "1", "username": "admin", "role": "admin"}):
            resp = client.delete("/api/auth/users/1", headers={"Authorization": token})
            assert resp.status_code == 409
            assert "last admin" in resp.json()["detail"].lower()

    def test_delete_admin_when_others_exist(self, client, mock_pool):
        pool, conn = mock_pool
        conn.fetchrow = AsyncMock(return_value=_row(id=1, username="admin", role="admin"))
        conn.fetchval = AsyncMock(return_value=2)
        token = "Bearer test"
        with patch("irr_daemon.web.auth.decode_token", return_value={"sub": "2", "username": "admin2", "role": "admin"}):
            resp = client.delete("/api/auth/users/1", headers={"Authorization": token})
            assert resp.status_code == 200

    def test_delete_non_admin_user(self, client, mock_pool):
        pool, conn = mock_pool
        conn.fetchrow = AsyncMock(return_value=_row(id=1, username="viewer1", role="viewer"))
        token = "Bearer test"
        with patch("irr_daemon.web.auth.decode_token", return_value={"sub": "2", "username": "admin", "role": "admin"}):
            resp = client.delete("/api/auth/users/1", headers={"Authorization": token})
            assert resp.status_code == 200

    def test_delete_nonexistent_user(self, client, mock_pool):
        pool, conn = mock_pool
        conn.fetchrow = AsyncMock(return_value=None)
        token = "Bearer test"
        with patch("irr_daemon.web.auth.decode_token", return_value={"sub": "2", "username": "admin", "role": "admin"}):
            resp = client.delete("/api/auth/users/999", headers={"Authorization": token})
            assert resp.status_code == 404