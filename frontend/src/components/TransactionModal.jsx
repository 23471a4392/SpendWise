import React, { useEffect, useState } from "react";
import Modal from "./Modal";
import { apiRequest } from "../services/api";
import { todayISO } from "../utils/format";
import { useToast } from "../context/ToastContext";

const PAYMENT_METHODS = [
  "Bank Transfer",
  "Debit Card",
  "Credit Card",
  "Cash",
  "Digital Wallet",
  "UPI",
  "Check",
];

export default function TransactionModal({
  open,
  onClose,
  onSaved,
  initialTx = null,
  defaultType = "expense",
}) {
  const { showToast } = useToast();
  const [categories, setCategories] = useState([]);
  const [incomeSources, setIncomeSources] = useState([]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const [form, setForm] = useState({
    type: defaultType,
    category: "",
    subcategory: "",
    amount: "",
    transaction_date: todayISO(),
    payment_method: "Bank Transfer",
    description: "",
    income_source_id: "",
    remove_receipt: false,
  });
  const [receiptFile, setReceiptFile] = useState(null);

  useEffect(() => {
    if (!open) return;
    setError("");
    setReceiptFile(null);

    const loadMeta = async () => {
      try {
        const [catRes, incRes] = await Promise.all([
          apiRequest("/categories"),
          apiRequest("/income/summary"),
        ]);
        setCategories(catRes.categories || []);
        setIncomeSources(incRes.sources || []);
      } catch {
        // fallback handled gracefully
      }
    };
    loadMeta();

    if (initialTx) {
      setForm({
        type: initialTx.type,
        category: initialTx.category,
        subcategory: initialTx.subcategory || "",
        amount: String(initialTx.amount),
        transaction_date: initialTx.transaction_date || todayISO(),
        payment_method: initialTx.payment_method || "Bank Transfer",
        description: initialTx.description || "",
        income_source_id: initialTx.income_source_id ? String(initialTx.income_source_id) : "",
        remove_receipt: false,
      });
    } else {
      setForm({
        type: defaultType,
        category: defaultType === "income" ? "Salary" : "Food & Dining",
        subcategory: "",
        amount: "",
        transaction_date: todayISO(),
        payment_method: "Bank Transfer",
        description: "",
        income_source_id: "",
        remove_receipt: false,
      });
    }
  }, [open, initialTx, defaultType]);

  const filteredCategories = categories.filter((c) => c.type === form.type);
  const selectedCatObj = filteredCategories.find((c) => c.name === form.category);
  const subcategories = selectedCatObj?.subcategories || [];

  const handleTypeChange = (nextType) => {
    const nextCats = categories.filter((c) => c.type === nextType);
    setForm((prev) => ({
      ...prev,
      type: nextType,
      category: nextCats[0]?.name || (nextType === "income" ? "Salary" : "Miscellaneous"),
      subcategory: "",
      income_source_id: nextType === "income" ? prev.income_source_id : "",
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (submitting) return;
    setError("");

    const numAmt = Number(form.amount);
    if (!numAmt || numAmt <= 0) {
      setError("Please enter an amount greater than 0.");
      return;
    }
    if (!form.category.trim()) {
      setError("Please select or enter a category.");
      return;
    }

    setSubmitting(true);
    try {
      const fd = new FormData();
      fd.append("type", form.type);
      fd.append("category", form.category.trim());
      fd.append("subcategory", form.subcategory.trim());
      fd.append("amount", String(numAmt));
      fd.append("transaction_date", form.transaction_date);
      fd.append("payment_method", form.payment_method);
      fd.append("description", form.description.trim());
      if (form.type === "income" && form.income_source_id) {
        fd.append("income_source_id", form.income_source_id);
      }
      if (form.remove_receipt) {
        fd.append("remove_receipt", "true");
      }
      if (receiptFile) {
        fd.append("receipt", receiptFile);
      }

      if (initialTx?.id) {
        await apiRequest(`/transactions/${initialTx.id}`, { method: "PUT", body: fd });
        showToast("Transaction updated.");
      } else {
        await apiRequest("/transactions", { method: "POST", body: fd });
        showToast("Transaction recorded.");
      }
      onSaved?.();
      onClose();
    } catch (err) {
      setError(err.message || "Failed to save transaction.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={initialTx ? "Edit Transaction" : "Add Transaction"}
    >
      <form onSubmit={handleSubmit} className="form-grid">
        <div className="form-group full">
          <label className="form-label">Transaction Type</label>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px" }}>
            <button
              type="button"
              className={`btn ${form.type === "expense" ? "btn-gold" : "btn-secondary"}`}
              onClick={() => handleTypeChange("expense")}
            >
              Expense
            </button>
            <button
              type="button"
              className={`btn ${form.type === "income" ? "btn-primary" : "btn-secondary"}`}
              onClick={() => handleTypeChange("income")}
            >
              Income
            </button>
          </div>
        </div>

        <div className="form-group">
          <label className="form-label" htmlFor="tx-category">Category</label>
          <select
            id="tx-category"
            className="form-control"
            value={form.category}
            onChange={(e) => setForm({ ...form, category: e.target.value, subcategory: "" })}
            required
          >
            {filteredCategories.map((c) => (
              <option key={c.id} value={c.name}>
                {c.name}
              </option>
            ))}
            {form.category && !filteredCategories.some((c) => c.name === form.category) ? (
              <option value={form.category}>{form.category}</option>
            ) : null}
          </select>
        </div>

        <div className="form-group">
          <label className="form-label" htmlFor="tx-subcategory">Subcategory</label>
          {subcategories.length > 0 ? (
            <select
              id="tx-subcategory"
              className="form-control"
              value={form.subcategory}
              onChange={(e) => setForm({ ...form, subcategory: e.target.value })}
            >
              <option value="">General / Unspecified</option>
              {subcategories.map((sub) => (
                <option key={sub} value={sub}>
                  {sub}
                </option>
              ))}
            </select>
          ) : (
            <input
              id="tx-subcategory"
              type="text"
              className="form-control"
              value={form.subcategory}
              onChange={(e) => setForm({ ...form, subcategory: e.target.value })}
              placeholder="Optional subcategory"
            />
          )}
        </div>

        <div className="form-group">
          <label className="form-label" htmlFor="tx-amount">Amount</label>
          <input
            id="tx-amount"
            type="number"
            step="0.01"
            min="0.01"
            className="form-control mono"
            value={form.amount}
            onChange={(e) => setForm({ ...form, amount: e.target.value })}
            placeholder="0.00"
            required
          />
        </div>

        <div className="form-group">
          <label className="form-label" htmlFor="tx-date">Date</label>
          <input
            id="tx-date"
            type="date"
            className="form-control"
            value={form.transaction_date}
            onChange={(e) => setForm({ ...form, transaction_date: e.target.value })}
            required
          />
        </div>

        <div className="form-group">
          <label className="form-label" htmlFor="tx-method">Payment Method</label>
          <select
            id="tx-method"
            className="form-control"
            value={form.payment_method}
            onChange={(e) => setForm({ ...form, payment_method: e.target.value })}
          >
            {PAYMENT_METHODS.map((pm) => (
              <option key={pm} value={pm}>
                {pm}
              </option>
            ))}
          </select>
        </div>

        {form.type === "income" && incomeSources.length > 0 ? (
          <div className="form-group">
            <label className="form-label" htmlFor="tx-source">Income Source (Optional)</label>
            <select
              id="tx-source"
              className="form-control"
              value={form.income_source_id}
              onChange={(e) => setForm({ ...form, income_source_id: e.target.value })}
            >
              <option value="">None linked</option>
              {incomeSources.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name} ({s.category})
                </option>
              ))}
            </select>
          </div>
        ) : (
          <div className="form-group">
            <label className="form-label" htmlFor="tx-receipt">Receipt Attachment (Optional)</label>
            <input
              id="tx-receipt"
              type="file"
              accept=".png,.jpg,.jpeg,.webp,.pdf"
              className="form-control"
              onChange={(e) => setReceiptFile(e.target.files?.[0] || null)}
            />
          </div>
        )}

        <div className="form-group full">
          <label className="form-label" htmlFor="tx-desc">Description</label>
          <input
            id="tx-desc"
            type="text"
            className="form-control"
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
            placeholder="Merchant, invoice reference, or notes"
            maxLength={255}
          />
        </div>

        {initialTx?.has_receipt && !form.remove_receipt ? (
          <div className="form-group full" style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between" }}>
            <span style={{ fontSize: "12.5px", color: "var(--text-secondary)" }}>
              Current receipt: <strong>{initialTx.receipt_original_name}</strong>
            </span>
            <button
              type="button"
              className="btn btn-danger btn-sm"
              onClick={() => setForm({ ...form, remove_receipt: true })}
            >
              Remove Receipt
            </button>
          </div>
        ) : null}

        {error ? <div className="form-error full">{error}</div> : null}

        <div className="form-group full" style={{ flexDirection: "row", justifyContent: "flex-end", gap: "10px", marginTop: "6px" }}>
          <button type="button" className="btn btn-secondary" onClick={onClose}>
            Cancel
          </button>
          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {submitting ? "Saving..." : initialTx ? "Save Changes" : "Create Transaction"}
          </button>
        </div>
      </form>
    </Modal>
  );
}
