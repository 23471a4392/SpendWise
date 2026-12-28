import React, { useEffect, useState } from "react";
import { Lightbulb } from "lucide-react";
import { apiRequest } from "../services/api";

export default function InsightsPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    apiRequest("/insights")
      .then((res) => setData(res))
      .catch((err) => setError(err.message || "Failed to load insights."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="card">Analyzing your financial ledger for insights...</div>;
  if (error) return <div className="alert-box danger">{error}</div>;

  const insights = data?.insights || [];

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Financial Insights Engine</h1>
          <p className="page-subtitle">
            Automated observations on cashflow margins, category concentration, weekend habits, and goal momentum.
          </p>
        </div>
        <span className="badge badge-gold">
          <Lightbulb size={14} /> {data?.insight_count || 0} Active Insight(s)
        </span>
      </div>

      <div className="grid-2">
        {insights.map((ins) => {
          const boxClass =
            ins.severity === "critical"
              ? "danger"
              : ins.severity === "warning"
              ? "warning"
              : ins.severity === "success"
              ? "success"
              : "";
          return (
            <div key={ins.id} className="card">
              <div className="card-header">
                <div>
                  <span className="badge badge-muted" style={{ marginBottom: "6px" }}>{ins.category}</span>
                  <h3 className="card-title">{ins.title}</h3>
                </div>
                <span className="badge badge-gold mono">{ins.metric}</span>
              </div>
              <div className={`alert-box ${boxClass}`}>{ins.detail}</div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
