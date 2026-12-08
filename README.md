# YieldSense AI

**AI-Powered Crop Yield Prediction & Agricultural Productivity Forecasting System**

YieldSense AI is a full-stack agricultural decision-support platform combining farm/crop/soil/weather record management, CSV dataset preprocessing, an evaluated XGBoost regression pipeline, multi-chart productivity analytics, evidence-based agricultural recommendations, risk assessment, and downloadable PDF/CSV reporting.

---

## Architecture & Tech Stack

- **Frontend:** Next.js 15 (App Router), TypeScript, Tailwind CSS, Recharts, Lucide Icons
- **Backend:** Python 3.13, FastAPI, SQLAlchemy ORM, PyJWT, bcrypt, ReportLab
- **Database:** SQLite for local development (`yieldsense_dev.db`), PostgreSQL-compatible schema (`schema.sql` + SQLAlchemy ORM)
- **Machine Learning:** Pandas, NumPy, Scikit-learn (`ColumnTransformer`, `SimpleImputer`, `StandardScaler`, `OneHotEncoder`), XGBoost (`XGBRegressor`), Matplotlib
- **Deployment:** Docker & `docker-compose.yml`, Uvicorn

---

## Dataset Source & Machine Learning Pipeline

- **Primary Training Dataset:** `backend/datasets/yield_df.csv` — FAOSTAT & World Bank Crop Yield Dataset (28,242 raw records across 101 regions and 10 crops: Maize, Potatoes, Rice, Sorghum, Soybeans, Wheat, Cassava, Sweet potatoes, Plantains and others, Yams; mirrored from `Mrigaank-9/Agricultural-Yield-Prediction`).
- **Preprocessing (`backend/app/ml/preprocessing.py`):**
  - Removes index artifacts and 2,310 duplicate observations (`25,932` unique clean rows).
  - Converts `hg/ha_yield` to canonical `yield_kg_per_ha` (`hg/ha / 10`).
  - Excludes year/post-harvest leakage features; uses reproducible `ColumnTransformer` (`SimpleImputer` + `StandardScaler` for numeric features, `OneHotEncoder(handle_unknown="ignore")` for categorical features).
- **Training & Evaluation (`backend/train_model.py`, `backend/evaluate_model.py`):**
  - Splits 80/20 stratified by crop (`20,745` training / `5,187` test rows).
  - Tunes `XGBRegressor` hyperparameters via 3-fold cross-validation (`KFold`).
  - Saves model artifact to `backend/trained_models/crop_yield_model.joblib`, metrics to `backend/trained_models/model_metrics.json`, and Matplotlib evaluation plots (`actual_vs_predicted.png`, `residuals_distribution.png`, `feature_importance.png`) to `backend/trained_models/plots/`.

### Observed Test-Set Metrics
- **MAE:** `831.19 kg/ha`
- **MSE:** `2,209,279.73`
- **RMSE:** `1,486.36 kg/ha`
- **R²:** `0.9692`

---

## Project Structure

```text
yieldsense/
├── backend/
│   ├── app/
│   │   ├── api/            # Modular FastAPI routers (auth, farms, crops, soils, weather, yields, datasets, predictions, analytics, recommendations, reports, users)
│   │   ├── core/           # Configuration & JWT/RBAC security
│   │   ├── database/       # SQLAlchemy session, 11+ ORM models, safe migrations
│   │   ├── ml/             # Preprocessing pipeline, XGBoost trainer, Matplotlib evaluation
│   │   ├── schemas/        # Pydantic v2 validation schemas
│   │   └── services/       # Prediction & recommendation/risk business logic
│   ├── datasets/           # Training datasets (yield_df.csv)
│   ├── trained_models/     # Serialized XGBoost model, metrics JSON, Matplotlib plots
│   ├── tests/              # Pytest API, ML, RBAC, and DB integrity test suite
│   ├── main.py             # FastAPI application entrypoint
│   ├── preprocess.py       # CLI preprocessing wrapper
│   ├── train_model.py      # CLI training script
│   ├── evaluate_model.py   # CLI evaluation report script
│   ├── schema.sql          # PostgreSQL-compatible DDL
│   └── requirements.txt
├── frontend/
│   ├── app/                # Next.js App Router pages (/, /login, /register, /dashboard, /profile, /farms, /crops, /soil, /weather, /yields, /datasets, /predict, /settings, /admin)
│   ├── components/         # Reusable AppShell, AuthProvider, KpiCard, DataTable, DashboardCharts, PredictionForm, PredictionCard, SoilCard, WeatherCard
│   ├── hooks/              # useAuth hook
│   ├── services/           # Typed REST API client
│   ├── types/              # TypeScript interfaces
│   └── utils/              # Formatting utilities
├── docker-compose.yml
└── .env.example
```

---

## Local Setup & Execution

### 1. Backend
```bash
cd backend
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Set JWT secret
$env:JWT_SECRET_KEY = "replace-with-a-long-random-secret"

# Train XGBoost model (already generated in trained_models/, re-run anytime)
python train_model.py
python evaluate_model.py

# Start FastAPI server
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```
API docs: `http://127.0.0.1:8000/docs` | Health: `http://127.0.0.1:8000/api/v1/health`

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```
Open: `http://localhost:3000`

### 3. Docker Compose (PostgreSQL + Backend + Frontend)
```bash
cp .env.example .env
docker compose up --build
```

---

## Running Tests

### Backend & ML Tests (Pytest)
```bash
cd backend
$env:JWT_SECRET_KEY = "local-test-secret"
.\venv\Scripts\python.exe -m pytest tests -v
```

### Frontend Production Build & Type Check
```bash
cd frontend
npm run build
```
