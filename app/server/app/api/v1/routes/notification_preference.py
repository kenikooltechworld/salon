"""Notification preference routes."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.controllers.notification_preference_controller import (
    NotificationPreferenceController,
)
from app.lib.deps import db_session, get_current_user
from app.models.user import User
from app.schemas.notification_preference import (
    NotificationPreferencesBatchUpdate,
    NotificationPreferencesResponse,
)

router = APIRouter(prefix="/notifications/preferences", tags=["notifications/preferences"])


@router.get("", response_model=NotificationPreferencesResponse)
async def get_notification_preferences(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
):
    return await NotificationPreferenceController(session).get_preferences(
        current_user.tenant_id, current_user.id
    )


@router.post("", response_model=NotificationPreferencesResponse)
async def update_notification_preferences(
    payload: NotificationPreferencesBatchUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
):
    return await NotificationPreferenceController(session).upsert_preferences(
        current_user.tenant_id, current_user.id, "user", payload
    )
