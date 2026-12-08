from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import require_admin
from app.database.orm_models import (
    CropRecord,
    DatasetUpload,
    Farm,
    PredictionLog,
    Recommendation,
    RiskAssessment,
    SoilRecord,
    User,
    WeatherRecord,
)
from app.database.session import get_db
from app.schemas.domain import UserRoleUpdateRequest

router = APIRouter(prefix="/api/v1/admin", tags=["Admin & User Management"])


@router.get("/users")
def admin_list_users(_current_user: dict = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "role": u.role,
            "created_at": u.created_at.isoformat() if u.created_at else None,
        }
        for u in users
    ]


@router.patch("/users/{user_id}/role")
def admin_update_user_role(
    user_id: int,
    payload: UserRoleUpdateRequest,
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if user_id == int(current_user["sub"]) and payload.role != "Admin":
        raise HTTPException(status_code=400, detail="You cannot remove your own administrator access")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.role = payload.role
    db.commit()
    return {"message": "User role updated", "user_id": user_id, "role": payload.role}


@router.get("/statistics")
def admin_statistics(_current_user: dict = Depends(require_admin), db: Session = Depends(get_db)):
    return {
        "users": db.query(User).count(),
        "farms": db.query(Farm).count(),
        "crop_records": db.query(CropRecord).count(),
        "soil_records": db.query(SoilRecord).count(),
        "weather_records": db.query(WeatherRecord).count(),
        "dataset_uploads": db.query(DatasetUpload).count(),
        "prediction_logs": db.query(PredictionLog).count(),
        "recommendations": db.query(Recommendation).count(),
        "risk_assessments": db.query(RiskAssessment).count(),
    }
