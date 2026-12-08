import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, train_test_split

from app.core.config import (
    DATA_DIR,
    DATASETS_DIR,
    DEFAULT_METRICS_PATH,
    DEFAULT_MODEL_PATH,
    LEGACY_METRICS_PATH,
    LEGACY_MODEL_PATH,
    TRAINED_MODELS_DIR,
)
from app.ml.preprocessing import (
    CATEGORICAL_FEATURES,
    NUMERIC_FEATURES,
    TARGET_COLUMN,
    build_feature_preprocessor,
    map_to_canonical_frame,
    validate_and_clean_csv,
)


DATASET_SOURCE_DOC = (
    "FAOSTAT & World Bank Crop Yield Dataset (yield_df.csv, 28,242 raw records across 101 regions and 10 crops; "
    "mirrored from Mrigaank-9/Agricultural-Yield-Prediction)."
)
DEFAULT_RAW_DATASET = DATASETS_DIR / "yield_df.csv"
DEFAULT_CLEAN_DATASET = DATA_DIR / "processed" / "crop_yield_clean.csv"
PLOTS_DIR = TRAINED_MODELS_DIR / "plots"


@dataclass
class TrainingResult:
    model_path: str
    metrics_path: str
    mae: float
    mse: float
    rmse: float
    r2: float
    training_rows: int
    test_rows: int
    model_type: str
    model_version: str


def _instantiate_regressor(params: dict):
    try:
        from xgboost import XGBRegressor

        return XGBRegressor(
            objective="reg:squarederror",
            random_state=42,
            n_jobs=-1,
            **params,
        ), "XGBRegressor"
    except ImportError:
        from sklearn.ensemble import RandomForestRegressor

        rf_params = {k: v for k, v in params.items() if k in {"n_estimators", "max_depth"}}
        return RandomForestRegressor(random_state=42, n_jobs=-1, **rf_params), "RandomForestRegressor"


def _tune_hyperparameters(x_train_df: pd.DataFrame, y_train: np.ndarray, num_cols: list[str], cat_cols: list[str]) -> dict:
    candidates = [
        {"n_estimators": 150, "max_depth": 6, "learning_rate": 0.1, "subsample": 0.9, "colsample_bytree": 0.9},
        {"n_estimators": 250, "max_depth": 8, "learning_rate": 0.08, "subsample": 0.85, "colsample_bytree": 0.9},
        {"n_estimators": 300, "max_depth": 6, "learning_rate": 0.12, "subsample": 0.85, "colsample_bytree": 1.0},
        {"n_estimators": 200, "max_depth": 4, "learning_rate": 0.1, "subsample": 0.9, "colsample_bytree": 0.9},
    ]
    if len(x_train_df) < 60:
        return candidates[0]

    kf = KFold(n_splits=3, shuffle=True, random_state=42)
    best_params = candidates[0]
    best_rmse = float("inf")

    for params in candidates:
        fold_rmses = []
        for train_idx, val_idx in kf.split(x_train_df):
            prep = build_feature_preprocessor(num_cols, cat_cols)
            x_tr = prep.fit_transform(x_train_df.iloc[train_idx])
            x_va = prep.transform(x_train_df.iloc[val_idx])
            reg, _ = _instantiate_regressor(params)
            reg.fit(x_tr, y_train[train_idx])
            val_preds = np.clip(reg.predict(x_va), 0.0, None)
            fold_rmses.append(float(np.sqrt(mean_squared_error(y_train[val_idx], val_preds))))
        mean_rmse = float(np.mean(fold_rmses))
        if mean_rmse < best_rmse:
            best_rmse = mean_rmse
            best_params = params

    return best_params


