import React, { useCallback, useEffect, useState } from "react";
import { Calendar, Edit2, PiggyBank, Plus, Trash2 } from "lucide-react";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate, todayISO } from "../utils/format";
import StatCard from "../components/StatCard";
import Modal from "../components/Modal";

export default function GoalsPage() {
  const { user, refreshUnreadCount } = useAuth();
  const { showToast } = useToast();
  const [goals, setGoals] = useState([]);
  const [summary, setSummary] = useState({});
  const [loading, setLoading] = useState(true);

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({ title: "", category: "Emergency Fund", target_amount: "", current_amount: "0", deadline: "", notes: "" });

  const [contribGoal, setContribGoal] = useState(null);
  const [contribForm, setContribForm] = useState({ amount: "", contribution_date: todayISO(), note: "" });
  const [submitting, setSubmitting] = useState(false);
  const [simGoalId, setSimGoalId] = useState("");
  const [simMonthly, setSimMonthly] = useState("250");
  const [simResult, setSimResult] = useState(null);
  const [simulating, setSimulating] = useState(false);

  const currency = user?.currency || "USD";
  const dateFormat = user?.date_format || "YYYY-MM-DD";

  const loadGoals = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiRequest("/goals");
      const list = res.goals || [];
      setGoals(list);
      setSummary(res.summary || {});
      if (!simGoalId && list.length > 0) {
        setSimGoalId(String(list[0].id));
      }
    } catch (err) {
      showToast(err.message || "Failed to load savings goals.", "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadGoals();
  }, [loadGoals]);

  const openModal = (goal = null) => {
    setEditing(goal);
    if (goal) {
      setForm({
        title: goal.title,
        category: goal.category,
        target_amount: String(goal.target_amount),
        current_amount: String(goal.current_amount),
        deadline: goal.deadline || "",
        notes: goal.notes || "",
      });
    } else {
      setForm({ title: "", category: "Emergency Fund", target_amount: "", current_amount: "0", deadline: "", notes: "" });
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
        target_amount: Number(form.target_amount),
        current_amount: Number(form.current_amount || 0),
        deadline: form.deadline || null,
      };
      if (editing) {
        await apiRequest(`/goals/${editing.id}`, { method: "PUT", body });
        showToast("Savings goal updated.");
      } else {
        await apiRequest("/goals", { method: "POST", body });
        showToast("Savings goal created.");
      }
      setModalOpen(false);
      loadGoals();
      refreshUnreadCount();
    } catch (err) {
      showToast(err.message || "Failed to save goal.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleContribute = async (e) => {
    e.preventDefault();
    if (submitting || !contribGoal) return;
    setSubmitting(true);
    try {
      await apiRequest(`/goals/${contribGoal.id}/contribute`, {
        method: "POST",
        body: {
          amount: Number(contribForm.amount),
          contribution_date: contribForm.contribution_date,
          note: contribForm.note,
        },
      });
      showToast("Contribution added!");
      setContribGoal(null);
      setContribForm({ amount: "", contribution_date: todayISO(), note: "" });
      loadGoals();
      refreshUnreadCount();
    } catch (err) {
      showToast(err.message || "Failed to add contribution.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (goal) => {
    if (!window.confirm(`Delete goal "${goal.title}"?`)) return;
    try {
      await apiRequest(`/goals/${goal.id}`, { method: "DELETE" });
      showToast("Savings goal deleted.");
      loadGoals();
    } catch (err) {
      showToast(err.message || "Delete failed.", "error");
    }
  };

  const handleSimulate = async (e) => {
    e.preventDefault();
    if (!simGoalId) return;
    setSimulating(true);
    try {
      const res = await apiRequest(`/goals/${simGoalId}/simulate`, {
        method: "POST",
        body: { monthly_contribution: Number(simMonthly) },
      });
      setSimResult(res);
    } catch (err) {
      showToast(err.message || "Simulation failed.", "error");
    } finally {
      setSimulating(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Savings Goals</h1>
          <p className="page-subtitle">
            Track targets, add contributions, and project completion dates based on saving velocity.
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={() => openModal()}>
          <Plus size={16} /> New Savings Goal
        </button>
      </div>

      <div className="grid-kpi">
        <StatCard title="Total Saved" value={formatCurrency(summary.total_saved, currency)} icon={PiggyBank} tone="emerald" />
        <StatCard title="Combined Target" value={formatCurrency(summary.total_target, currency)} icon={PiggyBank} tone="gold" />
        <StatCard title="Overall Progress" value={`${summary.overall_progress_pct || 0}%`} icon={PiggyBank} tone="emerald" />
        <StatCard title="Active / Completed" value={`${summary.active_count || 0} / ${summary.completed_count || 0}`} icon={Calendar} tone="gold" />
      </div>

      {loading ? (
        <div className="card">Loading savings goals...</div>
      ) : goals.length === 0 ? (
        <div className="card empty-state">
          <p>No savings goals created yet. Start building your emergency fund or milestone reserve.</p>
          <button type="button" className="btn btn-primary btn-sm" onClick={() => openModal()}>
            Create First Goal
          </button>
        </div>
      ) : (
        <div className="grid-2">
          {goals.map((g) => (
            <div key={g.id} className="card">
              <div className="card-header">
                <div>
                  <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                    <h3 className="card-title">{g.title}</h3>
                    <span className={`badge ${g.status === "completed" ? "badge-emerald" : "badge-gold"}`}>
                      {g.status === "completed" ? "Completed" : g.category}
                    </span>
                  </div>
                  {g.deadline ? (
                    <div style={{ fontSize: "12px", color: "var(--text-muted)", marginTop: "2px" }}>
                      Target Deadline: {formatDate(g.deadline, dateFormat)}
                    </div>
                  ) : null}
                </div>
                <div style={{ display: "flex", gap: "6px" }}>
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    onClick={() => {
                      setContribGoal(g);
                      setContribForm({ amount: "", contribution_date: todayISO(), note: "" });
                    }}
                  >
                    + Contribute
                  </button>
                  <button type="button" className="btn-icon" onClick={() => openModal(g)} aria-label="Edit goal">
                    <Edit2 size={14} />
                  </button>
                  <button type="button" className="btn-icon" onClick={() => handleDelete(g)} aria-label="Delete goal">
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>

              <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "6px", fontSize: "13.5px" }}>
                <span className="mono" style={{ fontWeight: 700, color: "var(--accent-emerald-bright)" }}>
                  {formatCurrency(g.current_amount, currency)}
                </span>
                <span className="mono" style={{ color: "var(--text-secondary)" }}>
                  of {formatCurrency(g.target_amount, currency)} ({g.progress_pct}%)
                </span>
              </div>

              <div className="progress-track" style={{ marginBottom: "12px" }}>
                <div className="progress-fill" style={{ width: `${Math.min(100, g.progress_pct)}%` }} />
              </div>

              <div style={{ padding: "10px 12px", borderRadius: "10px", background: "var(--bg-elevated)", fontSize: "12.5px", color: "var(--text-secondary)" }}>
                <div>
                  Remaining: <strong className="mono">{formatCurrency(g.remaining_amount, currency)}</strong>
                  {g.projection?.monthly_pace > 0 ? (
                    <> · Pace: <strong className="mono">{formatCurrency(g.projection.monthly_pace, currency)}/mo</strong></>
                  ) : null}
                </div>
                <div style={{ marginTop: "3px", color: g.projection?.on_track === false ? "var(--accent-coral)" : "var(--accent-gold)" }}>
                  {g.projection?.estimated_completion_date
                    ? `Estimated Completion: ${formatDate(g.projection.estimated_completion_date, dateFormat)} (${g.projection.note})`
                    : g.projection?.note}
                </div>
              </div>

              {g.contributions?.length > 0 ? (
                <div style={{ marginTop: "12px" }}>
                  <div style={{ fontSize: "11.5px", color: "var(--text-muted)", marginBottom: "6px" }}>Recent Contributions</div>
                  <div style={{ display: "flex", flexDirection: "column", gap: "5px" }}>
                    {g.contributions.slice(0, 3).map((c) => (
                      <div key={c.id} style={{ display: "flex", justifyContent: "space-between", fontSize: "12px" }}>
                        <span style={{ color: "var(--text-secondary)" }}>
                          {formatDate(c.contribution_date, dateFormat)} · {c.note || "Contribution"}
                        </span>
                        <span className="mono" style={{ color: "var(--accent-emerald-bright)" }}>
                          +{formatCurrency(c.amount, currency)}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              ) : null}
            </div>
          ))}
        </div>
      )}

      {goals.length > 0 ? (
        <div className="card" style={{ marginTop: "18px" }}>
          <div className="card-header">
            <h3 className="card-title">Goal Milestone What-If Simulator</h3>
            <span className="badge badge-gold">Pace Forecast</span>
          </div>
          <form onSubmit={handleSimulate} className="form-grid" style={{ marginBottom: "14px" }}>
            <div className="form-group">
              <label className="form-label">Select Goal</label>
              <select className="form-control" value={simGoalId} onChange={(e) => setSimGoalId(e.target.value)}>
                {goals.map((g) => (
                  <option key={g.id} value={g.id}>{g.title}</option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">Monthly Contribution</label>
              <input
                type="number"
                min="1"
                step="1"
                className="form-control mono"
                value={simMonthly}
                onChange={(e) => setSimMonthly(e.target.value)}
                required
              />
            </div>
            <div className="form-group" style={{ justifyContent: "flex-end" }}>
              <button type="submit" className="btn btn-primary" disabled={simulating}>
                {simulating ? "Simulating..." : "Simulate Pace"}
              </button>
            </div>
          </form>
          {simResult ? (
            <div className="alert-box" style={{ justifyContent: "space-between", flexWrap: "wrap", gap: "10px" }}>
              <div>
                <strong>{simResult.goal_title}</strong>: {formatCurrency(simResult.remaining_amount, currency)} remaining ·{" "}
                <strong>{simResult.months_to_complete} month(s)</strong> at {formatCurrency(simResult.monthly_contribution, currency)}/mo →{" "}
                <span className="mono">{formatDate(simResult.projected_completion_date, dateFormat)}</span>
              </div>
              {simResult.deadline ? (
                <span className={`badge ${simResult.on_track_for_deadline ? "badge-emerald" : "badge-coral"}`}>
                  {simResult.on_track_for_deadline
                    ? "On Track for Deadline"
                    : `Needs ${formatCurrency(simResult.required_monthly_for_deadline, currency)}/mo`}
                </span>
              ) : null}
            </div>
          ) : null}
        </div>
      ) : null}

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title={editing ? "Edit Savings Goal" : "Create Savings Goal"}>
        <form onSubmit={handleSave} className="form-grid">
          <div className="form-group full">
            <label className="form-label">Goal Title</label>
            <input type="text" className="form-control" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="e.g., House Down Payment" required />
          </div>
          <div className="form-group">
            <label className="form-label">Category</label>
            <input type="text" className="form-control" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} />
          </div>
          <div className="form-group">
            <label className="form-label">Target Deadline</label>
            <input type="date" className="form-control" value={form.deadline} onChange={(e) => setForm({ ...form, deadline: e.target.value })} />
          </div>
          <div className="form-group">
            <label className="form-label">Target Amount</label>
            <input type="number" step="0.01" min="1" className="form-control mono" value={form.target_amount} onChange={(e) => setForm({ ...form, target_amount: e.target.value })} required />
          </div>
          <div className="form-group">
            <label className="form-label">Current Saved Amount</label>
            <input type="number" step="0.01" min="0" className="form-control mono" value={form.current_amount} onChange={(e) => setForm({ ...form, current_amount: e.target.value })} />
          </div>
          <div className="form-group full">
            <label className="form-label">Notes</label>
            <input type="text" className="form-control" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
          </div>
          <div className="form-group full" style={{ flexDirection: "row", justifyContent: "flex-end", gap: "10px" }}>
            <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>Cancel</button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? "Saving..." : "Save Goal"}
            </button>
          </div>
        </form>
      </Modal>

      <Modal open={Boolean(contribGoal)} onClose={() => setContribGoal(null)} title={`Contribute to ${contribGoal?.title || ""}`}>
        <form onSubmit={handleContribute} className="form-grid">
          <div className="form-group">
            <label className="form-label">Contribution Amount</label>
            <input type="number" step="0.01" min="0.01" className="form-control mono" value={contribForm.amount} onChange={(e) => setContribForm({ ...contribForm, amount: e.target.value })} required />
          </div>
          <div className="form-group">
            <label className="form-label">Date</label>
            <input type="date" className="form-control" value={contribForm.contribution_date} onChange={(e) => setContribForm({ ...contribForm, contribution_date: e.target.value })} required />
          </div>
          <div className="form-group full">
            <label className="form-label">Note</label>
            <input type="text" className="form-control" value={contribForm.note} onChange={(e) => setContribForm({ ...contribForm, note: e.target.value })} placeholder="Monthly transfer" />
          </div>
          <div className="form-group full" style={{ flexDirection: "row", justifyContent: "flex-end", gap: "10px" }}>
            <button type="button" className="btn btn-secondary" onClick={() => setContribGoal(null)}>Cancel</button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? "Adding..." : "Add Contribution"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
