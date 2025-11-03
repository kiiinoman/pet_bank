from __future__ import annotations
from PyQt6.QtWidgets import (
    QDialog, QFormLayout, QLineEdit, QDialogButtonBox, QLabel, QPushButton, QHBoxLayout
)
from app.controllers.auth_controller import AuthController
from app.ui.register_dialog import RegisterDialog

class LoginDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Вход в систему")
        self.ctrl = AuthController()

        self.login = QLineEdit()
        self.password = QLineEdit(); self.password.setEchoMode(QLineEdit.EchoMode.Password)

        # Примеры заполнения
        self.login.setPlaceholderText("Напр.: admin")
        self.password.setPlaceholderText("Пароль (напр.: admin)")

        self.error = QLabel(""); self.error.setStyleSheet("color: red;")

        layout = QFormLayout(self)
        layout.addRow("Логин:", self.login)
        layout.addRow("Пароль:", self.password)
        layout.addRow(self.error)

        # Кнопки: Войти / Отмена + отдельная кнопка Регистрация
        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        btns.accepted.connect(self.try_login)
        btns.rejected.connect(self.reject)

        register_btn = QPushButton("Регистрация")
        register_btn.clicked.connect(self.open_register)

        btn_row = QHBoxLayout()
        btn_row.addWidget(register_btn)
        btn_row.addStretch()
        btn_row.addWidget(btns)

        layout.addRow(btn_row)

    def try_login(self) -> None:
        user = self.login.text().strip()
        pwd = self.password.text()
        if self.ctrl.login(user, pwd):
            self.accept()
        else:
            self.error.setText("Неверный логин или пароль.")
            self.password.selectAll()
            self.password.setFocus()

    def open_register(self) -> None:
        reg = RegisterDialog(self, ctrl=self.ctrl)
        if reg.exec():
            # После успешной регистрации — автологин
            u, p = reg.values()
            self.login.setText(u)
            self.password.setText(p)
            self.try_login()
