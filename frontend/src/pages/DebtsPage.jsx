import React, { useCallback, useEffect, useState } from "react";
import { CreditCard, DollarSign, Edit2, Plus, Trash2 } from "lucide-react";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate, todayISO } from "../utils/format";
import StatCard from "../components/StatCard";
import Modal from "../components/Modal";

function previewEmi(principal, annualRate, tenure) {
  const P = Number(principal);
  const R = Number(annualRate);
  const N = Number(tenure);
  if (!P || P <= 0 || !N || N <= 0) return 0;
  if (!R || R <= 0) return P / N;
  const r = R / (12 * 100);
  const f = Math.pow(1 + r, N);
  return (P * r * f) / (f - 1);
}

export default function DebtsPage() {
  const { user, refreshUnreadCount } = useAuth();
  const { showToast } = useToast();
  const [loans, setLoans] = useState([]);
  const [summary, setSummary] = useState({});
  const [loading, setLoading] = useState(true);

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({
    name: "",
    lender: "",
    principal_amount: "",
    interest_rate: "",
    tenure_months: "24",
    emi_amount: "",
    remaining_balance: "",
    start_date: todayISO(),
    next_due_date: "",
    notes: "",
  });

  const [payLoan, setPayLoan] = useState(null);
  const [payForm, setPayForm] = useState({ amount: "", payment_date: todayISO(), record_expense: true, note: "" });
  const [submitting, setSubmitting] = useState(false);
  const [extraMonthly, setExtraMonthly] = useState("150");
  const [payoffPlan, setPayoffPlan] = useState(null);

  const currency = user?.currency || "USD";
  const dateFormat = user?.date_format || "YYYY-MM-DD";

  const loadDebts = useCallback(async () => {
    setLoading(true);
    try {
      const [res, planRes] = await Promise.all([
        apiRequest("/debts"),
        apiRequest(`/debts/payoff-plan?extra_monthly=${encodeURIComponent(extraMonthly || 0)}`).catch(() => null),
      ]);
      setLoans(res.loans || []);
      setSummary(res.summary || {});
      setPayoffPlan(planRes);
    } catch (err) {
      showToast(err.message || "Failed to load debt records.", "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadDebts();
  }, [loadDebts]);

  const openModal = (loan = null) => {
    setEditing(loan);
    if (loan) {
      setForm({
        name: loan.name,
        lender: loan.lender || "",
        principal_amount: String(loan.principal_amount),
        interest_rate: String(loan.interest_rate),
        tenure_months: String(loan.tenure_months),
        emi_amount: String(loan.emi_amount),
        remaining_balance: String(loan.remaining_balance),
        start_date: loan.start_date,
        next_due_date: loan.next_due_date || "",
        notes: loan.notes || "",
      });
    } else {
      setForm({
        name: "",
        lender: "",
        principal_amount: "",
        interest_rate: "8.5",
        tenure_months: "24",
        emi_amount: "",
        remaining_balance: "",
        start_date: todayISO(),
        next_due_date: "",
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
        principal_amount: Number(form.principal_amount),
        interest_rate: Number(form.interest_rate || 0),
        tenure_months: Number(form.tenure_months || 12),
        emi_amount: form.emi_amount ? Number(form.emi_amount) : undefined,
        remaining_balance: form.remaining_balance !== "" ? Number(form.remaining_balance) : undefined,
      };
      if (editing) {
        await apiRequest(`/debts/${editing.id}`, { method: "PUT", body });
        showToast("Loan record updated.");
      } else {
        await apiRequest("/debts", { method: "POST", body });
        showToast("Loan added.");
      }
      setModalOpen(false);
      loadDebts();
      refreshUnreadCount();
    } catch (err) {
      showToast(err.message || "Failed to save loan.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleRecordPayment = async (e) => {
    e.preventDefault();
    if (submitting || !payLoan) return;
    setSubmitting(true);
    try {
      await apiRequest(`/debts/${payLoan.id}/pay`, {
        method: "POST",
        body: {
          amount: Number(payForm.amount),
          payment_date: payForm.payment_date,
          record_expense: payForm.record_expense,
          note: payForm.note,
        },
      });
      showToast("EMI payment recorded with principal/interest split.");
      setPayLoan(null);
      loadDebts();
      refreshUnreadCount();
    } catch (err) {
      showToast(err.message || "Failed to record payment.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (loan) => {
    if (!window.confirm(`Delete loan "${loan.name}"?`)) return;
    try {
      await apiRequest(`/debts/${loan.id}`, { method: "DELETE" });
      showToast("Loan deleted.");
      loadDebts();
    } catch (err) {
      showToast(err.message || "Delete failed.", "error");
    }
  };

  const estimatedEmi = previewEmi(form.principal_amount, form.interest_rate, form.tenure_months);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Debt & EMI Manager</h1>
          <p className="page-subtitle">
            Track principal, interest amortization, EMI obligations, and repayment progress.
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={() => openModal()}>
          <Plus size={16} /> Add Loan / Debt
        </button>
      </div>

      <div className="grid-kpi">
        <StatCard title="Outstanding Debt" value={formatCurrency(summary.total_outstanding, currency)} subtitle={`Original Principal: ${formatCurrency(summary.total_principal, currency)}`} icon={CreditCard} tone="coral" />
        <StatCard title="Principal Repaid" value={formatCurrency(summary.total_repaid, currency)} subtitle={`${summary.overall_repayment_pct || 0}% repaid overall`} icon={DollarSign} tone="emerald" />
        <StatCard title="Monthly EMI Obligation" value={formatCurrency(summary.monthly_emi_obligation, currency)} subtitle={`${summary.active_loans || 0} active loan(s)`} icon={CreditCard} tone="gold" />
      </div>

      {loading ? (
        <div className="card">Loading loan ledger...</div>
      ) : loans.length === 0 ? (
        <div className="card empty-state">
          <p>No loans or debts recorded.</p>
          <button type="button" className="btn btn-primary btn-sm" onClick={() => openModal()}>
            Add Loan Record
          </button>
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
          {loans.map((loan) => (
            <div key={loan.id} className="card">
              <div className="card-header">
                <div>
                  <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                    <h3 className="card-title" style={{ fontSize: "17px" }}>{loan.name}</h3>
                    <span className={`badge ${loan.status === "paid_off" ? "badge-emerald" : "badge-gold"}`}>
                      {loan.status === "paid_off" ? "Paid Off" : `${loan.interest_rate}% APR`}
                    </span>
                  </div>
                  <div style={{ fontSize: "12.5px", color: "var(--text-muted)", marginTop: "2px" }}>
                    {loan.lender ? `${loan.lender} · ` : ""}EMI: <strong className="mono">{formatCurrency(loan.emi_amount, currency)}</strong> · Tenure: {loan.tenure_months} mo
                    {loan.next_due_date ? ` · Next Due: ${formatDate(loan.next_due_date, dateFormat)}` : ""}
                  </div>
                </div>
                <div style={{ display: "flex", gap: "8px" }}>
                  {loan.status !== "paid_off" ? (
                    <button
                      type="button"
                      className="btn btn-primary btn-sm"
                      onClick={() => {
                        setPayLoan(loan);
                        setPayForm({ amount: String(loan.emi_amount), payment_date: todayISO(), record_expense: true, note: "Monthly EMI" });
                      }}
                    >
                      Record Payment
                    </button>
                  ) : null}
                  <button type="button" className="btn-icon" onClick={() => openModal(loan)} aria-label="Edit loan">
                    <Edit2 size={14} />
                  </button>
                  <button type="button" className="btn-icon" onClick={() => handleDelete(loan)} aria-label="Delete loan">
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>

              <div style={{ display: "flex", justifyContent: "space-between", fontSize: "13px", marginBottom: "6px" }}>
                <span>Repaid: <strong className="mono">{formatCurrency(loan.repaid_principal, currency)}</strong> ({loan.repayment_pct}%)</span>
                <span>Remaining Balance: <strong className="mono" style={{ color: "var(--accent-coral)" }}>{formatCurrency(loan.remaining_balance, currency)}</strong></span>
              </div>
              <div className="progress-track" style={{ marginBottom: "14px" }}>
                <div className="progress-fill" style={{ width: `${Math.min(100, loan.repayment_pct)}%` }} />
              </div>

              {loan.payments?.length > 0 ? (
                <div className="table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Date</th>
                        <th>Note</th>
                        <th style={{ textAlign: "right" }}>Total Paid</th>
                        <th style={{ textAlign: "right" }}>Principal</th>
                        <th style={{ textAlign: "right" }}>Interest</th>
                        <th style={{ textAlign: "right" }}>Balance After</th>
                      </tr>
                    </thead>
                    <tbody>
                      {loan.payments.slice(0, 5).map((p) => (
                        <tr key={p.id}>
                          <td className="mono">{formatDate(p.payment_date, dateFormat)}</td>
                          <td>{p.note || "EMI Payment"}</td>
                          <td className="mono" style={{ textAlign: "right" }}>{formatCurrency(p.amount, currency)}</td>
                          <td className="mono" style={{ textAlign: "right", color: "var(--accent-emerald-bright)" }}>{formatCurrency(p.principal_component, currency)}</td>
                          <td className="mono" style={{ textAlign: "right", color: "var(--accent-gold)" }}>{formatCurrency(p.interest_component, currency)}</td>
                          <td className="mono" style={{ textAlign: "right" }}>{formatCurrency(p.remaining_after, currency)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <p style={{ fontSize: "12.5px", color: "var(--text-muted)" }}>No repayments logged yet.</p>
              )}
            </div>
          ))}
        </div>
      )}

      {payoffPlan && payoffPlan.active_loans_count > 0 ? (
        <div className="card" style={{ marginTop: "18px" }}>
          <div className="card-header" style={{ flexWrap: "wrap", gap: "10px" }}>
            <div>
              <h3 className="card-title">Debt Payoff Strategy (Avalanche vs Snowball)</h3>
              <p style={{ fontSize: "12px", color: "var(--text-muted)", margin: 0 }}>
                Simulate extra monthly payments to minimize total interest or clear small balances faster.
              </p>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
              <label className="form-label" style={{ margin: 0 }}>Extra/mo</label>
              <input
                type="number"
                min="0"
                step="25"
                className="form-control mono"
                style={{ width: 110 }}
                value={extraMonthly}
                onChange={(e) => setExtraMonthly(e.target.value)}
              />
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => apiRequest(`/debts/payoff-plan?extra_monthly=${encodeURIComponent(extraMonthly || 0)}`).then(setPayoffPlan)}
              >
                Recalculate
              </button>
            </div>
          </div>
          <div className="grid-2">
            <div className="card" style={{ padding: "14px", border: "1px solid rgba(16, 185, 129, 0.3)" }}>
              <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "6px" }}>
                <strong>Avalanche (Highest APR First)</strong>
                <span className="badge badge-emerald">Saves {formatCurrency(payoffPlan.avalanche_interest_savings, currency)}</span>
              </div>
              <div style={{ fontSize: "13px" }}>
                Debt-free in <strong className="mono">{payoffPlan.avalanche.months} mo</strong> · Total interest:{" "}
                <strong className="mono">{formatCurrency(payoffPlan.avalanche.total_interest, currency)}</strong>
              </div>
            </div>
            <div className="card" style={{ padding: "14px" }}>
              <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "6px" }}>
                <strong>Snowball (Smallest Balance First)</strong>
                <span className="badge badge-gold">Quick Wins</span>
              </div>
              <div style={{ fontSize: "13px" }}>
                Debt-free in <strong className="mono">{payoffPlan.snowball.months} mo</strong> · Total interest:{" "}
                <strong className="mono">{formatCurrency(payoffPlan.snowball.total_interest, currency)}</strong>
              </div>
            </div>
          </div>
        </div>
      ) : null}

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title={editing ? "Edit Loan" : "Add Loan / Debt"}>
        <form onSubmit={handleSave} className="form-grid">
          <div className="form-group">
            <label className="form-label">Loan Name</label>
            <input type="text" className="form-control" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="e.g., Home Mortgage" required />
          </div>
          <div className="form-group">
            <label className="form-label">Lender</label>
            <input type="text" className="form-control" value={form.lender} onChange={(e) => setForm({ ...form, lender: e.target.value })} placeholder="Bank / Institution" />
          </div>
          {!editing ? (
            <>
              <div className="form-group">
                <label className="form-label">Principal Amount</label>
                <input type="number" step="0.01" min="1" className="form-control mono" value={form.principal_amount} onChange={(e) => setForm({ ...form, principal_amount: e.target.value })} required />
              </div>
              <div className="form-group">
                <label className="form-label">Tenure (Months)</label>
                <input type="number" min="1" max="600" className="form-control mono" value={form.tenure_months} onChange={(e) => setForm({ ...form, tenure_months: e.target.value })} required />
              </div>
            </>
          ) : null}
          <div className="form-group">
            <label className="form-label">Annual Interest Rate (%)</label>
            <input type="number" step="0.01" min="0" max="100" className="form-control mono" value={form.interest_rate} onChange={(e) => setForm({ ...form, interest_rate: e.target.value })} required />
          </div>
          <div className="form-group">
            <label className="form-label">
              EMI Amount {!editing && estimatedEmi > 0 ? `(Auto: ${formatCurrency(estimatedEmi, currency)})` : ""}
            </label>
            <input type="number" step="0.01" min="0" className="form-control mono" value={form.emi_amount} onChange={(e) => setForm({ ...form, emi_amount: e.target.value })} placeholder="Leave blank to auto-calculate" />
          </div>
          <div className="form-group">
            <label className="form-label">Remaining Balance</label>
            <input type="number" step="0.01" min="0" className="form-control mono" value={form.remaining_balance} onChange={(e) => setForm({ ...form, remaining_balance: e.target.value })} placeholder="Defaults to principal" />
          </div>
          <div className="form-group">
            <label className="form-label">Next Due Date</label>
            <input type="date" className="form-control" value={form.next_due_date} onChange={(e) => setForm({ ...form, next_due_date: e.target.value })} />
          </div>
          <div className="form-group full" style={{ flexDirection: "row", justifyContent: "flex-end", gap: "10px" }}>
            <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>Cancel</button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>{submitting ? "Saving..." : "Save Loan"}</button>
          </div>
        </form>
      </Modal>

      <Modal open={Boolean(payLoan)} onClose={() => setPayLoan(null)} title={`Record Payment — ${payLoan?.name || ""}`}>
        <form onSubmit={handleRecordPayment} className="form-grid">
          <div className="form-group">
            <label className="form-label">Payment Amount</label>
            <input type="number" step="0.01" min="0.01" className="form-control mono" value={payForm.amount} onChange={(e) => setPayForm({ ...payForm, amount: e.target.value })} required />
          </div>
          <div className="form-group">
            <label className="form-label">Payment Date</label>
            <input type="date" className="form-control" value={payForm.payment_date} onChange={(e) => setPayForm({ ...payForm, payment_date: e.target.value })} required />
          </div>
          <div className="form-group full">
            <label className="form-label">Note</label>
            <input type="text" className="form-control" value={payForm.note} onChange={(e) => setPayForm({ ...payForm, note: e.target.value })} />
          </div>
          <div className="form-group full" style={{ flexDirection: "row", alignItems: "center", gap: "8px" }}>
            <input id="rec-exp-chk" type="checkbox" checked={payForm.record_expense} onChange={(e) => setPayForm({ ...payForm, record_expense: e.target.checked })} />
            <label htmlFor="rec-exp-chk" style={{ fontSize: "13px" }}>Also record this payment as a Debt & EMI expense transaction</label>
          </div>
          <div className="form-group full" style={{ flexDirection: "row", justifyContent: "flex-end", gap: "10px" }}>
            <button type="button" className="btn btn-secondary" onClick={() => setPayLoan(null)}>Cancel</button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>{submitting ? "Processing..." : "Confirm Payment"}</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
