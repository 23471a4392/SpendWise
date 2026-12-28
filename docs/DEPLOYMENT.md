# SpendWise Deployment & Operations Guide

## Local Development (Windows CMD / PowerShell)

### Backend
```cmd
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
API starts on `http://localhost:5000` (health probe: `GET /api/health`).

### Frontend
```cmd
cd frontend
npm install
npm run dev
```
UI starts on `http://localhost:5173`.

## Verification & Tests
```cmd
backend\.venv\Scripts\pytest.exe -v backend\tests
npm --prefix frontend run build
```

## Production Environment Variables
Configure via environment (never commit `.env` files):
- `SECRET_KEY` — Strong random signing secret (required).
- `DATABASE_URL` — SQLAlchemy connection string (PostgreSQL recommended in production).
- `CORS_ORIGINS` — Comma-separated allowed frontend origins.
- `PORT` — HTTP bind port (default `5000`).
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` — Optional email digest relay settings.

## Backup & Recovery
- Export user backups via `GET /api/settings/backup`.
- Restore backups via `POST /api/settings/restore`.
- In production, schedule automated database snapshots and persistent volume backups for `backend/uploads/`.
