# app/ui/user_dashboard.py
from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QFormLayout, QLineEdit, QComboBox, QMessageBox, QToolBar, QStatusBar
)

from app.security.session import current_user, clear_current_user
from app.models.user import UserRepository, UserProfile
from app.models.transaction import TransactionRepository
from app.models.customer import CustomerRepository

class UserDashboard(QMainWindow):
    """Личный кабинет клиента."""
    logged_out = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Личный кабинет")
        self.resize(820, 580)

        self.urepo = UserRepository()
        self.txrepo = TransactionRepository(self.urepo.conn)
        self.crepo = CustomerRepository(self.urepo.conn)

        cu = current_user()
        self.user = self.urepo.get_by_id(cu.id) if cu else None
        self.profile = self.urepo.get_profile(cu.id) if cu else None

        # центральный виджет
        central = QWidget(); self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # тулбар
        tb = QToolBar("Действия", self); tb.setMovable(False); self.addToolBar(tb)
        act_logout = tb.addAction("Выйти")
        act_logout.triggered.connect(self._logout)

        # заголовок
        title = QLabel(f"Профиль: {self.user.login if self.user else ''}")
        title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        title.setStyleSheet("font-weight:600; font-size:16px;")
        layout.addWidget(title)

        # форма профиля
        self.full_name = QLineEdit(self.profile.full_name)
        self.address = QLineEdit(self.profile.address)
        self.marital = QComboBox(); self.marital.addItems(["","single","married","divorced","widowed"])
        self.marital.setCurrentText(self.profile.marital_status)
        self.phone = QLineEdit(self.profile.phone)
        self.email = QLineEdit(self.profile.email)
        self.birth = QLineEdit(self.profile.birthdate)
        self.btn_save = QPushButton("Сохранить профиль")

        form = QFormLayout()
        form.addRow("ФИО:", self.full_name)
        form.addRow("Адрес:", self.address)
        form.addRow("Семейное положение:", self.marital)
        form.addRow("Телефон:", self.phone)
        form.addRow("Email:", self.email)
        form.addRow("Дата рождения:", self.birth)
        form.addRow(self.btn_save)
        layout.addLayout(form)

        # таблица операций
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Дата", "Сумма", "Валюта", "Описание"])
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(QLabel("Ваши операции:"))
        layout.addWidget(self.table)

        self.setStatusBar(QStatusBar(self))

        # события
        self.btn_save.clicked.connect(self.save_profile)

        # загрузка
        self.refresh_transactions()

    def save_profile(self) -> None:
        if not self.user:
            QMessageBox.warning(self, "Ошибка", "Пользователь не найден.")
            return
        p = UserProfile(
            user_id=self.user.id,
            full_name=self.full_name.text().strip(),
            address=self.address.text().strip(),
            marital_status=self.marital.currentText(),
            phone=self.phone.text().strip(),
            email=self.email.text().strip(),
            birthdate=self.birth.text().strip(),
        )
        self.urepo.save_profile(p)
        self.crepo.upsert_from_user_profile(
            user_id=p.user_id, full_name=p.full_name, phone=p.phone, email=p.email
        )
        self.statusBar().showMessage("Профиль сохранён", 2000)

    def refresh_transactions(self) -> None:
        cu = current_user()
        rows = self.txrepo.list_for_user(cu.id) if cu else []
        self.table.setRowCount(len(rows))
        for i, t in enumerate(rows):
            self.table.setItem(i, 0, QTableWidgetItem(t.posted_at))
            self.table.setItem(i, 1, QTableWidgetItem(f"{t.amount:.2f}"))
            self.table.setItem(i, 2, QTableWidgetItem(t.currency))
            self.table.setItem(i, 3, QTableWidgetItem(t.description or ""))

    def _logout(self) -> None:
        clear_current_user()
        self.logged_out.emit()
        self.close()
