from app.analytics import analyze_soil as raw_analyze_soil
from app.analytics import analyze_weather as raw_analyze_weather
from app.ml_service import get_model_evaluation_report, load_model_artifact, predict_yield as raw_predict_yield


def get_yield_prediction(payload) -> dict:
    result = raw_predict_yield(payload)
    predicted_yield = result["predicted_yield_kg_per_ha"]
    return {
        "predicted_yield": predicted_yield,
        "predicted_yield_kg_per_ha": predicted_yield,
        "unit": result.get("prediction_unit", "kg/ha"),
        "prediction_unit": result.get("prediction_unit", "kg/ha"),
        "estimated_total_production_kg": result.get("estimated_total_production_kg"),
        "confidence_score": result.get("confidence_score", 0.0),
        "accuracy": f"{int(round(result.get('confidence_score', 0)))}%",
        "crop_name": getattr(payload, "crop_name", "Rice") or "Rice",
        "input_summary": result.get("input_summary", {}),
        "weather_analysis": result.get("weather_analysis", {}),
        "soil_analysis": result.get("soil_analysis", {}),
        "model": result.get("model", {}),
        "prediction_interval": result.get("prediction_interval", {}),
        "contributing_factors": result.get("contributing_factors", []),
    }


def get_weather_analysis(avg_temp: float, rainfall: float, humidity: float = 65.0) -> dict:
    analysis = raw_analyze_weather(avg_temp, rainfall)
    return {
        "avg_temp": avg_temp,
        "temperature": avg_temp,
        "rainfall": rainfall,
        "humidity": humidity,
        "score": analysis["score"],
        "summary": f"{analysis['temperature_status']}. {analysis['impact_summary']}",
        "temperature_status": analysis["temperature_status"],
        "rainfall_status": analysis["rainfall_status"],
        "impact_summary": analysis["impact_summary"],
        "future_readiness": "Optimal for seasonal crop operations" if analysis["score"] >= 65 else "Monitor stress mitigation steps",
    }


def get_soil_analysis(
    soil_ph: float,
    nitrogen: float | None = None,
    phosphorus: float | None = None,
    potassium: float | None = None,
    organic_matter: float | None = None,
) -> dict:
    analysis = raw_analyze_soil(soil_ph, nitrogen, phosphorus, potassium, organic_matter)
    score = analysis.get("score", 75.0)
    if score >= 75:
        soil_quality = "Good"
    elif score >= 50:
        soil_quality = "Moderate"
    else:
        soil_quality = "Poor"

    return {
        "ph": soil_ph,
        "soil_ph": soil_ph,
        "nitrogen": nitrogen or 0.0,
        "phosphorus": phosphorus or 0.0,
        "potassium": potassium or 0.0,
        "organic_matter": organic_matter or 0.0,
        "score": score,
        "soil_quality": soil_quality,
        "suitability": analysis.get("suitability", "High"),
        "ph_status": analysis.get("ph_status", "Crop-suitable pH"),
        "recommendation": analysis.get("recommendation", "Soil pH is suitable for most cereal and vegetable crops."),
    }


def get_model_metadata() -> dict:
    artifact = load_model_artifact()
    metrics = get_model_evaluation_report()
    return {
        "model_type": artifact.get("model_type", "XGBRegressor"),
        "model_version": artifact.get("model_version", "xgboost-v2.0.0"),
        "target_unit": artifact.get("target_unit", "kg/ha"),
        "feature_columns": artifact.get("feature_columns", []),
        "supported_crops": artifact.get("supported_crops", []),
        "supported_regions": artifact.get("supported_regions", []),
        "dataset_source": artifact.get("dataset_source", ""),
        "metrics": metrics,
    }
