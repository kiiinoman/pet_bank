from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLineEdit,
    QTableView,
    QMessageBox,
    QToolBar,
    QStatusBar,
    QMenuBar,
    QMenu,
)
from PyQt6.QtGui import QAction

from app.views.customer_table_model import CustomerTableModel
from app.controllers.customer_controller import CustomerController
from app.ui.customer_form import CustomerFormDialog
from app.ui.customer_details_dialog import CustomerDetailsDialog
from app.ui.users_admin_window import UsersAdminWindow

from app.ui.theme import apply_theme, save_theme, load_theme
from app.security.session import current_user, clear_current_user
from app.core.types import Role


class MainWindow(QMainWindow):
    """Панель сотрудников банка (admin/manager/viewer)."""

    logged_out = pyqtSignal()  # сигнал для main.py (logout → перезапуск логина)

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Система учета клиентов банка")
        self.resize(1120, 640)

        self.ctrl = CustomerController()

        # ---------- Центральная часть ----------
        central = QWidget()
        self.setCentralWidget(central)
        vbox = QVBoxLayout(central)

        # Верхняя панель действий
        top = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск (ФИО, телефон, email, ИНН, счёт)…")
        self.btn_search = QPushButton("Найти")
        self.btn_add = QPushButton("Добавить")
        self.btn_edit = QPushButton("Редактировать")
        self.btn_delete = QPushButton("Удалить")
        self.btn_refresh = QPushButton("Обновить")

        top.addWidget(self.search, 1)
        top.addWidget(self.btn_search)
        top.addStretch()
        top.addWidget(self.btn_add)
        top.addWidget(self.btn_edit)
        top.addWidget(self.btn_delete)
        top.addWidget(self.btn_refresh)
        vbox.addLayout(top)

        # Таблица клиентов
        self.table = QTableView()
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableView.EditTrigger.NoEditTriggers)
        self.table.setSortingEnabled(True)
        vbox.addWidget(self.table)

        # Модель данных
        self.base_model = CustomerTableModel(self.ctrl.list_customers())
        self.table.setModel(self.base_model)

        # Меню/тулбар/статус-бар
        self._build_menubar()
        self._build_toolbar()
        self.setStatusBar(QStatusBar(self))
        self.statusBar().showMessage("Готово")

        # Права по ролям
        cu = current_user()
        can_write = cu and cu.role in (Role.admin, Role.manager)
        self.btn_add.setEnabled(bool(can_write))
        self.btn_edit.setEnabled(bool(can_write))
        self.btn_delete.setEnabled(bool(can_write))
        if not (cu and cu.role == Role.admin):
            self.action_users.setEnabled(False)

        # Сигналы
        self.btn_search.clicked.connect(self.on_search)
        self.search.returnPressed.connect(self.on_search)
        self.btn_add.clicked.connect(self.on_add)
        self.btn_edit.clicked.connect(self.on_edit)
        self.btn_delete.clicked.connect(self.on_delete)
        self.btn_refresh.clicked.connect(self.refresh)
        self.table.doubleClicked.connect(self.on_row_double_clicked)

        # Загрузка данных
        self.refresh()

    # ---------- Построение меню ----------
    def _build_menubar(self) -> None:
        menubar = QMenuBar(self)
        self.setMenuBar(menubar)

        # Файл
        menu_file = QMenu("&Файл", self)
        self.action_logout = QAction("Выйти из профиля", self)
        self.action_exit = QAction("Выход", self)
        menu_file.addAction(self.action_logout)
        menu_file.addSeparator()
        menu_file.addAction(self.action_exit)

        # Вид
        menu_view = QMenu("&Вид", self)
        self.action_refresh = QAction("Обновить", self)

        # Подменю "Тема"
        menu_theme = QMenu("Тема", self)
        self.act_theme_dark = QAction("Тёмная", self)
        self.act_theme_light = QAction("Светлая", self)
        self.act_theme_dark.setCheckable(True)
        self.act_theme_light.setCheckable(True)
        # отметить текущую тему
        current = load_theme()
        if current == "light":
            self.act_theme_light.setChecked(True)
        else:
            self.act_theme_dark.setChecked(True)
        menu_theme.addAction(self.act_theme_dark)
        menu_theme.addAction(self.act_theme_light)
        menu_view.addMenu(menu_theme)

        # Администрирование
        menu_admin = QMenu("&Администрирование", self)
        self.action_users = QAction("Пользователи…", self)

        menubar.addMenu(menu_file)
        menubar.addMenu(menu_view)
        menubar.addMenu(menu_admin)

        # Привязки
        self.action_logout.triggered.connect(self._logout)
        self.action_exit.triggered.connect(self.close)
        self.action_refresh.triggered.connect(self.refresh)
        self.action_users.triggered.connect(self._open_users)
        self.act_theme_dark.triggered.connect(lambda: self._switch_theme("dark"))
        self.act_theme_light.triggered.connect(lambda: self._switch_theme("light"))

    # ---------- Тулбар ----------
    def _build_toolbar(self) -> None:
        tb = QToolBar("Главная", self)
        tb.setMovable(False)
        self.addToolBar(tb)

        tb.addAction(self.action_refresh)
        tb.addSeparator()

        act_add = QAction("Добавить", self)
        act_add.triggered.connect(self.on_add)
        act_edit = QAction("Редактировать", self)
        act_edit.triggered.connect(self.on_edit)
        act_del = QAction("Удалить", self)
        act_del.triggered.connect(self.on_delete)
        tb.addAction(act_add)
        tb.addAction(act_edit)
        tb.addAction(act_del)
        tb.addSeparator()

        tb.addAction(self.action_users)
        tb.addSeparator()
        tb.addAction(self.action_logout)

    # ---------- Действия ----------
    def refresh(self) -> None:
        self.base_model.set_items(self.ctrl.list_customers())
        self.statusBar().showMessage("Список обновлён", 2000)

    def on_search(self) -> None:
        text = self.search.text().strip()
        self.base_model.set_items(self.ctrl.list_customers(text))
        self.statusBar().showMessage(f"Найдено: {self.base_model.rowCount()}", 2000)

    def _selected_customer(self):
        idx = self.table.currentIndex()
        if not idx.isValid():
            return None
        return self.base_model.customer_at(idx.row())

    def on_add(self) -> None:
        dlg = CustomerFormDialog(self)
        if dlg.exec():
            self.refresh()

    def on_edit(self) -> None:
        c = self._selected_customer()
        if not c:
            QMessageBox.information(self, "Редактирование", "Выберите клиента.")
            return
        dlg = CustomerFormDialog(self, customer=c)
        if dlg.exec():
            self.refresh()

    def on_delete(self) -> None:
        c = self._selected_customer()
        if not c:
            QMessageBox.information(self, "Удаление", "Выберите клиента.")
            return
        ok = QMessageBox.question(
            self,
            "Подтверждение",
            f"Удалить «{c.full_name}»?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if ok == QMessageBox.StandardButton.Yes:
            self.ctrl.delete_customer(c.id)
            self.refresh()

    def on_row_double_clicked(self, index) -> None:
        cu = current_user()
        if not (cu and cu.role in (Role.admin, Role.manager)):
            return
        c = self.base_model.customer_at(index.row())
        if not c or not c.id:
            return
        dlg = CustomerDetailsDialog(self, customer_id=c.id)
        dlg.exec()

    def _open_users(self) -> None:
        dlg = UsersAdminWindow(self)
        dlg.exec()

    def _logout(self) -> None:
        clear_current_user()
        self.logged_out.emit()

    # ---------- Тема ----------
    def _switch_theme(self, theme_name: str) -> None:
        app = QApplication.instance()
        if app is None:
            return
        apply_theme(app, theme_name)
        save_theme(theme_name)
        # выставим чекбоксы корректно
        self.act_theme_dark.setChecked(theme_name == "dark")
        self.act_theme_light.setChecked(theme_name == "light")
        self.statusBar().showMessage(f"Тема изменена: {theme_name}", 2000)
