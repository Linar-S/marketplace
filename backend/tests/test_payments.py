from decimal import Decimal
from unittest.mock import AsyncMock, patch

from app.integrations.paytest.client import PayTestUnavailable
from app.models.payment import Payment
from sqlalchemy import select

from tests.base import ApiTestCase


class PaymentCheckoutTests(ApiTestCase):
    async def test_checkout_creates_payment_session_and_keeps_cart(self) -> None:
        headers = await self.auth_headers()
        product = await self.first_product()
        price = Decimal(product["price"])

        await self.client.post(
            "/api/v1/cart/items",
            json={"product_id": product["id"], "quantity": 1},
            headers=headers,
        )

        session = await self.start_payment(headers, "pt_session_1")

        self.assertEqual(session["payment_id"], "pt_session_1")
        self.assertEqual(Decimal(session["amount"]), price)
        self.assertEqual(session["currency"], "RUB")
        self.assertEqual(session["checkout_url"], "http://paytest.test/pay/pt_session_1")

        cart = await self.client.get("/api/v1/cart", headers=headers)
        self.assertEqual(cart.json()["items"][0]["quantity"], 1)

        async with self.Session() as db:
            payment = (
                await db.execute(
                    select(Payment).where(Payment.provider_payment_id == "pt_session_1")
                )
            ).scalar_one()
            self.assertEqual(payment.status, "pending")
            self.assertEqual(payment.amount, price)
            self.assertIsNone(payment.order_id)

    async def test_checkout_stock_conflict_after_cart_was_filled(self) -> None:
        headers = await self.auth_headers()
        product = await self.first_product()

        await self.client.post(
            "/api/v1/cart/items",
            json={"product_id": product["id"], "quantity": 2},
            headers=headers,
        )

        # Simulate stock reduction by another buyer.
        async with self.Session() as db:
            from app.models.catalog import Product

            db_product = await db.get(Product, product["id"])
            db_product.stock = 1
            await db.commit()

        response = await self.client.post("/api/v1/orders/checkout", headers=headers)
        self.assertEqual(response.status_code, 409)

    async def test_checkout_returns_503_when_paytest_is_down(self) -> None:
        headers = await self.auth_headers()
        product = await self.first_product()
        await self.client.post(
            "/api/v1/cart/items",
            json={"product_id": product["id"], "quantity": 1},
            headers=headers,
        )

        with patch(
            "app.services.payment.create_payment",
            new=AsyncMock(side_effect=PayTestUnavailable("down")),
        ):
            response = await self.client.post("/api/v1/orders/checkout", headers=headers)

        self.assertEqual(response.status_code, 503)
        self.assertIn("unavailable", response.json()["detail"].lower())


class PaymentWebhookTests(ApiTestCase):
    async def _prepare_payment(self, provider_id: str = "pt_hook_1") -> tuple[dict, dict, Decimal]:
        headers = await self.auth_headers()
        product = await self.first_product()
        price = Decimal(product["price"])
        await self.client.post(
            "/api/v1/cart/items",
            json={"product_id": product["id"], "quantity": 1},
            headers=headers,
        )
        session = await self.start_payment(headers, provider_id)
        return headers, session, price

    async def test_webhook_requires_paytest_key(self) -> None:
        _, session, price = await self._prepare_payment()

        response = await self.send_payment_webhook(
            session["payment_id"], price, headers={"X-PayTest-Key": "wrong"}
        )

        self.assertEqual(response.status_code, 401)

    async def test_webhook_rejects_unknown_payment(self) -> None:
        response = await self.send_payment_webhook("pt_unknown", "10.00")
        self.assertEqual(response.status_code, 404)

    async def test_webhook_rejects_unpaid_payment(self) -> None:
        _, session, price = await self._prepare_payment()

        response = await self.send_payment_webhook(
            session["payment_id"], price, provider_status="pending"
        )

        self.assertEqual(response.status_code, 409)
        self.assertIn("not completed", response.json()["detail"].lower())

    async def test_webhook_rejects_amount_mismatch(self) -> None:
        _, session, price = await self._prepare_payment()

        response = await self.send_payment_webhook(session["payment_id"], price + 1)

        self.assertEqual(response.status_code, 409)
        self.assertIn("amount", response.json()["detail"].lower())

    async def test_webhook_is_idempotent(self) -> None:
        headers, session, price = await self._prepare_payment()

        first = await self.send_payment_webhook(session["payment_id"], price)
        second = await self.send_payment_webhook(session["payment_id"], price)

        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(second.status_code, 200, second.text)
        self.assertEqual(first.json()["order_id"], second.json()["order_id"])

        orders = await self.client.get("/api/v1/orders", headers=headers)
        self.assertEqual(len(orders.json()["items"]), 1)

        async with self.Session() as db:
            payment = (
                await db.execute(
                    select(Payment).where(
                        Payment.provider_payment_id == session["payment_id"]
                    )
                )
            ).scalar_one()
            self.assertEqual(payment.status, "paid")
            self.assertEqual(payment.order_id, first.json()["order_id"])


class PaymentStatusTests(ApiTestCase):
    async def test_payment_status_is_visible_only_to_owner(self) -> None:
        headers = await self.auth_headers()
        product = await self.first_product()
        await self.client.post(
            "/api/v1/cart/items",
            json={"product_id": product["id"], "quantity": 1},
            headers=headers,
        )
        session = await self.start_payment(headers, "pt_status_1")

        response = await self.client.get(
            f"/api/v1/payments/{session['payment_id']}", headers=headers
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["status"], "pending")

        other_headers = await self.auth_headers()
        response = await self.client.get(
            f"/api/v1/payments/{session['payment_id']}", headers=other_headers
        )
        self.assertEqual(response.status_code, 404)

    async def test_payment_status_requires_auth(self) -> None:
        response = await self.client.get("/api/v1/payments/pt_status_1")
        self.assertEqual(response.status_code, 401)
