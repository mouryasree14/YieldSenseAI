import json
from pathlib import Path

from app.core.config import DEFAULT_METRICS_PATH, LEGACY_METRICS_PATH


def evaluate_model():
    metrics_path = Path(DEFAULT_METRICS_PATH) if Path(DEFAULT_METRICS_PATH).exists() else Path(LEGACY_METRICS_PATH)
    if not metrics_path.exists():
        print("Model metrics not found. Run `python train_model.py` first.")
        return

    with open(metrics_path, "r", encoding="utf-8") as f:
        metrics = json.load(f)

    print("=== YIELDSENSE AI MODEL EVALUATION REPORT ===")
    print(f"Model Type      : {metrics.get('model_type')} ({metrics.get('model_version')})")
    print(f"Dataset Source  : {metrics.get('dataset_source')}")
    print(f"Training Rows   : {metrics.get('training_rows')} | Test Rows: {metrics.get('test_rows')}")
    print(f"MAE             : {metrics.get('mae')} kg/ha")
    print(f"MSE             : {metrics.get('mse')}")
    print(f"RMSE            : {metrics.get('rmse')} kg/ha")
    print(f"R2 Score        : {metrics.get('r2')}")

    print("\nFeature Importances:")
    for item in metrics.get("feature_importance", []):
        print(f"  - {item['feature']}: {item['importance']:.4f}")

    print("\nSample Actual vs Predicted (Test Set):")
    for row in metrics.get("sample_actual_vs_predicted", [])[:5]:
        print(
            f"  - {row['crop']}: Actual={row['actual_yield_kg_per_ha']} kg/ha | "
            f"Predicted={row['predicted_yield_kg_per_ha']} kg/ha"
        )


if __name__ == "__main__":
    evaluate_model()
