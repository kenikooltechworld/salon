"""Conftest with database session fixture for testing.

Sets the Windows event loop policy BEFORE any async fixtures run so psycopg
async can connect (the default ProactorEventLoop is incompatible on Windows).
Provides a session fixture that starts a transaction and rolls it back at
teardown so tests never mutate production data.
"""
from __future__ import annotations

import asyncio
import sys

if sys.platform == "win32":
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    except Exception:
        pass

from collections.abc import AsyncGenerator

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session_factory, init_engine


@pytest.fixture(scope="function")
async def session() -> AsyncGenerator[AsyncSession, None]:
    """Provide a real database session with transaction rollback isolation.

    A new transaction is started on the yielded session. All changes made
    during the test are rolled back after the test completes, leaving the
    production database completely untouched.
    """
    init_engine()
    factory = get_session_factory()
    if factory is None:
        raise RuntimeError("Database is not configured")

    s = factory()
    await s.begin()
    try:
        yield s
    finally:
        await s.rollback()
        await s.close()
