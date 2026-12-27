"""TiDB / MySQL persistence helper for CreditGuard underwriting audit logs."""

from typing import Optional

import certifi
import pymysql
from pymysql.cursors import DictCursor

from app.core.config import (
    TIDB_DATABASE,
    TIDB_HOST,
    TIDB_PASSWORD,
    TIDB_PORT,
    TIDB_SSL_CA,
    TIDB_USER,
    is_mysql_configured,
)
from app.schemas.underwriting import BorrowerApplication, ScoringResponse

_TABLE_INITIALIZED = False


def get_mysql_connection(use_database: bool = True):
    """Open a TLS-verified PyMySQL connection to TiDB Cloud / MySQL."""
    if not is_mysql_configured():
        raise RuntimeError("MySQL/TiDB environment variables are not configured.")

    ca_path = TIDB_SSL_CA or certifi.where()
    kwargs = {
        "host": TIDB_HOST,
        "port": TIDB_PORT,
        "user": TIDB_USER,
        "password": TIDB_PASSWORD,
        "ssl": {"ca": ca_path},
        "connect_timeout": 8,
        "read_timeout": 15,
        "write_timeout": 15,
        "autocommit": True,
        "cursorclass": DictCursor,
    }
    if use_database:
        kwargs["database"] = TIDB_DATABASE
    return pymysql.connect(**kwargs)


def ensure_audit_table() -> bool:
    """Create the target database and underwriting_audit_log table if needed."""
    global _TABLE_INITIALIZED
    if not is_mysql_configured():
        return False

    conn = None
    try:
        conn = get_mysql_connection(use_database=False)
        safe_db = TIDB_DATABASE.replace("`", "")
        with conn.cursor() as cur:
            cur.execute(f"CREATE DATABASE IF NOT EXISTS `{safe_db}`;")
            cur.execute(f"USE `{safe_db}`;")
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS underwriting_audit_log (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    revolving_utilization DOUBLE NOT NULL,
                    age INT NOT NULL,
                    debt_ratio DOUBLE NOT NULL,
                    monthly_income DOUBLE NULL,
                    past_due_30_59 INT NOT NULL,
                    past_due_60_89 INT NOT NULL,
                    past_due_90_plus INT NOT NULL,
                    open_credit_lines INT NOT NULL,
                    real_estate_loans INT NOT NULL,
                    dependents INT NULL,
                    default_probability DOUBLE NOT NULL,
                    threshold_used DOUBLE NOT NULL,
                    decision VARCHAR(16) NOT NULL,
                    risk_tier VARCHAR(16) NOT NULL,
                    expected_profit_inr DOUBLE NOT NULL,
                    expected_loss_inr DOUBLE NOT NULL,
                    expected_yield_inr DOUBLE NOT NULL,
                    model_name VARCHAR(64) NOT NULL,
                    INDEX idx_audit_created_at (created_at)
                );
                """
            )
        _TABLE_INITIALIZED = True
        return True
    except Exception:
        return False
    finally:
        if conn is not None:
            conn.close()


def ping_mysql() -> bool:
    """Verify TiDB / MySQL connectivity without raising on offline environments."""
    if not is_mysql_configured():
        return False
    conn = None
    try:
        conn = get_mysql_connection(use_database=False)
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
        return True
    except Exception:
        return False
    finally:
        if conn is not None:
            conn.close()


def log_scoring_decision(
    payload: BorrowerApplication,
    result: ScoringResponse,
) -> tuple[bool, Optional[int]]:
    """Persist a scored underwriting decision into TiDB/MySQL and return (ok, row_id)."""
    if not is_mysql_configured():
        return False, None
    if not _TABLE_INITIALIZED and not ensure_audit_table():
        return False, None

    conn = None
    try:
        conn = get_mysql_connection(use_database=True)
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO underwriting_audit_log (
                    revolving_utilization,
                    age,
                    debt_ratio,
                    monthly_income,
                    past_due_30_59,
                    past_due_60_89,
                    past_due_90_plus,
                    open_credit_lines,
                    real_estate_loans,
                    dependents,
                    default_probability,
                    threshold_used,
                    decision,
                    risk_tier,
                    expected_profit_inr,
                    expected_loss_inr,
                    expected_yield_inr,
                    model_name
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
                """,
                (
                    payload.revolving_utilization,
                    payload.age,
                    payload.debt_ratio,
                    payload.monthly_income,
                    payload.past_due_30_59,
                    payload.past_due_60_89,
                    payload.past_due_90_plus,
                    payload.open_credit_lines,
                    payload.real_estate_loans,
                    payload.dependents,
                    result.default_probability,
                    result.threshold_used,
                    result.decision,
                    result.risk_tier,
                    result.expected_profit_inr,
                    result.expected_loss_inr,
                    result.expected_yield_inr,
                    result.model_name,
                ),
            )
            row_id = int(cur.lastrowid) if cur.lastrowid else None
        return True, row_id
    except Exception:
        return False, None
    finally:
        if conn is not None:
            conn.close()


def fetch_recent_audit_logs(limit: int = 15) -> dict:
    """Fetch recent underwriting decisions logged in TiDB/MySQL."""
    safe_limit = max(1, min(int(limit), 50))
    offline_response = {
        "mysql_connected": False,
        "db_backend": "offline",
        "database": TIDB_DATABASE,
        "total_logged": 0,
        "logs": [],
    }
    if not is_mysql_configured():
        return offline_response
    if not _TABLE_INITIALIZED and not ensure_audit_table():
        return offline_response

    conn = None
    try:
        conn = get_mysql_connection(use_database=True)
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS cnt FROM underwriting_audit_log;")
            total_row = cur.fetchone() or {"cnt": 0}
            cur.execute(
                """
                SELECT
                    id,
                    created_at,
                    age,
                    revolving_utilization,
                    debt_ratio,
                    monthly_income,
                    past_due_90_plus,
                    default_probability,
                    threshold_used,
                    decision,
                    risk_tier,
                    expected_profit_inr,
                    model_name
                FROM underwriting_audit_log
                ORDER BY id DESC
                LIMIT %s;
                """,
                (safe_limit,),
            )
            rows = cur.fetchall() or []

        logs = []
        for r in rows:
            created = r.get("created_at")
            logs.append(
                {
                    "id": int(r["id"]),
                    "created_at": created.isoformat() if hasattr(created, "isoformat") else str(created),
                    "age": int(r["age"]),
                    "revolving_utilization": float(r["revolving_utilization"]),
                    "debt_ratio": float(r["debt_ratio"]),
                    "monthly_income": float(r["monthly_income"]) if r["monthly_income"] is not None else None,
                    "past_due_90_plus": int(r["past_due_90_plus"]),
                    "default_probability": float(r["default_probability"]),
                    "threshold_used": float(r["threshold_used"]),
                    "decision": str(r["decision"]),
                    "risk_tier": str(r["risk_tier"]),
                    "expected_profit_inr": float(r["expected_profit_inr"]),
                    "model_name": str(r["model_name"]),
                }
            )
        return {
            "mysql_connected": True,
            "db_backend": "tidb_mysql",
            "database": TIDB_DATABASE,
            "total_logged": int(total_row.get("cnt", 0)),
            "logs": logs,
        }
    except Exception:
        return offline_response
    finally:
        if conn is not None:
            conn.close()
