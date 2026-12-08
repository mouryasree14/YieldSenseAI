import React from "react";
import { CloudRain, Sun, Thermometer, Wind } from "lucide-react";

interface WeatherCardProps {
  weatherData?: {
    temperature?: number;
    avg_temp?: number;
    rainfall?: number;
    humidity?: number;
    summary?: string;
    temperature_status?: string;
    rainfall_status?: string;
    impact_summary?: string;
    score?: number;
  } | null;
}

export const WeatherCard: React.FC<WeatherCardProps> = ({ weatherData }) => {
  if (!weatherData) {
    return (
      <div className="rounded-xl border border-dashed border-canopy/20 bg-white p-5 text-center text-xs text-ink/55">
        Run a weather analysis or prediction to view climate suitability metrics.
      </div>
    );
  }

  const temp = weatherData.temperature ?? weatherData.avg_temp ?? 25;
  const rain = weatherData.rainfall ?? 850;
  const humidity = weatherData.humidity ?? 65;
  const score = weatherData.score ?? 0;

  let suitability = "Optimal";
  let suitabilityColor = "bg-emerald-50 text-emerald-800 border-emerald-200";
  if (score < 50) {
    suitability = "Poor";
    suitabilityColor = "bg-rose-50 text-rose-800 border-rose-200";
  } else if (score < 75) {
    suitability = "Moderate";
    suitabilityColor = "bg-amber-50 text-amber-800 border-amber-200";
  }

  return (
    <div className="rounded-xl border border-canopy/10 bg-white p-5 shadow-sm flex flex-col justify-between">
      <div className="flex items-center justify-between mb-4 border-b border-canopy/10 pb-3">
        <div className="flex items-center gap-2.5">
          <div className="p-2 bg-teal-50 border border-teal-200 rounded-lg text-water">
            <Sun className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-canopy">Weather Analysis</h3>
            <p className="text-[11px] text-ink/60">Climate vectors &amp; suitability</p>
          </div>
        </div>
        <span className={`text-[11px] px-2.5 py-0.5 border rounded-full font-semibold ${suitabilityColor}`}>
          {suitability} ({score}%)
        </span>
      </div>

      <div className="grid grid-cols-3 gap-2.5 mb-4">
        <div className="bg-field border border-canopy/10 rounded-lg p-3 text-center">
          <Thermometer className="w-4 h-4 text-amber-600 mx-auto mb-1" />
          <span className="text-[10px] text-ink/55 block">Temperature</span>
          <span className="text-sm font-bold text-ink">{temp}°C</span>
        </div>
        <div className="bg-field border border-canopy/10 rounded-lg p-3 text-center">
          <CloudRain className="w-4 h-4 text-water mx-auto mb-1" />
          <span className="text-[10px] text-ink/55 block">Rainfall</span>
          <span className="text-sm font-bold text-ink">{rain} mm</span>
        </div>
        <div className="bg-field border border-canopy/10 rounded-lg p-3 text-center">
          <Wind className="w-4 h-4 text-emerald-700 mx-auto mb-1" />
          <span className="text-[10px] text-ink/55 block">Humidity</span>
          <span className="text-sm font-bold text-ink">{humidity}%</span>
        </div>
      </div>

      <div className="space-y-2 bg-field/60 rounded-lg p-3.5 border border-canopy/10 text-xs">
        <div>
          <span className="text-[10px] text-ink/55 uppercase font-bold block">Status</span>
          <span className="font-semibold text-ink">
            {weatherData.temperature_status || "Stable"} &bull; {weatherData.rainfall_status || "Favorable"}
          </span>
        </div>
        <div className="border-t border-canopy/10 pt-2">
          <span className="text-[10px] text-ink/55 uppercase font-bold block">Impact Summary</span>
          <span className="text-ink/80">{weatherData.impact_summary || weatherData.summary}</span>
        </div>
      </div>
    </div>
  );
};

export default WeatherCard;
