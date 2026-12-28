import React, { useCallback, useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Download, FileSpreadsheet, FileText, Percent, PieChart as PieIcon, TrendingUp } from "lucide-react";
import { apiDownload, apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency } from "../utils/format";
import StatCard from "../components/StatCard";
import ChartTooltip from "../components/ChartTooltip";

export default function AnalyticsPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [granularity, setGranularity] = useState("monthly");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState("");
  const [periodAStart, setPeriodAStart] = useState("");
  const [periodAEnd, setPeriodAEnd] = useState("");
  const [periodBStart, setPeriodBStart] = useState("");
  const [periodBEnd, setPeriodBEnd] = useState("");
  const [compareData, setCompareData] = useState(null);
  const [comparing, setComparing] = useState(false);

  const currency = user?.currency || "USD";

  const loadComparison = useCallback(async () => {
    setComparing(true);
    try {
      const qs = new URLSearchParams();
      if (periodAStart) qs.set("period_a_start", periodAStart);
      if (periodAEnd) qs.set("period_a_end", periodAEnd);
      if (periodBStart) qs.set("period_b_start", periodBStart);
      if (periodBEnd) qs.set("period_b_end", periodBEnd);
      const res = await apiRequest(`/analytics/compare?${qs.toString()}`);
      setCompareData(res);
    } catch (err) {
      showToast(err.message || "Failed to compare periods.", "error");
    } finally {
      setComparing(false);
    }
  }, [periodAStart, periodAEnd, periodBStart, periodBEnd, showToast]);

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    try {
      const qs = new URLSearchParams({ granularity });
      if (startDate) qs.set("start_date", startDate);
      if (endDate) qs.set("end_date", endDate);
      const res = await apiRequest(`/analytics?${qs.toString()}`);
      setData(res);
    } catch (err) {
      showToast(err.message || "Failed to load analytics.", "error");
    } finally {
      setLoading(false);
    }
  }, [granularity, startDate, endDate, showToast]);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  useEffect(() => {
    loadComparison();
  }, [loadComparison]);

  const handleExport = async (type) => {
    setExporting(type);
    try {
      const qs = new URLSearchParams({ granularity });
      if (startDate) qs.set("start_date", startDate);
      if (endDate) qs.set("end_date", endDate);
      await apiDownload(
        `/analytics/export/${type}?${qs.toString()}`,
        `spendwise_${granularity}_report.${type}`
      );
      showToast(`${type.toUpperCase()} report downloaded.`);
    } catch (err) {
      showToast(err.message || `Failed to export ${type.toUpperCase()}.`, "error");
    } finally {
      setExporting("");
    }
  };

  const summary = data?.summary || {};

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Analytics & Reports</h1>
          <p className="page-subtitle">
            Daily, weekly, monthly, and annual cashflow insights with genuine PDF and CSV exports.
          </p>
        </div>
        <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
          <button type="button" className="btn btn-secondary" disabled={Boolean(exporting)} onClick={() => handleExport("csv")}>
            <FileSpreadsheet size={16} /> {exporting === "csv" ? "Exporting..." : "Export CSV"}
          </button>
          <button type="button" className="btn btn-gold" disabled={Boolean(exporting)} onClick={() => handleExport("pdf")}>
            <FileText size={16} /> {exporting === "pdf" ? "Generating PDF..." : "Export PDF Report"}
          </button>
        </div>
      </div>

      <div className="card" style={{ marginBottom: "18px" }}>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "12px", alignItems: "flex-end", justifyContent: "space-between" }}>
          <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
            {["daily", "weekly", "monthly", "annual"].map((g) => (
              <button
                key={g}
                type="button"
                className={`btn btn-sm ${granularity === g ? "btn-primary" : "btn-secondary"}`}
                onClick={() => setGranularity(g)}
                style={{ textTransform: "capitalize" }}
              >
                {g}
              </button>
            ))}
          </div>
          <div style={{ display: "flex", gap: "10px", alignItems: "center", flexWrap: "wrap" }}>
            <div>
              <label className="form-label" style={{ display: "block", marginBottom: "3px" }}>Start Date</label>
              <input type="date" className="form-control" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
            </div>
            <div>
              <label className="form-label" style={{ display: "block", marginBottom: "3px" }}>End Date</label>
              <input type="date" className="form-control" value={endDate} onChange={(e) => setEndDate(e.target.value)} />
            </div>
            {(startDate || endDate) ? (
              <button type="button" className="btn btn-secondary btn-sm" style={{ marginTop: "18px" }} onClick={() => { setStartDate(""); setEndDate(""); }}>
                Reset Dates
              </button>
            ) : null}
          </div>
        </div>
      </div>

      {loading ? (
        <div className="card">Calculating analytics...</div>
      ) : (
        <>
          <div className="grid-kpi">
            <StatCard title="Period Income" value={formatCurrency(summary.total_income, currency)} subtitle={`${data?.start_date} to ${data?.end_date}`} icon={TrendingUp} tone="emerald" />
            <StatCard title="Period Expenses" value={formatCurrency(summary.total_expense, currency)} subtitle={`${summary.transaction_count || 0} transactions`} icon={PieIcon} tone="coral" />
            <StatCard title="Net Savings" value={formatCurrency(summary.net_savings, currency)} icon={Download} tone="gold" />
            <StatCard title="Savings Rate" value={`${summary.savings_rate || 0}%`} subtitle="Net savings / Income" icon={Percent} tone={summary.savings_rate >= 20 ? "emerald" : "gold"} />
          </div>

          <div className="grid-2" style={{ marginBottom: "18px" }}>
            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Income & Expense Trends ({granularity})</h3>
              </div>
              {data?.trend_series?.length ? (
                <div style={{ width: "100%", height: 280 }}>
                  <ResponsiveContainer>
                    <AreaChart data={data.trend_series}>
                      <CartesianGrid stroke="rgba(180,190,183,0.1)" strokeDasharray="3 3" />
                      <XAxis dataKey="period" stroke="#849188" fontSize={11} />
                      <YAxis stroke="#849188" fontSize={12} />
                      <Tooltip content={<ChartTooltip currency={currency} />} />
                      <Legend wrapperStyle={{ fontSize: "12px", color: "#B4BEB7" }} />
                      <Area type="monotone" dataKey="income" name="Income" stroke="#10B981" fill="rgba(16, 185, 129, 0.22)" strokeWidth={2} />
                      <Area type="monotone" dataKey="expense" name="Expenses" stroke="#D4AF37" fill="rgba(212, 175, 55, 0.18)" strokeWidth={2} />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="empty-state">No data in this date range.</div>
              )}
            </div>

            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Category Comparison (Current vs Previous Period)</h3>
              </div>
              {data?.category_comparison?.length ? (
                <div style={{ width: "100%", height: 280 }}>
                  <ResponsiveContainer>
                    <BarChart data={data.category_comparison.slice(0, 8)}>
                      <CartesianGrid stroke="rgba(180,190,183,0.1)" strokeDasharray="3 3" />
                      <XAxis dataKey="category" stroke="#849188" fontSize={11} />
                      <YAxis stroke="#849188" fontSize={12} />
                      <Tooltip cursor={{ fill: "rgba(16, 185, 129, 0.08)" }} content={<ChartTooltip currency={currency} />} />
                      <Legend wrapperStyle={{ fontSize: "12px", color: "#B4BEB7" }} />
                      <Bar dataKey="amount" name="Current Period" fill="#10B981" radius={[5, 5, 0, 0]} />
                      <Bar dataKey="previous_amount" name="Previous Period" fill="#C5A059" radius={[5, 5, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="empty-state">No expense categories to compare.</div>
              )}
            </div>
          </div>

          <div className="grid-2">
            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Category Period Delta Table</h3>
              </div>
              {data?.category_comparison?.length ? (
                <div className="table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Category</th>
                        <th style={{ textAlign: "right" }}>Current</th>
                        <th style={{ textAlign: "right" }}>Previous</th>
                        <th style={{ textAlign: "right" }}>Change</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.category_comparison.map((c) => (
                        <tr key={c.category}>
                          <td style={{ fontWeight: 600 }}>{c.category}</td>
                          <td className="mono" style={{ textAlign: "right" }}>{formatCurrency(c.amount, currency)}</td>
                          <td className="mono" style={{ textAlign: "right" }}>{formatCurrency(c.previous_amount, currency)}</td>
                          <td className="mono" style={{ textAlign: "right", color: c.change_pct > 0 ? "var(--accent-coral)" : "var(--accent-emerald-bright)" }}>
                            {c.change_pct >= 0 ? "+" : ""}
                            {c.change_pct}%
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className="empty-state">No category activity in selected period.</div>
              )}
            </div>

            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Budget Performance</h3>
              </div>
              {data?.budget_performance?.length ? (
                <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
                  {data.budget_performance.map((b) => (
                    <div key={b.id}>
                      <div style={{ display: "flex", justifyContent: "space-between", fontSize: "13px", marginBottom: "4px" }}>
                        <strong>{b.category}</strong>
                        <span className="mono">
                          {formatCurrency(b.spent_amount, currency)} / {formatCurrency(b.limit_amount, currency)} ({b.utilization_pct}%)
                        </span>
                      </div>
                      <div className="progress-track">
                        <div
                          className={`progress-fill ${b.utilization_pct >= 100 ? "danger" : b.utilization_pct >= 75 ? "warning" : ""}`}
                          style={{ width: `${Math.min(100, b.utilization_pct)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="empty-state">No budgets set for the period end month.</div>
              )}
            </div>
          </div>

          <div className="card" style={{ marginTop: "18px" }}>
            <div className="card-header" style={{ flexWrap: "wrap", gap: "12px" }}>
              <div>
                <h3 className="card-title">Custom Period Comparison (Period A vs Period B)</h3>
                <p style={{ fontSize: "12px", color: "var(--text-muted)", margin: 0 }}>
                  Compare any two date windows side by side (defaults to current month vs previous month).
                </p>
              </div>
              <button type="button" className="btn btn-secondary btn-sm" onClick={loadComparison} disabled={comparing}>
                {comparing ? "Comparing..." : "Refresh Comparison"}
              </button>
            </div>

            <div style={{ display: "flex", flexWrap: "wrap", gap: "12px", marginBottom: "16px" }}>
              <div>
                <label className="form-label" style={{ display: "block", marginBottom: "3px" }}>Period A Start</label>
                <input type="date" className="form-control" value={periodAStart} onChange={(e) => setPeriodAStart(e.target.value)} />
              </div>
              <div>
                <label className="form-label" style={{ display: "block", marginBottom: "3px" }}>Period A End</label>
                <input type="date" className="form-control" value={periodAEnd} onChange={(e) => setPeriodAEnd(e.target.value)} />
              </div>
              <div>
                <label className="form-label" style={{ display: "block", marginBottom: "3px" }}>Period B Start</label>
                <input type="date" className="form-control" value={periodBStart} onChange={(e) => setPeriodBStart(e.target.value)} />
              </div>
              <div>
                <label className="form-label" style={{ display: "block", marginBottom: "3px" }}>Period B End</label>
                <input type="date" className="form-control" value={periodBEnd} onChange={(e) => setPeriodBEnd(e.target.value)} />
              </div>
            </div>

            {compareData ? (
              <>
                <div className="grid-kpi" style={{ marginBottom: "16px" }}>
                  <div className="card" style={{ padding: "12px" }}>
                    <div style={{ fontSize: "12px", color: "var(--text-muted)" }}>Income Delta</div>
                    <div className="mono" style={{ fontSize: "18px", fontWeight: 700, color: compareData.deltas.income_diff >= 0 ? "var(--accent-emerald-bright)" : "var(--accent-coral)" }}>
                      {compareData.deltas.income_diff >= 0 ? "+" : ""}{formatCurrency(compareData.deltas.income_diff, currency)} ({compareData.deltas.income_pct}%)
                    </div>
                  </div>
                  <div className="card" style={{ padding: "12px" }}>
                    <div style={{ fontSize: "12px", color: "var(--text-muted)" }}>Expense Delta</div>
                    <div className="mono" style={{ fontSize: "18px", fontWeight: 700, color: compareData.deltas.expense_diff <= 0 ? "var(--accent-emerald-bright)" : "var(--accent-coral)" }}>
                      {compareData.deltas.expense_diff >= 0 ? "+" : ""}{formatCurrency(compareData.deltas.expense_diff, currency)} ({compareData.deltas.expense_pct}%)
                    </div>
                  </div>
                  <div className="card" style={{ padding: "12px" }}>
                    <div style={{ fontSize: "12px", color: "var(--text-muted)" }}>Net Savings Delta</div>
                    <div className="mono" style={{ fontSize: "18px", fontWeight: 700, color: compareData.deltas.net_savings_diff >= 0 ? "var(--accent-emerald-bright)" : "var(--accent-coral)" }}>
                      {compareData.deltas.net_savings_diff >= 0 ? "+" : ""}{formatCurrency(compareData.deltas.net_savings_diff, currency)}
                    </div>
                  </div>
                  <div className="card" style={{ padding: "12px" }}>
                    <div style={{ fontSize: "12px", color: "var(--text-muted)" }}>Savings Rate Shift</div>
                    <div className="mono" style={{ fontSize: "18px", fontWeight: 700, color: compareData.deltas.savings_rate_diff >= 0 ? "var(--accent-emerald-bright)" : "var(--accent-coral)" }}>
                      {compareData.deltas.savings_rate_diff >= 0 ? "+" : ""}{compareData.deltas.savings_rate_diff} pts
                    </div>
                  </div>
                </div>

                {compareData.category_breakdown?.length ? (
                  <div className="table-wrap">
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Category</th>
                          <th style={{ textAlign: "right" }}>Period A ({compareData.period_a.start_date} – {compareData.period_a.end_date})</th>
                          <th style={{ textAlign: "right" }}>Period B ({compareData.period_b.start_date} – {compareData.period_b.end_date})</th>
                          <th style={{ textAlign: "right" }}>Variance</th>
                        </tr>
                      </thead>
                      <tbody>
                        {compareData.category_breakdown.map((row) => (
                          <tr key={row.category}>
                            <td style={{ fontWeight: 600 }}>{row.category}</td>
                            <td className="mono" style={{ textAlign: "right" }}>{formatCurrency(row.period_a, currency)}</td>
                            <td className="mono" style={{ textAlign: "right" }}>{formatCurrency(row.period_b, currency)}</td>
                            <td className="mono" style={{ textAlign: "right", color: row.diff > 0 ? "var(--accent-coral)" : "var(--accent-emerald-bright)" }}>
                              {row.diff >= 0 ? "+" : ""}{formatCurrency(row.diff, currency)} ({row.change_pct >= 0 ? "+" : ""}{row.change_pct}%)
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <div className="empty-state">No expense categories recorded in either period.</div>
                )}
              </>
            ) : null}
          </div>
        </>
      )}
    </div>
  );
}
