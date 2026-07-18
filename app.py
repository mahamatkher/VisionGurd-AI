# ==================================================
# VisionGuard AI - Application Entry Point
# File: app.py
# FIX: initialize_database() now runs BEFORE any blueprint
#      imports so no module-level singleton can race against
#      an empty DB file.
# ==================================================

# ── STEP 1: Initialize database FIRST — before importing any module
#            that might touch it at import time ──────────────────────────────
# We do a minimal import of just the initializer. No other backend
# modules (blueprints, managers, singletons) are imported yet.
from backend.database.db_init import initialize_database

_db_ok = initialize_database()
if not _db_ok:
    import sys
    print("[FATAL] Database initialization failed. Cannot start.", flush=True)
    sys.exit(1)

# ── STEP 2: Now safe to import all other modules ─────────────────────────────
from flask import Flask
from flask_cors import CORS

from backend.routes.dashboard_routes    import dashboard_bp
from backend.routes.detection_routes    import detection_bp
from backend.routes.api_routes          import api_bp
from backend.routes.video_routes        import video_bp
from backend.routes.verification_routes import ver_bp
from backend.routes.settings_routes     import settings_bp

from backend.utils.logger   import setup_logger
from backend.utils.helpers  import ensure_directories
from config.settings        import AppConfig, VideoConfig

logger = setup_logger("VisionGuardAI")


def create_app() -> Flask:
    """
    Flask application factory.
    Database is already initialized by the time this runs.
    """
    app = Flask(
        __name__,
        template_folder="frontend/templates",
        static_folder="frontend/static"
    )

    app.config.from_object(AppConfig)
    app.config["MAX_CONTENT_LENGTH"] = VideoConfig.MAX_UPLOAD_BYTES
    app.config["UPLOAD_FOLDER"]      = str(VideoConfig.UPLOAD_FOLDER)

    CORS(app)

    # ── Register blueprints ───────────────────────────────────────────────────
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(detection_bp)
    app.register_blueprint(api_bp,     url_prefix="/api")
    app.register_blueprint(video_bp)
    app.register_blueprint(ver_bp)
    app.register_blueprint(settings_bp)

    # ── Ensure all folders exist ──────────────────────────────────────────────
    ensure_directories()

    logger.info("VisionGuard AI — all systems initialized.")
    return app


if __name__ == "__main__":
    app = create_app()
    logger.info(f"Starting server → http://{AppConfig.HOST}:{AppConfig.PORT}")
    app.run(
        host=AppConfig.HOST,
        port=AppConfig.PORT,
        debug=AppConfig.DEBUG,
        threaded=True,
        use_reloader=False,   # Prevent double-init in debug reloader
    )
