"""Notification preference schemas."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class NotificationPreferenceBase(BaseModel):
    notification_type: str = Field(min_length=1, max_length=64)
    channel: Literal["email", "sms", "push", "in_app"]
    enabled: bool = True


class NotificationPreferenceCreate(NotificationPreferenceBase):
    recipient_id: uuid.UUID
    recipient_type: str = Field(default="user", max_length=32)


class NotificationPreferenceUpdate(BaseModel):
    enabled: bool


class NotificationPreferenceResponse(NotificationPreferenceBase):
    id: uuid.UUID
    tenant_id: uuid.UUID
    recipient_id: uuid.UUID
    recipient_type: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class NotificationPreferencesBatchUpdate(BaseModel):
    preferences: list[NotificationPreferenceCreate]


class NotificationPreferencesResponse(BaseModel):
    data: list[NotificationPreferenceResponse]