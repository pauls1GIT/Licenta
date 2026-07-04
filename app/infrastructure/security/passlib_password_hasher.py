from __future__ import annotations

from passlib.context import CryptContext


class PasslibPasswordHasher:
    _pbkdf2 = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
    _bcrypt = CryptContext(schemes=["bcrypt"], deprecated="auto")
    _max_bcrypt_bytes = 72

    def _truncate_bcrypt(self, password: str) -> str:
        raw = password.encode("utf-8")[: self._max_bcrypt_bytes]
        return raw.decode("utf-8", errors="ignore")

    def hash(self, password: str) -> str:
        return self._pbkdf2.hash(password)

    def verify(self, password: str, hashed: str) -> bool:
        if hashed.startswith("$2"):
            return self._bcrypt.verify(self._truncate_bcrypt(password), hashed)
        return self._pbkdf2.verify(password, hashed)
