import React, { useCallback, useEffect, useState } from "react";
import { Activity, Plus, Search, ShieldCheck, Trash2, Users } from "lucide-react";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate } from "../utils/format";
import StatCard from "../components/StatCard";

export default function AdminPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [overview, setOverview] = useState(null);
  const [users, setUsers] = useState([]);
  const [categories, setCategories] = useState([]);
  const [settings, setSettings] = useState({});
  const [userSearch, setUserSearch] = useState("");
  const [loading, setLoading] = useState(true);

  const [newCat, setNewCat] = useState({ name: "", type: "expense", subcategories: "" });
  const [savingSettings, setSavingSettings] = useState(false);

  const dateFormat = user?.date_format || "YYYY-MM-DD";

  const loadAdmin = useCallback(async () => {
    setLoading(true);
    try {
      const [ovRes, uRes, cRes, sRes] = await Promise.all([
        apiRequest("/admin/overview"),
        apiRequest(`/admin/users${userSearch ? `?search=${encodeURIComponent(userSearch)}` : ""}`),
        apiRequest("/admin/categories"),
        apiRequest("/admin/settings"),
      ]);
      setOverview(ovRes);
      setUsers(uRes.users || []);
      setCategories(cRes.categories || []);
      const sMap = {};
      (sRes.settings || []).forEach((s) => {
        sMap[s.key] = s.value;
      });
      setSettings(sMap);
    } catch (err) {
      showToast(err.message || "Failed to load admin dashboard.", "error");
    } finally {
      setLoading(false);
    }
  }, [userSearch, showToast]);

  useEffect(() => {
    loadAdmin();
  }, [loadAdmin]);

  const handleUserPatch = async (targetUser, patch) => {
    try {
      await apiRequest(`/admin/users/${targetUser.id}`, {
        method: "PATCH",
        body: patch,
      });
      showToast(`Updated ${targetUser.full_name}.`);
      loadAdmin();
    } catch (err) {
      showToast(err.message || "Update failed.", "error");
    }
  };

  const handleAddSystemCategory = async (e) => {
    e.preventDefault();
    try {
      await apiRequest("/admin/categories", {
        method: "POST",
        body: newCat,
      });
      setNewCat({ name: "", type: "expense", subcategories: "" });
      showToast("System category added.");
      loadAdmin();
    } catch (err) {
      showToast(err.message || "Failed to add category.", "error");
    }
  };

  const handleDeleteCategory = async (catId) => {
    if (!window.confirm("Delete this global system category?")) return;
    try {
      await apiRequest(`/admin/categories/${catId}`, { method: "DELETE" });
      showToast("System category deleted.");
      loadAdmin();
    } catch (err) {
      showToast(err.message || "Delete failed.", "error");
    }
  };

  const handleSaveSettings = async (e) => {
    e.preventDefault();
    setSavingSettings(true);
    try {
      await apiRequest("/admin/settings", {
        method: "PUT",
        body: { settings },
      });
      showToast("Platform settings updated.");
    } catch (err) {
      showToast(err.message || "Failed to save settings.", "error");
    } finally {
      setSavingSettings(false);
    }
  };

  if (loading && !overview) return <div className="card">Loading Admin Control Plane...</div>;

  const stats = overview?.platform_stats || {};

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Admin Control Panel</h1>
          <p className="page-subtitle">
            Platform analytics, user management, global categories, and application settings.
          </p>
        </div>
        <span className="badge badge-gold">
          <ShieldCheck size={14} /> Backend RBAC Enforced
        </span>
      </div>

      <div className="grid-kpi">
        <StatCard title="Total Users" value={String(stats.total_users || 0)} subtitle={`${stats.active_users || 0} active · ${stats.suspended_users || 0} suspended`} icon={Users} tone="emerald" />
        <StatCard title="Platform Transactions" value={String(stats.total_transactions || 0)} subtitle={`${stats.total_budgets || 0} budgets · ${stats.total_goals || 0} goals`} icon={Activity} tone="gold" />
        <StatCard title="Platform Income Volume" value={formatCurrency(stats.total_income_volume, "USD")} icon={Activity} tone="emerald" />
        <StatCard title="Platform Expense Volume" value={formatCurrency(stats.total_expense_volume, "USD")} icon={Activity} tone="coral" />
      </div>

      <div className="card" style={{ marginBottom: "18px" }}>
        <div className="card-header">
          <h3 className="card-title">User Management & Activity Statistics</h3>
          <div style={{ position: "relative", width: 240 }}>
            <Search size={14} style={{ position: "absolute", left: 10, top: "50%", transform: "translateY(-50%)", color: "var(--text-muted)" }} />
            <input
              type="text"
              className="form-control"
              style={{ paddingLeft: "32px" }}
              placeholder="Search name or email..."
              value={userSearch}
              onChange={(e) => setUserSearch(e.target.value)}
            />
          </div>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>User</th>
                <th>Role</th>
                <th>Status</th>
                <th style={{ textAlign: "right" }}>Tx Count</th>
                <th style={{ textAlign: "right" }}>Tx Volume</th>
                <th>Last Login</th>
                <th style={{ textAlign: "right" }}>Controls</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id}>
                  <td>
                    <div style={{ fontWeight: 600 }}>{u.full_name}</div>
                    <div style={{ fontSize: "12px", color: "var(--text-muted)" }}>{u.email}</div>
                  </td>
                  <td>
                    <span className={`badge ${u.role === "admin" ? "badge-gold" : "badge-muted"}`}>{u.role}</span>
                  </td>
                  <td>
                    <span className={`badge ${u.status === "active" ? "badge-emerald" : "badge-crimson"}`}>{u.status}</span>
                  </td>
                  <td className="mono" style={{ textAlign: "right" }}>{u.transaction_count}</td>
                  <td className="mono" style={{ textAlign: "right" }}>{formatCurrency(u.transaction_volume, u.currency)}</td>
                  <td className="mono">{u.last_login_at ? formatDate(u.last_login_at, dateFormat) : "Never"}</td>
                  <td style={{ textAlign: "right" }}>
                    <div style={{ display: "inline-flex", gap: "6px" }}>
                      {u.id !== user.id ? (
                        <>
                          <button
                            type="button"
                            className={`btn btn-sm ${u.status === "active" ? "btn-danger" : "btn-primary"}`}
                            onClick={() => handleUserPatch(u, { status: u.status === "active" ? "suspended" : "active" })}
                          >
                            {u.status === "active" ? "Suspend" : "Activate"}
                          </button>
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            onClick={() => handleUserPatch(u, { role: u.role === "admin" ? "user" : "admin" })}
                          >
                            {u.role === "admin" ? "Make User" : "Make Admin"}
                          </button>
                        </>
                      ) : (
                        <span className="badge badge-emerald">You</span>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="grid-2" style={{ marginBottom: "18px" }}>
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Global System Categories</h3>
          </div>
          <form onSubmit={handleAddSystemCategory} className="form-grid" style={{ marginBottom: "14px" }}>
            <div className="form-group">
              <label className="form-label">Name</label>
              <input type="text" className="form-control" value={newCat.name} onChange={(e) => setNewCat({ ...newCat, name: e.target.value })} required />
            </div>
            <div className="form-group">
              <label className="form-label">Type</label>
              <select className="form-control" value={newCat.type} onChange={(e) => setNewCat({ ...newCat, type: e.target.value })}>
                <option value="expense">Expense</option>
                <option value="income">Income</option>
              </select>
            </div>
            <div className="form-group full">
              <label className="form-label">Subcategories (comma-separated)</label>
              <div style={{ display: "flex", gap: "8px" }}>
                <input type="text" className="form-control" value={newCat.subcategories} onChange={(e) => setNewCat({ ...newCat, subcategories: e.target.value })} placeholder="Sub1, Sub2" />
                <button type="submit" className="btn btn-primary">
                  <Plus size={15} /> Add
                </button>
              </div>
            </div>
          </form>

          <div style={{ maxHeight: 260, overflowY: "auto", display: "flex", flexDirection: "column", gap: "8px" }}>
            {categories.map((c) => (
              <div key={c.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "9px 12px", borderRadius: "8px", background: "var(--bg-elevated)" }}>
                <div>
                  <strong>{c.name}</strong> <span className={`badge ${c.type === "income" ? "badge-emerald" : "badge-gold"}`}>{c.type}</span>
                  <div style={{ fontSize: "11.5px", color: "var(--text-muted)" }}>{(c.subcategories || []).join(", ") || "No subcategories"}</div>
                </div>
                <button type="button" className="btn-icon" onClick={() => handleDeleteCategory(c.id)}>
                  <Trash2 size={14} />
                </button>
              </div>
            ))}
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Application Settings</h3>
          </div>
          <form onSubmit={handleSaveSettings} className="form-grid">
            <div className="form-group">
              <label className="form-label">Allow New Registrations</label>
              <select
                className="form-control"
                value={settings.registration_enabled || "true"}
                onChange={(e) => setSettings({ ...settings, registration_enabled: e.target.value })}
              >
                <option value="true">Enabled</option>
                <option value="false">Disabled</option>
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">Default New User Currency</label>
              <select
                className="form-control"
                value={settings.default_currency || "USD"}
                onChange={(e) => setSettings({ ...settings, default_currency: e.target.value })}
              >
                {["USD", "EUR", "GBP", "INR", "CAD", "AUD", "JPY"].map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div className="form-group full">
              <label className="form-label">Platform-Wide Notice Banner</label>
              <input
                type="text"
                className="form-control"
                value={settings.platform_notice || ""}
                onChange={(e) => setSettings({ ...settings, platform_notice: e.target.value })}
                placeholder="Leave blank to hide banner"
              />
            </div>
            <div className="form-group full" style={{ flexDirection: "row", justifyContent: "flex-end" }}>
              <button type="submit" className="btn btn-gold" disabled={savingSettings}>
                {savingSettings ? "Saving..." : "Save Application Settings"}
              </button>
            </div>
          </form>

          <h4 style={{ fontSize: "13px", color: "var(--text-secondary)", marginTop: "18px", marginBottom: "8px" }}>
            Top Platform Categories & Recent Activity
          </h4>
          <div style={{ display: "flex", gap: "6px", flexWrap: "wrap", marginBottom: "10px" }}>
            {(overview?.top_categories || []).map((tc) => (
              <span key={tc.category} className="badge badge-muted">
                {tc.category}: {tc.count} tx
              </span>
            ))}
          </div>
          <div style={{ maxHeight: 140, overflowY: "auto", fontSize: "12px", color: "var(--text-muted)" }}>
            {(overview?.recent_activity || []).slice(0, 8).map((log) => (
              <div key={log.id} style={{ padding: "4px 0", borderBottom: "1px solid var(--border-muted)" }}>
                <strong style={{ color: "var(--text-secondary)" }}>{log.action}</strong> — {log.details}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
