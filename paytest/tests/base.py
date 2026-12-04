from __future__ import annotations

import asyncio
import shutil
import unittest
from pathlib import Path
from typing import Any
from uuid import uuid4

from httpx import ASGITransport, AsyncClient

from app.config import Settings
from app.factory import create_app
from app.store import PaymentStore

API_KEY = "test-key"
TEST_ROOT = Path(__file__).resolve().parents[1] / ".test-tmp"


class PayTestCase(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        asyncio.get_running_loop().set_debug(False)
        self._tmpdir = TEST_ROOT / uuid4().hex
        self._tmpdir.mkdir(parents=True, exist_ok=True)
        self._db_path = self._tmpdir / "paytest.db"

        self.settings = Settings(
            paytest_api_key=API_KEY,
            paytest_public_base_url="http://paytest.test",
            paytest_database_path=str(self._db_path),
        )
        self.store = PaymentStore(str(self._db_path))
        self.app = create_app(self.settings, self.store)

        self.client = AsyncClient(
            transport=ASGITransport(app=self.app),
            base_url="http://paytest.test",
        )
        await self.client.__aenter__()

    async def asyncTearDown(self) -> None:
        await self.client.__aexit__(None, None, None)
        self.store.close()
        shutil.rmtree(self._tmpdir, ignore_errors=True)

    # ------------------------------------------------------------------ helpers
    @property
    def api_headers(self) -> dict[str, str]:
        return {"X-API-Key": API_KEY}

    async def create_payment(self, amount: str = "1000.00") -> dict[str, Any]:
        response = await self.client.post(
            "/api/payments",
            headers=self.api_headers,
            json={
                "amount": amount,
                "currency": "RUB",
                "description": "Оплата заказа в Marketplace",
                "callback_url": "http://marketplace.test/api/v1/payments/webhook",
                "return_url": "http://shop.test/orders?paid=1",
            },
        )
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    async def confirm(
        self,
        payment_id: str,
        card_number: str = "4242424242424242",
        expiry: str = "12/30",
        cvv: str = "123",
    ):
        return await self.client.post(
            f"/api/payments/{payment_id}/confirm",
            json={
                "card_number": card_number,
                "expiry": expiry,
                "cvv": cvv,
                "cardholder": "IVAN IVANOV",
            },
        )
