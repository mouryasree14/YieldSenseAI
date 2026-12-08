import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_farm_access
from app.database.orm_models import PredictionLog
from app.database.session import get_db
from app.ml.trainer import PLOTS_DIR
from app.ml_service import ModelUnavailableError
from app.schemas.domain import YieldPredictionRequest
from app.services.prediction_service import (
    get_model_evaluation_report,
    get_model_metadata,
    get_yield_prediction,
)

router = APIRouter(tags=["Yield Prediction & Model Management"])


def _run_and_log_prediction(payload: YieldPredictionRequest, current_user: dict, db: Session) -> dict:
    if payload.farm_id is not None:
        require_farm_access(payload.farm_id, current_user, db)

    try:
        result = get_yield_prediction(payload)
        user_id = int(current_user["sub"]) if current_user else None
        model_info = result.get("model", {})

        log_entry = PredictionLog(
            user_id=user_id,
            farm_id=payload.farm_id,
            crop_name=payload.crop_name or "Rice",
            area_region=payload.area_region or "India",
            soil_type=payload.soil_type or "Loamy",
            cultivated_area=payload.cultivated_area or 1.0,
            avg_temp=payload.avg_temp,
            rainfall=payload.rainfall,
            humidity=payload.humidity,
            soil_ph=payload.soil_ph,
            nitrogen=payload.nitrogen or 0.0,
            phosphorus=payload.phosphorus or 0.0,
            potassium=payload.potassium or 0.0,
            organic_matter=payload.organic_matter,
            predicted_yield=result.get("predicted_yield_kg_per_ha") or result.get("predicted_yield"),
            prediction_unit=result.get("prediction_unit", "kg/ha"),
            confidence_score=result.get("confidence_score"),
            model_version=model_info.get("version", "xgboost-v2.0.0"),
            input_summary=json.dumps(result.get("input_summary", {})),
        )
        db.add(log_entry)
        db.commit()
        db.refresh(log_entry)

        result["prediction_id"] = log_entry.id
        return result
    except ModelUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Yield prediction failed: {exc}") from exc


@router.post("/api/v1/predict-yield")
def predict_yield_v1(
    payload: YieldPredictionRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _run_and_log_prediction(payload, current_user, db)


@router.post("/api/v1/predict")
def predict_alias_v1(
    payload: YieldPredictionRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _run_and_log_prediction(payload, current_user, db)


@router.post("/api/predictions/predict")
def predict_spec_endpoint(
    payload: YieldPredictionRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _run_and_log_prediction(payload, current_user, db)


@router.get("/api/v1/model/info")
def get_model_info(_current_user: dict = Depends(get_current_user)):
    try:
        return get_model_metadata()
    except ModelUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/api/v1/model/evaluation")
def get_model_evaluation(_current_user: dict = Depends(get_current_user)):
    try:
        return get_model_evaluation_report()
    except ModelUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/api/v1/model/plots/{plot_name}")
def get_model_plot(plot_name: str):
    allowed = {
        "actual_vs_predicted": "actual_vs_predicted.png",
        "residuals_distribution": "residuals_distribution.png",
        "feature_importance": "feature_importance.png",
    }
    filename = allowed.get(plot_name)
    if not filename:
        raise HTTPException(status_code=404, detail="Evaluation plot not found")
    path = Path(PLOTS_DIR) / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Evaluation plot has not been generated yet")
    return FileResponse(path, media_type="image/png")
