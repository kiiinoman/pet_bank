from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QMessageBox, QFormLayout, QLineEdit, QComboBox
)
from PyQt6.QtWidgets import QHeaderView

from app.controllers.user_admin_controller import UserAdminController
from app.core.types import Role
from app.security.session import current_user


class UsersAdminWindow(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Пользователи")
        self.setMinimumSize(720, 420)     # разумный минимум
        self.setSizeGripEnabled(True)     # можно тянуть уголок для изменения размера

        self.ctrl = UserAdminController()

        # кнопки действия
        self.btn_refresh = QPushButton("Обновить")
        self.btn_add = QPushButton("Добавить")
        self.btn_edit = QPushButton("Изменить роль/статус")
        self.btn_profile = QPushButton("Профиль...")
        self.btn_reset = QPushButton("Сброс пароля")
        self.btn_delete = QPushButton("Удалить")   # <-- новинка

        top = QHBoxLayout()
        top.addWidget(self.btn_refresh)
        top.addStretch()
        top.addWidget(self.btn_add)
        top.addWidget(self.btn_edit)
        top.addWidget(self.btn_profile)
        top.addWidget(self.btn_reset)
        top.addWidget(self.btn_delete)

        # таблица
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["ID", "Логин", "Роль", "Активен", "Создан"])
        self.table.setSelectionBehavior(self.table.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(self.table.SelectionMode.SingleSelection)
        self.table.setEditTriggers(self.table.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)

        # адаптивные колонки
        hh = self.table.horizontalHeader()
        hh.setStretchLastSection(True)
        hh.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)        # равномерно растягивать
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)  # ID по содержимому
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)  # Роль
        hh.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)  # Активен

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.addLayout(top)
        layout.addWidget(self.table, 1)  # 1 — вес, чтобы таблица занимала оставшееся пространство

        # события
        self.btn_refresh.clicked.connect(self.refresh)
        self.btn_add.clicked.connect(self.on_add)
        self.btn_edit.clicked.connect(self.on_edit)
        self.btn_profile.clicked.connect(self.on_profile)
        self.btn_reset.clicked.connect(self.on_reset)
        self.btn_delete.clicked.connect(self.on_delete)

        self.refresh()

    # ---- утилиты ----
    def selected_id(self) -> int | None:
        sel = self.table.selectionModel().selectedRows()
        if not sel: return None
        row = sel[0].row()
        return int(self.table.item(row, 0).text())

    def refresh(self) -> None:
        users = self.ctrl.list_users()
        self.table.setRowCount(len(users))
        for i, u in enumerate(users):
            self.table.setItem(i, 0, QTableWidgetItem(str(u.id)))
            self.table.setItem(i, 1, QTableWidgetItem(u.login))
            self.table.setItem(i, 2, QTableWidgetItem(u.role.value))
            self.table.setItem(i, 3, QTableWidgetItem("Да" if u.is_active else "Нет"))
            self.table.setItem(i, 4, QTableWidgetItem(u.created_at or ""))

    # ---- действия ----
    def on_add(self) -> None:
        dlg = _UserEditDialog(self, mode="add")
        if dlg.exec():
            login, pwd, role = dlg.values_add()
            try:
                self.ctrl.create_user(login, pwd, role)
                self.refresh()
            except Exception as e:
                QMessageBox.warning(self, "Ошибка", str(e))

    def on_edit(self) -> None:
        uid = self.selected_id()
        if not uid:
            return
        dlg = _UserEditDialog(self, mode="edit")
        if dlg.exec():
            role, active = dlg.values_edit()
            try:
                self.ctrl.set_role(uid, role)
                self.ctrl.set_active(uid, active)
                self.refresh()
            except Exception as e:
                QMessageBox.warning(self, "Ошибка", str(e))

    def on_reset(self) -> None:
        uid = self.selected_id()
        if not uid:
            return
        dlg = _ResetPwdDialog(self)
        if dlg.exec():
            pwd = dlg.value()
            try:
                self.ctrl.reset_password(uid, pwd)
                QMessageBox.information(self, "Готово", "Пароль обновлён.")
            except Exception as e:
                QMessageBox.warning(self, "Ошибка", str(e))

    def on_profile(self) -> None:
        uid = self.selected_id()
        if not uid:
            return
        p = self.ctrl.get_profile(uid)
        dlg = _ProfileDialog(self, p)
        if dlg.exec():
            self.ctrl.save_profile(dlg.profile())

    def on_delete(self) -> None:
        uid = self.selected_id()
        if not uid:
            return
        cu = current_user()
        if cu and cu.id == uid:
            QMessageBox.information(self, "Удаление", "Нельзя удалить текущего пользователя.")
            return
        ok = QMessageBox.question(
            self,
            "Подтверждение",
            "Удалить выбранного пользователя? Все его данные будут удалены/отвязаны.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if ok == QMessageBox.StandardButton.Yes:
            try:
                self.ctrl.delete_user(uid)
                self.refresh()
            except Exception as e:
                QMessageBox.warning(self, "Ошибка", str(e))


# --------- диалоги-помощники ---------
class _UserEditDialog(QDialog):
    def __init__(self, parent=None, mode="add") -> None:
        super().__init__(parent)
        self.setWindowTitle("Пользователь")
        self.setMinimumWidth(360)

        self.mode = mode
        self.login = QLineEdit()
        self.pwd = QLineEdit(); self.pwd.setEchoMode(QLineEdit.EchoMode.Password)
        self.role = QComboBox(); self.role.addItems([r.value for r in Role])

        self.active = QComboBox(); self.active.addItems(["Активен", "Заблокирован"])

        form = QFormLayout(self)
        if mode == "add":
            form.addRow("Логин:", self.login)
            form.addRow("Пароль:", self.pwd)
            form.addRow("Роль:", self.role)
        else:
            form.addRow("Роль:", self.role)
            form.addRow("Статус:", self.active)

        from PyQt6.QtWidgets import QDialogButtonBox
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept); btns.rejected.connect(self.reject)
        form.addRow(btns)

    def values_add(self):
        return self.login.text().strip(), self.pwd.text(), Role(self.role.currentText())

    def values_edit(self):
        return Role(self.role.currentText()), (self.active.currentText() == "Активен")


