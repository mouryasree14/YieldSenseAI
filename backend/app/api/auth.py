from fastapi import APIRouter, Depends, HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    revoke_token,
    security_agent,
    verify_password,
)
from app.database.orm_models import User
from app.database.session import get_db
from app.schemas.domain import (
    LoginRequest,
    PasswordUpdateRequest,
    RegisterRequest,
    TokenResponse,
    UserPreferencesUpdateRequest,
)

router = APIRouter(prefix="/api/v1", tags=["Authentication & Settings"])


@router.post("/register", response_model=TokenResponse)
def register_user(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="Email is already registered")

    role = "Farmer"
    user = User(email=payload.email, password_hash=hash_password(payload.password), role=role)
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": str(user.id), "email": user.email, "role": role})
    return TokenResponse(access_token=token, role=role)


@router.post("/login", response_model=TokenResponse)
def login_user(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token({"sub": str(user.id), "email": user.email, "role": user.role})
    return TokenResponse(access_token=token, role=user.role)


@router.post("/logout")
def logout_user(
    credentials: HTTPAuthorizationCredentials = Security(security_agent),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if credentials is not None:
        revoke_token(credentials.credentials, db)
    return {"message": "Logged out successfully", "email": current_user["email"]}


@router.get("/me")
def read_current_user(current_user: dict = Depends(get_current_user)):
    return {
        "sub": current_user["sub"],
        "email": current_user["email"],
        "role": current_user["role"],
        "preferred_unit": current_user.get("preferred_unit", "kg/ha"),
        "notifications_enabled": current_user.get("notifications_enabled", True),
    }


@router.put("/settings/password")
def update_password(
    payload: PasswordUpdateRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == int(current_user["sub"])).first()
    if not user or not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    user.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"message": "Password updated successfully"}


@router.put("/settings/preferences")
def update_preferences(
    payload: UserPreferencesUpdateRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == int(current_user["sub"])).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.preferred_unit = payload.preferred_unit
    user.notifications_enabled = 1 if payload.notifications_enabled else 0
    db.commit()
    return {
        "message": "Preferences updated successfully",
        "preferred_unit": user.preferred_unit,
        "notifications_enabled": bool(user.notifications_enabled),
    }
