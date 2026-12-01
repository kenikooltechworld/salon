"""Notification preference service."""
from __future__ import annotations

import uuid
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification_preference import NotificationPreference
from app.schemas.notification_preference import NotificationPreferenceCreate, NotificationPreferenceUpdate


class NotificationPreferenceService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_preferences(
        self,
        tenant_id: uuid.UUID,
        recipient_id: uuid.UUID,
        recipient_type: str = "user",
    ) -> list[NotificationPreference]:
        result = await self.session.execute(
            select(NotificationPreference).where(
                NotificationPreference.tenant_id == tenant_id,
                NotificationPreference.recipient_id == recipient_id,
                NotificationPreference.recipient_type == recipient_type,
            )
        )
        return list(result.scalars().all())

    async def upsert_preferences(
        self,
        tenant_id: uuid.UUID,
        recipient_id: uuid.UUID,
        recipient_type: str,
        preferences: Sequence[NotificationPreferenceCreate],
    ) -> list[NotificationPreference]:
        existing = await self.get_preferences(tenant_id, recipient_id, recipient_type)
        existing_map = {
            (p.notification_type, p.channel): p
            for p in existing
        }

        results: list[NotificationPreference] = []
        for pref in preferences:
            key = (pref.notification_type, pref.channel)
            existing_row = existing_map.get(key)
            if existing_row is not None:
                existing_row.enabled = pref.enabled
                await self.session.flush()
                await self.session.refresh(existing_row)
                results.append(existing_row)
            else:
                new_row = NotificationPreference(
                    tenant_id=tenant_id,
                    recipient_id=pref.recipient_id,
                    recipient_type=pref.recipient_type,
                    notification_type=pref.notification_type,
                    channel=pref.channel,
                    enabled=pref.enabled,
                )
                self.session.add(new_row)
                await self.session.flush()
                await self.session.refresh(new_row)
                results.append(new_row)
        return results