import React, { useEffect, useState } from "react";
import { FileSpreadsheet, FileText, Filter, Play } from "lucide-react";
import { apiRequest, getStoredToken } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate } from "../utils/format";
import StatCard from "../components/StatCard";

export default function ReportBuilderPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [categories, setCategories] = useState([]);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);

  const [spec, setSpec] = useState({
    title: "Custom SpendWise Financial Report",
    type: "",
    category: "",
    payment_method: "",
    start_date: "",
    end_date: "",
    min_amount: "",
    max_amount: "",
  });

  const currency = user?.currency || "USD";
  const dateFormat = user?.date_format || "YYYY-MM-DD";

  useEffect(() => {
    apiRequest("/categories")
      .then((res) => setCategories(res.categories || []))
      .catch(() => {});
  }, []);

  const buildPayload = () => ({
    title: spec.title,
    type: spec.type,
    categories: spec.category ? [spec.category] : [],
    payment_methods: spec.payment_method ? [spec.payment_method] : [],
    start_date: spec.start_date,
    end_date: spec.end_date,
    min_amount: spec.min_amount,
    max_amount: spec.max_amount,
  });

  const handleRunReport = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await apiRequest("/analytics/custom-report", {
        method: "POST",
        body: buildPayload(),
      });
      setResult(res);
      showToast(`Report generated (${res.summary?.transaction_count || 0} matching entries).`);
    } catch (err) {
      showToast(err.message || "Failed to generate custom report.", "error");
    } finally {
      setLoading(false);
    }
  };

  const handleExport = async (fmt) => {
    try {
      const res = await fetch(`/api/analytics/custom-report/export/${fmt}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${getStoredToken()}`,
        },
        body: JSON.stringify(buildPayload()),
      });
      if (!res.ok) throw new Error(`Export failed (${res.status})`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `spendwise_custom_report.${fmt}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      showToast(`Custom ${fmt.toUpperCase()} report downloaded.`);
    } catch (err) {
      showToast(err.message || "Export failed.", "error");
    }
  };

  const uniqueCatNames = [...new Set(categories.map((c) => c.name))];

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Custom Report Builder</h1>
          <p className="page-subtitle">
            Build tailored financial reports with multi-criteria filters and export to CSV or PDF.
          </p>
        </div>
        {result ? (
          <div style={{ display: "flex", gap: "8px" }}>
            <button type="button" className="btn btn-secondary" onClick={() => handleExport("csv")}>
              <FileSpreadsheet size={15} /> Export CSV
            </button>
            <button type="button" className="btn btn-gold" onClick={() => handleExport("pdf")}>
              <FileText size={15} /> Export PDF
            </button>
          </div>
        ) : null}
      </div>

      <div className="card" style={{ marginBottom: "18px" }}>
        <div className="card-header">
          <h3 className="card-title">Report Criteria</h3>
          <Filter size={17} color="var(--accent-gold)" />
        </div>
        <form onSubmit={handleRunReport} className="form-grid">
          <div className="form-group full">
            <label className="form-label">Report Title (used in PDF header)</label>
            <input type="text" className="form-control" value={spec.title} onChange={(e) => setSpec({ ...spec, title: e.target.value })} />
          </div>
          <div className="form-group">
            <label className="form-label">Transaction Type</label>
            <select className="form-control" value={spec.type} onChange={(e) => setSpec({ ...spec, type: e.target.value })}>
              <option value="">All Types</option>
              <option value="income">Income Only</option>
              <option value="expense">Expense Only</option>
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Category</label>
            <select className="form-control" value={spec.category} onChange={(e) => setSpec({ ...spec, category: e.target.value })}>
              <option value="">All Categories</option>
              {uniqueCatNames.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Payment Method</label>
            <select className="form-control" value={spec.payment_method} onChange={(e) => setSpec({ ...spec, payment_method: e.target.value })}>
              <option value="">All Methods</option>
              {["Bank Transfer", "Debit Card", "Credit Card", "Cash", "Digital Wallet", "UPI", "Check"].map((m) => (
                <option key={m} value={m}>{m}</option>
              ))}
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Date Range</label>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "8px" }}>
              <input type="date" className="form-control" value={spec.start_date} onChange={(e) => setSpec({ ...spec, start_date: e.target.value })} />
              <input type="date" className="form-control" value={spec.end_date} onChange={(e) => setSpec({ ...spec, end_date: e.target.value })} />
            </div>
          </div>
          <div className="form-group">
            <label className="form-label">Min Amount</label>
            <input type="number" step="0.01" min="0" className="form-control mono" value={spec.min_amount} onChange={(e) => setSpec({ ...spec, min_amount: e.target.value })} placeholder="0.00" />
          </div>
          <div className="form-group">
            <label className="form-label">Max Amount</label>
            <input type="number" step="0.01" min="0" className="form-control mono" value={spec.max_amount} onChange={(e) => setSpec({ ...spec, max_amount: e.target.value })} placeholder="No cap" />
          </div>
          <div className="form-group full" style={{ flexDirection: "row", justifyContent: "flex-end" }}>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              <Play size={15} /> {loading ? "Generating..." : "Generate Report"}
            </button>
          </div>
        </form>
      </div>

      {result ? (
        <>
          <div className="grid-kpi">
            <StatCard title="Matching Entries" value={String(result.summary?.transaction_count || 0)} tone="gold" />
            <StatCard title="Filtered Income" value={formatCurrency(result.summary?.total_income, currency)} tone="emerald" />
            <StatCard title="Filtered Expenses" value={formatCurrency(result.summary?.total_expense, currency)} tone="coral" />
            <StatCard title="Net Balance" value={formatCurrency(result.summary?.net_savings, currency)} tone="gold" />
          </div>

          <div className="card">
            <div className="card-header">
              <h3 className="card-title">Report Ledger Preview</h3>
            </div>
            {result.transactions?.length ? (
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Type</th>
                      <th>Category</th>
                      <th>Method</th>
                      <th>Description</th>
                      <th style={{ textAlign: "right" }}>Amount</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.transactions.map((tx) => (
                      <tr key={tx.id}>
                        <td className="mono">{formatDate(tx.transaction_date, dateFormat)}</td>
                        <td><span className={`badge ${tx.type === "income" ? "badge-emerald" : "badge-coral"}`}>{tx.type}</span></td>
                        <td>{tx.category}</td>
                        <td>{tx.payment_method}</td>
                        <td>{tx.description || "—"}</td>
                        <td className="mono" style={{ textAlign: "right", fontWeight: 600 }}>
                          {formatCurrency(tx.amount, currency)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="empty-state">No transactions matched your custom report criteria.</div>
            )}
          </div>
        </>
      ) : null}
    </div>
  );
}
