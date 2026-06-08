import asyncio
from alembic.config import Config
from alembic import command

from irr_daemon.config import settings


async def run_migrations() -> None:
    alembic_cfg = Config("alembic.ini")
    sync_url = settings.database_url.replace("+asyncpg", "+psycopg")
    alembic_cfg.set_main_option("sqlalchemy.url", sync_url)
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, command.upgrade, alembic_cfg, "head")
