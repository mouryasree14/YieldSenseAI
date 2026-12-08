"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { CheckCircle, Eye, FileText, Trash2, Upload } from "lucide-react";
import AppShell from "../../components/AppShell";
import { Column, DataTable } from "../../components/DataTable";
import { useAuth } from "../../hooks/useAuth";
import { apiRequest } from "../../services/api";
import { DatasetUpload } from "../../types";
import { formatBytes } from "../../utils/format";

export default function DatasetsPage() {
  const { token } = useAuth();
  const fileRef = useRef<HTMLInputElement>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [datasets, setDatasets] = useState<DatasetUpload[]>([]);
  const [uploadMetrics, setUploadMetrics] = useState<any>(null);
  const [preview, setPreview] = useState<any>(null);
  const [uploading, setUploading] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadDatasets = useCallback(async () => {
    if (!token) return;
    try {
      setDatasets(await apiRequest<DatasetUpload[]>("/datasets", {}, token));
    } catch (err: any) {
      setError(err.message);
    }
  }, [token]);

  useEffect(() => {
    loadDatasets();
  }, [loadDatasets]);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !selectedFile) {
      setError("Please select a CSV file.");
      return;
    }
    setUploading(true);
    setError(null);
    setNotice(null);
    try {
      const formData = new FormData();
      formData.append("file", selectedFile);
      const res = await apiRequest("/datasets/upload", { method: "POST", body: formData }, token);
      setUploadMetrics(res.metrics);
      setNotice(`Uploaded and cleaned "${res.filename}" (${res.metrics?.row_count ?? 0} clean rows).`);
      setSelectedFile(null);
      if (fileRef.current) fileRef.current.value = "";
      loadDatasets();
    } catch (err: any) {
      setError(err.message || "Dataset upload failed");
    } finally {
      setUploading(false);
    }
  };

  const handlePreview = async (id: number) => {
    if (!token) return;
    setError(null);
    try {
      const data = await apiRequest(`/datasets/${id}/preview?limit=8`, {}, token);
      setPreview(data);
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleDelete = async (id: number) => {
    if (!token || !confirm("Delete this dataset?")) return;
    await apiRequest(`/datasets/${id}`, { method: "DELETE" }, token);
    if (preview?.dataset?.id === id) setPreview(null);
    setNotice("Dataset deleted.");
    loadDatasets();
  };

  const columns: Column<DatasetUpload>[] = [
    {
      key: "file",
      header: "Filename",
      render: (d) => (
        <span className="font-bold text-canopy flex items-center gap-2">
          <FileText className="h-4 w-4 text-soil shrink-0" />
          {d.filename}
        </span>
      ),
    },
    { key: "size", header: "Size", render: (d) => formatBytes(d.file_size) },
    { key: "rows", header: "Clean Rows", render: (d) => <span className="font-bold">{d.row_count}</span> },
    { key: "missing", header: "Missing Imputed", render: (d) => d.missing_values },
    { key: "dups", header: "Duplicates Removed", render: (d) => d.duplicates_removed ?? 0 },
    { key: "cols", header: "Columns", render: (d) => <span className="text-xs text-ink/70">{d.columns_found || "-"}</span> },
    {
      key: "actions",
      header: "Actions",
      render: (d) => (
        <div className="flex gap-1.5">
          <button
            type="button"
            onClick={() => handlePreview(d.id)}
            className="inline-flex items-center gap-1 rounded bg-emerald-50 px-2.5 py-1 text-xs font-bold text-emerald-800 hover:bg-emerald-100"
          >
            <Eye className="h-3.5 w-3.5" /> Inspect
          </button>
          <button
            type="button"
            onClick={() => handleDelete(d.id)}
            className="rounded bg-rose-50 p-1.5 text-rose-700 hover:bg-rose-100"
          >
            <Trash2 className="h-3.5 w-3.5" />
          </button>
        </div>
      ),
    },
  ];

  return (
    <AppShell
      title="Dataset Management"
      subtitle="Upload CSV agricultural datasets for structure validation, missing-value imputation, duplicate removal, and inspection."
    >
      {notice && (
        <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          <CheckCircle className="h-4 w-4" /> {notice}
        </div>
      )}
      {error && <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">{error}</div>}

      <div className="rounded-xl border border-canopy/10 bg-white p-5 shadow-sm">
        <h2 className="text-base font-bold text-canopy mb-3 flex items-center gap-2">
          <Upload className="h-4 w-4" /> Upload CSV Agricultural Dataset
        </h2>
        <p className="text-xs text-ink/60 mb-4">
          Requires recognizable temperature (<code className="bg-field px-1 rounded">avg_temp</code> / <code className="bg-field px-1 rounded">Temperature_C</code>) or rainfall (<code className="bg-field px-1 rounded">average_rain_fall_mm_per_year</code> / <code className="bg-field px-1 rounded">Rainfall_mm</code>) columns.
        </p>
        <form onSubmit={handleUpload} className="flex flex-wrap items-center gap-3">
          <input
            ref={fileRef}
            type="file"
            accept=".csv"
            onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
            className="rounded-lg border border-canopy/15 bg-field p-2 text-xs font-medium"
          />
          <button
            type="submit"
            disabled={uploading}
            className="h-10 rounded-lg bg-canopy px-5 text-sm font-bold text-white hover:bg-canopy/90 disabled:opacity-50"
          >
            {uploading ? "Validating & Cleaning..." : "Upload & Clean CSV"}
          </button>
        </form>

        {uploadMetrics && (
          <div className="mt-4 grid grid-cols-2 sm:grid-cols-4 gap-3 rounded-lg border border-emerald-200 bg-emerald-50/40 p-3.5 text-xs">
            <div><span className="text-ink/55 block">Clean Rows</span><strong className="text-canopy text-sm">{uploadMetrics.row_count}</strong></div>
            <div><span className="text-ink/55 block">Missing Values Imputed</span><strong className="text-canopy text-sm">{uploadMetrics.missing_values}</strong></div>
            <div><span className="text-ink/55 block">Duplicates Removed</span><strong className="text-canopy text-sm">{uploadMetrics.duplicates_removed ?? 0}</strong></div>
            <div><span className="text-ink/55 block">Invalid Rows Dropped</span><strong className="text-canopy text-sm">{uploadMetrics.invalid_rows_removed ?? 0}</strong></div>
          </div>
        )}
      </div>

      <DataTable columns={columns} data={datasets} rowKey={(d) => d.id} emptyMessage="No datasets uploaded yet." />

      {preview && (
        <div className="rounded-xl border border-canopy/10 bg-white p-5 shadow-sm space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-canopy/10 pb-2">
            <h3 className="text-sm font-bold text-canopy">
              Dataset Inspection: {preview.dataset.filename} ({preview.shape.rows} rows &times; {preview.shape.columns} cols)
            </h3>
            <button type="button" onClick={() => setPreview(null)} className="text-xs font-bold text-soil hover:underline">
              Close Preview
            </button>
          </div>
          <div className="flex flex-wrap gap-4 text-xs text-ink/75">
            <span>Numeric: <strong>{preview.numeric_columns.join(", ") || "None"}</strong></span>
            <span>Categorical: <strong>{preview.categorical_columns.join(", ") || "None"}</strong></span>
          </div>
          <div className="overflow-x-auto rounded-lg border border-canopy/10">
            <table className="w-full text-left text-xs">
              <thead className="bg-field text-canopy">
                <tr>
                  {preview.sample_rows[0] &&
                    Object.keys(preview.sample_rows[0]).map((k) => (
                      <th key={k} className="px-3 py-2 font-bold">{k}</th>
                    ))}
                </tr>
              </thead>
              <tbody>
                {preview.sample_rows.map((row: Record<string, any>, idx: number) => (
                  <tr key={idx} className="border-t border-canopy/10">
                    {Object.values(row).map((val, cIdx) => (
                      <td key={cIdx} className="px-3 py-2">{String(val)}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </AppShell>
  );
}
