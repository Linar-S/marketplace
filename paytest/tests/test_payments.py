from unittest.mock import AsyncMock, patch

from app.store import PaymentStore
from tests.base import PayTestCase


class PaymentCreationTests(PayTestCase):
    async def test_create_and_read_payment(self) -> None:
        created = await self.create_payment("1999.00")

        self.assertEqual(created["status"], "pending")
        self.assertEqual(created["amount"], "1999.00")
        self.assertTrue(created["payment_id"].startswith("pt_"))
        self.assertEqual(
            created["checkout_url"],
            f"http://paytest.test/pay/{created['payment_id']}",
        )

        fetched = await self.client.get(
            f"/api/payments/{created['payment_id']}", headers=self.api_headers
        )
        self.assertEqual(fetched.status_code, 200, fetched.text)
        self.assertEqual(fetched.json()["status"], "pending")

    async def test_api_key_is_required(self) -> None:
        response = await self.client.post(
            "/api/payments",
            json={
                "amount": "10.00",
                "callback_url": "http://marketplace.test/webhook",
                "return_url": "http://shop.test/orders",
            },
        )
        self.assertEqual(response.status_code, 401)

        created = await self.create_payment()
        response = await self.client.get(f"/api/payments/{created['payment_id']}")
        self.assertEqual(response.status_code, 401)

    async def test_invalid_amount_is_rejected(self) -> None:
        response = await self.client.post(
            "/api/payments",
            headers=self.api_headers,
            json={
                "amount": "0",
                "callback_url": "http://marketplace.test/webhook",
                "return_url": "http://shop.test/orders",
            },
        )
        self.assertEqual(response.status_code, 422)

    async def test_unknown_payment_returns_404(self) -> None:
        response = await self.client.get("/api/payments/pt_missing", headers=self.api_headers)
        self.assertEqual(response.status_code, 404)

        page = await self.client.get("/pay/pt_missing")
        self.assertEqual(page.status_code, 404)


class PaymentConfirmationTests(PayTestCase):
    async def test_successful_payment_notifies_marketplace(self) -> None:
        created = await self.create_payment("2500.00")
        payment_id = created["payment_id"]

        with patch(
            "app.service.notify_marketplace",
            new=AsyncMock(return_value="77"),
        ) as notifier:
            response = await self.confirm(payment_id)

        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["status"], "paid")
        self.assertEqual(body["order_id"], "77")
        self.assertEqual(notifier.await_count, 1)

        payment = self.store.get(payment_id)
        self.assertEqual(payment.status, "paid")
        self.assertEqual(payment.card_last4, "4242")
        self.assertEqual(payment.card_brand, "Visa")
        self.assertEqual(payment.order_id, "77")

    async def test_confirmation_is_idempotent(self) -> None:
        created = await self.create_payment()
        payment_id = created["payment_id"]

        with patch(
            "app.service.notify_marketplace",
            new=AsyncMock(return_value="12"),
        ) as notifier:
            first = await self.confirm(payment_id)
            second = await self.confirm(payment_id)

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(notifier.await_count, 1)
        self.assertEqual(second.json()["order_id"], "12")

    async def test_invalid_luhn_is_rejected(self) -> None:
        created = await self.create_payment()

        response = await self.confirm(created["payment_id"], card_number="4242424242424241")

        self.assertEqual(response.status_code, 422)
        self.assertIn("Луна", response.text)
        self.assertEqual(self.store.get(created["payment_id"]).status, "pending")

    async def test_expired_card_is_rejected(self) -> None:
        created = await self.create_payment()

        response = await self.confirm(created["payment_id"], expiry="01/20")

        self.assertEqual(response.status_code, 422)
        self.assertIn("истёк", response.text)

    async def test_invalid_cvv_is_rejected(self) -> None:
        created = await self.create_payment()

        response = await self.confirm(created["payment_id"], cvv="1")

        self.assertEqual(response.status_code, 422)

    async def test_declined_test_card(self) -> None:
        created = await self.create_payment()

        with patch("app.service.notify_marketplace", new=AsyncMock()) as notifier:
            response = await self.confirm(created["payment_id"], card_number="4242424242420000")

        self.assertEqual(response.status_code, 402)
        self.assertEqual(response.json()["status"], "declined")
        self.assertEqual(notifier.await_count, 0)
        self.assertEqual(self.store.get(created["payment_id"]).status, "declined")

    async def test_callback_failure_returns_warning_but_keeps_payment_paid(self) -> None:
        from app.service import PaymentCallbackError

        created = await self.create_payment()

        with patch(
            "app.service.notify_marketplace",
            new=AsyncMock(side_effect=PaymentCallbackError("marketplace down")),
        ):
            response = await self.confirm(created["payment_id"])

        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["status"], "paid")
        self.assertIsNone(body["order_id"])
        self.assertIn("не подтвердил заказ", body["warning"])
        self.assertEqual(self.store.get(created["payment_id"]).status, "paid")

    async def test_unknown_payment_cannot_be_confirmed(self) -> None:
        response = await self.confirm("pt_missing")
        self.assertEqual(response.status_code, 404)


class PaymentPageTests(PayTestCase):
    async def test_health_and_landing(self) -> None:
        health = await self.client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["service"], "PayTest API")

        landing = await self.client.get("/")
        self.assertEqual(landing.status_code, 200)
        self.assertIn("PayTest API", landing.text)

    async def test_checkout_page_shows_amount_and_form(self) -> None:
        created = await self.create_payment("1234.50")

        page = await self.client.get(f"/pay/{created['payment_id']}")

        self.assertEqual(page.status_code, 200)
        self.assertIn("1234.50", page.text)
        self.assertIn('id="pay-form"', page.text)
        self.assertIn('id="card_number"', page.text)
        self.assertIn("4242 4242 4242 4242", page.text)

    async def test_paid_page_hides_form(self) -> None:
        created = await self.create_payment()
        self.store.mark_paid(
            created["payment_id"], card_last4="4242", card_brand="Visa", order_id="5"
        )

        page = await self.client.get(f"/pay/{created['payment_id']}")

        self.assertIn("Оплата уже подтверждена", page.text)
        self.assertIn("Заказ #5", page.text)
        self.assertIn('<form id="pay-form" hidden', page.text)


class PaymentStoreTests(PayTestCase):
    async def test_store_persists_between_instances(self) -> None:
        created = await self.create_payment("10.00")
        self.store.close()

        reopened = PaymentStore(str(self._db_path))
        try:
            record = reopened.get(created["payment_id"])
            self.assertIsNotNone(record)
            self.assertEqual(record.amount, 10)
            self.assertEqual(record.status, "pending")
        finally:
            reopened.close()
