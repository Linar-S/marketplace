from decimal import Decimal

from tests.base import ApiTestCase


class CartTests(ApiTestCase):
    async def test_authenticated_cart_crud(self) -> None:
        headers = await self.auth_headers()
        product = await self.first_product()
        product_id = product["id"]
        price = Decimal(product["price"])

        added = await self.client.post(
            "/api/v1/cart/items",
            json={"product_id": product_id, "quantity": 2},
            headers=headers,
        )
        self.assertEqual(added.status_code, 200, added.text)
        cart = added.json()
        self.assertEqual(len(cart["items"]), 1)
        self.assertEqual(cart["items"][0]["quantity"], 2)
        self.assertEqual(Decimal(cart["total"]), price * 2)

        fetched = await self.client.get("/api/v1/cart", headers=headers)
        self.assertEqual(fetched.status_code, 200, fetched.text)
        self.assertEqual(fetched.json()["items"][0]["quantity"], 2)

        updated = await self.client.patch(
            f"/api/v1/cart/items/{product_id}",
            json={"quantity": 1},
            headers=headers,
        )
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["items"][0]["quantity"], 1)
        self.assertEqual(Decimal(updated.json()["total"]), price)

        removed = await self.client.delete(f"/api/v1/cart/items/{product_id}", headers=headers)
        self.assertEqual(removed.status_code, 200, removed.text)
        self.assertEqual(removed.json()["items"], [])
        self.assertEqual(Decimal(removed.json()["total"]), Decimal("0.00"))

    async def test_cannot_add_more_than_stock(self) -> None:
        headers = await self.auth_headers()
        product = await self.first_product()

        response = await self.client.post(
            "/api/v1/cart/items",
            json={"product_id": product["id"], "quantity": product["stock"] + 1},
            headers=headers,
        )

        self.assertEqual(response.status_code, 409)
        self.assertIn("stock", response.json()["detail"].lower())

    async def test_guest_cart_requires_token(self) -> None:
        product = await self.first_product()

        response = await self.client.post(
            "/api/v1/cart/items",
            json={"product_id": product["id"], "quantity": 1},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("X-Cart-Token", response.json()["detail"])

    async def test_malformed_guest_cart_token_is_rejected(self) -> None:
        product = await self.first_product()

        response = await self.client.post(
            "/api/v1/cart/items",
            json={"product_id": product["id"], "quantity": 1},
            headers={"X-Cart-Token": "not-a-uuid"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("UUID", response.json()["detail"])


class OrderTests(ApiTestCase):
    async def test_checkout_empty_cart_returns_400(self) -> None:
        headers = await self.auth_headers()

        response = await self.client.post("/api/v1/orders/checkout", headers=headers)

        self.assertEqual(response.status_code, 400)
        self.assertIn("empty", response.json()["detail"].lower())

    async def test_checkout_creates_order_decrements_stock_and_clears_cart(self) -> None:
        headers = await self.auth_headers()
        product = await self.first_product()
        product_id = product["id"]
        price = Decimal(product["price"])
        stock_before = product["stock"]

        add = await self.client.post(
            "/api/v1/cart/items",
            json={"product_id": product_id, "quantity": 2},
            headers=headers,
        )
        self.assertEqual(add.status_code, 200, add.text)

        checkout = await self.client.post("/api/v1/orders/checkout", headers=headers)
        self.assertEqual(checkout.status_code, 201, checkout.text)
        order = checkout.json()

        self.assertEqual(order["status"], "placed")
        self.assertEqual(len(order["items"]), 1)
        self.assertEqual(order["items"][0]["quantity"], 2)
        self.assertEqual(Decimal(order["total"]), price * 2)

        cart = await self.client.get("/api/v1/cart", headers=headers)
        self.assertEqual(cart.json()["items"], [])

        catalog = await self.client.get(f"/api/v1/catalog/products/{product['slug']}")
        self.assertEqual(catalog.json()["stock"], stock_before - 2)

        orders = await self.client.get("/api/v1/orders", headers=headers)
        self.assertEqual(orders.status_code, 200, orders.text)
        self.assertEqual([item["id"] for item in orders.json()["items"]], [order["id"]])

        single = await self.client.get(f"/api/v1/orders/{order['id']}", headers=headers)
        self.assertEqual(single.status_code, 200, single.text)
        self.assertEqual(single.json()["id"], order["id"])

    async def test_orders_are_private_for_each_user(self) -> None:
        owner_headers = await self.auth_headers()
        other_headers = await self.auth_headers()
        product = await self.first_product()

        await self.client.post(
            "/api/v1/cart/items",
            json={"product_id": product["id"], "quantity": 1},
            headers=owner_headers,
        )
        order = (
            await self.client.post("/api/v1/orders/checkout", headers=owner_headers)
        ).json()

        response = await self.client.get(f"/api/v1/orders/{order['id']}", headers=other_headers)
        self.assertEqual(response.status_code, 404)

        response = await self.client.get("/api/v1/orders", headers=other_headers)
        self.assertEqual(response.json()["items"], [])

    async def test_orders_require_authentication(self) -> None:
        response = await self.client.get("/api/v1/orders")
        self.assertEqual(response.status_code, 401)

        response = await self.client.post("/api/v1/orders/checkout")
        self.assertEqual(response.status_code, 401)


class HealthAndMetricsTests(ApiTestCase):
    async def test_health(self) -> None:
        response = await self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    async def test_metrics_are_exposed_and_track_requests(self) -> None:
        await self.client.get("/health")

        response = await self.client.get("/metrics")

        self.assertEqual(response.status_code, 200)
        self.assertIn("text/plain", response.headers["content-type"])
        self.assertIn("http_requests_total", response.text)
        self.assertIn('path="/health"', response.text)
