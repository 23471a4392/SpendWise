# SpendWise — REST API Reference

Base URL (local development): `http://127.0.0.1:5000/api`

All protected endpoints require `Authorization: Bearer <token>` returned from `/api/auth/register` or `/api/auth/login`.

---

## Health
- `GET /api/health` — Service health status (`{"status": "ok", "service": "SpendWise API"}`).

## Authentication (`/api/auth`)
- `POST /api/auth/register` — Register a new user account.
- `POST /api/auth/login` — Authenticate and issue a DB-backed JWT session token.
- `POST /api/auth/logout` — Revoke current session token.
- `GET /api/auth/me` — Retrieve authenticated user profile and active sessions.
- `DELETE /api/auth/sessions/<session_id>` — Revoke a specific active session.
- `POST /api/auth/forgot-password` — Generate a 30-minute password reset token.
- `POST /api/auth/reset-password` — Reset password using token and revoke active sessions.

## Dashboard & Transactions
- `GET /api/dashboard` — Real-time KPIs, 6-month trends, category breakdown, recent transactions, upcoming payments, and goal progress.
- `GET /api/transactions` — Paginated ledger with `type`, `category`, `payment_method`, `start_date`, `end_date`, `search`, `sort_by`, and `sort_dir`.
- `POST /api/transactions` — Create income/expense transaction (supports `multipart/form-data` receipt upload).
- `PUT /api/transactions/<tx_id>` — Update transaction or replace/remove receipt.
- `DELETE /api/transactions/<tx_id>` — Delete transaction and associated receipt file.
- `GET /api/transactions/<tx_id>/receipt` — Stream receipt attachment for authorized owner.

## Categories, Income, Expenses & Budgets
- `GET /api/categories`, `POST /api/categories`, `PUT /api/categories/<id>`, `DELETE /api/categories/<id>`
- `GET /api/income/summary`, `POST /api/income/sources`, `PUT /api/income/sources/<id>`, `DELETE /api/income/sources/<id>`
- `GET /api/expenses/summary?month=&year=` — Monthly category analysis, payment methods, daily series, and anomaly detection.
- `GET /api/budgets?month=&year=`, `POST /api/budgets`, `PUT /api/budgets/<id>`, `DELETE /api/budgets/<id>`

## AI Predictions, Goals, Recurring & Debts
- `GET /api/predictions` — Statistical forecast (70% WMA + 30% linear regression), confidence score, spending patterns, anomalies, and savings tips.
- `GET /api/goals`, `POST /api/goals`, `PUT /api/goals/<id>`, `DELETE /api/goals/<id>`, `POST /api/goals/<id>/contribute`
- `GET /api/recurring`, `POST /api/recurring`, `PUT /api/recurring/<id>`, `DELETE /api/recurring/<id>`, `POST /api/recurring/<id>/pay`
- `GET /api/debts`, `POST /api/debts`, `PUT /api/debts/<id>`, `DELETE /api/debts/<id>`, `POST /api/debts/<id>/pay`

## Analytics, Calendar, Notifications, Settings & Admin
- `GET /api/analytics?granularity=daily|weekly|monthly|annual&start_date=&end_date=`
- `GET /api/analytics/export/csv` — Download filtered transactions CSV.
- `GET /api/analytics/export/pdf` — Download executive ReportLab PDF report.
- `GET /api/calendar?month=&year=` — Daily cashflow and scheduled payments.
- `GET /api/notifications`, `POST /api/notifications/<id>/read`, `POST /api/notifications/read-all`, `DELETE /api/notifications/<id>`
- `PUT /api/settings/profile`, `POST /api/settings/password`, `GET /api/settings/backup`, `POST /api/settings/restore`, `DELETE /api/settings/account`
- `GET /api/admin/overview`, `GET /api/admin/users`, `PATCH /api/admin/users/<id>`, `GET/POST/PUT/DELETE /api/admin/categories`, `GET/PUT /api/admin/settings`

## Investments & Net Worth (`/api/investments`)
- `GET /api/investments`, `POST /api/investments`, `PUT /api/investments/<id>`, `DELETE /api/investments/<id>`, `POST /api/investments/<id>/trade`
