import React from "react";

export default function StatCard({ title, value, subtitle, icon: Icon, tone = "emerald" }) {
  return (
    <div className="stat-card">
      <div className="stat-top">
        <span>{title}</span>
        {Icon ? (
          <div className={`stat-icon-wrap ${tone}`}>
            <Icon size={17} />
          </div>
        ) : null}
      </div>
      <div className="stat-value">{value}</div>
      {subtitle ? <div className="stat-foot">{subtitle}</div> : null}
    </div>
  );
}
