import pytest
from irr_daemon.vault.manager import VaultManager


@pytest.fixture
def vault():
    return VaultManager(master_key="test-master-key-32-chars-long-for-testing!")


def test_encrypt_decrypt_roundtrip(vault):
    plaintext = "my-secret-password"
    encrypted = vault.encrypt(plaintext)
    assert encrypted != plaintext
    decrypted = vault.decrypt(encrypted)
    assert decrypted == plaintext


def test_store_encrypts_values(vault):
    creds = {"password": "sekret", "key": ""}
    result = vault.store(creds)
    assert result["password"] != "sekret"
    assert "key" not in result or result["key"] == ""


def test_retrieve_decrypts_values(vault):
    creds = vault.store({"password": "sekret", "username": "admin"})
    result = vault.retrieve(creds)
    assert result["password"] == "sekret"
    assert result["username"] == "admin"


def test_update_merges_credentials(vault):
    existing = vault.store({"password": "old-pass"})
    updated = vault.update(existing, {"password": "new-pass"})
    result = vault.retrieve(updated)
    assert result["password"] == "new-pass"


def test_delete_removes_keys(vault):
    stored = vault.store({"password": "sekret", "key": "ssh-key-data"})
    result = vault.delete(stored, ["key"])
    retrieved = vault.retrieve(result)
    assert "password" in retrieved
    assert "key" not in retrieved


def test_discard_clears_credentials(vault):
    creds = {"password": "sekret"}
    VaultManager.discard(creds)
    assert creds["password"] == ""


def test_different_keys_produce_different_ciphertexts(vault):
    e1 = vault.encrypt("hello")
    e2 = vault.encrypt("hello")
    assert e1 != e2  # Fernet uses random IV per encryption


def test_wrong_key_fails_to_decrypt():
    v1 = VaultManager("key-one-which-is-long-enough-here!")
    v2 = VaultManager("key-two-which-is-long-enough-here!")
    encrypted = v1.encrypt("secret")
    with pytest.raises(Exception):
        v2.decrypt(encrypted)