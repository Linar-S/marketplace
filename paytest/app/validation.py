"""Card validation used by both the browser page and the API.

Payment numbers are fictional: any Luhn-valid 13-19 digit number is accepted.
Cards ending with 0000 are declined on purpose so the failure path can be
demonstrated without a real payment provider.
"""

from __future__ import annotations

import calendar
import re
from dataclasses import dataclass
from datetime import date

DECLINED_SUFFIX = "0000"


class CardValidationError(ValueError):
    def __init__(self, errors: list[str]) -> None:
        super().__init__(" ".join(errors))
        self.errors = errors


@dataclass(frozen=True)
class CardDetails:
    number: str
    brand: str
    last4: str
    expiry_month: int
    expiry_year: int


def normalize_card_number(value: str) -> str:
    return re.sub(r"\D", "", value or "")


def luhn_check(number: str) -> bool:
    digits = normalize_card_number(number)
    if not digits:
        return False
    total = 0
    for index, char in enumerate(reversed(digits)):
        digit = int(char)
        if index % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


def detect_brand(number: str) -> str:
    digits = normalize_card_number(number)
    if not digits:
        return "Card"
    if digits[0] == "4":
        return "Visa"
    if digits[:2].isdigit() and 51 <= int(digits[:2]) <= 55:
        return "Mastercard"
    if digits[:4].isdigit() and 2221 <= int(digits[:4]) <= 2720:
        return "Mastercard"
    if digits[:4].isdigit() and 2200 <= int(digits[:4]) <= 2204:
        return "МИР"
    return "Card"


def parse_expiry(value: str, today: date | None = None) -> tuple[int, int]:
    today = today or date.today()
    raw = re.sub(r"\s", "", value or "")
    match = re.fullmatch(r"(\d{2})/(\d{2}|\d{4})", raw)
    if match is None:
        raise CardValidationError(["Срок действия должен быть в формате ММ/ГГ"])

    month = int(match.group(1))
    year = int(match.group(2))
    if len(match.group(2)) == 2:
        year += 2000

    if not 1 <= month <= 12:
        raise CardValidationError(["Месяц в сроке действия должен быть от 01 до 12"])
    if year > today.year + 20:
        raise CardValidationError(["Срок действия карты вне допустимого диапазона"])

    last_day = calendar.monthrange(year, month)[1]
    if date(year, month, last_day) < today:
        raise CardValidationError(["Срок действия карты истёк"])
    return month, year


def validate_card_number(value: str) -> str:
    digits = normalize_card_number(value)
    if not 13 <= len(digits) <= 19:
        raise CardValidationError(["Номер карты должен содержать от 13 до 19 цифр"])
    if not luhn_check(digits):
        raise CardValidationError(["Неверный номер карты: проверка Луна не пройдена"])
    return digits


def validate_cvv(value: str) -> str:
    digits = re.sub(r"\D", "", value or "")
    if not 3 <= len(digits) <= 4:
        raise CardValidationError(["CVV должен содержать 3 или 4 цифры"])
    return digits


def validate_card(
    card_number: str,
    expiry: str,
    cvv: str,
    today: date | None = None,
) -> CardDetails:
    errors: list[str] = []
    digits = ""
    month = 0
    year = 0

    try:
        digits = validate_card_number(card_number)
    except CardValidationError as exc:
        errors.extend(exc.errors)

    try:
        month, year = parse_expiry(expiry, today=today)
    except CardValidationError as exc:
        errors.extend(exc.errors)

    try:
        validate_cvv(cvv)
    except CardValidationError as exc:
        errors.extend(exc.errors)

    if errors:
        raise CardValidationError(errors)

    return CardDetails(
        number=digits,
        brand=detect_brand(digits),
        last4=digits[-4:],
        expiry_month=month,
        expiry_year=year,
    )


def is_declined_test_card(number: str) -> bool:
    return normalize_card_number(number).endswith(DECLINED_SUFFIX)
