from datetime import datetime, timezone
import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_farm_access
from app.database.orm_models import Farm, WeatherRecord
from app.database.session import get_db
from app.schemas.domain import WeatherAnalysisRequest, WeatherRecordCreateRequest
from app.services.prediction_service import get_weather_analysis

router = APIRouter(prefix="/api/v1", tags=["Weather Management & Analysis"])


def _serialize_weather(record: WeatherRecord) -> dict:
    return {
        "id": record.id,
        "farm_id": record.farm_id,
        "rainfall": record.rainfall,
        "average_temperature": record.average_temperature,
        "humidity": record.humidity,
        "climate_condition": record.climate_condition,
        "data_source": record.data_source or "measured",
        "recorded_date": record.recorded_date,
        "created_at": record.created_at.isoformat() if record.created_at else None,
    }


@router.get("/weather")
def list_weather_records(
    farm_id: int | None = None,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if farm_id is not None:
        require_farm_access(farm_id, current_user, db)
        rows = db.query(WeatherRecord).filter(WeatherRecord.farm_id == farm_id).order_by(WeatherRecord.created_at.desc()).all()
        return [_serialize_weather(r) for r in rows]

    user_id = int(current_user["sub"])
    if current_user.get("role") in {"Admin", "Agriculture Expert"}:
        rows = db.query(WeatherRecord).order_by(WeatherRecord.created_at.desc()).all()
    else:
        rows = (
            db.query(WeatherRecord)
            .join(Farm, WeatherRecord.farm_id == Farm.id)
            .filter(Farm.user_id == user_id)
            .order_by(WeatherRecord.created_at.desc())
            .all()
        )
    return [_serialize_weather(r) for r in rows]


@router.post("/weather")
def create_weather_record(
    payload: WeatherRecordCreateRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_farm_access(payload.farm_id, current_user, db)
    record = WeatherRecord(
        farm_id=payload.farm_id,
        rainfall=payload.rainfall,
        average_temperature=payload.average_temperature,
        humidity=payload.humidity,
        climate_condition=payload.climate_condition,
        data_source=payload.data_source or "measured",
        recorded_date=payload.recorded_date or datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"id": record.id, "message": "Weather record created successfully", "weather": _serialize_weather(record)}


@router.post("/weather/fetch-live")
def fetch_external_weather_for_farm(
    farm_id: int,
    save_record: bool = True,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetch external weather observation via Open-Meteo for the farm coordinates."""
    farm = require_farm_access(farm_id, current_user, db)
    url = (
        f"https://api.open-meteo.com/v1/forecast?latitude={farm.latitude}&longitude={farm.longitude}"
        "&current=temperature_2m,relative_humidity_2m,precipitation&daily=precipitation_sum"
        "&forecast_days=1&timezone=auto"
    )
    try:
        resp = httpx.get(url, timeout=8.0)
        resp.raise_for_status()
        data = resp.json()
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"External weather provider unreachable ({exc}). Enter measured or estimated weather manually.",
        ) from exc

    current = data.get("current", {})
    temp = current.get("temperature_2m")
    humidity = current.get("relative_humidity_2m")
    precip_daily = (data.get("daily", {}).get("precipitation_sum") or [current.get("precipitation", 0.0)])[0]

    condition = "Clear"
    if (precip_daily or 0) > 10:
        condition = "Rainy"
    elif (temp or 25) > 34:
        condition = "Hot & Dry"
    elif (humidity or 60) > 80:
        condition = "Humid"

    record_dict = {
        "farm_id": farm.id,
        "average_temperature": temp,
        "humidity": humidity,
        "rainfall": precip_daily,
        "climate_condition": condition,
        "data_source": "external",
        "provider": "Open-Meteo",
        "recorded_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }

    if save_record:
        record = WeatherRecord(
            farm_id=farm.id,
            rainfall=precip_daily,
            average_temperature=temp,
            humidity=humidity,
            climate_condition=condition,
            data_source="external",
            recorded_date=record_dict["recorded_date"],
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        record_dict["id"] = record.id

    return record_dict


@router.put("/weather/{weather_id}")
def update_weather_record(
    weather_id: int,
    payload: WeatherRecordCreateRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = int(current_user["sub"])
    record = db.query(WeatherRecord).filter(WeatherRecord.id == weather_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Weather record not found")
    farm = db.query(Farm).filter(Farm.id == record.farm_id).first()
    if not farm or (farm.user_id != user_id and current_user.get("role") != "Admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    require_farm_access(payload.farm_id, current_user, db)

    record.farm_id = payload.farm_id
    record.rainfall = payload.rainfall
    record.average_temperature = payload.average_temperature
    record.humidity = payload.humidity
    record.climate_condition = payload.climate_condition
    record.data_source = payload.data_source or record.data_source or "measured"
    record.recorded_date = payload.recorded_date or record.recorded_date
    db.commit()
    return {"message": "Weather record updated successfully"}


@router.delete("/weather/{weather_id}")
def delete_weather_record(
    weather_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = int(current_user["sub"])
    record = db.query(WeatherRecord).filter(WeatherRecord.id == weather_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Weather record not found")
    farm = db.query(Farm).filter(Farm.id == record.farm_id).first()
    if not farm or (farm.user_id != user_id and current_user.get("role") != "Admin"):
        raise HTTPException(status_code=403, detail="Not authorized")

    db.delete(record)
    db.commit()
    return {"message": "Weather record deleted successfully"}


@router.get("/weather-analysis")
@router.get("/weather-overview")
def get_weather_overview(
    avg_temp: float = 27.5,
    rainfall: float = 1200.0,
    humidity: float = 65.0,
    _current_user: dict = Depends(get_current_user),
):
    return get_weather_analysis(avg_temp, rainfall, humidity)


@router.post("/weather-analysis")
@router.post("/weather/analyze")
@router.post("/analyze-weather")
def post_weather_analysis(payload: WeatherAnalysisRequest, _current_user: dict = Depends(get_current_user)):
    return get_weather_analysis(payload.avg_temp, payload.rainfall, payload.humidity or 65.0)
