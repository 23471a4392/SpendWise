import React, { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Edit2, FileText, Plus, ScanText, Search, Trash2 } from "lucide-react";
import { apiOpenBlob, apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate } from "../utils/format";
import TransactionModal from "../components/TransactionModal";
import Modal from "../components/Modal";

export default function TransactionsPage() {
  const { user, refreshUnreadCount } = useAuth();
  const { showToast } = useToast();
  const [searchParams, setSearchParams] = useSearchParams();

  const [items, setItems] = useState([]);
  const [categories, setCategories] = useState([]);
  const [summary, setSummary] = useState({ filtered_income: 0, filtered_expense: 0, filtered_net: 0 });
  const [total, setTotal] = useState(0);
  const [pages, setPages] = useState(1);
  const [loading, setLoading] = useState(true);

  const [filters, setFilters] = useState({
    search: "",
    type: "",
    category: "",
    start_date: "",
    end_date: "",
    sort_by: "date",
    sort_dir: "desc",
    page: 1,
  });

  const [modalOpen, setModalOpen] = useState(searchParams.get("new") === "1");
  const [editingTx, setEditingTx] = useState(null);
  const [receiptPreview, setReceiptPreview] = useState(null);
  const [scanOpen, setScanOpen] = useState(false);
  const [scanText, setScanText] = useState("");
  const [scanning, setScanning] = useState(false);

  const currency = user?.currency || "USD";
  const dateFormat = user?.date_format || "YYYY-MM-DD";

  useEffect(() => {
    if (searchParams.get("new") === "1") {
      setModalOpen(true);
      setSearchParams({}, { replace: true });
    }
  }, [searchParams, setSearchParams]);

  const loadTransactions = useCallback(async () => {
    setLoading(true);
    try {
      const qs = new URLSearchParams();
      Object.entries(filters).forEach(([k, v]) => {
        if (v !== "" && v !== null) qs.set(k, String(v));
      });
      qs.set("per_page", "12");
      const [txRes, catRes] = await Promise.all([
        apiRequest(`/transactions?${qs.toString()}`),
        apiRequest("/categories"),
      ]);
      setItems(txRes.items || []);
      setTotal(txRes.total || 0);
      setPages(txRes.pages || 1);
      setSummary(txRes.summary || { filtered_income: 0, filtered_expense: 0, filtered_net: 0 });
      setCategories(catRes.categories || []);
    } catch (err) {
      showToast(err.message || "Failed to load transactions.", "error");
    } finally {
      setLoading(false);
    }
  }, [filters, showToast]);

  useEffect(() => {
    loadTransactions();
  }, [loadTransactions]);

  const handleDelete = async (tx) => {
    if (!window.confirm(`Delete ${tx.type} "${tx.description || tx.category}"?`)) return;
    try {
      await apiRequest(`/transactions/${tx.id}`, { method: "DELETE" });
      showToast("Transaction deleted.");
      loadTransactions();
      refreshUnreadCount();
    } catch (err) {
      showToast(err.message || "Delete failed.", "error");
    }
  };

  const handleViewReceipt = async (tx) => {
    try {
      const blobUrl = await apiOpenBlob(`/transactions/${tx.id}/receipt`);
      const isPdf = (tx.receipt_original_name || "").toLowerCase().endsWith(".pdf");
      setReceiptPreview({ url: blobUrl, name: tx.receipt_original_name || "Receipt", isPdf });
    } catch (err) {
      showToast(err.message || "Could not load receipt.", "error");
    }
  };

  const closeReceipt = () => {
    if (receiptPreview?.url) URL.revokeObjectURL(receiptPreview.url);
    setReceiptPreview(null);
  };

  const handleScanReceipt = async (e) => {
    e.preventDefault();
    if (!scanText.trim()) {
      showToast("Paste receipt text first.", "error");
      return;
    }
    setScanning(true);
    try {
      const res = await apiRequest("/transactions/parse-receipt", {
        method: "POST",
        body: { text: scanText },
      });
      const p = res.parsed || {};
      setScanOpen(false);
      setScanText("");
      setEditingTx({
        type: "expense",
        category: p.suggested_category || "Other",
        amount: p.amount ?? "",
        transaction_date: p.transaction_date || "",
        description: p.description || "",
        payment_method: "Card",
      });
      setModalOpen(true);
      showToast(`Extracted receipt (${p.confidence || "medium"} confidence). Review & save.`);
    } catch (err) {
      showToast(err.message || "Could not parse receipt text.", "error");
    } finally {
      setScanning(false);
    }
  };

  const uniqueCatNames = [...new Set(categories.map((c) => c.name))];

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Transactions Ledger</h1>
          <p className="page-subtitle">
            Search, filter, attach receipts, and manage all income & expense entries.
          </p>
        </div>
        <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => setScanOpen(true)}
          >
            <ScanText size={16} /> Scan Receipt Text
          </button>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => {
              setEditingTx(null);
              setModalOpen(true);
            }}
          >
            <Plus size={16} /> Add Transaction
          </button>
        </div>
      </div>

      <div className="grid-3" style={{ marginBottom: "18px" }}>
        <div className="card" style={{ padding: "14px 18px" }}>
          <div style={{ fontSize: "12px", color: "var(--text-muted)" }}>Filtered Income</div>
          <div className="mono" style={{ fontSize: "20px", fontWeight: 700, color: "var(--accent-emerald-bright)" }}>
            {formatCurrency(summary.filtered_income, currency)}
          </div>
        </div>
        <div className="card" style={{ padding: "14px 18px" }}>
          <div style={{ fontSize: "12px", color: "var(--text-muted)" }}>Filtered Expenses</div>
          <div className="mono" style={{ fontSize: "20px", fontWeight: 700, color: "var(--accent-coral)" }}>
            {formatCurrency(summary.filtered_expense, currency)}
          </div>
        </div>
        <div className="card" style={{ padding: "14px 18px" }}>
          <div style={{ fontSize: "12px", color: "var(--text-muted)" }}>Filtered Net ({total} items)</div>
          <div className="mono" style={{ fontSize: "20px", fontWeight: 700, color: "var(--accent-gold)" }}>
            {formatCurrency(summary.filtered_net, currency)}
          </div>
        </div>
      </div>

      <div className="card" style={{ marginBottom: "18px" }}>
        <div className="form-grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))" }}>
          <div className="form-group">
            <label className="form-label">Search</label>
            <div style={{ position: "relative" }}>
              <Search size={14} style={{ position: "absolute", left: 10, top: "50%", transform: "translateY(-50%)", color: "var(--text-muted)" }} />
              <input
                type="text"
                className="form-control"
                style={{ paddingLeft: "32px" }}
                placeholder="Description, method..."
                value={filters.search}
                onChange={(e) => setFilters({ ...filters, search: e.target.value, page: 1 })}
              />
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">Type</label>
            <select
              className="form-control"
              value={filters.type}
              onChange={(e) => setFilters({ ...filters, type: e.target.value, page: 1 })}
            >
              <option value="">All Types</option>
              <option value="income">Income</option>
              <option value="expense">Expense</option>
            </select>
          </div>

          <div className="form-group">
            <label className="form-label">Category</label>
            <select
              className="form-control"
              value={filters.category}
              onChange={(e) => setFilters({ ...filters, category: e.target.value, page: 1 })}
            >
              <option value="">All Categories</option>
              {uniqueCatNames.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label className="form-label">From Date</label>
            <input
              type="date"
              className="form-control"
              value={filters.start_date}
              onChange={(e) => setFilters({ ...filters, start_date: e.target.value, page: 1 })}
            />
          </div>

          <div className="form-group">
            <label className="form-label">To Date</label>
            <input
              type="date"
              className="form-control"
              value={filters.end_date}
              onChange={(e) => setFilters({ ...filters, end_date: e.target.value, page: 1 })}
            />
          </div>

          <div className="form-group">
            <label className="form-label">Sort By</label>
            <div style={{ display: "flex", gap: "6px" }}>
              <select
                className="form-control"
                value={filters.sort_by}
                onChange={(e) => setFilters({ ...filters, sort_by: e.target.value, page: 1 })}
              >
                <option value="date">Date</option>
                <option value="amount">Amount</option>
                <option value="category">Category</option>
              </select>
              <select
                className="form-control"
                style={{ width: 92 }}
                value={filters.sort_dir}
                onChange={(e) => setFilters({ ...filters, sort_dir: e.target.value, page: 1 })}
              >
                <option value="desc">Desc</option>
                <option value="asc">Asc</option>
              </select>
            </div>
          </div>
        </div>
      </div>

      <div className="card">
        {loading ? (
          <div className="empty-state">Loading transactions...</div>
        ) : items.length === 0 ? (
          <div className="empty-state">
            <p>No transactions match your current filters.</p>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() =>
                setFilters({
                  search: "",
                  type: "",
                  category: "",
                  start_date: "",
                  end_date: "",
                  sort_by: "date",
                  sort_dir: "desc",
                  page: 1,
                })
              }
            >
              Reset Filters
            </button>
          </div>
        ) : (
          <>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Type</th>
                    <th>Category</th>
                    <th>Description</th>
                    <th>Method</th>
                    <th>Receipt</th>
                    <th style={{ textAlign: "right" }}>Amount</th>
                    <th style={{ textAlign: "right" }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((tx) => (
                    <tr key={tx.id}>
                      <td className="mono">{formatDate(tx.transaction_date, dateFormat)}</td>
                      <td>
                        <span className={`badge ${tx.type === "income" ? "badge-emerald" : "badge-coral"}`}>
                          {tx.type}
                        </span>
                      </td>
                      <td>
                        <div style={{ fontWeight: 600 }}>{tx.category}</div>
                        {tx.subcategory ? (
                          <div style={{ fontSize: "11.5px", color: "var(--text-muted)" }}>{tx.subcategory}</div>
                        ) : null}
                      </td>
                      <td>{tx.description || "—"}</td>
                      <td style={{ color: "var(--text-secondary)" }}>{tx.payment_method}</td>
                      <td>
                        {tx.has_receipt ? (
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            onClick={() => handleViewReceipt(tx)}
                          >
                            <FileText size={13} /> View
                          </button>
                        ) : (
                          <span style={{ color: "var(--text-muted)" }}>—</span>
                        )}
                      </td>
                      <td
                        className="mono"
                        style={{
                          textAlign: "right",
                          fontWeight: 600,
                          color: tx.type === "income" ? "var(--accent-emerald-bright)" : "var(--accent-coral)",
                        }}
                      >
                        {tx.type === "income" ? "+" : "-"}
                        {formatCurrency(tx.amount, currency)}
                      </td>
                      <td style={{ textAlign: "right" }}>
                        <div style={{ display: "inline-flex", gap: "6px" }}>
                          <button
                            type="button"
                            className="btn-icon"
                            aria-label="Edit transaction"
                            onClick={() => {
                              setEditingTx(tx);
                              setModalOpen(true);
                            }}
                          >
                            <Edit2 size={14} />
                          </button>
                          <button
                            type="button"
                            className="btn-icon"
                            aria-label="Delete transaction"
                            onClick={() => handleDelete(tx)}
                          >
                            <Trash2 size={14} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: "16px" }}>
              <span style={{ fontSize: "12.5px", color: "var(--text-secondary)" }}>
                Page {filters.page} of {Math.max(1, pages)} ({total} total records)
              </span>
              <div style={{ display: "flex", gap: "8px" }}>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  disabled={filters.page <= 1}
                  onClick={() => setFilters({ ...filters, page: filters.page - 1 })}
                >
                  Previous
                </button>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  disabled={filters.page >= pages}
                  onClick={() => setFilters({ ...filters, page: filters.page + 1 })}
                >
                  Next
                </button>
              </div>
            </div>
          </>
        )}
      </div>

      <TransactionModal
        open={modalOpen}
        onClose={() => {
          setModalOpen(false);
          setEditingTx(null);
        }}
        initialTx={editingTx}
        onSaved={() => {
          loadTransactions();
          refreshUnreadCount();
        }}
      />

      <Modal open={Boolean(receiptPreview)} onClose={closeReceipt} title={receiptPreview?.name || "Receipt Preview"} maxWidth={700}>
        {receiptPreview ? (
          receiptPreview.isPdf ? (
            <iframe
              title="Receipt PDF"
              src={receiptPreview.url}
              style={{ width: "100%", height: "480px", border: "1px solid var(--border-subtle)", borderRadius: "10px" }}
            />
          ) : (
            <img
              src={receiptPreview.url}
              alt={receiptPreview.name}
              style={{ width: "100%", maxHeight: "480px", objectFit: "contain", borderRadius: "10px" }}
            />
          )
        ) : null}
      </Modal>
      <Modal open={scanOpen} onClose={() => setScanOpen(false)} title="Scan Receipt Text (OCR Extractor)" maxWidth={560}>
        <form onSubmit={handleScanReceipt} style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
          <p style={{ fontSize: "13px", color: "var(--text-muted)", margin: 0 }}>
            Paste OCR or digital receipt text below. SpendWise will extract the merchant, total amount, date, and suggested category.
          </p>
          <textarea
            className="form-control"
            rows={7}
            placeholder={"WHOLE FOODS MARKET\nDate: 2026-02-18\nGRAND TOTAL: $42.50"}
            value={scanText}
            onChange={(e) => setScanText(e.target.value)}
            required
          />
          <div style={{ display: "flex", justifyContent: "flex-end", gap: "8px" }}>
            <button type="button" className="btn btn-secondary" onClick={() => setScanOpen(false)}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={scanning}>
              {scanning ? "Extracting..." : "Extract & Pre-fill"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
