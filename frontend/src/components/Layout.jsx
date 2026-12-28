import React, { useEffect, useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  Activity,
  ArrowLeftRight,
  Bell,
  BrainCircuit,
  CalendarDays,
  CreditCard,
  Landmark,
  LayoutDashboard,
  LogOut,
  Menu,
  PieChart,
  PiggyBank,
  Repeat,
  Search,
  Settings,
  ShieldCheck,
  TrendingDown,
  TrendingUp,
  Wallet,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import GlobalSearchModal from "./GlobalSearchModal";

export default function Layout({ children }) {
  const { user, unreadCount, platformNotice, logout } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    const onKeyDown = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setSearchOpen((prev) => !prev);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const navSections = [
    {
      label: "Overview",
      items: [
        { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
        { to: "/transactions", label: "Transactions", icon: ArrowLeftRight },
        { to: "/income", label: "Income", icon: TrendingUp },
        { to: "/expenses", label: "Expenses", icon: TrendingDown },
      ],
    },
    {
      label: "Planning & Wealth",
      items: [
        { to: "/budgets", label: "Smart Budgets", icon: Wallet },
        { to: "/predictions", label: "AI Predictions", icon: BrainCircuit },
        { to: "/goals", label: "Savings Goals", icon: PiggyBank },
        { to: "/recurring", label: "Recurring Bills", icon: Repeat },
        { to: "/debts", label: "Debt & EMI", icon: CreditCard },
        { to: "/investments", label: "Investments", icon: Landmark },
      ],
    },
    {
      label: "Insights & System",
      items: [
        { to: "/analytics", label: "Analytics & Reports", icon: PieChart },
        { to: "/calendar", label: "Financial Calendar", icon: CalendarDays },
        {
          to: "/notifications",
          label: "Notifications",
          icon: Bell,
          badge: unreadCount > 0 ? unreadCount : null,
        },
        { to: "/settings", label: "Settings", icon: Settings },
      ],
    },
  ];

  if (user?.role === "admin") {
    navSections.push({
      label: "Administration",
      items: [{ to: "/admin", label: "Admin Panel", icon: ShieldCheck }],
    });
  }

  const initials = (user?.full_name || "SW")
    .split(" ")
    .map((p) => p[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  return (
    <div className="app-shell">
      <aside className={`sidebar ${sidebarOpen ? "open" : ""}`}>
        <div className="sidebar-header">
          <div className="brand-mark">
            <div className="brand-icon">
              <Activity size={20} />
            </div>
            <div>
              <div className="brand-title serif-brand">SpendWise</div>
              <div className="brand-sub">Wealth Intelligence</div>
            </div>
          </div>
          <button
            type="button"
            className="btn-icon mobile-menu-btn"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close navigation"
          >
            <X size={18} />
          </button>
        </div>

        <nav className="sidebar-nav">
          {navSections.map((section) => (
            <div key={section.label}>
              <div className="nav-section-label">{section.label}</div>
              {section.items.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
                    onClick={() => setSidebarOpen(false)}
                  >
                    <Icon size={17} />
                    <span>{item.label}</span>
                    {item.badge ? <span className="nav-badge">{item.badge}</span> : null}
                  </NavLink>
                );
              })}
            </div>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div style={{ display: "flex", alignItems: "center", gap: "10px", marginBottom: "10px" }}>
            <div
              style={{
                width: 36,
                height: 36,
                borderRadius: "10px",
                background: "var(--accent-gold-dim)",
                border: "1px solid var(--accent-gold-muted)",
                color: "var(--accent-gold)",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                fontWeight: 700,
                fontSize: "13px",
              }}
            >
              {initials}
            </div>
            <div style={{ minWidth: 0, flex: 1 }}>
              <div
                style={{
                  fontWeight: 600,
                  fontSize: "13px",
                  whiteSpace: "nowrap",
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                }}
              >
                {user?.full_name}
              </div>
              <div style={{ fontSize: "11.5px", color: "var(--text-muted)" }}>
                {user?.role === "admin" ? "Administrator" : "Personal Account"} · {user?.currency}
              </div>
            </div>
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            style={{ width: "100%" }}
            onClick={handleLogout}
          >
            <LogOut size={15} />
            Sign Out
          </button>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button
              type="button"
              className="btn-icon mobile-menu-btn"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation"
            >
              <Menu size={18} />
            </button>
            <span style={{ color: "var(--text-secondary)", fontSize: "13px" }}>
              Welcome back, <strong style={{ color: "var(--text-primary)" }}>{user?.full_name}</strong>
            </span>
          </div>

          <div className="topbar-right">
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setSearchOpen(true)}
              aria-label="Global search"
            >
              <Search size={14} color="var(--accent-emerald)" />
              <span>Search</span>
              <span className="badge badge-muted">Ctrl+K</span>
            </button>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => navigate("/notifications")}
            >
              <Bell size={15} color="var(--accent-gold)" />
              <span>Alerts</span>
              {unreadCount > 0 ? <span className="badge badge-gold">{unreadCount}</span> : null}
            </button>
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={() => navigate("/transactions?new=1")}
            >
              + Add Transaction
            </button>
          </div>
        </header>

        {platformNotice ? (
          <div style={{ padding: "12px 28px 0" }}>
            <div className="alert-box">
              <strong style={{ color: "var(--accent-gold)" }}>Notice:</strong>
              <span>{platformNotice}</span>
            </div>
          </div>
        ) : null}

        <main className="page-container">{children}</main>
      </div>
      <GlobalSearchModal open={searchOpen} onClose={() => setSearchOpen(false)} />
    </div>
  );
}
