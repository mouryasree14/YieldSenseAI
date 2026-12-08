import React from "react";
import { AlertTriangle, Award, CheckCircle2, Cpu, Download, FileText, Sprout } from "lucide-react";
import { formatYield } from "../utils/format";

interface PredictionCardProps {
  result: any | null;
  unit?: string;
  onDownloadCSV?: () => void;
  onDownloadPDF?: () => void;
}

export const PredictionCard: React.FC<PredictionCardProps> = ({
  result,
  unit = "kg/ha",
  onDownloadCSV,
  onDownloadPDF,
}) => {
  if (!result) {
    return (
      <div className="rounded-xl border border-dashed border-canopy/20 bg-white p-8 flex flex-col items-center justify-center text-center min-h-[340px]">
        <div className="p-3 bg-field rounded-full text-canopy/50 mb-3">
          <Cpu className="w-8 h-8" />
        </div>
        <h3 className="text-canopy font-bold text-base mb-1">Awaiting Prediction Request</h3>
        <p className="text-ink/60 text-xs max-w-xs">
          Submit crop, region, weather, and soil measurements to generate an XGBoost yield forecast, recommendations, and risk assessment.
        </p>
      </div>
    );
  }

  const yieldKgPerHa = result.predicted_yield_kg_per_ha ?? result.predicted_yield ?? 0;
  const totalKg = result.estimated_total_production_kg ?? yieldKgPerHa;
  const confidence = result.confidence_score ?? 0;
  const recData = result.recommendations_data;
  const riskLevel = recData?.overall_risk_level || "Low";
  const riskBadge =
    riskLevel === "High"
      ? "bg-rose-50 text-rose-800 border-rose-200"
      : riskLevel === "Medium"
      ? "bg-amber-50 text-amber-800 border-amber-200"
      : "bg-emerald-50 text-emerald-800 border-emerald-200";

  return (
    <div className="rounded-xl border border-canopy/10 bg-white p-6 shadow-sm space-y-5">
      <div className="flex items-center justify-between border-b border-canopy/10 pb-3">
        <div className="flex items-center gap-2">
          <Award className="w-5 h-5 text-canopy" />
          <span className="text-xs font-bold uppercase tracking-wider text-canopy">
            Forecast Output ({result.model?.type || "XGBRegressor"})
          </span>
        </div>
        <span className="text-[11px] font-semibold px-2.5 py-0.5 bg-emerald-50 text-emerald-800 border border-emerald-200 rounded-full flex items-center gap-1">
          <CheckCircle2 className="w-3.5 h-3.5" />
          {result.model?.version || "xgboost-v2.0.0"}
        </span>
      </div>

      {/* Primary Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="rounded-lg border border-canopy/10 bg-field p-3.5">
          <span className="text-[10px] font-bold uppercase text-ink/55 block">Predicted Yield</span>
          <div className="mt-1 flex items-baseline gap-1">
            <span className="text-2xl font-extrabold text-canopy">{formatYield(yieldKgPerHa, unit)}</span>
            <span className="text-xs font-bold text-soil">{unit}</span>
          </div>
        </div>
        <div className="rounded-lg border border-canopy/10 bg-field p-3.5">
          <span className="text-[10px] font-bold uppercase text-ink/55 block">Est. Farm Total</span>
          <div className="mt-1 flex items-baseline gap-1">
            <span className="text-2xl font-extrabold text-water">{Math.round(totalKg).toLocaleString()}</span>
            <span className="text-xs font-bold text-ink/60">kg</span>
          </div>
        </div>
        <div className="rounded-lg border border-canopy/10 bg-field p-3.5">
          <span className="text-[10px] font-bold uppercase text-ink/55 block">Model Confidence</span>
          <div className="mt-1 flex items-baseline gap-1">
            <span className="text-2xl font-extrabold text-emerald-700">{confidence}</span>
            <span className="text-xs font-bold text-emerald-700">%</span>
          </div>
        </div>
      </div>

      {/* Interval & Input Summary */}
      <div className="rounded-lg border border-canopy/10 bg-field/50 p-3.5 text-xs space-y-1.5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="font-semibold text-ink">
            Crop: <strong>{result.crop_name}</strong> &bull; Region:{" "}
            <strong>{result.input_summary?.area_region || "India"}</strong>
          </span>
          <span className={`px-2 py-0.5 rounded border text-[11px] font-bold ${riskBadge}`}>
            Overall Risk: {riskLevel}
          </span>
        </div>
        {result.prediction_interval && (
          <p className="text-ink/70">
            Expected Error Band (±Test MAE):{" "}
            <strong>
              {result.prediction_interval.lower_kg_per_ha?.toLocaleString()} –{" "}
              {result.prediction_interval.upper_kg_per_ha?.toLocaleString()} kg/ha
            </strong>
          </p>
        )}
        <p className="text-[11px] text-ink/60">
          Weather Source: <span className="font-semibold capitalize">{result.input_summary?.weather_data_source || "measured"}</span>
        </p>
      </div>

      {/* Risks */}
      {recData?.identified_risks?.length > 0 && (
        <div className="space-y-2">
          <span className="text-xs font-bold text-rose-800 flex items-center gap-1.5">
            <AlertTriangle className="w-4 h-4" /> Agricultural Risk Assessment
          </span>
          {recData.identified_risks.map((risk: any, idx: number) => (
            <div key={idx} className="rounded-lg border border-canopy/10 bg-field/60 p-3 text-xs">
              <div className="flex items-center justify-between mb-1">
                <span className="font-bold text-ink">{risk.type}</span>
                <span
                  className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                    risk.severity === "High"
                      ? "bg-rose-100 text-rose-800"
                      : risk.severity === "Medium"
                      ? "bg-amber-100 text-amber-800"
                      : "bg-emerald-100 text-emerald-800"
                  }`}
                >
                  {risk.severity}
                </span>
              </div>
              <p className="text-ink/75">{risk.description || risk.advice}</p>
            </div>
          ))}
        </div>
      )}

      {/* Recommendations */}
      {recData?.actionable_recommendations?.length > 0 && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50/40 p-3.5 text-xs">
          <span className="font-bold text-canopy flex items-center gap-1.5 mb-2">
            <Sprout className="w-4 h-4 text-emerald-700" /> Evidence-Based Recommendations
          </span>
          <ul className="list-disc pl-4 space-y-1 text-ink/80">
            {recData.actionable_recommendations.map((rec: string, i: number) => (
              <li key={i}>{rec}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Report Downloads */}
      {(onDownloadPDF || onDownloadCSV) && (
        <div className="flex flex-wrap gap-2.5 pt-2 border-t border-canopy/10">
          {onDownloadPDF && (
            <button
              type="button"
              onClick={onDownloadPDF}
              className="flex-1 min-w-[140px] h-9 rounded-lg border border-canopy/20 bg-white text-canopy text-xs font-bold flex items-center justify-center gap-1.5 hover:bg-field"
            >
              <FileText className="w-3.5 h-3.5" />
              Download PDF Report
            </button>
          )}
          {onDownloadCSV && (
            <button
              type="button"
              onClick={onDownloadCSV}
              className="flex-1 min-w-[140px] h-9 rounded-lg bg-canopy text-white text-xs font-bold flex items-center justify-center gap-1.5 hover:bg-canopy/90"
            >
              <Download className="w-3.5 h-3.5" />
              Export CSV Log
            </button>
          )}
        </div>
      )}
    </div>
  );
};

export default PredictionCard;
