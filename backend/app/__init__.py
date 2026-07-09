"""
ChronoCart — Application Layer (Backend)
Flask application factory.

This module wires together the components shown in the architecture diagram:
  - API Controller            -> Flask app + Blueprints (routes/)
  - User Manager (Auth)       -> app.services.auth_service
  - Product Data Aggregator   -> app.services.product_service
  - Watchlist Processor       -> app.services.watchlist_service
  - Notification Engine       -> app.services.notification_service
  - Relational DB             -> SQLAlchemy (PostgreSQL)
  - NoSQL DB                  -> PyMongo (MongoDB)
"""
from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from pymongo import MongoClient

from config import Config

# --- Extensions (instantiated here, bound to app in create_app) ---
db = SQLAlchemy()          # Relational DB: Users, Watchlists
jwt = JWTManager()
mongo_client: MongoClient = None
mongo_db = None            # NoSQL DB: Product Price History


def create_app(config_class: type = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    # --- Init Relational DB ---
    db.init_app(app)

    # --- Init JWT (User Authentication) ---
    jwt.init_app(app)

    # --- Init CORS so the frontend dashboard can call the API ---
    CORS(app, supports_credentials=True)

    # --- Init NoSQL DB (Product Price History) ---
    global mongo_client, mongo_db
    mongo_client = MongoClient(app.config["MONGO_URI"], serverSelectionTimeoutMS=5000)
    mongo_db = mongo_client[app.config["MONGO_DB_NAME"]]
    app.mongo_db = mongo_db  # accessible via current_app.mongo_db

    # --- Register Blueprints (API Controller routes) ---
    from app.routes.auth_routes import auth_bp
    from app.routes.product_routes import product_bp
    from app.routes.watchlist_routes import watchlist_bp
    from app.routes.scraper_routes import scraper_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(product_bp, url_prefix="/api/products")
    app.register_blueprint(watchlist_bp, url_prefix="/api/watchlist")
    app.register_blueprint(scraper_bp, url_prefix="/api/scraper")

    # --- Health check ---
    @app.route("/api/health")
    def health():
        return jsonify({"status": "ok", "service": "ChronoCart API"}), 200

    # --- Create relational tables if they don't exist ---
    with app.app_context():
        from app.models import user, watchlist  # noqa: F401 (ensure models are registered)
        db.create_all()

    return app
