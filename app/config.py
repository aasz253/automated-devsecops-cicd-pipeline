"""Environment-based configuration.

Security principle: configuration (including secrets) comes from the
environment, never from source code. In production/staging, APP_SECRET_KEY
must be set explicitly; the insecure development default is refused outside
APP_ENV=development.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    app_name: str = "devsecops-demo"
    app_version: str = "1.0.0"
    environment: str = "development"
    host: str = "0.0.0.0"
    port: int = 8000
    database_path: str = "data/app.db"
    secret_key: str = "dev-only-change-me"
    password_hash_iterations: int = 600_000  # OWASP-recommended PBKDF2 count
    session_ttl_seconds: int = 3600

    def validate(self) -> None:
        if self.environment not in {"development", "staging", "production"}:
            raise ValueError(f"Unsupported APP_ENV: {self.environment!r}")
        if self.environment != "development" and self.secret_key == "dev-only-change-me":
            raise ValueError(
                "APP_SECRET_KEY must be set via environment when APP_ENV is not development"
            )
        if self.password_hash_iterations < 100_000:
            raise ValueError("password_hash_iterations is dangerously low")


def load_settings() -> Settings:
    settings = Settings(
        app_name=os.getenv("APP_NAME", Settings.app_name),
        app_version=os.getenv("APP_VERSION", Settings.app_version),
        environment=os.getenv("APP_ENV", Settings.environment).lower(),
        host=os.getenv("APP_HOST", Settings.host),
        port=int(os.getenv("APP_PORT", str(Settings.port))),
        database_path=os.getenv("DATABASE_PATH", Settings.database_path),
        secret_key=os.getenv("APP_SECRET_KEY", Settings.secret_key),
        session_ttl_seconds=int(
            os.getenv("SESSION_TTL_SECONDS", str(Settings.session_ttl_seconds))
        ),
    )
    settings.validate()
    return settings
