import React, { useCallback, useEffect, useState } from "react";
import { Bell, Check, CheckCheck, Mail, Trash2 } from "lucide-react";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatDate } from "../utils/format";
import Modal from "../components/Modal";

export default function NotificationsPage() {
  const { user, setUnreadCount } = useAuth();
  const { showToast } = useToast();
  const [items, setItems] = useState([]);
  const [filterType, setFilterType] = useState("all");
  const [loading, setLoading] = useState(true);
  const [digestPreview, setDigestPreview] = useState(null);
  const [sendingDigest, setSendingDigest] = useState(false);

  const dateFormat = user?.date_format || "YYYY-MM-DD";

  const loadNotifications = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiRequest("/notifications");
      setItems(res.notifications || []);
      setUnreadCount(res.unread_count || 0);
    } catch (err) {
      showToast(err.message || "Failed to load notifications.", "error");
    } finally {
      setLoading(false);
    }
  }, [setUnreadCount, showToast]);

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

  const handleSendDigest = async () => {
    setSendingDigest(true);
    try {
      const res = await apiRequest("/notifications/send-digest", { method: "POST", body: {} });
      setDigestPreview(res.digest);
      showToast(res.digest?.sent ? "Email digest sent via SMTP." : "Generated email digest preview.");
    } catch (err) {
      showToast(err.message || "Failed to generate digest.", "error");
    } finally {
      setSendingDigest(false);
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
        <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
          <button type="button" className="btn btn-gold" onClick={handleSendDigest} disabled={sendingDigest}>
            <Mail size={16} /> {sendingDigest ? "Preparing..." : "Email Digest"}
          </button>
          <button type="button" className="btn btn-secondary" onClick={markAllRead}>
            <CheckCheck size={16} /> Mark All Read
          </button>
        </div>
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
      <Modal open={Boolean(digestPreview)} onClose={() => setDigestPreview(null)} title="Email Digest Preview" maxWidth={560}>
        {digestPreview ? (
          <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
            <div style={{ fontSize: "13px" }}>
              <strong>To:</strong> {digestPreview.to} · <strong>Mode:</strong>{" "}
              <span className="badge badge-muted">{digestPreview.delivery_mode}</span>
            </div>
            <div style={{ fontSize: "13px" }}>
              <strong>Subject:</strong> {digestPreview.subject}
            </div>
            <pre
              style={{
                background: "var(--bg-elevated)",
                padding: "12px",
                borderRadius: "8px",
                whiteSpace: "pre-wrap",
                fontSize: "12.5px",
                color: "var(--text-secondary)",
                margin: 0,
              }}
            >
              {digestPreview.text_body}
            </pre>
          </div>
        ) : null}
      </Modal>
    </div>
  );
}
