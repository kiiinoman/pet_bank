from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QTabWidget, QWidget, QFormLayout, QLabel,
    QTableWidget, QTableWidgetItem, QMessageBox
)

from app.models.customer import CustomerRepository, Customer
from app.models.user import UserRepository, UserProfile
from app.models.transaction import TransactionRepository

# matplotlib — для графика
from matplotlib.figure import Figure
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas


class CustomerDetailsDialog(QDialog):
    """
    Диалог подробной информации о клиенте (для админа/менеджера):
    - Профиль пользователя (из user_profiles по customers.user_id)
    - Таблица транзакций клиента (transactions.customer_id)
    - График динамики сумм транзакций по датам
    """

    def __init__(self, parent=None, *, customer_id: int) -> None:
        super().__init__(parent)
        self.setWindowTitle("Карточка клиента")
        self.resize(900, 600)

        # Общие репозитории (одно соединение)
        self.urepo = UserRepository()
        self.crepo = CustomerRepository(self.urepo.conn)
        self.trepo = TransactionRepository(self.urepo.conn)

        self.customer: Customer | None = self.crepo.get(customer_id)
        if not self.customer:
            QMessageBox.warning(self, "Ошибка", "Клиент не найден.")
            self.reject()
            return

        # --- Tabs
        self.tabs = QTabWidget()
        self.tab_profile = QWidget()
        self.tab_tx = QWidget()
        self.tab_chart = QWidget()

        self.tabs.addTab(self.tab_profile, "Профиль")
        self.tabs.addTab(self.tab_tx, "Транзакции")
        self.tabs.addTab(self.tab_chart, "График")

        lay = QVBoxLayout(self)
        lay.addWidget(self.tabs)

        # Сборка вкладок
        self._build_profile_tab()
        self._build_tx_tab()
        self._build_chart_tab()

        # Инициализация содержимого
        self._load_profile()
        self._load_transactions()
        self._draw_chart()

    # -------------------- PROFILE -------------------- #
    def _build_profile_tab(self) -> None:
        self.profile_form = QFormLayout(self.tab_profile)

        # Метки по данным клиента (из customers)
        self.lbl_full_name = QLabel()
        self.lbl_phone = QLabel()
        self.lbl_email = QLabel()
        self.lbl_tin = QLabel()
        self.lbl_kind = QLabel()
        self.lbl_acc = QLabel()
        self.lbl_balance = QLabel()
        self.lbl_currency = QLabel()
        self.lbl_created = QLabel()

        self.profile_form.addRow("<b>ФИО/Название (customers):</b>", self.lbl_full_name)
        self.profile_form.addRow("Телефон:", self.lbl_phone)
        self.profile_form.addRow("Email:", self.lbl_email)
        self.profile_form.addRow("ИНН/ID:", self.lbl_tin)
        self.profile_form.addRow("Тип:", self.lbl_kind)
        self.profile_form.addRow("Счёт:", self.lbl_acc)
        self.profile_form.addRow("Баланс:", self.lbl_balance)
        self.profile_form.addRow("Валюта:", self.lbl_currency)
        self.profile_form.addRow("Создан:", self.lbl_created)

        # Раздел: профиль пользователя (если связан user_id)
        self.lbl_user = QLabel()
        self.lbl_p_full_name = QLabel()
        self.lbl_p_address = QLabel()
        self.lbl_p_marital = QLabel()
        self.lbl_p_phone = QLabel()
        self.lbl_p_email = QLabel()
        self.lbl_p_birth = QLabel()

        self.profile_form.addRow(QLabel("<hr>"))
        self.profile_form.addRow("<b>Пользователь (user_profiles):</b>", self.lbl_user)
        self.profile_form.addRow("ФИО:", self.lbl_p_full_name)
        self.profile_form.addRow("Адрес:", self.lbl_p_address)
        self.profile_form.addRow("Семейное положение:", self.lbl_p_marital)
        self.profile_form.addRow("Телефон:", self.lbl_p_phone)
        self.profile_form.addRow("Email:", self.lbl_p_email)
        self.profile_form.addRow("Дата рождения:", self.lbl_p_birth)

    def _load_profile(self) -> None:
        c = self.customer
        self.lbl_full_name.setText(c.full_name)
        self.lbl_phone.setText(c.phone or "—")
        self.lbl_email.setText(c.email or "—")
        self.lbl_tin.setText(c.tin or "—")
        self.lbl_kind.setText(c.kind or "—")
        self.lbl_acc.setText(c.account_number or "—")
        self.lbl_balance.setText(f"{c.balance:.2f}")
        self.lbl_currency.setText(c.currency or "—")
        self.lbl_created.setText(c.created_at or "—")

        if c.user_id:
            u = self.urepo.get_by_id(c.user_id)
            p = self.urepo.get_profile(c.user_id)
            self.lbl_user.setText(f"ID: {c.user_id}  /  Логин: {u.login if u else '—'}")
            self.lbl_p_full_name.setText(p.full_name or "—")
            self.lbl_p_address.setText(p.address or "—")
            self.lbl_p_marital.setText(p.marital_status or "—")
            self.lbl_p_phone.setText(p.phone or "—")
            self.lbl_p_email.setText(p.email or "—")
            self.lbl_p_birth.setText(p.birthdate or "—")
        else:
            self.lbl_user.setText("Нет связи с пользователем (user_id NULL).")

    # -------------------- TRANSACTIONS -------------------- #
    def _build_tx_tab(self) -> None:
        layout = QVBoxLayout(self.tab_tx)
        self.tx_table = QTableWidget(0, 5)
        self.tx_table.setHorizontalHeaderLabels(["ID", "Дата", "Сумма", "Валюта", "Описание"])
        self.tx_table.horizontalHeader().setStretchLastSection(True)
        self.tx_table.setEditTriggers(self.tx_table.EditTrigger.NoEditTriggers)
        self.tx_table.setSelectionBehavior(self.tx_table.SelectionBehavior.SelectRows)
        layout.addWidget(self.tx_table)

    def _load_transactions(self) -> None:
        txs = self.trepo.list_for_customer(self.customer.id)
        self.tx_table.setRowCount(len(txs))
        for i, t in enumerate(txs):
            self.tx_table.setItem(i, 0, QTableWidgetItem(str(t.id)))
            self.tx_table.setItem(i, 1, QTableWidgetItem(t.posted_at))
            self.tx_table.setItem(i, 2, QTableWidgetItem(f"{t.amount:.2f}"))
            self.tx_table.setItem(i, 3, QTableWidgetItem(t.currency))
            self.tx_table.setItem(i, 4, QTableWidgetItem(t.description or ""))

        # подготовим данные для графика
        self._chart_data = {}
        for t in txs:
            d = (t.posted_at or "").split(" ")[0]  # yyyy-mm-dd (если в posted_at есть время)
            if not d:
                continue
            self._chart_data.setdefault(d, 0.0)
            self._chart_data[d] += float(t.amount or 0)

    # -------------------- CHART -------------------- #
    def _build_chart_tab(self) -> None:
        v = QVBoxLayout(self.tab_chart)
        self.figure = Figure(figsize=(5, 3))
        self.canvas = FigureCanvas(self.figure)
        v.addWidget(self.canvas)

    def _draw_chart(self) -> None:
        ax = self.figure.subplots()
        ax.clear()

        # если нет данных — просто подпись
        if not getattr(self, "_chart_data", None):
            ax.set_title("Нет данных по транзакциям")
            self.canvas.draw()
            return

        # сортируем по дате и строим график суммы по дням
        dates = sorted(self._chart_data.keys())
        sums = [self._chart_data[d] for d in dates]

        ax.plot(dates, sums, marker="o")
        ax.set_xlabel("Дата")
        ax.set_ylabel("Сумма за день")
        ax.set_title("Динамика операций по датам")
        ax.grid(True, linestyle="--", linewidth=0.5, alpha=0.5)
        self.figure.autofmt_xdate()

        self.canvas.draw()
