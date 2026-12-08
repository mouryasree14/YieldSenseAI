from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api import (
    analytics,
    auth,
    crops,
    datasets,
    farms,
    predictions,
    profile,
    recommendations,
    reports,
    soils,
    users,
    weather,
    yields,
)
from app.core.config import CORS_ORIGINS, DATA_DIR, DATASETS_DIR, TRAINED_MODELS_DIR
from app.database.init_db import initialize_database
from app.database.session import get_db
from app.ml_service import ModelUnavailableError, load_model_artifact


@asynccontextmanager
async def lifespan(_app: FastAPI):
    initialize_database()
    (DATA_DIR / "raw").mkdir(parents=True, exist_ok=True)
    (DATA_DIR / "processed").mkdir(parents=True, exist_ok=True)
    DATASETS_DIR.mkdir(parents=True, exist_ok=True)
    TRAINED_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(
    title="YieldSense AI Core Services",
    description="Production-oriented AI crop yield prediction, agricultural analytics, and decision-support API.",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router_module in (
    auth,
    profile,
    farms,
    crops,
    soils,
    weather,
    yields,
    datasets,
    predictions,
    analytics,
    recommendations,
    reports,
    users,
):
    app.include_router(router_module.router)


@app.get("/api/v1/health")
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        database_status = "ready"
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Database unavailable: {exc}") from exc

    model_status = "ready"
    model_type = None
    model_version = None
    try:
        artifact = load_model_artifact()
        model_type = artifact.get("model_type", artifact["model"].__class__.__name__)
        model_version = artifact.get("model_version")
    except ModelUnavailableError:
        model_status = "missing"

    return {
        "status": "healthy",
        "service": "YieldSense AI Core Platform",
        "database_status": database_status,
        "model_status": model_status,
        "model_type": model_type,
        "model_version": model_version,
    }
