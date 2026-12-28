import React, { useCallback, useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Repeat, Search, Store, TrendingUp } from "lucide-react";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { CHART_COLORS, formatCurrency, formatDate } from "../utils/format";
import StatCard from "../components/StatCard";
import ChartTooltip from "../components/ChartTooltip";

export default function MerchantsPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [data, setData] = useState(null);
  const [categories, setCategories] = useState([]);
  const [selectedMerchant, setSelectedMerchant] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [filters, setFilters] = useState({
    search: "",
    category: "",
    start_date: "",
    end_date: "",
  });

  const currency = user?.currency || "USD";
  const dateFormat = user?.date_format || "YYYY-MM-DD";

  const loadMerchants = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const qs = new URLSearchParams();
      Object.entries(filters).forEach(([k, v]) => {
        if (v) qs.set(k, v);
      });
      const [mRes, cRes] = await Promise.all([
        apiRequest(`/merchants?${qs.toString()}`),
        apiRequest("/categories?type=expense"),
      ]);
      setData(mRes);
      setCategories(cRes.categories || []);
      setSelectedMerchant(mRes.merchants?.[0] || null);
    } catch (err) {
      setError(err.message || "Failed to load merchant analytics.");
      showToast(err.message || "Failed to load merchant analytics.", "error");
    } finally {
      setLoading(false);
    }
  }, [filters, showToast]);

  useEffect(() => {
    loadMerchants();
  }, [loadMerchants]);

  const summary = data?.summary || {};
  const topMerchants = data?.top_merchants || [];
  const merchants = data?.merchants || [];
  const trendNames = data?.top_merchant_names || [];

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Merchant Analytics & Top Payees</h1>
          <p className="page-subtitle">
            Analyze payee concentration, recurring merchants, monthly trends, and transaction history.
          </p>
        </div>
      </div>

      <div className="card" style={{ marginBottom: "18px" }}>
        <div className="form-grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(170px, 1fr))" }}>
          <div className="form-group">
            <label className="form-label">Search Payee</label>
            <div style={{ position: "relative" }}>
              <Search size={14} style={{ position: "absolute", left: 10, top: "50%", transform: "translateY(-50%)", color: "var(--text-muted)" }} />
              <input
                type="text"
                className="form-control"
                style={{ paddingLeft: "32px" }}
                placeholder="Merchant or payee..."
                value={filters.search}
                onChange={(e) => setFilters({ ...filters, search: e.target.value })}
              />
            </div>
          </div>
          <div className="form-group">
            <label className="form-label">Category</label>
            <select
              className="form-control"
              value={filters.category}
              onChange={(e) => setFilters({ ...filters, category: e.target.value })}
            >
              <option value="">All Categories</option>
              {categories.map((c) => <option key={c.id} value={c.name}>{c.name}</option>)}
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">From Date</label>
            <input type="date" className="form-control" value={filters.start_date} onChange={(e) => setFilters({ ...filters, start_date: e.target.value })} />
          </div>
          <div className="form-group">
            <label className="form-label">To Date</label>
            <input type="date" className="form-control" value={filters.end_date} onChange={(e) => setFilters({ ...filters, end_date: e.target.value })} />
          </div>
        </div>
      </div>

      {error ? (
        <div className="alert-box danger" style={{ marginBottom: "18px" }}>{error}</div>
      ) : null}

      {loading ? (
        <div className="card">Analyzing merchant spend...</div>
      ) : (
        <>
          <div className="grid-kpi">
            <StatCard title="Unique Payees" value={String(summary.unique_merchants || 0)} subtitle={`${summary.total_transactions || 0} expense entries`} icon={Store} tone="emerald" />
            <StatCard title="Top Payee" value={summary.top_merchant || "—"} subtitle={summary.top_merchant ? formatCurrency(summary.top_merchant_spend, currency) : "No spend"} icon={TrendingUp} tone="gold" />
            <StatCard title="Total Payee Spend" value={formatCurrency(summary.total_spent, currency)} icon={Store} tone="coral" />
            <StatCard title="Recurring Payees" value={String(summary.recurring_merchants || 0)} subtitle="2+ months or recurring schedule" icon={Repeat} tone="emerald" />
          </div>

          <div className="grid-2" style={{ marginBottom: "18px" }}>
            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Top 10 Payees by Spend</h3>
              </div>
              {topMerchants.length ? (
                <div style={{ width: "100%", height: 270 }}>
                  <ResponsiveContainer>
                    <BarChart data={topMerchants} layout="vertical" margin={{ left: 20 }}>
                      <CartesianGrid stroke="rgba(180,190,183,0.1)" strokeDasharray="3 3" />
                      <XAxis type="number" stroke="#849188" fontSize={12} />
                      <YAxis type="category" dataKey="merchant" stroke="#849188" fontSize={11} width={110} />
                      <Tooltip cursor={{ fill: "rgba(16, 185, 129, 0.08)" }} content={<ChartTooltip currency={currency} />} />
                      <Bar dataKey="total_spent" name="Total Spent" fill="#10B981" radius={[0, 5, 5, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="empty-state">No merchant spending found for selected filters.</div>
              )}
            </div>

            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Monthly Trends (Top 5 Payees)</h3>
              </div>
              {data?.monthly_trends?.length ? (
                <div style={{ width: "100%", height: 270 }}>
                  <ResponsiveContainer>
                    <LineChart data={data.monthly_trends}>
                      <CartesianGrid stroke="rgba(180,190,183,0.1)" strokeDasharray="3 3" />
                      <XAxis dataKey="month" stroke="#849188" fontSize={11} />
                      <YAxis stroke="#849188" fontSize={12} />
                      <Tooltip content={<ChartTooltip currency={currency} />} />
                      <Legend wrapperStyle={{ fontSize: "11px", color: "#B4BEB7" }} />
                      {trendNames.map((name, idx) => (
                        <Line key={name} type="monotone" dataKey={name} stroke={CHART_COLORS[idx % CHART_COLORS.length]} strokeWidth={2} dot={{ r: 3 }} />
                      ))}
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="empty-state">Not enough multi-month history yet.</div>
              )}
            </div>
          </div>

          <div className="grid-asymmetric">
            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Payee Directory ({merchants.length})</h3>
              </div>
              {merchants.length ? (
                <div className="table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Merchant / Payee</th>
                        <th>Category</th>
                        <th style={{ textAlign: "right" }}>Txns</th>
                        <th style={{ textAlign: "right" }}>Avg Ticket</th>
                        <th style={{ textAlign: "right" }}>Total Spent</th>
                      </tr>
                    </thead>
                    <tbody>
                      {merchants.map((m) => (
                        <tr
                          key={m.merchant}
                          onClick={() => setSelectedMerchant(m)}
                          style={{
                            cursor: "pointer",
                            background: selectedMerchant?.merchant === m.merchant ? "rgba(16, 185, 129, 0.12)" : undefined,
                          }}
                        >
                          <td>
                            <div style={{ display: "flex", alignItems: "center", gap: "6px", fontWeight: 600 }}>
                              {m.merchant}
                              {m.is_recurring ? <span className="badge badge-gold">Recurring</span> : null}
                            </div>
                          </td>
                          <td>{m.primary_category}</td>
                          <td className="mono" style={{ textAlign: "right" }}>{m.tx_count}</td>
                          <td className="mono" style={{ textAlign: "right" }}>{formatCurrency(m.average_ticket, currency)}</td>
                          <td className="mono" style={{ textAlign: "right", fontWeight: 700, color: "var(--accent-coral)" }}>
                            {formatCurrency(m.total_spent, currency)} ({m.share_pct}%)
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className="empty-state">No payees match the current filters.</div>
              )}
            </div>

            <div className="card">
              <div className="card-header">
                <h3 className="card-title">
                  {selectedMerchant ? `${selectedMerchant.merchant} History` : "Payee Transaction History"}
                </h3>
              </div>
              {selectedMerchant?.transactions?.length ? (
                <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
                  {selectedMerchant.transactions.map((tx) => (
                    <div
                      key={tx.id}
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        padding: "10px 12px",
                        borderRadius: "10px",
                        background: "var(--bg-elevated)",
                        border: "1px solid var(--border-muted)",
                      }}
                    >
                      <div>
                        <div style={{ fontWeight: 600, fontSize: "13px" }}>{tx.description || tx.category}</div>
                        <div style={{ fontSize: "11.5px", color: "var(--text-muted)" }}>
                          {formatDate(tx.transaction_date, dateFormat)} · {tx.payment_method}
                        </div>
                      </div>
                      <strong className="mono" style={{ color: "var(--accent-coral)" }}>
                        {formatCurrency(tx.amount, currency)}
                      </strong>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="empty-state">Select a payee from the directory to inspect transactions.</div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
