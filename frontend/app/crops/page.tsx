"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Edit, Plus, Trash2 } from "lucide-react";
import AppShell from "../../components/AppShell";
import { Column, DataTable } from "../../components/DataTable";
import { useAuth } from "../../hooks/useAuth";
import { apiRequest } from "../../services/api";
import { CropRecord, Farm } from "../../types";

export default function CropsPage() {
  const { token } = useAuth();
  const [farms, setFarms] = useState<Farm[]>([]);
  const [crops, setCrops] = useState<CropRecord[]>([]);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [farmId, setFarmId] = useState("");
  const [cropName, setCropName] = useState("");
  const [variety, setVariety] = useState("");
  const [season, setSeason] = useState("Kharif");
  const [sowingDate, setSowingDate] = useState("");
  const [harvestDate, setHarvestDate] = useState("");
  const [areaCultivated, setAreaCultivated] = useState("");
  const [expectedProduction, setExpectedProduction] = useState("");
  const [actualProduction, setActualProduction] = useState("");
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!token) return;
    try {
      const [farmList, cropList] = await Promise.all([
        apiRequest<Farm[]>("/farms", {}, token),
        apiRequest<CropRecord[]>("/crops", {}, token),
      ]);
      setFarms(farmList);
      setCrops(cropList);
      if (farmList.length > 0 && !farmId) {
        setFarmId(String(farmList[0].id));
      }
    } catch (err: any) {
      setError(err.message);
    }
  }, [token, farmId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const resetForm = () => {
    setEditingId(null);
    setCropName("");
    setVariety("");
    setSeason("Kharif");
    setSowingDate("");
    setHarvestDate("");
    setAreaCultivated("");
    setExpectedProduction("");
    setActualProduction("");
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !farmId) {
      setError("Please register a farm first.");
      return;
    }
    setError(null);
    setNotice(null);
    try {
      const body = JSON.stringify({
        farm_id: parseInt(farmId, 10),
        crop_name: cropName,
        variety: variety || null,
        season,
        sowing_date: sowingDate || null,
        harvest_date: harvestDate || null,
        area_cultivated: parseFloat(areaCultivated),
        expected_production: expectedProduction ? parseFloat(expectedProduction) : null,
        actual_production: actualProduction ? parseFloat(actualProduction) : null,
      });
      if (editingId) {
        await apiRequest(`/crops/${editingId}`, { method: "PUT", body }, token);
        setNotice("Crop record updated.");
      } else {
        await apiRequest("/crops", { method: "POST", body }, token);
        setNotice("Crop record added.");
      }
      resetForm();
      loadData();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleDelete = async (id: number) => {
    if (!token || !confirm("Delete this crop record?")) return;
    try {
      await apiRequest(`/crops/${id}`, { method: "DELETE" }, token);
      setNotice("Crop record deleted.");
      loadData();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const columns: Column<CropRecord>[] = [
    {
      key: "crop",
      header: "Crop & Variety",
      render: (c) => (
        <div>
          <span className="font-bold text-canopy block">{c.crop_name}</span>
          <span className="text-xs text-ink/60">{c.variety || "Standard variety"}</span>
        </div>
      ),
    },
    {
      key: "farm",
      header: "Farm",
      render: (c) => farms.find((f) => f.id === c.farm_id)?.farm_name || `Farm #${c.farm_id}`,
    },
    { key: "season", header: "Season", render: (c) => c.season || "-" },
    { key: "dates", header: "Sowing / Harvest", render: (c) => `${c.sowing_date || "-"} -> ${c.harvest_date || "-"}` },
    { key: "area", header: "Area (ha)", render: (c) => `${c.area_cultivated} ha` },
    {
      key: "prod",
      header: "Expected / Actual (kg)",
      render: (c) => `${c.expected_production ?? "-"} / ${c.actual_production ?? c.production_amount ?? "-"}`,
    },
    {
      key: "actions",
      header: "Actions",
      render: (c) => (
        <div className="flex gap-1.5">
          <button
            type="button"
            onClick={() => {
              setEditingId(c.id);
              setFarmId(String(c.farm_id));
              setCropName(c.crop_name);
              setVariety(c.variety || "");
              setSeason(c.season || "Kharif");
              setSowingDate(c.sowing_date || "");
              setHarvestDate(c.harvest_date || "");
              setAreaCultivated(String(c.area_cultivated));
              setExpectedProduction(c.expected_production != null ? String(c.expected_production) : "");
              setActualProduction(c.actual_production != null ? String(c.actual_production) : "");
            }}
            className="rounded bg-emerald-50 p-1.5 text-emerald-800 hover:bg-emerald-100"
          >
            <Edit className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={() => handleDelete(c.id)}
            className="rounded bg-rose-50 p-1.5 text-rose-700 hover:bg-rose-100"
          >
            <Trash2 className="h-3.5 w-3.5" />
          </button>
        </div>
      ),
    },
  ];

  return (
    <AppShell title="Crop Management" subtitle="Maintain cultivation records, varieties, sowing/harvest timelines, and expected vs actual production.">
      {notice && <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{notice}</div>}
      {error && <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">{error}</div>}

      <div className="rounded-xl border border-canopy/10 bg-white p-5 shadow-sm">
        <h2 className="text-base font-bold text-canopy mb-4 flex items-center gap-2">
          <Plus className="h-4 w-4" /> {editingId ? "Edit Crop Record" : "Add Crop Record"}
        </h2>
        {farms.length === 0 ? (
          <p className="text-sm text-amber-800 bg-amber-50 border border-amber-200 rounded-lg p-3">
            Register at least one farm in Farm Management before adding crop records.
          </p>
        ) : (
          <form onSubmit={handleSubmit} className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div>
              <label className="block text-xs font-semibold text-ink/75 mb-1">Farm</label>
              <select value={farmId} onChange={(e) => setFarmId(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none focus:border-canopy">
                {farms.map((f) => (
                  <option key={f.id} value={f.id}>{f.farm_name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-ink/75 mb-1">Crop Name</label>
              <input type="text" required value={cropName} onChange={(e) => setCropName(e.target.value)} placeholder="Rice, Wheat, Maize..." className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none focus:border-canopy" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-ink/75 mb-1">Crop Variety</label>
              <input type="text" value={variety} onChange={(e) => setVariety(e.target.value)} placeholder="e.g. Basmati 370" className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none focus:border-canopy" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-ink/75 mb-1">Season</label>
              <select value={season} onChange={(e) => setSeason(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none focus:border-canopy">
                <option value="Kharif">Kharif</option>
                <option value="Rabi">Rabi</option>
                <option value="Zaid">Zaid</option>
                <option value="Annual">Annual</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-ink/75 mb-1">Sowing Date</label>
              <input type="date" value={sowingDate} onChange={(e) => setSowingDate(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none focus:border-canopy" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-ink/75 mb-1">Harvest Date</label>
              <input type="date" value={harvestDate} onChange={(e) => setHarvestDate(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none focus:border-canopy" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-ink/75 mb-1">Cultivated Area (ha)</label>
              <input type="number" step="0.01" min={0.01} required value={areaCultivated} onChange={(e) => setAreaCultivated(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none focus:border-canopy" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-ink/75 mb-1">Expected Production (kg)</label>
              <input type="number" step="0.01" min={0} value={expectedProduction} onChange={(e) => setExpectedProduction(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none focus:border-canopy" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-ink/75 mb-1">Actual Production (kg)</label>
              <input type="number" step="0.01" min={0} value={actualProduction} onChange={(e) => setActualProduction(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none focus:border-canopy" />
            </div>
            <div className="sm:col-span-2 lg:col-span-3 flex items-end gap-2">
              <button type="submit" className="h-10 rounded-lg bg-canopy px-5 text-sm font-bold text-white hover:bg-canopy/90">
                {editingId ? "Update Crop" : "Save Crop Record"}
              </button>
              {editingId && (
                <button type="button" onClick={resetForm} className="h-10 rounded-lg border border-canopy/20 bg-white px-4 text-sm font-bold text-canopy">
                  Cancel
                </button>
              )}
            </div>
          </form>
        )}
      </div>

      <DataTable columns={columns} data={crops} rowKey={(c) => c.id} emptyMessage="No crop records logged yet." />
    </AppShell>
  );
}
