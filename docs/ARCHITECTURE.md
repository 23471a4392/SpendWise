# SpendWise System Architecture

## Overview
SpendWise is a modular full-stack personal finance platform built with:
- **Frontend:** React 18 + Vite + Recharts + Lucide Icons (`frontend/src/`)
- **Backend:** Python 3.12 + Flask REST API (`backend/`)
- **Persistence:** SQLAlchemy ORM over SQLite (local dev) with migration-ready relational schema (`backend/models/`)
- **Authentication & RBAC:** Password hashing via Werkzeug, token-backed server-side sessions (`UserSession`), route decorators (`@login_required`, `@admin_required`), and strict per-user `user_id` isolation across every query.

## Module Layout
- `backend/models/`: Relational models (`User`, `Category`, `IncomeSource`, `Transaction`, `Budget`, `SavingsGoal`, `GoalContribution`, `RecurringPayment`, `Loan`, `LoanPayment`, `InvestmentHolding`, `InvestmentTransaction`, `Notification`, `AppSetting`, `AuditLog`).
- `backend/routes/`: Feature blueprints registered via `ALL_BLUEPRINTS` in `backend/routes/__init__.py`.
- `backend/services/`: Domain services (`auth_service`, `backup_service`, `finance_calc`, `forecast_service`, `notification_service`, `report_service`, `seed_service`).
- `backend/utils/`: Auth decorators and input validators.
- `backend/tests/`: Pytest integration and domain test suites.
- `frontend/src/pages/`: Feature pages covering Dashboard, Transactions, Income, Expenses, Budgets, Predictions, Goals, Recurring, Debts, Investments, Analytics, Calendar, Notifications, Settings, and Admin.
- `frontend/src/components/`: Reusable modals, layout, KPI cards, chart tooltips, and protected routes.

## Data Integrity & Security Rules
- Passwords are never stored in plain text.
- Every mutable user resource validates ownership (`user_id == g.current_user.id`).
- Admin endpoints enforce role verification server-side via `@admin_required`.
- Uploaded receipts are extension-checked, size-limited (5 MB), and stored with UUID filenames.
