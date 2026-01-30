from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field, ConfigDict


class APIError(BaseModel):
    code: str
    message: str
    details: Optional[dict[str, Any]] = None
    trace_id: Optional[str] = None


class ErrorResponse(BaseModel):
    error: APIError


class MongoModel(BaseModel):
    """Base model with Pydantic v2 config for API responses."""
    model_config = ConfigDict(populate_by_name=True, extra='ignore')


def now_utc() -> datetime:
    return datetime.utcnow()
