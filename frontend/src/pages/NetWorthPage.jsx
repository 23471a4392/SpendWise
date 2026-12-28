import React, { useCallback, useEffect, useState } from "react";
import { Area, AreaChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Camera, Landmark, Trash2, TrendingUp } from "lucide-react";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate } from "../utils/format";
import StatCard from "../components/StatCard";
import ChartTooltip from "../components/ChartTooltip";

export default function NetWorthPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [data, setData] = useState(null);
  const [note, setNote] = useState("");
  const [loading, setLoading] = useState(true);
  const [capturing, setCapturing] = useState(false);

  const currency = user?.currency || "USD";
  const dateFormat = user?.date_format || "YYYY-MM-DD";

  const loadHistory = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiRequest("/net-worth/history");
      setData(res);
    } catch (err) {
      showToast(err.message || "Failed to load net worth history.", "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const handleCapture = async (e) => {
    e.preventDefault();
    if (capturing) return;
    setCapturing(true);
    try {
      await apiRequest("/net-worth/snapshots", { method: "POST", body: { note } });
      showToast("Net worth snapshot captured.");
      setNote("");
      loadHistory();
    } catch (err) {
      showToast(err.message || "Failed to capture snapshot.", "error");
    } finally {
      setCapturing(false);
    }
  };

  const handleDelete = async (id) => {
    try {
      await apiRequest(`/net-worth/snapshots/${id}`, { method: "DELETE" });
      showToast("Snapshot removed.");
      loadHistory();
    } catch (err) {
      showToast(err.message || "Delete failed.", "error");
    }
  };

  const curr = data?.current || {};
  const snapshots = data?.snapshots || [];

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Net Worth Timeline</h1>
          <p className="page-subtitle">
            Capture point-in-time balance sheet snapshots and track assets, liabilities, and net worth growth.
          </p>
        </div>
        <form onSubmit={handleCapture} style={{ display: "flex", gap: "8px", alignItems: "center" }}>
          <input
            type="text"
            className="form-control"
            style={{ width: 210 }}
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder="Snapshot note (optional)"
          />
          <button type="submit" className="btn btn-primary" disabled={capturing}>
            <Camera size={15} /> {capturing ? "Saving..." : "Capture Snapshot"}
          </button>
        </form>
      </div>

      <div className="grid-kpi">
        <StatCard title="Current Net Worth" value={formatCurrency(curr.net_worth, currency)} subtitle={`Delta: ${data?.delta_since_first >= 0 ? "+" : ""}${formatCurrency(data?.delta_since_first, currency)} (${data?.delta_pct || 0}%)`} icon={Landmark} tone="gold" />
        <StatCard title="Total Assets" value={formatCurrency(curr.total_assets, currency)} subtitle={`Cash ${formatCurrency(curr.cash_balance, currency)} · Invest ${formatCurrency(curr.investments_total, currency)}`} icon={TrendingUp} tone="emerald" />
        <StatCard title="Savings Goals" value={formatCurrency(curr.savings_total, currency)} icon={TrendingUp} tone="emerald" />
        <StatCard title="Total Liabilities" value={formatCurrency(curr.liabilities_total, currency)} icon={Landmark} tone="coral" />
      </div>

      <div className="card" style={{ marginBottom: "18px" }}>
        <div className="card-header">
          <h3 className="card-title">Assets vs Liabilities & Net Worth Progression</h3>
        </div>
        {snapshots.length ? (
          <div style={{ width: "100%", height: 290 }}>
            <ResponsiveContainer>
              <AreaChart data={snapshots}>
                <CartesianGrid stroke="rgba(180,190,183,0.1)" strokeDasharray="3 3" />
                <XAxis dataKey="snapshot_date" stroke="#849188" fontSize={12} />
                <YAxis stroke="#849188" fontSize={12} />
                <Tooltip content={<ChartTooltip currency={currency} />} />
                <Legend wrapperStyle={{ fontSize: "12px", color: "#B4BEB7" }} />
                <Area type="monotone" dataKey="total_assets" name="Total Assets" stroke="#10B981" fill="rgba(16, 185, 129, 0.18)" strokeWidth={2} />
                <Area type="monotone" dataKey="net_worth" name="Net Worth" stroke="#D4AF37" fill="rgba(212, 175, 55, 0.22)" strokeWidth={2.5} />
                <Area type="monotone" dataKey="liabilities_total" name="Liabilities" stroke="#E07A5F" fill="rgba(224, 122, 95, 0.15)" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <div className="empty-state">Capture your first snapshot above to begin tracking your net worth timeline.</div>
        )}
      </div>

      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Recorded Snapshots ({snapshots.length})</h3>
        </div>
        {loading ? (
          <div className="empty-state">Loading snapshots...</div>
        ) : !snapshots.length ? (
          <div className="empty-state">No snapshots saved yet.</div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th style={{ textAlign: "right" }}>Cash</th>
                  <th style={{ textAlign: "right" }}>Savings</th>
                  <th style={{ textAlign: "right" }}>Investments</th>
                  <th style={{ textAlign: "right" }}>Liabilities</th>
                  <th style={{ textAlign: "right" }}>Net Worth</th>
                  <th>Note</th>
                  <th style={{ textAlign: "right" }}>Action</th>
                </tr>
              </thead>
              <tbody>
                {snapshots.map((s) => (
                  <tr key={s.id}>
                    <td className="mono">{formatDate(s.snapshot_date, dateFormat)}</td>
                    <td className="mono" style={{ textAlign: "right" }}>{formatCurrency(s.cash_balance, currency)}</td>
                    <td className="mono" style={{ textAlign: "right" }}>{formatCurrency(s.savings_total, currency)}</td>
                    <td className="mono" style={{ textAlign: "right" }}>{formatCurrency(s.investments_total, currency)}</td>
                    <td className="mono" style={{ textAlign: "right", color: "var(--accent-coral)" }}>{formatCurrency(s.liabilities_total, currency)}</td>
                    <td className="mono" style={{ textAlign: "right", fontWeight: 700, color: "var(--accent-gold)" }}>{formatCurrency(s.net_worth, currency)}</td>
                    <td>{s.note || "—"}</td>
                    <td style={{ textAlign: "right" }}>
                      <button type="button" className="btn-icon" onClick={() => handleDelete(s.id)} aria-label="Delete snapshot">
                        <Trash2 size={14} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
