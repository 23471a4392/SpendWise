import json
import logging
import time
from flask import g, jsonify, request
from sqlalchemy import text
from extensions import db

logger = logging.getLogger("spendwise.monitor")
_BOOT_TIME = time.time()


def register_monitoring(app):
    @app.before_request
    def _mark_request_start():
        g._req_started_at = time.perf_counter()

    @app.after_request
    def _log_request(response):
        started = getattr(g, "_req_started_at", None)
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2) if started is not None else 0.0
        response.headers["X-Process-Time-Ms"] = str(elapsed_ms)
        if request.path.startswith("/api/"):
            logger.info(
                json.dumps({
                    "method": request.method,
                    "path": request.path,
                    "status": response.status_code,
                    "duration_ms": elapsed_ms,
                })
            )
        return response

    @app.get("/api/health/ready")
    def readiness_probe():
        t0 = time.perf_counter()
        try:
            db.session.execute(text("SELECT 1"))
            db_ok = True
        except Exception:
            db_ok = False
        db_ms = round((time.perf_counter() - t0) * 1000, 2)
        payload = {
            "status": "ready" if db_ok else "degraded",
            "database": "ok" if db_ok else "unreachable",
            "db_latency_ms": db_ms,
            "uptime_seconds": round(time.time() - _BOOT_TIME, 1),
        }
        return jsonify(payload), (200 if db_ok else 503)
