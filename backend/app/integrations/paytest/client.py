"""HTTP client for the standalone PayTest API service."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

import httpx

from app.core.config import settings


class PayTestError(RuntimeError):
    """The payment service rejected a request."""


class PayTestUnavailable(PayTestError):
    """The payment service cannot be reached."""


async def _request(method: str, path: str, *, json: dict | None = None, expected: int) -> dict[str, Any]:
    url = f"{settings.paytest_base_url.rstrip('/')}{path}"
    try:
        async with httpx.AsyncClient(timeout=settings.paytest_timeout_seconds) as client:
            response = await client.request(
                method,
                url,
                json=json,
                headers={"X-API-Key": settings.paytest_api_key},
            )
    except httpx.HTTPError as exc:
        raise PayTestUnavailable(f"PayTest is unavailable: {exc}") from exc

    if response.status_code in (502, 503, 504):
        raise PayTestUnavailable(f"PayTest returned {response.status_code}")
    if response.status_code != expected:
        raise PayTestError(
            f"PayTest returned {response.status_code}: {response.text[:300]}"
        )

    try:
        payload = response.json()
    except ValueError as exc:
        raise PayTestError("PayTest returned malformed JSON") from exc
    if not isinstance(payload, dict):
        raise PayTestError("PayTest returned an unexpected payload")
    return payload


async def create_payment(
    *,
    amount: Decimal,
    description: str,
    callback_url: str,
    return_url: str,
    currency: str = "RUB",
) -> dict[str, Any]:
    return await _request(
        "POST",
        "/api/payments",
        json={
            "amount": str(amount.quantize(Decimal("0.01"))),
            "currency": currency,
            "description": description,
            "callback_url": callback_url,
            "return_url": return_url,
        },
        expected=201,
    )


async def get_payment(payment_id: str) -> dict[str, Any]:
    return await _request("GET", f"/api/payments/{payment_id}", expected=200)
