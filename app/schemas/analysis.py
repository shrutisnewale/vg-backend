from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field
from .common import MongoModel

Status = Literal['queued', 'processing', 'completed', 'failed']
RiskLevel = Literal['low', 'medium', 'high']
Recommendation = Literal['approve', 'revise']
Decision = Literal['pending', 'approved', 'needs_revision']


class Insight(BaseModel):
    type: str
    message: str
    confidence: float = Field(ge=0.0, le=1.0)
    evidence: dict[str, Any] = Field(default_factory=dict)


class Result(BaseModel):
    gap_score: int = Field(ge=0, le=100)
    risk_level: RiskLevel
    insights: list[Insight]
    recommendation: Recommendation
    explainability: dict[str, Any] = Field(default_factory=dict)


class Review(BaseModel):
    decision: Decision = 'pending'
    reason_codes: list[str] = Field(default_factory=list)
    notes: Optional[str] = Field(default=None, max_length=2000)
    reviewed_at: Optional[datetime] = None


class AnalysisCreate(BaseModel):
    product_id: str
    brand_image_id: str
    customer_image_id: str
    title: Optional[str] = Field(default=None, max_length=200)


class AnalysisListItem(MongoModel):
    id: str = Field(alias='_id')
    status: Status
    created_at: datetime
    updated_at: datetime

    product: dict[str, Any]  # {id, name}
    gap_score: Optional[int] = None
    risk_level: Optional[RiskLevel] = None
    decision: Decision


class AnalysisOut(MongoModel):
    id: str = Field(alias='_id')
    status: Status
    title: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    product: dict[str, Any]
    images: dict[str, Any]

    result: Optional[Result] = None
    review: Review
    error: Optional[dict[str, Any]] = None


class ApproveRequest(BaseModel):
    notes: Optional[str] = Field(default=None, max_length=2000)


class ReviseRequest(BaseModel):
    reason_codes: list[str] = Field(default_factory=list)
    notes: Optional[str] = Field(default=None, max_length=2000)
