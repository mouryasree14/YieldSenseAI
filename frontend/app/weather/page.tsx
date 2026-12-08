"use client";

import React, { useCallback, useEffect, useState } from "react";
import { CloudDownload, Edit, Plus, Trash2 } from "lucide-react";
import AppShell from "../../components/AppShell";
import { Column, DataTable } from "../../components/DataTable";
import WeatherCard from "../../components/WeatherCard";
import { useAuth } from "../../hooks/useAuth";
import { apiRequest } from "../../services/api";
import { Farm, WeatherRecord } from "../../types";

export default function WeatherPage() {
  const { token } = useAuth();
  const [farms, setFarms] = useState<Farm[]>([]);
  const [records, setRecords] = useState<WeatherRecord[]>([]);
  const [analysis, setAnalysis] = useState<any>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [farmId, setFarmId] = useState("");
  const [temp, setTemp] = useState("26.5");
  const [rainfall, setRainfall] = useState("920");
  const [humidity, setHumidity] = useState("68");
  const [condition, setCondition] = useState("Favorable");
  const [dataSource, setDataSource] = useState<"measured" | "external" | "estimated">("measured");
  const [fetchingLive, setFetchingLive] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!token) return;
    try {
      const [farmList, weatherList] = await Promise.all([
        apiRequest<Farm[]>("/farms", {}, token),
        apiRequest<WeatherRecord[]>("/weather", {}, token),
      ]);
      setFarms(farmList);
      setRecords(weatherList);
      if (farmList.length > 0 && !farmId) setFarmId(String(farmList[0].id));
      if (weatherList.length > 0) {
        const w = weatherList[0];
        const res = await apiRequest(
          "/weather-analysis",
          {
            method: "POST",
            body: JSON.stringify({
              avg_temp: w.average_temperature ?? 25,
              rainfall: w.rainfall ?? 850,
              humidity: w.humidity ?? 65,
            }),
          },
          token
        );
        setAnalysis(res);
      }
    } catch (err: any) {
      setError(err.message);
    }
  }, [token, farmId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleFetchLive = async () => {
    if (!token || !farmId) return;
    setFetchingLive(true);
    setError(null);
    setNotice(null);
    try {
      const res = await apiRequest(`/weather/fetch-live?farm_id=${farmId}&save_record=true`, { method: "POST" }, token);
      setNotice(`Fetched live external weather from ${res.provider} (${res.average_temperature}°C, ${res.humidity}% humidity).`);
      loadData();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setFetchingLive(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !farmId) return;
    setError(null);
    setNotice(null);
    try {
      const payload = {
        farm_id: parseInt(farmId, 10),
        average_temperature: temp ? parseFloat(temp) : null,
        rainfall: rainfall ? parseFloat(rainfall) : null,
        humidity: humidity ? parseFloat(humidity) : null,
        climate_condition: condition,
        data_source: dataSource,
      };
      if (editingId) {
        await apiRequest(`/weather/${editingId}`, { method: "PUT", body: JSON.stringify(payload) }, token);
        setNotice("Weather record updated.");
      } else {
        await apiRequest("/weather", { method: "POST", body: JSON.stringify(payload) }, token);
        setNotice("Weather record saved.");
      }
      setEditingId(null);
      loadData();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleDelete = async (id: number) => {
    if (!token || !confirm("Delete this weather record?")) return;
    await apiRequest(`/weather/${id}`, { method: "DELETE" }, token);
    setNotice("Weather record deleted.");
    loadData();
  };

  const columns: Column<WeatherRecord>[] = [
    { key: "farm", header: "Farm", render: (w) => farms.find((f) => f.id === w.farm_id)?.farm_name || `Farm #${w.farm_id}` },
    { key: "temp", header: "Temp (°C)", render: (w) => (w.average_temperature != null ? `${w.average_temperature} °C` : "-") },
    { key: "rain", header: "Rainfall (mm)", render: (w) => (w.rainfall != null ? `${w.rainfall} mm` : "-") },
    { key: "hum", header: "Humidity", render: (w) => (w.humidity != null ? `${w.humidity}%` : "-") },
    { key: "cond", header: "Condition", render: (w) => w.climate_condition || "-" },
    {
      key: "source",
      header: "Source",
      render: (w) => (
        <span
          className={`rounded px-2 py-0.5 text-[11px] font-bold capitalize ${
            w.data_source === "external"
              ? "bg-teal-50 text-water"
              : w.data_source === "estimated"
              ? "bg-amber-50 text-amber-800"
              : "bg-emerald-50 text-emerald-800"
          }`}
        >
          {w.data_source || "measured"}
        </span>
      ),
    },
    {
      key: "actions",
      header: "Actions",
      render: (w) => (
        <div className="flex gap-1.5">
          <button
            type="button"
            onClick={() => {
              setEditingId(w.id);
              setFarmId(String(w.farm_id));
              setTemp(w.average_temperature != null ? String(w.average_temperature) : "");
              setRainfall(w.rainfall != null ? String(w.rainfall) : "");
              setHumidity(w.humidity != null ? String(w.humidity) : "");
              setCondition(w.climate_condition || "Favorable");
              setDataSource((w.data_source as any) || "measured");
            }}
            className="rounded bg-emerald-50 p-1.5 text-emerald-800"
          >
            <Edit className="h-3.5 w-3.5" />
          </button>
          <button type="button" onClick={() => handleDelete(w.id)} className="rounded bg-rose-50 p-1.5 text-rose-700">
            <Trash2 className="h-3.5 w-3.5" />
          </button>
        </div>
      ),
    },
  ];

  return (
    <AppShell title="Weather Information" subtitle="Log measured climate conditions or fetch live external Open-Meteo observations per farm.">
      {notice && <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{notice}</div>}
      {error && <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">{error}</div>}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2 rounded-xl border border-canopy/10 bg-white p-5 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
            <h2 className="text-base font-bold text-canopy flex items-center gap-2">
              <Plus className="h-4 w-4" /> {editingId ? "Edit Weather Record" : "Log Weather Observation"}
            </h2>
            {farms.length > 0 && (
              <button
                type="button"
                onClick={handleFetchLive}
                disabled={fetchingLive}
                className="inline-flex items-center gap-1.5 rounded-lg border border-water/30 bg-teal-50 px-3 py-1.5 text-xs font-bold text-water hover:bg-teal-100 disabled:opacity-50"
              >
                <CloudDownload className="h-3.5 w-3.5" />
                {fetchingLive ? "Fetching..." : "Fetch Live External Weather"}
              </button>
            )}
          </div>

          {farms.length === 0 ? (
            <p className="text-sm text-amber-800 bg-amber-50 border border-amber-200 rounded-lg p-3">
              Register a farm first before logging weather records.
            </p>
          ) : (
            <form onSubmit={handleSubmit} className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3.5">
              <div>
                <label className="block text-xs font-semibold text-ink/75 mb-1">Farm</label>
                <select value={farmId} onChange={(e) => setFarmId(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none">
                  {farms.map((f) => <option key={f.id} value={f.id}>{f.farm_name}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-ink/75 mb-1">Temperature (°C)</label>
                <input type="number" step="0.1" value={temp} onChange={(e) => setTemp(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-ink/75 mb-1">Rainfall (mm)</label>
                <input type="number" step="0.1" min={0} value={rainfall} onChange={(e) => setRainfall(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-ink/75 mb-1">Humidity (%)</label>
                <input type="number" step="0.1" min={0} max={100} value={humidity} onChange={(e) => setHumidity(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-ink/75 mb-1">Condition</label>
                <input type="text" value={condition} onChange={(e) => setCondition(e.target.value)} placeholder="Sunny, Rainy, Humid..." className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-ink/75 mb-1">Measurement Source</label>
                <select value={dataSource} onChange={(e) => setDataSource(e.target.value as any)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none">
                  <option value="measured">Measured (On-Farm)</option>
                  <option value="external">External Provider</option>
                  <option value="estimated">Estimated</option>
                </select>
              </div>
              <div className="sm:col-span-2 lg:col-span-3 flex gap-2">
                <button type="submit" className="h-10 rounded-lg bg-canopy px-5 text-sm font-bold text-white hover:bg-canopy/90">
                  {editingId ? "Update Weather" : "Save Weather Log"}
                </button>
                {editingId && (
                  <button type="button" onClick={() => setEditingId(null)} className="h-10 rounded-lg border border-canopy/20 bg-white px-4 text-sm font-bold text-canopy">
                    Cancel
                  </button>
                )}
              </div>
            </form>
          )}
        </div>
        <WeatherCard weatherData={analysis} />
      </div>

      <DataTable columns={columns} data={records} rowKey={(w) => w.id} emptyMessage="No weather records logged yet." />
    </AppShell>
  );
}
