import logging
from typing import Optional, Dict

from cryptography.fernet import Fernet, InvalidToken

log = logging.getLogger(__name__)


class VaultError(Exception):
    """Raised when vault operations fail."""


class VaultManager:
    def __init__(self, master_key: str):
        self.master_key = master_key
        self._fernet = Fernet(self._derive_key(master_key))

    @staticmethod
    def _derive_key(master_key: str) -> bytes:
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
        import base64

        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b"irr-rpki-vault-salt",
            iterations=600000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(master_key.encode()))
        return key

    def encrypt(self, plaintext: str) -> str:
        return self._fernet.encrypt(plaintext.encode()).decode()

    def decrypt(self, ciphertext: str) -> str:
        return self._fernet.decrypt(ciphertext.encode()).decode()

    def store(self, credentials: Dict[str, str]) -> Dict[str, str]:
        encrypted = {}
        for key, value in credentials.items():
            if value:
                encrypted[key] = self.encrypt(value)
        return encrypted

    def retrieve(self, encrypted_creds: Dict[str, str]) -> Dict[str, str]:
        decrypted = {}
        for key, value in encrypted_creds.items():
            if value:
                try:
                    decrypted[key] = self.decrypt(value)
                except InvalidToken as exc:
                    raise VaultError(
                        "Failed to decrypt vault credentials; the VAULT_MASTER_KEY may be incorrect or the credential was encrypted with a different key."
                    ) from exc
        return decrypted

    @staticmethod
    def discard(credentials: Dict[str, str]):
        for key in list(credentials.keys()):
            credentials[key] = ""

    def update(self, existing: Dict[str, str], new_credentials: Dict[str, str]) -> Dict[str, str]:
        merged = existing.copy()
        encrypted_updates = self.store(new_credentials)
        merged.update(encrypted_updates)
        return merged

    def delete(self, encrypted_creds: Dict[str, str], keys_to_remove: list[str]) -> Dict[str, str]:
        result = encrypted_creds.copy()
        for key in keys_to_remove:
            result.pop(key, None)
        return result