import React, { useCallback, useEffect, useState } from "react";
import { Bell, Check, CheckCheck, Mail, SlidersHorizontal, Trash2 } from "lucide-react";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate } from "../utils/format";

export default function NotificationsPage() {
  const { user, setUnreadCount } = useAuth();
  const { showToast } = useToast();
  const [items, setItems] = useState([]);
  const [filterType, setFilterType] = useState("all");
  const [loading, setLoading] = useState(true);
  const [prefs, setPrefs] = useState(null);
  const [digest, setDigest] = useState(null);
  const [savingPrefs, setSavingPrefs] = useState(false);

  const currency = user?.currency || "USD";
  const dateFormat = user?.date_format || "YYYY-MM-DD";

  const loadNotifications = useCallback(async () => {
    setLoading(true);
    try {
      const [res, prefRes] = await Promise.all([
        apiRequest("/notifications"),
        apiRequest("/notifications/preferences"),
      ]);
      setItems(res.notifications || []);
      setUnreadCount(res.unread_count || 0);
      setPrefs(prefRes.preferences || null);
    } catch (err) {
      showToast(err.message || "Failed to load notifications.", "error");
    } finally {
      setLoading(false);
    }
  }, [setUnreadCount, showToast]);

  const handleSavePrefs = async (nextPrefs) => {
    setSavingPrefs(true);
    try {
      const res = await apiRequest("/notifications/preferences", { method: "PUT", body: nextPrefs });
      setPrefs(res.preferences);
      showToast("Notification preferences saved.");
    } catch (err) {
      showToast(err.message || "Failed to save preferences.", "error");
    } finally {
      setSavingPrefs(false);
    }
  };

  const handlePreviewDigest = async () => {
    try {
      const res = await apiRequest("/notifications/digest-preview", { method: "POST" });
      setDigest(res.digest);
      showToast("Weekly financial digest generated.");
    } catch (err) {
      showToast(err.message || "Failed to generate digest.", "error");
    }
  };

  useEffect(() => {
    loadNotifications();
  }, [loadNotifications]);

  const markRead = async (id) => {
    try {
      await apiRequest(`/notifications/${id}/read`, { method: "POST" });
      loadNotifications();
    } catch (err) {
      showToast(err.message || "Update failed.", "error");
    }
  };

  const markAllRead = async () => {
    try {
      await apiRequest("/notifications/read-all", { method: "POST" });
      showToast("All notifications marked as read.");
      loadNotifications();
    } catch (err) {
      showToast(err.message || "Update failed.", "error");
    }
  };

  const deleteNotification = async (id) => {
    try {
      await apiRequest(`/notifications/${id}`, { method: "DELETE" });
      loadNotifications();
    } catch (err) {
      showToast(err.message || "Delete failed.", "error");
    }
  };

  const filtered = filterType === "all" ? items : items.filter((n) => n.type === filterType);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Notification Center</h1>
          <p className="page-subtitle">
            Real-time alerts from your budgets, upcoming bills, loan EMIs, and savings milestones.
          </p>
        </div>
        <button type="button" className="btn btn-secondary" onClick={markAllRead}>
          <CheckCheck size={16} /> Mark All Read
        </button>
      </div>

      <div className="card" style={{ marginBottom: "18px", padding: "14px 18px" }}>
        <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
          {[
            { id: "all", label: "All Alerts" },
            { id: "budget_alert", label: "Budget Thresholds" },
            { id: "recurring_due", label: "Recurring Payments" },
            { id: "loan_due", label: "Loan EMIs" },
            { id: "savings_milestone", label: "Savings Milestones" },
          ].map((tab) => (
            <button
              key={tab.id}
              type="button"
              className={`btn btn-sm ${filterType === tab.id ? "btn-primary" : "btn-secondary"}`}
              onClick={() => setFilterType(tab.id)}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      <div className="card">
        {loading ? (
          <div className="empty-state">Syncing notifications...</div>
        ) : filtered.length === 0 ? (
          <div className="empty-state">
            <Bell size={28} color="var(--accent-gold)" />
            <p>No active notifications in this category. Real alerts appear automatically when thresholds or due dates trigger.</p>
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
            {filtered.map((n) => {
              const boxClass =
                n.severity === "critical"
                  ? "danger"
                  : n.severity === "warning"
                  ? "warning"
                  : n.severity === "success"
                  ? "success"
                  : "";
              return (
                <div
                  key={n.id}
                  className={`alert-box ${boxClass}`}
                  style={{
                    justifyContent: "space-between",
                    alignItems: "center",
                    opacity: n.is_read ? 0.68 : 1,
                  }}
                >
                  <div style={{ display: "flex", flexDirection: "column", gap: "3px" }}>
                    <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                      <strong>{n.title}</strong>
                      {!n.is_read ? <span className="badge badge-gold">Unread</span> : null}
                      <span style={{ fontSize: "11.5px", color: "var(--text-muted)" }}>
                        {formatDate(n.created_at, dateFormat)}
                      </span>
                    </div>
                    <span style={{ fontSize: "13px", color: "var(--text-secondary)" }}>{n.message}</span>
                  </div>
                  <div style={{ display: "flex", gap: "6px", flexShrink: 0 }}>
                    {!n.is_read ? (
                      <button type="button" className="btn btn-secondary btn-sm" onClick={() => markRead(n.id)}>
                        <Check size={14} /> Read
                      </button>
                    ) : null}
                    <button type="button" className="btn-icon" onClick={() => deleteNotification(n.id)} aria-label="Delete notification">
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {prefs ? (
        <div className="grid-2" style={{ marginTop: "18px" }}>
          <div className="card">
            <div className="card-header">
              <h3 className="card-title">Alert & Digest Preferences</h3>
              <SlidersHorizontal size={17} color="var(--accent-gold)" />
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
              {[
                { key: "budget_alerts_enabled", label: "Budget Threshold Alerts (75%, 90%, 100%)" },
                { key: "recurring_reminders_enabled", label: "Recurring Payment Due Reminders" },
                { key: "loan_reminders_enabled", label: "Loan EMI Due Alerts" },
                { key: "milestone_alerts_enabled", label: "Savings Goal Milestones" },
                { key: "email_alerts_enabled", label: "Email Alert Delivery" },
                { key: "weekly_digest_enabled", label: "Weekly Financial Summary Digest" },
              ].map((opt) => (
                <label key={opt.key} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: "13px" }}>
                  <span>{opt.label}</span>
                  <input
                    type="checkbox"
                    checked={Boolean(prefs[opt.key])}
                    disabled={savingPrefs}
                    onChange={(e) => handleSavePrefs({ ...prefs, [opt.key]: e.target.checked })}
                  />
                </label>
              ))}
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: "6px" }}>
                <span style={{ fontSize: "13px" }}>Weekly Digest Day</span>
                <select
                  className="form-control"
                  style={{ width: 150 }}
                  value={prefs.digest_day}
                  disabled={savingPrefs}
                  onChange={(e) => handleSavePrefs({ ...prefs, digest_day: e.target.value })}
                >
                  {["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"].map((d) => (
                    <option key={d} value={d}>{d}</option>
                  ))}
                </select>
              </div>
            </div>
          </div>

          <div className="card">
            <div className="card-header">
              <h3 className="card-title">Weekly Digest Preview</h3>
              <button type="button" className="btn btn-gold btn-sm" onClick={handlePreviewDigest}>
                <Mail size={14} /> Generate Digest
              </button>
            </div>
            {digest ? (
              <div style={{ display: "flex", flexDirection: "column", gap: "10px", fontSize: "13px" }}>
                <div><strong>Recipient:</strong> {digest.recipient}</div>
                <div><strong>Period:</strong> {digest.period}</div>
                <div style={{ display: "flex", justifyContent: "space-between", padding: "10px", borderRadius: "8px", background: "var(--bg-elevated)" }}>
                  <span>7d Income: <strong className="mono" style={{ color: "var(--accent-emerald-bright)" }}>{formatCurrency(digest.weekly_income, currency)}</strong></span>
                  <span>7d Expense: <strong className="mono" style={{ color: "var(--accent-coral)" }}>{formatCurrency(digest.weekly_expense, currency)}</strong></span>
                </div>
                <div>
                  Upcoming bills (next 7 days): <strong>{digest.upcoming_bills_count}</strong> · Unread alerts: <strong>{digest.unread_alerts_count}</strong>
                </div>
              </div>
            ) : (
              <div className="empty-state">Click "Generate Digest" to preview your real 7-day cashflow & upcoming bill summary.</div>
            )}
          </div>
        </div>
      ) : null}
    </div>
  );
}
