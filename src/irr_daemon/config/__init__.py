from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://irr_rpki:changeme@localhost:5432/irr_rpki"
    routinator_url: str = "http://localhost:9556"
    vault_master_key: str = ""
    vault_master_key_file: str = ""
    listen_port: int = 8080
    log_level: str = "info"
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480
    timezone: str = "UTC"

    @property
    def effective_vault_key(self) -> str:
        if self.vault_master_key:
            return self.vault_master_key
        if self.vault_master_key_file:
            return Path(self.vault_master_key_file).read_text().strip()
        return ""

    model_config = {"env_prefix": ""}


settings = Settings()
