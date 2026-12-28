import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Plus, Trash2, Users } from "lucide-react";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate, todayISO } from "../utils/format";
import Modal from "../components/Modal";

export default function SplitsPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [groups, setGroups] = useState([]);
  const [loading, setLoading] = useState(true);

  const [groupModalOpen, setGroupModalOpen] = useState(false);
  const [groupForm, setGroupForm] = useState({ name: "", members: "", notes: "" });

  const [expenseGroup, setExpenseGroup] = useState(null);
  const [expenseForm, setExpenseForm] = useState({ title: "", amount: "", paid_by: "", expense_date: todayISO() });
  const [submitting, setSubmitting] = useState(false);

  const currency = user?.currency || "USD";
  const dateFormat = user?.date_format || "YYYY-MM-DD";

  const loadGroups = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiRequest("/splits/groups");
      setGroups(res.groups || []);
    } catch (err) {
      showToast(err.message || "Failed to load split groups.", "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadGroups();
  }, [loadGroups]);

  const handleCreateGroup = async (e) => {
    e.preventDefault();
    if (submitting) return;
    setSubmitting(true);
    try {
      await apiRequest("/splits/groups", {
        method: "POST",
        body: groupForm,
      });
      showToast("Split group created.");
      setGroupForm({ name: "", members: "", notes: "" });
      setGroupModalOpen(false);
      loadGroups();
    } catch (err) {
      showToast(err.message || "Failed to create group.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleAddExpense = async (e) => {
    e.preventDefault();
    if (submitting || !expenseGroup) return;
    setSubmitting(true);
    try {
      await apiRequest(`/splits/groups/${expenseGroup.id}/expenses`, {
        method: "POST",
        body: {
          ...expenseForm,
          amount: Number(expenseForm.amount),
        },
      });
      showToast("Shared expense added.");
      setExpenseGroup(null);
      loadGroups();
    } catch (err) {
      showToast(err.message || "Failed to add expense.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleSettle = async (shareId) => {
    try {
      await apiRequest(`/splits/shares/${shareId}/settle`, { method: "POST" });
      showToast("Share marked as settled.");
      loadGroups();
    } catch (err) {
      showToast(err.message || "Settlement failed.", "error");
    }
  };

  const handleDeleteGroup = async (grp) => {
    if (!window.confirm(`Delete split group "${grp.name}"?`)) return;
    try {
      await apiRequest(`/splits/groups/${grp.id}`, { method: "DELETE" });
      showToast("Split group deleted.");
      loadGroups();
    } catch (err) {
      showToast(err.message || "Delete failed.", "error");
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Split Expenses & Shared Bills</h1>
          <p className="page-subtitle">
            Manage group trips, shared household bills, net member balances, and settlements.
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={() => setGroupModalOpen(true)}>
          <Plus size={16} /> New Split Group
        </button>
      </div>

      {loading ? (
        <div className="card">Loading split groups...</div>
      ) : groups.length === 0 ? (
        <div className="card empty-state">
          <Users size={28} color="var(--accent-gold)" />
          <p>No split groups created yet. Create a group for roommates, travel, or shared dinners.</p>
          <button type="button" className="btn btn-primary btn-sm" onClick={() => setGroupModalOpen(true)}>
            Create First Group
          </button>
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
          {groups.map((grp) => (
            <div key={grp.id} className="card">
              <div className="card-header">
                <div>
                  <h3 className="card-title" style={{ fontSize: "17px" }}>{grp.name}</h3>
                  <div style={{ fontSize: "12.5px", color: "var(--text-muted)" }}>
                    Members: {grp.members.join(", ")} · Total Group Spend:{" "}
                    <strong className="mono">{formatCurrency(grp.total_spend, currency)}</strong>
                  </div>
                </div>
                <div style={{ display: "flex", gap: "8px" }}>
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    onClick={() => {
                      setExpenseGroup(grp);
                      setExpenseForm({ title: "", amount: "", paid_by: grp.members[0] || "", expense_date: todayISO() });
                    }}
                  >
                    + Add Expense
                  </button>
                  <button type="button" className="btn-icon" onClick={() => handleDeleteGroup(grp)} aria-label="Delete group">
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>

              <div style={{ display: "flex", gap: "10px", flexWrap: "wrap", marginBottom: "14px" }}>
                {Object.entries(grp.balances || {}).map(([member, bal]) => (
                  <div
                    key={member}
                    style={{
                      padding: "8px 12px",
                      borderRadius: "10px",
                      background: "var(--bg-elevated)",
                      border: "1px solid var(--border-muted)",
                      fontSize: "12.5px",
                    }}
                  >
                    <strong>{member}:</strong>{" "}
                    <span
                      className="mono"
                      style={{
                        color: bal > 0 ? "var(--accent-emerald-bright)" : bal < 0 ? "var(--accent-coral)" : "var(--text-muted)",
                      }}
                    >
                      {bal > 0 ? `+${formatCurrency(bal, currency)} (owed)` : bal < 0 ? `${formatCurrency(bal, currency)} (owes)` : "Settled"}
                    </span>
                  </div>
                ))}
              </div>

              {grp.expenses?.length > 0 ? (
                <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
                  {grp.expenses.map((exp) => (
                    <div
                      key={exp.id}
                      style={{
                        padding: "12px",
                        borderRadius: "10px",
                        background: "var(--bg-elevated)",
                        border: "1px solid var(--border-muted)",
                      }}
                    >
                      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "8px" }}>
                        <div>
                          <strong>{exp.title}</strong>
                          <span style={{ fontSize: "12px", color: "var(--text-muted)" }}>
                            {" "}· Paid by {exp.paid_by} on {formatDate(exp.expense_date, dateFormat)}
                          </span>
                        </div>
                        <strong className="mono" style={{ color: "var(--accent-gold)" }}>
                          {formatCurrency(exp.amount, currency)}
                        </strong>
                      </div>
                      <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
                        {exp.shares.map((s) => (
                          <div key={s.id} style={{ display: "inline-flex", alignItems: "center", gap: "6px", fontSize: "12px" }}>
                            <span className={`badge ${s.is_settled ? "badge-emerald" : "badge-amber"}`}>
                              {s.member_name}: {formatCurrency(s.owed_amount, currency)} {s.is_settled ? "✓" : ""}
                            </span>
                            {!s.is_settled ? (
                              <button type="button" className="btn btn-secondary btn-sm" style={{ padding: "2px 8px", fontSize: "11px" }} onClick={() => handleSettle(s.id)}>
                                <CheckCircle2 size={12} /> Settle
                              </button>
                            ) : null}
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p style={{ fontSize: "12.5px", color: "var(--text-muted)" }}>No shared expenses logged in this group yet.</p>
              )}
            </div>
          ))}
        </div>
      )}

      <Modal open={groupModalOpen} onClose={() => setGroupModalOpen(false)} title="Create Split Group">
        <form onSubmit={handleCreateGroup} className="form-grid">
          <div className="form-group full">
            <label className="form-label">Group Name</label>
            <input type="text" className="form-control" value={groupForm.name} onChange={(e) => setGroupForm({ ...groupForm, name: e.target.value })} placeholder="e.g., Apartment 4B Roommates" required />
          </div>
          <div className="form-group full">
            <label className="form-label">Members (comma-separated)</label>
            <input type="text" className="form-control" value={groupForm.members} onChange={(e) => setGroupForm({ ...groupForm, members: e.target.value })} placeholder="Alex, Jordan, Sam" required />
          </div>
          <div className="form-group full">
            <label className="form-label">Notes (Optional)</label>
            <input type="text" className="form-control" value={groupForm.notes} onChange={(e) => setGroupForm({ ...groupForm, notes: e.target.value })} />
          </div>
          <div className="form-group full" style={{ flexDirection: "row", justifyContent: "flex-end", gap: "10px" }}>
            <button type="button" className="btn btn-secondary" onClick={() => setGroupModalOpen(false)}>Cancel</button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>{submitting ? "Creating..." : "Create Group"}</button>
          </div>
        </form>
      </Modal>

      <Modal open={Boolean(expenseGroup)} onClose={() => setExpenseGroup(null)} title={`Add Shared Expense — ${expenseGroup?.name || ""}`}>
        <form onSubmit={handleAddExpense} className="form-grid">
          <div className="form-group full">
            <label className="form-label">Title</label>
            <input type="text" className="form-control" value={expenseForm.title} onChange={(e) => setExpenseForm({ ...expenseForm, title: e.target.value })} placeholder="e.g., Groceries & Utilities" required />
          </div>
          <div className="form-group">
            <label className="form-label">Amount (Split Equally)</label>
            <input type="number" step="0.01" min="0.01" className="form-control mono" value={expenseForm.amount} onChange={(e) => setExpenseForm({ ...expenseForm, amount: e.target.value })} required />
          </div>
          <div className="form-group">
            <label className="form-label">Paid By</label>
            <select className="form-control" value={expenseForm.paid_by} onChange={(e) => setExpenseForm({ ...expenseForm, paid_by: e.target.value })}>
              {(expenseGroup?.members || []).map((m) => <option key={m} value={m}>{m}</option>)}
            </select>
          </div>
          <div className="form-group full">
            <label className="form-label">Date</label>
            <input type="date" className="form-control" value={expenseForm.expense_date} onChange={(e) => setExpenseForm({ ...expenseForm, expense_date: e.target.value })} required />
          </div>
          <div className="form-group full" style={{ flexDirection: "row", justifyContent: "flex-end", gap: "10px" }}>
            <button type="button" className="btn btn-secondary" onClick={() => setExpenseGroup(null)}>Cancel</button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>{submitting ? "Saving..." : "Add Shared Expense"}</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
