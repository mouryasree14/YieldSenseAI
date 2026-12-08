import React from "react";

interface KpiCardProps {
  label: string;
  value: string | number;
  unit?: string;
  hint?: string;
  icon?: React.ReactNode;
}

export function KpiCard({ label, value, unit, hint, icon }: KpiCardProps) {
  return (
    <div className="rounded-xl border border-canopy/10 bg-white p-4 shadow-sm flex flex-col justify-between">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-semibold uppercase tracking-wider text-ink/60">{label}</span>
        {icon && <span className="text-canopy/80">{icon}</span>}
      </div>
      <div className="mt-2 flex items-baseline gap-1.5">
        <span className="text-2xl font-extrabold text-canopy">{value}</span>
        {unit && <span className="text-xs font-semibold text-soil">{unit}</span>}
      </div>
      {hint && <p className="mt-1 text-[11px] text-ink/55">{hint}</p>}
    </div>
  );
}
