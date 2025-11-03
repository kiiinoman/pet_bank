from __future__ import annotations
from dataclasses import dataclass
from typing import Optional

from app.core.types import Role


@dataclass
class SessionUser:
    id: int
    login: str
    role: Role


# глобальная переменная для хранения текущего пользователя
_CURRENT_USER: Optional[SessionUser] = None


def set_current_user(u: SessionUser) -> None:
    """Устанавливает текущего авторизованного пользователя."""
    global _CURRENT_USER
    _CURRENT_USER = u


def current_user() -> Optional[SessionUser]:
    """Возвращает текущего пользователя, если он вошёл в систему."""
    return _CURRENT_USER


def clear_current_user() -> None:
    """Сбрасывает текущего пользователя (используется при logout)."""
    global _CURRENT_USER
    _CURRENT_USER = None
