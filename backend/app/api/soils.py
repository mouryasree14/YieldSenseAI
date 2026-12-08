from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_farm_access
from app.database.orm_models import Farm, SoilRecord
from app.database.session import get_db
from app.schemas.domain import SoilAnalysisRequest, SoilRecordCreateRequest
from app.services.prediction_service import get_soil_analysis

router = APIRouter(prefix="/api/v1", tags=["Soil Management & Analysis"])


def _serialize_soil(soil: SoilRecord) -> dict:
    return {
        "id": soil.id,
        "farm_id": soil.farm_id,
        "soil_type": soil.soil_type,
        "ph_value": soil.ph_value,
        "nitrogen": soil.nitrogen,
        "phosphorus": soil.phosphorus,
        "potassium": soil.potassium,
        "organic_matter": soil.organic_matter,
        "moisture": soil.moisture,
        "fertility_level": soil.fertility_level,
        "created_at": soil.created_at.isoformat() if soil.created_at else None,
    }


@router.get("/soils")
def list_soil_records(
    farm_id: int | None = None,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if farm_id is not None:
        require_farm_access(farm_id, current_user, db)
        rows = db.query(SoilRecord).filter(SoilRecord.farm_id == farm_id).order_by(SoilRecord.created_at.desc()).all()
        return [_serialize_soil(r) for r in rows]

    user_id = int(current_user["sub"])
    if current_user.get("role") in {"Admin", "Agriculture Expert"}:
        rows = db.query(SoilRecord).order_by(SoilRecord.created_at.desc()).all()
    else:
        rows = (
            db.query(SoilRecord)
            .join(Farm, SoilRecord.farm_id == Farm.id)
            .filter(Farm.user_id == user_id)
            .order_by(SoilRecord.created_at.desc())
            .all()
        )
    return [_serialize_soil(r) for r in rows]


@router.post("/soils")
def create_soil_record(
    payload: SoilRecordCreateRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    farm = require_farm_access(payload.farm_id, current_user, db)
    soil = SoilRecord(
        farm_id=payload.farm_id,
        soil_type=payload.soil_type or farm.soil_type,
        ph_value=payload.ph_value,
        nitrogen=payload.nitrogen,
        phosphorus=payload.phosphorus,
        potassium=payload.potassium,
        organic_matter=payload.organic_matter,
        moisture=payload.moisture,
        fertility_level=payload.fertility_level,
    )
    db.add(soil)
    db.commit()
    db.refresh(soil)
    return {"id": soil.id, "message": "Soil record created successfully", "soil": _serialize_soil(soil)}


@router.put("/soils/{soil_id}")
def update_soil_record(
    soil_id: int,
    payload: SoilRecordCreateRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = int(current_user["sub"])
    soil = db.query(SoilRecord).filter(SoilRecord.id == soil_id).first()
    if not soil:
        raise HTTPException(status_code=404, detail="Soil record not found")
    farm = db.query(Farm).filter(Farm.id == soil.farm_id).first()
    if not farm or (farm.user_id != user_id and current_user.get("role") != "Admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    target_farm = require_farm_access(payload.farm_id, current_user, db)

    soil.farm_id = payload.farm_id
    soil.soil_type = payload.soil_type or target_farm.soil_type
    soil.ph_value = payload.ph_value
    soil.nitrogen = payload.nitrogen
    soil.phosphorus = payload.phosphorus
    soil.potassium = payload.potassium
    soil.organic_matter = payload.organic_matter
    soil.moisture = payload.moisture
    soil.fertility_level = payload.fertility_level
    db.commit()
    return {"message": "Soil record updated successfully"}


@router.delete("/soils/{soil_id}")
def delete_soil_record(
    soil_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = int(current_user["sub"])
    soil = db.query(SoilRecord).filter(SoilRecord.id == soil_id).first()
    if not soil:
        raise HTTPException(status_code=404, detail="Soil record not found")
    farm = db.query(Farm).filter(Farm.id == soil.farm_id).first()
    if not farm or (farm.user_id != user_id and current_user.get("role") != "Admin"):
        raise HTTPException(status_code=403, detail="Not authorized")

    db.delete(soil)
    db.commit()
    return {"message": "Soil record deleted successfully"}


@router.post("/soil-analysis")
@router.post("/soil/analyze")
@router.post("/analyze-soil")
def post_soil_analysis(payload: SoilAnalysisRequest, current_user: dict = Depends(get_current_user)):
    ph = payload.get_ph()
    return get_soil_analysis(ph, payload.nitrogen, payload.phosphorus, payload.potassium, payload.organic_matter)
