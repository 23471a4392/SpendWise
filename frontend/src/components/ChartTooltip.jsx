import React from "react";
import { formatCurrency } from "../utils/format";

export default function ChartTooltip({ active, payload, label, currency = "USD" }) {
  if (!active || !payload || !payload.length) return null;

  return (
    <div
      style={{
        background: "#171C1A",
        border: "1px solid #C5A059",
        borderRadius: "10px",
        padding: "10px 13px",
        boxShadow: "0 8px 24px rgba(5, 8, 6, 0.65)",
        color: "#F2EBE0",
        fontSize: "12.5px",
      }}
    >
      {label ? (
        <div style={{ fontWeight: 600, color: "#D4AF37", marginBottom: "6px" }}>{label}</div>
      ) : null}
      {payload.map((entry, idx) => (
        <div
          key={`${entry.name}-${idx}`}
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "14px",
            marginTop: idx > 0 ? "3px" : 0,
          }}
        >
          <span style={{ display: "inline-flex", alignItems: "center", gap: "6px", color: "#B4BEB7" }}>
            <span
              style={{
                width: 8,
                height: 8,
                borderRadius: "999px",
                background: entry.color || "#10B981",
              }}
            />
            {entry.name}
          </span>
          <strong className="mono" style={{ color: "#F2EBE0" }}>
            {formatCurrency(entry.value, currency)}
          </strong>
        </div>
      ))}
    </div>
  );
}
