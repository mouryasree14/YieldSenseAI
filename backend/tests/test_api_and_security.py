from io import BytesIO

from app.core.security import hash_password, verify_password
from app.database.orm_models import User
from app.database.session import SessionLocal


def _register_and_headers(client, email: str, password: str = "password123") -> tuple[dict, str]:
    res = client.post("/api/v1/register", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, token


def test_health_and_password_hashing(client):
    hashed = hash_password("Secret1234!")
    assert hashed != "Secret1234!"
    assert verify_password("Secret1234!", hashed)
    assert not verify_password("WrongPass!", hashed)

    res = client.get("/api/v1/health")
    assert res.status_code == 200
    body = res.json()
    assert body["database_status"] == "ready"
    assert body["model_status"] == "ready"
    assert body["model_type"] == "XGBRegressor"


def test_auth_logout_and_settings(client):
    headers, _token = _register_and_headers(client, "auth_flow@yieldsense.ai")

    me = client.get("/api/v1/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["role"] == "Farmer"

    prefs = client.put(
        "/api/v1/settings/preferences",
        headers=headers,
        json={"preferred_unit": "tons/ha", "notifications_enabled": False},
    )
    assert prefs.status_code == 200
    assert prefs.json()["preferred_unit"] == "tons/ha"

    pw = client.put(
        "/api/v1/settings/password",
        headers=headers,
        json={"current_password": "password123", "new_password": "newpassword123"},
    )
    assert pw.status_code == 200

    # Logout revokes the active JWT
    out = client.post("/api/v1/logout", headers=headers)
    assert out.status_code == 200
    revoked_check = client.get("/api/v1/me", headers=headers)
    assert revoked_check.status_code == 401

    # Login with updated password succeeds
    login = client.post("/api/v1/login", json={"email": "auth_flow@yieldsense.ai", "password": "newpassword123"})
    assert login.status_code == 200


def test_rbac_and_full_agricultural_workflow(client):
    farmer_a_headers, _ = _register_and_headers(client, "farmer_a@yieldsense.ai")
    farmer_b_headers, _ = _register_and_headers(client, "farmer_b@yieldsense.ai")

    # Farmer A creates profile and farm
    prof = client.post(
        "/api/v1/profile",
        headers=farmer_a_headers,
        json={"full_name": "Asha Rao", "phone": "9999999999", "address": "Guntur", "region": "India", "experience_years": 9},
    )
    assert prof.status_code == 200

    farm_res = client.post(
        "/api/v1/farms",
        headers=farmer_a_headers,
        json={
            "farm_name": "Kaveri Delta Farm",
            "location": "Guntur, AP",
            "latitude": 16.3,
            "longitude": 80.4,
            "farm_size": 4.5,
            "soil_type": "Alluvial",
            "irrigation_type": "Drip",
            "crops_grown": "Rice, Maize",
        },
    )
    assert farm_res.status_code == 200
    farm_id = farm_res.json()["id"]

    # Farmer B must be blocked from accessing Farmer A's farm resources
    assert client.get(f"/api/v1/crops?farm_id={farm_id}", headers=farmer_b_headers).status_code == 403
    assert client.delete(f"/api/v1/farms/{farm_id}", headers=farmer_b_headers).status_code == 403
    assert client.get("/api/v1/admin/users", headers=farmer_a_headers).status_code == 403

    # Farmer A logs crop, soil, weather, historical yield
    crop_res = client.post(
        "/api/v1/crops",
        headers=farmer_a_headers,
        json={
            "farm_id": farm_id,
            "crop_name": "Rice",
            "variety": "BPT 5204",
            "season": "Kharif",
            "sowing_date": "2025-06-15",
            "harvest_date": "2025-11-10",
            "area_cultivated": 3.0,
            "expected_production": 12000,
            "actual_production": 12600,
        },
    )
    assert crop_res.status_code == 200

    soil_res = client.post(
        "/api/v1/soils",
        headers=farmer_a_headers,
        json={"farm_id": farm_id, "soil_type": "Alluvial", "ph_value": 6.6, "nitrogen": 72, "phosphorus": 38, "potassium": 44, "organic_matter": 2.4, "fertility_level": "High"},
    )
    assert soil_res.status_code == 200

    weather_res = client.post(
        "/api/v1/weather",
        headers=farmer_a_headers,
        json={"farm_id": farm_id, "rainfall": 1050, "average_temperature": 27.0, "humidity": 70, "climate_condition": "Monsoon", "data_source": "measured"},
    )
    assert weather_res.status_code == 200

    hist_res = client.post(
        "/api/v1/historical",
        headers=farmer_a_headers,
        json={"farm_id": farm_id, "year": 2024, "season": "Kharif", "crop_name": "Rice", "yield_amount": 4100, "expected_yield": 4000, "rainfall": 1020, "temperature": 26.8},
    )
    assert hist_res.status_code == 200
    assert hist_res.json()["record"]["variance_pct"] == 2.5

    # Dataset CSV upload, validation, duplicate removal, preview, delete
    bad_csv = b"col_a,col_b\n1,2\n"
    assert client.post("/api/v1/datasets/upload", headers=farmer_a_headers, files={"file": ("bad.csv", BytesIO(bad_csv), "text/csv")}).status_code == 422

    good_csv = b"Crop,Temperature_C,Rainfall_mm,Soil_pH,Yield_Tons,Area_Hectares\nRice,27,1000,6.5,40,10\nRice,27,1000,6.5,40,10\nWheat,21,450,,30,10\n"
    ds_res = client.post("/api/v1/datasets/upload", headers=farmer_a_headers, files={"file": ("field_data.csv", BytesIO(good_csv), "text/csv")})
    assert ds_res.status_code == 200, ds_res.text
    assert ds_res.json()["metrics"]["duplicates_removed"] == 1
    assert ds_res.json()["metrics"]["row_count"] == 2
    ds_id = ds_res.json()["id"]

    preview = client.get(f"/api/v1/datasets/{ds_id}/preview", headers=farmer_a_headers)
    assert preview.status_code == 200
    assert preview.json()["shape"]["rows"] == 2

    # Prediction via both /api/v1/predict-yield and /api/predictions/predict
    pred_payload = {
        "farm_id": farm_id,
        "crop_name": "Rice",
        "area_region": "India",
        "soil_type": "Alluvial",
        "cultivated_area": 3.0,
        "avg_temp": 27.0,
        "rainfall": 1050.0,
        "humidity": 70.0,
        "soil_ph": 6.6,
        "nitrogen": 72.0,
        "phosphorus": 38.0,
        "potassium": 44.0,
        "data_source": "measured",
    }
    pred_res = client.post("/api/v1/predict-yield", headers=farmer_a_headers, json=pred_payload)
    assert pred_res.status_code == 200, pred_res.text
    pred_body = pred_res.json()
    assert pred_body["predicted_yield_kg_per_ha"] > 0
    assert pred_body["prediction_unit"] == "kg/ha"
    assert pred_body["model"]["type"] == "XGBRegressor"

    spec_pred = client.post("/api/predictions/predict", headers=farmer_a_headers, json=pred_payload)
    assert spec_pred.status_code == 200

    # Recommendations & Risk Assessment persisted to DB
    rec_res = client.post(
        "/api/v1/analytics/recommendations",
        headers=farmer_a_headers,
        json={
            "farm_id": farm_id,
            "prediction_id": pred_body["prediction_id"],
            "crop_type": "Rice",
            "avg_temp": 36.5,
            "rainfall": 180.0,
            "soil_ph": 5.4,
            "nitrogen": 30.0,
            "phosphorus": 20.0,
            "potassium": 20.0,
            "predicted_yield": pred_body["predicted_yield_kg_per_ha"],
        },
    )
    assert rec_res.status_code == 200, rec_res.text
    assert rec_res.json()["overall_risk_level"] == "High"
    assert len(client.get("/api/v1/recommendations", headers=farmer_a_headers).json()) >= 1
    assert len(client.get("/api/v1/risk-assessments", headers=farmer_a_headers).json()) >= 1

    # Analytics Dashboard real DB checks
    dash = client.get("/api/v1/analytics/dashboard", headers=farmer_a_headers)
    assert dash.status_code == 200
    dash_body = dash.json()
    assert dash_body["kpis"]["total_farms"] == 1
    assert dash_body["kpis"]["predictions_count"] >= 2
    assert len(dash_body["charts"]["actual_vs_predicted"]) >= 1

    # Real PDF & CSV reports
    pdf_res = client.get("/api/v1/reports/export-pdf", headers=farmer_a_headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"].startswith("application/pdf")
    assert pdf_res.content[:4] == b"%PDF"

    farm_pdf = client.get(f"/api/v1/reports/farms/{farm_id}/export-pdf", headers=farmer_a_headers)
    assert farm_pdf.status_code == 200
    assert farm_pdf.content[:4] == b"%PDF"

    csv_res = client.get("/api/v1/reports/export-csv", headers=farmer_a_headers)
    assert csv_res.status_code == 200
    assert "predicted_yield" in csv_res.text

    # Admin RBAC check
    with SessionLocal() as db:
        admin = User(email="admin_pytest@yieldsense.ai", password_hash=hash_password("AdminPass123"), role="Admin")
        db.add(admin)
        db.commit()
    admin_login = client.post("/api/v1/login", json={"email": "admin_pytest@yieldsense.ai", "password": "AdminPass123"})
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
    assert client.get("/api/v1/admin/statistics", headers=admin_headers).status_code == 200

    # Clean up dataset & verify cascading delete when removing farm
    assert client.delete(f"/api/v1/datasets/{ds_id}", headers=farmer_a_headers).status_code == 200
    assert client.delete(f"/api/v1/farms/{farm_id}", headers=farmer_a_headers).status_code == 200
    assert client.get("/api/v1/crops", headers=farmer_a_headers).json() == []
    assert client.get("/api/v1/soils", headers=farmer_a_headers).json() == []
    assert client.get("/api/v1/weather", headers=farmer_a_headers).json() == []
    assert client.get("/api/v1/historical", headers=farmer_a_headers).json() == []
