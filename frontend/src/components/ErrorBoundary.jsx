import React from "react";

export default class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, message: "" };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, message: error?.message || "Unexpected rendering error." };
  }

  componentDidCatch(error) {
    // Keep console diagnostic minimal for local debugging without exposing secrets.
    if (error) {
      // eslint-disable-next-line no-console
      console.error("SpendWise UI ErrorBoundary caught:", error.message);
    }
  }

  render() {
    if (this.state.hasError) {
      return (
        <div
          style={{
            minHeight: "100vh",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            padding: "24px",
            background: "#121513",
            color: "#F4F1EA",
          }}
        >
          <div className="card" style={{ maxWidth: 460, width: "100%", textAlign: "center", borderColor: "rgba(212,175,55,0.45)" }}>
            <h2 style={{ marginBottom: "10px", color: "#D4AF37" }}>Something went wrong</h2>
            <p style={{ fontSize: "13.5px", color: "#B4BEB7", marginBottom: "18px" }}>
              {this.state.message}
            </p>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => window.location.reload()}
            >
              Reload SpendWise
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
