from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_farm_access
from app.database.orm_models import Farm, YieldRecord
from app.database.session import get_db
from app.schemas.domain import HistoricalRecordCreateRequest

router = APIRouter(prefix="/api/v1/historical", tags=["Historical Yield Records"])


def _serialize_yield(record: YieldRecord) -> dict:
    expected = record.expected_yield
    variance = None
    if expected is not None and expected > 0:
        variance = round(((record.yield_amount - expected) / expected) * 100.0, 2)
    return {
        "id": record.id,
        "farm_id": record.farm_id,
        "year": record.year,
        "season": record.season,
        "crop_name": record.crop_name,
        "yield_amount": record.yield_amount,
        "expected_yield": expected,
        "variance_pct": variance,
        "area_cultivated": record.area_cultivated,
        "rainfall": record.rainfall,
        "temperature": record.temperature,
        "notes": record.notes,
        "created_at": record.created_at.isoformat() if record.created_at else None,
    }


@router.get("")
def list_historical_records(
    farm_id: int | None = None,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if farm_id is not None:
        require_farm_access(farm_id, current_user, db)
        rows = db.query(YieldRecord).filter(YieldRecord.farm_id == farm_id).order_by(YieldRecord.year.desc()).all()
        return [_serialize_yield(r) for r in rows]

    user_id = int(current_user["sub"])
    if current_user.get("role") in {"Admin", "Agriculture Expert"}:
        rows = db.query(YieldRecord).order_by(YieldRecord.year.desc()).all()
    else:
        rows = (
            db.query(YieldRecord)
            .join(Farm, YieldRecord.farm_id == Farm.id)
            .filter(Farm.user_id == user_id)
            .order_by(YieldRecord.year.desc())
            .all()
        )
    return [_serialize_yield(r) for r in rows]


@router.post("")
def create_historical_record(
    payload: HistoricalRecordCreateRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_farm_access(payload.farm_id, current_user, db)
    record = YieldRecord(
        farm_id=payload.farm_id,
        year=payload.year,
        season=payload.season,
        crop_name=payload.crop_name,
        yield_amount=payload.yield_amount,
        expected_yield=payload.expected_yield,
        area_cultivated=payload.area_cultivated,
        rainfall=payload.rainfall,
        temperature=payload.temperature,
        notes=payload.notes,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"id": record.id, "message": "Historical record created successfully", "record": _serialize_yield(record)}


@router.put("/{record_id}")
def update_historical_record(
    record_id: int,
    payload: HistoricalRecordCreateRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = int(current_user["sub"])
    record = db.query(YieldRecord).filter(YieldRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Historical record not found")
    farm = db.query(Farm).filter(Farm.id == record.farm_id).first()
    if not farm or (farm.user_id != user_id and current_user.get("role") != "Admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    require_farm_access(payload.farm_id, current_user, db)

    record.farm_id = payload.farm_id
    record.year = payload.year
    record.season = payload.season
    record.crop_name = payload.crop_name
    record.yield_amount = payload.yield_amount
    record.expected_yield = payload.expected_yield
    record.area_cultivated = payload.area_cultivated
    record.rainfall = payload.rainfall
    record.temperature = payload.temperature
    record.notes = payload.notes
    db.commit()
    return {"message": "Historical record updated successfully"}


@router.delete("/{record_id}")
def delete_historical_record(
    record_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = int(current_user["sub"])
    record = db.query(YieldRecord).filter(YieldRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Historical record not found")
    farm = db.query(Farm).filter(Farm.id == record.farm_id).first()
    if not farm or (farm.user_id != user_id and current_user.get("role") != "Admin"):
        raise HTTPException(status_code=403, detail="Not authorized")

    db.delete(record)
    db.commit()
    return {"message": "Historical record deleted successfully"}
