"use client";

import React, { useEffect, useState } from "react";
import { BarChart3, CheckCircle } from "lucide-react";
import AppShell from "../../components/AppShell";
import PredictionCard from "../../components/PredictionCard";
import PredictionForm from "../../components/PredictionForm";
import { useAuth } from "../../hooks/useAuth";
import { API_BASE, apiRequest, downloadAuthorizedFile } from "../../services/api";
import { Farm, SoilRecord, WeatherRecord } from "../../types";

export default function PredictPage() {
  const { token, user } = useAuth();
  const [farms, setFarms] = useState<Farm[]>([]);
  const [soils, setSoils] = useState<SoilRecord[]>([]);
  const [weatherRecords, setWeatherRecords] = useState<WeatherRecord[]>([]);
  const [modelInfo, setModelInfo] = useState<any>(null);
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    if (!token) return;
    Promise.all([
      apiRequest<Farm[]>("/farms", {}, token),
      apiRequest<SoilRecord[]>("/soils", {}, token),
      apiRequest<WeatherRecord[]>("/weather", {}, token),
      apiRequest("/model/info", {}, token).catch(() => null),
    ])
      .then(([farmList, soilList, weatherList, info]) => {
        setFarms(farmList);
        setSoils(soilList);
        setWeatherRecords(weatherList);
        setModelInfo(info);
      })
      .catch((err) => setError(err.message));
  }, [token]);

  const handlePredict = async (payload: any) => {
    if (!token) return;
    setLoading(true);
    setError(null);
    setNotice(null);
    try {
      const pred = await apiRequest("/predict-yield", { method: "POST", body: JSON.stringify(payload) }, token);
      const rec = await apiRequest(
        "/analytics/recommendations",
        {
          method: "POST",
          body: JSON.stringify({
            farm_id: payload.farm_id || null,
            prediction_id: pred.prediction_id || null,
            crop_type: payload.crop_name || "Rice",
            avg_temp: payload.avg_temp,
            rainfall: payload.rainfall,
            humidity: payload.humidity || 65,
            soil_type: payload.soil_type || "Loamy",
            soil_ph: payload.soil_ph,
            nitrogen: payload.nitrogen || 0,
            phosphorus: payload.phosphorus || 0,
            potassium: payload.potassium || 0,
            predicted_yield: pred.predicted_yield_kg_per_ha,
          }),
        },
        token
      );
      setResult({ ...pred, recommendations_data: rec });
      setNotice("XGBoost yield prediction, recommendations, and risk assessment generated and saved.");
    } catch (err: any) {
      setError(err.message || "Prediction failed");
    } finally {
      setLoading(false);
    }
  };

  const metrics = modelInfo?.metrics;

  return (
    <AppShell
      title="AI Yield Prediction & Model Evaluation"
      subtitle="Generate XGBoost yield forecasts, review real test-set evaluation metrics, and download PDF/CSV reports."
    >
      {notice && (
        <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          <CheckCircle className="h-4 w-4" /> {notice}
        </div>
      )}
      {error && <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">{error}</div>}

      <div className="grid gap-6 lg:grid-cols-2">
        <PredictionForm
          farms={farms}
          soils={soils}
          weatherRecords={weatherRecords}
          supportedCrops={modelInfo?.supported_crops}
          supportedRegions={modelInfo?.supported_regions}
          onPredict={handlePredict}
          isLoading={loading}
        />
        <PredictionCard
          result={result}
          unit={user?.preferred_unit || "kg/ha"}
          onDownloadCSV={() => token && downloadAuthorizedFile("/reports/export-csv", "yield_predictions_report.csv", token)}
          onDownloadPDF={() => token && downloadAuthorizedFile("/reports/export-pdf", "yieldsense_agricultural_report.pdf", token)}
        />
      </div>

      {/* Model Evaluation Report */}
      {metrics && (
        <div className="rounded-xl border border-canopy/10 bg-white p-6 shadow-sm space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-canopy/10 pb-3">
            <div className="flex items-center gap-2">
              <BarChart3 className="h-5 w-5 text-canopy" />
              <h2 className="text-base font-bold text-canopy">
                Trained Model Evaluation ({modelInfo.model_type} &bull; {modelInfo.model_version})
              </h2>
            </div>
            <span className="text-xs text-ink/60">
              Train: {metrics.training_rows?.toLocaleString()} rows &bull; Test: {metrics.test_rows?.toLocaleString()} rows
            </span>
          </div>

          <p className="text-xs text-ink/70">
            <strong>Dataset Source:</strong> {modelInfo.dataset_source}
          </p>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="rounded-lg border border-canopy/10 bg-field p-3.5">
              <span className="text-[10px] font-bold uppercase text-ink/55 block">MAE (Test Set)</span>
              <span className="text-xl font-extrabold text-canopy">{metrics.mae?.toLocaleString()} kg/ha</span>
            </div>
            <div className="rounded-lg border border-canopy/10 bg-field p-3.5">
              <span className="text-[10px] font-bold uppercase text-ink/55 block">RMSE (Test Set)</span>
              <span className="text-xl font-extrabold text-canopy">{metrics.rmse?.toLocaleString()} kg/ha</span>
            </div>
            <div className="rounded-lg border border-canopy/10 bg-field p-3.5">
              <span className="text-[10px] font-bold uppercase text-ink/55 block">MSE</span>
              <span className="text-xl font-extrabold text-ink">{Math.round(metrics.mse || 0).toLocaleString()}</span>
            </div>
            <div className="rounded-lg border border-canopy/10 bg-field p-3.5">
              <span className="text-[10px] font-bold uppercase text-ink/55 block">R² Score</span>
              <span className="text-xl font-extrabold text-emerald-700">{metrics.r2}</span>
            </div>
          </div>

          {/* Matplotlib Evaluation Plots */}
          <div className="grid gap-4 md:grid-cols-3">
            {[
              { key: "actual_vs_predicted", label: "Actual vs Predicted Yield" },
              { key: "residuals_distribution", label: "Residual Error Distribution" },
              { key: "feature_importance", label: "Feature Importances" },
            ].map((plot) => (
              <div key={plot.key} className="rounded-lg border border-canopy/10 bg-field/40 p-3">
                <span className="block text-xs font-bold text-canopy mb-2">{plot.label}</span>
                <img
                  src={`${API_BASE}/model/plots/${plot.key}`}
                  alt={plot.label}
                  className="w-full rounded border border-canopy/10 bg-white"
                />
              </div>
            ))}
          </div>
        </div>
      )}
    </AppShell>
  );
}
