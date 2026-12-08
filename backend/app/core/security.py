import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import ACCESS_TOKEN_EXPIRE_HOURS, JWT_ALGORITHM, JWT_SECRET_KEY
from app.database.orm_models import Farm, RevokedToken, User
from app.database.session import get_db

security_agent = HTTPBearer(auto_error=False)


def _require_secret() -> str:
    if not JWT_SECRET_KEY:
        raise RuntimeError("JWT_SECRET_KEY must be configured before starting YieldSense.")
    return JWT_SECRET_KEY


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False


def create_access_token(data: dict) -> str:
    payload = data.copy()
    payload.update(
        {
            "jti": uuid.uuid4().hex,
            "exp": datetime.now(timezone.utc) + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS),
        }
    )
    return jwt.encode(payload, _require_secret(), algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    return jwt.decode(token, _require_secret(), algorithms=[JWT_ALGORITHM])


def revoke_token(token: str, db: Session) -> None:
    try:
        payload = decode_access_token(token)
    except jwt.PyJWTError:
        return
    jti = payload.get("jti")
    if jti and not db.query(RevokedToken).filter(RevokedToken.token_jti == jti).first():
        db.add(RevokedToken(token_jti=jti))
        db.commit()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(security_agent),
    db: Session = Depends(get_db),
):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication credentials were not provided")
    token = credentials.credentials
    try:
        payload = decode_access_token(token)
        if not payload.get("sub"):
            raise HTTPException(status_code=401, detail="Invalid token session credentials")
        jti = payload.get("jti")
        if jti and db.query(RevokedToken).filter(RevokedToken.token_jti == jti).first():
            raise HTTPException(status_code=401, detail="Session has been logged out")
        user = db.query(User).filter(User.id == int(payload["sub"])).first()
        if not user:
            raise HTTPException(status_code=401, detail="Account is no longer active")
        return {
            "sub": str(user.id),
            "email": user.email,
            "role": user.role,
            "preferred_unit": user.preferred_unit or "kg/ha",
            "notifications_enabled": bool(user.notifications_enabled if user.notifications_enabled is not None else 1),
            "jti": jti,
        }
    except HTTPException:
        raise
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid token session credentials") from exc


def require_admin(current_user: dict = Security(get_current_user)):
    if current_user.get("role") != "Admin":
        raise HTTPException(status_code=403, detail="Admin role required")
    return current_user


def require_farm_access(farm_id: int, current_user: dict, db: Session, *, allow_expert: bool = True) -> Farm:
    farm = db.query(Farm).filter(Farm.id == farm_id).first()
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    privileged = {"Admin"}
    if allow_expert:
        privileged.add("Agriculture Expert")
    if farm.user_id != int(current_user["sub"]) and current_user.get("role") not in privileged:
        raise HTTPException(status_code=403, detail="Not authorized to access this farm")
    return farm
