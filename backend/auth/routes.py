import os

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse
from .schemas import (
    CreateUserRequest,
    LoginRequest,
    LoginResponse,
    MessageResponse,
    UpdateUserRequest,
    UserResponse,
)
from .security import (
    AUTH_COOKIE_NAME,
    create_access_token,
    get_bearer_or_cookie_token,
    get_current_user,
    hash_password,
    is_login_rate_limited,
    normalize_role,
    record_failed_login,
    require_role,
    revoke_token,
    role_storage_value,
    validate_password_strength,
    verify_password,
    initialize_auth_database,
    get_db_connection,
    get_user_by_email,
    get_user_by_id,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication & RBAC"])


def serialize_user(user: dict) -> dict:
    return {
        "id": user["id"],
        "name": user["full_name"],
        "email": user["email"],
        "role": normalize_role(user["role"]),
        "is_active": bool(user["is_active"]),
    }


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, request: Request):
    initialize_auth_database()
    if is_login_rate_limited(payload.email):
        raise HTTPException(status_code=429, detail="Too many login attempts. Try again later.")
    user = get_user_by_email(payload.email)
    if not user or not bool(user["is_active"]) or not verify_password(payload.password, user["password_hash"]):
        record_failed_login(payload.email)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    if len(user["password_hash"]) == 64:
        connection = get_db_connection()
        try:
            connection.execute(
                "UPDATE users SET password_hash = ? WHERE id = ?",
                (hash_password(payload.password), user["id"]),
            )
            connection.commit()
        finally:
            connection.close()

    token = create_access_token(user)
    response = JSONResponse(content={"user": serialize_user(user)})
    response.set_cookie(
        key=AUTH_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=os.getenv("ENVIRONMENT", "development").lower() == "production",
        samesite=os.getenv("COOKIE_SAMESITE", "lax"),
        max_age=int(os.getenv("JWT_EXPIRATION_MINUTES", "480")) * 60,
        path="/",
    )
    return response


@router.post("/logout", response_model=MessageResponse)
async def logout(
    request: Request,
    auth_token: str | None = Cookie(default=None, alias=AUTH_COOKIE_NAME),
):
    token = get_bearer_or_cookie_token(request, auth_token)
    if token:
        revoke_token(token)
    response = JSONResponse(content={"message": "Logged out successfully"})
    response.delete_cookie(AUTH_COOKIE_NAME, path="/")
    return response


@router.get("/me", response_model=UserResponse)
async def me(user: dict = Depends(get_current_user)):
    return serialize_user(user)


@router.post("/users", response_model=UserResponse, status_code=201)
async def create_user(payload: CreateUserRequest, admin: dict = Depends(require_role("Administrator", "Admin"))):
    if not validate_password_strength(payload.password):
        raise HTTPException(
            status_code=422,
            detail="Password must contain 12 characters, uppercase, lowercase, number, and symbol",
        )

    initialize_auth_database()
    if get_user_by_email(payload.email):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    connection = get_db_connection()
    try:
        user_code = f"USR-{payload.email[:3].upper()}-{int(__import__('time').time())}"
        cursor = connection.execute(
            """
            INSERT INTO users (user_code, full_name, email, password_hash, role, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, 1, datetime('now'))
            """,
            (
                user_code,
                payload.full_name.strip(),
                payload.email,
                hash_password(payload.password),
                role_storage_value(payload.role),
            ),
        )
        connection.commit()
        user_id = cursor.lastrowid
    finally:
        connection.close()
    return serialize_user(get_user_by_id(user_id))


@router.patch("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    payload: UpdateUserRequest,
    admin: dict = Depends(require_role("Administrator", "Admin")),
):
    initialize_auth_database()
    user = get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    updates = []
    values = []
    if payload.full_name is not None:
        updates.append("full_name = ?")
        values.append(payload.full_name.strip())
    if payload.role is not None:
        updates.append("role = ?")
        values.append(role_storage_value(payload.role))
    if payload.is_active is not None:
        updates.append("is_active = ?")
        values.append(1 if payload.is_active else 0)
    if updates:
        connection = get_db_connection()
        try:
            connection.execute(f"UPDATE users SET {', '.join(updates)} WHERE id = ?", (*values, user_id))
            connection.commit()
        finally:
            connection.close()
    return serialize_user(get_user_by_id(user_id))
