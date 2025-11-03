from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, List
import sqlite3

from app.models.database import get_connection
from app.services.accounting import generate_account_number  # генерация счёта


@dataclass
class Customer:
    id: Optional[int]
    full_name: str
    phone: str = ""
    email: str = ""
    tin: str = ""
    kind: str = "person"         # person / company
    account_number: str = ""     # 20 цифр, уникален
    balance: float = 0.0
    currency: str = "RUB"
    user_id: Optional[int] = None
    created_at: Optional[str] = None


class CustomerRepository:
    """Доступ к таблице customers."""

    def __init__(self, conn: sqlite3.Connection | None = None) -> None:
        self.conn = conn or get_connection()

    # -------------------- READ -------------------- #
    def list(self, search: str = "") -> List[Customer]:
        cur = self.conn.cursor()
        if search:
            like = f"%{search}%"
            cur.execute(
                """
                SELECT * FROM customers
                 WHERE full_name LIKE ?
                    OR phone LIKE ?
                    OR email LIKE ?
                    OR tin LIKE ?
                    OR account_number LIKE ?
                ORDER BY id DESC
                """,
                (like, like, like, like, like),
            )
        else:
            cur.execute("SELECT * FROM customers ORDER BY id DESC")
        return [self._row_to_customer(r) for r in cur.fetchall()]

    def get(self, cid: int) -> Optional[Customer]:
        r = self.conn.execute("SELECT * FROM customers WHERE id=?", (cid,)).fetchone()
        return self._row_to_customer(r) if r else None

    def get_by_user_id(self, user_id: int) -> Optional[Customer]:
        r = self.conn.execute("SELECT * FROM customers WHERE user_id=?", (user_id,)).fetchone()
        return self._row_to_customer(r) if r else None

    # -------------------- WRITE -------------------- #
    def create(self, c: Customer) -> int:
        """Создать клиента. Если счёт не указан — сгенерируем уникальный."""
        if not c.account_number:
            c.account_number = self._generate_unique_account()

        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT INTO customers
                (full_name, phone, email, tin, kind,
                 account_number, balance, currency, user_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                c.full_name, c.phone, c.email, c.tin, c.kind,
                c.account_number, float(c.balance), c.currency, c.user_id,
            ),
        )
        self.conn.commit()
        return cur.lastrowid

    def update(self, c: Customer) -> None:
        """Обновить клиента по id. При пустом счёте — сгенерируем новый уникальный."""
        if not c.id:
            raise ValueError("Customer ID required for update")

        if not c.account_number:
            c.account_number = self._generate_unique_account()

        self.conn.execute(
            """
            UPDATE customers
               SET full_name=?,
                   phone=?,
                   email=?,
                   tin=?,
                   kind=?,
                   account_number=?,
                   balance=?,
                   currency=?,
                   user_id=?
             WHERE id=?;
            """,
            (
                c.full_name, c.phone, c.email, c.tin, c.kind,
                c.account_number, float(c.balance), c.currency, c.user_id, c.id,
            ),
        )
        self.conn.commit()

    def delete(self, cid: int) -> None:
        self.conn.execute("DELETE FROM customers WHERE id=?", (cid,))
        self.conn.commit()

    # -------------------- SYNC (user -> customer) -------------------- #
    def upsert_from_user_profile(
        self,
        *,
        user_id: int,
        full_name: str,
        phone: str = "",
        email: str = "",
    ) -> int:
        """
        Создаёт клиента, связанного с user_id (если не существует),
        или обновляет базовые поля. Возвращает id клиента.
        """
        row = self.conn.execute(
            "SELECT id FROM customers WHERE user_id=?",
            (user_id,),
        ).fetchone()

        if row:
            cid = int(row["id"])
            self.conn.execute(
                "UPDATE customers SET full_name=?, phone=?, email=? WHERE id=?",
                (full_name or "", phone or "", email or "", cid),
            )
            self.conn.commit()
            return cid

        # создаём нового клиента, гарантируя уникальный счёт
        acc = self._generate_unique_account()
        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT INTO customers
                (full_name, phone, email, tin, kind, account_number,
                 balance, currency, user_id)
            VALUES (?, ?, ?, '', 'person', ?, 0.0, 'RUB', ?)
            """,
            (full_name or "", phone or "", email or "", acc, user_id),
        )
        self.conn.commit()
        return cur.lastrowid

    # -------------------- INTERNALS -------------------- #
    def _generate_unique_account(self) -> str:
        """
        Генерирует уникальный номер счёта (20 цифр), проверяя существующие.
        Использует общий сервис generate_account_number(), при коллизии — повтор.
        """
        while True:
            acc = generate_account_number(self.conn)  # может учесть БИК/псевдо-банк и контрольную сумму
            exists = self.conn.execute(
                "SELECT 1 FROM customers WHERE account_number=?",
                (acc,),
            ).fetchone()
            if not exists:
                return acc

    @staticmethod
    def _row_to_customer(row) -> Customer:
        return Customer(
            id=row["id"],
            full_name=row["full_name"],
            phone=row["phone"] or "",
            email=row["email"] or "",
            tin=row["tin"] or "",
            kind=row["kind"] or "person",
            account_number=row["account_number"] or "",
            balance=float(row["balance"] or 0.0),
            currency=row["currency"] or "RUB",
            user_id=row["user_id"],
            created_at=row["created_at"],
        )
