import unittest
from datetime import date

from app.validation import (
    CardValidationError,
    detect_brand,
    is_declined_test_card,
    luhn_check,
    validate_card,
    validate_card_number,
    validate_cvv,
)


class ValidationTests(unittest.TestCase):
    def test_luhn_known_numbers(self) -> None:
        self.assertTrue(luhn_check("4242424242424242"))
        self.assertTrue(luhn_check("4242424242420000"))
        self.assertFalse(luhn_check("4242424242424241"))
        self.assertFalse(luhn_check(""))

    def test_card_number_validation(self) -> None:
        self.assertEqual(validate_card_number("4242 4242 4242 4242"), "4242424242424242")

        for invalid in ("1234", "4242424242424241", "abcd"):
            with self.subTest(invalid=invalid):
                with self.assertRaises(CardValidationError):
                    validate_card_number(invalid)

    def test_cvv_validation(self) -> None:
        self.assertEqual(validate_cvv("123"), "123")
        self.assertEqual(validate_cvv("1234"), "1234")
        for invalid in ("12", "12a", ""):
            with self.subTest(invalid=invalid):
                with self.assertRaises(CardValidationError):
                    validate_cvv(invalid)

    def test_brand_detection(self) -> None:
        self.assertEqual(detect_brand("4242424242424242"), "Visa")
        self.assertEqual(detect_brand("5555555555554444"), "Mastercard")
        self.assertEqual(detect_brand("2200000000000004"), "МИР")

    def test_expiry_validation(self) -> None:
        today = date(2026, 12, 4)
        details = validate_card("4242424242424242", "12/26", "123", today=today)
        self.assertEqual(details.expiry_month, 12)
        self.assertEqual(details.expiry_year, 2026)

        for expired in ("11/26", "01/20"):
            with self.subTest(expired=expired):
                with self.assertRaises(CardValidationError) as raised:
                    validate_card("4242424242424242", expired, "123", today=today)
                self.assertTrue(any("истёк" in error for error in raised.exception.errors))

    def test_declined_test_card(self) -> None:
        self.assertTrue(is_declined_test_card("4242 4242 4242 0000"))
        self.assertFalse(is_declined_test_card("4242 4242 4242 4242"))
