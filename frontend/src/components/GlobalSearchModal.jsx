import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, Search } from "lucide-react";
import Modal from "./Modal";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { formatCurrency } from "../utils/format";

const QUICK_NAV = [
  { title: "Dashboard Overview", route: "/dashboard" },
  { title: "Transactions Ledger", route: "/transactions" },
  { title: "Smart Budget Planner", route: "/budgets" },
  { title: "AI Expense Prediction", route: "/predictions" },
  { title: "Investments & Net Worth", route: "/investments" },
  { title: "Analytics & Reports", route: "/analytics" },
];

export default function GlobalSearchModal({ open, onClose }) {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);

  const currency = user?.currency || "USD";

  useEffect(() => {
    if (!open) {
      setQuery("");
      setResults([]);
      return;
    }
  }, [open]);

  useEffect(() => {
    if (!open || query.trim().length < 2) {
      setResults([]);
      return;
    }
    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        const res = await apiRequest(`/search?q=${encodeURIComponent(query.trim())}`);
        setResults(res.results || []);
      } catch {
        setResults([]);
      } finally {
        setLoading(false);
      }
    }, 220);
    return () => clearTimeout(timer);
  }, [query, open]);

  const goTo = (route) => {
    navigate(route);
    onClose();
  };

  return (
    <Modal open={open} onClose={onClose} title="Global Search (Ctrl + K)" maxWidth={620}>
      <div style={{ position: "relative", marginBottom: "14px" }}>
        <Search size={16} style={{ position: "absolute", left: 12, top: "50%", transform: "translateY(-50%)", color: "var(--accent-gold)" }} />
        <input
          type="text"
          className="form-control"
          style={{ paddingLeft: "38px" }}
          placeholder="Search transactions, goals, budgets, loans, recurring bills..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          autoFocus
        />
      </div>

      {query.trim().length < 2 ? (
        <div>
          <div style={{ fontSize: "11.5px", color: "var(--text-muted)", marginBottom: "8px", textTransform: "uppercase" }}>
            Quick Navigation
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "8px" }}>
            {QUICK_NAV.map((item) => (
              <button
                key={item.route}
                type="button"
                className="btn btn-secondary btn-sm"
                style={{ justifyContent: "space-between" }}
                onClick={() => goTo(item.route)}
              >
                <span>{item.title}</span>
                <ArrowRight size={13} />
              </button>
            ))}
          </div>
        </div>
      ) : loading ? (
        <div className="empty-state" style={{ padding: "24px" }}>Searching SpendWise...</div>
      ) : results.length === 0 ? (
        <div className="empty-state" style={{ padding: "24px" }}>No matching records found for "{query}".</div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: "8px", maxHeight: "340px", overflowY: "auto" }}>
          {results.map((r) => (
            <button
              key={`${r.kind}-${r.id}`}
              type="button"
              onClick={() => goTo(r.route)}
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                padding: "10px 12px",
                borderRadius: "10px",
                background: "var(--bg-elevated)",
                border: "1px solid var(--border-muted)",
                cursor: "pointer",
                textAlign: "left",
              }}
            >
              <div>
                <div style={{ fontWeight: 600, fontSize: "13.5px", color: "var(--text-primary)" }}>{r.title}</div>
                <div style={{ fontSize: "11.5px", color: "var(--text-muted)" }}>{r.subtitle}</div>
              </div>
              <span className="mono" style={{ fontWeight: 600, color: "var(--accent-gold)" }}>
                {formatCurrency(r.amount, currency)}
              </span>
            </button>
          ))}
        </div>
      )}
    </Modal>
  );
}
