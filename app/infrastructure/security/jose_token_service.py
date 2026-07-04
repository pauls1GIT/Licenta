from __future__ import annotations

from datetime import datetime, timedelta

from jose import JWTError, jwt

from app.domain.domain_errors import AuthenticationError
from app.infrastructure.app_settings import Settings


class JoseTokenService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def create_access_token(self, user_id: int) -> str:
        now = datetime.utcnow()
        payload = {
            "sub": str(user_id),
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=self.settings.access_minutes)).timestamp()),
        }
        return jwt.encode(payload, self.settings.jwt_secret, algorithm=self.settings.jwt_algorithm)

    def decode_user_id(self, token: str) -> int:
        try:
            data = jwt.decode(token, self.settings.jwt_secret, algorithms=[self.settings.jwt_algorithm])
            sub = data.get("sub")
            if not sub:
                raise AuthenticationError("Invalid token")
            return int(sub)
        except (JWTError, ValueError) as exc:
            raise AuthenticationError("Invalid token") from exc
