from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, List
import sqlite3
from .database import get_connection
from app.core.types import Role

@dataclass
class User:
    id: Optional[int]
    login: str
    password_hash: str
    role: Role
    is_active: bool = True
    created_at: Optional[str] = None

@dataclass
class UserProfile:
    user_id: int
    full_name: str = ""
    address: str = ""
    marital_status: str = ""
    phone: str = ""
    email: str = ""
    birthdate: str = ""  # yyyy-mm-dd

class UserRepository:
    def __init__(self, conn: sqlite3.Connection | None = None) -> None:
        self.conn = conn or get_connection()

    # --- users ---
    def list_users(self) -> List[User]:
        cur = self.conn.execute("SELECT * FROM users ORDER BY id DESC")
        return [self._row_to_user(r) for r in cur.fetchall()]

    def get_by_login(self, login: str) -> Optional[User]:
        cur = self.conn.execute("SELECT * FROM users WHERE login=?", (login,))
        r = cur.fetchone()
        return self._row_to_user(r) if r else None

    def get_by_id(self, uid: int) -> Optional[User]:
        cur = self.conn.execute("SELECT * FROM users WHERE id=?", (uid,))
        r = cur.fetchone()
        return self._row_to_user(r) if r else None

    def is_login_taken(self, login: str) -> bool:
        cur = self.conn.execute("SELECT 1 FROM users WHERE login=?", (login,))
        return cur.fetchone() is not None

    def count_users(self) -> int:
        return int(self.conn.execute("SELECT COUNT(*) c FROM users").fetchone()["c"])

    def create_user(self, login: str, password_hash: str, role: Role, *, full_name: str = "", is_active: bool = True) -> int:
        cur = self.conn.cursor()
        cur.execute(
            "INSERT INTO users (login, password_hash, role, is_active) VALUES (?, ?, ?, ?)",
            (login, password_hash, role.value, 1 if is_active else 0),
        )
        self.conn.commit()
        uid = cur.lastrowid
        # создать/заполнить профиль
        self.conn.execute(
            "INSERT INTO user_profiles (user_id, full_name) VALUES (?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET full_name=excluded.full_name, updated_at=datetime('now')",
            (uid, full_name.strip()),
        )
        self.conn.commit()
        return uid

    def update_user(self, uid: int, *, role: Role | None = None, is_active: bool | None = None) -> None:
        if role is not None:
            self.conn.execute("UPDATE users SET role=? WHERE id=?", (role.value, uid))
        if is_active is not None:
            self.conn.execute("UPDATE users SET is_active=? WHERE id=?", (1 if is_active else 0, uid))
        self.conn.commit()

    def delete_user(self, user_id: int) -> None:
        """
        Удаляет пользователя.
        В БД:
          - user_profiles(user_id) — ON DELETE CASCADE
          - transactions.user_id  — ON DELETE CASCADE
          - customers.user_id     — ON DELETE SET NULL
        """
        self.conn.execute("DELETE FROM users WHERE id=?", (user_id,))
        self.conn.commit()

    def update_password(self, uid: int, password_hash: str) -> None:
        self.conn.execute("UPDATE users SET password_hash=? WHERE id=?", (password_hash, uid))
        self.conn.commit()

    def ensure_default_admin(self, login="admin", password_hash: str | None = None) -> None:
        if self.get_by_login(login):
            return
        if password_hash is None:
            from app.security.auth import hash_password
            password_hash = hash_password("admin")
        self.create_user(login, password_hash, role=Role.admin, full_name="Администратор", is_active=True)

    def _row_to_user(self, r) -> User:
        return User(
            id=r["id"],
            login=r["login"],
            password_hash=r["password_hash"],
            role=Role(r["role"]),
            is_active=bool(r["is_active"]),
            created_at=r["created_at"],
        )

    # --- profiles ---
    def get_profile(self, user_id: int) -> UserProfile:
        r = self.conn.execute("SELECT * FROM user_profiles WHERE user_id=?", (user_id,)).fetchone()
        if not r:
            self.conn.execute("INSERT INTO user_profiles (user_id) VALUES (?)", (user_id,))
            self.conn.commit()
            r = self.conn.execute("SELECT * FROM user_profiles WHERE user_id=?", (user_id,)).fetchone()
        return UserProfile(
            user_id=r["user_id"],
            full_name=r["full_name"] or "",
            address=r["address"] or "",
            marital_status=r["marital_status"] or "",
            phone=r["phone"] or "",
            email=r["email"] or "",
            birthdate=r["birthdate"] or "",
        )

    def save_profile(self, p: UserProfile) -> None:
        self.conn.execute("""
            UPDATE user_profiles
               SET full_name=?, address=?, marital_status=?, phone=?, email=?, birthdate=?,
                   updated_at=datetime('now')
             WHERE user_id=?
        """, (p.full_name, p.address, p.marital_status, p.phone, p.email, p.birthdate, p.user_id))
        self.conn.commit()
