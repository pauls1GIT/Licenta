from __future__ import annotations

from app.domain.domain_errors import AuthenticationError, ConflictError
from app.application.interfaces.security_interfaces import PasswordHasher, TokenService
from app.application.interfaces.unit_of_work_interface import UnitOfWork
from app.application.contracts.authentication_contracts import TokenOutput


class AuthenticationUseCases:
    """Application interactors for registration and login."""

    def __init__(self, uow: UnitOfWork, passwords: PasswordHasher, tokens: TokenService) -> None:
        self.uow = uow
        self.passwords = passwords
        self.tokens = tokens

    def register(self, username: str, password: str) -> TokenOutput:
        with self.uow:
            if self.uow.users.get_by_username(username):
                raise ConflictError("Username taken")
            user = self.uow.users.create(username=username, password_hash=self.passwords.hash(password))
            self.uow.commit()
            return TokenOutput(access_token=self.tokens.create_access_token(user.id))

    def login(self, username: str, password: str) -> TokenOutput:
        with self.uow:
            user = self.uow.users.get_by_username(username)
            if not user or not self.passwords.verify(password, user.password_hash):
                raise AuthenticationError("Invalid credentials")
            return TokenOutput(access_token=self.tokens.create_access_token(user.id))
