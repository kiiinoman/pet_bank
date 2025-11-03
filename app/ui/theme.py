# app/ui/theme.py
from __future__ import annotations
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QPalette, QColor
from pathlib import Path
import json

CONFIG_PATH = Path(__file__).resolve().parents[2] / "data" / "config.json"


def apply_theme(app: QApplication, theme_name: str = "dark") -> None:
    """Применяет выбранную тему (dark / light)."""
    app.setStyle("Fusion")

    pal = QPalette()

    if theme_name == "light":
        pal.setColor(QPalette.ColorRole.Window, QColor(240, 240, 240))
        pal.setColor(QPalette.ColorRole.WindowText, QColor(0, 0, 0))
        pal.setColor(QPalette.ColorRole.Base, QColor(255, 255, 255))
        pal.setColor(QPalette.ColorRole.AlternateBase, QColor(245, 245, 245))
        pal.setColor(QPalette.ColorRole.Text, QColor(0, 0, 0))
        pal.setColor(QPalette.ColorRole.Button, QColor(230, 230, 230))
        pal.setColor(QPalette.ColorRole.ButtonText, QColor(0, 0, 0))
        pal.setColor(QPalette.ColorRole.Highlight, QColor(51, 153, 255))
        pal.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
    else:
        pal.setColor(QPalette.ColorRole.Window, QColor(37, 37, 38))
        pal.setColor(QPalette.ColorRole.WindowText, QColor(220, 220, 220))
        pal.setColor(QPalette.ColorRole.Base, QColor(30, 30, 30))
        pal.setColor(QPalette.ColorRole.AlternateBase, QColor(45, 45, 48))
        pal.setColor(QPalette.ColorRole.Text, QColor(230, 230, 230))
        pal.setColor(QPalette.ColorRole.Button, QColor(45, 45, 48))
        pal.setColor(QPalette.ColorRole.ButtonText, QColor(230, 230, 230))
        pal.setColor(QPalette.ColorRole.Highlight, QColor(76, 163, 224))
        pal.setColor(QPalette.ColorRole.HighlightedText, QColor(0, 0, 0))

    app.setPalette(pal)

    app.setStyleSheet("""
        QMainWindow, QDialog { font-size: 14px; }
        QPushButton { padding: 6px 12px; border-radius: 6px; }
        QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit {
            padding: 6px; border-radius: 6px;
        }
        QTableView { gridline-color: #555; selection-background-color: #E06C75; }
        QToolBar { spacing: 6px; }
    """)


def save_theme(theme_name: str) -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump({"theme": theme_name}, f, ensure_ascii=False, indent=2)


def load_theme() -> str:
    if CONFIG_PATH.exists():
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            return data.get("theme", "dark")
        except Exception:
            return "dark"
    return "dark"
