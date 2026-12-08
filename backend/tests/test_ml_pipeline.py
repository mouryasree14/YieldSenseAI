from pathlib import Path

from app.ml.trainer import PLOTS_DIR
from app.ml_service import get_model_evaluation_report, load_model_artifact, predict_yield
from app.schemas.domain import YieldPredictionRequest


def test_model_artifact_and_metrics_present():
    artifact = load_model_artifact()
    assert artifact["model_type"] == "XGBRegressor"
    assert "preprocessor" in artifact

    metrics = get_model_evaluation_report()
    assert metrics["mae"] > 0
    assert metrics["rmse"] >= metrics["mae"]
    assert 0.8 <= metrics["r2"] <= 1.0
    assert metrics["training_rows"] > 1000
    assert metrics["test_rows"] > 500

    for filename in ("actual_vs_predicted.png", "residuals_distribution.png", "feature_importance.png"):
        assert (Path(PLOTS_DIR) / filename).exists(), f"Missing evaluation plot: {filename}"


def test_prediction_determinism_and_crop_sensitivity():
    req_rice = YieldPredictionRequest(
        crop_name="Rice",
        area_region="India",
        avg_temp=26.5,
        rainfall=1100.0,
        soil_ph=6.5,
        cultivated_area=2.0,
    )
    req_potato = YieldPredictionRequest(
        crop_name="Potatoes",
        area_region="India",
        avg_temp=20.0,
        rainfall=900.0,
        soil_ph=6.2,
        cultivated_area=2.0,
    )

    out1 = predict_yield(req_rice)
    out2 = predict_yield(req_rice)
    out_potato = predict_yield(req_potato)

    assert out1["predicted_yield_kg_per_ha"] == out2["predicted_yield_kg_per_ha"]
    assert out1["predicted_yield_kg_per_ha"] != out_potato["predicted_yield_kg_per_ha"]
    assert out1["estimated_total_production_kg"] == round(out1["predicted_yield_kg_per_ha"] * 2.0, 2)


def test_invalid_prediction_input_rejected(client):
    reg = client.post("/api/v1/register", json={"email": "ml_invalid@yieldsense.ai", "password": "password123"})
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    bad = client.post(
        "/api/v1/predict-yield",
        headers=headers,
        json={"crop_name": "Rice", "avg_temp": 25.0, "rainfall": -100.0, "soil_ph": 19.0},
    )
    assert bad.status_code == 422