def _generate_evaluation_plots(
    y_test: np.ndarray,
    preds: np.ndarray,
    feature_names: list[str],
    importances: np.ndarray | None,
    plots_dir: Path,
) -> dict[str, str]:
    plots_dir.mkdir(parents=True, exist_ok=True)
    generated: dict[str, str] = {}

    fig, ax = plt.subplots(figsize=(7, 5), dpi=140)
    sample_idx = np.arange(len(y_test))
    if len(sample_idx) > 1500:
        rng = np.random.default_rng(42)
        sample_idx = rng.choice(sample_idx, size=1500, replace=False)
    ax.scatter(y_test[sample_idx], preds[sample_idx], alpha=0.45, color="#1f3d2b", edgecolors="none", s=18)
    max_val = float(max(y_test.max(), preds.max(), 1.0))
    ax.plot([0, max_val], [0, max_val], color="#d97706", linestyle="--", linewidth=1.8, label="Ideal Fit (y = x)")
    ax.set_title("Actual vs Predicted Crop Yield (Test Set)")
    ax.set_xlabel("Actual Yield (kg/ha)")
    ax.set_ylabel("Predicted Yield (kg/ha)")
    ax.legend()
    ax.grid(alpha=0.25)
    fig.tight_layout()
    actual_pred_path = plots_dir / "actual_vs_predicted.png"
    fig.savefig(actual_pred_path)
    plt.close(fig)
    generated["actual_vs_predicted"] = str(actual_pred_path)

    residuals = y_test - preds
    fig, ax = plt.subplots(figsize=(7, 4.5), dpi=140)
    ax.hist(residuals, bins=40, color="#2b7a78", alpha=0.85, edgecolor="#ffffff")
    ax.axvline(0.0, color="#b91c1c", linestyle="--", linewidth=1.6, label="Zero Error")
    ax.set_title("Prediction Residual Error Distribution")
    ax.set_xlabel("Residual (Actual - Predicted kg/ha)")
    ax.set_ylabel("Frequency")
    ax.legend()
    ax.grid(alpha=0.25)
    fig.tight_layout()
    residuals_path = plots_dir / "residuals_distribution.png"
    fig.savefig(residuals_path)
    plt.close(fig)
    generated["residuals_distribution"] = str(residuals_path)

    if importances is not None and len(importances) == len(feature_names):
        top_n = min(12, len(feature_names))
        order = np.argsort(importances)[-top_n:]
        fig, ax = plt.subplots(figsize=(7.5, 5), dpi=140)
        labels = [feature_names[i].replace("num__", "").replace("cat__", "") for i in order]
        ax.barh(labels, importances[order], color="#1f3d2b")
        ax.set_title(f"Top {top_n} XGBoost Feature Importances")
        ax.set_xlabel("Relative Importance")
        ax.grid(axis="x", alpha=0.25)
        fig.tight_layout()
        fi_path = plots_dir / "feature_importance.png"
        fig.savefig(fi_path)
        plt.close(fig)
        generated["feature_importance"] = str(fi_path)

    return generated


def prepare_training_dataframe(data_path: str | Path | None = None) -> tuple[pd.DataFrame, list[str], list[str], dict]:
    source_path = Path(data_path) if data_path else (DEFAULT_RAW_DATASET if DEFAULT_RAW_DATASET.exists() else DEFAULT_CLEAN_DATASET)
    clean_info = validate_and_clean_csv(source_path, DEFAULT_CLEAN_DATASET)
    if clean_info.get("status") != "Completed":
        raise ValueError(clean_info.get("error", f"Failed to clean dataset at {source_path}"))

    df = pd.read_csv(DEFAULT_CLEAN_DATASET)
    df = map_to_canonical_frame(df)

    if TARGET_COLUMN not in df.columns:
        raise ValueError(f"Training dataset is missing required target column '{TARGET_COLUMN}'")

    num_cols = [c for c in NUMERIC_FEATURES if c in df.columns]
    cat_cols = [c for c in CATEGORICAL_FEATURES if c in df.columns]

    if not num_cols:
        raise ValueError("Training dataset has no supported numeric climate/agronomic feature columns")

    df = df[df[TARGET_COLUMN].notna() & (df[TARGET_COLUMN] >= 0)].copy()
    if len(df) < 10:
        raise ValueError("Training dataset must contain at least 10 valid rows after cleaning")

    return df, num_cols, cat_cols, clean_info


