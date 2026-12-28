import React, { useEffect, useState } from "react";
import { Activity, ShieldCheck, Sparkles, Wallet } from "lucide-react";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { formatCurrency } from "../utils/format";
import StatCard from "../components/StatCard";

export default function HealthScorePage() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const currency = user?.currency || "USD";

  useEffect(() => {
    const load = async () => {
      try {
        const res = await apiRequest("/health-score");
        setData(res);
      } catch (err) {
        setError(err.message || "Failed to compute financial health score.");
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  if (loading) return <div className="card">Computing financial health score...</div>;
  if (error) return <div className="alert-box danger">{error}</div>;

  const m = data?.metrics || {};

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Financial Health & Emergency Runway</h1>
          <p className="page-subtitle">
            4-pillar weighted assessment of your savings rate, budget discipline, emergency reserves, and debt load.
          </p>
        </div>
        <span className={`badge ${data?.score >= 65 ? "badge-emerald" : data?.score >= 45 ? "badge-gold" : "badge-coral"}`}>
          <ShieldCheck size={14} /> {data?.grade} ({data?.score}/100)
        </span>
      </div>

      <div className="grid-kpi">
        <StatCard title="Overall Health Score" value={`${data?.score || 0} / 100`} subtitle={`Grade: ${data?.grade}`} icon={Activity} tone={data?.score >= 65 ? "emerald" : "gold"} />
        <StatCard title="Emergency Runway" value={`${m.emergency_runway_months || 0} mo`} subtitle={`Reserves: ${formatCurrency(m.liquid_reserves, currency)}`} icon={ShieldCheck} tone="emerald" />
        <StatCard title="Net Savings Rate" value={`${m.savings_rate_pct || 0}%`} subtitle="Target: 20%+" icon={Wallet} tone="gold" />
        <StatCard title="Debt-to-Income (EMI)" value={`${m.debt_to_income_pct || 0}%`} subtitle={`Monthly Burn: ${formatCurrency(m.monthly_burn_rate, currency)}`} icon={Activity} tone={m.debt_to_income_pct > 30 ? "coral" : "emerald"} />
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Score Pillar Breakdown</h3>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
            {(data?.pillars || []).map((p) => {
              const pct = Math.round((p.score / p.max_score) * 100);
              return (
                <div key={p.name}>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: "13px", marginBottom: "5px" }}>
                    <strong>{p.name}</strong>
                    <span className="mono">{p.score} / {p.max_score} pts ({pct}%)</span>
                  </div>
                  <div className="progress-track">
                    <div className={`progress-fill ${pct < 50 ? "danger" : pct < 75 ? "warning" : ""}`} style={{ width: `${pct}%` }} />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Actionable Recommendations</h3>
            <Sparkles size={17} color="var(--accent-gold)" />
          </div>
          {data?.recommendations?.length ? (
            <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
              {data.recommendations.map((rec, idx) => (
                <div key={idx} className="alert-box">
                  <span>{rec}</span>
                </div>
              ))}
            </div>
          ) : (
            <div className="alert-box success">
              All four financial health pillars are in strong shape. Keep maintaining your current savings and budget discipline!
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
