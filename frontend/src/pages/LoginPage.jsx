import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Activity, Lock, Mail, ShieldCheck, TrendingUp } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (submitting) return;
    setError("");
    setSubmitting(true);
    try {
      await login(email.trim(), password);
      navigate("/dashboard");
    } catch (err) {
      setError(err.message || "Unable to sign in.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-screen">
      <div className="auth-hero">
        <div className="brand-mark">
          <div className="brand-icon">
            <Activity size={20} />
          </div>
          <div>
            <div className="brand-title serif-brand" style={{ fontSize: "24px" }}>SpendWise</div>
            <div className="brand-sub">Personal Finance & Expense Intelligence</div>
          </div>
        </div>

        <div style={{ maxWidth: 480 }}>
          <span className="badge badge-gold" style={{ marginBottom: "16px" }}>
            Precision Wealth Architecture
          </span>
          <h1 className="serif-brand" style={{ fontSize: "38px", lineHeight: 1.18, marginBottom: "16px" }}>
            Command every dollar with clarity and foresight.
          </h1>
          <p style={{ color: "var(--text-secondary)", fontSize: "15px", lineHeight: 1.65 }}>
            Track cash flow, enforce smart category budgets, forecast next month’s spending with transparent statistical models, and manage loans and savings goals in one unified workspace.
          </p>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "14px", maxWidth: 460 }}>
          <div className="card" style={{ padding: "14px 16px" }}>
            <TrendingUp size={18} color="var(--accent-emerald)" style={{ marginBottom: "8px" }} />
            <div style={{ fontWeight: 600, fontSize: "13.5px" }}>Statistical Forecasting</div>
            <div style={{ color: "var(--text-muted)", fontSize: "12px", marginTop: "2px" }}>
              Weighted moving averages & anomaly detection from your real ledger.
            </div>
          </div>
          <div className="card" style={{ padding: "14px 16px" }}>
            <ShieldCheck size={18} color="var(--accent-gold)" style={{ marginBottom: "8px" }} />
            <div style={{ fontWeight: 600, fontSize: "13.5px" }}>Isolated & Audited</div>
            <div style={{ color: "var(--text-muted)", fontSize: "12px", marginTop: "2px" }}>
              Hashed credentials, session revocation, and full JSON/PDF/CSV portability.
            </div>
          </div>
        </div>
      </div>

      <div className="auth-card-wrap">
        <div className="auth-card">
          <h2 style={{ fontSize: "22px", marginBottom: "6px" }}>Sign in to SpendWise</h2>
          <p style={{ color: "var(--text-secondary)", fontSize: "13.5px", marginBottom: "22px" }}>
            Enter your credentials to access your financial workspace.
          </p>

          <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "15px" }}>
            <div className="form-group">
              <label className="form-label" htmlFor="login-email">Email Address</label>
              <div style={{ position: "relative" }}>
                <Mail
                  size={15}
                  style={{ position: "absolute", left: 12, top: "50%", transform: "translateY(-50%)", color: "var(--text-muted)" }}
                />
                <input
                  id="login-email"
                  type="email"
                  className="form-control"
                  style={{ paddingLeft: "36px" }}
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@domain.com"
                  required
                />
              </div>
            </div>

            <div className="form-group">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <label className="form-label" htmlFor="login-password">Password</label>
                <Link to="/forgot-password" style={{ fontSize: "12px" }}>Forgot password?</Link>
              </div>
              <div style={{ position: "relative" }}>
                <Lock
                  size={15}
                  style={{ position: "absolute", left: 12, top: "50%", transform: "translateY(-50%)", color: "var(--text-muted)" }}
                />
                <input
                  id="login-password"
                  type="password"
                  className="form-control"
                  style={{ paddingLeft: "36px" }}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  required
                />
              </div>
            </div>

            {error ? <div className="alert-box danger">{error}</div> : null}

            <button type="submit" className="btn btn-primary" style={{ width: "100%", padding: "11px" }} disabled={submitting}>
              {submitting ? "Signing in..." : "Sign In"}
            </button>
          </form>

          <p style={{ marginTop: "20px", textAlign: "center", color: "var(--text-secondary)", fontSize: "13px" }}>
            New to SpendWise? <Link to="/register">Create an account</Link>
          </p>
        </div>
      </div>
    </div>
  );
}
