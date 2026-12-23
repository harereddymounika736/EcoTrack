"""Centralized application configuration loaded from environment variables."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
# override=True ensures Werkzeug reloader child processes pick up .env edits
# (e.g., GROQ_MODEL updates) instead of keeping stale inherited values.
load_dotenv(BASE_DIR / ".env", override=True)


class Config:
    """Configuration class holding all backend settings and API keys.

    Secrets are read strictly from environment variables (.env) and are
    never exposed to the frontend.
    """

    BASE_DIR = BASE_DIR
    ENV = os.getenv("FLASK_ENV", "development")
    DEBUG = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    PORT = int(os.getenv("PORT", "5000"))

    # Authentication
    JWT_SECRET_KEY = os.getenv(
        "JWT_SECRET_KEY", "dev-only-insecure-secret-change-me-in-env"
    )
    JWT_EXPIRES_HOURS = int(os.getenv("JWT_EXPIRES_HOURS", "72"))

    # CORS (strip optional trailing slashes so exact-origin matching succeeds)
    CORS_ORIGINS = [
        origin.strip().rstrip("/")
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ]

    # Firebase Firestore
    FIREBASE_CREDENTIALS_PATH = os.getenv("FIREBASE_CREDENTIALS_PATH", "").strip()
    FIREBASE_SERVICE_ACCOUNT_JSON = os.getenv(
        "FIREBASE_SERVICE_ACCOUNT_JSON", ""
    ).strip()
    LOCAL_DB_PATH = BASE_DIR / "data" / "ecotrack_local.json"

    # Groq AI API
    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
    GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip()
    GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

    # Carbon Interface API v1
    CARBON_INTERFACE_API_KEY = os.getenv("CARBON_INTERFACE_API_KEY", "").strip()
    CARBON_INTERFACE_API_URL = "https://www.carboninterface.com/api/v1/estimates"

    # Default sustainability budget (kg CO2e / month)
    DEFAULT_MONTHLY_BUDGET_KG = 250.0
    DEFAULT_ELECTRICITY_REGION = "IN"
