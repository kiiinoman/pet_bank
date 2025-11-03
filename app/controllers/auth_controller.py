from __future__ import annotations
from typing import Tuple, Optional

from app.models.user import UserRepository
from app.models.customer import CustomerRepository
from app.models.transaction import TransactionRepository, Transaction
from app.security.auth import verify_password, hash_password
from app.security import session
from app.core.types import Role
from app.utils.generate_transactions import generate_demo_transactions_for_user


class AuthController:
    """
    Контроллер авторизации и регистрации пользователей.
    """

    def __init__(self) -> None:
        self.repo = UserRepository()
        self.repo.ensure_default_admin()

    def login(self, login: str, password: str) -> bool:
        u = self.repo.get_by_login(login)
        if not u or not u.is_active:
            return False
        if not verify_password(password, u.password_hash):
            return False
        session.set_current_user(session.SessionUser(id=u.id, login=u.login, role=u.role))
        return True

    def users_count(self) -> int:
        return self.repo.count_users()

    def register(
        self,
        login: str,
        password: str,
        confirm: str,
        *,
        full_name: str,
        role: Optional[Role] = None,
    ) -> Tuple[bool, str]:
        login = (login or "").strip()
        full_name = (full_name or "").strip()

        if not full_name or len(full_name) < 2:
            return False, "Укажите имя/ФИО."
        if not login or len(login) < 3:
            return False, "Логин должен быть не короче 3 символов."
        if self.repo.is_login_taken(login):
            return False, "Такой логин уже существует."
        if not password or len(password) < 6:
            return False, "Пароль должен быть не короче 6 символов."
        if password != confirm:
            return False, "Пароли не совпадают."

        if role is not None:
            use_role = role
        else:
            use_role = Role.admin if self.users_count() == 0 else Role.viewer

        ph = hash_password(password)
        uid = self.repo.create_user(login, ph, role=use_role, full_name=full_name, is_active=True)

        # Если это клиент — создаём запись и транзакции
        if use_role == Role.client:
            crepo = CustomerRepository(self.repo.conn)
            cid = crepo.upsert_from_user_profile(user_id=uid, full_name=full_name, phone="", email="")
            # генерируем стартовые транзакции
            generate_demo_transactions_for_user(customer_id=cid, user_id=uid, count=10)

        return True, "Пользователь успешно зарегистрирован."
