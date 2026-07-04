from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_base_url: str = os.getenv("OPENAI_BASE_URL", "")
    jwt_secret: str = os.getenv("JWT_SECRET", "change_me")
    jwt_algorithm: str = "HS256"
    access_minutes: int = int(os.getenv("ACCESS_MINUTES", str(60 * 24 * 7)))

    # ------------------------------------------------------------------ #
    # Database — set DB_TYPE=sqlite (default) or DB_TYPE=mssql            #
    # ------------------------------------------------------------------ #
    db_type: str = os.getenv("DB_TYPE", "sqlite").lower()

    # SQLite options
    sqlite_path: str = os.getenv("SQLITE_PATH", "./duolingo.db")

    # MSSQL options (only used when DB_TYPE=mssql)
    sql_server: str = os.getenv("SQL_SERVER", r"localhost\SQLEXPRESS")
    sql_database: str = os.getenv("SQL_DATABASE", "DuolingoClone2")
    sql_driver: str = os.getenv("SQL_DRIVER", "ODBC Driver 17 for SQL Server")
    sql_trusted: str = os.getenv("SQL_TRUSTED", "yes")

    cors_origins: tuple[str, ...] = tuple(
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")
        if origin.strip()
    )

    @property
    def database_url(self) -> str:
        if self.db_type == "mssql":
            driver = self.sql_driver.replace(" ", "+")
            trusted = "yes" if self.sql_trusted.lower() in {"1", "true", "yes"} else "no"
            return (
                f"mssql+pyodbc://@{self.sql_server}/{self.sql_database}"
                f"?driver={driver}"
                f"&trusted_connection={trusted}"
                "&TrustServerCertificate=yes"
                "&Encrypt=no"
            )
        # Default: SQLite
        return f"sqlite:///{self.sqlite_path}"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
