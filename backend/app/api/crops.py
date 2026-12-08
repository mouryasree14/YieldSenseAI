from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_farm_access
from app.database.orm_models import CropRecord, Farm
from app.database.session import get_db
from app.schemas.domain import CropRecordCreateRequest

router = APIRouter(prefix="/api/v1/crops", tags=["Crop Management"])


def _serialize_crop(crop: CropRecord) -> dict:
    actual = crop.actual_production if crop.actual_production is not None else crop.production_amount
    return {
        "id": crop.id,
        "farm_id": crop.farm_id,
        "crop_name": crop.crop_name,
        "variety": crop.variety,
        "season": crop.season,
        "sowing_date": crop.sowing_date,
        "harvest_date": crop.harvest_date,
        "area_cultivated": crop.area_cultivated,
        "expected_production": crop.expected_production,
        "actual_production": actual,
        "production_amount": actual,
        "rainfall": crop.rainfall,
        "temperature": crop.temperature,
        "fertilizer_usage": crop.fertilizer_usage,
        "previous_yield": crop.previous_yield,
        "created_at": crop.created_at.isoformat() if crop.created_at else None,
    }


@router.get("")
def list_crops(
    farm_id: int | None = None,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if farm_id is not None:
        require_farm_access(farm_id, current_user, db)
        rows = db.query(CropRecord).filter(CropRecord.farm_id == farm_id).order_by(CropRecord.created_at.desc()).all()
        return [_serialize_crop(r) for r in rows]

    user_id = int(current_user["sub"])
    if current_user.get("role") in {"Admin", "Agriculture Expert"}:
        rows = db.query(CropRecord).order_by(CropRecord.created_at.desc()).all()
    else:
        rows = (
            db.query(CropRecord)
            .join(Farm, CropRecord.farm_id == Farm.id)
            .filter(Farm.user_id == user_id)
            .order_by(CropRecord.created_at.desc())
            .all()
        )
    return [_serialize_crop(r) for r in rows]


@router.post("")
def create_crop_record(
    payload: CropRecordCreateRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_farm_access(payload.farm_id, current_user, db)
    actual_val = payload.actual_production if payload.actual_production is not None else payload.production_amount

    crop = CropRecord(
        farm_id=payload.farm_id,
        crop_name=payload.crop_name,
        variety=payload.variety,
        season=payload.season,
        sowing_date=payload.sowing_date,
        harvest_date=payload.harvest_date,
        area_cultivated=payload.area_cultivated,
        expected_production=payload.expected_production,
        actual_production=actual_val,
        production_amount=actual_val,
        rainfall=payload.rainfall,
        temperature=payload.temperature,
        fertilizer_usage=payload.fertilizer_usage,
        previous_yield=payload.previous_yield,
    )
    db.add(crop)
    db.commit()
    db.refresh(crop)
    return {"id": crop.id, "message": "Crop record added successfully", "crop": _serialize_crop(crop)}


@router.put("/{crop_id}")
def update_crop_record(
    crop_id: int,
    payload: CropRecordCreateRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = int(current_user["sub"])
    crop = db.query(CropRecord).filter(CropRecord.id == crop_id).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop record not found")
    farm = db.query(Farm).filter(Farm.id == crop.farm_id).first()
    if not farm or (farm.user_id != user_id and current_user.get("role") != "Admin"):
        raise HTTPException(status_code=403, detail="Not authorized to edit this record")
    require_farm_access(payload.farm_id, current_user, db)

    actual_val = payload.actual_production if payload.actual_production is not None else payload.production_amount
    crop.farm_id = payload.farm_id
    crop.crop_name = payload.crop_name
    crop.variety = payload.variety
    crop.season = payload.season
    crop.sowing_date = payload.sowing_date
    crop.harvest_date = payload.harvest_date
    crop.area_cultivated = payload.area_cultivated
    crop.expected_production = payload.expected_production
    crop.actual_production = actual_val
    crop.production_amount = actual_val
    crop.rainfall = payload.rainfall
    crop.temperature = payload.temperature
    crop.fertilizer_usage = payload.fertilizer_usage
    crop.previous_yield = payload.previous_yield
    db.commit()
    return {"message": "Crop record updated successfully"}


@router.delete("/{crop_id}")
def delete_crop_record(
    crop_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = int(current_user["sub"])
    crop = db.query(CropRecord).filter(CropRecord.id == crop_id).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop record not found")
    farm = db.query(Farm).filter(Farm.id == crop.farm_id).first()
    if not farm or (farm.user_id != user_id and current_user.get("role") != "Admin"):
        raise HTTPException(status_code=403, detail="Not authorized to delete this record")

    db.delete(crop)
    db.commit()
    return {"message": "Crop record deleted successfully"}
