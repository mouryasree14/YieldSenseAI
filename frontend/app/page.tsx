"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, BarChart3, CloudRain, Cpu, FileText, Layers, ShieldCheck, Sprout, Tractor } from "lucide-react";
import { useAuth } from "../hooks/useAuth";
import { apiRequest } from "../services/api";

export default function LandingPage() {
  const { token } = useAuth();
  const [status, setStatus] = useState<{ api: string; model: string }>({ api: "Checking...", model: "Checking..." });

  useEffect(() => {
    apiRequest("/health")
      .then((res) => {
        setStatus({
          api: res?.database_status === "ready" ? "Connected" : "Degraded",
          model: res?.model_status === "ready" ? `${res.model_type} (${res.model_version || "v2"})` : "Not Trained",
        });
      })
      .catch(() => setStatus({ api: "Offline", model: "Unavailable" }));
  }, []);

  return (
    <div className="min-h-screen bg-field text-ink flex flex-col">
      <header className="border-b border-canopy/10 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="grid h-10 w-10 place-items-center rounded-lg bg-canopy text-white">
              <Sprout className="h-6 w-6 text-emerald-300" />
            </div>
            <div>
              <span className="text-lg font-bold text-canopy block leading-none">YieldSense AI</span>
              <span className="text-xs text-soil font-medium">Crop Yield Prediction &amp; Agricultural Analytics</span>
            </div>
          </div>
          <div className="flex items-center gap-3">
            {token ? (
              <Link
                href="/dashboard"
                className="inline-flex items-center gap-2 rounded-lg bg-canopy px-4 py-2 text-sm font-bold text-white hover:bg-canopy/90"
              >
                Open Dashboard <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link
                  href="/login"
                  className="rounded-lg border border-canopy/20 bg-white px-4 py-2 text-sm font-bold text-canopy hover:bg-field"
                >
                  Sign In
                </Link>
                <Link
                  href="/register"
                  className="rounded-lg bg-canopy px-4 py-2 text-sm font-bold text-white hover:bg-canopy/90"
                >
                  Create Account
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl flex-1 px-6 py-12 space-y-14">
        <section className="grid gap-10 lg:grid-cols-12 lg:items-center">
          <div className="lg:col-span-7 space-y-5">
            <span className="inline-block rounded-full bg-emerald-100 px-3 py-1 text-xs font-bold text-canopy">
              AI-Powered Agricultural Decision Support
            </span>
            <h1 className="text-4xl lg:text-5xl font-extrabold tracking-tight text-canopy leading-tight">
              Forecast Crop Productivity With Precision Soil &amp; Weather Intelligence
            </h1>
            <p className="text-base text-ink/75 leading-relaxed max-w-2xl">
              YieldSense AI combines farm records, soil nutrient testing, climate monitoring, and an evaluated XGBoost
              regression pipeline to forecast crop yields, identify agricultural risks, and export actionable reports.
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link
                href={token ? "/dashboard" : "/register"}
                className="inline-flex items-center gap-2 rounded-lg bg-canopy px-5 py-3 text-sm font-bold text-white hover:bg-canopy/90 shadow-sm"
              >
                {token ? "Go to Farmer Dashboard" : "Get Started Free"} <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                href="/login"
                className="inline-flex items-center gap-2 rounded-lg border border-canopy/20 bg-white px-5 py-3 text-sm font-bold text-canopy hover:bg-field"
              >
                Farmer Login
              </Link>
            </div>
            <div className="flex flex-wrap gap-4 pt-2 text-xs text-ink/65">
              <span>
                Backend API: <strong className="text-canopy">{status.api}</strong>
              </span>
              <span>
                ML Engine: <strong className="text-canopy">{status.model}</strong>
              </span>
            </div>
          </div>

          <div className="lg:col-span-5 grid gap-4 sm:grid-cols-2">
            {[
              { icon: Tractor, title: "Farm & Crop Registry", desc: "Track locations, acreage, varieties, sowing dates, and harvest records." },
              { icon: Layers, title: "Soil & Weather Analysis", desc: "Monitor pH, N-P-K nutrients, rainfall, and live external climate feeds." },
              { icon: Cpu, title: "XGBoost Yield Engine", desc: "Trained on 25,000+ FAO observations with MAE, RMSE, and R² transparency." },
              { icon: BarChart3, title: "Risk & PDF Reporting", desc: "Evidence-based recommendations, stress alerts, and downloadable PDF/CSV." },
              { icon: FileText, title: "Dataset Pipeline", desc: "Upload CSV datasets with automated cleaning, deduplication, and validation." },
              { icon: ShieldCheck, title: "Role-Based Access", desc: "JWT-secured Farmer, Agriculture Expert, and Administrator workspaces." },
            ].map((card) => {
              const Icon = card.icon;
              return (
                <div key={card.title} className="rounded-xl border border-canopy/10 bg-white p-4 shadow-sm">
                  <div className="mb-2.5 inline-flex h-9 w-9 items-center justify-center rounded-lg bg-emerald-50 text-canopy">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h2 className="text-sm font-bold text-canopy">{card.title}</h2>
                  <p className="mt-1 text-xs text-ink/65 leading-relaxed">{card.desc}</p>
                </div>
              );
            })}
          </div>
        </section>

        <section className="rounded-2xl border border-canopy/10 bg-white p-6 shadow-sm">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-canopy/10 pb-4 mb-5">
            <div>
              <h2 className="text-lg font-bold text-canopy">End-to-End Agricultural Workflow</h2>
              <p className="text-xs text-ink/60">From field registration to machine-learning yield prediction and reporting</p>
            </div>
            <CloudRain className="h-6 w-6 text-water" />
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4 text-xs">
            {[
              { step: "01", title: "Register & Onboard", text: "Create your account, complete your farmer profile, and register farms with coordinates." },
              { step: "02", title: "Log Field Conditions", text: "Record crops, soil pH & N-P-K levels, weather measurements, and historical harvests." },
              { step: "03", title: "Forecast Yield & Risks", text: "Run the XGBoost regression model to predict kg/ha yield and flag weather or soil risks." },
              { step: "04", title: "Analyze & Export", text: "Inspect multi-chart productivity analytics and download PDF and CSV decision reports." },
            ].map((item) => (
              <div key={item.step} className="rounded-lg border border-canopy/10 bg-field/60 p-4">
                <span className="text-[11px] font-extrabold text-soil">STEP {item.step}</span>
                <h3 className="mt-1 text-sm font-bold text-canopy">{item.title}</h3>
                <p className="mt-1 text-ink/70 leading-relaxed">{item.text}</p>
              </div>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
