import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Edit2, Plus, Repeat, Trash2 } from "lucide-react";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate, todayISO } from "../utils/format";
import StatCard from "../components/StatCard";
import Modal from "../components/Modal";

const PAYMENT_TYPES = [
  "Monthly Rent",
  "Electricity Bill",
  "Internet Bill",
  "Subscription",
  "Loan Payment",
  "Custom",
];

export default function RecurringPage() {
  const { user, refreshUnreadCount } = useAuth();
  const { showToast } = useToast();
  const [items, setItems] = useState([]);
  const [summary, setSummary] = useState({});
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [processingDue, setProcessingDue] = useState(false);

  const [form, setForm] = useState({
    title: "",
    payment_type: "Monthly Rent",
    category: "Housing",
    amount: "",
    frequency: "monthly",
    next_due_date: todayISO(),
    payment_method: "Bank Transfer",
    reminder_days_before: "3",
    notes: "",
    is_active: true,
  });

  const currency = user?.currency || "USD";
  const dateFormat = user?.date_format || "YYYY-MM-DD";

  const loadRecurring = useCallback(async () => {
    setLoading(true);
    try {
      const [rpRes, catRes] = await Promise.all([
        apiRequest("/recurring"),
        apiRequest("/categories?type=expense"),
      ]);
      setItems(rpRes.items || []);
      setSummary(rpRes.summary || {});
      setCategories(catRes.categories || []);
    } catch (err) {
      showToast(err.message || "Failed to load recurring payments.", "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadRecurring();
  }, [loadRecurring]);

  const openModal = (rp = null) => {
    setEditing(rp);
    if (rp) {
      setForm({
        title: rp.title,
        payment_type: rp.payment_type,
        category: rp.category,
        amount: String(rp.amount),
        frequency: rp.frequency,
        next_due_date: rp.next_due_date,
        payment_method: rp.payment_method,
        reminder_days_before: String(rp.reminder_days_before),
        notes: rp.notes || "",
        is_active: rp.is_active,
      });
    } else {
      setForm({
        title: "",
        payment_type: "Monthly Rent",
        category: "Housing",
        amount: "",
        frequency: "monthly",
        next_due_date: todayISO(),
        payment_method: "Bank Transfer",
        reminder_days_before: "3",
        notes: "",
        is_active: true,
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
        reminder_days_before: Number(form.reminder_days_before || 3),
      };
      if (editing) {
        await apiRequest(`/recurring/${editing.id}`, { method: "PUT", body });
        showToast("Recurring payment updated.");
      } else {
        await apiRequest("/recurring", { method: "POST", body });
        showToast("Recurring payment scheduled.");
      }
      setModalOpen(false);
      loadRecurring();
      refreshUnreadCount();
    } catch (err) {
      showToast(err.message || "Failed to save recurring payment.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleMarkPaid = async (rp) => {
    try {
      await apiRequest(`/recurring/${rp.id}/pay`, { method: "POST", body: { paid_date: todayISO() } });
      showToast(`Recorded payment for "${rp.title}" and advanced next due date.`);
      loadRecurring();
      refreshUnreadCount();
    } catch (err) {
      showToast(err.message || "Failed to record payment.", "error");
    }
  };

  const handleProcessDue = async () => {
    setProcessingDue(true);
    try {
      const res = await apiRequest("/recurring/process-due", { method: "POST", body: {} });
      showToast(`Processed ${res.processed_count} due recurring bill(s).`);
      loadRecurring();
      refreshUnreadCount();
    } catch (err) {
      showToast(err.message || "Failed to process due bills.", "error");
    } finally {
      setProcessingDue(false);
    }
  };

  const handleDelete = async (rp) => {
    if (!window.confirm(`Delete recurring payment "${rp.title}"?`)) return;
    try {
      await apiRequest(`/recurring/${rp.id}`, { method: "DELETE" });
      showToast("Recurring payment deleted.");
      loadRecurring();
    } catch (err) {
      showToast(err.message || "Delete failed.", "error");
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Recurring Payments & Bills</h1>
          <p className="page-subtitle">
            Manage rent, utilities, subscriptions, and loan payments with automated reminders.
          </p>
        </div>
        <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
          <button type="button" className="btn btn-gold" onClick={handleProcessDue} disabled={processingDue}>
            <CheckCircle2 size={16} /> {processingDue ? "Processing..." : "Process Due Bills"}
          </button>
          <button type="button" className="btn btn-primary" onClick={() => openModal()}>
            <Plus size={16} /> Schedule Recurring Bill
          </button>
        </div>
      </div>

      <div className="grid-kpi">
        <StatCard title="Monthly Commitment" value={formatCurrency(summary.estimated_monthly_total, currency)} icon={Repeat} tone="gold" />
        <StatCard title="Active Schedules" value={String(summary.active_count || 0)} icon={Repeat} tone="emerald" />
        <StatCard title="Due Soon" value={String(summary.due_soon_count || 0)} icon={Repeat} tone="gold" />
        <StatCard title="Overdue" value={String(summary.overdue_count || 0)} icon={Repeat} tone={summary.overdue_count ? "coral" : "emerald"} />
      </div>

      <div className="card">
        {loading ? (
          <div className="empty-state">Loading recurring bills...</div>
        ) : items.length === 0 ? (
          <div className="empty-state">
            <p>No recurring payments scheduled yet.</p>
            <button type="button" className="btn btn-primary btn-sm" onClick={() => openModal()}>
              Add Rent, Utility, or Subscription
            </button>
          </div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Bill / Payment</th>
                  <th>Type</th>
                  <th>Frequency</th>
                  <th>Next Due Date</th>
                  <th>Status</th>
                  <th style={{ textAlign: "right" }}>Amount</th>
                  <th style={{ textAlign: "right" }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {items.map((rp) => {
                  const statusBadge =
                    rp.due_status === "overdue"
                      ? "badge-crimson"
                      : rp.due_status === "due_soon"
                      ? "badge-amber"
                      : rp.due_status === "inactive"
                      ? "badge-muted"
                      : "badge-emerald";
                  return (
                    <tr key={rp.id}>
                      <td>
                        <div style={{ fontWeight: 600 }}>{rp.title}</div>
                        <div style={{ fontSize: "11.5px", color: "var(--text-muted)" }}>{rp.category} · {rp.payment_method}</div>
                      </td>
                      <td>{rp.payment_type}</td>
                      <td style={{ textTransform: "capitalize" }}>{rp.frequency}</td>
                      <td className="mono">{formatDate(rp.next_due_date, dateFormat)}</td>
                      <td>
                        <span className={`badge ${statusBadge}`}>
                          {rp.due_status === "overdue"
                            ? `${Math.abs(rp.days_until_due)}d overdue`
                            : rp.due_status === "due_soon"
                            ? rp.days_until_due === 0
                              ? "Due today"
                              : `Due in ${rp.days_until_due}d`
                            : rp.due_status === "inactive"
                            ? "Paused"
                            : `In ${rp.days_until_due}d`}
                        </span>
                      </td>
                      <td className="mono" style={{ textAlign: "right", fontWeight: 600, color: "var(--accent-gold)" }}>
                        {formatCurrency(rp.amount, currency)}
                      </td>
                      <td style={{ textAlign: "right" }}>
                        <div style={{ display: "inline-flex", gap: "6px" }}>
                          <button type="button" className="btn btn-primary btn-sm" onClick={() => handleMarkPaid(rp)}>
                            <CheckCircle2 size={14} /> Mark Paid
                          </button>
                          <button type="button" className="btn-icon" onClick={() => openModal(rp)} aria-label="Edit recurring">
                            <Edit2 size={14} />
                          </button>
                          <button type="button" className="btn-icon" onClick={() => handleDelete(rp)} aria-label="Delete recurring">
                            <Trash2 size={14} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title={editing ? "Edit Recurring Payment" : "Add Recurring Payment"}>
        <form onSubmit={handleSave} className="form-grid">
          <div className="form-group full">
            <label className="form-label">Title</label>
            <input type="text" className="form-control" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="e.g., Apartment Rent" required />
          </div>
          <div className="form-group">
            <label className="form-label">Payment Type</label>
            <select className="form-control" value={form.payment_type} onChange={(e) => setForm({ ...form, payment_type: e.target.value })}>
              {PAYMENT_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Category</label>
            <select className="form-control" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
              {categories.map((c) => <option key={c.id} value={c.name}>{c.name}</option>)}
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Amount</label>
            <input type="number" step="0.01" min="0.01" className="form-control mono" value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} required />
          </div>
          <div className="form-group">
            <label className="form-label">Frequency</label>
            <select className="form-control" value={form.frequency} onChange={(e) => setForm({ ...form, frequency: e.target.value })}>
              <option value="weekly">Weekly</option>
              <option value="monthly">Monthly</option>
              <option value="quarterly">Quarterly</option>
              <option value="yearly">Yearly</option>
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Next Due Date</label>
            <input type="date" className="form-control" value={form.next_due_date} onChange={(e) => setForm({ ...form, next_due_date: e.target.value })} required />
          </div>
          <div className="form-group">
            <label className="form-label">Reminder Days Before</label>
            <input type="number" min="0" max="30" className="form-control mono" value={form.reminder_days_before} onChange={(e) => setForm({ ...form, reminder_days_before: e.target.value })} />
          </div>
          <div className="form-group full">
            <label className="form-label">Notes</label>
            <input type="text" className="form-control" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
          </div>
          <div className="form-group full" style={{ flexDirection: "row", justifyContent: "flex-end", gap: "10px" }}>
            <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>Cancel</button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? "Saving..." : "Save Schedule"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
