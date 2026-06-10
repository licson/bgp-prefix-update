import json

import asyncpg
from irr_daemon.config import settings


async def _init_connection(conn):
    await conn.set_type_codec(
        "json", encoder=json.dumps, decoder=json.loads, schema="pg_catalog"
    )
    await conn.set_type_codec(
        "jsonb", encoder=json.dumps, decoder=json.loads, schema="pg_catalog"
    )


async def create_pool() -> asyncpg.Pool:
    dsn = settings.database_url.replace("postgresql+asyncpg://", "postgresql://")
    return await asyncpg.create_pool(dsn=dsn, min_size=5, max_size=20, init=_init_connection)


async def wait_for_db(pool: asyncpg.Pool, retries: int = 30, delay: int = 2) -> None:
    import asyncio
    for i in range(retries):
        try:
            async with pool.acquire() as conn:
                await conn.execute("SELECT 1")
            return
        except Exception:
            if i < retries - 1:
                await asyncio.sleep(delay)
    raise RuntimeError("Database not reachable after retries")