import test from "node:test";
import assert from "node:assert/strict";
import { CHART_COLORS, formatCurrency, formatDate, formatMonthYear, todayISO } from "./format.js";

test("formatCurrency formats USD, JPY, and handles invalid codes gracefully", () => {
  assert.equal(formatCurrency(1234.5, "USD"), "$1,234.50");
  assert.equal(formatCurrency(5000, "JPY"), "¥5,000");
  assert.equal(formatCurrency(0, "USD"), "$0.00");
  assert.equal(formatCurrency(42.5, "INVALID"), "$42.50");
});

test("formatDate supports all SpendWise date format preferences", () => {
  assert.equal(formatDate("2026-03-09", "YYYY-MM-DD"), "2026-03-09");
  assert.equal(formatDate("2026-03-09", "MM/DD/YYYY"), "03/09/2026");
  assert.equal(formatDate("2026-03-09", "DD/MM/YYYY"), "09/03/2026");
  assert.equal(formatDate("2026-03-09", "DD MMM YYYY"), "09 Mar 2026");
  assert.equal(formatDate("", "YYYY-MM-DD"), "—");
});

test("todayISO returns YYYY-MM-DD and formatMonthYear formats month names", () => {
  assert.match(todayISO(), /^\d{4}-\d{2}-\d{2}$/);
  assert.equal(formatMonthYear(1, 2026), "January 2026");
  assert.equal(formatMonthYear(12, 2026), "December 2026");
});

test("CHART_COLORS enforces SpendWise charcoal/emerald/gold palette without pure white or blue", () => {
  assert.ok(CHART_COLORS.length >= 6);
  for (const hex of CHART_COLORS) {
    assert.notEqual(hex.toUpperCase(), "#FFFFFF");
    assert.notEqual(hex.toUpperCase(), "#0000FF");
  }
});
