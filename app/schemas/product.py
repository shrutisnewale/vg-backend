from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field
from .common import MongoModel


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    sku: Optional[str] = Field(default=None, max_length=80)
    category: Optional[str] = Field(default=None, max_length=80)


class ProductOut(MongoModel):
    id: str = Field(alias='_id')
    name: str
    sku: Optional[str] = None
    category: Optional[str] = None
    created_at: datetime
    updated_at: datetime
