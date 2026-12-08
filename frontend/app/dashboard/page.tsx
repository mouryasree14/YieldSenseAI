"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { AlertTriangle, Cpu, Download, FileText, History, Layers, Sprout, Tractor } from "lucide-react";
import AppShell from "../../components/AppShell";
import DashboardCharts from "../../components/DashboardCharts";
import { KpiCard } from "../../components/KpiCard";
import { useAuth } from "../../hooks/useAuth";
import { apiRequest, downloadAuthorizedFile } from "../../services/api";
import { AnalyticsDashboardResponse } from "../../types";
import { formatYield } from "../../utils/format";

export default function DashboardPage() {
  const { token, user } = useAuth();
  const [analytics, setAnalytics] = useState<AnalyticsDashboardResponse | null>(null);
  const [recommendations, setRecommendations] = useState<any[]>([]);
  const [risks, setRisks] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const unit = user?.preferred_unit || "kg/ha";

  useEffect(() => {
    if (!token) return;
    setLoading(true);
    Promise.all([
      apiRequest<AnalyticsDashboardResponse>("/analytics/dashboard", {}, token),
      apiRequest<any[]>("/recommendations", {}, token),
      apiRequest<any[]>("/risk-assessments", {}, token),
    ])
      .then(([analyticsData, recData, riskData]) => {
        setAnalytics(analyticsData);
        setRecommendations(recData || []);
        setRisks(riskData || []);
      })
      .catch((err) => setError(err.message || "Failed to load dashboard analytics"))
      .finally(() => setLoading(false));
  }, [token]);

  const handleExportPdf = async () => {
    if (!token) return;
    try {
      await downloadAuthorizedFile("/reports/export-pdf", "yieldsense_agricultural_report.pdf", token);
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleExportCsv = async () => {
    if (!token) return;
    try {
      await downloadAuthorizedFile("/reports/export-csv", "yield_predictions_report.csv", token);
    } catch (err: any) {
      setError(err.message);
    }
  };

  const kpis = analytics?.kpis;

  return (
    <AppShell
      title="Farmer Intelligence Dashboard"
      subtitle="Real-time productivity metrics, model forecasts, risk alerts, and multi-chart agricultural analytics."
    >
      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          {error}
        </div>
      )}

      {/* Action Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-canopy/10 bg-white p-4 shadow-sm">
        <div className="flex flex-wrap gap-2">
          <Link
            href="/predict"
            className="inline-flex items-center gap-1.5 rounded-lg bg-canopy px-3.5 py-2 text-xs font-bold text-white hover:bg-canopy/90"
          >
            <Cpu className="h-4 w-4" /> Run Yield Prediction
          </Link>
          <Link
            href="/farms"
            className="inline-flex items-center gap-1.5 rounded-lg border border-canopy/20 bg-field px-3.5 py-2 text-xs font-bold text-canopy hover:bg-emerald-50"
          >
            <Tractor className="h-4 w-4" /> Manage Farms
          </Link>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={handleExportPdf}
            className="inline-flex items-center gap-1.5 rounded-lg border border-canopy/20 bg-white px-3.5 py-2 text-xs font-bold text-canopy hover:bg-field"
          >
            <FileText className="h-4 w-4" /> Download PDF Report
          </button>
          <button
            type="button"
            onClick={handleExportCsv}
            className="inline-flex items-center gap-1.5 rounded-lg bg-water px-3.5 py-2 text-xs font-bold text-white hover:bg-water/90"
          >
            <Download className="h-4 w-4" /> Export Predictions CSV
          </button>
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4">
        <KpiCard
          label="Registered Farms"
          value={loading ? "..." : kpis?.total_farms ?? 0}
          hint={`${kpis?.total_farm_area_ha ?? 0} ha total size`}
          icon={<Tractor className="h-4 w-4" />}
        />
        <KpiCard
          label="Cultivated Area"
          value={loading ? "..." : kpis?.total_cultivated_area_ha ?? 0}
          unit="ha"
          hint={`${kpis?.crop_records_count ?? 0} crop records`}
          icon={<Sprout className="h-4 w-4" />}
        />
        <KpiCard
          label="Historical Avg"
          value={loading ? "..." : formatYield(kpis?.avg_historical_yield, unit)}
          unit={unit}
          hint={`${kpis?.historical_records_count ?? 0} harvest logs`}
          icon={<History className="h-4 w-4" />}
        />
        <KpiCard
          label="Predicted Avg"
          value={loading ? "..." : formatYield(kpis?.avg_predicted_yield, unit)}
          unit={unit}
          hint={`${kpis?.predictions_count ?? 0} ML predictions`}
          icon={<Cpu className="h-4 w-4" />}
        />
        <KpiCard
          label="Latest Forecast"
          value={loading ? "..." : formatYield(kpis?.latest_predicted_yield, unit)}
          unit={unit}
          hint="Most recent XGBoost run"
          icon={<Cpu className="h-4 w-4" />}
        />
        <KpiCard
          label="Soil & Weather Logs"
          value={loading ? "..." : (kpis?.soil_records_count ?? 0) + (kpis?.weather_records_count ?? 0)}
          hint={`${kpis?.soil_records_count ?? 0} soil / ${kpis?.weather_records_count ?? 0} weather`}
          icon={<Layers className="h-4 w-4" />}
        />
      </div>

      {/* All 7 Milestone 3 Charts */}
      <DashboardCharts analytics={analytics} />

      {/* Stored Recommendations & Risk Assessments */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-canopy/10 bg-white p-5 shadow-sm">
          <h2 className="text-sm font-bold text-canopy mb-3 flex items-center gap-2">
            <Sprout className="h-4 w-4 text-emerald-700" /> Latest Agricultural Recommendations
          </h2>
          {recommendations.length === 0 ? (
            <p className="text-xs text-ink/60">No stored recommendations yet. Run a yield prediction or soil/weather analysis.</p>
          ) : (
            <div className="space-y-2.5">
              {recommendations.slice(0, 5).map((r) => (
                <div key={r.id} className="rounded-lg border border-canopy/10 bg-field/60 p-3 text-xs">
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-bold text-canopy">{r.title}</span>
                    <span className="rounded bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-800">{r.category}</span>
                  </div>
                  <p className="text-ink/75">{r.message}</p>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-xl border border-canopy/10 bg-white p-5 shadow-sm">
          <h2 className="text-sm font-bold text-canopy mb-3 flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-amber-600" /> Latest Risk Assessments
          </h2>
          {risks.length === 0 ? (
            <p className="text-xs text-ink/60">No risk assessments recorded yet.</p>
          ) : (
            <div className="space-y-2.5">
              {risks.slice(0, 5).map((rk) => (
                <div key={rk.id} className="rounded-lg border border-canopy/10 bg-field/60 p-3 text-xs">
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-bold text-ink">{rk.risk_category} ({rk.crop_name})</span>
                    <span
                      className={`rounded px-2 py-0.5 text-[10px] font-bold ${
                        rk.overall_risk_level === "High"
                          ? "bg-rose-100 text-rose-800"
                          : rk.overall_risk_level === "Medium"
                          ? "bg-amber-100 text-amber-800"
                          : "bg-emerald-100 text-emerald-800"
                      }`}
                    >
                      {rk.overall_risk_level} Risk
                    </span>
                  </div>
                  <p className="text-ink/75">{rk.description}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
