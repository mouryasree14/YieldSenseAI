"use client";

import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";
import { Activity, BarChart2, CloudRain, Layers, Sprout, Tractor, TrendingUp } from "lucide-react";
import { AnalyticsDashboardResponse } from "../types";

interface DashboardChartsProps {
  analytics: AnalyticsDashboardResponse | null;
}

function EmptyChartNotice({ text }: { text: string }) {
  return (
    <div className="h-56 flex items-center justify-center rounded-lg border border-dashed border-canopy/15 bg-field/50 px-4 text-center text-xs text-ink/55">
      {text}
    </div>
  );
}

export const DashboardCharts: React.FC<DashboardChartsProps> = ({ analytics }) => {
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  if (!mounted || !analytics) {
    return (
      <div className="rounded-xl border border-canopy/10 bg-white p-8 text-center text-sm text-ink/60">
        Loading agricultural analytics charts...
      </div>
    );
  }

  const charts = analytics.charts;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      {/* 1. Actual vs Predicted Yield */}
      <div className="rounded-xl border border-canopy/10 bg-white p-5 shadow-sm">
        <div className="flex items-center gap-2 mb-4 pb-2.5 border-b border-canopy/10">
          <Activity className="w-4 h-4 text-canopy" />
          <h3 className="text-sm font-bold text-canopy">1. Actual vs Predicted Yield (kg/ha)</h3>
        </div>
        {charts.actual_vs_predicted.length === 0 ? (
          <EmptyChartNotice text="Add historical/crop records and run yield predictions to compare actual vs predicted yield." />
        ) : (
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.actual_vs_predicted} margin={{ top: 8, right: 12, left: -10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="crop" fontSize={11} stroke="#475569" />
                <YAxis fontSize={11} stroke="#475569" />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="actual_yield" name="Actual Avg (kg/ha)" fill="#1f3d2b" radius={[4, 4, 0, 0]} />
                <Bar dataKey="predicted_yield" name="Predicted Avg (kg/ha)" fill="#2b7a78" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* 2. Crop-wise Productivity */}
      <div className="rounded-xl border border-canopy/10 bg-white p-5 shadow-sm">
        <div className="flex items-center gap-2 mb-4 pb-2.5 border-b border-canopy/10">
          <Sprout className="w-4 h-4 text-emerald-700" />
          <h3 className="text-sm font-bold text-canopy">2. Crop-wise Productivity (kg/ha)</h3>
        </div>
        {charts.crop_productivity.length === 0 ? (
          <EmptyChartNotice text="Log crop production or predictions to view crop-wise productivity." />
        ) : (
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.crop_productivity} margin={{ top: 8, right: 12, left: -10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="crop" fontSize={11} stroke="#475569" />
                <YAxis fontSize={11} stroke="#475569" />
                <Tooltip />
                <Bar dataKey="productivity" name="Productivity (kg/ha)" fill="#16a34a" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* 3. Seasonal Yield Trends */}
      <div className="rounded-xl border border-canopy/10 bg-white p-5 shadow-sm">
        <div className="flex items-center gap-2 mb-4 pb-2.5 border-b border-canopy/10">
          <BarChart2 className="w-4 h-4 text-water" />
          <h3 className="text-sm font-bold text-canopy">3. Seasonal Yield Trends</h3>
        </div>
        {charts.seasonal_trends.length === 0 ? (
          <EmptyChartNotice text="Add seasonal crop or historical yield entries to analyze Kharif, Rabi, and Annual trends." />
        ) : (
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.seasonal_trends} margin={{ top: 8, right: 12, left: -10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="season" fontSize={11} stroke="#475569" />
                <YAxis fontSize={11} stroke="#475569" />
                <Tooltip />
                <Bar dataKey="avg_yield" name="Average Yield (kg/ha)" fill="#2b7a78" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* 4. Farm-wise Yield Comparison */}
      <div className="rounded-xl border border-canopy/10 bg-white p-5 shadow-sm">
        <div className="flex items-center gap-2 mb-4 pb-2.5 border-b border-canopy/10">
          <Tractor className="w-4 h-4 text-soil" />
          <h3 className="text-sm font-bold text-canopy">4. Farm-wise Yield Comparison</h3>
        </div>
        {charts.farm_comparison.length === 0 ? (
          <EmptyChartNotice text="Register farms and yield records to compare productivity across farms." />
        ) : (
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.farm_comparison} margin={{ top: 8, right: 12, left: -10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="farm_name" fontSize={11} stroke="#475569" />
                <YAxis fontSize={11} stroke="#475569" />
                <Tooltip />
                <Bar dataKey="avg_yield" name="Avg Yield (kg/ha)" fill="#8a5f3d" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* 5. Weather vs Productivity */}
      <div className="rounded-xl border border-canopy/10 bg-white p-5 shadow-sm">
        <div className="flex items-center gap-2 mb-4 pb-2.5 border-b border-canopy/10">
          <CloudRain className="w-4 h-4 text-water" />
          <h3 className="text-sm font-bold text-canopy">5. Weather vs Productivity (Rainfall vs Yield)</h3>
        </div>
        {charts.weather_vs_productivity.length === 0 ? (
          <EmptyChartNotice text="Record weather-linked yields or run predictions to inspect rainfall vs yield correlation." />
        ) : (
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart margin={{ top: 8, right: 16, left: -10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" dataKey="rainfall" name="Rainfall (mm)" unit=" mm" fontSize={11} stroke="#475569" />
                <YAxis type="number" dataKey="yield" name="Yield (kg/ha)" unit=" kg/ha" fontSize={11} stroke="#475569" />
                <ZAxis type="number" dataKey="temperature" range={[50, 160]} name="Temp (°C)" />
                <Tooltip cursor={{ strokeDasharray: "3 3" }} />
                <Scatter name="Observations" data={charts.weather_vs_productivity} fill="#2b7a78" />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* 6. Soil Parameters Analysis */}
      <div className="rounded-xl border border-canopy/10 bg-white p-5 shadow-sm">
        <div className="flex items-center gap-2 mb-4 pb-2.5 border-b border-canopy/10">
          <Layers className="w-4 h-4 text-amber-700" />
          <h3 className="text-sm font-bold text-canopy">6. Soil Parameters Analysis (N-P-K by Farm)</h3>
        </div>
        {charts.soil_parameters.length === 0 ? (
          <EmptyChartNotice text="Add soil test measurements to visualize N-P-K nutrient profiles across farms." />
        ) : (
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.soil_parameters} margin={{ top: 8, right: 12, left: -10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="farm_name" fontSize={11} stroke="#475569" />
                <YAxis fontSize={11} stroke="#475569" />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="nitrogen" name="Nitrogen (N)" fill="#1f3d2b" radius={[3, 3, 0, 0]} />
                <Bar dataKey="phosphorus" name="Phosphorus (P)" fill="#f4b740" radius={[3, 3, 0, 0]} />
                <Bar dataKey="potassium" name="Potassium (K)" fill="#8a5f3d" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* 7. Historical Production Trends */}
      <div className="rounded-xl border border-canopy/10 bg-white p-5 shadow-sm lg:col-span-2">
        <div className="flex items-center gap-2 mb-4 pb-2.5 border-b border-canopy/10">
          <TrendingUp className="w-4 h-4 text-emerald-700" />
          <h3 className="text-sm font-bold text-canopy">7. Historical Production Trends by Year (kg/ha)</h3>
        </div>
        {charts.historical_trends.length === 0 ? (
          <EmptyChartNotice text="Add multi-year historical harvest records to visualize long-term yield progression." />
        ) : (
          <div className="h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={charts.historical_trends} margin={{ top: 8, right: 16, left: -10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="year" fontSize={11} stroke="#475569" />
                <YAxis fontSize={11} stroke="#475569" />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Line
                  type="monotone"
                  dataKey="avg_yield"
                  name="Average Yield (kg/ha)"
                  stroke="#1f3d2b"
                  strokeWidth={2.5}
                  dot={{ r: 4, fill: "#1f3d2b" }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>
    </div>
  );
};

export default DashboardCharts;
