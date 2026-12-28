# SpendWise — Developer Onboarding & Architecture Guide

## 1. Architecture Overview

SpendWise follows a clean separation between a **Python Flask REST API** (`backend/`) and a **React + Vite SPA** (`frontend/`):

- **Database**: SQLAlchemy 2.0 ORM with SQLite (`spendwise.db`) for local development and migration-ready schema (`database/schema.sql`, `Flask-Migrate`).
- **Authentication**: Salted PBKDF2 password hashing (`werkzeug.security`), HS256 JWTs (`PyJWT`), and DB-backed revocable `UserSession` records.
- **Role-Based Access Control**: `@login_required` and `@admin_required` decorators in `backend/utils/auth_decorators.py`.
- **Services Layer**: Pure business logic in `backend/services/` (`finance_calc.py`, `forecast_service.py`, `notification_service.py`, `report_service.py`, `backup_service.py`).
- **Frontend**: Modular React 18 components, `AuthContext` & `ToastContext`, Recharts visualizations, and strict Charcoal / Forest Green / Emerald / Muted Gold / Warm Cream CSS tokens (`frontend/src/styles/tokens.css`).

---

## 2. Adding a New Backend Module

1. Define SQLAlchemy models in `backend/models/<module>.py` and export them in `backend/models/__init__.py`.
2. Implement pure business logic in `backend/services/<module>_service.py`.
3. Create a Flask Blueprint in `backend/routes/<module>.py` protected by `@login_required` (and `@admin_required` if admin-only), and register it in `ALL_BLUEPRINTS` inside `backend/routes/__init__.py`.
4. Always scope queries by `g.current_user.id` to enforce strict cross-user data isolation.
5. Add pytest coverage in `backend/tests/test_<module>.py`.

---

## 3. Adding a New Frontend Page

1. Create `frontend/src/pages/<Feature>Page.jsx` using `apiRequest` from `services/api.js` and `formatCurrency` / `formatDate` from `utils/format.js`.
2. Register the `<Route>` inside `<ProtectedRoute>` in `frontend/src/App.jsx`.
3. Add a navigation link in `frontend/src/components/Layout.jsx`.
4. Verify zero blue/white color leaks and run `npm --prefix frontend run build`.

---

## 4. Quality Gates Before Opening a PR

```cmd
.\backend\.venv\Scripts\pytest.exe -v backend\tests
npm --prefix frontend run build
```

Both commands must pass with **0 failures** and **0 build errors** before pushing a feature branch.
