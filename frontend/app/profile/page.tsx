"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle, Save, User } from "lucide-react";
import AppShell from "../../components/AppShell";
import { useAuth } from "../../hooks/useAuth";
import { apiRequest } from "../../services/api";
import { FarmerProfile } from "../../types";

export default function ProfilePage() {
  const { token, user } = useAuth();
  const [form, setForm] = useState<FarmerProfile>({
    full_name: "",
    phone: "",
    address: "",
    region: "",
    experience_years: 0,
  });
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token) return;
    apiRequest<FarmerProfile>("/profile", {}, token)
      .then((data) => {
        setForm({
          full_name: data.full_name || "",
          phone: data.phone || "",
          address: data.address || "",
          region: data.region || "",
          experience_years: data.experience_years || 0,
        });
      })
      .catch((err) => setError(err.message));
  }, [token]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) return;
    setSaving(true);
    setMessage(null);
    setError(null);
    try {
      await apiRequest(
        "/profile",
        {
          method: "POST",
          body: JSON.stringify({
            ...form,
            experience_years: Number(form.experience_years) || 0,
          }),
        },
        token
      );
      setMessage("Farmer profile saved successfully.");
    } catch (err: any) {
      setError(err.message || "Failed to save profile");
    } finally {
      setSaving(false);
    }
  };

  return (
    <AppShell title="Farmer Profile" subtitle="Manage personal contact details, region, and farming experience.">
      {message && (
        <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          <CheckCircle className="h-4 w-4" />
          {message}
        </div>
      )}
      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">{error}</div>
      )}

      <div className="max-w-2xl rounded-xl border border-canopy/10 bg-white p-6 shadow-sm">
        <div className="flex items-center gap-3 mb-5 border-b border-canopy/10 pb-4">
          <div className="p-2.5 rounded-lg bg-emerald-50 text-canopy">
            <User className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-base font-bold text-canopy">{user?.email}</h2>
            <p className="text-xs text-ink/60">Role: {user?.role}</p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-ink/75 mb-1">Full Name</label>
              <input
                type="text"
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                placeholder="e.g. Rajesh Kumar"
                className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none focus:border-canopy"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-ink/75 mb-1">Phone Number</label>
              <input
                type="text"
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                placeholder="+91 98765 43210"
                className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none focus:border-canopy"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-ink/75 mb-1">Primary Region / State</label>
              <input
                type="text"
                value={form.region || ""}
                onChange={(e) => setForm({ ...form, region: e.target.value })}
                placeholder="e.g. Andhra Pradesh"
                className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none focus:border-canopy"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-ink/75 mb-1">Years of Experience</label>
              <input
                type="number"
                min={0}
                max={100}
                value={form.experience_years}
                onChange={(e) => setForm({ ...form, experience_years: parseInt(e.target.value || "0", 10) })}
                className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none focus:border-canopy"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-ink/75 mb-1">Farm / Residential Address</label>
            <textarea
              rows={3}
              value={form.address}
              onChange={(e) => setForm({ ...form, address: e.target.value })}
              placeholder="Village, District, State"
              className="w-full rounded-lg border border-canopy/15 bg-field p-3 text-sm outline-none focus:border-canopy"
            />
          </div>

          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-lg bg-canopy px-5 py-2.5 text-sm font-bold text-white hover:bg-canopy/90 disabled:opacity-50"
          >
            <Save className="h-4 w-4" />
            {saving ? "Saving..." : "Save Profile"}
          </button>
        </form>
      </div>
    </AppShell>
  );
}
