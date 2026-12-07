import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Download, KeyRound, ShieldAlert, Trash2, Upload, UserCheck } from "lucide-react";
import { apiDownload, apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

export default function SettingsPage() {
  const { user, sessions, updateUser, fetchMe, logout } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [profile, setProfile] = useState({
    full_name: user?.full_name || "",
    email: user?.email || "",
    phone: user?.phone || "",
    bio: user?.bio || "",
    currency: user?.currency || "USD",
    date_format: user?.date_format || "YYYY-MM-DD",
    theme_preference: user?.theme_preference || "charcoal-emerald",
  });
  const [savingProfile, setSavingProfile] = useState(false);

  const [pwForm, setPwForm] = useState({ current_password: "", new_password: "", confirm_password: "" });
  const [savingPw, setSavingPw] = useState(false);

  const [restoreFile, setRestoreFile] = useState(null);
  const [restoring, setRestoring] = useState(false);

  const [deletePassword, setDeletePassword] = useState("");
  const [deletingAccount, setDeletingAccount] = useState(false);

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    if (savingProfile) return;
    setSavingProfile(true);
    try {
      const res = await apiRequest("/settings/profile", { method: "PUT", body: profile });
      updateUser(res.user);
      showToast("Profile and preferences updated.");
    } catch (err) {
      showToast(err.message || "Failed to update profile.", "error");
    } finally {
      setSavingProfile(false);
    }
  };

  const handleChangePassword = async (e) => {
    e.preventDefault();
    if (savingPw) return;
    if (pwForm.new_password !== pwForm.confirm_password) {
      showToast("New passwords do not match.", "error");
      return;
    }
    setSavingPw(true);
    try {
      await apiRequest("/settings/password", {
        method: "POST",
        body: {
          current_password: pwForm.current_password,
          new_password: pwForm.new_password,
        },
      });
      setPwForm({ current_password: "", new_password: "", confirm_password: "" });
      showToast("Password changed successfully.");
      fetchMe();
    } catch (err) {
      showToast(err.message || "Failed to change password.", "error");
    } finally {
      setSavingPw(false);
    }
  };

  const handleRevokeSession = async (sessionId) => {
    try {
      await apiRequest(`/auth/sessions/${sessionId}`, { method: "DELETE" });
      showToast("Session revoked.");
      fetchMe();
    } catch (err) {
      showToast(err.message || "Could not revoke session.", "error");
    }
  };

  const handleExportCsv = async () => {
    try {
      await apiDownload("/analytics/export/csv", "spendwise_all_transactions.csv");
      showToast("CSV data export downloaded.");
    } catch (err) {
      showToast(err.message || "Export failed.", "error");
    }
  };

  const handleDownloadBackup = async () => {
    try {
      await apiDownload("/settings/backup", "spendwise_backup.json");
      showToast("Full JSON backup downloaded.");
    } catch (err) {
      showToast(err.message || "Backup download failed.", "error");
    }
  };

  const handleRestoreBackup = async (e) => {
    e.preventDefault();
    if (!restoreFile || restoring) return;
    if (!window.confirm("Restoring a backup replaces your current transactions, budgets, goals, recurring bills, and loans with the backup contents. Continue?")) {
      return;
    }
    setRestoring(true);
    try {
      const fd = new FormData();
      fd.append("backup", restoreFile);
      const res = await apiRequest("/settings/restore", { method: "POST", body: fd });
      showToast(`Backup restored (${res.restored_counts?.transactions || 0} transactions).`);
      setRestoreFile(null);
    } catch (err) {
      showToast(err.message || "Restore failed.", "error");
    } finally {
      setRestoring(false);
    }
  };

  const handleDeleteAccount = async (e) => {
    e.preventDefault();
    if (!deletePassword || deletingAccount) return;
    if (!window.confirm("Are you sure? This will permanently delete your account and all financial data.")) {
      return;
    }
    setDeletingAccount(true);
    try {
      await apiRequest("/settings/account", {
        method: "DELETE",
        body: { password: deletePassword },
      });
      await logout();
      showToast("Account deleted.");
      navigate("/login");
    } catch (err) {
      showToast(err.message || "Account deletion failed.", "error");
    } finally {
      setDeletingAccount(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Settings & Data Control</h1>
          <p className="page-subtitle">
            Customize currency, date formatting, palette theme, security, and full data backup/restore.
          </p>
        </div>
      </div>

      <div className="grid-2" style={{ marginBottom: "18px" }}>
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Profile & Regional Preferences</h3>
            <UserCheck size={17} color="var(--accent-emerald)" />
          </div>
          <form onSubmit={handleSaveProfile} className="form-grid">
            <div className="form-group">
              <label className="form-label">Full Name</label>
              <input type="text" className="form-control" value={profile.full_name} onChange={(e) => setProfile({ ...profile, full_name: e.target.value })} required />
            </div>
            <div className="form-group">
              <label className="form-label">Email Address</label>
              <input type="email" className="form-control" value={profile.email} onChange={(e) => setProfile({ ...profile, email: e.target.value })} required />
            </div>
            <div className="form-group">
              <label className="form-label">Phone</label>
              <input type="text" className="form-control" value={profile.phone} onChange={(e) => setProfile({ ...profile, phone: e.target.value })} placeholder="Optional" />
            </div>
            <div className="form-group">
              <label className="form-label">Currency</label>
              <select className="form-control" value={profile.currency} onChange={(e) => setProfile({ ...profile, currency: e.target.value })}>
                {["USD", "EUR", "GBP", "INR", "CAD", "AUD", "JPY"].map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">Date Format</label>
              <select className="form-control" value={profile.date_format} onChange={(e) => setProfile({ ...profile, date_format: e.target.value })}>
                <option value="YYYY-MM-DD">YYYY-MM-DD (2026-11-26)</option>
                <option value="MM/DD/YYYY">MM/DD/YYYY (11/26/2026)</option>
                <option value="DD/MM/YYYY">DD/MM/YYYY (26/11/2026)</option>
                <option value="DD MMM YYYY">DD MMM YYYY (26 Nov 2026)</option>
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">Theme Preference</label>
              <select className="form-control" value={profile.theme_preference} onChange={(e) => setProfile({ ...profile, theme_preference: e.target.value })}>
                <option value="charcoal-emerald">Charcoal & Emerald (Default)</option>
                <option value="forest-gold">Dark Forest & Muted Gold</option>
                <option value="obsidian-cream">Obsidian & Warm Cream</option>
              </select>
            </div>
            <div className="form-group full">
              <label className="form-label">Bio / Financial Focus</label>
              <input type="text" className="form-control" value={profile.bio} onChange={(e) => setProfile({ ...profile, bio: e.target.value })} placeholder="Optional notes about your financial goals" />
            </div>
            <div className="form-group full" style={{ flexDirection: "row", justifyContent: "flex-end" }}>
              <button type="submit" className="btn btn-primary" disabled={savingProfile}>
                {savingProfile ? "Saving..." : "Save Profile & Preferences"}
              </button>
            </div>
          </form>
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Security & Password</h3>
            <KeyRound size={17} color="var(--accent-gold)" />
          </div>
          <form onSubmit={handleChangePassword} className="form-grid" style={{ marginBottom: "22px" }}>
            <div className="form-group full">
              <label className="form-label">Current Password</label>
              <input type="password" className="form-control" value={pwForm.current_password} onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })} required />
            </div>
            <div className="form-group">
              <label className="form-label">New Password</label>
              <input type="password" className="form-control" value={pwForm.new_password} onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })} required />
            </div>
            <div className="form-group">
              <label className="form-label">Confirm New Password</label>
              <input type="password" className="form-control" value={pwForm.confirm_password} onChange={(e) => setPwForm({ ...pwForm, confirm_password: e.target.value })} required />
            </div>
            <div className="form-group full" style={{ flexDirection: "row", justifyContent: "flex-end" }}>
              <button type="submit" className="btn btn-gold" disabled={savingPw}>
                {savingPw ? "Updating..." : "Update Password"}
              </button>
            </div>
          </form>

          <h4 style={{ fontSize: "13.5px", marginBottom: "10px", color: "var(--text-secondary)" }}>
            Active Sessions ({sessions.length})
          </h4>
          <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
            {sessions.map((s) => (
              <div
                key={s.id}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  padding: "9px 12px",
                  borderRadius: "8px",
                  background: "var(--bg-elevated)",
                  fontSize: "12px",
                }}
              >
                <div style={{ minWidth: 0 }}>
                  <div style={{ fontWeight: 600 }}>
                    {s.is_current ? "Current Session" : "Active Session"} · {s.ip_address || "local"}
                  </div>
                  <div style={{ color: "var(--text-muted)", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis", maxWidth: 260 }}>
                    {s.user_agent || "Browser client"}
                  </div>
                </div>
                {!s.is_current ? (
                  <button type="button" className="btn btn-danger btn-sm" onClick={() => handleRevokeSession(s.id)}>
                    Revoke
                  </button>
                ) : (
                  <span className="badge badge-emerald">Current</span>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Data Export, Backup & Restore</h3>
          </div>
          <p style={{ fontSize: "13px", color: "var(--text-secondary)", marginBottom: "14px" }}>
            Export your transactions as CSV or download a complete JSON backup of your budgets, goals, recurring bills, loans, and ledger.
          </p>
          <div style={{ display: "flex", gap: "10px", flexWrap: "wrap", marginBottom: "18px" }}>
            <button type="button" className="btn btn-secondary" onClick={handleExportCsv}>
              <Download size={15} /> Export Transactions CSV
            </button>
            <button type="button" className="btn btn-gold" onClick={handleDownloadBackup}>
              <Download size={15} /> Download Full JSON Backup
            </button>
          </div>

          <form onSubmit={handleRestoreBackup} style={{ display: "flex", gap: "10px", alignItems: "center", flexWrap: "wrap" }}>
            <input
              type="file"
              accept=".json"
              className="form-control"
              style={{ flex: 1, minWidth: 220 }}
              onChange={(e) => setRestoreFile(e.target.files?.[0] || null)}
            />
            <button type="submit" className="btn btn-primary" disabled={!restoreFile || restoring}>
              <Upload size={15} /> {restoring ? "Restoring..." : "Restore Backup"}
            </button>
          </form>
        </div>

        <div className="card" style={{ borderColor: "rgba(217, 93, 84, 0.35)" }}>
          <div className="card-header">
            <h3 className="card-title" style={{ color: "var(--accent-crimson)" }}>Danger Zone: Delete Account</h3>
            <ShieldAlert size={17} color="var(--accent-crimson)" />
          </div>
          <p style={{ fontSize: "13px", color: "var(--text-secondary)", marginBottom: "14px" }}>
            Permanently remove your SpendWise account and erase all associated financial records. This action cannot be undone.
          </p>
          <form onSubmit={handleDeleteAccount} style={{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
            <input
              type="password"
              className="form-control"
              style={{ flex: 1, minWidth: 200 }}
              value={deletePassword}
              onChange={(e) => setDeletePassword(e.target.value)}
              placeholder="Confirm current password"
              required
            />
            <button type="submit" className="btn btn-danger" disabled={deletingAccount}>
              <Trash2 size={15} /> {deletingAccount ? "Deleting..." : "Delete Account"}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
