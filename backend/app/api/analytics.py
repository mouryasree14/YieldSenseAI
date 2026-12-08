from collections import defaultdict
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.orm_models import CropRecord, Farm, PredictionLog, SoilRecord, WeatherRecord, YieldRecord
from app.database.session import get_db

router = APIRouter(prefix="/api/v1/analytics", tags=["Agricultural Analytics"])


def _scope_farms(user_id: int, is_privileged: bool, db: Session) -> list[Farm]:
    q = db.query(Farm)
    if not is_privileged:
        q = q.filter(Farm.user_id == user_id)
    return q.all()


@router.get("/summary")
def get_dashboard_summary(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    user_id = int(current_user["sub"])
    is_privileged = current_user.get("role") in {"Admin", "Agriculture Expert"}

    farms = _scope_farms(user_id, is_privileged, db)
    farm_ids = [f.id for f in farms]

    if is_privileged:
        crops = db.query(CropRecord).all()
        soils = db.query(SoilRecord).all()
        predictions = db.query(PredictionLog).all()
        yields = db.query(YieldRecord).all()
    else:
        crops = db.query(CropRecord).filter(CropRecord.farm_id.in_(farm_ids)).all() if farm_ids else []
        soils = db.query(SoilRecord).filter(SoilRecord.farm_id.in_(farm_ids)).all() if farm_ids else []
        predictions = db.query(PredictionLog).filter(PredictionLog.user_id == user_id).all()
        yields = db.query(YieldRecord).filter(YieldRecord.farm_id.in_(farm_ids)).all() if farm_ids else []

    total_farm_area = round(sum(f.farm_size or 0.0 for f in farms), 2)
    total_cultivated_area = round(sum(c.area_cultivated or 0.0 for c in crops), 2)
    historical_total_yield = round(sum(y.yield_amount or 0.0 for y in yields), 2)
    avg_hist_yield = round(historical_total_yield / len(yields), 2) if yields else 0.0
    avg_pred_yield = (
        round(sum(p.predicted_yield or 0.0 for p in predictions) / len(predictions), 2)
        if predictions
        else 0.0
    )

    return {
        "totals": {
            "farms": len(farms),
            "crops": len(crops),
            "soil_records": len(soils),
            "predictions": len(predictions),
            "historical_records": len(yields),
            "total_farm_area_ha": total_farm_area,
            "total_cultivated_area_ha": total_cultivated_area,
        },
        "average_predicted_yield": avg_pred_yield,
        "average_historical_yield": avg_hist_yield,
        "historical_total_yield": historical_total_yield,
    }


@router.get("/yield-trend")
def get_yield_trend(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    user_id = int(current_user["sub"])
    is_privileged = current_user.get("role") in {"Admin", "Agriculture Expert"}
    farms = _scope_farms(user_id, is_privileged, db)
    farm_ids = [f.id for f in farms]

    if is_privileged:
        records = db.query(YieldRecord).order_by(YieldRecord.year).all()
    elif farm_ids:
        records = db.query(YieldRecord).filter(YieldRecord.farm_id.in_(farm_ids)).order_by(YieldRecord.year).all()
    else:
        records = []

    by_year: dict[int, list[float]] = defaultdict(list)
    for r in records:
        by_year[r.year].append(r.yield_amount)

    return [
        {"year": yr, "average_yield": round(sum(vals) / len(vals), 2)}
        for yr, vals in sorted(by_year.items())
    ]


@router.get("/dashboard")
def get_full_analytics_dashboard(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Return real database & model analytics for all Milestone 3 charts."""
    user_id = int(current_user["sub"])
    is_privileged = current_user.get("role") in {"Admin", "Agriculture Expert"}

    farms = _scope_farms(user_id, is_privileged, db)
    farm_map = {f.id: f for f in farms}
    farm_ids = list(farm_map.keys())

    if is_privileged:
        crops = db.query(CropRecord).all()
        soils = db.query(SoilRecord).all()
        weather = db.query(WeatherRecord).all()
        yields = db.query(YieldRecord).order_by(YieldRecord.year).all()
        predictions = db.query(PredictionLog).order_by(PredictionLog.created_at.desc()).all()
    else:
        crops = db.query(CropRecord).filter(CropRecord.farm_id.in_(farm_ids)).all() if farm_ids else []
        soils = db.query(SoilRecord).filter(SoilRecord.farm_id.in_(farm_ids)).all() if farm_ids else []
        weather = db.query(WeatherRecord).filter(WeatherRecord.farm_id.in_(farm_ids)).all() if farm_ids else []
        yields = db.query(YieldRecord).filter(YieldRecord.farm_id.in_(farm_ids)).order_by(YieldRecord.year).all() if farm_ids else []
        predictions = db.query(PredictionLog).filter(PredictionLog.user_id == user_id).order_by(PredictionLog.created_at.desc()).all()

    # 1. Crop-wise productivity (kg/ha)
    crop_actuals: dict[str, list[float]] = defaultdict(list)
    crop_predicted: dict[str, list[float]] = defaultdict(list)
    for y in yields:
        crop_actuals[y.crop_name].append(y.yield_amount)
    for c in crops:
        prod = c.actual_production if c.actual_production is not None else c.production_amount
        if prod is not None and c.area_cultivated and c.area_cultivated > 0:
            crop_actuals[c.crop_name].append(prod / c.area_cultivated)
        elif c.previous_yield is not None:
            crop_actuals[c.crop_name].append(c.previous_yield)
    for p in predictions:
        if p.crop_name and p.predicted_yield is not None:
            crop_predicted[p.crop_name].append(p.predicted_yield)

    all_crops = sorted(set(crop_actuals.keys()) | set(crop_predicted.keys()))
    actual_vs_predicted = []
    crop_productivity = []
    for name in all_crops:
        act_vals = crop_actuals.get(name, [])
        pred_vals = crop_predicted.get(name, [])
        avg_act = round(sum(act_vals) / len(act_vals), 2) if act_vals else 0.0
        avg_pred = round(sum(pred_vals) / len(pred_vals), 2) if pred_vals else 0.0
        actual_vs_predicted.append({"crop": name, "actual_yield": avg_act, "predicted_yield": avg_pred})
        crop_productivity.append({"crop": name, "productivity": avg_act or avg_pred, "records": len(act_vals) + len(pred_vals)})

    # 2. Seasonal yield trends
    seasonal_map: dict[str, list[float]] = defaultdict(list)
    for y in yields:
        seasonal_map[y.season or "Unspecified"].append(y.yield_amount)
    for c in crops:
        prod = c.actual_production if c.actual_production is not None else c.production_amount
        val = (prod / c.area_cultivated) if (prod and c.area_cultivated) else c.previous_yield
        if val:
            seasonal_map[c.season or "Unspecified"].append(val)
    seasonal_trends = [
        {"season": season, "avg_yield": round(sum(vals) / len(vals), 2), "count": len(vals)}
        for season, vals in sorted(seasonal_map.items())
    ]

    # 3. Farm-wise yield comparison
    farm_yields: dict[int, list[float]] = defaultdict(list)
    farm_area: dict[int, float] = {f.id: f.farm_size for f in farms}
    for y in yields:
        farm_yields[y.farm_id].append(y.yield_amount)
    for c in crops:
        prod = c.actual_production if c.actual_production is not None else c.production_amount
        if prod is not None and c.area_cultivated and c.area_cultivated > 0:
            farm_yields[c.farm_id].append(prod / c.area_cultivated)
        elif c.previous_yield:
            farm_yields[c.farm_id].append(c.previous_yield)
    farm_comparison = [
        {
            "farm_id": f.id,
            "farm_name": f.farm_name,
            "farm_size_ha": f.farm_size,
            "avg_yield": round(sum(farm_yields[f.id]) / len(farm_yields[f.id]), 2) if farm_yields[f.id] else 0.0,
            "records": len(farm_yields[f.id]),
        }
        for f in farms
    ]

    # 4. Weather vs Productivity (scatter/series from real predictions + historical records)
    weather_vs_productivity = []
    for y in yields:
        if y.temperature is not None and y.rainfall is not None:
            weather_vs_productivity.append(
                {
                    "source": "Historical",
                    "crop": y.crop_name,
                    "temperature": y.temperature,
                    "rainfall": y.rainfall,
                    "yield": y.yield_amount,
                }
            )
    for p in predictions[:50]:
        if p.avg_temp is not None and p.rainfall is not None and p.predicted_yield is not None:
            weather_vs_productivity.append(
                {
                    "source": "Predicted",
                    "crop": p.crop_name or "Crop",
                    "temperature": p.avg_temp,
                    "rainfall": p.rainfall,
                    "yield": p.predicted_yield,
                }
            )

    # 5. Soil Parameters Analysis
    soil_analysis_series = [
        {
            "farm_name": farm_map[s.farm_id].farm_name if s.farm_id in farm_map else f"Farm #{s.farm_id}",
            "ph": s.ph_value,
            "nitrogen": s.nitrogen or 0.0,
            "phosphorus": s.phosphorus or 0.0,
            "potassium": s.potassium or 0.0,
            "organic_matter": s.organic_matter or 0.0,
        }
        for s in soils
    ]

    # 6. Historical production trends by year
    by_year: dict[int, list[float]] = defaultdict(list)
    for y in yields:
        by_year[y.year].append(y.yield_amount)
    historical_trends = [
        {"year": str(yr), "avg_yield": round(sum(vals) / len(vals), 2), "total_yield": round(sum(vals), 2)}
        for yr, vals in sorted(by_year.items())
    ]

    total_cultivated_area = round(sum(c.area_cultivated or 0.0 for c in crops), 2)
    total_farm_area = round(sum(farm_area.values()), 2)
    all_yield_vals = [y.yield_amount for y in yields]
    avg_historical_yield = round(sum(all_yield_vals) / len(all_yield_vals), 2) if all_yield_vals else 0.0
    avg_predicted_yield = (
        round(sum(p.predicted_yield or 0.0 for p in predictions) / len(predictions), 2)
        if predictions
        else 0.0
    )

    return {
        "kpis": {
            "total_farms": len(farms),
            "total_farm_area_ha": total_farm_area,
            "total_cultivated_area_ha": total_cultivated_area,
            "crop_records_count": len(crops),
            "historical_records_count": len(yields),
            "predictions_count": len(predictions),
            "weather_records_count": len(weather),
            "soil_records_count": len(soils),
            "historical_total_yield": round(sum(all_yield_vals), 2),
            "avg_historical_yield": avg_historical_yield,
            "avg_predicted_yield": avg_predicted_yield,
            "latest_predicted_yield": round(predictions[0].predicted_yield, 2) if predictions and predictions[0].predicted_yield is not None else 0.0,
        },
        "charts": {
            "actual_vs_predicted": actual_vs_predicted,
            "crop_productivity": crop_productivity,
            "seasonal_trends": seasonal_trends,
            "farm_comparison": farm_comparison,
            "weather_vs_productivity": weather_vs_productivity,
            "soil_parameters": soil_analysis_series,
            "historical_trends": historical_trends,
        },
    }
