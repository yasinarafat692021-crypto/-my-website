"""
ChronoCart Configuration
Reads from environment variables with sane local-dev defaults.
"""
import os
from datetime import timedelta


class Config:
    # --- Flask ---
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-jwt-secret-change-me")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=12)

    # --- Relational DB (PostgreSQL) — Users, Watchlists ---
    POSTGRES_USER = os.environ.get("POSTGRES_USER", "chronocart")
    POSTGRES_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "chronocart")
    POSTGRES_HOST = os.environ.get("POSTGRES_HOST", "localhost")
    POSTGRES_PORT = os.environ.get("POSTGRES_PORT", "5432")
    POSTGRES_DB = os.environ.get("POSTGRES_DB", "chronocart")

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- NoSQL DB (MongoDB) — Product Price History ---
    MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
    MONGO_DB_NAME = os.environ.get("MONGO_DB_NAME", "chronocart_prices")

    # --- Scraper ---
    SCRAPE_INTERVAL_SECONDS = int(os.environ.get("SCRAPE_INTERVAL_SECONDS", "3600"))  # 1 hour
    SCRAPER_TIMEOUT = int(os.environ.get("SCRAPER_TIMEOUT", "15"))
    SCRAPER_USER_AGENT = os.environ.get(
        "SCRAPER_USER_AGENT",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    )

    # --- Email (Mail Server) ---
    MAIL_SERVER = os.environ.get("MAIL_SERVER", "smtp.gmail.com")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", "587"))
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD", "")
    MAIL_DEFAULT_SENDER = os.environ.get("MAIL_DEFAULT_SENDER", "noreply@chronocart.local")

    # --- Push Notifications (placeholder service, e.g. could be FCM/OneSignal) ---
    PUSH_SERVICE_API_KEY = os.environ.get("PUSH_SERVICE_API_KEY", "")
    PUSH_SERVICE_ENABLED = os.environ.get("PUSH_SERVICE_ENABLED", "false").lower() == "true"
