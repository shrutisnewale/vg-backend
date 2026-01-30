from __future__ import annotations

from datetime import datetime
from typing import Optional, Literal

from pydantic import BaseModel, Field
from .common import MongoModel


ImageKind = Literal['brand', 'customer']


class ImageOut(MongoModel):
    id: str = Field(alias='_id')
    kind: ImageKind
    url: str
    content_type: str
    size_bytes: int
    width: Optional[int] = None
    height: Optional[int] = None
    created_at: datetime
