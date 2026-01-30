from __future__ import annotations

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from .config import settings

_client: AsyncIOMotorClient | None = None
_db: AsyncIOMotorDatabase | None = None


def get_client() -> AsyncIOMotorClient:
    global _client
    if _client is None:
        _client = AsyncIOMotorClient(settings.MONGO_URI)
    return _client


def get_db() -> AsyncIOMotorDatabase:
    global _db
    if _db is None:
        _db = get_client()[settings.MONGO_DB]
    return _db


async def init_indexes() -> None:
    """Create indexes used by the API. Safe to call multiple times."""
    db = get_db()

    # Users (if you add auth later)
    # await db.users.create_index('email', unique=True)

    await db.products.create_index([('created_at', -1)])
    await db.products.create_index([('sku', 1)])

    await db.images.create_index([('created_at', -1)])
    await db.images.create_index([('kind', 1), ('created_at', -1)])

    await db.analyses.create_index([('created_at', -1)])
    await db.analyses.create_index([('status', 1), ('created_at', -1)])
    await db.analyses.create_index([('product_id', 1), ('created_at', -1)])
