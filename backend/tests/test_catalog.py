from tests.base import ApiTestCase


class CatalogTests(ApiTestCase):
    async def test_products_list_returns_seeded_catalog(self) -> None:
        response = await self.client.get("/api/v1/catalog/products")

        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["total"], 3)
        self.assertEqual(len(body["items"]), 3)
        self.assertEqual(
            set(body["items"][0]),
            {"id", "name", "slug", "description", "price", "stock", "sku", "category_id"},
        )

    async def test_products_support_search_and_pagination(self) -> None:
        search = await self.client.get("/api/v1/catalog/products", params={"search": "Смарт"})
        self.assertEqual(search.status_code, 200, search.text)
        self.assertEqual(search.json()["total"], 1)

        page = await self.client.get("/api/v1/catalog/products", params={"limit": 2, "offset": 1})
        self.assertEqual(page.status_code, 200, page.text)
        self.assertEqual(len(page.json()["items"]), 2)
        self.assertEqual(page.json()["total"], 3)

    async def test_product_by_slug(self) -> None:
        response = await self.client.get("/api/v1/catalog/products/smartphone")

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["slug"], "smartphone")

    async def test_unknown_product_returns_404(self) -> None:
        response = await self.client.get("/api/v1/catalog/products/does-not-exist")
        self.assertEqual(response.status_code, 404)

    async def test_categories_list(self) -> None:
        response = await self.client.get("/api/v1/catalog/categories")

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual({item["slug"] for item in response.json()}, {"electronics", "clothing"})
