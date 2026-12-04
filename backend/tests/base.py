"""Shared test harness.

Every test gets its own temporary SQLite database and an HTTP client bound to
the real FastAPI app, so the tests are isolated from the developer database.

Run from the `backend` directory:

    python -m unittest discover -s tests -t . -v
"""

from __future__ import annotations

import asyncio
import unittest
from decimal import Decimal
from typing import Any
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.core.config import settings
from app.main import app
from app.models import Base
from app.scripts.seed import seed_data

DEFAULT_PASSWORD = "password123"


class ApiTestCase(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        # unittest enables asyncio debug mode, which logs every slow callback.
        asyncio.get_running_loop().set_debug(False)
        # Keep tests hermetic: never call a real 1C endpoint even if the
        # developer's .env contains one.
        self._onec_patch = patch.object(settings, "onec_base_url", "")
        self._onec_patch.start()

        # In-memory SQLite with StaticPool: every test gets a fresh schema and
        # no files are created, so the suite leaves no artefacts behind.
        self.engine = create_async_engine(
            "sqlite+aiosqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        self.Session = async_sessionmaker(self.engine, expire_on_commit=False)

        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        async with self.Session() as session:
            await seed_data(session)

        async def override_get_db():
            async with self.Session() as session:
                try:
                    yield session
                except Exception:
                    await session.rollback()
                    raise

        app.dependency_overrides[get_db] = override_get_db
        self.client = AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        )
        await self.client.__aenter__()

    async def asyncTearDown(self) -> None:
        await self.client.__aexit__(None, None, None)
        app.dependency_overrides.clear()
        await self.engine.dispose()
        self._onec_patch.stop()

    # ------------------------------------------------------------------ helpers
    async def register_user(
        self,
        email: str | None = None,
        password: str = DEFAULT_PASSWORD,
        full_name: str = "Иван Иванов",
    ) -> tuple[dict[str, Any], str]:
        email = email or f"user-{uuid4().hex[:10]}@example.com"
        response = await self.client.post(
            "/api/v1/auth/register",
            json={"email": email, "password": password, "full_name": full_name},
        )
        self.assertEqual(response.status_code, 201, response.text)
        return response.json(), email

    async def auth_headers(
        self,
        email: str | None = None,
        password: str = DEFAULT_PASSWORD,
    ) -> dict[str, str]:
        body, _ = await self.register_user(email=email, password=password)
        return {"Authorization": f"Bearer {body['access_token']}"}

    def bearer(self, token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    async def first_product(self) -> dict[str, Any]:
        response = await self.client.get("/api/v1/catalog/products")
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()["items"][0]

    # ------------------------------------------------------- payment helpers
    @property
    def paytest_headers(self) -> dict[str, str]:
        return {"X-PayTest-Key": settings.paytest_api_key}

    async def start_payment(
        self,
        headers: dict[str, str],
        provider_payment_id: str = "pt_test_1",
    ) -> dict[str, Any]:
        provider = {
            "payment_id": provider_payment_id,
            "checkout_url": f"http://paytest.test/pay/{provider_payment_id}",
            "amount": "0.00",
            "currency": "RUB",
            "status": "pending",
        }
        with patch(
            "app.services.payment.create_payment",
            new=AsyncMock(return_value=provider),
        ):
            response = await self.client.post("/api/v1/orders/checkout", headers=headers)
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    async def send_payment_webhook(
        self,
        provider_payment_id: str,
        amount: Decimal | str,
        *,
        provider_status: str = "paid",
        headers: dict[str, str] | None = None,
    ):
        provider = {
            "payment_id": provider_payment_id,
            "status": provider_status,
            "amount": str(amount),
            "currency": "RUB",
        }
        with patch(
            "app.services.payment.get_payment",
            new=AsyncMock(return_value=provider),
        ):
            return await self.client.post(
                "/api/v1/payments/webhook",
                json={"payment_id": provider_payment_id, "status": provider_status},
                headers=headers or self.paytest_headers,
            )
