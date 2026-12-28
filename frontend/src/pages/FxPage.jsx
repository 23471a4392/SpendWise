import React, { useCallback, useEffect, useState } from "react";
import { ArrowRightLeft, Globe, Trash2 } from "lucide-react";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate, todayISO } from "../utils/format";

export default function FxPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  const [convForm, setConvForm] = useState({
    from_currency: "USD",
    to_currency: "EUR",
    from_amount: "1000",
    custom_rate: "",
    entry_date: todayISO(),
    note: "",
  });

  const [rateForm, setRateForm] = useState({
    base_currency: "USD",
    quote_currency: "EUR",
    rate: "",
  });
  const [submitting, setSubmitting] = useState(false);

  const dateFormat = user?.date_format || "YYYY-MM-DD";

  const loadFx = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiRequest("/fx");
      setData(res);
    } catch (err) {
      showToast(err.message || "Failed to load FX ledger.", "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadFx();
  }, [loadFx]);

  const handleConvert = async (e) => {
    e.preventDefault();
    if (submitting) return;
    setSubmitting(true);
    try {
      const body = {
        ...convForm,
        from_amount: Number(convForm.from_amount),
        custom_rate: convForm.custom_rate ? Number(convForm.custom_rate) : undefined,
        save_to_ledger: true,
      };
      const res = await apiRequest("/fx/convert", { method: "POST", body });
      showToast(`Converted to ${formatCurrency(res.to_amount, convForm.to_currency)} @ ${res.rate_used}.`);
      setConvForm((p) => ({ ...p, note: "", custom_rate: "" }));
      loadFx();
    } catch (err) {
      showToast(err.message || "Conversion failed.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleSaveRate = async (e) => {
    e.preventDefault();
    if (submitting) return;
    setSubmitting(true);
    try {
      await apiRequest("/fx/rates", {
        method: "PUT",
        body: { ...rateForm, rate: Number(rateForm.rate) },
      });
      showToast(`Saved ${rateForm.base_currency}/${rateForm.quote_currency} custom rate.`);
      setRateForm((p) => ({ ...p, rate: "" }));
      loadFx();
    } catch (err) {
      showToast(err.message || "Failed to save rate.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteEntry = async (id) => {
    try {
      await apiRequest(`/fx/entries/${id}`, { method: "DELETE" });
      showToast("FX entry removed.");
      loadFx();
    } catch (err) {
      showToast(err.message || "Delete failed.", "error");
    }
  };

  const currencies = data?.supported_currencies || ["USD", "EUR", "GBP", "INR", "CAD", "AUD", "JPY"];

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Multi-Currency FX Ledger</h1>
          <p className="page-subtitle">
            Convert cross-border transactions, manage custom FX rates, and track conversion history.
          </p>
        </div>
      </div>

      <div className="grid-2" style={{ marginBottom: "18px" }}>
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Convert & Record FX Entry</h3>
            <ArrowRightLeft size={17} color="var(--accent-emerald)" />
          </div>
          <form onSubmit={handleConvert} className="form-grid">
            <div className="form-group">
              <label className="form-label">From Currency</label>
              <select className="form-control" value={convForm.from_currency} onChange={(e) => setConvForm({ ...convForm, from_currency: e.target.value })}>
                {currencies.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">To Currency</label>
              <select className="form-control" value={convForm.to_currency} onChange={(e) => setConvForm({ ...convForm, to_currency: e.target.value })}>
                {currencies.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">Amount</label>
              <input type="number" step="0.01" min="0.01" className="form-control mono" value={convForm.from_amount} onChange={(e) => setConvForm({ ...convForm, from_amount: e.target.value })} required />
            </div>
            <div className="form-group">
              <label className="form-label">Custom Rate (Optional)</label>
              <input type="number" step="0.0001" min="0.0001" className="form-control mono" value={convForm.custom_rate} onChange={(e) => setConvForm({ ...convForm, custom_rate: e.target.value })} placeholder="Auto-resolve" />
            </div>
            <div className="form-group">
              <label className="form-label">Date</label>
              <input type="date" className="form-control" value={convForm.entry_date} onChange={(e) => setConvForm({ ...convForm, entry_date: e.target.value })} required />
            </div>
            <div className="form-group">
              <label className="form-label">Note</label>
              <input type="text" className="form-control" value={convForm.note} onChange={(e) => setConvForm({ ...convForm, note: e.target.value })} placeholder="Invoice / travel" />
            </div>
            <div className="form-group full" style={{ flexDirection: "row", justifyContent: "flex-end" }}>
              <button type="submit" className="btn btn-primary" disabled={submitting}>
                {submitting ? "Converting..." : "Convert & Save"}
              </button>
            </div>
          </form>
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Custom Exchange Rates</h3>
            <Globe size={17} color="var(--accent-gold)" />
          </div>
          <form onSubmit={handleSaveRate} className="form-grid" style={{ marginBottom: "16px" }}>
            <div className="form-group">
              <label className="form-label">Base</label>
              <select className="form-control" value={rateForm.base_currency} onChange={(e) => setRateForm({ ...rateForm, base_currency: e.target.value })}>
                {currencies.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">Quote</label>
              <select className="form-control" value={rateForm.quote_currency} onChange={(e) => setRateForm({ ...rateForm, quote_currency: e.target.value })}>
                {currencies.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div className="form-group full">
              <label className="form-label">Rate (1 Base = X Quote)</label>
              <div style={{ display: "flex", gap: "8px" }}>
                <input type="number" step="0.0001" min="0.0001" className="form-control mono" value={rateForm.rate} onChange={(e) => setRateForm({ ...rateForm, rate: e.target.value })} required />
                <button type="submit" className="btn btn-gold" disabled={submitting}>Save Rate</button>
              </div>
            </div>
          </form>

          {data?.custom_rates?.length ? (
            <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
              {data.custom_rates.map((r) => (
                <span key={r.id} className="badge badge-gold mono">
                  1 {r.base_currency} = {r.rate} {r.quote_currency}
                </span>
              ))}
            </div>
          ) : (
            <p style={{ fontSize: "12.5px", color: "var(--text-muted)" }}>Using default USD reference rates. Add custom pairs above.</p>
          )}
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Conversion Ledger ({data?.entries?.length || 0})</h3>
        </div>
        {loading ? (
          <div className="empty-state">Loading FX ledger...</div>
        ) : !data?.entries?.length ? (
          <div className="empty-state">No currency conversions recorded yet.</div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Pair</th>
                  <th style={{ textAlign: "right" }}>From Amount</th>
                  <th style={{ textAlign: "right" }}>Rate</th>
                  <th style={{ textAlign: "right" }}>Converted Amount</th>
                  <th>Note</th>
                  <th style={{ textAlign: "right" }}>Action</th>
                </tr>
              </thead>
              <tbody>
                {data.entries.map((e) => (
                  <tr key={e.id}>
                    <td className="mono">{formatDate(e.entry_date, dateFormat)}</td>
                    <td><span className="badge badge-emerald">{e.from_currency} → {e.to_currency}</span></td>
                    <td className="mono" style={{ textAlign: "right" }}>{formatCurrency(e.from_amount, e.from_currency)}</td>
                    <td className="mono" style={{ textAlign: "right" }}>{e.rate_used}</td>
                    <td className="mono" style={{ textAlign: "right", fontWeight: 700, color: "var(--accent-gold)" }}>
                      {formatCurrency(e.to_amount, e.to_currency)}
                    </td>
                    <td>{e.note || "—"}</td>
                    <td style={{ textAlign: "right" }}>
                      <button type="button" className="btn-icon" onClick={() => handleDeleteEntry(e.id)} aria-label="Delete FX entry">
                        <Trash2 size={14} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
