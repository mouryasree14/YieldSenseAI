import os
from functools import lru_cache

import numpy as np
import pandas as pd

from app.analytics import analyze_soil, analyze_weather, clamp
from app.core.config import DEFAULT_METRICS_PATH, DEFAULT_MODEL_PATH, LEGACY_METRICS_PATH, LEGACY_MODEL_PATH
from app.ml.preprocessing import normalize_crop_name


MODEL_PATH = os.getenv("YIELDSENSE_MODEL_PATH", str(DEFAULT_MODEL_PATH))


class ModelUnavailableError(RuntimeError):
    pass


def _resolve_model_path() -> str:
    if os.path.exists(MODEL_PATH):
        return MODEL_PATH
    if DEFAULT_MODEL_PATH.exists():
        return str(DEFAULT_MODEL_PATH)
    if LEGACY_MODEL_PATH.exists():
        return str(LEGACY_MODEL_PATH)
    return MODEL_PATH


@lru_cache(maxsize=1)
def load_model_artifact() -> dict:
    resolved_path = _resolve_model_path()
    if not os.path.exists(resolved_path):
        raise ModelUnavailableError(
            f"Model artifact not found at {resolved_path}. Run `python train_model.py` from the backend directory."
        )

    import joblib

    artifact = joblib.load(resolved_path)
    if not isinstance(artifact, dict) or "model" not in artifact:
        artifact = {
            "model": artifact,
            "feature_columns": ["avg_temp", "average_rain_fall_mm_per_year", "pesticides_tonnes", "crop_name", "area_region"],
            "metrics": {},
            "model_type": artifact.__class__.__name__,
            "model_version": "unknown",
        }
    return artifact


def reload_model_cache() -> dict:
    load_model_artifact.cache_clear()
    return load_model_artifact()


def get_model_evaluation_report() -> dict:
    import json

    for candidate in (DEFAULT_METRICS_PATH, LEGACY_METRICS_PATH):
        if candidate.exists():
            with open(candidate, "r", encoding="utf-8") as f:
                return json.load(f)
    artifact = load_model_artifact()
    return artifact.get("metrics", {})


def predict_yield(payload) -> dict:
    artifact = load_model_artifact()
    feature_columns = artifact.get(
        "feature_columns",
        ["avg_temp", "average_rain_fall_mm_per_year", "pesticides_tonnes", "crop_name", "area_region"],
    )
    model = artifact["model"]

    crop_name_raw = getattr(payload, "crop_name", None) or "Rice"
    canonical_crop = normalize_crop_name(crop_name_raw)
    area_region = (getattr(payload, "area_region", None) or "India").strip()
    cultivated_area = float(getattr(payload, "cultivated_area", None) or 1.0)
    pesticides = getattr(payload, "pesticides_tonnes", None)
    data_source = getattr(payload, "data_source", None) or "measured"

    row_values = {
        "avg_temp": float(payload.avg_temp),
        "average_rain_fall_mm_per_year": float(payload.rainfall),
        "ph": float(getattr(payload, "soil_ph", 6.5) or 6.5),
        "pesticides_tonnes": float(pesticides) if pesticides is not None else np.nan,
        "crop_name": canonical_crop,
        "area_region": area_region,
    }

    if "preprocessor" in artifact and artifact["preprocessor"] is not None:
        input_frame = pd.DataFrame([{col: row_values.get(col, np.nan) for col in feature_columns}])
        transformed = artifact["preprocessor"].transform(input_frame)
        raw_prediction = float(model.predict(transformed)[0])
    elif hasattr(model, "named_steps") and "preprocessor" in model.named_steps:
        input_frame = pd.DataFrame([{col: row_values.get(col, np.nan) for col in feature_columns}])
        raw_prediction = float(model.predict(input_frame)[0])
    else:
        vector = np.array([[float(row_values.get(col, 0.0)) for col in feature_columns]], dtype=float)
        raw_prediction = float(model.predict(vector)[0])

    predicted_yield = round(max(raw_prediction, 0.0), 2)
    estimated_total_kg = round(predicted_yield * cultivated_area, 2)

    weather = analyze_weather(payload.avg_temp, payload.rainfall)
    soil = analyze_soil(
        payload.soil_ph,
        getattr(payload, "nitrogen", None),
        getattr(payload, "phosphorus", None),
        getattr(payload, "potassium", None),
        getattr(payload, "organic_matter", None),
    )

    metrics = artifact.get("metrics", {})
    r2_val = metrics.get("r2")
    mae_val = metrics.get("mae")
    baseline = 92.0
    if r2_val is not None:
        baseline = clamp(float(r2_val) * 100.0, 35.0, 96.0)
    if mae_val is not None and predicted_yield > 0:
        rel_err = min(float(mae_val) / max(predicted_yield, 1.0) * 20.0, 25.0)
        baseline = clamp(baseline - rel_err, 30.0, 96.0)
    confidence = round(clamp(baseline * 0.75 + weather["score"] * 0.125 + soil["score"] * 0.125, 25.0, 98.0), 1)

    contributing_factors = metrics.get("feature_importance", [])
    if not contributing_factors:
        contributing_factors = [{"feature": col, "importance": round(1.0 / max(len(feature_columns), 1), 4)} for col in feature_columns]

    mae_margin = float(mae_val or 0.0)
    supported_crops = set(artifact.get("supported_crops", []))
    crop_in_training_set = (not supported_crops) or (canonical_crop in supported_crops)

    input_summary = {
        "crop_name": crop_name_raw,
        "canonical_crop": canonical_crop,
        "crop_in_training_dataset": crop_in_training_set,
        "area_region": area_region,
        "soil_type": getattr(payload, "soil_type", None) or "Loamy",
        "cultivated_area_ha": cultivated_area,
        "avg_temp_c": payload.avg_temp,
        "rainfall_mm": payload.rainfall,
        "humidity_pct": getattr(payload, "humidity", 65.0),
        "soil_ph": payload.soil_ph,
        "nitrogen": getattr(payload, "nitrogen", None),
        "phosphorus": getattr(payload, "phosphorus", None),
        "potassium": getattr(payload, "potassium", None),
        "weather_data_source": data_source,
        "ml_model_features_used": feature_columns,
        "agronomic_rule_features_used": ["soil_ph", "nitrogen", "phosphorus", "potassium", "humidity"],
    }

    return {
        "predicted_yield_kg_per_ha": predicted_yield,
        "predicted_yield": predicted_yield,
        "prediction_unit": artifact.get("target_unit", "kg/ha"),
        "estimated_total_production_kg": estimated_total_kg,
        "confidence_score": confidence,
        "crop_name": crop_name_raw,
        "input_summary": input_summary,
        "weather_analysis": weather,
        "soil_analysis": soil,
        "model": {
            "type": artifact.get("model_type", "XGBRegressor"),
            "version": artifact.get("model_version", "xgboost-v2.0.0"),
            "dataset_source": artifact.get("dataset_source", ""),
            "feature_columns": feature_columns,
            "metrics": {
                "mae": metrics.get("mae"),
                "mse": metrics.get("mse"),
                "rmse": metrics.get("rmse"),
                "r2": metrics.get("r2"),
                "training_rows": metrics.get("training_rows"),
                "test_rows": metrics.get("test_rows"),
            },
        },
        "prediction_interval": {
            "lower_kg_per_ha": round(max(0.0, predicted_yield - mae_margin), 2),
            "upper_kg_per_ha": round(predicted_yield + mae_margin, 2),
        },
        "contributing_factors": contributing_factors,
    }
