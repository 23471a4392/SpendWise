import React, { useCallback, useEffect, useState } from "react";
import { ArrowRightLeft, Building2, CreditCard, Edit2, Plus, Trash2, Wallet } from "lucide-react";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate, todayISO } from "../utils/format";
import StatCard from "../components/StatCard";
import Modal from "../components/Modal";

const ACCOUNT_TYPES = ["Checking", "Savings", "Credit Card", "Cash Wallet", "Brokerage"];

export default function AccountsPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({
    name: "",
    account_type: "Checking",
    institution: "",
    last4: "",
    balance: "0",
    credit_limit: "0",
    currency: user?.currency || "USD",
  });

  const [transferModalOpen, setTransferModalOpen] = useState(false);
  const [transferForm, setTransferForm] = useState({
    from_account_id: "",
    to_account_id: "",
    amount: "",
    transfer_date: todayISO(),
    note: "",
  });
  const [submitting, setSubmitting] = useState(false);

  const currency = user?.currency || "USD";
  const dateFormat = user?.date_format || "YYYY-MM-DD";

  const loadAccounts = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiRequest("/accounts");
      setData(res);
    } catch (err) {
      showToast(err.message || "Failed to load accounts.", "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadAccounts();
  }, [loadAccounts]);

  const openModal = (acct = null) => {
    setEditing(acct);
    if (acct) {
      setForm({
        name: acct.name,
        account_type: acct.account_type,
        institution: acct.institution || "",
        last4: acct.last4 || "",
        balance: String(acct.balance),
        credit_limit: String(acct.credit_limit || 0),
        currency: acct.currency || currency,
      });
    } else {
      setForm({
        name: "",
        account_type: "Checking",
        institution: "",
        last4: "",
        balance: "0",
        credit_limit: "0",
        currency,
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
        balance: Number(form.balance || 0),
        credit_limit: Number(form.credit_limit || 0),
      };
      if (editing) {
        await apiRequest(`/accounts/${editing.id}`, { method: "PUT", body });
        showToast("Account updated.");
      } else {
        await apiRequest("/accounts", { method: "POST", body });
        showToast("Account added.");
      }
      setModalOpen(false);
      loadAccounts();
    } catch (err) {
      showToast(err.message || "Failed to save account.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleTransfer = async (e) => {
    e.preventDefault();
    if (submitting) return;
    setSubmitting(true);
    try {
      await apiRequest("/accounts/transfer", {
        method: "POST",
        body: {
          ...transferForm,
          from_account_id: Number(transferForm.from_account_id),
          to_account_id: Number(transferForm.to_account_id),
          amount: Number(transferForm.amount),
        },
      });
      showToast("Transfer completed.");
      setTransferModalOpen(false);
      loadAccounts();
    } catch (err) {
      showToast(err.message || "Transfer failed.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (acct) => {
    if (!window.confirm(`Delete account "${acct.name}"?`)) return;
    try {
      await apiRequest(`/accounts/${acct.id}`, { method: "DELETE" });
      showToast("Account deleted.");
      loadAccounts();
    } catch (err) {
      showToast(err.message || "Delete failed.", "error");
    }
  };

  const accounts = data?.accounts || [];
  const transfers = data?.transfers || [];
  const summary = data?.summary || {};

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Accounts & Wallets</h1>
          <p className="page-subtitle">
            Manage bank accounts, cash wallets, credit cards, and internal balance transfers.
          </p>
        </div>
        <div style={{ display: "flex", gap: "10px" }}>
          {accounts.length >= 2 ? (
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => {
                setTransferForm({
                  from_account_id: String(accounts[0].id),
                  to_account_id: String(accounts[1].id),
                  amount: "",
                  transfer_date: todayISO(),
                  note: "",
                });
                setTransferModalOpen(true);
              }}
            >
              <ArrowRightLeft size={15} /> Transfer Funds
            </button>
          ) : null}
          <button type="button" className="btn btn-primary" onClick={() => openModal()}>
            <Plus size={16} /> Add Account
          </button>
        </div>
      </div>

      <div className="grid-kpi">
        <StatCard title="Total Liquid Cash" value={formatCurrency(summary.total_liquid_cash, currency)} subtitle={`${summary.active_accounts || 0} active accounts`} icon={Wallet} tone="emerald" />
        <StatCard title="Credit Card Balance" value={formatCurrency(summary.total_credit_card_balance, currency)} icon={CreditCard} tone="coral" />
        <StatCard title="Total Accounts" value={String(summary.total_accounts || 0)} icon={Building2} tone="gold" />
      </div>

      <div className="grid-2" style={{ marginBottom: "18px" }}>
        {loading ? (
          <div className="card">Loading accounts...</div>
        ) : !accounts.length ? (
          <div className="card empty-state" style={{ gridColumn: "1 / -1" }}>
            <p>No bank accounts or wallets configured yet.</p>
            <button type="button" className="btn btn-primary btn-sm" onClick={() => openModal()}>Add First Account</button>
          </div>
        ) : (
          accounts.map((a) => (
            <div key={a.id} className="card">
              <div className="card-header">
                <div>
                  <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                    <h3 className="card-title">{a.name}</h3>
                    <span className="badge badge-gold">{a.account_type}</span>
                  </div>
                  <div style={{ fontSize: "12px", color: "var(--text-muted)" }}>
                    {a.institution || "Personal"}{a.last4 ? ` · •••• ${a.last4}` : ""}
                  </div>
                </div>
                <div style={{ display: "flex", gap: "6px" }}>
                  <button type="button" className="btn-icon" onClick={() => openModal(a)} aria-label="Edit account">
                    <Edit2 size={14} />
                  </button>
                  <button type="button" className="btn-icon" onClick={() => handleDelete(a)} aria-label="Delete account">
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
              <div className="mono" style={{ fontSize: "24px", fontWeight: 700, color: a.account_type === "Credit Card" ? "var(--accent-coral)" : "var(--accent-emerald-bright)" }}>
                {formatCurrency(a.balance, a.currency)}
              </div>
              {a.utilization_pct !== null ? (
                <div style={{ marginTop: "8px", fontSize: "12px", color: "var(--text-secondary)" }}>
                  Credit Limit: {formatCurrency(a.credit_limit, a.currency)} · Utilization: <strong>{a.utilization_pct}%</strong>
                </div>
              ) : null}
            </div>
          ))
        )}
      </div>

      {transfers.length > 0 ? (
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Recent Account Transfers</h3>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Note</th>
                  <th style={{ textAlign: "right" }}>Amount</th>
                </tr>
              </thead>
              <tbody>
                {transfers.map((t) => (
                  <tr key={t.id}>
                    <td className="mono">{formatDate(t.transfer_date, dateFormat)}</td>
                    <td>{t.note || `Transfer #${t.from_account_id} → #${t.to_account_id}`}</td>
                    <td className="mono" style={{ textAlign: "right", fontWeight: 600, color: "var(--accent-gold)" }}>
                      {formatCurrency(t.amount, currency)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : null}

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title={editing ? "Edit Account" : "Add Account"}>
        <form onSubmit={handleSave} className="form-grid">
          <div className="form-group">
            <label className="form-label">Account Name</label>
            <input type="text" className="form-control" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="e.g., Main Checking" required />
          </div>
          <div className="form-group">
            <label className="form-label">Account Type</label>
            <select className="form-control" value={form.account_type} onChange={(e) => setForm({ ...form, account_type: e.target.value })}>
              {ACCOUNT_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Institution</label>
            <input type="text" className="form-control" value={form.institution} onChange={(e) => setForm({ ...form, institution: e.target.value })} placeholder="Bank or Wallet provider" />
          </div>
          <div className="form-group">
            <label className="form-label">Last 4 Digits</label>
            <input type="text" maxLength={4} className="form-control mono" value={form.last4} onChange={(e) => setForm({ ...form, last4: e.target.value })} placeholder="1234" />
          </div>
          <div className="form-group">
            <label className="form-label">Current Balance</label>
            <input type="number" step="0.01" className="form-control mono" value={form.balance} onChange={(e) => setForm({ ...form, balance: e.target.value })} required />
          </div>
          <div className="form-group">
            <label className="form-label">Credit Limit (if Credit Card)</label>
            <input type="number" step="0.01" min="0" className="form-control mono" value={form.credit_limit} onChange={(e) => setForm({ ...form, credit_limit: e.target.value })} />
          </div>
          <div className="form-group full" style={{ flexDirection: "row", justifyContent: "flex-end", gap: "10px" }}>
            <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>Cancel</button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>{submitting ? "Saving..." : "Save Account"}</button>
          </div>
        </form>
      </Modal>

      <Modal open={transferModalOpen} onClose={() => setTransferModalOpen(false)} title="Transfer Between Accounts">
        <form onSubmit={handleTransfer} className="form-grid">
          <div className="form-group">
            <label className="form-label">From Account</label>
            <select className="form-control" value={transferForm.from_account_id} onChange={(e) => setTransferForm({ ...transferForm, from_account_id: e.target.value })}>
              {accounts.map((a) => <option key={a.id} value={a.id}>{a.name} ({formatCurrency(a.balance, a.currency)})</option>)}
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">To Account</label>
            <select className="form-control" value={transferForm.to_account_id} onChange={(e) => setTransferForm({ ...transferForm, to_account_id: e.target.value })}>
              {accounts.map((a) => <option key={a.id} value={a.id}>{a.name} ({formatCurrency(a.balance, a.currency)})</option>)}
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Amount</label>
            <input type="number" step="0.01" min="0.01" className="form-control mono" value={transferForm.amount} onChange={(e) => setTransferForm({ ...transferForm, amount: e.target.value })} required />
          </div>
          <div className="form-group">
            <label className="form-label">Date</label>
            <input type="date" className="form-control" value={transferForm.transfer_date} onChange={(e) => setTransferForm({ ...transferForm, transfer_date: e.target.value })} required />
          </div>
          <div className="form-group full">
            <label className="form-label">Note</label>
            <input type="text" className="form-control" value={transferForm.note} onChange={(e) => setTransferForm({ ...transferForm, note: e.target.value })} placeholder="Monthly savings transfer" />
          </div>
          <div className="form-group full" style={{ flexDirection: "row", justifyContent: "flex-end", gap: "10px" }}>
            <button type="button" className="btn btn-secondary" onClick={() => setTransferModalOpen(false)}>Cancel</button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>{submitting ? "Transferring..." : "Confirm Transfer"}</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
