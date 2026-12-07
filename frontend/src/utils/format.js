export const CHART_COLORS = [
  "#10B981", // Emerald
  "#D4AF37", // Muted Gold
  "#34D399", // Bright Emerald
  "#E07A5F", // Warm Coral
  "#C5A059", // Antique Gold
  "#81B29A", // Sage Forest
  "#E5A93C", // Amber Gold
  "#A3B18A", // Olive Sage
  "#B08968", // Warm Bronze
  "#6B9080", // Deep Sage
];

export const CURRENCY_SYMBOLS = {
  USD: "$",
  EUR: "€",
  GBP: "£",
  INR: "₹",
  CAD: "CA$",
  AUD: "A$",
  JPY: "¥",
};

export function formatCurrency(amount, currency = "USD") {
  const num = Number(amount || 0);
  try {
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: currency || "USD",
      maximumFractionDigits: currency === "JPY" ? 0 : 2,
    }).format(num);
  } catch {
    const sym = CURRENCY_SYMBOLS[currency] || "$";
    return `${sym}${num.toFixed(2)}`;
  }
}

export function formatDate(isoDate, formatPref = "YYYY-MM-DD") {
  if (!isoDate) return "—";
  const clean = String(isoDate).slice(0, 10);
  const parts = clean.split("-");
  if (parts.length !== 3) return clean;
  const [y, m, d] = parts;
  if (formatPref === "MM/DD/YYYY") return `${m}/${d}/${y}`;
  if (formatPref === "DD/MM/YYYY") return `${d}/${m}/${y}`;
  if (formatPref === "DD MMM YYYY") {
    const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    const mName = months[Math.max(0, Math.min(11, parseInt(m, 10) - 1))];
    return `${d} ${mName} ${y}`;
  }
  return `${y}-${m}-${d}`;
}

export function todayISO() {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

export function formatMonthYear(month, year) {
  const months = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
  ];
  return `${months[(month - 1) % 12]} ${year}`;
}
