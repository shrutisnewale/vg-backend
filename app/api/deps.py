from __future__ import annotations

from typing import AsyncGenerator

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.mongodb import get_db


async def db_dep() -> AsyncGenerator[AsyncIOMotorDatabase, None]:
    yield get_db()
