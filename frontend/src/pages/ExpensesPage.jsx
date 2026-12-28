import React, { useCallback, useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AlertTriangle, Plus, Tag, Trash2, TrendingDown } from "lucide-react";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { CHART_COLORS, formatCurrency, formatDate, formatMonthYear } from "../utils/format";
import StatCard from "../components/StatCard";
import ChartTooltip from "../components/ChartTooltip";
import Modal from "../components/Modal";
import TransactionModal from "../components/TransactionModal";

export default function ExpensesPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const now = new Date();
  const [month, setMonth] = useState(now.getMonth() + 1);
  const [year, setYear] = useState(now.getFullYear());
  const [data, setData] = useState(null);
  const [customCategories, setCustomCategories] = useState([]);
  const [loading, setLoading] = useState(true);

  const [txModalOpen, setTxModalOpen] = useState(false);
  const [catModalOpen, setCatModalOpen] = useState(false);
  const [catForm, setCatForm] = useState({ name: "", subcategories: "", color: "#10B981" });
  const [submitting, setSubmitting] = useState(false);
  const [rules, setRules] = useState([]);
  const [ruleForm, setRuleForm] = useState({ keyword: "", target_category: "Dining", target_subcategory: "", match_field: "description" });
  const [applyingRules, setApplyingRules] = useState(false);

  const currency = user?.currency || "USD";
  const dateFormat = user?.date_format || "YYYY-MM-DD";

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [expRes, catRes, rulesRes] = await Promise.all([
        apiRequest(`/expenses/summary?month=${month}&year=${year}`),
        apiRequest("/categories?type=expense"),
        apiRequest("/rules"),
      ]);
      setData(expRes);
      setCustomCategories((catRes.categories || []).filter((c) => !c.is_system));
      setRules(rulesRes.rules || []);
    } catch (err) {
      showToast(err.message || "Failed to load expenses.", "error");
    } finally {
      setLoading(false);
    }
  }, [month, year, showToast]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleCreateCategory = async (e) => {
    e.preventDefault();
    if (submitting) return;
    setSubmitting(true);
    try {
      await apiRequest("/categories", {
        method: "POST",
        body: {
          name: catForm.name.trim(),
          type: "expense",
          subcategories: catForm.subcategories,
          color: catForm.color,
        },
      });
      showToast("Custom expense category created.");
      setCatForm({ name: "", subcategories: "", color: "#10B981" });
      setCatModalOpen(false);
      loadData();
    } catch (err) {
      showToast(err.message || "Failed to create category.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteCategory = async (catId) => {
    if (!window.confirm("Delete this custom category?")) return;
    try {
      await apiRequest(`/categories/${catId}`, { method: "DELETE" });
      showToast("Category deleted.");
      loadData();
    } catch (err) {
      showToast(err.message || "Failed to delete category.", "error");
    }
  };

  const handleCreateRule = async (e) => {
    e.preventDefault();
    if (!ruleForm.keyword.trim() || !ruleForm.target_category.trim()) return;
    try {
      await apiRequest("/rules", { method: "POST", body: ruleForm });
      showToast("Auto-categorization rule saved.");
      setRuleForm({ keyword: "", target_category: "Dining", target_subcategory: "", match_field: "description" });
      loadData();
    } catch (err) {
      showToast(err.message || "Failed to create rule.", "error");
    }
  };

  const handleDeleteRule = async (ruleId) => {
    try {
      await apiRequest(`/rules/${ruleId}`, { method: "DELETE" });
      showToast("Rule removed.");
      loadData();
    } catch (err) {
      showToast(err.message || "Failed to delete rule.", "error");
    }
  };

  const handleApplyRules = async () => {
    setApplyingRules(true);
    try {
      const res = await apiRequest("/rules/apply", { method: "POST", body: { only_uncategorized: false } });
      showToast(`Auto-categorized ${res.updated_count} transaction(s).`);
      loadData();
    } catch (err) {
      showToast(err.message || "Failed to apply rules.", "error");
    } finally {
      setApplyingRules(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Expense Management</h1>
          <p className="page-subtitle">
            Daily expense tracking, custom categories, payment methods, and unusual spike alerts.
          </p>
        </div>
        <div style={{ display: "flex", gap: "10px", flexWrap: "wrap", alignItems: "center" }}>
          <select className="form-control" style={{ width: 130 }} value={month} onChange={(e) => setMonth(Number(e.target.value))}>
            {Array.from({ length: 12 }, (_, i) => i + 1).map((m) => (
              <option key={m} value={m}>{new Date(2026, m - 1, 1).toLocaleString("en-US", { month: "long" })}</option>
            ))}
          </select>
          <input
            type="number"
            className="form-control mono"
            style={{ width: 92 }}
            value={year}
            onChange={(e) => setYear(Number(e.target.value))}
            min={2000}
            max={2100}
          />
          <button type="button" className="btn btn-secondary" onClick={() => setCatModalOpen(true)}>
            <Tag size={15} /> Custom Categories
          </button>
          <button type="button" className="btn btn-primary" onClick={() => setTxModalOpen(true)}>
            <Plus size={16} /> Log Expense
          </button>
        </div>
      </div>

      {loading ? (
        <div className="card">Loading expense insights...</div>
      ) : (
        <>
          <div className="grid-kpi">
            <StatCard title={`${formatMonthYear(month, year)} Spend`} value={formatCurrency(data?.month_total, currency)} subtitle={`${data?.month_count || 0} transactions`} icon={TrendingDown} tone="coral" />
            <StatCard title="Daily Active Average" value={formatCurrency(data?.daily_average, currency)} icon={TrendingDown} tone="gold" />
            <StatCard title="All-Time Expenses" value={formatCurrency(data?.all_time_total, currency)} icon={TrendingDown} tone="emerald" />
            <StatCard title="Unusual Spikes Flagged" value={String(data?.unusual_expenses?.length || 0)} subtitle="Statistical outlier check" icon={AlertTriangle} tone={data?.unusual_expenses?.length ? "coral" : "emerald"} />
          </div>

          <div className="grid-asymmetric" style={{ marginBottom: "18px" }}>
            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Daily Expense Tracking</h3>
                <span className="badge badge-gold">{formatMonthYear(month, year)}</span>
              </div>
              {data?.daily_series?.length ? (
                <div style={{ width: "100%", height: 270 }}>
                  <ResponsiveContainer>
                    <BarChart data={data.daily_series}>
                      <CartesianGrid stroke="rgba(180,190,183,0.1)" strokeDasharray="3 3" />
                      <XAxis dataKey="date" stroke="#849188" fontSize={11} />
                      <YAxis stroke="#849188" fontSize={12} />
                      <Tooltip cursor={{ fill: "rgba(212, 175, 55, 0.08)" }} content={<ChartTooltip currency={currency} />} />
                      <Bar dataKey="amount" name="Daily Expense" fill="#D4AF37" radius={[5, 5, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="empty-state">No expenses recorded in {formatMonthYear(month, year)}.</div>
              )}
            </div>

            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Payment Method Breakdown</h3>
              </div>
              {data?.payment_methods?.length ? (
                <div style={{ width: "100%", height: 270 }}>
                  <ResponsiveContainer>
                    <PieChart>
                      <Pie data={data.payment_methods} dataKey="amount" nameKey="method" cx="50%" cy="50%" innerRadius={48} outerRadius={85} paddingAngle={3}>
                        {data.payment_methods.map((pm, idx) => (
                          <Cell key={pm.method} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip content={<ChartTooltip currency={currency} />} />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="empty-state">No payment method activity this month.</div>
              )}
            </div>
          </div>

          <div className="grid-2" style={{ marginBottom: "18px" }}>
            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Category-Wise Spending Analysis</h3>
              </div>
              {data?.category_analysis?.length ? (
                <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
                  {data.category_analysis.map((c) => (
                    <div key={c.category}>
                      <div style={{ display: "flex", justifyContent: "space-between", fontSize: "13px", marginBottom: "4px" }}>
                        <span style={{ fontWeight: 600 }}>{c.category} ({c.count})</span>
                        <span className="mono">{formatCurrency(c.amount, currency)} · {c.share_pct}%</span>
                      </div>
                      <div className="progress-track">
                        <div className="progress-fill" style={{ width: `${Math.min(100, c.share_pct)}%` }} />
                      </div>
                      {c.subcategories?.length > 0 ? (
                        <div style={{ display: "flex", gap: "6px", flexWrap: "wrap", marginTop: "6px" }}>
                          {c.subcategories.map((s) => (
                            <span key={s.name} className="badge badge-muted">
                              {s.name}: {formatCurrency(s.amount, currency)}
                            </span>
                          ))}
                        </div>
                      ) : null}
                    </div>
                  ))}
                </div>
              ) : (
                <div className="empty-state">No category spending recorded for this month.</div>
              )}
            </div>

            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Unusual Spending Detection</h3>
                <span className="badge badge-coral">Anomaly Engine</span>
              </div>
              {data?.unusual_expenses?.length ? (
                <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
                  {data.unusual_expenses.map((u) => (
                    <div key={u.transaction_id} className="alert-box danger" style={{ justifyContent: "space-between", alignItems: "center" }}>
                      <div>
                        <div style={{ fontWeight: 600 }}>{u.description} ({u.category})</div>
                        <div style={{ fontSize: "12px", color: "var(--text-secondary)" }}>
                          {formatDate(u.date, dateFormat)} · {u.reason}
                        </div>
                      </div>
                      <strong className="mono" style={{ color: "var(--accent-coral)" }}>
                        {formatCurrency(u.amount, currency)}
                      </strong>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="empty-state">
                  No statistical spending anomalies detected (requires 3+ historical expense entries for baseline comparison).
                </div>
              )}
            </div>
          </div>

          <div className="card">
            <div className="card-header">
              <h3 className="card-title">Month Expense History</h3>
            </div>
            {data?.recent_expenses?.length ? (
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Category</th>
                      <th>Description</th>
                      <th>Payment Method</th>
                      <th style={{ textAlign: "right" }}>Amount</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.recent_expenses.map((tx) => (
                      <tr key={tx.id}>
                        <td className="mono">{formatDate(tx.transaction_date, dateFormat)}</td>
                        <td>
                          <strong>{tx.category}</strong>
                          {tx.subcategory ? <span style={{ color: "var(--text-muted)" }}> · {tx.subcategory}</span> : null}
                        </td>
                        <td>{tx.description || "—"}</td>
                        <td>{tx.payment_method}</td>
                        <td className="mono" style={{ textAlign: "right", color: "var(--accent-coral)", fontWeight: 600 }}>
                          {formatCurrency(tx.amount, currency)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="empty-state">No expenses recorded in this month.</div>
            )}
          </div>

          <div className="card" style={{ marginTop: "18px" }}>
            <div className="card-header" style={{ flexWrap: "wrap", gap: "10px" }}>
              <div>
                <h3 className="card-title">Smart Expense Categorization Rules</h3>
                <p style={{ fontSize: "12px", color: "var(--text-muted)", margin: 0 }}>
                  Automatically tag matching descriptions or payment methods into target categories.
                </p>
              </div>
              <button type="button" className="btn btn-gold btn-sm" onClick={handleApplyRules} disabled={applyingRules || rules.length === 0}>
                {applyingRules ? "Applying..." : "Run Rules on Expenses"}
              </button>
            </div>
            <form onSubmit={handleCreateRule} className="form-grid" style={{ marginBottom: "14px" }}>
              <div className="form-group">
                <label className="form-label">Keyword</label>
                <input
                  type="text"
                  className="form-control"
                  placeholder="e.g., starbucks, uber"
                  value={ruleForm.keyword}
                  onChange={(e) => setRuleForm({ ...ruleForm, keyword: e.target.value })}
                  required
                />
              </div>
              <div className="form-group">
                <label className="form-label">Match Field</label>
                <select className="form-control" value={ruleForm.match_field} onChange={(e) => setRuleForm({ ...ruleForm, match_field: e.target.value })}>
                  <option value="description">Description</option>
                  <option value="payment_method">Payment Method</option>
                  <option value="any">Any</option>
                </select>
              </div>
              <div className="form-group">
                <label className="form-label">Target Category</label>
                <input
                  type="text"
                  className="form-control"
                  value={ruleForm.target_category}
                  onChange={(e) => setRuleForm({ ...ruleForm, target_category: e.target.value })}
                  required
                />
              </div>
              <div className="form-group" style={{ justifyContent: "flex-end" }}>
                <button type="submit" className="btn btn-primary btn-sm">
                  <Plus size={14} /> Add Rule
                </button>
              </div>
            </form>
            {rules.length ? (
              <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
                {rules.map((r) => (
                  <div key={r.id} className="badge badge-muted" style={{ display: "inline-flex", alignItems: "center", gap: "8px", padding: "6px 10px" }}>
                    <span>
                      <strong>{r.keyword}</strong> ({r.match_field}) → {r.target_category}
                    </span>
                    <button type="button" className="btn-icon" onClick={() => handleDeleteRule(r.id)} aria-label="Delete rule">
                      <Trash2 size={12} />
                    </button>
                  </div>
                ))}
              </div>
            ) : (
              <div className="empty-state">No smart categorization rules configured yet.</div>
            )}
          </div>
        </>
      )}

      <Modal open={catModalOpen} onClose={() => setCatModalOpen(false)} title="Custom Expense Categories">
        <form onSubmit={handleCreateCategory} className="form-grid" style={{ marginBottom: "18px" }}>
          <div className="form-group">
            <label className="form-label">Category Name</label>
            <input
              type="text"
              className="form-control"
              value={catForm.name}
              onChange={(e) => setCatForm({ ...catForm, name: e.target.value })}
              placeholder="e.g., Pet Care"
              required
            />
          </div>
          <div className="form-group">
            <label className="form-label">Color Accent</label>
            <select
              className="form-control"
              value={catForm.color}
              onChange={(e) => setCatForm({ ...catForm, color: e.target.value })}
            >
              <option value="#10B981">Emerald Green</option>
              <option value="#D4AF37">Muted Gold</option>
              <option value="#E07A5F">Warm Coral</option>
              <option value="#81B29A">Sage Forest</option>
            </select>
          </div>
          <div className="form-group full">
            <label className="form-label">Subcategories (comma-separated)</label>
            <input
              type="text"
              className="form-control"
              value={catForm.subcategories}
              onChange={(e) => setCatForm({ ...catForm, subcategories: e.target.value })}
              placeholder="Vet, Food, Grooming"
            />
          </div>
          <div className="form-group full" style={{ flexDirection: "row", justifyContent: "flex-end" }}>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? "Adding..." : "Create Category"}
            </button>
          </div>
        </form>

        <div>
          <h4 style={{ fontSize: "13px", marginBottom: "8px", color: "var(--text-secondary)" }}>Your Custom Categories</h4>
          {customCategories.length ? (
            <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
              {customCategories.map((c) => (
                <div key={c.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "10px", borderRadius: "8px", background: "var(--bg-elevated)" }}>
                  <div>
                    <strong>{c.name}</strong>
                    <div style={{ fontSize: "12px", color: "var(--text-muted)" }}>
                      Subcategories: {c.subcategories?.length ? c.subcategories.join(", ") : "None"}
                    </div>
                  </div>
                  <button type="button" className="btn-icon" onClick={() => handleDeleteCategory(c.id)}>
                    <Trash2 size={14} />
                  </button>
                </div>
              ))}
            </div>
          ) : (
            <p style={{ fontSize: "12.5px", color: "var(--text-muted)" }}>No custom categories created yet.</p>
          )}
        </div>
      </Modal>

      <TransactionModal open={txModalOpen} onClose={() => setTxModalOpen(false)} defaultType="expense" onSaved={loadData} />
    </div>
  );
}
