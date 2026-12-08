import io
from datetime import datetime, timezone

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_farm_access
from app.database.orm_models import (
    CropRecord,
    Farm,
    FarmerProfile,
    PredictionLog,
    Recommendation,
    RiskAssessment,
    SoilRecord,
    WeatherRecord,
    YieldRecord,
)
from app.database.session import get_db

router = APIRouter(prefix="/api/v1/reports", tags=["Reports & Export"])


def _prediction_dict(p: PredictionLog) -> dict:
    return {
        "id": p.id,
        "user_id": p.user_id,
        "farm_id": p.farm_id,
        "crop_name": p.crop_name,
        "area_region": p.area_region,
        "soil_type": p.soil_type,
        "cultivated_area": p.cultivated_area,
        "avg_temp": p.avg_temp,
        "rainfall": p.rainfall,
        "humidity": p.humidity,
        "soil_ph": p.soil_ph,
        "nitrogen": p.nitrogen,
        "phosphorus": p.phosphorus,
        "potassium": p.potassium,
        "predicted_yield": p.predicted_yield,
        "prediction_unit": p.prediction_unit or "kg/ha",
        "confidence_score": p.confidence_score,
        "model_version": p.model_version,
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }


def _build_pdf_bytes(
    *,
    title: str,
    user_email: str,
    profile: FarmerProfile | None,
    farms: list[Farm],
    crops: list[CropRecord],
    soils: list[SoilRecord],
    weather: list[WeatherRecord],
    yields: list[YieldRecord],
    predictions: list[PredictionLog],
    recommendations: list[Recommendation],
    risks: list[RiskAssessment],
) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()
    heading = ParagraphStyle("YSHeading", parent=styles["Heading2"], textColor=colors.HexColor("#1f3d2b"), spaceBefore=12, spaceAfter=6)
    sub = ParagraphStyle("YSSub", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#4b5563"))
    body = styles["Normal"]

    story = [
        Paragraph(f"<b>YieldSense AI</b> — {title}", ParagraphStyle("YSTitle", parent=styles["Title"], textColor=colors.HexColor("#1f3d2b"), fontSize=18)),
        Paragraph(f"Account: {user_email} | Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}", sub),
        Spacer(1, 10),
    ]

    # Farmer Information
    story.append(Paragraph("1. Farmer Information", heading))
    if profile:
        story.append(Paragraph(
            f"Name: {profile.full_name or 'N/A'} | Phone: {profile.phone or 'N/A'} | "
            f"Region: {profile.region or 'N/A'} | Experience: {profile.experience_years or 0} yrs",
            body,
        ))
    else:
        story.append(Paragraph("Farmer profile not yet completed.", sub))

    # Farm Information
    story.append(Paragraph("2. Registered Farms", heading))
    if farms:
        farm_rows = [["Farm Name", "Location", "Size (ha)", "Soil Type", "Irrigation"]]
        for f in farms[:10]:
            farm_rows.append([
                f.farm_name,
                f.location or f"{f.latitude:.2f}, {f.longitude:.2f}",
                f"{f.farm_size}",
                f.soil_type or "-",
                f.irrigation_type or "-",
            ])
        t = Table(farm_rows, hAlign="LEFT")
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3d2b")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f7ef")]),
        ]))
        story.append(t)
    else:
        story.append(Paragraph("No farms registered.", sub))

    # Crop Details
    story.append(Paragraph("3. Crop Records", heading))
    if crops:
        crop_rows = [["Crop", "Variety", "Season", "Area (ha)", "Expected", "Actual"]]
        for c in crops[:10]:
            actual = c.actual_production if c.actual_production is not None else c.production_amount
            crop_rows.append([
                c.crop_name,
                c.variety or "-",
                c.season or "-",
                f"{c.area_cultivated}",
                f"{c.expected_production}" if c.expected_production is not None else "-",
                f"{actual}" if actual is not None else "-",
            ])
        t = Table(crop_rows, hAlign="LEFT")
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3d2b")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ]))
        story.append(t)
    else:
        story.append(Paragraph("No crop records logged.", sub))

    # Soil & Weather Summary
    story.append(Paragraph("4. Soil & Weather Information", heading))
    if soils:
        latest_soil = soils[0]
        story.append(Paragraph(
            f"Latest Soil Test: Type={latest_soil.soil_type or 'N/A'}, pH={latest_soil.ph_value}, "
            f"N={latest_soil.nitrogen or 0}, P={latest_soil.phosphorus or 0}, K={latest_soil.potassium or 0}, "
            f"Fertility={latest_soil.fertility_level or 'N/A'}",
            body,
        ))
    else:
        story.append(Paragraph("No soil records logged.", sub))

    if weather:
        latest_w = weather[0]
        story.append(Paragraph(
            f"Latest Weather ({latest_w.data_source or 'measured'}): Temp={latest_w.average_temperature or '-'} C, "
            f"Rainfall={latest_w.rainfall or '-'} mm, Humidity={latest_w.humidity or '-'}%, Condition={latest_w.climate_condition or '-'}",
            body,
        ))
    else:
        story.append(Paragraph("No weather records logged.", sub))

    # Predicted Yield & Historical Comparison
    story.append(Paragraph("5. Predicted Yield & Historical Comparison", heading))
    if predictions:
        pred_rows = [["Crop", "Region", "Temp (C)", "Rain (mm)", "Predicted (kg/ha)", "Confidence", "Model"]]
        for p in predictions[:8]:
            pred_rows.append([
                p.crop_name or "-",
                p.area_region or "-",
                f"{p.avg_temp}" if p.avg_temp is not None else "-",
                f"{p.rainfall}" if p.rainfall is not None else "-",
                f"{p.predicted_yield}" if p.predicted_yield is not None else "-",
                f"{p.confidence_score}%" if p.confidence_score is not None else "-",
                p.model_version or "XGBRegressor",
            ])
        t = Table(pred_rows, hAlign="LEFT")
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2b7a78")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ]))
        story.append(t)
    else:
        story.append(Paragraph("No yield predictions generated yet.", sub))

    if yields:
        avg_hist = sum(y.yield_amount for y in yields) / len(yields)
        story.append(Spacer(1, 6))
        story.append(Paragraph(f"Historical Yield Records: {len(yields)} entries | Historical Average: {avg_hist:.2f} kg/ha", body))

    # Recommendations
    story.append(Paragraph("6. Agricultural Recommendations", heading))
    if recommendations:
        for r in recommendations[:6]:
            story.append(Paragraph(f"• <b>[{r.category}] {r.title}:</b> {r.message}", body))
    else:
        story.append(Paragraph("No recommendations saved yet. Run a prediction or recommendation analysis to populate.", sub))

    # Risk Assessment
    story.append(Paragraph("7. Agricultural Risk Assessment", heading))
    if risks:
        for rk in risks[:6]:
            story.append(Paragraph(
                f"• <b>{rk.risk_category} (Level: {rk.overall_risk_level}):</b> {rk.description}",
                body,
            ))
    else:
        story.append(Paragraph("No risk assessments logged yet.", sub))

    doc.build(story)
    return buffer.getvalue()


