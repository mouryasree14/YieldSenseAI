from pathlib import Path

from app.core.config import DATA_DIR, DATASETS_DIR
from app.ml.preprocessing import map_to_canonical_frame, validate_and_clean_csv


def map_to_canonical(df):
    return map_to_canonical_frame(df)


def run_agri_preprocessing_pipeline(input_csv_path: str | Path, output_csv_path: str | Path) -> dict:
    return validate_and_clean_csv(input_csv_path, output_csv_path)


if __name__ == "__main__":
    source = DATASETS_DIR / "yield_df.csv"
    if not source.exists():
        source = DATA_DIR / "raw" / "CropYieldSample.csv"
    dest = DATA_DIR / "processed" / "crop_yield_clean.csv"
    result = run_agri_preprocessing_pipeline(source, dest)
    print("Preprocessing result:", result)
