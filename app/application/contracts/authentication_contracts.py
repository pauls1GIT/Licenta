from __future__ import annotations

from dataclasses import dataclass

@dataclass(frozen=True)
class RegisterUserInput:
    username: str
    password: str

@dataclass(frozen=True)
class LoginUserInput:
    username: str
    password: str

@dataclass(frozen=True)
class TokenOutput:
    access_token: str
    token_type: str = "bearer"
