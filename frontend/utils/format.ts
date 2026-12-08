export function formatYield(value: number | null | undefined, unit: string = "kg/ha"): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "0";
  }
  const converted = unit === "tons/ha" ? value / 1000 : value;
  return converted.toLocaleString(undefined, {
    maximumFractionDigits: unit === "tons/ha" ? 2 : 1,
  });
}

export function formatDate(value?: string | null): string {
  if (!value) return "-";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
}

export function formatBytes(bytes: number): string {
  if (!bytes) return "0 B";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}
