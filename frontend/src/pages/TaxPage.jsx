import React, { useCallback, useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Calculator, Calendar, Percent, Receipt } from "lucide-react";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency } from "../utils/format";
import StatCard from "../components/StatCard";
import ChartTooltip from "../components/ChartTooltip";

export default function TaxPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [year, setYear] = useState(new Date().getFullYear());
  const [filingStatus, setFilingStatus] = useState("single");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  const currency = user?.currency || "USD";

  const loadTax = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiRequest(`/tax/estimate?year=${year}&filing_status=${filingStatus}`);
      setData(res);
    } catch (err) {
      showToast(err.message || "Failed to calculate tax estimate.", "error");
    } finally {
      setLoading(false);
    }
  }, [year, filingStatus, showToast]);

  useEffect(() => {
    loadTax();
  }, [loadTax]);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Tax & Deduction Estimator</h1>
          <p className="page-subtitle">
            Estimate annual tax liability, compare standard vs itemized deductions, and plan quarterly payments.
          </p>
        </div>
        <div style={{ display: "flex", gap: "10px", alignItems: "center" }}>
          <select className="form-control" style={{ width: 190 }} value={filingStatus} onChange={(e) => setFilingStatus(e.target.value)}>
            <option value="single">Single Filer</option>
            <option value="married_joint">Married Filing Jointly</option>
            <option value="head_of_household">Head of Household</option>
          </select>
          <input
            type="number"
            className="form-control mono"
            style={{ width: 92 }}
            value={year}
            onChange={(e) => setYear(Number(e.target.value))}
            min={2000}
            max={2100}
          />
        </div>
      </div>

      {loading ? (
        <div className="card">Calculating tax projection...</div>
      ) : (
        <>
          <div className="grid-kpi">
            <StatCard title="Gross Annual Income" value={formatCurrency(data?.gross_income, currency)} subtitle={`Taxable: ${formatCurrency(data?.taxable_income, currency)}`} icon={Calculator} tone="emerald" />
            <StatCard
              title="Recommended Deduction"
              value={formatCurrency(data?.applied_deduction, currency)}
              subtitle={`${data?.recommended_deduction_method === "itemized" ? "Itemized" : "Standard"} (Itemized: ${formatCurrency(data?.itemized_deductions, currency)})`}
              icon={Receipt}
              tone="gold"
            />
            <StatCard title="Estimated Annual Tax" value={formatCurrency(data?.estimated_annual_tax, currency)} subtitle={`Quarterly: ${formatCurrency(data?.estimated_quarterly_tax, currency)}`} icon={Calculator} tone="coral" />
            <StatCard title="Effective / Marginal Rate" value={`${data?.effective_tax_rate_pct || 0}%`} subtitle={`Marginal bracket: ${data?.marginal_tax_rate_pct || 0}%`} icon={Percent} tone="gold" />
          </div>

          <div className="grid-asymmetric" style={{ marginBottom: "18px" }}>
            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Progressive Tax Bracket Breakdown</h3>
              </div>
              {data?.bracket_breakdown?.length ? (
                <div style={{ width: "100%", height: 260 }}>
                  <ResponsiveContainer>
                    <BarChart data={data.bracket_breakdown}>
                      <CartesianGrid stroke="rgba(180,190,183,0.1)" strokeDasharray="3 3" />
                      <XAxis dataKey="bracket_label" stroke="#849188" fontSize={11} />
                      <YAxis stroke="#849188" fontSize={12} />
                      <Tooltip cursor={{ fill: "rgba(212, 175, 55, 0.08)" }} content={<ChartTooltip currency={currency} />} />
                      <Bar dataKey="tax_amount" name="Tax in Bracket" fill="#D4AF37" radius={[5, 5, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="empty-state">No taxable income recorded for {year}.</div>
              )}
            </div>

            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Quarterly Estimated Payments</h3>
                <Calendar size={17} color="var(--accent-gold)" />
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
                {(data?.quarterly_schedule || []).map((q) => (
                  <div
                    key={q.quarter}
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      padding: "11px 14px",
                      borderRadius: "10px",
                      background: "var(--bg-elevated)",
                      border: "1px solid var(--border-muted)",
                    }}
                  >
                    <div>
                      <strong>{q.quarter} Estimate</strong>
                      <div style={{ fontSize: "12px", color: "var(--text-muted)" }}>Due {q.due_date}</div>
                    </div>
                    <strong className="mono" style={{ color: "var(--accent-gold)" }}>
                      {formatCurrency(q.estimated_amount, currency)}
                    </strong>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="card">
            <div className="card-header">
              <h3 className="card-title">Deductible Expense Categories ({year})</h3>
              <span className="badge badge-emerald">Standard: {formatCurrency(data?.standard_deduction, currency)}</span>
            </div>
            {data?.deductible_categories?.length ? (
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Deductible Category</th>
                      <th style={{ textAlign: "right" }}>Eligible Amount</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.deductible_categories.map((d) => (
                      <tr key={d.category}>
                        <td style={{ fontWeight: 600 }}>{d.category}</td>
                        <td className="mono" style={{ textAlign: "right", color: "var(--accent-emerald-bright)" }}>
                          {formatCurrency(d.deductible_amount, currency)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="empty-state">No deductible expenses (Healthcare, Education, Business, Housing, Miscellaneous) recorded in {year}.</div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
