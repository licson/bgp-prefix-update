import pytest
from irr_daemon.web.auth import hash_password, verify_password, create_token, decode_token


def test_hash_password():
    h = hash_password("testpass")
    assert h != "testpass"
    assert verify_password("testpass", h)


def test_verify_wrong_password():
    h = hash_password("correct")
    assert not verify_password("wrong", h)


def test_create_token():
    token = create_token(1, "admin", "admin")
    assert token


def test_decode_token():
    token = create_token(1, "jane", "operator")
    payload = decode_token(token)
    assert payload["sub"] == "1"
    assert payload["username"] == "jane"
    assert payload["role"] == "operator"


def test_decode_invalid_token():
    with pytest.raises(Exception):
        decode_token("invalid-token")


def test_jwt_contains_claims():
    token = create_token(42, "testuser", "viewer")
    payload = decode_token(token)
    assert "exp" in payload
    assert "iat" in payload