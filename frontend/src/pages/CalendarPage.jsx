import React, { useCallback, useEffect, useState } from "react";
import { ChevronLeft, ChevronRight, Download } from "lucide-react";
import { apiDownload, apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate, formatMonthYear } from "../utils/format";

const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

export default function CalendarPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const now = new Date();
  const [month, setMonth] = useState(now.getMonth() + 1);
  const [year, setYear] = useState(now.getFullYear());
  const [calData, setCalData] = useState(null);
  const [selectedDay, setSelectedDay] = useState(null);
  const [loading, setLoading] = useState(true);

  const currency = user?.currency || "USD";
  const dateFormat = user?.date_format || "YYYY-MM-DD";

  const loadCalendar = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiRequest(`/calendar?month=${month}&year=${year}`);
      setCalData(res);
      const todayStr = new Date().toISOString().slice(0, 10);
      const matchToday = res.days?.find((d) => d.date === todayStr);
      const firstActive = res.days?.find((d) => d.transactions.length || d.upcoming_payments.length);
      setSelectedDay(matchToday || firstActive || res.days?.[0] || null);
    } catch (err) {
      showToast(err.message || "Failed to load calendar.", "error");
    } finally {
      setLoading(false);
    }
  }, [month, year, showToast]);

  useEffect(() => {
    loadCalendar();
  }, [loadCalendar]);

  const prevMonth = () => {
    if (month === 1) {
      setMonth(12);
      setYear((y) => y - 1);
    } else {
      setMonth((m) => m - 1);
    }
  };

  const nextMonth = () => {
    if (month === 12) {
      setMonth(1);
      setYear((y) => y + 1);
    } else {
      setMonth((m) => m + 1);
    }
  };

  const emptyPrefix = Array.from({ length: calData?.first_weekday || 0 }, (_, idx) => idx);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Financial Calendar</h1>
          <p className="page-subtitle">
            Inspect daily income, expenses, and scheduled due payments across every month.
          </p>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
          <button type="button" className="btn-icon" onClick={prevMonth} aria-label="Previous month">
            <ChevronLeft size={18} />
          </button>
          <span style={{ fontWeight: 700, minWidth: 145, textAlign: "center", fontSize: "15px" }}>
            {formatMonthYear(month, year)}
          </span>
          <button type="button" className="btn-icon" onClick={nextMonth} aria-label="Next month">
            <ChevronRight size={18} />
          </button>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => {
              const t = new Date();
              setMonth(t.getMonth() + 1);
              setYear(t.getFullYear());
            }}
          >
            Today
          </button>
          <button
            type="button"
            className="btn btn-gold btn-sm"
            onClick={() => apiDownload("/calendar/export.ics", "spendwise_financial_calendar.ics").catch((err) => showToast(err.message || "Export failed.", "error"))}
          >
            <Download size={14} /> Export .ics
          </button>
        </div>
      </div>

      {loading ? (
        <div className="card">Loading calendar...</div>
      ) : (
        <div className="grid-asymmetric">
          <div className="card">
            <div className="calendar-grid" style={{ marginBottom: "8px" }}>
              {WEEKDAYS.map((wd) => (
                <div key={wd} style={{ textAlign: "center", fontSize: "11.5px", fontWeight: 600, color: "var(--text-muted)", paddingBottom: "4px" }}>
                  {wd}
                </div>
              ))}
            </div>

            <div className="calendar-grid">
              {emptyPrefix.map((i) => (
                <div key={`empty-${i}`} className="calendar-cell empty" />
              ))}
              {(calData?.days || []).map((dayObj) => {
                const isSelected = selectedDay?.date === dayObj.date;
                const hasUpcoming = dayObj.upcoming_payments.length > 0;
                return (
                  <div
                    key={dayObj.date}
                    className={`calendar-cell ${isSelected ? "selected" : ""}`}
                    onClick={() => setSelectedDay(dayObj)}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                      <span className="mono" style={{ fontWeight: 700, fontSize: "12.5px" }}>{dayObj.day}</span>
                      {hasUpcoming ? (
                        <span
                          style={{
                            width: 7,
                            height: 7,
                            borderRadius: "999px",
                            background: "var(--accent-gold)",
                          }}
                          title="Scheduled payment due"
                        />
                      ) : null}
                    </div>
                    <div style={{ display: "flex", flexDirection: "column", gap: "2px", fontSize: "10.5px" }}>
                      {dayObj.income > 0 ? (
                        <span className="mono" style={{ color: "var(--accent-emerald-bright)" }}>
                          +{formatCurrency(dayObj.income, currency)}
                        </span>
                      ) : null}
                      {dayObj.expense > 0 ? (
                        <span className="mono" style={{ color: "var(--accent-coral)" }}>
                          -{formatCurrency(dayObj.expense, currency)}
                        </span>
                      ) : null}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="card">
            <div className="card-header">
              <h3 className="card-title">
                Activity on {selectedDay ? formatDate(selectedDay.date, dateFormat) : "Selected Day"}
              </h3>
            </div>
            {selectedDay ? (
              <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
                <div style={{ display: "flex", justifyContent: "space-between", padding: "10px 12px", borderRadius: "10px", background: "var(--bg-elevated)" }}>
                  <span>Day Income: <strong className="mono" style={{ color: "var(--accent-emerald-bright)" }}>{formatCurrency(selectedDay.income, currency)}</strong></span>
                  <span>Day Expense: <strong className="mono" style={{ color: "var(--accent-coral)" }}>{formatCurrency(selectedDay.expense, currency)}</strong></span>
                </div>

                <div>
                  <h4 style={{ fontSize: "13px", color: "var(--accent-gold)", marginBottom: "8px" }}>
                    Scheduled / Due Payments ({selectedDay.upcoming_payments.length})
                  </h4>
                  {selectedDay.upcoming_payments.length ? (
                    <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
                      {selectedDay.upcoming_payments.map((p) => (
                        <div key={p.id} className="alert-box" style={{ justifyContent: "space-between", padding: "9px 12px" }}>
                          <div>
                            <strong>{p.title}</strong>
                            <div style={{ fontSize: "11.5px", color: "var(--text-muted)" }}>{p.category}</div>
                          </div>
                          <strong className="mono" style={{ color: "var(--accent-gold)" }}>{formatCurrency(p.amount, currency)}</strong>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p style={{ fontSize: "12.5px", color: "var(--text-muted)" }}>No bills or EMIs due on this day.</p>
                  )}
                </div>

                <div>
                  <h4 style={{ fontSize: "13px", color: "var(--text-secondary)", marginBottom: "8px" }}>
                    Recorded Transactions ({selectedDay.transactions.length})
                  </h4>
                  {selectedDay.transactions.length ? (
                    <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
                      {selectedDay.transactions.map((tx) => (
                        <div
                          key={tx.id}
                          style={{
                            display: "flex",
                            justifyContent: "space-between",
                            padding: "10px 12px",
                            borderRadius: "10px",
                            background: "var(--bg-elevated)",
                            border: "1px solid var(--border-muted)",
                          }}
                        >
                          <div>
                            <div style={{ fontWeight: 600 }}>{tx.description || tx.category}</div>
                            <div style={{ fontSize: "11.5px", color: "var(--text-muted)" }}>{tx.category} · {tx.payment_method}</div>
                          </div>
                          <strong className="mono" style={{ color: tx.type === "income" ? "var(--accent-emerald-bright)" : "var(--accent-coral)" }}>
                            {tx.type === "income" ? "+" : "-"}
                            {formatCurrency(tx.amount, currency)}
                          </strong>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p style={{ fontSize: "12.5px", color: "var(--text-muted)" }}>No transactions recorded on this date.</p>
                  )}
                </div>
              </div>
            ) : null}
          </div>
        </div>
      )}
    </div>
  );
}
