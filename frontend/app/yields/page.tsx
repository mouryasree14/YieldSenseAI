"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Edit, Plus, Trash2 } from "lucide-react";
import AppShell from "../../components/AppShell";
import { Column, DataTable } from "../../components/DataTable";
import { useAuth } from "../../hooks/useAuth";
import { apiRequest } from "../../services/api";
import { Farm, YieldRecord } from "../../types";

export default function YieldsPage() {
  const { token } = useAuth();
  const [farms, setFarms] = useState<Farm[]>([]);
  const [records, setRecords] = useState<YieldRecord[]>([]);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [farmId, setFarmId] = useState("");
  const [year, setYear] = useState("2025");
  const [season, setSeason] = useState("Kharif");
  const [cropName, setCropName] = useState("Rice");
  const [yieldAmount, setYieldAmount] = useState("");
  const [expectedYield, setExpectedYield] = useState("");
  const [rainfall, setRainfall] = useState("");
  const [temperature, setTemperature] = useState("");
  const [notes, setNotes] = useState("");
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!token) return;
    try {
      const [farmList, histList] = await Promise.all([
        apiRequest<Farm[]>("/farms", {}, token),
        apiRequest<YieldRecord[]>("/historical", {}, token),
      ]);
      setFarms(farmList);
      setRecords(histList);
      if (farmList.length > 0 && !farmId) setFarmId(String(farmList[0].id));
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
      const body = JSON.stringify({
        farm_id: parseInt(farmId, 10),
        year: parseInt(year, 10),
        season,
        crop_name: cropName,
        yield_amount: parseFloat(yieldAmount),
        expected_yield: expectedYield ? parseFloat(expectedYield) : null,
        rainfall: rainfall ? parseFloat(rainfall) : null,
        temperature: temperature ? parseFloat(temperature) : null,
        notes: notes || null,
      });
      if (editingId) {
        await apiRequest(`/historical/${editingId}`, { method: "PUT", body }, token);
        setNotice("Historical yield record updated.");
      } else {
        await apiRequest("/historical", { method: "POST", body }, token);
        setNotice("Historical yield record saved.");
      }
      setEditingId(null);
      setYieldAmount("");
      setExpectedYield("");
      setNotes("");
      loadData();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleDelete = async (id: number) => {
    if (!token || !confirm("Delete this historical yield record?")) return;
    await apiRequest(`/historical/${id}`, { method: "DELETE" }, token);
    setNotice("Historical record deleted.");
    loadData();
  };

  const columns: Column<YieldRecord>[] = [
    { key: "farm", header: "Farm", render: (h) => farms.find((f) => f.id === h.farm_id)?.farm_name || `Farm #${h.farm_id}` },
    { key: "year", header: "Year / Season", render: (h) => `${h.year} (${h.season || "-"})` },
    { key: "crop", header: "Crop", render: (h) => <span className="font-bold text-canopy">{h.crop_name}</span> },
    { key: "actual", header: "Actual Yield", render: (h) => <span className="font-bold">{h.yield_amount} kg/ha</span> },
    { key: "expected", header: "Expected Yield", render: (h) => (h.expected_yield != null ? `${h.expected_yield} kg/ha` : "-") },
    {
      key: "variance",
      header: "Actual vs Expected",
      render: (h) =>
        h.variance_pct != null ? (
          <span className={`font-bold ${h.variance_pct >= 0 ? "text-emerald-700" : "text-rose-700"}`}>
            {h.variance_pct >= 0 ? "+" : ""}
            {h.variance_pct}%
          </span>
        ) : (
          "-"
        ),
    },
    { key: "notes", header: "Notes", render: (h) => h.notes || "-" },
    {
      key: "actions",
      header: "Actions",
      render: (h) => (
        <div className="flex gap-1.5">
          <button
            type="button"
            onClick={() => {
              setEditingId(h.id);
              setFarmId(String(h.farm_id));
              setYear(String(h.year));
              setSeason(h.season || "Kharif");
              setCropName(h.crop_name);
              setYieldAmount(String(h.yield_amount));
              setExpectedYield(h.expected_yield != null ? String(h.expected_yield) : "");
              setRainfall(h.rainfall != null ? String(h.rainfall) : "");
              setTemperature(h.temperature != null ? String(h.temperature) : "");
              setNotes(h.notes || "");
            }}
            className="rounded bg-emerald-50 p-1.5 text-emerald-800"
          >
            <Edit className="h-3.5 w-3.5" />
          </button>
          <button type="button" onClick={() => handleDelete(h.id)} className="rounded bg-rose-50 p-1.5 text-rose-700">
            <Trash2 className="h-3.5 w-3.5" />
          </button>
        </div>
      ),
    },
  ];

  return (
    <AppShell title="Historical Yield Records" subtitle="Maintain seasonal harvest records and compare actual vs expected yield performance.">
      {notice && <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{notice}</div>}
      {error && <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">{error}</div>}

      <div className="rounded-xl border border-canopy/10 bg-white p-5 shadow-sm">
        <h2 className="text-base font-bold text-canopy mb-4 flex items-center gap-2">
          <Plus className="h-4 w-4" /> {editingId ? "Edit Historical Record" : "Add Harvest Record"}
        </h2>
        {farms.length === 0 ? (
          <p className="text-sm text-amber-800 bg-amber-50 border border-amber-200 rounded-lg p-3">
            Register a farm first before logging historical yields.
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
              <label className="block text-xs font-semibold text-ink/75 mb-1">Harvest Year</label>
              <input type="number" min={1900} max={2100} required value={year} onChange={(e) => setYear(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-ink/75 mb-1">Season</label>
              <select value={season} onChange={(e) => setSeason(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none">
                <option value="Kharif">Kharif</option>
                <option value="Rabi">Rabi</option>
                <option value="Zaid">Zaid</option>
                <option value="Annual">Annual</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-ink/75 mb-1">Crop Name</label>
              <input type="text" required value={cropName} onChange={(e) => setCropName(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-ink/75 mb-1">Actual Yield (kg/ha)</label>
              <input type="number" step="0.1" min={0} required value={yieldAmount} onChange={(e) => setYieldAmount(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-ink/75 mb-1">Expected Yield (kg/ha)</label>
              <input type="number" step="0.1" min={0} value={expectedYield} onChange={(e) => setExpectedYield(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-ink/75 mb-1">Rainfall (mm)</label>
              <input type="number" step="0.1" min={0} value={rainfall} onChange={(e) => setRainfall(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-ink/75 mb-1">Temperature (°C)</label>
              <input type="number" step="0.1" value={temperature} onChange={(e) => setTemperature(e.target.value)} className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none" />
            </div>
            <div className="sm:col-span-2 lg:col-span-3">
              <label className="block text-xs font-semibold text-ink/75 mb-1">Harvest Notes</label>
              <input type="text" value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Conditions, pest pressure, fertilizer schedule..." className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none" />
            </div>
            <div className="flex items-end gap-2">
              <button type="submit" className="h-10 rounded-lg bg-canopy px-5 text-sm font-bold text-white hover:bg-canopy/90">
                {editingId ? "Update Record" : "Save Yield"}
              </button>
            </div>
          </form>
        )}
      </div>

      <DataTable columns={columns} data={records} rowKey={(h) => h.id} emptyMessage="No historical yield records logged yet." />
    </AppShell>
  );
}
