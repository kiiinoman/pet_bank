from __future__ import annotations
import sys
from PyQt6.QtWidgets import QApplication, QDialog

from app.ui.theme import apply_theme, load_theme
from app.ui.login_dialog import LoginDialog
from app.ui.main_window import MainWindow
from app.ui.user_dashboard import UserDashboard

from app.models.database import get_connection
from app.models.transaction import TransactionRepository
from app.utils.generate_transactions import generate_demo_transactions_for_all
from app.security.session import current_user, clear_current_user
from app.core.types import Role


def run_session(app: QApplication) -> bool:
    login = LoginDialog()
    if login.exec() != QDialog.DialogCode.Accepted:
        return False

    cu = current_user()
    if not cu:
        return False

    if cu.role == Role.client:
        win = UserDashboard()
    else:
        win = MainWindow()

    def on_logout():
        clear_current_user()
        win.close()

    if hasattr(win, "logged_out"):
        win.logged_out.connect(on_logout)  # type: ignore[attr-defined]

    win.show()
    app.exec()
    return current_user() is None


def main() -> None:
    app = QApplication(sys.argv)

    theme = load_theme()
    apply_theme(app, theme)

    # Проверим наличие транзакций
    try:
        conn = get_connection()
        trepo = TransactionRepository(conn)
        if len(trepo.list_all()) == 0:
            print("🧩 Создаю демонстрационные транзакции...")
            generate_demo_transactions_for_all()
    except Exception as e:
        print(f"⚠️ Ошибка при генерации транзакций: {e}")

    while True:
        restart = run_session(app)
        if not restart:
            break


if __name__ == "__main__":
    main()
