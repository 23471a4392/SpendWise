import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Activity, Lock, Mail, User } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (submitting) return;
    setError("");

    if (fullName.trim().length < 2) {
      setError("Full name must be at least 2 characters.");
      return;
    }
    if (password.length < 8 || !/[A-Z]/.test(password) || !/[a-z]/.test(password) || !/\d/.test(password)) {
      setError("Password must be 8+ characters with uppercase, lowercase, and a number.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setSubmitting(true);
    try {
      await register(fullName.trim(), email.trim(), password);
      navigate("/dashboard");
    } catch (err) {
      setError(err.message || "Registration failed.");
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

        <div style={{ maxWidth: 460 }}>
          <span className="badge badge-emerald" style={{ marginBottom: "14px" }}>
            Get Started in Seconds
          </span>
          <h1 className="serif-brand" style={{ fontSize: "36px", lineHeight: 1.2, marginBottom: "14px" }}>
            Build lasting financial momentum from day one.
          </h1>
          <p style={{ color: "var(--text-secondary)", fontSize: "15px", lineHeight: 1.65 }}>
            Your workspace starts clean and private—every chart, budget alert, and expense forecast is computed strictly from your real recorded entries.
          </p>
        </div>

        <div style={{ color: "var(--text-muted)", fontSize: "12.5px" }}>
          Protected with PBKDF2/Salted password hashing & revocable session tokens.
        </div>
      </div>

      <div className="auth-card-wrap">
        <div className="auth-card">
          <h2 style={{ fontSize: "22px", marginBottom: "6px" }}>Create your account</h2>
          <p style={{ color: "var(--text-secondary)", fontSize: "13.5px", marginBottom: "22px" }}>
            Start tracking income, expenses, budgets, and goals.
          </p>

          <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
            <div className="form-group">
              <label className="form-label" htmlFor="reg-name">Full Name</label>
              <div style={{ position: "relative" }}>
                <User size={15} style={{ position: "absolute", left: 12, top: "50%", transform: "translateY(-50%)", color: "var(--text-muted)" }} />
                <input
                  id="reg-name"
                  type="text"
                  className="form-control"
                  style={{ paddingLeft: "36px" }}
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Alex Mercer"
                  required
                />
              </div>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="reg-email">Email Address</label>
              <div style={{ position: "relative" }}>
                <Mail size={15} style={{ position: "absolute", left: 12, top: "50%", transform: "translateY(-50%)", color: "var(--text-muted)" }} />
                <input
                  id="reg-email"
                  type="email"
                  className="form-control"
                  style={{ paddingLeft: "36px" }}
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="alex@domain.com"
                  required
                />
              </div>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="reg-password">Password</label>
              <div style={{ position: "relative" }}>
                <Lock size={15} style={{ position: "absolute", left: 12, top: "50%", transform: "translateY(-50%)", color: "var(--text-muted)" }} />
                <input
                  id="reg-password"
                  type="password"
                  className="form-control"
                  style={{ paddingLeft: "36px" }}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Min 8 chars, upper/lower/number"
                  required
                />
              </div>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="reg-confirm">Confirm Password</label>
              <div style={{ position: "relative" }}>
                <Lock size={15} style={{ position: "absolute", left: 12, top: "50%", transform: "translateY(-50%)", color: "var(--text-muted)" }} />
                <input
                  id="reg-confirm"
                  type="password"
                  className="form-control"
                  style={{ paddingLeft: "36px" }}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="Re-enter password"
                  required
                />
              </div>
            </div>

            {error ? <div className="alert-box danger">{error}</div> : null}

            <button type="submit" className="btn btn-primary" style={{ width: "100%", padding: "11px" }} disabled={submitting}>
              {submitting ? "Creating account..." : "Create Account"}
            </button>
          </form>

          <p style={{ marginTop: "20px", textAlign: "center", color: "var(--text-secondary)", fontSize: "13px" }}>
            Already have an account? <Link to="/login">Sign in</Link>
          </p>
        </div>
      </div>
    </div>
  );
}
