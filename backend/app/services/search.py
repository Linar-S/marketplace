"""Language-tolerant product search.

The marketplace runs on SQLite today and PostgreSQL later, so the fuzzy
matching is done in Python instead of relying on a database extension:
`pg_trgm` is not available in SQLite, and adding `rapidfuzz` is unnecessary for
an MVP catalog.

Matching pipeline:

* Unicode NFKD, case folding, combining marks removed (é -> e, й -> и);
* punctuation/spaces normalised;
* Russian text is transliterated to Latin and compared both ways
  ("Смартфон" matches "smartfon"/"smartphone");
* tokens are compared with Damerau-Levenshtein distance with a length-aware
  threshold, which tolerates 1-2 typos;
* exact/prefix/substring matches rank above fuzzy matches;
* ties are broken by product rating (popularity).

For very large catalogs this should move to a database full-text/trigram index.
"""

from __future__ import annotations

import re
import unicodedata

_TOKEN_RE = re.compile(r"[a-zа-яё0-9]+")
_WORD_RE = re.compile(r"[^\w]+", re.UNICODE)

_RU_TO_LAT = str.maketrans(
    {
        "а": "a",
        "б": "b",
        "в": "v",
        "г": "g",
        "д": "d",
        "е": "e",
        "ё": "e",
        "ж": "zh",
        "з": "z",
        "и": "i",
        "й": "y",
        "к": "k",
        "л": "l",
        "м": "m",
        "н": "n",
        "о": "o",
        "п": "p",
        "р": "r",
        "с": "s",
        "т": "t",
        "у": "u",
        "ф": "f",
        "х": "kh",
        "ц": "ts",
        "ч": "ch",
        "ш": "sh",
        "щ": "sch",
        "ъ": "",
        "ы": "y",
        "ь": "",
        "э": "e",
        "ю": "yu",
        "я": "ya",
    }
)

MIN_SCORE = 0.55


def normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", (text or "").casefold())
    without_marks = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    without_marks = without_marks.replace("ё", "е")
    return " ".join(_WORD_RE.sub(" ", without_marks).split())


def transliterate(text: str) -> str:
    # Casefold before translating, otherwise uppercase Cyrillic (С) is missed.
    return normalize(normalize(text).translate(_RU_TO_LAT))


def _variants(text: str) -> list[str]:
    normalized = normalize(text)
    values = {normalized, transliterate(normalized)}
    return [value for value in values if value]


def _tokens(text: str) -> list[str]:
    return _TOKEN_RE.findall(normalize(text))


def _distance(left: str, right: str) -> int:
    """Damerau-Levenshtein distance (optimal string alignment)."""
    if left == right:
        return 0
    if not left:
        return len(right)
    if not right:
        return len(left)

    previous_previous: list[int] = []
    previous = list(range(len(right) + 1))

    for i, left_char in enumerate(left, start=1):
        current = [i]
        for j, right_char in enumerate(right, start=1):
            cost = 0 if left_char == right_char else 1
            value = min(
                previous[j] + 1,
                current[j - 1] + 1,
                previous[j - 1] + cost,
            )
            if (
                i > 1
                and j > 1
                and left_char == right[j - 2]
                and left[i - 2] == right_char
            ):
                value = min(value, previous_previous[j - 2] + 1)
            current.append(value)
        previous_previous, previous = previous, current

    return previous[-1]


def _allowed_distance(length: int) -> int:
    if length <= 4:
        return 1
    if length <= 8:
        return 2
    return 3


def _token_score(query_token: str, candidate_token: str) -> float:
    if query_token == candidate_token:
        return 1.0
    if candidate_token.startswith(query_token):
        return 0.92
    if query_token.startswith(candidate_token):
        return 0.86

    distance = _distance(query_token, candidate_token)
    if distance > _allowed_distance(max(len(query_token), len(candidate_token))):
        return 0.0
    longest = max(len(query_token), len(candidate_token))
    return 0.55 + 0.35 * (1 - distance / longest)


def _string_score(query: str, candidate: str) -> float:
    if not query or not candidate:
        return 0.0
    if query == candidate:
        return 1.0
    if candidate.startswith(query):
        return 0.95
    if query in candidate:
        return 0.85

    distance = _distance(query, candidate)
    if distance > _allowed_distance(len(query)):
        return 0.0
    return 0.55 + 0.4 * (1 - distance / max(len(query), len(candidate)))


def score(query: str, product_name: str) -> float:
    query_variants = _variants(query)
    product_variants = _variants(product_name)
    if not query_variants or not product_variants:
        return 0.0

    best = 0.0
    for query_variant in query_variants:
        for product_variant in product_variants:
            best = max(best, _string_score(query_variant, product_variant))

            query_tokens = _tokens(query_variant)
            product_tokens = _tokens(product_variant)
            if not query_tokens or not product_tokens:
                continue

            token_scores = []
            for query_token in query_tokens:
                token_scores.append(
                    max(
                        (_token_score(query_token, product_token) for product_token in product_tokens),
                        default=0.0,
                    )
                )

            if all(value > 0 for value in token_scores):
                average = sum(token_scores) / len(token_scores)
                best = max(best, average)
            elif max(token_scores, default=0.0) >= 0.9:
                # A single very strong token match is enough ("iphone 15" vs
                # "iPhone 15 Pro Max").
                best = max(best, max(token_scores) * 0.9)

    return best


def rank_products(products, query: str):
    query = (query or "").strip()
    if not query:
        return list(products)

    scored = []
    for product in products:
        value = score(query, product.name)
        if value >= MIN_SCORE:
            scored.append((value, product))

    scored.sort(
        key=lambda item: (
            -item[0],
            -float(item[1].rating_average or 0),
            -int(item[1].rating_count or 0),
            item[1].id,
        )
    )
    return [product for _, product in scored]
