"""Request schemas for billing and subscription endpoints."""
from typing import Literal

from pydantic import BaseModel, Field


class BillingSubscribeRequest(BaseModel):
    pricing_plan_id: str = Field(min_length=1, max_length=64)
    billing_cycle: Literal["monthly", "yearly"] = "monthly"


class BillingCancelRequest(BaseModel):
    immediate: bool = False


class BillingChangeCycleRequest(BaseModel):
    billing_cycle: Literal["monthly", "yearly"]
    pricing_plan_id: str | None = Field(default=None, max_length=64)
