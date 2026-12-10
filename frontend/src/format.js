const full = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 });
const compact = new Intl.NumberFormat("en-IN", { notation: "compact", maximumFractionDigits: 1 });
const day = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long", timeZone: "UTC" });
const month = new Intl.DateTimeFormat("en-GB", { month: "short", timeZone: "UTC" });

export const formatNumber = (value) => full.format(value);
export const formatRupees = (value) => `₹${full.format(value)}`;
export const formatShortRupees = (value) => `₹${compact.format(value)}`;
export const formatDay = (iso) => day.format(new Date(iso));
export const formatMonth = (iso) => month.format(new Date(iso));

/** Turn any value a database query can return into readable text. */
export function formatValue(value) {
  if (value === null || value === undefined) return "–";
  if (typeof value === "number") return formatNumber(value);
  if (Array.isArray(value)) return value.map(formatValue).join(", ");
  if (typeof value === "object") return Object.values(value).map(formatValue).join(" · ");
  return String(value);
}

export const columnName = (key) => (key === "_id" ? "group" : key.replaceAll("_", " "));
