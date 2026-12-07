# SpendWise — Smart Personal Finance & Expense Prediction Platform

SpendWise is a full-stack personal finance management, budgeting, debt amortization, and statistical expense forecasting platform built with **React + Vite** on the frontend and **Python Flask + SQLAlchemy + SQLite** on the backend.

---

## Key Features

- **Authentication & RBAC**: User registration, login/logout with revocable DB-backed JWT sessions, PBKDF2/Salted password hashing, two-step forgot/reset password workflow, active session management, and role-based access control (`user` / `admin`).
- **Financial Dashboard**: Real-time KPIs (Total Income, Total Expenses, Available Balance, Total Savings, Monthly Budget Utilization), 6-month Income vs Expense chart, Expense Category Breakdown, Monthly Savings Trajectory, Recent Transactions, Upcoming Payments, and Savings Goal Progress.
- **Transactions Ledger**: Full CRUD with Income/Expense types, Categories & Subcategories, Payment Methods, search, sorting, date & category filters, pagination, and secure Receipt Upload/Preview (PNG, JPG, WEBP, PDF).
- **Income & Expense Management**: Multiple income sources (Salary, Freelancing, Business, Investments, Other) with monthly comparisons; custom expense categories/subcategories, daily tracking, payment method breakdown, and leave-one-out statistical anomaly detection.
- **Smart Budget Planner**: Monthly category limits with remaining balance tracking, utilization percentage bars, and automatic Notification Center alerts at **75%**, **90%**, and **100%** thresholds.
- **AI Expense Prediction**: Transparent statistical forecasting model (70% Weighted Moving Average + 30% Linear Trend Regression) predicting next month's total and category-wise expenses, confidence scoring, spending patterns, unusual expense detection, and data-backed savings recommendations.
- **Savings Goals**: Goal creation, contribution ledger, progress visualization, and velocity-based estimated completion date projections.
- **Recurring Payments & Debt/EMI Manager**: Automated due-date tracking for rent, utilities, subscriptions, and loans; one-click "Mark Paid" ledger integration; exact loan EMI calculation and principal/interest amortization splits.
- **Analytics, Reports & Calendar**: Daily/Weekly/Monthly/Annual analytics, period-over-period category comparisons, savings rate, genuine **PDF** (ReportLab) and **CSV** report exports, and an interactive **Financial Calendar**.
- **Notification Center & Admin Panel**: Database-persisted alerts, plus a backend-enforced Admin Control Plane for user management, account suspension/activation, platform analytics, global categories, and application settings.
- **Settings & Portability**: Currency & date format preferences, palette themes, password change, active session revocation, full JSON backup & restore, and account deletion.

---

## Design System

- **Primary Background**: Charcoal / Deep Graphite (`#111513`, `#171C1A`)
- **Secondary Background**: Dark Forest Green (`#10261C`, `#0B1B14`)
- **Primary Accent**: Emerald Green (`#10B981`, `#34D399`)
- **Secondary Accent**: Muted Gold (`#D4AF37`, `#C5A059`)
- **Cards**: Dark Slate (`#1B221F`) / Warm Cream (`#EDE3D2`)
- **Text**: Warm Cream (`#F2EBE0`) / Light Grey (`#B4BEB7`)

---

## Project Structure

```text
beautiful-archimedes/
├── .env.example
├── .gitignore
├── README.md
├── database/
│   └── schema.sql                  # Relational SQLite/PostgreSQL-ready schema
├── backend/
│   ├── app.py                      # Flask application factory & entry point
│   ├── config.py                   # Environment & test configuration
│   ├── extensions.py               # SQLAlchemy & Flask-Migrate instances
│   ├── requirements.txt            # Python dependencies
│   ├── models/
│   │   ├── user.py                 # User, UserSession, PasswordResetToken
│   │   ├── finance.py              # Category, IncomeSource, Transaction, Budget, Goals, Recurring, Loans
│   │   └── system.py               # Notification, AppSetting, AuditLog
│   ├── routes/                     # Modular REST API blueprints
│   ├── services/                   # Business logic, forecasting, PDF/CSV reports, backup/restore, seeding
│   ├── utils/                      # Auth/RBAC decorators & validators
│   └── tests/                      # Pytest integration & unit test suite
└── frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.js              # Dev server & /api proxy to Flask
    └── src/
        ├── styles/                 # Design tokens, global resets, component styles
        ├── context/                # AuthContext, ToastContext
        ├── services/               # REST API client & file download helpers
        ├── utils/                  # Currency/date formatters & chart palette
        ├── components/             # Layout, ProtectedRoute, Modal, StatCard, ChartTooltip, TransactionModal
        └── pages/                  # 17 full-featured application pages
```

---

## Database Schema

The complete relational schema is documented in `database/schema.sql` and managed via SQLAlchemy / Flask-Migrate. Core tables include:
`users`, `user_sessions`, `password_reset_tokens`, `categories`, `income_sources`, `transactions`, `budgets`, `savings_goals`, `goal_contributions`, `recurring_payments`, `loans`, `loan_payments`, `notifications`, `app_settings`, and `audit_logs`.

---

## Installation & Setup (Windows CMD)

### 1. Clone & Configure Environment

```cmd
copy .env.example .env
```

*(Optional)* Edit `.env` to customize `SECRET_KEY`, `JWT_SECRET_KEY`, `ADMIN_EMAIL`, or `ADMIN_PASSWORD`.

### 2. Backend Setup (Windows CMD)

```cmd
cd backend
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
python app.py
```

The Flask API will start at `http://127.0.0.1:5000` (health check: `http://127.0.0.1:5000/api/health`).
On first startup, SpendWise automatically creates the SQLite database (`backend/spendwise.db`), seeds default system categories, and creates the configured admin account (default `admin@spendwise.local` / `Admin@SpendWise2026` if `SEED_DEMO_ADMIN=true`).

### 3. Frontend Setup (Windows CMD — New Terminal)

```cmd
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. Vite automatically proxies `/api/*` requests to `http://127.0.0.1:5000`.

---

## Running Tests (Windows CMD)

From the project root or `backend` directory:

```cmd
cd backend
.venv\Scripts\pytest.exe -v tests
```

The test suite covers:
- Authentication, password strength validation, session revocation, and forgot/reset password
- Transaction CRUD, multipart receipt upload/download, and cross-user data isolation
- Budget calculations and 75%/90%/100% threshold notifications
- Income summaries, expense anomaly detection, dashboard KPIs, and statistical forecasting
- Savings goals, recurring payments, loan EMI & amortization math, and financial calendar
- Genuine CSV & PDF report generation, JSON backup/restore, and backend Admin RBAC enforcement

### Production Frontend Build Verification

```cmd
cd frontend
npm run build
```
