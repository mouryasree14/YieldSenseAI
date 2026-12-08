import os
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


CROP_ALIASES = {
    "rice, paddy": "Rice",
    "rice": "Rice",
    "soybeans": "Soybean",
    "soybean": "Soybean",
    "maize": "Maize",
    "corn": "Maize",
    "wheat": "Wheat",
    "potatoes": "Potatoes",
    "potato": "Potatoes",
    "sorghum": "Sorghum",
    "cassava": "Cassava",
    "sweet potatoes": "Sweet potatoes",
    "plantains and others": "Plantains and others",
    "yams": "Yams",
    "cotton": "Cotton",
    "sugarcane": "Sugarcane",
    "groundnut": "Groundnut",
    "ragi": "Ragi",
}

NUMERIC_FEATURES = ["avg_temp", "average_rain_fall_mm_per_year", "pesticides_tonnes"]
CATEGORICAL_FEATURES = ["crop_name", "area_region"]
TARGET_COLUMN = "yield_kg_per_ha"


def normalize_crop_name(name: str | None) -> str:
    if not name or not str(name).strip():
        return "Rice"
    cleaned = str(name).strip()
    return CROP_ALIASES.get(cleaned.lower(), cleaned)


def map_to_canonical_frame(df: pd.DataFrame) -> pd.DataFrame:
    df_work = df.copy()
    if "Unnamed: 0" in df_work.columns:
        df_work = df_work.drop(columns=["Unnamed: 0"])

    rename_candidates = {
        "avg_temp": ["avg_temp", "Temperature_C", "temperature", "average_temperature"],
        "average_rain_fall_mm_per_year": ["average_rain_fall_mm_per_year", "Rainfall_mm", "rainfall", "rainfall_mm"],
        "ph": ["ph", "Soil_pH", "soil_ph", "ph_value"],
        "crop_name": ["crop_name", "Item", "Crop", "crop"],
        "area_region": ["area_region", "Area", "State", "region", "country"],
        "pesticides_tonnes": ["pesticides_tonnes", "Pesticides_Tonnes", "pesticides"],
        "nitrogen": ["nitrogen", "Nitrogen", "N"],
        "phosphorus": ["phosphorus", "Phosphorus", "P"],
        "potassium": ["potassium", "Potassium", "K"],
        "organic_matter": ["organic_matter", "Organic_Matter"],
    }

    col_map: dict[str, str] = {}
    for canonical, candidates in rename_candidates.items():
        if canonical in df_work.columns:
            continue
        found = next((c for c in candidates if c in df_work.columns), None)
        if found:
            col_map[found] = canonical

    df_mapped = df_work.rename(columns=col_map).copy()

    target_candidates = [TARGET_COLUMN, "hg/ha_yield", "Yield_Tons", "yield_amount"]
    target_col = next((c for c in target_candidates if c in df_mapped.columns), None)
    if target_col is not None:
        y = pd.to_numeric(df_mapped[target_col], errors="coerce")
        if target_col == "hg/ha_yield":
            df_mapped[TARGET_COLUMN] = y / 10.0
        elif target_col == "Yield_Tons":
            area_col = next((c for c in ["Area_Hectares", "area", "area_cultivated"] if c in df_mapped.columns), None)
            if area_col:
                areas = pd.to_numeric(df_mapped[area_col], errors="coerce").replace(0, np.nan)
                df_mapped[TARGET_COLUMN] = (y / areas) * 1000.0
            else:
                df_mapped[TARGET_COLUMN] = y * 1000.0
        else:
            df_mapped[TARGET_COLUMN] = y

        if target_col != TARGET_COLUMN:
            df_mapped = df_mapped.drop(columns=[target_col])

    if "crop_name" in df_mapped.columns:
        df_mapped["crop_name"] = df_mapped["crop_name"].astype(str).map(normalize_crop_name)
    if "area_region" in df_mapped.columns:
        df_mapped["area_region"] = df_mapped["area_region"].fillna("Unknown").astype(str).str.strip()

    return df_mapped


