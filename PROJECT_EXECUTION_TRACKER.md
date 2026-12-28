# SpendWise — Project Execution Tracker

**Repository:** https://github.com/23471a4392/SpendWise  
**Default Branch:** `main`  
**Stack:** Python 3.12 (Flask, SQLAlchemy, SQLite, ReportLab, pytest) + React 18 (Vite, Recharts, Lucide)

---

## Verified Metrics Snapshot

| Metric | Initial Baseline (`main`) | Current Verified (`main` + open PRs) | Target | Remaining Gap |
| --- | --- | --- | --- | --- |
| **Source LOC (`scc.exe`)** | 11,722 | 12,179 *(incl. PR #1)* | 50,000+ | 37,821+ |
| **Commits on `main`** | 9 | 12 | 100+ | 88 |
| **Feature Branch Commits (Open PRs)** | 0 | 3 (`feature/bank-statement-importer`) | — | — |
| **GitHub Pull Requests** | 0 | 1 (`OPEN`, 0 merged) | 100+ | 99 |
| **Backend Pytest Suite** | 6 passed | 8 passed | Passing | — |
| **Frontend Production Build** | 0 errors | 0 errors (`vite build`) | Passing | — |

---

## Completed Pull Requests

| PR | Branch | Title | Status | Tests |
| --- | --- | --- | --- | --- |
| **#1** | `feature/bank-statement-importer` | `feat: add CSV bank statement importer with auto-categorization and duplicate detection` | `OPEN` | 8/8 pytest + `vite build` |

---

## Upcoming Engineering Roadmap

1. **Tax & Deduction Estimator (`feature/tax-deduction-estimator`)**: Taxable income summary, deductible category tagging, effective tax rate, and quarterly estimate API + UI + tests.
2. **Split Expenses & Shared Bills (`feature/split-expenses`)**: Group bill splitting, participant balances, and settlement ledger API + UI + tests.
3. **Multi-Currency FX Ledger (`feature/multi-currency-fx`)**: Exchange rate conversion service and multi-currency reporting.
4. **Expanded Service Unit & Edge-Case Tests (`test/services-coverage`)**: Dedicated tests for `forecast_service`, `notification_service`, and `backup_service`.
5. **API Reference & Deployment Guide (`docs/api-reference`)**: OpenAPI/REST endpoint documentation and production deployment checklist.

---

## Current Blockers & Notes

- **Target Scale**: Reaching 100+ genuine PRs, 100+ commits, and 50,000+ non-duplicated LOC requires sustained multi-session feature development and cannot be fabricated via artificial micro-commits or duplicated code.
- **Collaborators**: `@Radhika-Thiriveedhi` has a pending collaborator invitation (`write` permission) on `23471a4392/SpendWise`.
