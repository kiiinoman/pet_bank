from __future__ import annotations
import random
from datetime import datetime, timedelta

from app.models.database import get_connection
from app.models.transaction import TransactionRepository, Transaction


def generate_demo_transactions_for_user(*, customer_id: int, user_id: int | None, count: int = 8) -> None:
    """
    Генерирует реалистичные транзакции для клиента:
      - первые операции — пополнения
      - затем чередуются траты и начисления процентов
      - баланс клиента обновляется
    """
    if not customer_id:
        print("⚠️ generate_demo_transactions_for_user: нет customer_id — пропуск")
        return

    conn = get_connection()
    trepo = TransactionRepository(conn)
    now = datetime.now()
    currency = "RUB"

    balance = 0.0
    for i in range(count):
        days_ago = random.randint(0, 90)
        posted_at = (now - timedelta(days=days_ago)).strftime("%Y-%m-%d %H:%M:%S")

        # первые 2 транзакции — пополнения
        if i < 2:
            amount = round(random.uniform(1000, 20000), 2)
            desc = random.choice(["Пополнение счёта", "Зачисление"])
        else:
            # 70% — траты, 30% — поступления
            if random.random() < 0.7:
                amount = -round(random.uniform(500, 8000), 2)
                desc = random.choice(["Оплата покупок", "Снятие наличных", "Перевод", "Комиссия банка"])
            else:
                amount = round(random.uniform(500, 10000), 2)
                desc = random.choice(["Возврат средств", "Проценты по вкладу", "Пополнение"])

        balance += amount

        t = Transaction(
            id=None,
            customer_id=customer_id,
            user_id=user_id,
            posted_at=posted_at,
            amount=amount,
            currency=currency,
            description=desc,
        )
        trepo.create(t)

    conn.commit()
    print(f"💰 Созданы {count} транзакций для клиента id={customer_id}, user={user_id}")


def generate_demo_transactions_for_all() -> None:
    """
    Генерация транзакций для всех клиентов, если их ещё нет.
    """
    from app.models.customer import CustomerRepository

    conn = get_connection()
    crepo = CustomerRepository(conn)
    trepo = TransactionRepository(conn)
    customers = crepo.list()

    total_tx = 0
    for c in customers:
        txs = trepo.list_by_customer(c.id)
        if len(txs) == 0:
            generate_demo_transactions_for_user(customer_id=c.id, user_id=c.user_id, count=random.randint(5, 12))
            total_tx += 1

    print(f"✅ Обновлено клиентов с автогенерацией транзакций: {total_tx}")
