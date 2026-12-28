import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  ArrowDownRight,
  ArrowUpRight,
  CalendarClock,
  PiggyBank,
  Plus,
  Scale,
  SlidersHorizontal,
  TrendingDown,
  TrendingUp,
  Wallet,
} from "lucide-react";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { CHART_COLORS, formatCurrency, formatDate } from "../utils/format";
import StatCard from "../components/StatCard";
import ChartTooltip from "../components/ChartTooltip";
import Modal from "../components/Modal";
import TransactionModal from "../components/TransactionModal";

export default function DashboardPage() {
  const { user, refreshUnreadCount } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [widgets, setWidgets] = useState([]);
  const [customOpen, setCustomOpen] = useState(false);
  const [savingLayout, setSavingLayout] = useState(false);

  const currency = user?.currency || "USD";
  const dateFormat = user?.date_format || "YYYY-MM-DD";

  const loadDashboard = useCallback(async () => {
    try {
      setError("");
      const [res, layoutRes] = await Promise.all([
        apiRequest("/dashboard"),
        apiRequest("/settings/dashboard-layout").catch(() => ({ widgets: [] })),
      ]);
      setData(res);
      setWidgets(layoutRes.widgets || []);
      refreshUnreadCount();
    } catch (err) {
      setError(err.message || "Failed to load dashboard.");
    } finally {
      setLoading(false);
    }
  }, [refreshUnreadCount]);

  const isWidgetVisible = (id) => {
    const found = widgets.find((w) => w.id === id);
    return found ? found.visible : true;
  };

  const handleToggleWidget = (id) => {
    setWidgets((prev) => prev.map((w) => (w.id === id ? { ...w, visible: !w.visible } : w)));
  };

  const handleSaveLayout = async () => {
    setSavingLayout(true);
    try {
      const res = await apiRequest("/settings/dashboard-layout", { method: "PUT", body: { widgets } });
      setWidgets(res.widgets || widgets);
      setCustomOpen(false);
      showToast("Dashboard layout saved.");
    } catch (err) {
      showToast(err.message || "Failed to save layout.", "error");
    } finally {
      setSavingLayout(false);
    }
  };

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  if (loading) {
    return <div className="card">Loading financial overview...</div>;
  }

  if (error) {
    return <div className="alert-box danger">{error}</div>;
  }

  const kpis = data?.kpis || {};
  const trends = data?.monthly_trends || [];
  const breakdown = data?.expense_breakdown || [];
  const recentTxs = data?.recent_transactions || [];
  const upcoming = data?.upcoming_payments || [];
  const goals = data?.savings_goals || [];

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Financial Overview</h1>
          <p className="page-subtitle">
            Real-time metrics calculated directly from your database ledger.
          </p>
        </div>
        <div style={{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
          <button type="button" className="btn btn-secondary" onClick={() => setCustomOpen(true)}>
            <SlidersHorizontal size={15} /> Customize
          </button>
          <button type="button" className="btn btn-secondary" onClick={() => navigate("/analytics")}>
            View Full Analytics
          </button>
          <button type="button" className="btn btn-primary" onClick={() => setModalOpen(true)}>
            <Plus size={16} /> Record Entry
          </button>
        </div>
      </div>

      {isWidgetVisible("kpis") ? (
      <div className="grid-kpi">
        <StatCard
          title="Total Income"
          value={formatCurrency(kpis.total_income, currency)}
          subtitle={`This month: ${formatCurrency(kpis.month_income, currency)}`}
          icon={TrendingUp}
          tone="emerald"
        />
        <StatCard
          title="Total Expenses"
          value={formatCurrency(kpis.total_expenses, currency)}
          subtitle={`This month: ${formatCurrency(kpis.month_expenses, currency)}`}
          icon={TrendingDown}
          tone="coral"
        />
        <StatCard
          title="Available Balance"
          value={formatCurrency(kpis.available_balance, currency)}
          subtitle="Total Income minus Expenses"
          icon={Scale}
          tone="gold"
        />
        <StatCard
          title="Total Savings"
          value={formatCurrency(kpis.total_savings, currency)}
          subtitle={`Across ${goals.length} savings goal(s)`}
          icon={PiggyBank}
          tone="emerald"
        />
        <StatCard
          title="Monthly Budget Used"
          value={`${kpis.monthly_budget_utilization_pct || 0}%`}
          subtitle={`${formatCurrency(kpis.monthly_budget_spent, currency)} / ${formatCurrency(kpis.monthly_budget_limit, currency)}`}
          icon={Wallet}
          tone={kpis.monthly_budget_utilization_pct >= 90 ? "coral" : "gold"}
        />
      </div>
      ) : null}

      {isWidgetVisible("cashflow_charts") ? (
      <div className="grid-asymmetric" style={{ marginBottom: "18px" }}>
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Income vs Expenses (Last 6 Months)</h3>
            <span className="badge badge-emerald">Monthly Comparison</span>
          </div>
          {trends.some((t) => t.income > 0 || t.expense > 0) ? (
            <div style={{ width: "100%", height: 285 }}>
              <ResponsiveContainer>
                <BarChart data={trends}>
                  <CartesianGrid stroke="rgba(180,190,183,0.1)" strokeDasharray="3 3" />
                  <XAxis dataKey="label" stroke="#849188" fontSize={12} />
                  <YAxis stroke="#849188" fontSize={12} />
                  <Tooltip
                    cursor={{ fill: "rgba(16, 185, 129, 0.08)" }}
                    content={<ChartTooltip currency={currency} />}
                  />
                  <Legend wrapperStyle={{ color: "#B4BEB7", fontSize: "12px" }} />
                  <Bar dataKey="income" name="Income" fill="#10B981" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="expense" name="Expenses" fill="#D4AF37" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="empty-state">
              <p>No income or expense transactions recorded yet. Add your first entry to populate this chart.</p>
            </div>
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Expense Category Breakdown</h3>
            <span className="badge badge-gold">{data?.expense_breakdown_scope}</span>
          </div>
          {breakdown.length > 0 ? (
            <div style={{ width: "100%", height: 285 }}>
              <ResponsiveContainer>
                <PieChart>
                  <Pie
                    data={breakdown}
                    dataKey="amount"
                    nameKey="category"
                    cx="50%"
                    cy="48%"
                    innerRadius={56}
                    outerRadius={92}
                    paddingAngle={3}
                  >
                    {breakdown.map((entry, idx) => (
                      <Cell key={entry.category} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip content={<ChartTooltip currency={currency} />} />
                  <Legend wrapperStyle={{ color: "#B4BEB7", fontSize: "12px" }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="empty-state">
              <p>No expense categories yet.</p>
            </div>
          )}
        </div>
      </div>
      ) : null}

      {isWidgetVisible("trend_chart") ? (
      <div className="card" style={{ marginBottom: "18px" }}>
        <div className="card-header">
          <h3 className="card-title">Monthly Net Savings & Cash Flow Trend</h3>
          <span className="badge badge-muted">6-Month Trajectory</span>
        </div>
        <div style={{ width: "100%", height: 230 }}>
          <ResponsiveContainer>
            <LineChart data={trends}>
              <CartesianGrid stroke="rgba(180,190,183,0.1)" strokeDasharray="3 3" />
              <XAxis dataKey="label" stroke="#849188" fontSize={12} />
              <YAxis stroke="#849188" fontSize={12} />
              <Tooltip content={<ChartTooltip currency={currency} />} />
              <Legend wrapperStyle={{ color: "#B4BEB7", fontSize: "12px" }} />
              <Line
                type="monotone"
                dataKey="savings"
                name="Net Savings"
                stroke="#34D399"
                strokeWidth={2.5}
                dot={{ fill: "#D4AF37", r: 4 }}
                activeDot={{ r: 6, fill: "#10B981" }}
              />
              <Line
                type="monotone"
                dataKey="expense"
                name="Expenses"
                stroke="#E07A5F"
                strokeWidth={2}
                dot={{ fill: "#E07A5F", r: 3 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
      ) : null}

      <div className="grid-3">
        {isWidgetVisible("recent_transactions") ? (
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Recent Transactions</h3>
            <button type="button" className="btn btn-secondary btn-sm" onClick={() => navigate("/transactions")}>
              All
            </button>
          </div>
          {recentTxs.length > 0 ? (
            <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
              {recentTxs.map((tx) => (
                <div
                  key={tx.id}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    padding: "10px 12px",
                    borderRadius: "10px",
                    background: "var(--bg-elevated)",
                    border: "1px solid var(--border-muted)",
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: "10px", minWidth: 0 }}>
                    <div className={`stat-icon-wrap ${tx.type === "income" ? "emerald" : "coral"}`} style={{ width: 30, height: 30 }}>
                      {tx.type === "income" ? <ArrowUpRight size={15} /> : <ArrowDownRight size={15} />}
                    </div>
                    <div style={{ minWidth: 0 }}>
                      <div style={{ fontWeight: 600, fontSize: "13px", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                        {tx.description || tx.category}
                      </div>
                      <div style={{ fontSize: "11.5px", color: "var(--text-muted)" }}>
                        {tx.category} · {formatDate(tx.transaction_date, dateFormat)}
                      </div>
                    </div>
                  </div>
                  <span
                    className="mono"
                    style={{
                      fontWeight: 600,
                      color: tx.type === "income" ? "var(--accent-emerald-bright)" : "var(--accent-coral)",
                    }}
                  >
                    {tx.type === "income" ? "+" : "-"}
                    {formatCurrency(tx.amount, currency)}
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-state">No recent transactions.</div>
          )}
        </div>
        ) : null}

        {isWidgetVisible("upcoming_payments") ? (
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Upcoming Payments</h3>
            <button type="button" className="btn btn-secondary btn-sm" onClick={() => navigate("/recurring")}>
              Manage
            </button>
          </div>
          {upcoming.length > 0 ? (
            <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
              {upcoming.map((p) => (
                <div
                  key={p.id}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    padding: "10px 12px",
                    borderRadius: "10px",
                    background: "var(--bg-elevated)",
                    border: "1px solid var(--border-muted)",
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
                    <CalendarClock size={16} color="var(--accent-gold)" />
                    <div>
                      <div style={{ fontWeight: 600, fontSize: "13px" }}>{p.title}</div>
                      <div style={{ fontSize: "11.5px", color: p.days_until < 0 ? "var(--accent-crimson)" : "var(--text-muted)" }}>
                        {formatDate(p.due_date, dateFormat)} ·{" "}
                        {p.days_until < 0 ? `${Math.abs(p.days_until)}d overdue` : p.days_until === 0 ? "Due today" : `In ${p.days_until}d`}
                      </div>
                    </div>
                  </div>
                  <span className="mono" style={{ fontWeight: 600, color: "var(--accent-gold)" }}>
                    {formatCurrency(p.amount, currency)}
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-state">No payments due in the next 30 days.</div>
          )}
        </div>
        ) : null}

        {isWidgetVisible("savings_goals") ? (
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Savings Goal Progress</h3>
            <button type="button" className="btn btn-secondary btn-sm" onClick={() => navigate("/goals")}>
              Goals
            </button>
          </div>
          {goals.length > 0 ? (
            <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
              {goals.map((g) => (
                <div key={g.id}>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: "13px", marginBottom: "5px" }}>
                    <span style={{ fontWeight: 600 }}>{g.title}</span>
                    <span className="mono" style={{ color: "var(--accent-emerald-bright)" }}>
                      {g.progress_pct}%
                    </span>
                  </div>
                  <div className="progress-track">
                    <div className="progress-fill" style={{ width: `${Math.min(100, g.progress_pct)}%` }} />
                  </div>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: "11.5px", color: "var(--text-muted)", marginTop: "4px" }}>
                    <span>{formatCurrency(g.current_amount, currency)} saved</span>
                    <span>Target {formatCurrency(g.target_amount, currency)}</span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-state">No savings goals created yet.</div>
          )}
        </div>
        ) : null}
      </div>

      <Modal open={customOpen} onClose={() => setCustomOpen(false)} title="Customize Dashboard Widgets" maxWidth={460}>
        <div style={{ display: "flex", flexDirection: "column", gap: "10px", marginBottom: "16px" }}>
          {widgets.map((w) => (
            <label
              key={w.id}
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                padding: "10px 12px",
                borderRadius: "8px",
                background: "var(--bg-elevated)",
                cursor: "pointer",
              }}
            >
              <span style={{ fontSize: "13.5px", fontWeight: 500 }}>{w.label}</span>
              <input type="checkbox" checked={Boolean(w.visible)} onChange={() => handleToggleWidget(w.id)} />
            </label>
          ))}
        </div>
        <div style={{ display: "flex", justifyContent: "flex-end", gap: "8px" }}>
          <button type="button" className="btn btn-secondary" onClick={() => setCustomOpen(false)}>Cancel</button>
          <button type="button" className="btn btn-primary" onClick={handleSaveLayout} disabled={savingLayout}>
            {savingLayout ? "Saving..." : "Save Layout"}
          </button>
        </div>
      </Modal>

      <TransactionModal open={modalOpen} onClose={() => setModalOpen(false)} onSaved={loadDashboard} />
    </div>
  );
}
