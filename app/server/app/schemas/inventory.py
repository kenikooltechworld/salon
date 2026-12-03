from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class InventoryItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    sku: str = Field(min_length=1, max_length=100)
    quantity: int = Field(default=0, ge=0)
    reorder_level: int = Field(default=10, ge=0)
    unit_cost: Decimal = Field(default=Decimal("0"), ge=0)
    unit: str = Field(default="unit", min_length=1, max_length=50)
    category: str | None = Field(default=None, max_length=100)
    expiry_date: datetime | None = None
    notes: str | None = None


class InventoryItemUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    sku: str | None = Field(default=None, min_length=1, max_length=100)
    quantity: int | None = Field(default=None, ge=0)
    reorder_level: int | None = Field(default=None, ge=0)
    unit_cost: Decimal | None = Field(default=None, ge=0)
    unit: str | None = Field(default=None, min_length=1, max_length=50)
    category: str | None = Field(default=None, max_length=100)
    expiry_date: datetime | None = None
    is_active: bool | None = None
    notes: str | None = None


class InventoryItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    sku: str
    quantity: int
    reorder_level: int
    unit_cost: Decimal
    unit: str
    category: str | None
    expiry_date: datetime | None
    is_active: bool
    notes: str | None
