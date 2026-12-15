import secrets
from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Header
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database.connection import get_db
from database.models import User, UserRole
from database.seed import hash_password
from risk_engine.scorer import RISK_CONFIG

router = APIRouter(prefix="/api/auth", tags=["Authentication & RBAC"])

# Active token -> user profile session store
ACTIVE_SESSIONS: Dict[str, Dict[str, Any]] = {}


class LoginRequest(BaseModel):
    email: str
    password: str


class RiskConfigUpdate(BaseModel):
    high_risk_threshold: int
    medium_risk_threshold: int


def get_current_user(authorization: str = Header(default="")) -> Dict[str, Any]:
    token = authorization.replace("Bearer ", "").strip()
    if not token or token not in ACTIVE_SESSIONS:
        raise HTTPException(status_code=401, detail="Not authenticated. Please log in.")
    return ACTIVE_SESSIONS[token]


def require_admin(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    if user["role"] != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Administrator privileges required.")
    return user


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.strip().lower()).first()
    if not user or user.password_hash != hash_password(payload.password):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated.")

    token = secrets.token_hex(24)
    profile = {
        "user_code": user.user_code,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role.value,
    }
    ACTIVE_SESSIONS[token] = profile
    return {"access_token": token, "token_type": "bearer", "user": profile}


@router.post("/logout")
def logout(authorization: str = Header(default="")):
    token = authorization.replace("Bearer ", "").strip()
    ACTIVE_SESSIONS.pop(token, None)
    return {"message": "Logged out successfully"}


@router.get("/me")
def whoami(user: Dict[str, Any] = Depends(get_current_user)):
    return user


@router.get("/users")
def list_users(admin: Dict[str, Any] = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.query(User).all()
    return [
        {
            "user_code": u.user_code,
            "full_name": u.full_name,
            "email": u.email,
            "role": u.role.value,
            "is_active": u.is_active,
        }
        for u in users
    ]


@router.get("/risk-config")
def get_risk_config(user: Dict[str, Any] = Depends(get_current_user)):
    return RISK_CONFIG


@router.put("/risk-config")
def update_risk_config(payload: RiskConfigUpdate, admin: Dict[str, Any] = Depends(require_admin)):
    if payload.medium_risk_threshold >= payload.high_risk_threshold:
        raise HTTPException(status_code=400, detail="Medium risk threshold must be lower than High risk threshold.")
    RISK_CONFIG["high_risk_threshold"] = payload.high_risk_threshold
    RISK_CONFIG["medium_risk_threshold"] = payload.medium_risk_threshold
    return {"message": "Risk thresholds updated successfully.", "config": RISK_CONFIG}
