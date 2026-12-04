import unittest

from app.services.search import normalize, rank_products, score, transliterate


class DummyProduct:
    def __init__(self, product_id: int, name: str, rating: float = 0, count: int = 0):
        self.id = product_id
        self.name = name
        self.rating_average = rating
        self.rating_count = count


class SearchUnitTests(unittest.TestCase):
    def test_normalize_and_transliterate(self) -> None:
        self.assertEqual(normalize("  Смартфон  "), "смартфон")
        self.assertEqual(normalize("Café"), "cafe")
        self.assertEqual(normalize("iPhone-15/Pro"), "iphone 15 pro")
        self.assertEqual(transliterate("Смартфон"), "smartfon")
        self.assertEqual(transliterate("Ноутбук"), "noutbuk")

    def test_typo_tolerance(self) -> None:
        self.assertGreaterEqual(score("смартфн", "Смартфон"), 0.55)
        self.assertGreaterEqual(score("noutbk", "Ноутбук"), 0.55)
        self.assertGreaterEqual(score("laptp", "Laptop"), 0.55)
        self.assertGreaterEqual(score("smartfon", "Смартфон"), 0.9)
        self.assertGreaterEqual(score("smartphone", "Смартфон"), 0.55)

    def test_unrelated_query_is_rejected(self) -> None:
        self.assertLess(score("холодильник", "Смартфон"), 0.55)

    def test_ranking_prefers_score_then_rating(self) -> None:
        products = [
            DummyProduct(1, "Смартфон", 3.0, 1),
            DummyProduct(2, "Смартфон Pro", 5.0, 10),
            DummyProduct(3, "Ноутбук", 5.0, 20),
        ]

        ranked = rank_products(products, "смартфон")

        self.assertEqual([product.id for product in ranked], [2, 1])

    def test_empty_query_returns_everything(self) -> None:
        products = [DummyProduct(1, "A"), DummyProduct(2, "B")]
        self.assertEqual(rank_products(products, ""), products)
