"""Notification preference controller."""
from __future__ import annotations

import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.notification_preference import (
    NotificationPreferenceResponse,
    NotificationPreferencesBatchUpdate,
    NotificationPreferencesResponse,
)
from app.services.notification_preference_service import NotificationPreferenceService


class NotificationPreferenceController:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.service = NotificationPreferenceService(session)

    async def get_preferences(
        self,
        tenant_id: uuid.UUID,
        recipient_id: uuid.UUID,
        recipient_type: str = "user",
    ) -> NotificationPreferencesResponse:
        rows = await self.service.get_preferences(tenant_id, recipient_id, recipient_type)
        return NotificationPreferencesResponse(data=rows)

    async def upsert_preferences(
        self,
        tenant_id: uuid.UUID,
        recipient_id: uuid.UUID,
        recipient_type: str,
        payload: NotificationPreferencesBatchUpdate,
    ) -> NotificationPreferencesResponse:
        rows = await self.service.upsert_preferences(
            tenant_id, recipient_id, recipient_type, payload.preferences
        )
        return NotificationPreferencesResponse(data=rows)