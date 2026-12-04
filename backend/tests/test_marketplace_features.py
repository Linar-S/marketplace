import shutil
from decimal import Decimal
from pathlib import Path
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from app.core.config import settings
from app.models.promo import PromoCode
from sqlalchemy import select

from tests.base import ApiTestCase

PNG_DATA_URL = (
    "data:image/png;base64,"
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+ip1sAAAAASUVORK5CYII="
)
TEST_MEDIA_ROOT = Path(__file__).resolve().parents[1] / ".test-media"


def _temp_media_dir() -> Path:
    TEST_MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
    path = TEST_MEDIA_ROOT / uuid4().hex
    path.mkdir(parents=True)
    return path


class SellerTests(ApiTestCase):
    async def _create_shop(self, headers, name: str = "Уютный дом"):
        response = await self.client.put(
            "/api/v1/seller/shop", json={"name": name}, headers=headers
        )
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    async def _create_product(self, headers, **overrides):
        payload = {
            "name": "Умный чайник",
            "description": "Кипятит воду по расписанию",
            "price": "1990.00",
            "stock": 5,
            "images": [],
        }
        payload.update(overrides)
        return await self.client.post("/api/v1/seller/products", json=payload, headers=headers)

    async def test_shop_can_be_created_and_read(self) -> None:
        headers = await self.auth_headers()

        empty = await self.client.get("/api/v1/seller/shop", headers=headers)
        self.assertEqual(empty.status_code, 200)
        self.assertIsNone(empty.json())

        shop = await self._create_shop(headers, "Мой магазин")
        self.assertEqual(shop["name"], "Мой магазин")
        self.assertTrue(shop["slug"])

        loaded = await self.client.get("/api/v1/seller/shop", headers=headers)
        self.assertEqual(loaded.json()["id"], shop["id"])

        renamed = await self.client.put(
            "/api/v1/seller/shop", json={"name": "Новое имя"}, headers=headers
        )
        self.assertEqual(renamed.status_code, 200)
        self.assertEqual(renamed.json()["name"], "Новое имя")

    async def test_seller_can_create_product_visible_in_catalog(self) -> None:
        headers = await self.auth_headers()
        await self._create_shop(headers)

        created = await self._create_product(headers)
        self.assertEqual(created.status_code, 201, created.text)
        product = created.json()
        self.assertEqual(product["shop_name"], "Уютный дом")
        self.assertEqual(product["stock"], 5)
        self.assertEqual(product["images"], [])

        catalog = await self.client.get(
            "/api/v1/catalog/products", params={"search": "чайнек"}
        )
        self.assertEqual(catalog.status_code, 200, catalog.text)
        self.assertEqual([item["slug"] for item in catalog.json()["items"]], [product["slug"]])

        own = await self.client.get("/api/v1/seller/products", headers=headers)
        self.assertEqual([item["id"] for item in own.json()], [product["id"]])

    async def test_seller_can_update_own_product(self) -> None:
        headers = await self.auth_headers()
        await self._create_shop(headers)
        product = (await self._create_product(headers)).json()

        response = await self.client.patch(
            f"/api/v1/seller/products/{product['id']}",
            json={"price": "1490.00", "stock": 10},
            headers=headers,
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(Decimal(response.json()["price"]), Decimal("1490.00"))
        self.assertEqual(response.json()["stock"], 10)

    async def test_other_user_cannot_edit_seller_product(self) -> None:
        owner_headers = await self.auth_headers()
        await self._create_shop(owner_headers)
        product = (await self._create_product(owner_headers)).json()

        other_headers = await self.auth_headers()
        response = await self.client.patch(
            f"/api/v1/seller/products/{product['id']}",
            json={"price": "1.00"},
            headers=other_headers,
        )
        self.assertEqual(response.status_code, 404)

    async def test_product_without_shop_is_rejected(self) -> None:
        headers = await self.auth_headers()
        response = await self._create_product(headers)
        self.assertEqual(response.status_code, 400)
        self.assertIn("магазин", response.text.lower())

    async def test_images_are_saved(self) -> None:
        headers = await self.auth_headers()
        await self._create_shop(headers)
        tmpdir = _temp_media_dir()

        try:
            with patch.object(settings, "media_dir", str(tmpdir)):
                response = await self._create_product(headers, images=[PNG_DATA_URL])
            self.assertEqual(response.status_code, 201, response.text)
            product = response.json()
            self.assertEqual(len(product["images"]), 1)
            self.assertTrue(product["images"][0].startswith("/media/products/"))
            saved = tmpdir / "products" / Path(product["images"][0]).name
            self.assertTrue(saved.exists())
            self.assertEqual(saved.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)

    async def test_more_than_five_images_are_rejected(self) -> None:
        headers = await self.auth_headers()
        await self._create_shop(headers)

        response = await self._create_product(headers, images=[PNG_DATA_URL] * 6)
        self.assertEqual(response.status_code, 422)

    async def test_invalid_image_payload_is_rejected(self) -> None:
        headers = await self.auth_headers()
        await self._create_shop(headers)

        response = await self._create_product(headers, images=["not-an-image"])
        self.assertEqual(response.status_code, 422)


class PromoTests(ApiTestCase):
    async def _seller_with_product(self) -> tuple[dict, dict, dict]:
        seller_headers = await self.auth_headers()
        shop = await self.client.put(
            "/api/v1/seller/shop", json={"name": "Промо-магазин"}, headers=seller_headers
        )
        self.assertEqual(shop.status_code, 200, shop.text)
        product = await self.client.post(
            "/api/v1/seller/products",
            json={
                "name": "Кофемашина",
                "price": "1000.00",
                "stock": 10,
                "images": [],
            },
            headers=seller_headers,
        )
        self.assertEqual(product.status_code, 201, product.text)
        return seller_headers, shop.json(), product.json()

    async def test_seller_creates_one_time_promo(self) -> None:
        seller_headers, _, product = await self._seller_with_product()

        response = await self.client.post(
            f"/api/v1/seller/products/{product['id']}/promo-codes",
            json={"code": "SALE20", "discount_percent": 20},
            headers=seller_headers,
        )
        self.assertEqual(response.status_code, 201, response.text)
        promo = response.json()
        self.assertEqual(promo["code"], "SALE20")
        self.assertIsNone(promo["used_at"])

        duplicate = await self.client.post(
            f"/api/v1/seller/products/{product['id']}/promo-codes",
            json={"code": "SALE20", "discount_percent": 10},
            headers=seller_headers,
        )
        self.assertEqual(duplicate.status_code, 409)

        listed = await self.client.get(
            f"/api/v1/seller/products/{product['id']}/promo-codes",
            headers=seller_headers,
        )
        self.assertEqual([item["code"] for item in listed.json()], ["SALE20"])

    async def test_other_seller_cannot_create_promo(self) -> None:
        _, _, product = await self._seller_with_product()
        other_headers = await self.auth_headers()

        response = await self.client.post(
            f"/api/v1/seller/products/{product['id']}/promo-codes",
            json={"code": "HACK10", "discount_percent": 10},
            headers=other_headers,
        )
        self.assertEqual(response.status_code, 404)

    async def test_promo_discount_is_applied_to_checkout_and_order(self) -> None:
        seller_headers, _, product = await self._seller_with_product()
        await self.client.post(
            f"/api/v1/seller/products/{product['id']}/promo-codes",
            json={"code": "SAVE20", "discount_percent": 20},
            headers=seller_headers,
        )

        buyer_headers = await self.auth_headers()
        await self.client.post(
            "/api/v1/cart/items",
            json={"product_id": product["id"], "quantity": 2},
            headers=buyer_headers,
        )

        preview = await self.client.post(
            "/api/v1/cart/promo",
            json={"code": "save20"},
            headers=buyer_headers,
        )
        self.assertEqual(preview.status_code, 200, preview.text)
        self.assertEqual(Decimal(preview.json()["discount_amount"]), Decimal("400.00"))
        self.assertEqual(Decimal(preview.json()["total"]), Decimal("1600.00"))

        provider = {
            "payment_id": "pt_promo_1",
            "checkout_url": "http://paytest.test/pay/pt_promo_1",
            "amount": "1600.00",
            "currency": "RUB",
            "status": "pending",
        }
        with patch(
            "app.services.payment.create_payment",
            new=AsyncMock(return_value=provider),
        ):
            session = await self.client.post(
                "/api/v1/orders/checkout",
                json={"promo_code": "SAVE20"},
                headers=buyer_headers,
            )
        self.assertEqual(session.status_code, 201, session.text)
        self.assertEqual(Decimal(session.json()["subtotal"]), Decimal("2000.00"))
        self.assertEqual(Decimal(session.json()["discount_amount"]), Decimal("400.00"))
        self.assertEqual(Decimal(session.json()["amount"]), Decimal("1600.00"))

        webhook = await self.send_payment_webhook("pt_promo_1", "1600.00")
        self.assertEqual(webhook.status_code, 200, webhook.text)
        order_id = webhook.json()["order_id"]

        order = await self.client.get(f"/api/v1/orders/{order_id}", headers=buyer_headers)
        self.assertEqual(Decimal(order.json()["total"]), Decimal("1600.00"))

        async with self.Session() as db:
            promo = (
                await db.execute(select(PromoCode).where(PromoCode.code == "SAVE20"))
            ).scalar_one()
            self.assertIsNotNone(promo.used_at)
            self.assertEqual(promo.order_id, order_id)

        again = await self.client.post(
            "/api/v1/cart/items",
            json={"product_id": product["id"], "quantity": 1},
            headers=buyer_headers,
        )
        self.assertEqual(again.status_code, 200, again.text)
        again = await self.client.post(
            "/api/v1/cart/promo", json={"code": "SAVE20"}, headers=buyer_headers
        )
        self.assertEqual(again.status_code, 409)


class ReviewTests(ApiTestCase):
    async def _buy(self, headers, provider_id: str) -> str:
        product = await self.first_product()
        price = Decimal(product["price"])
        await self.client.post(
            "/api/v1/cart/items",
            json={"product_id": product["id"], "quantity": 1},
            headers=headers,
        )
        await self.start_payment(headers, provider_id)
        webhook = await self.send_payment_webhook(provider_id, price)
        self.assertEqual(webhook.status_code, 200, webhook.text)
        return product["slug"]

    async def test_only_buyer_can_review_and_rating_updates(self) -> None:
        buyer_headers = await self.auth_headers()
        slug = await self._buy(buyer_headers, "pt_review_1")

        created = await self.client.post(
            f"/api/v1/catalog/products/{slug}/reviews",
            json={"rating": 5, "comment": "Отличный товар"},
            headers=buyer_headers,
        )
        self.assertEqual(created.status_code, 201, created.text)
        self.assertEqual(created.json()["rating"], 5)
        self.assertEqual(created.json()["user_name"], "Иван Иванов")

        product = await self.client.get(f"/api/v1/catalog/products/{slug}")
        self.assertEqual(product.json()["rating_count"], 1)
        self.assertEqual(product.json()["rating_average"], 5.0)

        reviews = await self.client.get(f"/api/v1/catalog/products/{slug}/reviews")
        self.assertEqual(len(reviews.json()["items"]), 1)
        self.assertFalse(reviews.json()["can_review"])

        duplicate = await self.client.post(
            f"/api/v1/catalog/products/{slug}/reviews",
            json={"rating": 1},
            headers=buyer_headers,
        )
        self.assertEqual(duplicate.status_code, 409)

        stranger_headers = await self.auth_headers()
        not_buyer = await self.client.post(
            f"/api/v1/catalog/products/{slug}/reviews",
            json={"rating": 1},
            headers=stranger_headers,
        )
        self.assertEqual(not_buyer.status_code, 403)

    async def test_can_review_flag_for_buyer(self) -> None:
        buyer_headers = await self.auth_headers()
        slug = await self._buy(buyer_headers, "pt_review_2")

        reviews = await self.client.get(
            f"/api/v1/catalog/products/{slug}/reviews", headers=buyer_headers
        )
        self.assertEqual(reviews.status_code, 200, reviews.text)
        self.assertTrue(reviews.json()["can_review"])

    async def test_average_rating_and_popular_sort(self) -> None:
        first_headers = await self.auth_headers()
        slug = await self._buy(first_headers, "pt_review_3")
        await self.client.post(
            f"/api/v1/catalog/products/{slug}/reviews",
            json={"rating": 5},
            headers=first_headers,
        )

        second_headers = await self.auth_headers()
        await self._buy(second_headers, "pt_review_4")
        await self.client.post(
            f"/api/v1/catalog/products/{slug}/reviews",
            json={"rating": 3},
            headers=second_headers,
        )

        product = await self.client.get(f"/api/v1/catalog/products/{slug}")
        self.assertEqual(product.json()["rating_count"], 2)
        self.assertEqual(product.json()["rating_average"], 4.0)

        popular = await self.client.get(
            "/api/v1/catalog/products", params={"sort": "popular"}
        )
        self.assertEqual(popular.json()["items"][0]["slug"], slug)


class MediaServingTests(ApiTestCase):
    async def test_uploaded_image_is_saved(self) -> None:
        headers = await self.auth_headers()
        await self.client.put(
            "/api/v1/seller/shop", json={"name": "Фото-магазин"}, headers=headers
        )
        tmpdir = _temp_media_dir()

        try:
            with patch.object(settings, "media_dir", str(tmpdir)):
                response = await self.client.post(
                    "/api/v1/seller/products",
                    json={
                        "name": "Фото-товар",
                        "price": "100.00",
                        "stock": 1,
                        "images": [PNG_DATA_URL],
                    },
                    headers=headers,
                )
            self.assertEqual(response.status_code, 201, response.text)
            image_url = response.json()["images"][0]
            self.assertTrue((tmpdir / "products" / Path(image_url).name).exists())
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)
