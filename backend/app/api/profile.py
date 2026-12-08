from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.orm_models import FarmerProfile
from app.database.session import get_db
from app.schemas.domain import FarmerProfileRequest

router = APIRouter(prefix="/api/v1", tags=["Farmer Profile"])


def _serialize_profile(profile: FarmerProfile | None, user_id: int) -> dict:
    if not profile:
        return {
            "user_id": user_id,
            "full_name": "",
            "phone": "",
            "address": "",
            "region": "",
            "experience_years": 0,
        }
    return {
        "id": profile.id,
        "user_id": profile.user_id,
        "full_name": profile.full_name or "",
        "phone": profile.phone or "",
        "address": profile.address or "",
        "region": profile.region or "",
        "experience_years": profile.experience_years or 0,
        "created_at": profile.created_at.isoformat() if profile.created_at else None,
    }


@router.get("/profile")
def get_farmer_profile(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    user_id = int(current_user["sub"])
    profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == user_id).first()
    return _serialize_profile(profile, user_id)


@router.post("/profile")
@router.put("/profile")
def create_or_update_profile(
    payload: FarmerProfileRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = int(current_user["sub"])
    profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == user_id).first()
    if profile:
        profile.full_name = payload.full_name
        profile.phone = payload.phone
        profile.address = payload.address
        profile.region = payload.region
        profile.experience_years = payload.experience_years
        message = "Profile updated successfully"
    else:
        profile = FarmerProfile(
            user_id=user_id,
            full_name=payload.full_name,
            phone=payload.phone,
            address=payload.address,
            region=payload.region,
            experience_years=payload.experience_years,
        )
        db.add(profile)
        message = "Profile created successfully"
    db.commit()
    db.refresh(profile)
    return {"message": message, "profile": _serialize_profile(profile, user_id)}
