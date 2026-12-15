import os
import secrets
import time
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Iterable

import bcrypt
import jwt
from fastapi import Cookie, HTTPException, Request, status

JWT_SECRET = os.getenv("JWT_SECRET", "change-this-development-secret")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRATION_MINUTES = int(os.getenv("JWT_EXPIRATION_MINUTES", "480"))
AUTH_COOKIE_NAME = "auth_token"

_revoked_tokens: set[str] = set()
_login_attempts: dict[str, list[float]] = {}


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        if len(password_hash) == 64:
            legacy_hash = hashlib.sha256(password.encode("utf-8")).hexdigest()
            return secrets.compare_digest(password_hash, legacy_hash)
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def validate_password_strength(password: str) -> bool:
    return (
        len(password) >= 12
        and any(character.isupper() for character in password)
        and any(character.islower() for character in password)
        and any(character.isdigit() for character in password)
        and any(not character.isalnum() for character in password)
    )


def normalize_role(role: str) -> str:
    value = str(role).replace("UserRole.", "")
    normalized = value.strip().replace("_", " ").casefold()
    if normalized in ("admin", "administrator"):
        return "Administrator"
    if normalized == "procurement manager":
        return "Procurement Manager"
    return value


def role_storage_value(role: str) -> str:
    return "Admin" if role in ("Admin", "Administrator") else "Procurement Manager"


def create_access_token(user: dict) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user["id"]),
        "email": user["email"],
        "role": normalize_role(user["role"]),
        "iat": now,
        "exp": now + timedelta(minutes=JWT_EXPIRATION_MINUTES),
        "jti": secrets.token_urlsafe(24),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def get_bearer_or_cookie_token(request: Request, auth_token: str | None = Cookie(default=None, alias=AUTH_COOKIE_NAME)):
    cookie_token = auth_token
    authorization = request.headers.get("Authorization", "")
    if authorization.startswith("Bearer "):
        return authorization.split(" ", 1)[1].strip()
    return cookie_token


async def get_current_user(
    request: Request,
    auth_token: str | None = Cookie(default=None, alias=AUTH_COOKIE_NAME),
) -> dict:
    token = get_bearer_or_cookie_token(request, auth_token)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")

    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication session")

    jti = payload.get("jti")
    if jti and jti in _revoked_tokens:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired")

    try:
        user_id = int(payload["sub"])
    except (KeyError, TypeError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication session")

    user = get_user_by_id(user_id)
    if not user or not bool(user["is_active"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account is unavailable")
    return user


def get_database_path() -> str:
    database_url = os.getenv("DATABASE_URL", "sqlite:///./database/supplier_risk.db")
    if not database_url.startswith("sqlite"):
        raise RuntimeError("This SQLite-compatible auth fallback requires a SQLite DATABASE_URL")
    path = database_url.replace("sqlite:///", "", 1)
    if not os.path.isabs(path):
        path = os.path.abspath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


def get_db_connection():
    import sqlite3
    connection = sqlite3.connect(get_database_path(), timeout=5)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_auth_database() -> None:
    connection = get_db_connection()
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_code TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.commit()
    finally:
        connection.close()


def get_user_by_email(email: str):
    connection = get_db_connection()
    try:
        row = connection.execute("SELECT * FROM users WHERE lower(email) = lower(?)", (email.strip(),)).fetchone()
        return dict(row) if row else None
    finally:
        connection.close()


def get_user_by_id(user_id: int):
    connection = get_db_connection()
    try:
        row = connection.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None
    finally:
        connection.close()


def require_role(*allowed_roles: str):
    allowed = {normalize_role(role) for role in allowed_roles}

    async def dependency(request: Request, auth_token: str | None = Cookie(default=None, alias=AUTH_COOKIE_NAME)) -> dict:
        user = await get_current_user(request, auth_token)
        if normalize_role(user["role"]) not in allowed:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return user

    return dependency


def revoke_token(token: str) -> None:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM], options={"verify_exp": False})
        if payload.get("jti"):
            _revoked_tokens.add(payload["jti"])
    except jwt.InvalidTokenError:
        return


def is_login_rate_limited(email: str) -> bool:
    key = email.strip().lower()
    now = time.monotonic()
    attempts = [timestamp for timestamp in _login_attempts.get(key, []) if now - timestamp < 300]
    _login_attempts[key] = attempts
    return len(attempts) >= 5


def record_failed_login(email: str) -> None:
    key = email.strip().lower()
    _login_attempts.setdefault(key, []).append(time.monotonic())
