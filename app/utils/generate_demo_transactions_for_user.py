from __future__ import annotations
import random
from datetime import datetime, timedelta

from app.models.database import get_connection
from app.models.transaction import TransactionRepository, Transaction
from app.models.customer import CustomerRepository


def generate_demo_transactions_for_user(*, customer_id: int | None, user_id: int | None, count: int = 10) -> None:
    """Создаёт стартовые транзакции для конкретного клиента."""
    conn = get_connection()
    trepo = TransactionRepository(conn)
    crepo = CustomerRepository(conn)

    # если customer_id неизвестен, попробуем найти по user_id
    if not customer_id and user_id:
        customer = crepo.find_by_user_id(user_id)
        if not customer:
            print(f"⚠️ Не найден клиент для user_id={user_id}")
            return
        customer_id = customer.id

    if not customer_id:
        print("⚠️ Нет customer_id для генерации транзакций.")
        return

    now = datetime.now()
    currencies = ["RUB", "USD", "EUR"]
    descriptions = [
        "Пополнение счёта",
        "Покупка",
        "Оплата услуг",
        "Снятие наличных",
        "Перевод клиенту",
        "Зачисление процентов",
        "Комиссия банка",
    ]

    for _ in range(count):
        days_ago = random.randint(1, 90)
        posted_at = (now - timedelta(days=days_ago)).strftime("%Y-%m-%d %H:%M:%S")
        amount = round(random.uniform(-20000, 60000), 2)
        currency = random.choice(currencies)
        desc = random.choice(descriptions)

        tx = Transaction(
            id=None,
            customer_id=customer_id,
            user_id=user_id,
            posted_at=posted_at,
            amount=amount,
            currency=currency,
            description=desc,
        )
        trepo.create(tx)

    conn.commit()  # ⚠️ обязательно сохраняем!
    print(f"💰 Сгенерировано {count} транзакций для клиента id={customer_id}")
