"""Small SQLite-backed storage for simulated payments.

The service deliberately has no ORM and no external database: a payment
simulator only needs a durable list of "invoices" and their statuses.
"""

from __future__ import annotations

import sqlite3
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS payments (
    id TEXT PRIMARY KEY,
    amount TEXT NOT NULL,
    currency TEXT NOT NULL DEFAULT 'RUB',
    description TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending',
    card_last4 TEXT,
    card_brand TEXT,
    callback_url TEXT NOT NULL,
    return_url TEXT NOT NULL,
    marketplace_order_id TEXT,
    failure_reason TEXT,
    created_at TEXT NOT NULL,
    paid_at TEXT
);
"""


@dataclass(frozen=True)
class PaymentRecord:
    id: str
    amount: Decimal
    currency: str
    description: str
    status: str
    card_last4: str | None
    card_brand: str | None
    callback_url: str
    return_url: str
    order_id: str | None
    failure_reason: str | None
    created_at: str
    paid_at: str | None


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class PaymentStore:
    def __init__(self, database_path: str) -> None:
        self._lock = threading.Lock()
        self._closed = False
        if database_path != ":memory:":
            Path(database_path).parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(database_path, check_same_thread=False)
        self._connection.row_factory = sqlite3.Row
        with self._lock, self._connection:
            self._connection.executescript(SCHEMA)

    def _to_record(self, row: sqlite3.Row) -> PaymentRecord:
        return PaymentRecord(
            id=row["id"],
            amount=Decimal(row["amount"]),
            currency=row["currency"],
            description=row["description"],
            status=row["status"],
            card_last4=row["card_last4"],
            card_brand=row["card_brand"],
            callback_url=row["callback_url"],
            return_url=row["return_url"],
            order_id=row["marketplace_order_id"],
            failure_reason=row["failure_reason"],
            created_at=row["created_at"],
            paid_at=row["paid_at"],
        )

    def create(
        self,
        payment_id: str,
        *,
        amount: Decimal,
        currency: str,
        description: str,
        callback_url: str,
        return_url: str,
    ) -> PaymentRecord:
        with self._lock, self._connection:
            self._connection.execute(
                """
                INSERT INTO payments
                    (id, amount, currency, description, status, callback_url, return_url, created_at)
                VALUES (?, ?, ?, ?, 'pending', ?, ?, ?)
                """,
                (
                    payment_id,
                    str(amount.quantize(Decimal("0.01"))),
                    currency,
                    description,
                    callback_url,
                    return_url,
                    _utc_now(),
                ),
            )
        return self.get(payment_id)

    def get(self, payment_id: str) -> PaymentRecord | None:
        with self._lock:
            row = self._connection.execute(
                "SELECT * FROM payments WHERE id = ?", (payment_id,)
            ).fetchone()
        return self._to_record(row) if row is not None else None

    def mark_paid(
        self,
        payment_id: str,
        *,
        card_last4: str,
        card_brand: str,
        order_id: str | None = None,
    ) -> None:
        with self._lock, self._connection:
            self._connection.execute(
                """
                UPDATE payments
                SET status = 'paid',
                    card_last4 = ?,
                    card_brand = ?,
                    paid_at = ?,
                    failure_reason = NULL,
                    marketplace_order_id = COALESCE(?, marketplace_order_id)
                WHERE id = ?
                """,
                (card_last4, card_brand, _utc_now(), order_id, payment_id),
            )

    def mark_declined(self, payment_id: str, reason: str) -> None:
        with self._lock, self._connection:
            self._connection.execute(
                "UPDATE payments SET status = 'declined', failure_reason = ? WHERE id = ?",
                (reason, payment_id),
            )

    def set_order_id(self, payment_id: str, order_id: str) -> None:
        with self._lock, self._connection:
            self._connection.execute(
                "UPDATE payments SET marketplace_order_id = ? WHERE id = ?",
                (order_id, payment_id),
            )

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
            self._connection.close()
