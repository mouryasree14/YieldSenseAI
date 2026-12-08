import React from "react";
import { Layers } from "lucide-react";

interface SoilCardProps {
  soilData?: {
    ph?: number;
    soil_ph?: number;
    nitrogen?: number;
    phosphorus?: number;
    potassium?: number;
    organic_matter?: number;
    soil_quality?: string;
    suitability?: string;
    recommendation?: string;
    score?: number;
    ph_status?: string;
  } | null;
}

export const SoilCard: React.FC<SoilCardProps> = ({ soilData }) => {
  if (!soilData) {
    return (
      <div className="rounded-xl border border-dashed border-canopy/20 bg-white p-5 text-center text-xs text-ink/55">
        Run a soil analysis or prediction to view nutrient suitability metrics.
      </div>
    );
  }

  const ph = soilData.ph ?? soilData.soil_ph ?? 6.5;
  const n = soilData.nitrogen ?? 0;
  const p = soilData.phosphorus ?? 0;
  const k = soilData.potassium ?? 0;
  const organic = soilData.organic_matter ?? 0;
  const fertilityScore = soilData.score ?? 0;
  const recommendation = soilData.recommendation || "Maintain balanced N-P-K applications.";
  const condition = soilData.ph_status || "Crop-suitable pH";

  let fertilityLevel = "Optimal Fertility";
  let fertilityColor = "bg-emerald-50 text-emerald-800 border-emerald-200";
  if (fertilityScore < 55) {
    fertilityLevel = "Low Fertility";
    fertilityColor = "bg-rose-50 text-rose-800 border-rose-200";
  } else if (fertilityScore < 75) {
    fertilityLevel = "Medium Fertility";
    fertilityColor = "bg-amber-50 text-amber-800 border-amber-200";
  }

  return (
    <div className="rounded-xl border border-canopy/10 bg-white p-5 shadow-sm flex flex-col justify-between">
      <div className="flex items-center justify-between mb-4 border-b border-canopy/10 pb-3">
        <div className="flex items-center gap-2.5">
          <div className="p-2 bg-emerald-50 border border-emerald-200 rounded-lg text-canopy">
            <Layers className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-canopy">Soil Analysis</h3>
            <p className="text-[11px] text-ink/60">N-P-K &amp; pH suitability</p>
          </div>
        </div>
        <span className={`text-[11px] px-2.5 py-0.5 border rounded-full font-semibold ${fertilityColor}`}>
          {fertilityLevel}
        </span>
      </div>

      <div className="grid grid-cols-4 gap-2 mb-4">
        <div className="bg-field border border-canopy/10 rounded-lg p-2.5 text-center">
          <span className="text-[10px] text-ink/55 block">pH</span>
          <span className="text-sm font-bold text-canopy">{ph}</span>
        </div>
        <div className="bg-field border border-canopy/10 rounded-lg p-2.5 text-center">
          <span className="text-[10px] text-ink/55 block">Nitrogen</span>
          <span className="text-sm font-bold text-ink">{n}</span>
        </div>
        <div className="bg-field border border-canopy/10 rounded-lg p-2.5 text-center">
          <span className="text-[10px] text-ink/55 block">Phosphorus</span>
          <span className="text-sm font-bold text-ink">{p}</span>
        </div>
        <div className="bg-field border border-canopy/10 rounded-lg p-2.5 text-center">
          <span className="text-[10px] text-ink/55 block">Potassium</span>
          <span className="text-sm font-bold text-ink">{k}</span>
        </div>
      </div>

      <div className="space-y-2.5 bg-field/60 rounded-lg p-3.5 border border-canopy/10 text-xs">
        <div className="flex justify-between items-center">
          <div>
            <span className="text-[10px] text-ink/55 uppercase font-bold block">Organic Matter</span>
            <span className="font-semibold text-ink">{organic}%</span>
          </div>
          <span className="text-xs font-bold text-canopy">Score: {fertilityScore}%</span>
        </div>
        <div className="border-t border-canopy/10 pt-2">
          <span className="text-[10px] text-ink/55 uppercase font-bold block">Soil Condition</span>
          <span className="font-semibold text-ink">{condition}</span>
        </div>
        <div className="border-t border-canopy/10 pt-2">
          <span className="text-[10px] text-ink/55 uppercase font-bold block">Guidance</span>
          <span className="text-ink/80">{recommendation}</span>
        </div>
      </div>
    </div>
  );
};

export default SoilCard;
