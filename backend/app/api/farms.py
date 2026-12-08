from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.orm_models import Farm
from app.database.session import get_db
from app.schemas.domain import FarmCreateRequest

router = APIRouter(prefix="/api/v1/farms", tags=["Farm Management"])


def _serialize_farm(farm: Farm) -> dict:
    return {
        "id": farm.id,
        "user_id": farm.user_id,
        "farm_name": farm.farm_name,
        "location": farm.location,
        "latitude": farm.latitude,
        "longitude": farm.longitude,
        "farm_size": farm.farm_size,
        "soil_type": farm.soil_type,
        "irrigation_type": farm.irrigation_type,
        "crops_grown": farm.crops_grown,
        "created_at": farm.created_at.isoformat() if farm.created_at else None,
    }


@router.get("")
def list_farms(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    user_id = int(current_user["sub"])
    if current_user.get("role") in {"Admin", "Agriculture Expert"}:
        farms = db.query(Farm).order_by(Farm.created_at.desc()).all()
    else:
        farms = db.query(Farm).filter(Farm.user_id == user_id).order_by(Farm.created_at.desc()).all()
    return [_serialize_farm(f) for f in farms]


@router.post("")
def create_farm(
    payload: FarmCreateRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = int(current_user["sub"])
    farm = Farm(
        user_id=user_id,
        farm_name=payload.farm_name,
        location=payload.location,
        latitude=payload.latitude,
        longitude=payload.longitude,
        farm_size=payload.farm_size,
        soil_type=payload.soil_type,
        irrigation_type=payload.irrigation_type,
        crops_grown=payload.crops_grown,
    )
    db.add(farm)
    db.commit()
    db.refresh(farm)
    return {"id": farm.id, "message": "Farm profile created successfully", "farm": _serialize_farm(farm)}


@router.put("/{farm_id}")
def update_farm(
    farm_id: int,
    payload: FarmCreateRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = int(current_user["sub"])
    farm = db.query(Farm).filter(Farm.id == farm_id).first()
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    if farm.user_id != user_id and current_user.get("role") != "Admin":
        raise HTTPException(status_code=403, detail="Not authorized to edit this farm")

    farm.farm_name = payload.farm_name
    farm.location = payload.location
    farm.latitude = payload.latitude
    farm.longitude = payload.longitude
    farm.farm_size = payload.farm_size
    farm.soil_type = payload.soil_type
    farm.irrigation_type = payload.irrigation_type
    farm.crops_grown = payload.crops_grown
    db.commit()
    return {"message": "Farm updated successfully"}


@router.delete("/{farm_id}")
def delete_farm(
    farm_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = int(current_user["sub"])
    farm = db.query(Farm).filter(Farm.id == farm_id).first()
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    if farm.user_id != user_id and current_user.get("role") != "Admin":
        raise HTTPException(status_code=403, detail="Not authorized to delete this farm")

    db.delete(farm)
    db.commit()
    return {"message": "Farm deleted successfully"}
