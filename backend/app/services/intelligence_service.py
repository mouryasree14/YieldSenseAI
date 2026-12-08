import json
from sqlalchemy.orm import Session

from app.database.orm_models import Recommendation, RiskAssessment


def generate_recommendations_and_risks(
    *,
    crop_type: str,
    avg_temp: float,
    rainfall: float,
    soil_ph: float,
    nitrogen: float,
    phosphorus: float,
    potassium: float,
    humidity: float = 65.0,
    soil_type: str = "Loamy",
    predicted_yield: float | None = None,
    historical_avg_yield: float | None = None,
    user_id: int | None = None,
    farm_id: int | None = None,
    prediction_id: int | None = None,
    db: Session | None = None,
) -> dict:
    recommendations: list[dict] = []
    risks: list[dict] = []

    # 1. Soil pH & Nutrient Recommendations (threshold-based, evidence-cited)
    if soil_ph < 5.8:
        recommendations.append(
            {
                "category": "Soil Condition",
                "title": "Correct Acidic Soil pH",
                "message": f"Measured soil pH ({soil_ph}) is acidic (< 5.8). Apply agricultural lime based on soil buffer pH testing to move toward 6.0-7.0.",
                "evidence_basis": f"soil_ph={soil_ph}",
            }
        )
        risks.append(
            {
                "type": "Acidic Soil Stress",
                "risk_category": "Soil Condition",
                "severity": "Medium" if soil_ph >= 5.2 else "High",
                "description": f"Soil pH {soil_ph} restricts phosphorus availability and root nutrient uptake.",
                "contributing_factors": [f"Low soil pH ({soil_ph})", f"Soil type: {soil_type}"],
                "mitigation_measures": [
                    "Apply agricultural lime prior to sowing",
                    "Incorporate organic compost to buffer pH fluctuations",
                ],
                "advice": "Apply agricultural lime and retest soil pH before main fertilization.",
            }
        )
    elif soil_ph > 7.8:
        recommendations.append(
            {
                "category": "Soil Condition",
                "title": "Manage Alkaline Soil pH",
                "message": f"Measured soil pH ({soil_ph}) is alkaline (> 7.8). Incorporate organic matter or elemental sulfur to improve micronutrient availability.",
                "evidence_basis": f"soil_ph={soil_ph}",
            }
        )
        risks.append(
            {
                "type": "Alkaline Soil Imbalance",
                "risk_category": "Soil Condition",
                "severity": "Medium",
                "description": f"Elevated pH ({soil_ph}) can reduce iron and zinc uptake.",
                "contributing_factors": [f"High soil pH ({soil_ph})"],
                "mitigation_measures": [
                    "Add composted organic matter and gypsum/elemental sulfur as guided by soil lab test",
                ],
                "advice": "Use organic amendments and monitor foliar micronutrient status.",
            }
        )
    else:
        recommendations.append(
            {
                "category": "Soil Condition",
                "title": "Maintain Balanced Soil pH",
                "message": f"Soil pH ({soil_ph}) lies in the generally favorable 5.8-7.8 band for {crop_type}. Maintain organic matter through residue return.",
                "evidence_basis": f"soil_ph={soil_ph}",
            }
        )

    if nitrogen < 50:
        recommendations.append(
            {
                "category": "Nutrient Management",
                "title": "Address Nitrogen Deficit",
                "message": f"Available Nitrogen ({nitrogen}) is below 50. Split-apply nitrogen fertilizer (e.g., Urea or balanced NPK) aligned with vegetative growth stages.",
                "evidence_basis": f"nitrogen={nitrogen}",
            }
        )
    if phosphorus < 25:
        recommendations.append(
            {
                "category": "Nutrient Management",
                "title": "Supplement Phosphorus",
                "message": f"Phosphorus ({phosphorus}) is below 25. Place phosphorus near the root zone during sowing to support early root development.",
                "evidence_basis": f"phosphorus={phosphorus}",
            }
        )
    if potassium < 25:
        recommendations.append(
            {
                "category": "Nutrient Management",
                "title": "Supplement Potassium",
                "message": f"Potassium ({potassium}) is below 25. Apply a soil-test-guided potash source to support water regulation and grain/tuber filling.",
                "evidence_basis": f"potassium={potassium}",
            }
        )

    # 2. Irrigation & Rainfall Risk & Guidance
    if rainfall < 350:
        recommendations.append(
            {
                "category": "Irrigation",
                "title": "Supplemental Irrigation Required",
                "message": f"Annual/seasonal rainfall ({rainfall} mm) is low for {crop_type}. Schedule drip or furrow irrigation based on soil moisture checks.",
                "evidence_basis": f"rainfall={rainfall} mm",
            }
        )
        risks.append(
            {
                "type": "Drought Stress",
                "risk_category": "Insufficient Rainfall",
                "severity": "High" if rainfall < 200 else "Medium",
                "description": f"Low precipitation ({rainfall} mm) increases moisture-deficit stress during flowering and grain filling.",
                "contributing_factors": [f"Rainfall={rainfall} mm", f"Temperature={avg_temp} °C"],
                "mitigation_measures": [
                    "Use drip irrigation during early morning/evening to minimize evaporation",
                    "Apply surface mulching to conserve soil moisture",
                ],
                "advice": "Critical low-rainfall signal; schedule supplemental irrigation and apply mulch.",
            }
        )
    elif rainfall > 1500:
        recommendations.append(
            {
                "category": "Drainage & Disease Prevention",
                "title": "Improve Field Drainage",
                "message": f"High rainfall ({rainfall} mm) increases waterlogging risk. Clear surface drainage channels and monitor for fungal pressure.",
                "evidence_basis": f"rainfall={rainfall} mm, humidity={humidity}%",
            }
        )
        risks.append(
            {
                "type": "Excess Rainfall / Waterlogging",
                "risk_category": "Excessive Rainfall",
                "severity": "High" if rainfall > 2200 else "Medium",
                "description": f"Precipitation ({rainfall} mm) exceeds typical drainage capacity and may cause root hypoxia or nutrient leaching.",
                "contributing_factors": [f"Rainfall={rainfall} mm", f"Soil type: {soil_type}"],
                "mitigation_measures": [
                    "Maintain open drainage furrows and raised beds where appropriate",
                    "Avoid heavy fertilizer application right before peak rain events",
                ],
                "advice": "Ensure field drainage paths are clear and scout for root rot.",
            }
        )

    # 3. Temperature & Weather Guidance
    if avg_temp > 34:
        recommendations.append(
            {
                "category": "Weather Adaptation",
                "title": "Heat Stress Mitigation",
                "message": f"Average temperature ({avg_temp} °C) is elevated (> 34 °C). Irrigate during cooler hours and monitor evapotranspiration.",
                "evidence_basis": f"avg_temp={avg_temp} °C",
            }
        )
        risks.append(
            {
                "type": "Heat Stress",
                "risk_category": "Unfavorable Weather",
                "severity": "High" if avg_temp > 36 else "Medium",
                "description": f"High temperature ({avg_temp} °C) can accelerate moisture loss and reduce pollination efficiency.",
                "contributing_factors": [f"Temperature={avg_temp} °C", f"Humidity={humidity}%"],
                "mitigation_measures": [
                    "Shift irrigation to early morning",
                    "Use mulching or heat-tolerant varieties next cycle",
                ],
                "advice": "Monitor crop canopy temperature and irrigate during cooler hours.",
            }
        )
    elif avg_temp < 15:
        recommendations.append(
            {
                "category": "Weather Adaptation",
                "title": "Cool Weather Crop Guidance",
                "message": f"Cool temperature ({avg_temp} °C) favors temperate/Rabi crops (such as Wheat or Potatoes) over warm-season crops.",
                "evidence_basis": f"avg_temp={avg_temp} °C, crop={crop_type}",
            }
        )
        risks.append(
            {
                "type": "Cold Stress",
                "risk_category": "Unfavorable Weather",
                "severity": "Medium",
                "description": f"Low temperature ({avg_temp} °C) can slow germination and vegetative growth for warm-season crops.",
                "contributing_factors": [f"Temperature={avg_temp} °C", f"Crop={crop_type}"],
                "mitigation_measures": [
                    "Avoid over-irrigation during cold spells",
                    "Consider cold-tolerant cultivars or adjusted sowing dates",
                ],
                "advice": "Monitor frost/cold conditions and avoid excessive irrigation.",
            }
        )

    # 4. Crop Suitability & Productivity Comparison Guidance
    crop_lower = crop_type.lower()
    if "rice" in crop_lower and rainfall < 600:
        recommendations.append(
            {
                "category": "Crop Suitability",
                "title": "Evaluate Water Availability for Rice",
                "message": f"Rice typically demands substantial water; observed rainfall ({rainfall} mm) requires reliable supplemental irrigation or considering lower-water crops like Sorghum/Maize.",
                "evidence_basis": f"crop={crop_type}, rainfall={rainfall} mm",
            }
        )
    elif "wheat" in crop_lower and avg_temp > 29:
        recommendations.append(
            {
                "category": "Crop Suitability",
                "title": "High Temperature Caution for Wheat",
                "message": f"Average temperature ({avg_temp} °C) is warm for Wheat; earlier sowing or heat-tolerant varieties can protect grain filling.",
                "evidence_basis": f"crop={crop_type}, avg_temp={avg_temp} °C",
            }
        )

    if predicted_yield is not None and historical_avg_yield is not None and historical_avg_yield > 0:
        diff_pct = round(((predicted_yield - historical_avg_yield) / historical_avg_yield) * 100.0, 1)
        if diff_pct < -10:
            recommendations.append(
                {
                    "category": "Productivity Improvement",
                    "title": "Forecast Below Historical Average",
                    "message": f"Predicted yield ({predicted_yield:.1f} kg/ha) is {abs(diff_pct)}% below your historical average ({historical_avg_yield:.1f} kg/ha). Review NPK inputs and irrigation timing.",
                    "evidence_basis": f"predicted={predicted_yield}, historical_avg={historical_avg_yield}",
                }
            )
            risks.append(
                {
                    "type": "Productivity Reduction Risk",
                    "risk_category": "Productivity Reduction",
                    "severity": "Medium" if diff_pct > -25 else "High",
                    "description": f"Forecast yield is {abs(diff_pct)}% lower than recorded farm historical baseline.",
                    "contributing_factors": [
                        f"Predicted={predicted_yield:.1f} kg/ha",
                        f"Historical Avg={historical_avg_yield:.1f} kg/ha",
                    ],
                    "mitigation_measures": [
                        "Audit soil nutrient deficits and split-apply fertilizer",
                        "Verify irrigation schedule against local weather patterns",
                    ],
                    "advice": "Compare soil and rainfall inputs against prior high-yield seasons.",
                }
            )
        elif diff_pct > 10:
            recommendations.append(
                {
                    "category": "Productivity Improvement",
                    "title": "Favorable Yield Outlook",
                    "message": f"Predicted yield ({predicted_yield:.1f} kg/ha) exceeds your historical average ({historical_avg_yield:.1f} kg/ha) by {diff_pct}%. Ensure harvest logistics and storage readiness.",
                    "evidence_basis": f"predicted={predicted_yield}, historical_avg={historical_avg_yield}",
                }
            )

    if not risks:
        risks.append(
            {
                "type": "No Acute Environmental Stress",
                "risk_category": "Low Risk",
                "severity": "Low",
                "description": "Entered weather and soil pH values fall within standard agronomic tolerance bands.",
                "contributing_factors": [
                    f"Temperature={avg_temp} °C",
                    f"Rainfall={rainfall} mm",
                    f"Soil pH={soil_ph}",
                ],
                "mitigation_measures": ["Continue weekly field scouting and record updates."],
                "advice": "Continue field scouting and record conditions weekly.",
            }
        )

    overall_risk_level = "Low"
    if any(r["severity"] == "High" for r in risks):
        overall_risk_level = "High"
    elif any(r["severity"] == "Medium" for r in risks):
        overall_risk_level = "Medium"

    # Persist to database when a DB session & user are provided
    if db is not None and user_id is not None:
        for rec in recommendations:
            db.add(
                Recommendation(
                    user_id=user_id,
                    farm_id=farm_id,
                    prediction_id=prediction_id,
                    crop_name=crop_type,
                    category=rec["category"],
                    title=rec["title"],
                    message=rec["message"],
                    evidence_basis=rec["evidence_basis"],
                )
            )
        for rk in risks:
            db.add(
                RiskAssessment(
                    user_id=user_id,
                    farm_id=farm_id,
                    prediction_id=prediction_id,
                    crop_name=crop_type,
                    overall_risk_level=overall_risk_level,
                    risk_category=rk["risk_category"],
                    description=rk["description"],
                    contributing_factors=json.dumps(rk["contributing_factors"]),
                    mitigation_measures=json.dumps(rk["mitigation_measures"]),
                )
            )
        db.commit()

    return {
        "crop": crop_type,
        "overall_risk_level": overall_risk_level,
        "identified_risks": risks,
        "recommendations": recommendations,
        "actionable_recommendations": [r["message"] for r in recommendations],
        "best_practice_tips": [
            "Rotate crops seasonally to support soil nutrient cycling and break pest cycles.",
            "Keep soil-test and rainfall logs updated per farm so forecasts stay grounded in measured conditions.",
        ],
        "assessment_basis": {
            "rainfall_mm": rainfall,
            "temperature_c": avg_temp,
            "humidity_pct": humidity,
            "soil_ph": soil_ph,
            "nitrogen": nitrogen,
            "phosphorus": phosphorus,
            "potassium": potassium,
            "soil_type": soil_type,
            "predicted_yield": predicted_yield,
            "historical_avg_yield": historical_avg_yield,
        },
    }
