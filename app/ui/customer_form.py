from __future__ import annotations

from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QComboBox,
    QDoubleSpinBox,
    QMessageBox,
)

from PyQt6.QtGui import QRegularExpressionValidator
from PyQt6.QtCore import QRegularExpression

from app.controllers.customer_controller import CustomerController
from app.models.customer import Customer


class CustomerFormDialog(QDialog):
    """
    Диалог создания/редактирования клиента.
    Если передан customer — режим редактирования, иначе создание.
    Сохранение выполняется через CustomerController внутри диалога.
    """

    def __init__(self, parent=None, *, customer: Customer | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Клиент")
        self.ctrl = CustomerController()  # контроллер сам работает с репозиторием
        self.customer = customer

        # ----- Поля формы -----
        self.name_edit = QLineEdit(customer.full_name if customer else "")
        self.phone_edit = QLineEdit(customer.phone if customer else "")
        self.email_edit = QLineEdit(customer.email if customer else "")
        self.tin_edit = QLineEdit(customer.tin if customer else "")

        self.kind_box = QComboBox()
        self.kind_box.addItems(["person", "company"])
        self.kind_box.setCurrentText(customer.kind if customer else "person")

        self.account_edit = QLineEdit(customer.account_number if customer else "")
        self.balance_spin = QDoubleSpinBox()
        self.balance_spin.setRange(0.0, 1_000_000_000_000.0)
        self.balance_spin.setDecimals(2)
        self.balance_spin.setValue(float(customer.balance) if customer else 0.0)

        self.currency_box = QComboBox()
        self.currency_box.addItems(["RUB", "USD", "EUR"])
        self.currency_box.setCurrentText(customer.currency if customer else "RUB")

        # Плейсхолдеры
        self.name_edit.setPlaceholderText("Иванов Иван Иванович  •  ООО «Альфа»")
        self.phone_edit.setPlaceholderText("+7 999 123-45-67")
        self.email_edit.setPlaceholderText("user@example.com")
        self.tin_edit.setPlaceholderText("7701234567")
        self.account_edit.setPlaceholderText("Оставьте пустым — сгенерируется автоматически (20 цифр)")

        # Валидаторы (мягкие, не мешают сохранению — строгая валидация в сервисе)
        self.phone_edit.setValidator(QRegularExpressionValidator(QRegularExpression(r"^[0-9+\-\s()]{0,20}$"), self))
        self.email_edit.setValidator(QRegularExpressionValidator(QRegularExpression(r"^[^@\s]+@[^@\s]+\.[^@\s]+$"), self))
        self.tin_edit.setValidator(QRegularExpressionValidator(QRegularExpression(r"^[0-9A-Za-z\-]{0,20}$"), self))
        self.account_edit.setValidator(QRegularExpressionValidator(QRegularExpression(r"^[0-9]{0,20}$"), self))

        # Компоновка
        layout = QFormLayout(self)
        layout.addRow("ФИО/Название:", self.name_edit)
        layout.addRow("Телефон:", self.phone_edit)
        layout.addRow("Email:", self.email_edit)
        layout.addRow("ИНН/ID:", self.tin_edit)
        layout.addRow("Тип клиента:", self.kind_box)
        layout.addRow("Номер счёта:", self.account_edit)
        layout.addRow("Баланс:", self.balance_spin)
        layout.addRow("Валюта:", self.currency_box)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self._on_accept)
        btns.rejected.connect(self.reject)
        layout.addRow(btns)

    # --------------------------------------------------------------------
    # Сохранение (создание/редактирование)
    # --------------------------------------------------------------------
    def _on_accept(self) -> None:
        name = self.name_edit.text().strip()
        phone = self.phone_edit.text().strip()
        email = self.email_edit.text().strip()
        tin = self.tin_edit.text().strip()
        kind = self.kind_box.currentText()
        account = self.account_edit.text().strip()  # можно оставить пустым — сгенерируется
        balance = float(self.balance_spin.value())
        currency = self.currency_box.currentText()

        try:
            if self.customer and self.customer.id:
                self.ctrl.update(
                    self.customer.id, name, phone, email, tin, kind, account, balance, currency
                )
            else:
                self.ctrl.create(
                    name, phone, email, tin, kind, account, balance, currency
                )
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", str(e))
            return

        self.accept()
