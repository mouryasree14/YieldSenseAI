"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Edit, Plus, Trash2 } from "lucide-react";
import AppShell from "../../components/AppShell";
import { Column, DataTable } from "../../components/DataTable";
import SoilCard from "../../components/SoilCard";
import { useAuth } from "../../hooks/useAuth";
import { apiRequest } from "../../services/api";
import { Farm, SoilRecord } from "../../types";

export default function SoilPage() {
  const { token } = useAuth();
  const [farms, setFarms] = useState<Farm[]>([]);
  const [soils, setSoils] = useState<SoilRecord[]>([]);
  const [analysis, setAnalysis] = useState<any>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [farmId, setFarmId] = useState("");
  const [soilType, setSoilType] = useState("Loamy");
  const [phValue, setPhValue] = useState("6.5");
  const [nitrogen, setNitrogen] = useState("70");
  const [phosphorus, setPhosphorus] = useState("35");
  const [potassium, setPotassium] = useState("45");
  const [organicMatter, setOrganicMatter] = useState("2.5");
  const [moisture, setMoisture] = useState("24");
  const [fertilityLevel, setFertilityLevel] = useState("Medium");
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!token) return;
    try {
      const [farmList, soilList] = await Promise.all([
        apiRequest<Farm[]>("/farms", {}, token),
        apiRequest<SoilRecord[]>("/soils", {}, token),
      ]);
      setFarms(farmList);
      setSoils(soilList);
      if (farmList.length > 0 && !farmId) setFarmId(String(farmList[0].id));
      if (soilList.length > 0) {
        const s = soilList[0];
        const res = await apiRequest(
          "/soil-analysis",
          {
            method: "POST",
            body: JSON.stringify({
              soil_ph: s.ph_value,
              nitrogen: s.nitrogen,
              phosphorus: s.phosphorus,
              potassium: s.potassium,
              organic_matter: s.organic_matter,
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

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !farmId) return;
    setError(null);
    setNotice(null);
    try {
      const payload = {
        farm_id: parseInt(farmId, 10),
        soil_type: soilType,
        ph_value: parseFloat(phValue),
        nitrogen: nitrogen ? parseFloat(nitrogen) : null,
        phosphorus: phosphorus ? parseFloat(phosphorus) : null,
        potassium: potassium ? parseFloat(potassium) : null,
        organic_matter: organicMatter ? parseFloat(organicMatter) : null,
        moisture: moisture ? parseFloat(moisture) : null,
        fertility_level: fertilityLevel,
      };
      if (editingId) {
        await apiRequest(`/soils/${editingId}`, { method: "PUT", body: JSON.stringify(payload) }, token);
        setNotice("Soil record updated.");
      } else {
        await apiRequest("/soils", { method: "POST", body: JSON.stringify(payload) }, token);
        setNotice("Soil record added.");
      }
      setEditingId(null);
      loadData();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleDelete = async (id: number) => {
    if (!token || !confirm("Delete this soil record?")) return;
    await apiRequest(`/soils/${id}`, { method: "DELETE" }, token);
    setNotice("Soil record deleted.");
    loadData();
  };

  const columns: Column<SoilRecord>[] = [
    { key: "farm", header: "Farm", render: (s) => farms.find((f) => f.id === s.farm_id)?.farm_name || `Farm #${s.farm_id}` },
    { key: "type", header: "Soil Type", render: (s) => s.soil_type || "-" },
    { key: "ph", header: "pH", render: (s) => <span className="font-bold text-canopy">{s.ph_value}</span> },
    { key: "npk", header: "N / P / K", render: (s) => `${s.nitrogen ?? "-"} / ${s.phosphorus ?? "-"} / ${s.potassium ?? "-"}` },
    { key: "org", header: "Organic %", render: (s) => (s.organic_matter != null ? `${s.organic_matter}%` : "-") },
    { key: "fert", header: "Fertility", render: (s) => s.fertility_level || "-" },
    {
      key: "actions",
      header: "Actions",
      render: (s) => (
        <div className="flex gap-1.5">
          <button
            type="button"
            onClick={() => {
              setEditingId(s.id);
              setFarmId(String(s.farm_id));
              setSoilType(s.soil_type || "Loamy");
              setPhValue(String(s.ph_value));
              setNitrogen(s.nitrogen != null ? String(s.nitrogen) : "");
              setPhosphorus(s.phosphorus != null ? String(s.phosphorus) : "");
              setPotassium(s.potassium != null ? String(s.potassium) : "");
              setOrganicMatter(s.organic_matter != null ? String(s.organic_matter) : "");
              setMoisture(s.moisture != null ? String(s.moisture) : "");
              setFertilityLevel(s.fertility_level || "Medium");
            }}
            className="rounded bg-emerald-50 p-1.5 text-emerald-800"
          >
            <Edit className="h-3.5 w-3.5" />
          </button>
          <button type="button" onClick={() => handleDelete(s.id)} className="rounded bg-rose-50 p-1.5 text-rose-700">
            <Trash2 className="h-3.5 w-3.5" />
          </button>
        </div>
      ),
    },
  ];

  return (
    <AppShell title="Soil Information" subtitle="Log soil type, pH, N-P-K levels, organic matter, and inspect soil suitability analysis.">
      {notice && <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{notice}</div>}
      {error && <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">{error}</div>}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2 rounded-xl border border-canopy/10 bg-white p-5 shadow-sm">
          <h2 className="text-base font-bold text-canopy mb-4 flex items-center gap-2">
            <Plus className="h-4 w-4" /> {editingId ? "Edit Soil Record" : "Add Soil Measurement"}
          </h2>
          {farms.length === 0 ? (
            <p className="text-sm text-amber-800 bg-amber-50 border border-amber-200 rounded-lg p-3">
              Register a farm first before logging soil records.
            </p>
          ) : (
            <form onSubmit={handleSubmit} className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
              <div>
                <label className="block text-xs font-semibold text-ink/75 mb-1">Farm</label>
                <select value={farmId} onChange={(e) => setFarmId(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none">
                  {farms.map((f) => <option key={f.id} value={f.id}>{f.farm_name}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-ink/75 mb-1">Soil Type</label>
                <select value={soilType} onChange={(e) => setSoilType(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none">
                  <option value="Loamy">Loamy</option>
                  <option value="Clay">Clay</option>
                  <option value="Sandy">Sandy</option>
                  <option value="Alluvial">Alluvial</option>
                  <option value="Black Cotton">Black Cotton</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-ink/75 mb-1">Soil pH (0-14)</label>
                <input type="number" step="0.1" min={0} max={14} required value={phValue} onChange={(e) => setPhValue(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-ink/75 mb-1">Fertility Rating</label>
                <select value={fertilityLevel} onChange={(e) => setFertilityLevel(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none">
                  <option value="High">High</option>
                  <option value="Medium">Medium</option>
                  <option value="Low">Low</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-ink/75 mb-1">Nitrogen (N)</label>
                <input type="number" step="any" min={0} value={nitrogen} onChange={(e) => setNitrogen(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-ink/75 mb-1">Phosphorus (P)</label>
                <input type="number" step="any" min={0} value={phosphorus} onChange={(e) => setPhosphorus(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-ink/75 mb-1">Potassium (K)</label>
                <input type="number" step="any" min={0} value={potassium} onChange={(e) => setPotassium(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-ink/75 mb-1">Organic Matter (%)</label>
                <input type="number" step="0.1" min={0} max={100} value={organicMatter} onChange={(e) => setOrganicMatter(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none" />
              </div>
              <div className="sm:col-span-2 lg:col-span-4 flex gap-2">
                <button type="submit" className="h-10 rounded-lg bg-canopy px-5 text-sm font-bold text-white hover:bg-canopy/90">
                  {editingId ? "Update Soil Record" : "Save Soil Record"}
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
        <SoilCard soilData={analysis} />
      </div>

      <DataTable columns={columns} data={soils} rowKey={(s) => s.id} emptyMessage="No soil tests recorded yet." />
    </AppShell>
  );
}
