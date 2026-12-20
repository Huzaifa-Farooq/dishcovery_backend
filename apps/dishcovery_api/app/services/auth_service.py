from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.core.exceptions import UserAlreadyExistsException
from app.core.security import hash_password, verify_password
from dishcovery_core.models.user import User, UserRole
from app.repositories.user import UserRepository


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.repository = UserRepository(self.db)

    def register_user(self, name: str, email: str, password: str, role: UserRole = UserRole.USER) -> User:
        if self.repository.get_user_by_email(email):
            raise UserAlreadyExistsException(email)

        user = self.repository.create_user(
            name=name,
            email=email,
            hashed_password=hash_password(password),
            role=role,
        )
        return user

    def delete_user(self, user_id: int) -> bool:
        return self.repository.delete_user(user_id)

    def authenticate_user(self, email: str, password: str) -> User | None:
        user = self.repository.get_user_by_email(email)
        # Patient accounts made by a caretaker have no password; they sign in with a join code.
        if user and user.hashed_password and verify_password(password, user.hashed_password):
            return user
        return None

    def get_user(self, user_id: int) -> User | None:
        return self.repository.get_user_by_id(user_id)