def train_yield_engine(
    data_path: str | Path | None = None,
    model_export_path: str | Path = DEFAULT_MODEL_PATH,
    metrics_export_path: str | Path = DEFAULT_METRICS_PATH,
) -> TrainingResult:
    df, num_cols, cat_cols, clean_info = prepare_training_dataframe(data_path)
    feature_columns = num_cols + cat_cols
    x = df[feature_columns]
    y = df[TARGET_COLUMN].to_numpy(dtype=float)

    stratify_col = None
    if "crop_name" in df.columns and df["crop_name"].value_counts().min() >= 2 and len(df) >= 50:
        stratify_col = df["crop_name"]

    test_size = 0.2 if len(df) >= 20 else 0.3
    x_train, x_test, y_train, y_test = train_test_split(
        x,
        y,
        test_size=test_size,
        random_state=42,
        stratify=stratify_col,
    )

    best_params = _tune_hyperparameters(x_train, y_train, num_cols, cat_cols)

    preprocessor = build_feature_preprocessor(num_cols, cat_cols)
    x_train_t = preprocessor.fit_transform(x_train)
    x_test_t = preprocessor.transform(x_test)

    regressor, model_type = _instantiate_regressor(best_params)
    regressor.fit(x_train_t, y_train)

    preds = np.clip(regressor.predict(x_test_t), 0.0, None)
    mae = float(mean_absolute_error(y_test, preds))
    mse = float(mean_squared_error(y_test, preds))
    rmse = float(np.sqrt(mse))
    r2 = float(r2_score(y_test, preds)) if len(y_test) > 1 else 0.0

    try:
        transformed_names = list(preprocessor.get_feature_names_out())
    except Exception:
        transformed_names = feature_columns
    importances = getattr(regressor, "feature_importances_", None)

    plots = _generate_evaluation_plots(y_test, preds, transformed_names, importances, PLOTS_DIR)

    feature_importance_summary: list[dict] = []
    if importances is not None and len(importances) == len(transformed_names):
        grouped: dict[str, float] = {col: 0.0 for col in feature_columns}
        for name, imp in zip(transformed_names, importances):
            raw_name = name.split("__", 1)[-1]
            matched = next((col for col in feature_columns if raw_name == col or raw_name.startswith(f"{col}_")), raw_name)
            grouped[matched] = grouped.get(matched, 0.0) + float(imp)
        feature_importance_summary = [
            {"feature": feat, "importance": round(val, 4)}
            for feat, val in sorted(grouped.items(), key=lambda item: item[1], reverse=True)
        ]

    sample_count = min(20, len(y_test))
    sample_comparison = []
    test_crops = x_test["crop_name"].tolist() if "crop_name" in x_test.columns else ["Crop"] * len(y_test)
    for i in range(sample_count):
        sample_comparison.append(
            {
                "crop": test_crops[i],
                "actual_yield_kg_per_ha": round(float(y_test[i]), 2),
                "predicted_yield_kg_per_ha": round(float(preds[i]), 2),
            }
        )

    model_version = "xgboost-v2.0.0"
    trained_at = datetime.now(timezone.utc).isoformat()
    metrics_payload = {
        "mae": round(mae, 4),
        "mse": round(mse, 4),
        "rmse": round(rmse, 4),
        "r2": round(r2, 4),
        "training_rows": int(len(x_train)),
        "test_rows": int(len(x_test)),
        "total_clean_rows": int(len(df)),
        "duplicates_removed": clean_info.get("duplicates_removed", 0),
        "model_type": model_type,
        "model_version": model_version,
        "best_params": best_params,
        "feature_columns": feature_columns,
        "numeric_features": num_cols,
        "categorical_features": cat_cols,
        "target_unit": "kg/ha",
        "dataset_source": DATASET_SOURCE_DOC,
        "trained_at": trained_at,
        "plots": plots,
        "feature_importance": feature_importance_summary,
        "sample_actual_vs_predicted": sample_comparison,
    }

    supported_crops = sorted(df["crop_name"].dropna().unique().tolist()) if "crop_name" in df.columns else []
    supported_regions = sorted(df["area_region"].dropna().unique().tolist()) if "area_region" in df.columns else []

    artifact = {
        "preprocessor": preprocessor,
        "model": regressor,
        "feature_columns": feature_columns,
        "numeric_features": num_cols,
        "categorical_features": cat_cols,
        "target_column": TARGET_COLUMN,
        "target_unit": "kg/ha",
        "model_type": model_type,
        "model_version": model_version,
        "dataset_source": DATASET_SOURCE_DOC,
        "supported_crops": supported_crops,
        "supported_regions": supported_regions,
        "metrics": metrics_payload,
    }

    for target_model_path in {Path(model_export_path), LEGACY_MODEL_PATH}:
        os.makedirs(target_model_path.parent, exist_ok=True)
        joblib.dump(artifact, target_model_path)

    for target_metrics_path in {Path(metrics_export_path), LEGACY_METRICS_PATH}:
        os.makedirs(target_metrics_path.parent, exist_ok=True)
        with open(target_metrics_path, "w", encoding="utf-8") as metrics_file:
            json.dump(metrics_payload, metrics_file, indent=2)

    return TrainingResult(
        model_path=str(model_export_path),
        metrics_path=str(metrics_export_path),
        mae=mae,
        mse=mse,
        rmse=rmse,
        r2=r2,
        training_rows=int(len(x_train)),
        test_rows=int(len(x_test)),
        model_type=model_type,
        model_version=model_version,
    )
