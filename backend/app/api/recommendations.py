import json
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_farm_access
from app.database.orm_models import Farm, Recommendation, RiskAssessment, YieldRecord
from app.database.session import get_db
from app.schemas.domain import FarmAnalyticsRequest
from app.services.intelligence_service import generate_recommendations_and_risks

router = APIRouter(prefix="/api/v1", tags=["Recommendations & Risk Assessment"])


@router.post("/analytics/recommendations")
def generate_farm_insights(
    payload: FarmAnalyticsRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = int(current_user["sub"])
    if payload.farm_id is not None:
        require_farm_access(payload.farm_id, current_user, db)

    historical_avg = payload.historical_avg_yield
    if historical_avg is None:
        q = db.query(YieldRecord).join(Farm, YieldRecord.farm_id == Farm.id)
        if payload.farm_id is not None:
            q = q.filter(YieldRecord.farm_id == payload.farm_id)
        elif current_user.get("role") not in {"Admin", "Agriculture Expert"}:
            q = q.filter(Farm.user_id == user_id)
        q = q.filter(YieldRecord.crop_name.ilike(f"%{payload.crop_type}%"))
        rows = q.all()
        if rows:
            historical_avg = round(sum(r.yield_amount for r in rows) / len(rows), 2)

    return generate_recommendations_and_risks(
        crop_type=payload.crop_type,
        avg_temp=payload.avg_temp,
        rainfall=payload.rainfall,
        soil_ph=payload.soil_ph,
        nitrogen=payload.nitrogen,
        phosphorus=payload.phosphorus,
        potassium=payload.potassium,
        humidity=payload.humidity or 65.0,
        soil_type=payload.soil_type or "Loamy",
        predicted_yield=payload.predicted_yield,
        historical_avg_yield=historical_avg,
        user_id=user_id,
        farm_id=payload.farm_id,
        prediction_id=payload.prediction_id,
        db=db,
    )


@router.get("/recommendations")
def list_recommendations(
    farm_id: int | None = None,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = int(current_user["sub"])
    q = db.query(Recommendation)
    if farm_id is not None:
        require_farm_access(farm_id, current_user, db)
        q = q.filter(Recommendation.farm_id == farm_id)
    elif current_user.get("role") not in {"Admin", "Agriculture Expert"}:
        q = q.filter(Recommendation.user_id == user_id)
    rows = q.order_by(Recommendation.created_at.desc()).limit(50).all()
    return [
        {
            "id": r.id,
            "farm_id": r.farm_id,
            "prediction_id": r.prediction_id,
            "crop_name": r.crop_name,
            "category": r.category,
            "title": r.title,
            "message": r.message,
            "evidence_basis": r.evidence_basis,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@router.get("/risk-assessments")
def list_risk_assessments(
    farm_id: int | None = None,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = int(current_user["sub"])
    q = db.query(RiskAssessment)
    if farm_id is not None:
        require_farm_access(farm_id, current_user, db)
        q = q.filter(RiskAssessment.farm_id == farm_id)
    elif current_user.get("role") not in {"Admin", "Agriculture Expert"}:
        q = q.filter(RiskAssessment.user_id == user_id)
    rows = q.order_by(RiskAssessment.created_at.desc()).limit(50).all()
    result = []
    for r in rows:
        factors = []
        mitigations = []
        try:
            factors = json.loads(r.contributing_factors) if r.contributing_factors else []
        except Exception:
            pass
        try:
            mitigations = json.loads(r.mitigation_measures) if r.mitigation_measures else []
        except Exception:
            pass
        result.append(
            {
                "id": r.id,
                "farm_id": r.farm_id,
                "prediction_id": r.prediction_id,
                "crop_name": r.crop_name,
                "overall_risk_level": r.overall_risk_level,
                "risk_category": r.risk_category,
                "description": r.description,
                "contributing_factors": factors,
                "mitigation_measures": mitigations,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
        )
    return result
