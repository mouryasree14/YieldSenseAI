from pathlib import Path

from app.core.config import DEFAULT_METRICS_PATH, DEFAULT_MODEL_PATH
from app.ml.trainer import (
    DEFAULT_CLEAN_DATASET,
    DEFAULT_RAW_DATASET,
    TrainingResult,
    train_yield_engine,
)


if __name__ == "__main__":
    source = DEFAULT_RAW_DATASET if DEFAULT_RAW_DATASET.exists() else DEFAULT_CLEAN_DATASET
    result = train_yield_engine(
        data_path=Path(source),
        model_export_path=DEFAULT_MODEL_PATH,
        metrics_export_path=DEFAULT_METRICS_PATH,
    )
    print("Training Complete")
    print(f"Model Type    : {result.model_type} ({result.model_version})")
    print(f"Training Rows : {result.training_rows} | Test Rows: {result.test_rows}")
    print(f"MAE           : {result.mae:.2f} kg/ha")
    print(f"MSE           : {result.mse:.2f}")
    print(f"RMSE          : {result.rmse:.2f} kg/ha")
    print(f"R2            : {result.r2:.4f}")
    print(f"Saved To      : {result.model_path}")
