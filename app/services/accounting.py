# app/services/accounting.py
from __future__ import annotations
import random
import sqlite3

def _rand_digits(n: int) -> str:
    return "".join(random.choice("0123456789") for _ in range(n))

def generate_account_number(conn: sqlite3.Connection, *, prefix: str = "40817810") -> str:
    """
    Генерирует 20-значный номер счёта (условно-банковский), гарантируя уникальность в таблице customers.
    prefix можно изменить под нужды. Проверяем коллизии в БД.
    """
    while True:
        base = prefix + _rand_digits(max(0, 20 - len(prefix)))
        # подстрахуемся: если вдруг prefix длиннее — обрежем
        acc = base[:20]
        cur = conn.execute("SELECT 1 FROM customers WHERE account_number = ?", (acc,))
        if not cur.fetchone():
            return acc
