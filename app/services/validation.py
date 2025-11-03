# app/services/validation.py (добавьте функции/измените validate_customer)

import re
from app.core import errors

EMAIL_RX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RX = re.compile(r"^[0-9+\-\s()]{6,20}$")
TIN_RX   = re.compile(r"^[0-9A-Za-z\-]{6,20}$")
ACC_RX   = re.compile(r"^[0-9]{20}$")  # простой формат: ровно 20 цифр

def validate_customer(full_name: str, phone: str | None, email: str | None, tin: str | None,
                      account_number: str | None, balance: float | None, currency: str | None) -> None:
    if not full_name or len(full_name.strip()) < 2:
        raise errors.ValidationError("ФИО/Название клиента обязательно.")
    if email and not EMAIL_RX.match(email):
        raise errors.ValidationError("Некорректный email.")
    if phone and not PHONE_RX.match(phone):
        raise errors.ValidationError("Некорректный телефон.")
    if tin and not TIN_RX.match(tin):
        raise errors.ValidationError("Некорректный идентификатор (ИНН/ID).")
    if account_number and not ACC_RX.match(account_number):
        raise errors.ValidationError("Номер счёта должен содержать ровно 20 цифр.")
    if balance is not None and balance < 0:
        raise errors.ValidationError("Баланс не может быть отрицательным.")
    if currency and currency not in ("RUB", "USD", "EUR"):
        raise errors.ValidationError("Недопустимая валюта.")
