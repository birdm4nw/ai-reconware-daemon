"""Flask application factory."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
load_dotenv(Path(__file__).parent.parent / ".env")

from flask import Flask
from backend.config import config_map, resolve_secret_key
from backend.extensions import db, migrate, cors
from backend.routes import files_bp, analysis_bp, reports_bp, health_bp, auth_bp


def create_app(env: str = None) -> Flask:
    env = env or os.environ.get("FLASK_ENV", "development")
    app = Flask(__name__)
    app.config.from_object(config_map.get(env, config_map["default"]))
    app.config["SECRET_KEY"] = resolve_secret_key(
        "production" if env == "production" else "development",
        os.environ.get("SECRET_KEY"),
    )

    # Extensions
    db.init_app(app)
    migrate.init_app(app, db)
    cors.init_app(app, resources={r"/api/*": {"origins": "*"}})

    # Register blueprints
    prefix = "/api"
    app.register_blueprint(health_bp, url_prefix=prefix)
    app.register_blueprint(auth_bp, url_prefix=prefix)
    app.register_blueprint(files_bp, url_prefix=prefix)
    app.register_blueprint(analysis_bp, url_prefix=prefix)
    app.register_blueprint(reports_bp, url_prefix=prefix)

    # Import models so Flask-Migrate can detect them
    with app.app_context():
        from backend.models import BinaryFile, Analysis, DeepDive, User  # noqa

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=5000, debug=True)