@router.get("/predictions")
def get_prediction_logs(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    user_id = int(current_user["sub"])
    if current_user.get("role") == "Admin":
        rows = db.query(PredictionLog).order_by(PredictionLog.created_at.desc()).all()
    else:
        rows = db.query(PredictionLog).filter(PredictionLog.user_id == user_id).order_by(PredictionLog.created_at.desc()).all()
    return [_prediction_dict(r) for r in rows]


@router.get("/export-csv")
def export_prediction_logs_csv(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        logs = get_prediction_logs(current_user, db)
        df = pd.DataFrame(logs)
        if df.empty:
            df = pd.DataFrame(
                columns=[
                    "id", "user_id", "farm_id", "crop_name", "area_region", "avg_temp", "rainfall",
                    "soil_ph", "nitrogen", "phosphorus", "potassium", "predicted_yield",
                    "prediction_unit", "confidence_score", "model_version", "created_at",
                ]
            )
        stream = io.StringIO()
        df.to_csv(stream, index=False)
        response = StreamingResponse(iter([stream.getvalue()]), media_type="text/csv")
        response.headers["Content-Disposition"] = "attachment; filename=yield_predictions_report.csv"
        return response
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to generate CSV export: {exc}") from exc


@router.get("/farms/{farm_id}/export-csv")
def export_farm_report_csv(
    farm_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    farm = require_farm_access(farm_id, current_user, db)
    crops = db.query(CropRecord).filter(CropRecord.farm_id == farm_id).order_by(CropRecord.created_at.desc()).all()
    soils = db.query(SoilRecord).filter(SoilRecord.farm_id == farm_id).order_by(SoilRecord.created_at.desc()).all()
    weather = db.query(WeatherRecord).filter(WeatherRecord.farm_id == farm_id).order_by(WeatherRecord.created_at.desc()).all()
    historical = db.query(YieldRecord).filter(YieldRecord.farm_id == farm_id).order_by(YieldRecord.year.desc()).all()

    rows = [
        {
            "section": "farm",
            "id": farm.id,
            "name": farm.farm_name,
            "location": farm.location,
            "farm_size_ha": farm.farm_size,
            "soil_type": farm.soil_type,
        }
    ]
    for c in crops:
        rows.append({"section": "crop", "id": c.id, "crop_name": c.crop_name, "season": c.season, "area_cultivated": c.area_cultivated, "actual_production": c.actual_production or c.production_amount})
    for s in soils:
        rows.append({"section": "soil", "id": s.id, "ph_value": s.ph_value, "nitrogen": s.nitrogen, "phosphorus": s.phosphorus, "potassium": s.potassium})
    for w in weather:
        rows.append({"section": "weather", "id": w.id, "average_temperature": w.average_temperature, "rainfall": w.rainfall, "humidity": w.humidity, "data_source": w.data_source})
    for h in historical:
        rows.append({"section": "historical_yield", "id": h.id, "year": h.year, "crop_name": h.crop_name, "yield_amount": h.yield_amount})

    stream = io.StringIO()
    pd.DataFrame(rows).to_csv(stream, index=False)
    response = StreamingResponse(iter([stream.getvalue()]), media_type="text/csv")
    response.headers["Content-Disposition"] = f"attachment; filename=farm_{farm_id}_report.csv"
    return response


@router.get("/export-pdf")
def export_full_pdf_report(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    user_id = int(current_user["sub"])
    is_privileged = current_user.get("role") in {"Admin", "Agriculture Expert"}
    profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == user_id).first()

    farms = db.query(Farm).all() if is_privileged else db.query(Farm).filter(Farm.user_id == user_id).all()
    farm_ids = [f.id for f in farms]
    crops = db.query(CropRecord).filter(CropRecord.farm_id.in_(farm_ids)).all() if farm_ids else []
    soils = db.query(SoilRecord).filter(SoilRecord.farm_id.in_(farm_ids)).order_by(SoilRecord.created_at.desc()).all() if farm_ids else []
    weather = db.query(WeatherRecord).filter(WeatherRecord.farm_id.in_(farm_ids)).order_by(WeatherRecord.created_at.desc()).all() if farm_ids else []
    yields = db.query(YieldRecord).filter(YieldRecord.farm_id.in_(farm_ids)).order_by(YieldRecord.year.desc()).all() if farm_ids else []
    predictions = db.query(PredictionLog).filter(PredictionLog.user_id == user_id).order_by(PredictionLog.created_at.desc()).all()
    recommendations = db.query(Recommendation).filter(Recommendation.user_id == user_id).order_by(Recommendation.created_at.desc()).all()
    risks = db.query(RiskAssessment).filter(RiskAssessment.user_id == user_id).order_by(RiskAssessment.created_at.desc()).all()

    pdf_bytes = _build_pdf_bytes(
        title="Agricultural Decision Support Report",
        user_email=current_user["email"],
        profile=profile,
        farms=farms,
        crops=crops,
        soils=soils,
        weather=weather,
        yields=yields,
        predictions=predictions,
        recommendations=recommendations,
        risks=risks,
    )
    response = StreamingResponse(iter([pdf_bytes]), media_type="application/pdf")
    response.headers["Content-Disposition"] = "attachment; filename=yieldsense_agricultural_report.pdf"
    return response


@router.get("/farms/{farm_id}/export-pdf")
def export_farm_pdf_report(
    farm_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    farm = require_farm_access(farm_id, current_user, db)
    profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == farm.user_id).first()
    crops = db.query(CropRecord).filter(CropRecord.farm_id == farm_id).all()
    soils = db.query(SoilRecord).filter(SoilRecord.farm_id == farm_id).order_by(SoilRecord.created_at.desc()).all()
    weather = db.query(WeatherRecord).filter(WeatherRecord.farm_id == farm_id).order_by(WeatherRecord.created_at.desc()).all()
    yields = db.query(YieldRecord).filter(YieldRecord.farm_id == farm_id).order_by(YieldRecord.year.desc()).all()
    predictions = db.query(PredictionLog).filter(PredictionLog.farm_id == farm_id).order_by(PredictionLog.created_at.desc()).all()
    recommendations = db.query(Recommendation).filter(Recommendation.farm_id == farm_id).order_by(Recommendation.created_at.desc()).all()
    risks = db.query(RiskAssessment).filter(RiskAssessment.farm_id == farm_id).order_by(RiskAssessment.created_at.desc()).all()

    pdf_bytes = _build_pdf_bytes(
        title=f"Farm Report: {farm.farm_name}",
        user_email=current_user["email"],
        profile=profile,
        farms=[farm],
        crops=crops,
        soils=soils,
        weather=weather,
        yields=yields,
        predictions=predictions,
        recommendations=recommendations,
        risks=risks,
    )
    response = StreamingResponse(iter([pdf_bytes]), media_type="application/pdf")
    response.headers["Content-Disposition"] = f"attachment; filename=farm_{farm_id}_report.pdf"
    return response