def validate_and_clean_csv(input_csv_path: str | Path, output_csv_path: str | Path) -> dict:
    input_path = Path(input_csv_path)
    output_path = Path(output_csv_path)
    if not input_path.exists():
        return {"status": "Failed", "error": "Raw file not found"}

    try:
        df = pd.read_csv(input_path)
        if df.empty or len(df.columns) == 0:
            return {"status": "Failed", "error": "CSV file is empty or has no header columns"}

        initial_row_count = len(df)
        initial_missing_count = int(df.isnull().sum().sum())
        original_columns = list(df.columns)

        df_work = df.drop(columns=["Unnamed: 0"]) if "Unnamed: 0" in df.columns else df.copy()
        duplicates_removed = int(df_work.duplicated().sum())
        df_work = df_work.drop_duplicates().copy()

        df_clean = map_to_canonical_frame(df_work)

        required_any = {"avg_temp", "average_rain_fall_mm_per_year"}
        present_required = required_any.intersection(set(df_clean.columns))
        if not present_required:
            return {
                "status": "Failed",
                "error": (
                    "CSV is missing recognizable weather/climate columns. "
                    "Expected at least temperature (avg_temp / Temperature_C) or rainfall "
                    "(average_rain_fall_mm_per_year / Rainfall_mm)."
                ),
            }

        numeric_candidates = [
            col
            for col in [
                "avg_temp",
                "average_rain_fall_mm_per_year",
                "ph",
                "pesticides_tonnes",
                "nitrogen",
                "phosphorus",
                "potassium",
                "organic_matter",
                TARGET_COLUMN,
            ]
            if col in df_clean.columns
        ]

        for col in numeric_candidates:
            df_clean[col] = pd.to_numeric(df_clean[col], errors="coerce")
            if col == TARGET_COLUMN:
                df_clean = df_clean[df_clean[col].notna()]
                continue
            if df_clean[col].isnull().sum() > 0:
                median_val = df_clean[col].median()
                if pd.isna(median_val):
                    return {"status": "Failed", "error": f"Column '{col}' contains no usable numeric values"}
                df_clean[col] = df_clean[col].fillna(median_val)

        for col in ["average_rain_fall_mm_per_year", "pesticides_tonnes", "nitrogen", "phosphorus", "potassium", "organic_matter", TARGET_COLUMN]:
            if col in df_clean.columns:
                df_clean = df_clean[df_clean[col] >= 0]

        if "ph" in df_clean.columns:
            df_clean = df_clean[(df_clean["ph"] >= 0) & (df_clean["ph"] <= 14)]

        if df_clean.empty:
            return {"status": "Failed", "error": "No valid rows remain after data cleaning and validation"}

        os.makedirs(output_path.parent, exist_ok=True)
        df_clean.to_csv(output_path, index=False)

        invalid_rows_removed = max(0, initial_row_count - duplicates_removed - len(df_clean))
        return {
            "status": "Completed",
            "row_count": int(len(df_clean)),
            "initial_row_count": int(initial_row_count),
            "missing_values": initial_missing_count,
            "duplicates_removed": duplicates_removed,
            "invalid_rows_removed": int(invalid_rows_removed),
            "columns_found": ", ".join(original_columns),
            "canonical_columns": list(df_clean.columns),
        }
    except Exception as exc:
        return {
            "status": "Failed",
            "row_count": 0,
            "missing_values": 0,
            "duplicates_removed": 0,
            "columns_found": "",
            "error": str(exc),
        }


def build_feature_preprocessor(
    numeric_features: list[str] | None = None,
    categorical_features: list[str] | None = None,
) -> ColumnTransformer:
    num_cols = numeric_features if numeric_features is not None else NUMERIC_FEATURES
    cat_cols = categorical_features if categorical_features is not None else CATEGORICAL_FEATURES

    transformers = []
    if num_cols:
        num_pipe = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
            ]
        )
        transformers.append(("num", num_pipe, num_cols))

    if cat_cols:
        cat_pipe = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="constant", fill_value="Unknown")),
                ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
            ]
        )
        transformers.append(("cat", cat_pipe, cat_cols))

    return ColumnTransformer(transformers=transformers, remainder="drop")
