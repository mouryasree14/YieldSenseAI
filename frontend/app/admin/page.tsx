"use client";

import React, { useCallback, useEffect, useState } from "react";
import AppShell from "../../components/AppShell";
import { Column, DataTable } from "../../components/DataTable";
import { KpiCard } from "../../components/KpiCard";
import { useAuth } from "../../hooks/useAuth";
import { apiRequest } from "../../services/api";
import { formatDate } from "../../utils/format";

export default function AdminPage() {
  const { token, user } = useAuth();
  const [users, setUsers] = useState<any[]>([]);
  const [stats, setStats] = useState<Record<string, number>>({});
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadAdmin = useCallback(async () => {
    if (!token || user?.role !== "Admin") return;
    try {
      const [userList, sysStats] = await Promise.all([
        apiRequest<any[]>("/admin/users", {}, token),
        apiRequest<Record<string, number>>("/admin/statistics", {}, token),
      ]);
      setUsers(userList);
      setStats(sysStats);
    } catch (err: any) {
      setError(err.message);
    }
  }, [token, user]);

  useEffect(() => {
    loadAdmin();
  }, [loadAdmin]);

  const handleRoleChange = async (userId: number, role: string) => {
    if (!token) return;
    setError(null);
    setNotice(null);
    try {
      await apiRequest(`/admin/users/${userId}/role`, { method: "PATCH", body: JSON.stringify({ role }) }, token);
      setNotice(`Updated user #${userId} role to ${role}.`);
      loadAdmin();
    } catch (err: any) {
      setError(err.message);
    }
  };

  if (user && user.role !== "Admin") {
    return (
      <AppShell title="Admin Console" subtitle="Restricted system administration area.">
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-6 text-sm font-medium text-amber-900">
          Administrator privileges are required to view this page.
        </div>
      </AppShell>
    );
  }

  const columns: Column<any>[] = [
    { key: "id", header: "ID", render: (u) => `#${u.id}` },
    { key: "email", header: "Email", render: (u) => <span className="font-bold text-canopy">{u.email}</span> },
    {
      key: "role",
      header: "Role",
      render: (u) => (
        <select
          value={u.role}
          onChange={(e) => handleRoleChange(u.id, e.target.value)}
          className="h-8 rounded border border-canopy/20 bg-field px-2 text-xs font-semibold"
        >
          <option value="Farmer">Farmer</option>
          <option value="Agriculture Expert">Agriculture Expert</option>
          <option value="Admin">Admin</option>
        </select>
      ),
    },
    { key: "created", header: "Registered", render: (u) => formatDate(u.created_at) },
  ];

  return (
    <AppShell title="Admin Console" subtitle="Manage platform user roles and inspect database record counts.">
      {notice && <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{notice}</div>}
      {error && <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">{error}</div>}

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <KpiCard label="Total Users" value={stats.users ?? 0} />
        <KpiCard label="Total Farms" value={stats.farms ?? 0} />
        <KpiCard label="Predictions Logged" value={stats.prediction_logs ?? 0} />
        <KpiCard label="Datasets Uploaded" value={stats.dataset_uploads ?? 0} />
      </div>

      <DataTable columns={columns} data={users} rowKey={(u) => u.id} emptyMessage="No users found." />
    </AppShell>
  );
}
