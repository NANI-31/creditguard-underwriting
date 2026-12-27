"""Canonical filesystem paths and environment configuration for CreditGuard."""

import os
from pathlib import Path

from dotenv import load_dotenv

SERVER_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(SERVER_ROOT / ".env")

DATA_DIR = SERVER_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
RAW_CSV_PATH = RAW_DATA_DIR / "cs-training.csv"
DB_PATH = DATA_DIR / "credit.db"

MODELS_DIR = SERVER_ROOT / "models"
MODEL_PATH = MODELS_DIR / "credit_underwriter.joblib"

SQL_DIR = SERVER_ROOT / "sql"
SQL_PATH = SQL_DIR / "credit_features.sql"
MYSQL_SQL_PATH = SQL_DIR / "credit_features_mysql.sql"

EVALUATION_DIR = SERVER_ROOT / "evaluation"
REPORTS_DIR = EVALUATION_DIR / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
METRICS_PATH = REPORTS_DIR / "metrics_summary.json"
SPLIT_MANIFEST_PATH = REPORTS_DIR / "split_manifest.json"

PORT = int(os.getenv("PORT", "8000"))
CORS_ORIGIN = os.getenv("CORS_ORIGIN", "*")

TIDB_HOST = os.getenv("TIDB_HOST", "").strip()
TIDB_PORT = int(os.getenv("TIDB_PORT", "4000") or "4000")
TIDB_USER = os.getenv("TIDB_USER", "").strip()
TIDB_PASSWORD = os.getenv("TIDB_PASSWORD", "").strip()
_RAW_DB = os.getenv("TIDB_DATABASE", "creditguard").strip() or "creditguard"
TIDB_DATABASE = (
    "creditguard"
    if _RAW_DB.lower() in {"sys", "mysql", "information_schema", "performance_schema"}
    else _RAW_DB
)
TIDB_SSL_CA = os.getenv("TIDB_SSL_CA", "").strip()


def is_mysql_configured() -> bool:
    """Return True when required TiDB / MySQL environment variables are present."""
    return bool(TIDB_HOST and TIDB_USER and TIDB_PASSWORD)


def get_cors_origins() -> list[str]:
    """Split comma-separated CORS origins into a clean list."""
    return [origin.strip() for origin in CORS_ORIGIN.split(",") if origin.strip()]
