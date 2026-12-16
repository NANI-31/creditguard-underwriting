"""Canonical filesystem paths and application settings for CreditGuard."""

import os
from pathlib import Path

from app.core.constants import (
    APP_DESCRIPTION,
    APP_NAME,
    APP_TITLE,
    APP_VERSION,
    ENVIRONMENT,
)

SERVER_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = SERVER_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
RAW_CSV_PATH = RAW_DATA_DIR / "cs-training.csv"
DB_PATH = DATA_DIR / "credit.db"

MODELS_DIR = SERVER_ROOT / "models"
MODEL_PATH = MODELS_DIR / "credit_underwriter.joblib"

SQL_DIR = SERVER_ROOT / "sql"
SQL_PATH = SQL_DIR / "credit_features.sql"

EVALUATION_DIR = SERVER_ROOT / "evaluation"
REPORTS_DIR = EVALUATION_DIR / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
METRICS_PATH = REPORTS_DIR / "metrics_summary.json"
SPLIT_MANIFEST_PATH = REPORTS_DIR / "split_manifest.json"


class Settings:
    """Application runtime configuration loaded from process environment."""

    app_name: str = APP_NAME
    app_title: str = APP_TITLE
    app_description: str = APP_DESCRIPTION
    app_version: str = APP_VERSION
    environment: str = os.getenv("ENVIRONMENT", ENVIRONMENT)
    port: int = int(os.getenv("PORT", "8000"))
    cors_origin: str = os.getenv("CORS_ORIGIN", "*")

    model_path: Path = MODEL_PATH
    metrics_path: Path = METRICS_PATH

    @property
    def cors_origins_list(self) -> list[str]:
        """Split the comma-separated CORS origins string into a clean list."""
        return [origin.strip() for origin in self.cors_origin.split(",") if origin.strip()]


settings = Settings()
