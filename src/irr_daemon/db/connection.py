import asyncpg
from irr_daemon.config import settings


async def create_pool() -> asyncpg.Pool:
    dsn = settings.database_url.replace("postgresql+asyncpg://", "postgresql://")
    return await asyncpg.create_pool(dsn=dsn, min_size=5, max_size=20)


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