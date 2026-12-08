"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle, Lock, Save, Sliders } from "lucide-react";
import AppShell from "../../components/AppShell";
import { useAuth } from "../../hooks/useAuth";
import { apiRequest } from "../../services/api";

export default function SettingsPage() {
  const { token, user, refreshSession } = useAuth();
  const [preferredUnit, setPreferredUnit] = useState("kg/ha");
  const [notificationsEnabled, setNotificationsEnabled] = useState(true);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (user) {
      setPreferredUnit(user.preferred_unit || "kg/ha");
      setNotificationsEnabled(user.notifications_enabled ?? true);
    }
  }, [user]);

  const handleSavePrefs = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) return;
    setError(null);
    setNotice(null);
    try {
      await apiRequest(
        "/settings/preferences",
        {
          method: "PUT",
          body: JSON.stringify({
            preferred_unit: preferredUnit,
            notifications_enabled: notificationsEnabled,
          }),
        },
        token
      );
      await refreshSession();
      setNotice("Display and alert preferences saved.");
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) return;
    setError(null);
    setNotice(null);
    if (newPassword.length < 8) {
      setError("New password must be at least 8 characters.");
      return;
    }
    try {
      await apiRequest(
        "/settings/password",
        {
          method: "PUT",
          body: JSON.stringify({
            current_password: currentPassword,
            new_password: newPassword,
          }),
        },
        token
      );
      setCurrentPassword("");
      setNewPassword("");
      setNotice("Password updated successfully.");
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <AppShell title="Settings" subtitle="Configure dashboard units, alert preferences, and account security.">
      {notice && (
        <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          <CheckCircle className="h-4 w-4" /> {notice}
        </div>
      )}
      {error && <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">{error}</div>}

      <div className="grid gap-6 lg:grid-cols-2 max-w-4xl">
        <div className="rounded-xl border border-canopy/10 bg-white p-6 shadow-sm">
          <h2 className="text-base font-bold text-canopy mb-4 flex items-center gap-2">
            <Sliders className="h-4 w-4" /> Platform Preferences
          </h2>
          <form onSubmit={handleSavePrefs} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-ink/75 mb-1">Yield Display Unit</label>
              <select
                value={preferredUnit}
                onChange={(e) => setPreferredUnit(e.target.value)}
                className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none"
              >
                <option value="kg/ha">Kilograms per Hectare (kg/ha)</option>
                <option value="tons/ha">Metric Tons per Hectare (tons/ha)</option>
              </select>
            </div>
            <label className="flex items-center gap-2.5 text-sm text-ink/80 cursor-pointer">
              <input
                type="checkbox"
                checked={notificationsEnabled}
                onChange={(e) => setNotificationsEnabled(e.target.checked)}
                className="h-4 w-4 rounded border-canopy/30"
              />
              Enable agricultural stress and weather alerts
            </label>
            <button type="submit" className="inline-flex items-center gap-2 rounded-lg bg-canopy px-4 py-2 text-sm font-bold text-white hover:bg-canopy/90">
              <Save className="h-4 w-4" /> Save Preferences
            </button>
          </form>
        </div>

        <div className="rounded-xl border border-canopy/10 bg-white p-6 shadow-sm">
          <h2 className="text-base font-bold text-canopy mb-4 flex items-center gap-2">
            <Lock className="h-4 w-4" /> Change Password
          </h2>
          <form onSubmit={handlePasswordChange} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-ink/75 mb-1">Current Password</label>
              <input
                type="password"
                required
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-ink/75 mb-1">New Password (min 8 characters)</label>
              <input
                type="password"
                required
                minLength={8}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="h-10 w-full rounded-lg border border-canopy/15 bg-field px-3 text-sm outline-none"
              />
            </div>
            <button type="submit" className="inline-flex items-center gap-2 rounded-lg border border-canopy/20 bg-field px-4 py-2 text-sm font-bold text-canopy hover:bg-emerald-50">
              Update Password
            </button>
          </form>
        </div>
      </div>
    </AppShell>
  );
}
