import React, { useEffect, useState } from "react";
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AlertTriangle, BrainCircuit, Lightbulb, Sparkles, TrendingUp } from "lucide-react";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { formatCurrency, formatDate } from "../utils/format";
import StatCard from "../components/StatCard";
import ChartTooltip from "../components/ChartTooltip";

export default function PredictionsPage() {
  const { user } = useAuth();
  const [forecast, setForecast] = useState(null);
  const [cashflow, setCashflow] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const currency = user?.currency || "USD";
  const dateFormat = user?.date_format || "YYYY-MM-DD";

  useEffect(() => {
    const load = async () => {
      try {
        const [res, cfRes] = await Promise.all([
          apiRequest("/predictions"),
          apiRequest("/predictions/cashflow-forecast?days=90").catch(() => null),
        ]);
        setForecast(res);
        setCashflow(cfRes);
      } catch (err) {
        setError(err.message || "Failed to generate predictions.");
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  if (loading) return <div className="card">Running statistical forecasting model...</div>;
  if (error) return <div className="alert-box danger">{error}</div>;

  const conf = forecast?.confidence_score || 0;
  const confTone = conf >= 75 ? "emerald" : conf >= 50 ? "gold" : "coral";

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">AI Expense Prediction</h1>
          <p className="page-subtitle">
            Transparent statistical forecasting ({forecast?.methodology}) built on your real transaction history.
          </p>
        </div>
        <span className={`badge badge-${confTone === "emerald" ? "emerald" : confTone === "gold" ? "gold" : "coral"}`}>
          <BrainCircuit size={14} /> {forecast?.confidence_label} ({conf}%)
        </span>
      </div>

      <div className={`alert-box ${forecast?.has_sufficient_data ? "success" : "warning"}`} style={{ marginBottom: "18px" }}>
        <Sparkles size={18} style={{ flexShrink: 0, marginTop: "2px" }} />
        <div>
          <strong>Model Assessment ({forecast?.months_of_history} month(s), {forecast?.transaction_count} expenses):</strong>{" "}
          {forecast?.explanation}
        </div>
      </div>

      <div className="grid-kpi">
        <StatCard
          title={`Predicted Spend (${forecast?.target_month})`}
          value={formatCurrency(forecast?.predicted_total_expense, currency)}
          subtitle={`Range: ${formatCurrency(forecast?.predicted_range?.low, currency)} – ${formatCurrency(forecast?.predicted_range?.high, currency)}`}
          icon={BrainCircuit}
          tone="gold"
        />
        <StatCard
          title="Prediction Confidence"
          value={`${conf}%`}
          subtitle={forecast?.confidence_label}
          icon={TrendingUp}
          tone={confTone}
        />
        <StatCard
          title="Active Recurring Baseline"
          value={formatCurrency(forecast?.active_recurring_baseline, currency)}
          subtitle="Fixed monthly commitments"
          icon={TrendingUp}
          tone="emerald"
        />
        <StatCard
          title="Anomalies Detected"
          value={String(forecast?.unusual_expenses?.length || 0)}
          subtitle="Statistical outliers flagged"
          icon={AlertTriangle}
          tone={forecast?.unusual_expenses?.length ? "coral" : "emerald"}
        />
      </div>

      <div className="grid-asymmetric" style={{ marginBottom: "18px" }}>
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Historical Monthly Trajectory</h3>
          </div>
          {forecast?.monthly_history?.length ? (
            <div style={{ width: "100%", height: 270 }}>
              <ResponsiveContainer>
                <BarChart data={forecast.monthly_history}>
                  <CartesianGrid stroke="rgba(180,190,183,0.1)" strokeDasharray="3 3" />
                  <XAxis dataKey="month" stroke="#849188" fontSize={12} />
                  <YAxis stroke="#849188" fontSize={12} />
                  <Tooltip cursor={{ fill: "rgba(16, 185, 129, 0.08)" }} content={<ChartTooltip currency={currency} />} />
                  <Legend wrapperStyle={{ color: "#B4BEB7", fontSize: "12px" }} />
                  <Bar dataKey="actual_income" name="Income" fill="#10B981" radius={[5, 5, 0, 0]} />
                  <Bar dataKey="actual_expense" name="Expenses" fill="#D4AF37" radius={[5, 5, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="empty-state">Add expense transactions to visualize historical trajectory.</div>
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Identified Spending Patterns</h3>
          </div>
          {forecast?.spending_patterns?.length ? (
            <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
              {forecast.spending_patterns.map((p, idx) => (
                <div
                  key={idx}
                  style={{
                    padding: "12px",
                    borderRadius: "10px",
                    background: "var(--bg-elevated)",
                    border: "1px solid var(--border-muted)",
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "4px" }}>
                    <strong style={{ fontSize: "13.5px" }}>{p.title}</strong>
                    <span className={`badge ${p.impact === "high" ? "badge-coral" : p.impact === "medium" ? "badge-gold" : "badge-emerald"}`}>
                      {p.impact}
                    </span>
                  </div>
                  <p style={{ fontSize: "12.5px", color: "var(--text-secondary)" }}>{p.detail}</p>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-state">Not enough transaction data to extract patterns yet.</div>
          )}
        </div>
      </div>

      <div className="card" style={{ marginBottom: "18px" }}>
        <div className="card-header">
          <h3 className="card-title">Category-Wise Expense Forecast ({forecast?.target_month})</h3>
        </div>
        {forecast?.category_predictions?.length ? (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Category</th>
                  <th style={{ textAlign: "right" }}>Historical Avg</th>
                  <th style={{ textAlign: "right" }}>Last Month</th>
                  <th style={{ textAlign: "right" }}>Predicted Next Month</th>
                  <th style={{ textAlign: "right" }}>Trend vs Avg</th>
                </tr>
              </thead>
              <tbody>
                {forecast.category_predictions.map((cp) => (
                  <tr key={cp.category}>
                    <td style={{ fontWeight: 600 }}>{cp.category}</td>
                    <td className="mono" style={{ textAlign: "right" }}>{formatCurrency(cp.historical_avg, currency)}</td>
                    <td className="mono" style={{ textAlign: "right" }}>{formatCurrency(cp.last_month, currency)}</td>
                    <td className="mono" style={{ textAlign: "right", fontWeight: 700, color: "var(--accent-gold)" }}>
                      {formatCurrency(cp.predicted_amount, currency)}
                    </td>
                    <td className="mono" style={{ textAlign: "right", color: cp.change_vs_avg_pct > 5 ? "var(--accent-coral)" : "var(--accent-emerald-bright)" }}>
                      {cp.change_vs_avg_pct >= 0 ? "+" : ""}
                      {cp.change_vs_avg_pct}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="empty-state">No category history available yet.</div>
        )}
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Savings Recommendations</h3>
            <Lightbulb size={17} color="var(--accent-gold)" />
          </div>
          {forecast?.savings_recommendations?.length ? (
            <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
              {forecast.savings_recommendations.map((rec, idx) => (
                <div key={idx} className="alert-box" style={{ flexDirection: "column", gap: "4px" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", width: "100%" }}>
                    <strong style={{ color: "var(--accent-emerald-bright)" }}>{rec.category}</strong>
                    <span className="badge badge-gold">Save ~{formatCurrency(rec.potential_monthly_savings, currency)}/mo</span>
                  </div>
                  <span style={{ fontSize: "12.5px", color: "var(--text-secondary)" }}>{rec.recommendation}</span>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-state">Add budgets and recurring expenses to unlock personalized savings insights.</div>
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Detected Unusual Expenses</h3>
            <AlertTriangle size={17} color="var(--accent-coral)" />
          </div>
          {forecast?.unusual_expenses?.length ? (
            <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
              {forecast.unusual_expenses.map((u) => (
                <div key={u.transaction_id} className="alert-box danger" style={{ justifyContent: "space-between", alignItems: "center" }}>
                  <div>
                    <div style={{ fontWeight: 600 }}>{u.description}</div>
                    <div style={{ fontSize: "12px", color: "var(--text-secondary)" }}>
                      {formatDate(u.date, dateFormat)} · {u.reason}
                    </div>
                  </div>
                  <strong className="mono">{formatCurrency(u.amount, currency)}</strong>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-state">No unusual spending spikes detected in your ledger.</div>
          )}
        </div>
      </div>

      {cashflow?.projection?.length ? (
        <div className="card" style={{ marginTop: "18px" }}>
          <div className="card-header" style={{ flexWrap: "wrap", gap: "10px" }}>
            <div>
              <h3 className="card-title">90-Day Cash Flow Runway Projection</h3>
              <p style={{ fontSize: "12px", color: "var(--text-muted)", margin: 0 }}>
                Current balance {formatCurrency(cashflow.current_balance, currency)} · Net daily cashflow{" "}
                {cashflow.net_daily_cashflow >= 0 ? "+" : ""}{formatCurrency(cashflow.net_daily_cashflow, currency)}/day
              </p>
            </div>
            <span className={`badge ${cashflow.status === "surplus" ? "badge-emerald" : "badge-coral"}`}>
              {cashflow.status === "surplus"
                ? "Positive Cash Flow Runway"
                : `Est. Runway: ${cashflow.runway_days ?? 0} days`}
            </span>
          </div>
          <div style={{ width: "100%", height: 240 }}>
            <ResponsiveContainer>
              <AreaChart data={cashflow.projection}>
                <CartesianGrid stroke="rgba(180,190,183,0.1)" strokeDasharray="3 3" />
                <XAxis dataKey="date" stroke="#849188" fontSize={11} />
                <YAxis stroke="#849188" fontSize={12} />
                <Tooltip content={<ChartTooltip currency={currency} />} />
                <Area
                  type="monotone"
                  dataKey="projected_balance"
                  name="Projected Balance"
                  stroke="#10B981"
                  fill="rgba(16, 185, 129, 0.2)"
                  strokeWidth={2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      ) : null}
    </div>
  );
}
