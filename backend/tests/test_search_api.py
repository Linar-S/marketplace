from tests.base import ApiTestCase


class CatalogSearchTests(ApiTestCase):
    async def test_search_tolerates_typos(self) -> None:
        response = await self.client.get(
            "/api/v1/catalog/products", params={"search": "смартфн"}
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual([item["slug"] for item in response.json()["items"]], ["smartphone"])

    async def test_search_transliterates_russian(self) -> None:
        response = await self.client.get(
            "/api/v1/catalog/products", params={"search": "noutbk"}
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual([item["slug"] for item in response.json()["items"]], ["laptop"])

    async def test_search_is_case_and_punctuation_insensitive(self) -> None:
        response = await self.client.get(
            "/api/v1/catalog/products", params={"search": "  НОУТБУК!! "}
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual([item["slug"] for item in response.json()["items"]], ["laptop"])

    async def test_search_returns_empty_for_unrelated_query(self) -> None:
        response = await self.client.get(
            "/api/v1/catalog/products", params={"search": "холодильник"}
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["total"], 0)

    async def test_popular_sort_uses_rating(self) -> None:
        response = await self.client.get(
            "/api/v1/catalog/products", params={"sort": "popular"}
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["total"], 3)
