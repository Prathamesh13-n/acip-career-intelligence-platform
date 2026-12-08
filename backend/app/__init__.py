import json
import logging
import os
from collections import Counter
from pathlib import Path
from threading import Lock
from time import perf_counter, process_time

from flask import Flask, Response, g, jsonify, request, send_from_directory
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .database import sqlite_url
from .models import User, db


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("ACIP_SECRET_KEY") or os.urandom(32),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL"),
        SQLALCHEMY_ENGINE_OPTIONS={"pool_pre_ping": True},
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("ACIP_SECURE_COOKIE") == "1",
        MAX_CONTENT_LENGTH=5 * 1024 * 1024,
        ACIP_MINIO_ENDPOINT=os.getenv("ACIP_MINIO_ENDPOINT"),
        ACIP_MINIO_ACCESS_KEY=os.getenv("ACIP_MINIO_ACCESS_KEY"),
        ACIP_MINIO_SECRET_KEY=os.getenv("ACIP_MINIO_SECRET_KEY"),
        ACIP_MINIO_TLS=os.getenv("ACIP_MINIO_TLS") == "1",
        ACIP_BUCKET=os.getenv("ACIP_BUCKET", "acip-files"),
    )
    if config:
        app.config.update(config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    if not app.config["SQLALCHEMY_DATABASE_URI"]:
        app.config["SQLALCHEMY_DATABASE_URI"] = sqlite_url(app.instance_path)
    db.init_app(app)
    from .migrations import upgrade
    from .routes import api
    from .services.login_log import masked_account
    from .services.storage import ObjectStore, StorageUnavailable

    app.register_blueprint(api, url_prefix="/api")

    @app.cli.command("users-summary")
    def users_summary():
        accounts = [masked_account(user) for user in User.query.order_by(User.name, User.email)]
        print(json.dumps({"registered_accounts": len(accounts), "accounts": accounts}, indent=2))

    app.extensions["acip_storage"] = ObjectStore(
        app.config, Path(app.config.get("ACIP_FILE_DIRECTORY", Path(app.instance_path) / "files"))
    )

    @app.errorhandler(StorageUnavailable)
    def storage_unavailable(error):
        app.logger.warning("Object storage operation failed", exc_info=error)
        return jsonify(error=str(error)), 503
    request_counts = Counter()
    request_times = Counter()
    metrics_lock = Lock()

    @app.before_request
    def check_origin():
        g.started = perf_counter()
        origin = request.headers.get("Origin")
        if request.method in {"POST", "PUT", "PATCH", "DELETE"} and origin:
            allowed = os.getenv("ACIP_PUBLIC_ORIGIN", request.host_url.rstrip("/"))
            if origin != allowed:
                return jsonify(error="Request origin is not allowed."), 403

    @app.after_request
    def record_request(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        if request.path.startswith("/api/") and request.path not in {"/api/health", "/api/metrics"}:
            with metrics_lock:
                request_counts[response.status_code] += 1
                request_times[response.status_code] += perf_counter() - g.started
        return response

    @app.get("/api/health")
    def health():
        try:
            db.session.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return {"status": "database unavailable"}, 503
        return {"status": "ok"}

    @app.get("/api/metrics")
    def metrics():
        counters = ["# TYPE acip_http_requests_total counter"]
        durations = ["# TYPE acip_http_request_duration_seconds_sum counter"]
        with metrics_lock:
            for status, count in sorted(request_counts.items()):
                label = f'{{status="{status}"}}'
                counters.append(f"acip_http_requests_total{label} {count}")
                durations.append(f"acip_http_request_duration_seconds_sum{label} {request_times[status]:.6f}")
        runtime = ["# TYPE acip_process_cpu_seconds_total counter",
                   f"acip_process_cpu_seconds_total {process_time():.6f}"]
        proc_statm = Path("/proc/self/statm")
        if proc_statm.is_file():
            try:
                resident = int(proc_statm.read_text().split()[1]) * os.sysconf("SC_PAGE_SIZE")
                runtime.extend(("# TYPE acip_process_resident_memory_bytes gauge",
                                f"acip_process_resident_memory_bytes {resident}"))
            except (OSError, ValueError, IndexError):
                pass
        return Response("\n".join(counters + durations + runtime) + "\n", mimetype="text/plain")

    @app.errorhandler(413)
    def too_large(_):
        return jsonify(error="The upload exceeds the 5 MB request limit."), 413

    dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"

    @app.get("/")
    @app.get("/<path:path>")
    def frontend(path=""):
        if path.startswith("api/"):
            return jsonify(error="Endpoint not found."), 404
        if path.startswith("assets/"):
            return send_from_directory(dist, path)
        if not (dist / "index.html").exists():
            return "Build the frontend or run the React development server.", 503
        return send_from_directory(dist, "index.html")

    with app.app_context():
        upgrade()
    startup_log = logging.getLogger("gunicorn.error")
    if (dist / "index.html").is_file():
        startup_log.info("ACIP frontend ready at / (React)")
    else:
        startup_log.info("ACIP frontend build missing. Build React or start Vite for development.")
    startup_log.info("ACIP backend ready at /api (Flask). Health check: /api/health")
    return app
