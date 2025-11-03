from __future__ import annotations
from typing import List, Any
from PyQt6.QtCore import QAbstractTableModel, Qt, QModelIndex, QVariant
from app.models.customer import Customer

HEADERS = ["ID", "ФИО/Название", "Телефон", "Email", "ИНН/ID", "Тип", "Счёт", "Баланс", "Валюта", "Создан"]

class CustomerTableModel(QAbstractTableModel):
    def __init__(self, items: List[Customer] | None = None) -> None:
        super().__init__()
        self._items: List[Customer] = items or []

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return len(self._items)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return len(HEADERS)

    def headerData(self, section: int, orientation, role=Qt.ItemDataRole.DisplayRole) -> Any:
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            if 0 <= section < len(HEADERS):
                return HEADERS[section]
        return QVariant()

    def data(self, index: QModelIndex, role=Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return QVariant()
        row = index.row()
        col = index.column()
        if not (0 <= row < len(self._items)) or not (0 <= col < len(HEADERS)):
            return QVariant()

        c = self._items[row]
        if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole):
            mapping = [c.id, c.full_name, c.phone, c.email, c.tin, c.kind, c.account_number, f"{c.balance:.2f}",
                       c.currency, c.created_at]
            return mapping[col]
        return QVariant()

    def customer_at(self, row: int) -> Customer:
        return self._items[row]

    def set_items(self, items: List[Customer]) -> None:
        self.beginResetModel()
        self._items = items
        self.endResetModel()
