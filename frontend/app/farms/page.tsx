"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Download, Edit, FileText, MapPin, Plus, Trash2 } from "lucide-react";
import AppShell from "../../components/AppShell";
import { Column, DataTable } from "../../components/DataTable";
import { useAuth } from "../../hooks/useAuth";
import { apiRequest, downloadAuthorizedFile } from "../../services/api";
import { Farm } from "../../types";

export default function FarmsPage() {
  const { token } = useAuth();
  const [farms, setFarms] = useState<Farm[]>([]);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [farmName, setFarmName] = useState("");
  const [location, setLocation] = useState("");
  const [latitude, setLatitude] = useState("16.5");
  const [longitude, setLongitude] = useState("80.6");
  const [farmSize, setFarmSize] = useState("5.0");
  const [soilType, setSoilType] = useState("Loamy");
  const [irrigationType, setIrrigationType] = useState("Drip");
  const [cropsGrown, setCropsGrown] = useState("Rice, Maize");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const loadFarms = useCallback(async () => {
    if (!token) return;
    try {
      setFarms(await apiRequest<Farm[]>("/farms", {}, token));
    } catch (err: any) {
      setError(err.message);
    }
  }, [token]);

  useEffect(() => {
    loadFarms();
  }, [loadFarms]);

  const resetForm = () => {
    setEditingId(null);
    setFarmName("");
    setLocation("");
    setLatitude("16.5");
    setLongitude("80.6");
    setFarmSize("5.0");
    setSoilType("Loamy");
    setIrrigationType("Drip");
    setCropsGrown("");
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) return;
    setLoading(true);
    setError(null);
    setNotice(null);
    try {
      const body = JSON.stringify({
        farm_name: farmName,
        location: location || null,
        latitude: parseFloat(latitude),
        longitude: parseFloat(longitude),
        farm_size: parseFloat(farmSize),
        soil_type: soilType,
        irrigation_type: irrigationType,
        crops_grown: cropsGrown || null,
      });
      if (editingId) {
        await apiRequest(`/farms/${editingId}`, { method: "PUT", body }, token);
        setNotice("Farm updated.");
      } else {
        await apiRequest("/farms", { method: "POST", body }, token);
        setNotice("Farm registered.");
      }
      resetForm();
      loadFarms();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id: number) => {
    if (!token || !confirm("Delete this farm and its linked records?")) return;
    try {
      await apiRequest(`/farms/${id}`, { method: "DELETE" }, token);
      setNotice("Farm deleted.");
      loadFarms();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const columns: Column<Farm>[] = [
    {
      key: "name",
      header: "Farm",
      render: (f) => (
        <div>
          <span className="font-bold text-canopy block">{f.farm_name}</span>
          <span className="text-xs text-ink/60 flex items-center gap-1">
            <MapPin className="h-3 w-3" /> {f.location || `${f.latitude.toFixed(2)}, ${f.longitude.toFixed(2)}`}
          </span>
        </div>
      ),
    },
    { key: "size", header: "Area (ha)", render: (f) => <span className="font-semibold">{f.farm_size} ha</span> },
    { key: "soil", header: "Soil & Irrigation", render: (f) => `${f.soil_type || "-"} / ${f.irrigation_type || "-"}` },
    { key: "crops", header: "Crops Grown", render: (f) => f.crops_grown || "-" },
    {
      key: "actions",
      header: "Actions & Reports",
      render: (f) => (
        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={() => {
              setEditingId(f.id);
              setFarmName(f.farm_name);
              setLocation(f.location || "");
              setLatitude(String(f.latitude));
              setLongitude(String(f.longitude));
              setFarmSize(String(f.farm_size));
              setSoilType(f.soil_type || "Loamy");
              setIrrigationType(f.irrigation_type || "Drip");
              setCropsGrown(f.crops_grown || "");
            }}
            className="rounded bg-emerald-50 p-1.5 text-emerald-800 hover:bg-emerald-100"
            title="Edit farm"
          >
            <Edit className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={() => token && downloadAuthorizedFile(`/reports/farms/${f.id}/export-pdf`, `farm_${f.id}_report.pdf`, token)}
            className="rounded bg-field p-1.5 text-canopy hover:bg-emerald-100"
            title="Download Farm PDF"
          >
            <FileText className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={() => token && downloadAuthorizedFile(`/reports/farms/${f.id}/export-csv`, `farm_${f.id}_report.csv`, token)}
            className="rounded bg-field p-1.5 text-water hover:bg-teal-100"
            title="Download Farm CSV"
          >
            <Download className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={() => handleDelete(f.id)}
            className="rounded bg-rose-50 p-1.5 text-rose-700 hover:bg-rose-100"
            title="Delete farm"
          >
            <Trash2 className="h-3.5 w-3.5" />
          </button>
        </div>
      ),
    },
  ];

  return (
    <AppShell title="Farm Management" subtitle="Register agricultural land parcels, geographical coordinates, soil baselines, and export farm reports.">
      {notice && <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{notice}</div>}
      {error && <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">{error}</div>}

      <div className="rounded-xl border border-canopy/10 bg-white p-5 shadow-sm">
        <h2 className="text-base font-bold text-canopy mb-4 flex items-center gap-2">
          <Plus className="h-4 w-4" /> {editingId ? "Edit Farm" : "Register New Farm"}
        </h2>
        <form onSubmit={handleSubmit} className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div>
            <label className="block text-xs font-semibold text-ink/75 mb-1">Farm Name</label>
            <input type="text" required minLength={2} value={farmName} onChange={(e) => setFarmName(e.target.value)} placeholder="Green Valley Plot" className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none focus:border-canopy" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-ink/75 mb-1">Location / District</label>
            <input type="text" value={location} onChange={(e) => setLocation(e.target.value)} placeholder="Guntur, AP" className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none focus:border-canopy" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-ink/75 mb-1">Latitude</label>
            <input type="number" step="any" min={-90} max={90} required value={latitude} onChange={(e) => setLatitude(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none focus:border-canopy" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-ink/75 mb-1">Longitude</label>
            <input type="number" step="any" min={-180} max={180} required value={longitude} onChange={(e) => setLongitude(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none focus:border-canopy" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-ink/75 mb-1">Land Area (Hectares)</label>
            <input type="number" step="0.01" min={0.01} required value={farmSize} onChange={(e) => setFarmSize(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none focus:border-canopy" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-ink/75 mb-1">Soil Type</label>
            <select value={soilType} onChange={(e) => setSoilType(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none focus:border-canopy">
              <option value="Loamy">Loamy</option>
              <option value="Clay">Clay</option>
              <option value="Sandy">Sandy</option>
              <option value="Alluvial">Alluvial</option>
              <option value="Black Cotton">Black Cotton</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-ink/75 mb-1">Irrigation Type</label>
            <select value={irrigationType} onChange={(e) => setIrrigationType(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none focus:border-canopy">
              <option value="Drip">Drip</option>
              <option value="Sprinkler">Sprinkler</option>
              <option value="Canal">Canal</option>
              <option value="Rainfed">Rainfed</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-ink/75 mb-1">Primary Crops Grown</label>
            <input type="text" value={cropsGrown} onChange={(e) => setCropsGrown(e.target.value)} placeholder="Rice, Wheat" className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none focus:border-canopy" />
          </div>
          <div className="sm:col-span-2 lg:col-span-4 flex gap-2">
            <button type="submit" disabled={loading} className="h-10 rounded-lg bg-canopy px-5 text-sm font-bold text-white hover:bg-canopy/90 disabled:opacity-50">
              {loading ? "Saving..." : editingId ? "Update Farm" : "Add Farm"}
            </button>
            {editingId && (
              <button type="button" onClick={resetForm} className="h-10 rounded-lg border border-canopy/20 bg-white px-4 text-sm font-bold text-canopy hover:bg-field">
                Cancel
              </button>
            )}
          </div>
        </form>
      </div>

      <DataTable columns={columns} data={farms} rowKey={(f) => f.id} emptyMessage="No farms registered yet. Add your first farm above." />
    </AppShell>
  );
}
