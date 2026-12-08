"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Activity,
  BarChart3,
  CloudRain,
  Cpu,
  Database,
  FileText,
  History,
  Layers,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  ShieldAlert,
  Sprout,
  Tractor,
  User,
  X,
} from "lucide-react";
import { useAuth } from "../hooks/useAuth";
import { apiRequest } from "../services/api";

interface AppShellProps {
  title: string;
  subtitle?: string;
  children: React.ReactNode;
}

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/farms", label: "Farm Management", icon: Tractor },
  { href: "/crops", label: "Crop Management", icon: Sprout },
  { href: "/soil", label: "Soil Information", icon: Layers },
  { href: "/weather", label: "Weather Information", icon: CloudRain },
  { href: "/yields", label: "Historical Yields", icon: History },
  { href: "/predict", label: "Yield Prediction & AI", icon: Cpu },
  { href: "/datasets", label: "Dataset Management", icon: FileText },
  { href: "/profile", label: "Farmer Profile", icon: User },
  { href: "/settings", label: "Settings", icon: Settings },
];

export default function AppShell({ title, subtitle, children }: AppShellProps) {
  const pathname = usePathname();
  const router = useRouter();
  const { token, user, isReady, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [health, setHealth] = useState<{ backend: string; model: string }>({
    backend: "Checking",
    model: "Checking",
  });

  useEffect(() => {
    if (isReady && !token) {
      router.replace("/login");
    }
  }, [isReady, token, router]);

  useEffect(() => {
    let active = true;
    apiRequest("/health")
      .then((res) => {
        if (!active) return;
        setHealth({
          backend: res?.database_status === "ready" ? "Online" : "Degraded",
          model: res?.model_status === "ready" ? res?.model_type || "XGBRegressor" : "Missing",
        });
      })
      .catch(() => {
        if (active) setHealth({ backend: "Offline", model: "Unavailable" });
      });
    return () => {
      active = false;
    };
  }, []);

  if (!isReady || !token) {
    return (
      <div className="min-h-screen bg-field flex items-center justify-center">
        <div className="rounded-xl border border-canopy/10 bg-white px-6 py-4 shadow-sm text-sm font-semibold text-canopy flex items-center gap-3">
          <Activity className="h-5 w-5 animate-pulse text-emerald-600" />
          Validating session...
        </div>
      </div>
    );
  }

  const handleLogout = async () => {
    await logout();
    router.push("/login");
  };

  return (
    <div className="min-h-screen bg-field text-ink flex flex-col">
      {/* Top Navbar */}
      <header className="sticky top-0 z-40 border-b border-canopy/10 bg-white/95 backdrop-blur-sm">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(!mobileOpen)}
              className="lg:hidden rounded-lg border border-canopy/15 p-2 text-canopy hover:bg-field"
              aria-label="Toggle navigation"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
            <Link href="/dashboard" className="flex items-center gap-2.5">
              <div className="grid h-9 w-9 place-items-center rounded-lg bg-canopy text-white">
                <Sprout className="h-5 w-5 text-emerald-300" />
              </div>
              <div>
                <span className="text-base font-bold tracking-tight text-canopy block leading-none">YieldSense AI</span>
                <span className="text-[11px] font-medium text-soil">Precision Agriculture Platform</span>
              </div>
            </Link>
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden md:flex items-center gap-3 rounded-full border border-canopy/10 bg-field px-3.5 py-1.5 text-xs font-medium text-ink/75">
              <span className="flex items-center gap-1.5">
                <Database className="h-3.5 w-3.5 text-water" />
                API:
                <span className={health.backend === "Online" ? "font-bold text-emerald-700" : "font-bold text-rose-700"}>
                  {health.backend}
                </span>
              </span>
              <span className="h-3 w-px bg-canopy/15" />
              <span className="flex items-center gap-1.5">
                <BarChart3 className="h-3.5 w-3.5 text-canopy" />
                ML: <span className="font-bold text-canopy">{health.model}</span>
              </span>
            </div>

            {user && (
              <div className="flex items-center gap-2.5">
                <div className="hidden sm:flex flex-col text-right">
                  <span className="text-xs font-semibold text-ink">{user.email}</span>
                  <span className="text-[10px] font-bold uppercase tracking-wider text-soil">{user.role}</span>
                </div>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-100"
                  title="Sign out"
                >
                  <LogOut className="h-3.5 w-3.5" />
                  <span className="hidden sm:inline">Logout</span>
                </button>
              </div>
            )}
          </div>
        </div>
      </header>

      {/* Main Content Layout */}
      <div className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6">
        <div className="grid gap-6 lg:grid-cols-[240px_1fr]">
          {/* Sidebar */}
          <aside
            className={`${
              mobileOpen ? "block" : "hidden"
            } lg:block rounded-xl border border-canopy/10 bg-white p-3.5 shadow-sm h-fit`}
          >
            <div className="px-2.5 pb-2 mb-1 border-b border-canopy/10">
              <span className="text-[10px] font-bold uppercase tracking-widest text-soil">Workspace</span>
            </div>
            <nav className="space-y-1">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const active = pathname === item.href;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={() => setMobileOpen(false)}
                    className={`flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-semibold transition-colors ${
                      active
                        ? "bg-canopy text-white shadow-sm"
                        : "text-ink/75 hover:bg-field hover:text-canopy"
                    }`}
                  >
                    <Icon className="h-4 w-4 shrink-0" />
                    <span>{item.label}</span>
                  </Link>
                );
              })}

              {user?.role === "Admin" && (
                <>
                  <div className="my-2 h-px bg-canopy/10" />
                  <Link
                    href="/admin"
                    onClick={() => setMobileOpen(false)}
                    className={`flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-bold transition-colors ${
                      pathname === "/admin"
                        ? "bg-amber-700 text-white"
                        : "bg-amber-50 text-amber-800 hover:bg-amber-100"
                    }`}
                  >
                    <ShieldAlert className="h-4 w-4 shrink-0" />
                    <span>Admin Console</span>
                  </Link>
                </>
              )}
            </nav>
          </aside>

          {/* Page Body */}
          <main className="min-w-0 space-y-6">
            <div className="border-b border-canopy/10 pb-3">
              <h1 className="text-2xl font-bold tracking-tight text-canopy">{title}</h1>
              {subtitle && <p className="mt-1 text-sm text-ink/65">{subtitle}</p>}
            </div>
            {children}
          </main>
        </div>
      </div>
    </div>
  );
}
