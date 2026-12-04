"""Regression tests for Paystack subscription webhook dispatch."""
from __future__ import annotations

import json
from unittest.mock import AsyncMock

import pytest
from starlette.requests import Request

from app.api.v1.routes import webhooks


class _Paystack:
    def verify_webhook_signature(self, _body: str, signature: str | None) -> bool:
        return signature == "valid"


class _Session:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return False


def _request(payload: dict) -> Request:
    body = json.dumps(payload).encode()
    sent = False

    async def receive():
        nonlocal sent
        if sent:
            return {"type": "http.disconnect"}
        sent = True
        return {"type": "http.request", "body": body, "more_body": False}

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "https",
        "path": "/api/v1/webhooks/paystack",
        "raw_path": b"/api/v1/webhooks/paystack",
        "query_string": b"",
        "headers": [(b"x-paystack-signature", b"valid")],
        "server": ("api.example.test", 443),
        "client": ("127.0.0.1", 12345),
    }
    return Request(scope, receive)


@pytest.mark.asyncio
async def test_subscription_webhook_without_payment_reference_is_dispatched(monkeypatch):
    subscription_handler = AsyncMock()
    monkeypatch.setattr(webhooks, "_get_paystack_service", lambda: _Paystack)
    monkeypatch.setattr(webhooks, "get_session_factory", lambda: _Session)
    monkeypatch.setattr(webhooks, "_handle_subscription_create", subscription_handler)

    response = await webhooks.handle_paystack_webhook(
        _request({
            "event": "subscription.create",
            "data": {"subscription_code": "SUB_test", "customer": {"email": "owner@example.test"}},
        })
    )

    assert response["success"] is True
    subscription_handler.assert_awaited_once()


@pytest.mark.asyncio
async def test_subscription_webhook_does_not_query_booking_payment(monkeypatch):
    subscription_handler = AsyncMock()

    class SessionWithExecute(_Session):
        async def execute(self, *_args):
            pytest.fail("Subscription events must not look up appointment payments")

    monkeypatch.setattr(webhooks, "_get_paystack_service", lambda: _Paystack)
    monkeypatch.setattr(webhooks, "get_session_factory", lambda: SessionWithExecute)
    monkeypatch.setattr(webhooks, "_handle_subscription_create", subscription_handler)

    await webhooks.handle_paystack_webhook(
        _request({
            "event": "subscription.create",
            "data": {"subscription_code": "SUB_test", "customer": {"email": "owner@example.test"}},
        })
    )

    subscription_handler.assert_awaited_once()
