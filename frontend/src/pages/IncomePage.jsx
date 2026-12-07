import React, { useCallback, useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Briefcase, Edit2, Plus, Trash2, TrendingUp } from "lucide-react";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate } from "../utils/format";
import StatCard from "../components/StatCard";
import ChartTooltip from "../components/ChartTooltip";
import Modal from "../components/Modal";
import TransactionModal from "../components/TransactionModal";

const INCOME_CATS = ["Salary", "Freelancing", "Business", "Investments", "Other"];

export default function IncomePage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [sourceModalOpen, setSourceModalOpen] = useState(false);
  const [editingSource, setEditingSource] = useState(null);
  const [txModalOpen, setTxModalOpen] = useState(false);
  const [editingTx, setEditingTx] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const [sourceForm, setSourceForm] = useState({
    name: "",
    category: "Salary",
    expected_monthly_amount: "",
    pay_frequency: "monthly",
    notes: "",
    is_active: true,
  });

  const currency = user?.currency || "USD";
  const dateFormat = user?.date_format || "YYYY-MM-DD";

  const loadIncome = useCallback(async () => {
    try {
      const res = await apiRequest("/income/summary");
      setData(res);
    } catch (err) {
      showToast(err.message || "Failed to load income data.", "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadIncome();
  }, [loadIncome]);

  const openSourceModal = (src = null) => {
    setEditingSource(src);
    if (src) {
      setSourceForm({
        name: src.name,
        category: src.category,
        expected_monthly_amount: String(src.expected_monthly_amount),
        pay_frequency: src.pay_frequency,
        notes: src.notes || "",
        is_active: src.is_active,
      });
    } else {
      setSourceForm({
        name: "",
        category: "Salary",
        expected_monthly_amount: "",
        pay_frequency: "monthly",
        notes: "",
        is_active: true,
      });
    }
    setSourceModalOpen(true);
  };

  const handleSaveSource = async (e) => {
    e.preventDefault();
    if (submitting) return;
    setSubmitting(true);
    try {
      if (editingSource) {
        await apiRequest(`/income/sources/${editingSource.id}`, {
          method: "PUT",
          body: { ...sourceForm, expected_monthly_amount: Number(sourceForm.expected_monthly_amount || 0) },
        });
        showToast("Income source updated.");
      } else {
        await apiRequest("/income/sources", {
          method: "POST",
          body: { ...sourceForm, expected_monthly_amount: Number(sourceForm.expected_monthly_amount || 0) },
        });
        showToast("Income source added.");
      }
      setSourceModalOpen(false);
      loadIncome();
    } catch (err) {
      showToast(err.message || "Failed to save income source.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteSource = async (src) => {
    if (!window.confirm(`Delete income source "${src.name}"?`)) return;
    try {
      await apiRequest(`/income/sources/${src.id}`, { method: "DELETE" });
      showToast("Income source deleted.");
      loadIncome();
    } catch (err) {
      showToast(err.message || "Delete failed.", "error");
    }
  };

  const handleDeleteTx = async (tx) => {
    if (!window.confirm(`Delete income record "${tx.description || tx.category}"?`)) return;
    try {
      await apiRequest(`/transactions/${tx.id}`, { method: "DELETE" });
      showToast("Income entry deleted.");
      loadIncome();
    } catch (err) {
      showToast(err.message || "Delete failed.", "error");
    }
  };

  if (loading) return <div className="card">Loading income analytics...</div>;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Income Management</h1>
          <p className="page-subtitle">
            Manage Salary, Freelancing, Business, Investments, and compare monthly inflows.
          </p>
        </div>
        <div style={{ display: "flex", gap: "10px" }}>
          <button type="button" className="btn btn-secondary" onClick={() => openSourceModal()}>
            <Plus size={16} /> Add Income Source
          </button>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => {
              setEditingTx(null);
              setTxModalOpen(true);
            }}
          >
            <Plus size={16} /> Record Income
          </button>
        </div>
      </div>

      <div className="grid-kpi">
        <StatCard title="All-Time Income" value={formatCurrency(data?.total_income, currency)} icon={TrendingUp} tone="emerald" />
        <StatCard
          title="This Month"
          value={formatCurrency(data?.this_month_income, currency)}
          subtitle={`MoM Change: ${data?.mom_change_pct >= 0 ? "+" : ""}${data?.mom_change_pct || 0}%`}
          icon={TrendingUp}
          tone="gold"
        />
        <StatCard title="Last Month" value={formatCurrency(data?.last_month_income, currency)} icon={Briefcase} tone="emerald" />
        <StatCard title="Expected Monthly Baseline" value={formatCurrency(data?.expected_monthly_total, currency)} subtitle={`${data?.sources?.length || 0} configured sources`} icon={Briefcase} tone="gold" />
      </div>

      <div className="grid-asymmetric" style={{ marginBottom: "18px" }}>
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Monthly Income Comparison by Stream</h3>
            <span className="badge badge-emerald">6-Month History</span>
          </div>
          <div style={{ width: "100%", height: 280 }}>
            <ResponsiveContainer>
              <BarChart data={data?.monthly_comparison || []}>
                <CartesianGrid stroke="rgba(180,190,183,0.1)" strokeDasharray="3 3" />
                <XAxis dataKey="label" stroke="#849188" fontSize={12} />
                <YAxis stroke="#849188" fontSize={12} />
                <Tooltip cursor={{ fill: "rgba(16, 185, 129, 0.08)" }} content={<ChartTooltip currency={currency} />} />
                <Legend wrapperStyle={{ fontSize: "12px", color: "#B4BEB7" }} />
                <Bar dataKey="Salary" stackId="a" fill="#10B981" />
                <Bar dataKey="Freelancing" stackId="a" fill="#34D399" />
                <Bar dataKey="Business" stackId="a" fill="#D4AF37" />
                <Bar dataKey="Investments" stackId="a" fill="#C5A059" />
                <Bar dataKey="Other" stackId="a" fill="#81B29A" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Configured Income Sources</h3>
            <span className="badge badge-gold">{data?.sources?.length || 0}</span>
          </div>
          {data?.sources?.length ? (
            <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
              {data.sources.map((src) => (
                <div
                  key={src.id}
                  style={{
                    padding: "12px",
                    borderRadius: "10px",
                    background: "var(--bg-elevated)",
                    border: "1px solid var(--border-muted)",
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    gap: "10px",
                  }}
                >
                  <div>
                    <div style={{ fontWeight: 600 }}>{src.name}</div>
                    <div style={{ fontSize: "12px", color: "var(--text-muted)" }}>
                      {src.category} · {src.pay_frequency} · Est. {formatCurrency(src.expected_monthly_amount, currency)}/mo
                    </div>
                  </div>
                  <div style={{ display: "flex", gap: "6px" }}>
                    <button type="button" className="btn-icon" onClick={() => openSourceModal(src)} aria-label="Edit source">
                      <Edit2 size={14} />
                    </button>
                    <button type="button" className="btn-icon" onClick={() => handleDeleteSource(src)} aria-label="Delete source">
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-state">No income sources added yet.</div>
          )}
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Recorded Income Entries</h3>
        </div>
        {data?.transactions?.length ? (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Category</th>
                  <th>Description</th>
                  <th>Method</th>
                  <th style={{ textAlign: "right" }}>Amount</th>
                  <th style={{ textAlign: "right" }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {data.transactions.map((tx) => (
                  <tr key={tx.id}>
                    <td className="mono">{formatDate(tx.transaction_date, dateFormat)}</td>
                    <td><span className="badge badge-emerald">{tx.category}</span></td>
                    <td>{tx.description || "—"}</td>
                    <td style={{ color: "var(--text-secondary)" }}>{tx.payment_method}</td>
                    <td className="mono" style={{ textAlign: "right", fontWeight: 600, color: "var(--accent-emerald-bright)" }}>
                      +{formatCurrency(tx.amount, currency)}
                    </td>
                    <td style={{ textAlign: "right" }}>
                      <div style={{ display: "inline-flex", gap: "6px" }}>
                        <button
                          type="button"
                          className="btn-icon"
                          onClick={() => {
                            setEditingTx(tx);
                            setTxModalOpen(true);
                          }}
                        >
                          <Edit2 size={14} />
                        </button>
                        <button type="button" className="btn-icon" onClick={() => handleDeleteTx(tx)}>
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="empty-state">No income transactions recorded yet.</div>
        )}
      </div>

      <Modal open={sourceModalOpen} onClose={() => setSourceModalOpen(false)} title={editingSource ? "Edit Income Source" : "Add Income Source"}>
        <form onSubmit={handleSaveSource} className="form-grid">
          <div className="form-group full">
            <label className="form-label">Source Name</label>
            <input
              type="text"
              className="form-control"
              value={sourceForm.name}
              onChange={(e) => setSourceForm({ ...sourceForm, name: e.target.value })}
              placeholder="e.g., Acme Corp Engineering Salary"
              required
            />
          </div>
          <div className="form-group">
            <label className="form-label">Category</label>
            <select
              className="form-control"
              value={sourceForm.category}
              onChange={(e) => setSourceForm({ ...sourceForm, category: e.target.value })}
            >
              {INCOME_CATS.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Expected Monthly Amount</label>
            <input
              type="number"
              step="0.01"
              min="0"
              className="form-control mono"
              value={sourceForm.expected_monthly_amount}
              onChange={(e) => setSourceForm({ ...sourceForm, expected_monthly_amount: e.target.value })}
              required
            />
          </div>
          <div className="form-group">
            <label className="form-label">Pay Frequency</label>
            <select
              className="form-control"
              value={sourceForm.pay_frequency}
              onChange={(e) => setSourceForm({ ...sourceForm, pay_frequency: e.target.value })}
            >
              <option value="weekly">Weekly</option>
              <option value="biweekly">Bi-Weekly</option>
              <option value="monthly">Monthly</option>
              <option value="quarterly">Quarterly</option>
              <option value="irregular">Irregular</option>
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Status</label>
            <select
              className="form-control"
              value={sourceForm.is_active ? "active" : "inactive"}
              onChange={(e) => setSourceForm({ ...sourceForm, is_active: e.target.value === "active" })}
            >
              <option value="active">Active</option>
              <option value="inactive">Inactive</option>
            </select>
          </div>
          <div className="form-group full">
            <label className="form-label">Notes</label>
            <input
              type="text"
              className="form-control"
              value={sourceForm.notes}
              onChange={(e) => setSourceForm({ ...sourceForm, notes: e.target.value })}
            />
          </div>
          <div className="form-group full" style={{ flexDirection: "row", justifyContent: "flex-end", gap: "10px" }}>
            <button type="button" className="btn btn-secondary" onClick={() => setSourceModalOpen(false)}>Cancel</button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? "Saving..." : "Save Source"}
            </button>
          </div>
        </form>
      </Modal>

      <TransactionModal
        open={txModalOpen}
        onClose={() => {
          setTxModalOpen(false);
          setEditingTx(null);
        }}
        initialTx={editingTx}
        defaultType="income"
        onSaved={loadIncome}
      />
    </div>
  );
}
