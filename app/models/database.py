from __future__ import annotations
import sqlite3
from pathlib import Path

# --- Пути ---
APP_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = APP_DIR.parent / "data"
DB_PATH = DATA_DIR / "bank_crm.sqlite3"
SCHEMA_PATH = DATA_DIR / "schema.sql"


def get_connection() -> sqlite3.Connection:
    """
    Возвращает соединение с SQLite, включает полезные PRAGMA и гарантирует,
    что схема БД создана/мигрирована до актуальной версии.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    initialize(conn)
    return conn


# --- Вспомогательные проверки ---
def _has_column(conn: sqlite3.Connection, table: str, col: str) -> bool:
    cur = conn.execute(f"PRAGMA table_info({table});")
    return any(r["name"] == col for r in cur.fetchall())


def _has_index(conn: sqlite3.Connection, name: str) -> bool:
    cur = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='index' AND name=?;",
        (name,),
    )
    return cur.fetchone() is not None


# --- Инициализация / миграции ---
def initialize(conn: sqlite3.Connection) -> None:
    """
    Идемпотентно создаёт базовые таблицы и выполняет миграции до актуальной схемы.
    Вызывается при каждом подключении.
    """
    # 1) Базовые таблицы
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            login TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin','manager','viewer','client')),
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            phone TEXT,
            email TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER,
            posted_at TEXT NOT NULL,
            amount REAL NOT NULL,
            currency TEXT NOT NULL DEFAULT 'RUB',
            description TEXT,
            FOREIGN KEY(customer_id) REFERENCES customers(id) ON DELETE SET NULL
        );
        """
    )
    conn.commit()

    # 2) Миграция users: расширяем CHECK для 'client'
    sql_users = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='users';"
    ).fetchone()
    if sql_users and "client" not in (sql_users["sql"] or ""):
        conn.execute("PRAGMA foreign_keys=OFF;")
        conn.executescript(
            """
            CREATE TABLE users_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                login TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('admin','manager','viewer','client')),
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );
            INSERT INTO users_new (id, login, password_hash, role, is_active, created_at)
                SELECT id, login, password_hash, role, is_active, created_at FROM users;
            DROP TABLE users;
            ALTER TABLE users_new RENAME TO users;
            """
        )
        conn.execute("PRAGMA foreign_keys=ON;")
        conn.commit()

    # 3) Расширение customers: поля учёта
    for col, ddl in [
        ("tin",            "ALTER TABLE customers ADD COLUMN tin TEXT;"),
        ("kind",           "ALTER TABLE customers ADD COLUMN kind TEXT NOT NULL DEFAULT 'person';"),
        ("account_number", "ALTER TABLE customers ADD COLUMN account_number TEXT;"),
        ("balance",        "ALTER TABLE customers ADD COLUMN balance REAL NOT NULL DEFAULT 0;"),
        ("currency",       "ALTER TABLE customers ADD COLUMN currency TEXT NOT NULL DEFAULT 'RUB';"),
        ("created_at",     "ALTER TABLE customers ADD COLUMN created_at TEXT NOT NULL DEFAULT (datetime('now'));"),
    ]:
        if not _has_column(conn, "customers", col):
            conn.execute(ddl)
    conn.commit()

    # 4) Добавляем связь клиента с пользователем (user_id)
    if not _has_column(conn, "customers", "user_id"):
        conn.execute(
            "ALTER TABLE customers ADD COLUMN user_id INTEGER REFERENCES users(id) ON DELETE SET NULL;"
        )
    if not _has_index(conn, "ux_customers_user"):
        conn.execute("CREATE UNIQUE INDEX ux_customers_user ON customers(user_id);")
    conn.commit()

    # 5) Индексы по customers и transactions
    if not _has_index(conn, "idx_customers_name"):
        conn.execute("CREATE INDEX idx_customers_name ON customers(full_name);")
    if _has_column(conn, "customers", "tin") and not _has_index(conn, "idx_customers_tin"):
        conn.execute("CREATE INDEX idx_customers_tin ON customers(tin);")
    if _has_column(conn, "customers", "account_number") and not _has_index(conn, "ux_customers_account"):
        conn.execute("CREATE UNIQUE INDEX ux_customers_account ON customers(account_number);")
    if not _has_index(conn, "idx_tx_customer"):
        conn.execute("CREATE INDEX idx_tx_customer ON transactions(customer_id);")
    conn.commit()

    # 6) Связь транзакций с пользователем (для личного кабинета)
    if not _has_column(conn, "transactions", "user_id"):
        conn.execute(
            "ALTER TABLE transactions ADD COLUMN user_id INTEGER REFERENCES users(id) ON DELETE CASCADE;"
        )
    if not _has_index(conn, "idx_tx_user"):
        conn.execute("CREATE INDEX idx_tx_user ON transactions(user_id);")
    conn.commit()

    # 7) Профили пользователей (личные данные)
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS user_profiles (
            user_id INTEGER PRIMARY KEY,
            full_name TEXT,
            address TEXT,
            marital_status TEXT,
            phone TEXT,
            email TEXT,
            birthdate TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        """
    )
    conn.commit()

    # 8) Если есть внешний schema.sql — выполним его (идемпотентно)
    if SCHEMA_PATH.exists():
        try:
            with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
                sql = f.read().strip()
            if sql:
                conn.executescript(sql)
                conn.commit()
        except sqlite3.OperationalError:
            # Игнорируем конфликты CREATE/INDEX
            pass
