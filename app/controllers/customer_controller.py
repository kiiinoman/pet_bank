# app/controllers/customer_controller.py
from __future__ import annotations
from typing import List

from app.models.customer import CustomerRepository, Customer
from app.services.validation import validate_customer
from app.security.session import current_user
from app.core.types import Role


class AuthorizationError(Exception):
    pass


class CustomerController:
    """
    Контроллер для работы с клиентами без привязки к Qt-модели.
    Используется в MainWindow: сначала получаем список, затем
    обновляем таблицу через CustomerTableModel.set_items().
    """

    def __init__(self) -> None:
        self.repo = CustomerRepository()

    # --------- чтение ---------
    def list_customers(self, search: str = "") -> List[Customer]:
        return self.repo.list(search=search)

    # --------- модификации ---------
    def _check_write(self) -> None:
        cu = current_user()
        if not cu or cu.role not in (Role.admin, Role.manager):
            raise AuthorizationError("Недостаточно прав для изменения данных.")

    def create(
        self,
        full_name: str,
        phone: str,
        email: str,
        tin: str,
        kind: str,
        account_number: str | None,
        balance: float,
        currency: str,
    ) -> int:
        self._check_write()
        # валидация
        validate_customer(full_name, phone, email, tin, account_number or "", balance, currency)
        # репозиторий сам сгенерирует счёт, если пустой
        return self.repo.create(
            Customer(
                id=None,
                full_name=full_name,
                phone=phone,
                email=email,
                tin=tin,
                kind=kind,
                account_number=account_number or "",
                balance=balance,
                currency=currency,
            )
        )

    def update(
        self,
        cid: int,
        full_name: str,
        phone: str,
        email: str,
        tin: str,
        kind: str,
        account_number: str,
        balance: float,
        currency: str,
    ) -> None:
        self._check_write()
        validate_customer(full_name, phone, email, tin, account_number or "", balance, currency)
        self.repo.update(
            Customer(
                id=cid,
                full_name=full_name,
                phone=phone,
                email=email,
                tin=tin,
                kind=kind,
                account_number=account_number or "",
                balance=balance,
                currency=currency,
            )
        )

    def delete_customer(self, cid: int) -> None:
        self._check_write()
        self.repo.delete(cid)
