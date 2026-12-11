"""FastAPI demo application.

Endpoints
---------
GET  /            Homepage summary (no sensitive data)
GET  /health      Liveness/readiness-style check used by Docker/CI
POST /auth/register  Create a demo account (validated, hashed password)
POST /auth/login     Exchange credentials for a demo session token
GET  /me             Return the authenticated user (Bearer session token)

This is a *demonstration* authentication flow for a DevSecOps pipeline,
not a production identity system (no refresh rotation, MFA, reset flow,
rate limiting, or lockout — see docs/13-interview-preparation.md).
"""

from __future__ import annotations

import logging
import re
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from app import __version__
from app.config import Settings, load_settings
from app.database import (
    create_session,
    create_user,
    get_session_user,
    get_user_by_email,
    init_db,
    ping,
)
from app.security import (
    generate_session_token,
    hash_password,
    hash_token,
    verify_password,
)

logger = logging.getLogger("app")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegisterRequest(BaseModel):
    email: str = Field(..., max_length=254)
    password: str = Field(..., min_length=10, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not EMAIL_RE.match(value):
            raise ValueError("invalid email format")
        return value


class LoginRequest(BaseModel):
    email: str = Field(..., max_length=254)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        init_db(settings.database_path)
        logger.info("application started env=%s", settings.environment)
        yield

    app = FastAPI(title=settings.app_name, version=__version__, lifespan=lifespan)
    app.state.settings = settings

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = "default-src 'self'"
        if request.url.path.startswith("/auth"):
            response.headers["Cache-Control"] = "no-store"
        return response

    def current_user(
        authorization: str | None = Header(default=None),
    ) -> dict:
        if not authorization or not authorization.lower().startswith("bearer "):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="missing bearer token",
            )
        token = authorization.split(" ", 1)[1].strip()
        user = get_session_user(settings.database_path, hash_token(token))
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid token"
            )
        return {"id": user["id"], "email": user["email"]}

    @app.get("/")
    def home() -> dict:
        return {
            "service": settings.app_name,
            "version": __version__,
            "message": "Automated DevSecOps CI/CD Pipeline — demo application",
            "health": "/health",
        }

    @app.get("/health")
    def health() -> JSONResponse:
        db_ok = ping(settings.database_path)
        body = {
            "status": "ok" if db_ok else "degraded",
            "version": __version__,
            "environment": settings.environment,
            "database": "ok" if db_ok else "unavailable",
            "timestamp": int(time.time()),
        }
        return JSONResponse(
            body, status_code=status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE
        )

    @app.post("/auth/register", status_code=status.HTTP_201_CREATED)
    def register(payload: RegisterRequest) -> dict:
        password_hash = hash_password(payload.password, settings.password_hash_iterations)
        user_id = create_user(settings.database_path, payload.email, password_hash)
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="email already registered"
            )
        # Log the id only — never passwords, hashes, or tokens.
        logger.info("registered user_id=%s", user_id)
        return {"id": user_id, "email": payload.email}

    @app.post("/auth/login", response_model=AuthResponse)
    def login(payload: LoginRequest) -> AuthResponse:
        user = get_user_by_email(settings.database_path, payload.email)
        # Identical error for unknown email and wrong password prevents
        # account-enumeration via differing messages.
        if user is None or not verify_password(payload.password, user["password_hash"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="invalid email or password",
            )
        token = generate_session_token()
        create_session(
            settings.database_path, hash_token(token), user["id"], settings.session_ttl_seconds
        )
        logger.info("login user_id=%s", user["id"])
        return AuthResponse(
            access_token=token, expires_in=settings.session_ttl_seconds
        )

    @app.get("/me")
    def me(user: dict = Depends(current_user)) -> dict:
        return user

    return app


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

app = create_app()

if __name__ == "__main__":
    import uvicorn

    cfg = load_settings()
    uvicorn.run("app.main:app", host=cfg.host, port=cfg.port)
