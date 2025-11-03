from __future__ import annotations
from PyQt6.QtWidgets import QDialog, QFormLayout, QLineEdit, QDialogButtonBox, QComboBox, QLabel, QMessageBox
from app.controllers.auth_controller import AuthController
from app.core.types import Role

class RegisterDialog(QDialog):
    def __init__(self, parent=None, ctrl: AuthController | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Регистрация")
        self.ctrl = ctrl or AuthController()

        self.full_name = QLineEdit()
        self.login = QLineEdit()
        self.password = QLineEdit(); self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm  = QLineEdit(); self.confirm.setEchoMode(QLineEdit.EchoMode.Password)

        self.full_name.setPlaceholderText("Напр.: Иванов Иван")
        self.login.setPlaceholderText("Напр.: ivan.petrov")
        self.password.setPlaceholderText("минимум 6 символов")
        self.confirm.setPlaceholderText("повторите пароль")

        self.role_box = QComboBox()
        self.info = QLabel(""); self.info.setStyleSheet("color:#666;")

        if self.ctrl.users_count() == 0:
            self.role_box.addItems([Role.admin.value, Role.manager.value, Role.viewer.value, Role.client.value])
            self.info.setText("Первый пользователь — можно выбрать любую роль (в т.ч. admin).")
        else:
            self.role_box.addItems([Role.viewer.value, Role.client.value])
            self.info.setText("Роль по умолчанию: viewer или client.")

        layout = QFormLayout(self)
        layout.addRow("Имя (ФИО):", self.full_name)
        layout.addRow("Логин:", self.login)
        layout.addRow("Пароль:", self.password)
        layout.addRow("Повторите пароль:", self.confirm)
        layout.addRow("Роль:", self.role_box)
        layout.addRow(self.info)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.try_register)
        btns.rejected.connect(self.reject)
        layout.addRow(btns)

    def try_register(self) -> None:
        role = Role(self.role_box.currentText())
        ok, msg = self.ctrl.register(
            self.login.text(),
            self.password.text(),
            self.confirm.text(),
            full_name=self.full_name.text(),
            role=role,
        )
        if ok:
            self.accept()
        else:
            QMessageBox.warning(self, "Ошибка регистрации", msg)

    def values(self) -> tuple[str, str]:
        # для автологина в LoginDialog
        return self.login.text().strip(), self.password.text()
