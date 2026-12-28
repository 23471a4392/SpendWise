import React, { useCallback, useEffect, useState } from "react";
import { AlertTriangle, Copy, Edit2, Plus, Trash2, Wallet } from "lucide-react";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatMonthYear } from "../utils/format";
import StatCard from "../components/StatCard";
import Modal from "../components/Modal";

export default function BudgetsPage() {
  const { user, refreshUnreadCount } = useAuth();
  const { showToast } = useToast();
  const now = new Date();
  const [month, setMonth] = useState(now.getMonth() + 1);
  const [year, setYear] = useState(now.getFullYear());
  const [budgets, setBudgets] = useState([]);
  const [summary, setSummary] = useState({});
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({ category: "Food & Dining", limit_amount: "", notes: "" });
  const [submitting, setSubmitting] = useState(false);
  const [pace, setPace] = useState(null);
  const [copying, setCopying] = useState(false);

  const currency = user?.currency || "USD";

  const loadBudgets = useCallback(async () => {
    setLoading(true);
    try {
      const [bRes, cRes, pRes] = await Promise.all([
        apiRequest(`/budgets?month=${month}&year=${year}`),
        apiRequest("/categories?type=expense"),
        apiRequest(`/budgets/pace?month=${month}&year=${year}`).catch(() => null),
      ]);
      setBudgets(bRes.budgets || []);
      setSummary(bRes.summary || {});
      setCategories(cRes.categories || []);
      setPace(pRes);
    } catch (err) {
      showToast(err.message || "Failed to load budgets.", "error");
    } finally {
      setLoading(false);
    }
  }, [month, year, showToast]);

  useEffect(() => {
    loadBudgets();
  }, [loadBudgets]);

  const openModal = (b = null) => {
    setEditing(b);
    if (b) {
      setForm({ category: b.category, limit_amount: String(b.limit_amount), notes: b.notes || "" });
    } else {
      setForm({ category: categories[0]?.name || "Food & Dining", limit_amount: "", notes: "" });
    }
    setModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    if (submitting) return;
    setSubmitting(true);
    try {
      if (editing) {
        await apiRequest(`/budgets/${editing.id}`, {
          method: "PUT",
          body: { limit_amount: Number(form.limit_amount), notes: form.notes },
        });
        showToast("Budget updated.");
      } else {
        await apiRequest("/budgets", {
          method: "POST",
          body: { category: form.category, month, year, limit_amount: Number(form.limit_amount), notes: form.notes },
        });
        showToast("Monthly budget created.");
      }
      setModalOpen(false);
      loadBudgets();
      refreshUnreadCount();
    } catch (err) {
      showToast(err.message || "Failed to save budget.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (b) => {
    if (!window.confirm(`Delete budget for ${b.category}?`)) return;
    try {
      await apiRequest(`/budgets/${b.id}`, { method: "DELETE" });
      showToast("Budget deleted.");
      loadBudgets();
    } catch (err) {
      showToast(err.message || "Failed to delete budget.", "error");
    }
  };

  const handleCopyPrevMonth = async () => {
    setCopying(true);
    try {
      const res = await apiRequest("/budgets/copy-month", {
        method: "POST",
        body: { target_month: month, target_year: year, rollover_unused: false },
      });
      showToast(`Copied ${res.created_count} budget(s) from ${res.source || "previous month"}.`);
      loadBudgets();
    } catch (err) {
      showToast(err.message || "Failed to copy budgets.", "error");
    } finally {
      setCopying(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Smart Budget Planner</h1>
          <p className="page-subtitle">
            Set monthly category spending limits and receive automatic 75%, 90%, and 100% alerts.
          </p>
        </div>
        <div style={{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
          <select className="form-control" style={{ width: 130 }} value={month} onChange={(e) => setMonth(Number(e.target.value))}>
            {Array.from({ length: 12 }, (_, i) => i + 1).map((m) => (
              <option key={m} value={m}>{new Date(2026, m - 1, 1).toLocaleString("en-US", { month: "long" })}</option>
            ))}
          </select>
          <input type="number" className="form-control mono" style={{ width: 92 }} value={year} onChange={(e) => setYear(Number(e.target.value))} min={2000} max={2100} />
          <button type="button" className="btn btn-secondary" onClick={handleCopyPrevMonth} disabled={copying}>
            <Copy size={15} /> {copying ? "Copying..." : "Copy Prev Month"}
          </button>
          <button type="button" className="btn btn-primary" onClick={() => openModal()}>
            <Plus size={16} /> Set Category Budget
          </button>
        </div>
      </div>

      <div className="grid-kpi">
        <StatCard title={`Total Budget (${formatMonthYear(month, year)})`} value={formatCurrency(summary.total_limit, currency)} icon={Wallet} tone="gold" />
        <StatCard title="Spent Against Budgets" value={formatCurrency(summary.total_spent, currency)} icon={Wallet} tone="emerald" />
        <StatCard title="Remaining Budget" value={formatCurrency(summary.total_remaining, currency)} subtitle={pace ? `Safe daily: ${formatCurrency(pace.daily_safe_allowance, currency)}/day` : undefined} icon={Wallet} tone={summary.total_remaining < 0 ? "coral" : "emerald"} />
        <StatCard title="Overall Utilization" value={`${summary.overall_utilization_pct || 0}%`} subtitle={`${summary.alert_count || 0} alert threshold(s) triggered`} icon={AlertTriangle} tone={summary.overall_utilization_pct >= 90 ? "coral" : "gold"} />
      </div>

      {loading ? (
        <div className="card">Loading budgets...</div>
      ) : budgets.length === 0 ? (
        <div className="card empty-state">
          <p>No category budgets configured for {formatMonthYear(month, year)}.</p>
          <button type="button" className="btn btn-primary btn-sm" onClick={() => openModal()}>
            Create First Budget
          </button>
        </div>
      ) : (
        <div className="grid-2">
          {budgets.map((b) => {
            const pct = b.utilization_pct;
            const fillClass = pct >= 100 ? "danger" : pct >= 75 ? "warning" : "";
            const badgeClass =
              pct >= 100 ? "badge-crimson" : pct >= 90 ? "badge-coral" : pct >= 75 ? "badge-amber" : "badge-emerald";
            return (
              <div key={b.id} className="card">
                <div className="card-header">
                  <div>
                    <h3 className="card-title">{b.category}</h3>
                    {b.notes ? <div style={{ fontSize: "12px", color: "var(--text-muted)" }}>{b.notes}</div> : null}
                  </div>
                  <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                    <span className={`badge ${badgeClass}`}>{pct}% used</span>
                    <button type="button" className="btn-icon" onClick={() => openModal(b)} aria-label="Edit budget">
                      <Edit2 size={14} />
                    </button>
                    <button type="button" className="btn-icon" onClick={() => handleDelete(b)} aria-label="Delete budget">
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>

                <div className="progress-track" style={{ marginBottom: "10px" }}>
                  <div className={`progress-fill ${fillClass}`} style={{ width: `${Math.min(100, pct)}%` }} />
                </div>

                <div style={{ display: "flex", justifyContent: "space-between", fontSize: "13px" }}>
                  <span>
                    Spent: <strong className="mono">{formatCurrency(b.spent_amount, currency)}</strong>
                  </span>
                  <span>
                    Limit: <strong className="mono">{formatCurrency(b.limit_amount, currency)}</strong>
                  </span>
                  <span style={{ color: b.remaining_amount < 0 ? "var(--accent-crimson)" : "var(--accent-emerald-bright)" }}>
                    {b.remaining_amount < 0 ? "Over by " : "Remaining: "}
                    <strong className="mono">{formatCurrency(Math.abs(b.remaining_amount), currency)}</strong>
                  </span>
                </div>

                {pct >= 75 ? (
                  <div className={`alert-box ${pct >= 100 ? "danger" : "warning"}`} style={{ marginTop: "12px", padding: "8px 12px" }}>
                    <AlertTriangle size={15} />
                    <span>
                      {pct >= 100
                        ? "100%+ Limit Reached: Spending has exceeded your monthly cap."
                        : pct >= 90
                        ? "90% Threshold Alert: Almost at your monthly spending limit."
                        : "75% Threshold Alert: Monitor remaining category spend closely."}
                    </span>
                  </div>
                ) : null}
              </div>
            );
          })}
        </div>
      )}

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title={editing ? `Edit ${editing.category} Budget` : "Set Monthly Budget"}>
        <form onSubmit={handleSave} className="form-grid">
          {!editing ? (
            <div className="form-group full">
              <label className="form-label">Expense Category</label>
              <select
                className="form-control"
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
              >
                {categories.map((c) => <option key={c.id} value={c.name}>{c.name}</option>)}
              </select>
            </div>
          ) : null}
          <div className="form-group full">
            <label className="form-label">Monthly Spending Limit</label>
            <input
              type="number"
              step="0.01"
              min="1"
              className="form-control mono"
              value={form.limit_amount}
              onChange={(e) => setForm({ ...form, limit_amount: e.target.value })}
              required
            />
          </div>
          <div className="form-group full">
            <label className="form-label">Notes (Optional)</label>
            <input
              type="text"
              className="form-control"
              value={form.notes}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
              placeholder="e.g., Target cap including dining out"
            />
          </div>
          <div className="form-group full" style={{ flexDirection: "row", justifyContent: "flex-end", gap: "10px" }}>
            <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>Cancel</button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? "Saving..." : "Save Budget"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
