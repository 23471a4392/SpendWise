import React, { useCallback, useEffect, useState } from "react";
import { AlertTriangle, BellRing, CheckCircle2, Edit2, Plus, Trash2 } from "lucide-react";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate, todayISO } from "../utils/format";
import StatCard from "../components/StatCard";
import Modal from "../components/Modal";

export default function SubscriptionsPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [items, setItems] = useState([]);
  const [summary, setSummary] = useState({});
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const [form, setForm] = useState({
    service_name: "",
    category: "Entertainment",
    billing_cycle: "monthly",
    amount: "",
    next_renewal_date: todayISO(),
    cancel_notice_days: "7",
    auto_renew: true,
    status: "active",
    notes: "",
  });

  const currency = user?.currency || "USD";
  const dateFormat = user?.date_format || "YYYY-MM-DD";

  const loadSubs = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiRequest("/subscriptions");
      setItems(res.subscriptions || []);
      setSummary(res.summary || {});
    } catch (err) {
      showToast(err.message || "Failed to load subscriptions.", "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadSubs();
  }, [loadSubs]);

  const openModal = (s = null) => {
    setEditing(s);
    if (s) {
      setForm({
        service_name: s.service_name,
        category: s.category,
        billing_cycle: s.billing_cycle,
        amount: String(s.amount),
        next_renewal_date: s.next_renewal_date,
        cancel_notice_days: String(s.cancel_notice_days),
        auto_renew: s.auto_renew,
        status: s.status,
        notes: s.notes || "",
      });
    } else {
      setForm({
        service_name: "",
        category: "Entertainment",
        billing_cycle: "monthly",
        amount: "",
        next_renewal_date: todayISO(),
        cancel_notice_days: "7",
        auto_renew: true,
        status: "active",
        notes: "",
      });
    }
    setModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    if (submitting) return;
    setSubmitting(true);
    try {
      const body = {
        ...form,
        amount: Number(form.amount),
        cancel_notice_days: Number(form.cancel_notice_days || 7),
      };
      if (editing) {
        await apiRequest(`/subscriptions/${editing.id}`, { method: "PUT", body });
        showToast("Subscription updated.");
      } else {
        await apiRequest("/subscriptions", { method: "POST", body });
        showToast("Subscription added.");
      }
      setModalOpen(false);
      loadSubs();
    } catch (err) {
      showToast(err.message || "Failed to save subscription.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleRenew = async (s) => {
    try {
      await apiRequest(`/subscriptions/${s.id}/renew`, { method: "POST" });
      showToast(`Recorded renewal for "${s.service_name}" and advanced next renewal date.`);
      loadSubs();
    } catch (err) {
      showToast(err.message || "Renewal failed.", "error");
    }
  };

  const handleDelete = async (s) => {
    if (!window.confirm(`Delete subscription "${s.service_name}"?`)) return;
    try {
      await apiRequest(`/subscriptions/${s.id}`, { method: "DELETE" });
      showToast("Subscription deleted.");
      loadSubs();
    } catch (err) {
      showToast(err.message || "Delete failed.", "error");
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Subscription Renewal Tracker</h1>
          <p className="page-subtitle">
            Monitor SaaS, streaming, and membership renewals with annual run-rate & cancellation window alerts.
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={() => openModal()}>
          <Plus size={16} /> Add Subscription
        </button>
      </div>

      <div className="grid-kpi">
        <StatCard title="Monthly Run-Rate" value={formatCurrency(summary.monthly_total, currency)} subtitle={`${summary.active_count || 0} active`} icon={BellRing} tone="gold" />
        <StatCard title="Projected Annual Cost" value={formatCurrency(summary.annual_total, currency)} icon={BellRing} tone="coral" />
        <StatCard title="Cancel Window Alerts" value={String(summary.cancel_alert_count || 0)} subtitle="Renewals inside notice window" icon={AlertTriangle} tone={summary.cancel_alert_count ? "coral" : "emerald"} />
        <StatCard title="Paused / Cancelled" value={`${summary.paused_count || 0} / ${summary.cancelled_count || 0}`} icon={BellRing} tone="emerald" />
      </div>

      <div className="card">
        {loading ? (
          <div className="empty-state">Loading subscriptions...</div>
        ) : items.length === 0 ? (
          <div className="empty-state">
            <p>No subscriptions tracked yet.</p>
            <button type="button" className="btn btn-primary btn-sm" onClick={() => openModal()}>Add First Subscription</button>
          </div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Service</th>
                  <th>Cycle</th>
                  <th>Next Renewal</th>
                  <th>Status</th>
                  <th style={{ textAlign: "right" }}>Amount</th>
                  <th style={{ textAlign: "right" }}>Annualized</th>
                  <th style={{ textAlign: "right" }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {items.map((s) => (
                  <tr key={s.id}>
                    <td>
                      <div style={{ display: "flex", alignItems: "center", gap: "8px", fontWeight: 600 }}>
                        {s.service_name}
                        {s.cancel_window_alert ? <span className="badge badge-amber">Cancel Window</span> : null}
                      </div>
                      <div style={{ fontSize: "11.5px", color: "var(--text-muted)" }}>{s.category} · Notice: {s.cancel_notice_days}d</div>
                    </td>
                    <td style={{ textTransform: "capitalize" }}>{s.billing_cycle}</td>
                    <td className="mono">{formatDate(s.next_renewal_date, dateFormat)}</td>
                    <td>
                      <span className={`badge ${s.status === "active" ? "badge-emerald" : s.status === "paused" ? "badge-gold" : "badge-muted"}`}>
                        {s.status}
                      </span>
                    </td>
                    <td className="mono" style={{ textAlign: "right" }}>{formatCurrency(s.amount, currency)}</td>
                    <td className="mono" style={{ textAlign: "right", color: "var(--accent-gold)" }}>{formatCurrency(s.annual_equivalent, currency)}</td>
                    <td style={{ textAlign: "right" }}>
                      <div style={{ display: "inline-flex", gap: "6px" }}>
                        {s.status === "active" ? (
                          <button type="button" className="btn btn-primary btn-sm" onClick={() => handleRenew(s)}>
                            <CheckCircle2 size={13} /> Renew
                          </button>
                        ) : null}
                        <button type="button" className="btn-icon" onClick={() => openModal(s)} aria-label="Edit subscription">
                          <Edit2 size={14} />
                        </button>
                        <button type="button" className="btn-icon" onClick={() => handleDelete(s)} aria-label="Delete subscription">
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title={editing ? "Edit Subscription" : "Add Subscription"}>
        <form onSubmit={handleSave} className="form-grid">
          <div className="form-group full">
            <label className="form-label">Service Name</label>
            <input type="text" className="form-control" value={form.service_name} onChange={(e) => setForm({ ...form, service_name: e.target.value })} placeholder="e.g., Spotify Duo, AWS, Adobe CC" required />
          </div>
          <div className="form-group">
            <label className="form-label">Category</label>
            <input type="text" className="form-control" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} />
          </div>
          <div className="form-group">
            <label className="form-label">Billing Cycle</label>
            <select className="form-control" value={form.billing_cycle} onChange={(e) => setForm({ ...form, billing_cycle: e.target.value })}>
              <option value="weekly">Weekly</option>
              <option value="monthly">Monthly</option>
              <option value="quarterly">Quarterly</option>
              <option value="yearly">Yearly</option>
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Amount</label>
            <input type="number" step="0.01" min="0.01" className="form-control mono" value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} required />
          </div>
          <div className="form-group">
            <label className="form-label">Next Renewal Date</label>
            <input type="date" className="form-control" value={form.next_renewal_date} onChange={(e) => setForm({ ...form, next_renewal_date: e.target.value })} required />
          </div>
          <div className="form-group">
            <label className="form-label">Cancel Notice (Days Before)</label>
            <input type="number" min="0" max="60" className="form-control mono" value={form.cancel_notice_days} onChange={(e) => setForm({ ...form, cancel_notice_days: e.target.value })} />
          </div>
          <div className="form-group">
            <label className="form-label">Status</label>
            <select className="form-control" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
              <option value="active">Active</option>
              <option value="paused">Paused</option>
              <option value="cancelled">Cancelled</option>
            </select>
          </div>
          <div className="form-group full" style={{ flexDirection: "row", justifyContent: "flex-end", gap: "10px" }}>
            <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>Cancel</button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>{submitting ? "Saving..." : "Save Subscription"}</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
