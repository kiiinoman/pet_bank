from __future__ import annotations
from typing import List
from app.models.user import UserRepository, User, UserProfile
from app.models.customer import CustomerRepository
from app.models.transaction import TransactionRepository
from app.core.types import Role
from app.security.auth import hash_password
from app.utils.generate_transactions import generate_demo_transactions_for_user


class UserAdminController:
    """
    Контроллер для управления пользователями (админский интерфейс).
    """

    def __init__(self) -> None:
        self.repo = UserRepository()
        self.crepo = CustomerRepository(self.repo.conn)
        self.trepo = TransactionRepository(self.repo.conn)

    def list_users(self) -> List[User]:
        return self.repo.list_users()

    def create_user(self, login: str, password: str, role: Role) -> int:
        """
        Создаёт пользователя. Если роль client — создаёт также клиента и стартовые транзакции.
        """
        ph = hash_password(password)
        uid = self.repo.create_user(login, ph, role=role, is_active=True)

        if role == Role.client:
            # создаём запись клиента
            cid = self.crepo.upsert_from_user_profile(
                user_id=uid,
                full_name=login,
                phone="",
                email=f"{login}@example.com"
            )
            # создаём стартовые транзакции
            generate_demo_transactions_for_user(customer_id=cid, user_id=uid, count=8)

        return uid

    def set_role(self, user_id: int, role: Role) -> None:
        self.repo.update_user(user_id, role=role)

    def set_active(self, user_id: int, is_active: bool) -> None:
        self.repo.update_user(user_id, is_active=is_active)

    def reset_password(self, user_id: int, password: str) -> None:
        ph = hash_password(password)
        self.repo.update_password(user_id, ph)

    def get_profile(self, user_id: int) -> UserProfile:
        return self.repo.get_profile(user_id)

    def save_profile(self, p: UserProfile) -> None:
        self.repo.save_profile(p)

    def delete_user(self, user_id: int) -> None:
        self.repo.delete_user(user_id)
