import React, { useCallback, useEffect, useState } from "react";
import { Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { ArrowUpDown, DollarSign, Edit2, Landmark, Plus, Trash2, TrendingUp } from "lucide-react";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { CHART_COLORS, formatCurrency, todayISO } from "../utils/format";
import StatCard from "../components/StatCard";
import ChartTooltip from "../components/ChartTooltip";
import Modal from "../components/Modal";

const ASSET_TYPES = ["Equity", "ETF", "Bond", "Mutual Fund", "Crypto", "Real Estate", "Commodity", "Cash Equivalent"];

export default function InvestmentsPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  const [holdingModalOpen, setHoldingModalOpen] = useState(false);
  const [editingHolding, setEditingHolding] = useState(null);
  const [holdingForm, setHoldingForm] = useState({
    symbol: "",
    name: "",
    asset_type: "ETF",
    quantity: "",
    avg_cost_price: "",
    current_price: "",
    notes: "",
  });

  const [tradeHolding, setTradeHolding] = useState(null);
  const [tradeForm, setTradeForm] = useState({
    action: "buy",
    quantity: "",
    unit_price: "",
    total_amount: "",
    trade_date: todayISO(),
    note: "",
  });
  const [submitting, setSubmitting] = useState(false);

  const currency = user?.currency || "USD";

  const loadPortfolio = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiRequest("/investments");
      setData(res);
    } catch (err) {
      showToast(err.message || "Failed to load investments.", "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadPortfolio();
  }, [loadPortfolio]);

  const openHoldingModal = (h = null) => {
    setEditingHolding(h);
    if (h) {
      setHoldingForm({
        symbol: h.symbol,
        name: h.name,
        asset_type: h.asset_type,
        quantity: String(h.quantity),
        avg_cost_price: String(h.avg_cost_price),
        current_price: String(h.current_price),
        notes: h.notes || "",
      });
    } else {
      setHoldingForm({
        symbol: "",
        name: "",
        asset_type: "ETF",
        quantity: "",
        avg_cost_price: "",
        current_price: "",
        notes: "",
      });
    }
    setHoldingModalOpen(true);
  };

  const handleSaveHolding = async (e) => {
    e.preventDefault();
    if (submitting) return;
    setSubmitting(true);
    try {
      const body = {
        ...holdingForm,
        quantity: Number(holdingForm.quantity || 0),
        avg_cost_price: Number(holdingForm.avg_cost_price || 0),
        current_price: Number(holdingForm.current_price || holdingForm.avg_cost_price || 0),
      };
      if (editingHolding) {
        await apiRequest(`/investments/${editingHolding.id}`, { method: "PUT", body });
        showToast("Holding updated.");
      } else {
        await apiRequest("/investments", { method: "POST", body });
        showToast("Investment holding added.");
      }
      setHoldingModalOpen(false);
      loadPortfolio();
    } catch (err) {
      showToast(err.message || "Failed to save holding.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleRecordTrade = async (e) => {
    e.preventDefault();
    if (submitting || !tradeHolding) return;
    setSubmitting(true);
    try {
      const body = {
        action: tradeForm.action,
        trade_date: tradeForm.trade_date,
        note: tradeForm.note,
      };
      if (tradeForm.action === "dividend") {
        body.total_amount = Number(tradeForm.total_amount);
      } else {
        body.quantity = Number(tradeForm.quantity);
        body.unit_price = Number(tradeForm.unit_price);
      }
      await apiRequest(`/investments/${tradeHolding.id}/trade`, { method: "POST", body });
      showToast(`${tradeForm.action.toUpperCase()} recorded.`);
      setTradeHolding(null);
      loadPortfolio();
    } catch (err) {
      showToast(err.message || "Trade failed.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (h) => {
    if (!window.confirm(`Delete holding ${h.symbol} (${h.name})?`)) return;
    try {
      await apiRequest(`/investments/${h.id}`, { method: "DELETE" });
      showToast("Holding deleted.");
      loadPortfolio();
    } catch (err) {
      showToast(err.message || "Delete failed.", "error");
    }
  };

  const summary = data?.summary || {};
  const nw = data?.net_worth || {};
  const holdings = data?.holdings || [];
  const allocation = data?.allocation || [];

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Investments & Net Worth</h1>
          <p className="page-subtitle">
            Track portfolio holdings, weighted cost basis, dividends, and consolidated net worth.
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={() => openHoldingModal()}>
          <Plus size={16} /> Add Holding
        </button>
      </div>

      <div className="grid-kpi">
        <StatCard title="Consolidated Net Worth" value={formatCurrency(nw.net_worth, currency)} subtitle={`Assets ${formatCurrency(nw.total_assets, currency)} − Debt ${formatCurrency(nw.total_liabilities, currency)}`} icon={Landmark} tone="gold" />
        <StatCard title="Portfolio Value" value={formatCurrency(summary.total_market_value, currency)} subtitle={`Cost Basis: ${formatCurrency(summary.total_cost_basis, currency)}`} icon={TrendingUp} tone="emerald" />
        <StatCard title="Unrealized Gain / Loss" value={formatCurrency(summary.unrealized_gain_loss, currency)} subtitle={`${summary.unrealized_gain_loss_pct >= 0 ? "+" : ""}${summary.unrealized_gain_loss_pct || 0}% return`} icon={ArrowUpDown} tone={summary.unrealized_gain_loss < 0 ? "coral" : "emerald"} />
        <StatCard title="Total Dividends" value={formatCurrency(summary.total_dividends, currency)} subtitle={`${summary.holdings_count || 0} active position(s)`} icon={DollarSign} tone="gold" />
      </div>

      <div className="grid-asymmetric" style={{ marginBottom: "18px" }}>
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Net Worth Breakdown</h3>
            <span className="badge badge-gold">Real-Time Balance Sheet</span>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "12px" }}>
            <div style={{ padding: "14px", borderRadius: "10px", background: "var(--bg-elevated)" }}>
              <div style={{ fontSize: "12px", color: "var(--text-muted)" }}>Cash Balance</div>
              <div className="mono" style={{ fontSize: "18px", fontWeight: 700, color: "var(--accent-emerald-bright)" }}>
                {formatCurrency(nw.cash_balance, currency)}
              </div>
            </div>
            <div style={{ padding: "14px", borderRadius: "10px", background: "var(--bg-elevated)" }}>
              <div style={{ fontSize: "12px", color: "var(--text-muted)" }}>Savings Goals</div>
              <div className="mono" style={{ fontSize: "18px", fontWeight: 700, color: "var(--accent-emerald-bright)" }}>
                {formatCurrency(nw.savings_goals, currency)}
              </div>
            </div>
            <div style={{ padding: "14px", borderRadius: "10px", background: "var(--bg-elevated)" }}>
              <div style={{ fontSize: "12px", color: "var(--text-muted)" }}>Investments Market Value</div>
              <div className="mono" style={{ fontSize: "18px", fontWeight: 700, color: "var(--accent-gold)" }}>
                {formatCurrency(nw.investments, currency)}
              </div>
            </div>
            <div style={{ padding: "14px", borderRadius: "10px", background: "var(--bg-elevated)" }}>
              <div style={{ fontSize: "12px", color: "var(--text-muted)" }}>Outstanding Loan Debt</div>
              <div className="mono" style={{ fontSize: "18px", fontWeight: 700, color: "var(--accent-coral)" }}>
                -{formatCurrency(nw.total_liabilities, currency)}
              </div>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Asset Allocation</h3>
          </div>
          {allocation.length > 0 ? (
            <div style={{ width: "100%", height: 220 }}>
              <ResponsiveContainer>
                <PieChart>
                  <Pie data={allocation} dataKey="value" nameKey="asset_type" cx="50%" cy="50%" innerRadius={46} outerRadius={78} paddingAngle={3}>
                    {allocation.map((a, idx) => (
                      <Cell key={a.asset_type} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip content={<ChartTooltip currency={currency} />} />
                  <Legend wrapperStyle={{ fontSize: "12px", color: "#B4BEB7" }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="empty-state">Add holdings to view asset allocation.</div>
          )}
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Portfolio Holdings</h3>
        </div>
        {loading ? (
          <div className="empty-state">Loading portfolio...</div>
        ) : holdings.length === 0 ? (
          <div className="empty-state">
            <p>No investment holdings added yet.</p>
            <button type="button" className="btn btn-primary btn-sm" onClick={() => openHoldingModal()}>
              Add First Holding
            </button>
          </div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Asset</th>
                  <th>Type</th>
                  <th style={{ textAlign: "right" }}>Quantity</th>
                  <th style={{ textAlign: "right" }}>Avg Cost</th>
                  <th style={{ textAlign: "right" }}>Market Price</th>
                  <th style={{ textAlign: "right" }}>Market Value</th>
                  <th style={{ textAlign: "right" }}>Gain / Loss</th>
                  <th style={{ textAlign: "right" }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {holdings.map((h) => (
                  <tr key={h.id}>
                    <td>
                      <div style={{ fontWeight: 700 }}>{h.symbol}</div>
                      <div style={{ fontSize: "12px", color: "var(--text-muted)" }}>{h.name}</div>
                    </td>
                    <td><span className="badge badge-gold">{h.asset_type}</span></td>
                    <td className="mono" style={{ textAlign: "right" }}>{h.quantity}</td>
                    <td className="mono" style={{ textAlign: "right" }}>{formatCurrency(h.avg_cost_price, currency)}</td>
                    <td className="mono" style={{ textAlign: "right" }}>{formatCurrency(h.current_price, currency)}</td>
                    <td className="mono" style={{ textAlign: "right", fontWeight: 700 }}>{formatCurrency(h.market_value, currency)}</td>
                    <td className="mono" style={{ textAlign: "right", color: h.unrealized_gain_loss >= 0 ? "var(--accent-emerald-bright)" : "var(--accent-coral)" }}>
                      {h.unrealized_gain_loss >= 0 ? "+" : ""}
                      {formatCurrency(h.unrealized_gain_loss, currency)} ({h.unrealized_gain_loss_pct}%)
                    </td>
                    <td style={{ textAlign: "right" }}>
                      <div style={{ display: "inline-flex", gap: "6px" }}>
                        <button
                          type="button"
                          className="btn btn-primary btn-sm"
                          onClick={() => {
                            setTradeHolding(h);
                            setTradeForm({ action: "buy", quantity: "", unit_price: String(h.current_price), total_amount: "", trade_date: todayISO(), note: "" });
                          }}
                        >
                          Trade / Div
                        </button>
                        <button type="button" className="btn-icon" onClick={() => openHoldingModal(h)} aria-label="Edit holding">
                          <Edit2 size={14} />
                        </button>
                        <button type="button" className="btn-icon" onClick={() => handleDelete(h)} aria-label="Delete holding">
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Modal open={holdingModalOpen} onClose={() => setHoldingModalOpen(false)} title={editingHolding ? `Edit ${editingHolding.symbol}` : "Add Investment Holding"}>
        <form onSubmit={handleSaveHolding} className="form-grid">
          <div className="form-group">
            <label className="form-label">Ticker / Symbol</label>
            <input type="text" className="form-control mono" value={holdingForm.symbol} onChange={(e) => setHoldingForm({ ...holdingForm, symbol: e.target.value })} placeholder="VTI, AAPL, BTC" required />
          </div>
          <div className="form-group">
            <label className="form-label">Asset Type</label>
            <select className="form-control" value={holdingForm.asset_type} onChange={(e) => setHoldingForm({ ...holdingForm, asset_type: e.target.value })}>
              {ASSET_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
          </div>
          <div className="form-group full">
            <label className="form-label">Asset Name</label>
            <input type="text" className="form-control" value={holdingForm.name} onChange={(e) => setHoldingForm({ ...holdingForm, name: e.target.value })} placeholder="Vanguard Total Stock Market ETF" required />
          </div>
          {!editingHolding ? (
            <>
              <div className="form-group">
                <label className="form-label">Quantity</label>
                <input type="number" step="0.0001" min="0" className="form-control mono" value={holdingForm.quantity} onChange={(e) => setHoldingForm({ ...holdingForm, quantity: e.target.value })} required />
              </div>
              <div className="form-group">
                <label className="form-label">Average Cost Price</label>
                <input type="number" step="0.01" min="0" className="form-control mono" value={holdingForm.avg_cost_price} onChange={(e) => setHoldingForm({ ...holdingForm, avg_cost_price: e.target.value })} required />
              </div>
            </>
          ) : null}
          <div className="form-group">
            <label className="form-label">Current Market Price</label>
            <input type="number" step="0.01" min="0" className="form-control mono" value={holdingForm.current_price} onChange={(e) => setHoldingForm({ ...holdingForm, current_price: e.target.value })} required />
          </div>
          <div className="form-group full">
            <label className="form-label">Notes</label>
            <input type="text" className="form-control" value={holdingForm.notes} onChange={(e) => setHoldingForm({ ...holdingForm, notes: e.target.value })} />
          </div>
          <div className="form-group full" style={{ flexDirection: "row", justifyContent: "flex-end", gap: "10px" }}>
            <button type="button" className="btn btn-secondary" onClick={() => setHoldingModalOpen(false)}>Cancel</button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>{submitting ? "Saving..." : "Save Holding"}</button>
          </div>
        </form>
      </Modal>

      <Modal open={Boolean(tradeHolding)} onClose={() => setTradeHolding(null)} title={`Record Activity — ${tradeHolding?.symbol || ""}`}>
        <form onSubmit={handleRecordTrade} className="form-grid">
          <div className="form-group">
            <label className="form-label">Action</label>
            <select className="form-control" value={tradeForm.action} onChange={(e) => setTradeForm({ ...tradeForm, action: e.target.value })}>
              <option value="buy">Buy Units</option>
              <option value="sell">Sell Units</option>
              <option value="dividend">Record Dividend</option>
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Date</label>
            <input type="date" className="form-control" value={tradeForm.trade_date} onChange={(e) => setTradeForm({ ...tradeForm, trade_date: e.target.value })} required />
          </div>
          {tradeForm.action === "dividend" ? (
            <div className="form-group full">
              <label className="form-label">Dividend Amount</label>
              <input type="number" step="0.01" min="0.01" className="form-control mono" value={tradeForm.total_amount} onChange={(e) => setTradeForm({ ...tradeForm, total_amount: e.target.value })} required />
            </div>
          ) : (
            <>
              <div className="form-group">
                <label className="form-label">Quantity</label>
                <input type="number" step="0.0001" min="0.0001" className="form-control mono" value={tradeForm.quantity} onChange={(e) => setTradeForm({ ...tradeForm, quantity: e.target.value })} required />
              </div>
              <div className="form-group">
                <label className="form-label">Unit Price</label>
                <input type="number" step="0.01" min="0.01" className="form-control mono" value={tradeForm.unit_price} onChange={(e) => setTradeForm({ ...tradeForm, unit_price: e.target.value })} required />
              </div>
            </>
          )}
          <div className="form-group full">
            <label className="form-label">Note</label>
            <input type="text" className="form-control" value={tradeForm.note} onChange={(e) => setTradeForm({ ...tradeForm, note: e.target.value })} />
          </div>
          <div className="form-group full" style={{ flexDirection: "row", justifyContent: "flex-end", gap: "10px" }}>
            <button type="button" className="btn btn-secondary" onClick={() => setTradeHolding(null)}>Cancel</button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>{submitting ? "Recording..." : "Submit"}</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
