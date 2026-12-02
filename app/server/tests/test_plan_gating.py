"""Tests for plan-tier feature gating dependency."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException, status

from app.api.deps import require_plan_access


class FakeUser:
    def __init__(self, tenant_id: str = "11111111-1111-1111-1111-111111111111"):
        self.tenant_id = tenant_id
        self.role = "owner"


def make_session(count: int) -> AsyncMock:
    session = AsyncMock()
    result = MagicMock()
    result.scalar.return_value = count
    session.execute.return_value = result
    return session


@pytest.mark.asyncio
async def test_blocks_when_tier_below_required():
    user = FakeUser()
    session = AsyncMock()
    with patch("app.api.deps.get_tenant_tier_level", AsyncMock(return_value=0)), patch(
        "app.api.deps.get_current_plan", AsyncMock(return_value=None)
    ):
        dep = require_plan_access("pos")
        inner = dep(current_user=user, session=session)
        with pytest.raises(HTTPException) as exc_info:
            await inner
    assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.asyncio
async def test_allows_starter_for_pos():
    user = FakeUser()
    session = AsyncMock()
    with patch("app.api.deps.get_tenant_tier_level", AsyncMock(return_value=1)), patch(
        "app.api.deps.get_current_plan", AsyncMock(return_value=None)
    ):
        dep = require_plan_access("pos")
        inner = dep(current_user=user, session=session)
        result = await inner
    assert result is user


@pytest.mark.asyncio
async def test_allows_professional_for_integrations():
    user = FakeUser()
    session = AsyncMock()
    with patch("app.api.deps.get_tenant_tier_level", AsyncMock(return_value=3)), patch(
        "app.api.deps.get_current_plan", AsyncMock(return_value=None)
    ):
        dep = require_plan_access("integrations")
        inner = dep(current_user=user, session=session)
        result = await inner
    assert result is user


@pytest.mark.asyncio
async def test_blocks_free_for_white_label():
    user = FakeUser()
    session = AsyncMock()
    with patch("app.api.deps.get_tenant_tier_level", AsyncMock(return_value=0)), patch(
        "app.api.deps.get_current_plan", AsyncMock(return_value=None)
    ):
        dep = require_plan_access("white_label")
        inner = dep(current_user=user, session=session)
        with pytest.raises(HTTPException) as exc_info:
            await inner
    assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
    assert "Enterprise" in str(exc_info.value.detail)


@pytest.mark.asyncio
async def test_blocks_free_for_multi_location():
    user = FakeUser()
    session = AsyncMock()
    with patch("app.api.deps.get_tenant_tier_level", AsyncMock(return_value=0)), patch(
        "app.api.deps.get_current_plan", AsyncMock(return_value=None)
    ):
        dep = require_plan_access("locations")
        inner = dep(current_user=user, session=session)
        with pytest.raises(HTTPException) as exc_info:
            await inner
    assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.asyncio
async def test_staff_soft_gate_blocks_at_limit():
    user = FakeUser()
    session = make_session(1)
    with patch("app.api.deps.get_tenant_tier_level", AsyncMock(return_value=0)), patch(
        "app.api.deps.get_current_plan", AsyncMock(return_value=None)
    ):
        dep = require_plan_access("staff")
        inner = dep(current_user=user, session=session)
        with pytest.raises(HTTPException) as exc_info:
            await inner
    assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
    assert "staff" in str(exc_info.value.detail)


@pytest.mark.asyncio
async def test_staff_soft_gate_allows_below_limit():
    user = FakeUser()
    session = make_session(0)
    with patch("app.api.deps.get_tenant_tier_level", AsyncMock(return_value=0)), patch(
        "app.api.deps.get_current_plan", AsyncMock(return_value=None)
    ):
        dep = require_plan_access("staff")
        inner = dep(current_user=user, session=session)
        result = await inner
    assert result is user


@pytest.mark.asyncio
async def test_sms_soft_gate_blocks_on_free_tier():
    user = FakeUser()
    session = make_session(0)
    with patch("app.api.deps.get_tenant_tier_level", AsyncMock(return_value=0)), patch(
        "app.api.deps.get_current_plan", AsyncMock(return_value=None)
    ):
        dep = require_plan_access("sms")
        inner = dep(current_user=user, session=session)
        with pytest.raises(HTTPException) as exc_info:
            await inner
    assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
    assert "sms" in str(exc_info.value.detail)


@pytest.mark.asyncio
async def test_sms_soft_gate_allows_within_limit():
    user = FakeUser()
    session = make_session(50)
    with patch("app.api.deps.get_tenant_tier_level", AsyncMock(return_value=1)), patch(
        "app.api.deps.get_current_plan", AsyncMock(return_value=None)
    ):
        dep = require_plan_access("sms")
        inner = dep(current_user=user, session=session)
        result = await inner
    assert result is user


@pytest.mark.asyncio
async def test_unknown_feature_is_allowed():
    user = FakeUser()
    session = AsyncMock()
    with patch("app.api.deps.get_tenant_tier_level", AsyncMock(return_value=0)), patch(
        "app.api.deps.get_current_plan", AsyncMock(return_value=None)
    ):
        dep = require_plan_access("some.future.feature")
        inner = dep(current_user=user, session=session)
        result = await inner
    assert result is user
