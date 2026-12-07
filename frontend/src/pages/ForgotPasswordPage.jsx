import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { KeyRound, Mail } from "lucide-react";
import { apiRequest } from "../services/api";
import { useToast } from "../context/ToastContext";

export default function ForgotPasswordPage() {
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [step, setStep] = useState("request"); // request | reset
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [generatedTokenNotice, setGeneratedTokenNotice] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleRequestToken = async (e) => {
    e.preventDefault();
    if (submitting) return;
    setError("");
    setSubmitting(true);
    try {
      const res = await apiRequest("/auth/forgot-password", {
        method: "POST",
        body: { email: email.trim() },
      });
      if (res.reset_token) {
        setGeneratedTokenNotice(res.reset_token);
        setToken(res.reset_token);
      }
      showToast(res.message || "Reset instructions generated.");
      setStep("reset");
    } catch (err) {
      setError(err.message || "Unable to process request.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleResetPassword = async (e) => {
    e.preventDefault();
    if (submitting) return;
    setError("");
    setSubmitting(true);
    try {
      const res = await apiRequest("/auth/reset-password", {
        method: "POST",
        body: {
          email: email.trim(),
          token: token.trim(),
          new_password: newPassword,
        },
      });
      showToast(res.message || "Password updated.");
      navigate("/login");
    } catch (err) {
      setError(err.message || "Failed to reset password.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      style={{
        minHeight: "100vh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: "24px",
        background: "radial-gradient(circle at top, rgba(16, 38, 28, 0.7), transparent 55%), var(--bg-primary)",
      }}
    >
      <div className="auth-card">
        <div style={{ display: "flex", alignItems: "center", gap: "10px", marginBottom: "14px" }}>
          <div className="stat-icon-wrap gold">
            <KeyRound size={18} />
          </div>
          <div>
            <h2 style={{ fontSize: "20px" }}>Reset Password</h2>
            <p style={{ fontSize: "12.5px", color: "var(--text-secondary)" }}>
              {step === "request" ? "Request a secure 30-minute reset token" : "Enter your token and new password"}
            </p>
          </div>
        </div>

        {step === "request" ? (
          <form onSubmit={handleRequestToken} style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
            <div className="form-group">
              <label className="form-label" htmlFor="fp-email">Account Email</label>
              <div style={{ position: "relative" }}>
                <Mail size={15} style={{ position: "absolute", left: 12, top: "50%", transform: "translateY(-50%)", color: "var(--text-muted)" }} />
                <input
                  id="fp-email"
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
            {error ? <div className="alert-box danger">{error}</div> : null}
            <button type="submit" className="btn btn-gold" disabled={submitting}>
              {submitting ? "Generating..." : "Generate Reset Token"}
            </button>
          </form>
        ) : (
          <form onSubmit={handleResetPassword} style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
            {generatedTokenNotice ? (
              <div className="alert-box success" style={{ flexDirection: "column", gap: "4px" }}>
                <strong>Local Reset Token Issued:</strong>
                <code className="mono" style={{ fontSize: "12px", wordBreak: "break-all" }}>
                  {generatedTokenNotice}
                </code>
              </div>
            ) : null}

            <div className="form-group">
              <label className="form-label" htmlFor="rp-token">Reset Token</label>
              <input
                id="rp-token"
                type="text"
                className="form-control mono"
                value={token}
                onChange={(e) => setToken(e.target.value)}
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="rp-password">New Password</label>
              <input
                id="rp-password"
                type="password"
                className="form-control"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="Min 8 chars, upper/lower/number"
                required
              />
            </div>

            {error ? <div className="alert-box danger">{error}</div> : null}

            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? "Updating..." : "Confirm New Password"}
            </button>
          </form>
        )}

        <p style={{ marginTop: "18px", textAlign: "center", fontSize: "13px", color: "var(--text-secondary)" }}>
          Remembered your password? <Link to="/login">Back to Sign In</Link>
        </p>
      </div>
    </div>
  );
}
