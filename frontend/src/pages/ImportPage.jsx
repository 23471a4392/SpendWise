import React, { useState } from "react";
import { CheckCircle2, FileSpreadsheet, Upload } from "lucide-react";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate } from "../utils/format";

export default function ImportPage() {
  const { user, refreshUnreadCount } = useAuth();
  const { showToast } = useToast();

  const [file, setFile] = useState(null);
  const [paymentMethod, setPaymentMethod] = useState("Bank Transfer");
  const [preview, setPreview] = useState(null);
  const [skipDuplicates, setSkipDuplicates] = useState(true);
  const [loading, setLoading] = useState(false);
  const [committing, setCommitting] = useState(false);

  const currency = user?.currency || "USD";
  const dateFormat = user?.date_format || "YYYY-MM-DD";

  const handlePreview = async (e) => {
    e.preventDefault();
    if (!file || loading) return;
    setLoading(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("payment_method", paymentMethod);
      const res = await apiRequest("/imports/preview", { method: "POST", body: fd });
      setPreview(res);
      showToast(`Parsed ${res.total_parsed} transaction(s).`);
    } catch (err) {
      showToast(err.message || "Failed to parse CSV statement.", "error");
    } finally {
      setLoading(false);
    }
  };

  const handleCommit = async () => {
    if (!preview?.rows?.length || committing) return;
    setCommitting(true);
    try {
      const res = await apiRequest("/imports/commit", {
        method: "POST",
        body: { rows: preview.rows, skip_duplicates: skipDuplicates },
      });
      showToast(`Imported ${res.imported_count} transaction(s) (${res.skipped_duplicates} duplicate(s) skipped).`);
      setPreview(null);
      setFile(null);
      refreshUnreadCount();
    } catch (err) {
      showToast(err.message || "Import commit failed.", "error");
    } finally {
      setCommitting(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Bank Statement Importer</h1>
          <p className="page-subtitle">
            Upload CSV bank statements, auto-categorize entries, detect duplicates, and import in one click.
          </p>
        </div>
      </div>

      <div className="card" style={{ marginBottom: "18px" }}>
        <div className="card-header">
          <h3 className="card-title">Upload CSV Statement</h3>
          <FileSpreadsheet size={18} color="var(--accent-gold)" />
        </div>
        <form onSubmit={handlePreview} className="form-grid">
          <div className="form-group">
            <label className="form-label">Statement CSV File</label>
            <input
              type="file"
              accept=".csv"
              className="form-control"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              required
            />
          </div>
          <div className="form-group">
            <label className="form-label">Default Payment Method</label>
            <select className="form-control" value={paymentMethod} onChange={(e) => setPaymentMethod(e.target.value)}>
              {["Bank Transfer", "Debit Card", "Credit Card", "Cash", "Digital Wallet", "UPI"].map((m) => (
                <option key={m} value={m}>{m}</option>
              ))}
            </select>
          </div>
          <div className="form-group full" style={{ flexDirection: "row", justifyContent: "space-between", alignItems: "center" }}>
            <span style={{ fontSize: "12.5px", color: "var(--text-muted)" }}>
              Supports columns: <code>Date</code>, <code>Description/Memo</code>, <code>Amount</code> (or <code>Debit</code>/<code>Credit</code>), <code>Category</code>.
            </span>
            <button type="submit" className="btn btn-primary" disabled={!file || loading}>
              <Upload size={15} /> {loading ? "Parsing..." : "Preview Statement"}
            </button>
          </div>
        </form>
      </div>

      {preview ? (
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Import Preview</h3>
              <div style={{ fontSize: "12.5px", color: "var(--text-secondary)", marginTop: "3px" }}>
                Parsed: <strong>{preview.total_parsed}</strong> · Duplicates detected: <strong>{preview.duplicate_count}</strong> · Skipped invalid lines: <strong>{preview.skipped_count}</strong>
              </div>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
              <label style={{ display: "flex", alignItems: "center", gap: "6px", fontSize: "13px" }}>
                <input type="checkbox" checked={skipDuplicates} onChange={(e) => setSkipDuplicates(e.target.checked)} />
                Skip duplicates
              </label>
              <button type="button" className="btn btn-gold" disabled={committing} onClick={handleCommit}>
                <CheckCircle2 size={15} /> {committing ? "Importing..." : "Confirm Import"}
              </button>
            </div>
          </div>

          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Type</th>
                  <th>Inferred Category</th>
                  <th>Description</th>
                  <th>Status</th>
                  <th style={{ textAlign: "right" }}>Amount</th>
                </tr>
              </thead>
              <tbody>
                {preview.rows.map((r) => (
                  <tr key={r.line} style={{ opacity: skipDuplicates && r.is_duplicate ? 0.55 : 1 }}>
                    <td className="mono">{formatDate(r.transaction_date, dateFormat)}</td>
                    <td><span className={`badge ${r.type === "income" ? "badge-emerald" : "badge-coral"}`}>{r.type}</span></td>
                    <td>{r.category}</td>
                    <td>{r.description || "—"}</td>
                    <td>
                      <span className={`badge ${r.is_duplicate ? "badge-amber" : "badge-emerald"}`}>
                        {r.is_duplicate ? "Duplicate" : "New"}
                      </span>
                    </td>
                    <td className="mono" style={{ textAlign: "right", fontWeight: 600 }}>
                      {formatCurrency(r.amount, currency)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : null}
    </div>
  );
}
