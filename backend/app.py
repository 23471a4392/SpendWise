import os
import time
from flask import Flask, g, jsonify
from flask_cors import CORS
from sqlalchemy import text
from config import Config
from extensions import db, migrate
from routes import ALL_BLUEPRINTS
from services.seed_service import seed_defaults


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    CORS(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=True,
    )

    for bp in ALL_BLUEPRINTS:
        app.register_blueprint(bp)

    start_time = time.monotonic()

    @app.before_request
    def _record_start_time():
        g._req_start = time.perf_counter()

    @app.after_request
    def _attach_timing_header(response):
        started = getattr(g, "_req_start", None)
        if started is not None:
            elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
            response.headers["X-Response-Time-Ms"] = str(elapsed_ms)
        return response

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "service": "SpendWise API"}), 200

    @app.get("/api/metrics")
    def runtime_metrics():
        db.session.execute(text("SELECT 1"))
        return jsonify({
            "status": "healthy",
            "database": "connected",
            "uptime_seconds": round(time.monotonic() - start_time, 2),
        }), 200

    @app.errorhandler(413)
    def request_entity_too_large(_err):
        return jsonify({"error": "Uploaded file exceeds maximum allowed size (5 MB)."}), 413

    with app.app_context():
        db.create_all()
        seed_defaults(app)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=True)