class _ResetPwdDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Сброс пароля")
        self.setMinimumWidth(320)
        self.pwd = QLineEdit(); self.pwd.setEchoMode(QLineEdit.EchoMode.Password)
        form = QFormLayout(self)
        form.addRow("Новый пароль:", self.pwd)
        from PyQt6.QtWidgets import QDialogButtonBox
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept); btns.rejected.connect(self.reject)
        form.addRow(btns)
    def value(self) -> str:
        return self.pwd.text()


from app.models.user import UserProfile  # импорт внизу, чтобы не зацикливать
class _ProfileDialog(QDialog):
    def __init__(self, parent=None, p: UserProfile | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Профиль пользователя")
        self.setMinimumWidth(420)
        self._p = p or UserProfile(user_id=0)

        self.full_name = QLineEdit(self._p.full_name)
        self.address = QLineEdit(self._p.address)
        self.marital = QComboBox(); self.marital.addItems(["", "single", "married", "divorced", "widowed"])
        self.marital.setCurrentText(self._p.marital_status)
        self.phone = QLineEdit(self._p.phone)
        self.email = QLineEdit(self._p.email)
        self.birth = QLineEdit(self._p.birthdate)

        form = QFormLayout(self)
        form.addRow("ФИО:", self.full_name)
        form.addRow("Адрес:", self.address)
        form.addRow("Семейное положение:", self.marital)
        form.addRow("Телефон:", self.phone)
        form.addRow("Email:", self.email)
        form.addRow("Дата рождения (YYYY-MM-DD):", self.birth)

        from PyQt6.QtWidgets import QDialogButtonBox
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept); btns.rejected.connect(self.reject)
        form.addRow(btns)

    def profile(self) -> UserProfile:
        self._p.full_name = self.full_name.text().strip()
        self._p.address = self.address.text().strip()
        self._p.marital_status = self.marital.currentText()
        self._p.phone = self.phone.text().strip()
        self._p.email = self.email.text().strip()
        self._p.birthdate = self.birth.text().strip()
        return self._p
