"""
Pydantic request/response schemas for Commerce360 FastAPI backend.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class OrderWebhookEvent(BaseModel):
    order_ref: str = Field(..., min_length=3, max_length=80)
    industry: str
    company: str
    status: str
    city: Optional[str] = "Bengaluru"
    category: Optional[str] = None
    gross_amount: Optional[float] = 450.0
    discount_amount: Optional[float] = 45.0
    notes: Optional[str] = "Webhook status update"
    data_class: str = "SYNTHETIC_DATA"
    event_timestamp: Optional[datetime] = None


class RideWebhookEvent(BaseModel):
    ride_ref: str = Field(..., min_length=3, max_length=80)
    company: str
    status: str
    city: Optional[str] = "Bengaluru"
    category: Optional[str] = "Economy Cabs"
    distance_km: Optional[float] = 6.5
    fare_amount: Optional[float] = 190.0
    notes: Optional[str] = "Webhook ride update"
    data_class: str = "SYNTHETIC_DATA"
    event_timestamp: Optional[datetime] = None


class AIQuestionRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)
