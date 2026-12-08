import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
DATASETS_DIR = BASE_DIR / "datasets"
TRAINED_MODELS_DIR = BASE_DIR / "trained_models"

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{(BASE_DIR / 'yieldsense_dev.db').as_posix()}")

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = int(os.getenv("ACCESS_TOKEN_EXPIRE_HOURS", "8"))

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
    if origin.strip()
]

DEFAULT_MODEL_PATH = Path(
    os.getenv(
        "YIELDSENSE_MODEL_PATH",
        str(TRAINED_MODELS_DIR / "crop_yield_model.joblib"),
    )
)
LEGACY_MODEL_PATH = DATA_DIR / "processed" / "crop_yield_model.pkl"
DEFAULT_METRICS_PATH = TRAINED_MODELS_DIR / "model_metrics.json"
LEGACY_METRICS_PATH = DATA_DIR / "processed" / "model_metrics.json"
