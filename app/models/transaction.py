from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, List
import sqlite3
from .database import get_connection


@dataclass
class Transaction:
    id: Optional[int]
    customer_id: Optional[int]          # может быть NULL (операция привязана к user_id)
    user_id: Optional[int]              # может быть NULL (операция только по клиенту)
    posted_at: str                      # "YYYY-MM-DD HH:MM:SS"
    amount: float
    currency: str = "RUB"
    description: str = ""


class TransactionRepository:
    def __init__(self, conn: sqlite3.Connection | None = None) -> None:
        self.conn = conn or get_connection()

    # ---------- create / delete ----------
    def create(self, t: Transaction) -> int:
        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT INTO transactions (customer_id, user_id, posted_at, amount, currency, description)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (t.customer_id, t.user_id, t.posted_at, t.amount, t.currency, t.description),
        )
        self.conn.commit()
        return cur.lastrowid

    def delete(self, tx_id: int) -> None:
        self.conn.execute("DELETE FROM transactions WHERE id=?", (tx_id,))
        self.conn.commit()

    # ---------- reads ----------
    def list_for_customer(self, customer_id: int) -> List[Transaction]:
        cur = self.conn.execute(
            "SELECT * FROM transactions WHERE customer_id=? ORDER BY posted_at ASC, id ASC",
            (customer_id,),
        )
        return [self._row(r) for r in cur.fetchall()]

    def list_for_user(self, user_id: int) -> List[Transaction]:
        cur = self.conn.execute(
            "SELECT * FROM transactions WHERE user_id=? ORDER BY posted_at ASC, id ASC",
            (user_id,),
        )
        return [self._row(r) for r in cur.fetchall()]

    def list_all(self) -> List[Transaction]:
        cur = self.conn.execute("SELECT * FROM transactions ORDER BY posted_at ASC, id ASC")
        return [self._row(r) for r in cur.fetchall()]

    def count(self) -> int:
        return int(self.conn.execute("SELECT COUNT(*) c FROM transactions").fetchone()["c"])

    # ---------- util ----------
    @staticmethod
    def _row(r) -> Transaction:
        return Transaction(
            id=r["id"],
            customer_id=r["customer_id"],
            user_id=r["user_id"],
            posted_at=r["posted_at"],
            amount=float(r["amount"]),
            currency=r["currency"],
            description=r["description"] or "",
        )
