"use client";

import React, { useState } from "react";
import { RefreshCw, Send, Sprout } from "lucide-react";
import { Farm, SoilRecord, WeatherRecord } from "../types";

interface PredictionFormProps {
  farms?: Farm[];
  soils?: SoilRecord[];
  weatherRecords?: WeatherRecord[];
  supportedCrops?: string[];
  supportedRegions?: string[];
  onPredict: (data: any) => void;
  isLoading?: boolean;
}

const DEFAULT_CROPS = [
  "Rice",
  "Wheat",
  "Maize",
  "Soybean",
  "Potatoes",
  "Sorghum",
  "Cassava",
  "Sweet potatoes",
  "Plantains and others",
  "Yams",
];

const DEFAULT_REGIONS = ["India", "Brazil", "Mexico", "Pakistan", "Australia", "Japan", "Indonesia", "United Kingdom"];

export const PredictionForm: React.FC<PredictionFormProps> = ({
  farms = [],
  soils = [],
  weatherRecords = [],
  supportedCrops = DEFAULT_CROPS,
  supportedRegions = DEFAULT_REGIONS,
  onPredict,
  isLoading = false,
}) => {
  const [farmId, setFarmId] = useState<string>("");
  const [cropName, setCropName] = useState("Rice");
  const [areaRegion, setAreaRegion] = useState("India");
  const [soilType, setSoilType] = useState("Loamy");
  const [cultivatedArea, setCultivatedArea] = useState("2.5");
  const [avgTemp, setAvgTemp] = useState("26.5");
  const [rainfall, setRainfall] = useState("1080");
  const [humidity, setHumidity] = useState("68");
  const [soilPh, setSoilPh] = useState("6.6");
  const [nitrogen, setNitrogen] = useState("80");
  const [phosphorus, setPhosphorus] = useState("40");
  const [potassium, setPotassium] = useState("50");
  const [organicMatter, setOrganicMatter] = useState("2.6");
  const [dataSource, setDataSource] = useState<"measured" | "external" | "estimated">("measured");

  const handleFarmSelect = (selectedId: string) => {
    setFarmId(selectedId);
    if (!selectedId) return;
    const fid = parseInt(selectedId, 10);
    const farm = farms.find((f) => f.id === fid);
    if (farm) {
      if (farm.soil_type) setSoilType(farm.soil_type);
      if (farm.farm_size) setCultivatedArea(String(farm.farm_size));
    }
    const latestSoil = soils.find((s) => s.farm_id === fid);
    if (latestSoil) {
      setSoilPh(String(latestSoil.ph_value));
      if (latestSoil.nitrogen != null) setNitrogen(String(latestSoil.nitrogen));
      if (latestSoil.phosphorus != null) setPhosphorus(String(latestSoil.phosphorus));
      if (latestSoil.potassium != null) setPotassium(String(latestSoil.potassium));
      if (latestSoil.organic_matter != null) setOrganicMatter(String(latestSoil.organic_matter));
    }
    const latestWeather = weatherRecords.find((w) => w.farm_id === fid);
    if (latestWeather) {
      if (latestWeather.average_temperature != null) setAvgTemp(String(latestWeather.average_temperature));
      if (latestWeather.rainfall != null) setRainfall(String(latestWeather.rainfall));
      if (latestWeather.humidity != null) setHumidity(String(latestWeather.humidity));
      if (latestWeather.data_source === "external" || latestWeather.data_source === "estimated") {
        setDataSource(latestWeather.data_source);
      } else {
        setDataSource("measured");
      }
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onPredict({
      farm_id: farmId ? parseInt(farmId, 10) : null,
      crop_name: cropName,
      area_region: areaRegion,
      soil_type: soilType,
      cultivated_area: parseFloat(cultivatedArea) || 1.0,
      avg_temp: parseFloat(avgTemp),
      rainfall: parseFloat(rainfall),
      humidity: parseFloat(humidity) || 65.0,
      soil_ph: parseFloat(soilPh),
      nitrogen: nitrogen ? parseFloat(nitrogen) : 0,
      phosphorus: phosphorus ? parseFloat(phosphorus) : 0,
      potassium: potassium ? parseFloat(potassium) : 0,
      organic_matter: organicMatter ? parseFloat(organicMatter) : null,
      data_source: dataSource,
    });
  };

  return (
    <div className="rounded-xl border border-canopy/10 bg-white p-6 shadow-sm">
      <div className="flex items-center gap-3 mb-5 border-b border-canopy/10 pb-4">
        <div className="p-2.5 bg-emerald-50 border border-emerald-200 rounded-lg text-canopy">
          <Sprout className="w-5 h-5" />
        </div>
        <div>
          <h2 className="text-base font-bold text-canopy">XGBoost Yield Prediction Input</h2>
          <p className="text-xs text-ink/60">Auto-fill from a registered farm or enter soil and weather parameters</p>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        {farms.length > 0 && (
          <div>
            <label className="block text-xs font-semibold text-ink/75 mb-1">Load Latest Measurements From Farm (Optional)</label>
            <select
              value={farmId}
              onChange={(e) => handleFarmSelect(e.target.value)}
              className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm font-medium outline-none focus:border-canopy"
            >
              <option value="">Manual entry (no linked farm)</option>
              {farms.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.farm_name} ({f.farm_size} ha)
                </option>
              ))}
            </select>
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-ink/75 mb-1">Crop Type</label>
            <select
              value={cropName}
              onChange={(e) => setCropName(e.target.value)}
              className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm font-medium outline-none focus:border-canopy"
            >
              {(supportedCrops.length ? supportedCrops : DEFAULT_CROPS).map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-ink/75 mb-1">Country / Region Baseline</label>
            <select
              value={areaRegion}
              onChange={(e) => setAreaRegion(e.target.value)}
              className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm font-medium outline-none focus:border-canopy"
            >
              {(supportedRegions.length ? supportedRegions : DEFAULT_REGIONS).map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-ink/75 mb-1">Average Temperature (°C)</label>
            <input
              type="number"
              step="0.1"
              min="-20"
              max="55"
              required
              value={avgTemp}
              onChange={(e) => setAvgTemp(e.target.value)}
              className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm font-medium outline-none focus:border-canopy"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-ink/75 mb-1">Annual / Seasonal Rainfall (mm)</label>
            <input
              type="number"
              step="1"
              min="0"
              required
              value={rainfall}
              onChange={(e) => setRainfall(e.target.value)}
              className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm font-medium outline-none focus:border-canopy"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-ink/75 mb-1">Soil Type</label>
            <select
              value={soilType}
              onChange={(e) => setSoilType(e.target.value)}
              className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm font-medium outline-none focus:border-canopy"
            >
              <option value="Loamy">Loamy</option>
              <option value="Clay">Clay</option>
              <option value="Sandy">Sandy</option>
              <option value="Silt">Silt</option>
              <option value="Alluvial">Alluvial</option>
              <option value="Black Cotton">Black Cotton</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-ink/75 mb-1">Cultivated Area (ha)</label>
            <input
              type="number"
              step="0.1"
              min="0.1"
              required
              value={cultivatedArea}
              onChange={(e) => setCultivatedArea(e.target.value)}
              className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm font-medium outline-none focus:border-canopy"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-ink/75 mb-1">Soil pH (0 - 14)</label>
            <input
              type="number"
              step="0.1"
              min="0"
              max="14"
              required
              value={soilPh}
              onChange={(e) => setSoilPh(e.target.value)}
              className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm font-medium outline-none focus:border-canopy"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-ink/75 mb-1">Weather Data Source</label>
            <select
              value={dataSource}
              onChange={(e) => setDataSource(e.target.value as any)}
              className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm font-medium outline-none focus:border-canopy"
            >
              <option value="measured">Actual Farm Measurement</option>
              <option value="external">External Weather API</option>
              <option value="estimated">Estimated Value</option>
            </select>
          </div>
        </div>

        <div className="pt-3 border-t border-canopy/10">
          <span className="text-xs font-semibold text-ink/65 block mb-2">Soil Nutrients &amp; Humidity (Used for Agronomic Analysis &amp; Risk Engine)</span>
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-2.5">
            <div>
              <label className="block text-[11px] text-ink/60 mb-1">Humidity (%)</label>
              <input
                type="number"
                min="0"
                max="100"
                value={humidity}
                onChange={(e) => setHumidity(e.target.value)}
                className="h-9 w-full rounded-lg border border-canopy/15 bg-field px-2.5 text-xs outline-none focus:border-canopy"
              />
            </div>
            <div>
              <label className="block text-[11px] text-ink/60 mb-1">Nitrogen (N)</label>
              <input
                type="number"
                min="0"
                value={nitrogen}
                onChange={(e) => setNitrogen(e.target.value)}
                className="h-9 w-full rounded-lg border border-canopy/15 bg-field px-2.5 text-xs outline-none focus:border-canopy"
              />
            </div>
            <div>
              <label className="block text-[11px] text-ink/60 mb-1">Phosphorus (P)</label>
              <input
                type="number"
                min="0"
                value={phosphorus}
                onChange={(e) => setPhosphorus(e.target.value)}
                className="h-9 w-full rounded-lg border border-canopy/15 bg-field px-2.5 text-xs outline-none focus:border-canopy"
              />
            </div>
            <div>
              <label className="block text-[11px] text-ink/60 mb-1">Potassium (K)</label>
              <input
                type="number"
                min="0"
                value={potassium}
                onChange={(e) => setPotassium(e.target.value)}
                className="h-9 w-full rounded-lg border border-canopy/15 bg-field px-2.5 text-xs outline-none focus:border-canopy"
              />
            </div>
            <div>
              <label className="block text-[11px] text-ink/60 mb-1">Organic (%)</label>
              <input
                type="number"
                step="0.1"
                min="0"
                max="100"
                value={organicMatter}
                onChange={(e) => setOrganicMatter(e.target.value)}
                className="h-9 w-full rounded-lg border border-canopy/15 bg-field px-2.5 text-xs outline-none focus:border-canopy"
              />
            </div>
          </div>
        </div>

        <button
          type="submit"
          disabled={isLoading}
          className="w-full h-11 rounded-lg bg-canopy text-white text-sm font-bold flex items-center justify-center gap-2 hover:bg-canopy/90 transition-colors disabled:opacity-50"
        >
          {isLoading ? (
            <>
              <RefreshCw className="w-4 h-4 animate-spin" />
              <span>Running XGBoost Prediction...</span>
            </>
          ) : (
            <>
              <Send className="w-4 h-4" />
              <span>Predict Crop Yield</span>
            </>
          )}
        </button>
      </form>
    </div>
  );
};

export default PredictionForm;
