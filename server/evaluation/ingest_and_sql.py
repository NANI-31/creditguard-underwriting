"""Ingest Give Me Some Credit CSV into SQLite and build analytical cohort features."""

import argparse
import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd

SERVER_ROOT = Path(__file__).resolve().parents[1]
if str(SERVER_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVER_ROOT))

from app.core.config import (
    DB_PATH,
    MYSQL_SQL_PATH,
    RAW_CSV_PATH,
    REPORTS_DIR,
    SQL_PATH,
    TIDB_DATABASE,
    is_mysql_configured,
)
from app.services.mysql_store import ensure_audit_table, get_mysql_connection


def ingest_and_build_features() -> dict:
    """Load cs-training.csv into SQLite and execute sql/credit_features.sql."""
    if not RAW_CSV_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found at {RAW_CSV_PATH}. Download cs-training.csv first."
        )

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    df_raw = pd.read_csv(RAW_CSV_PATH)
    if "Unnamed: 0" in df_raw.columns:
        df_raw = df_raw.rename(columns={"Unnamed: 0": "borrower_id"})
    elif "borrower_id" not in df_raw.columns:
        df_raw.insert(0, "borrower_id", range(1, len(df_raw) + 1))

    conn = sqlite3.connect(DB_PATH)
    try:
        df_raw.to_sql("raw_borrowers", conn, if_exists="replace", index=False)
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_raw_borrower_id ON raw_borrowers(borrower_id);"
        )

        sql_script = SQL_PATH.read_text(encoding="utf-8")
        conn.executescript(sql_script)

        age_cohorts = pd.read_sql_query("SELECT * FROM v_cohort_age_decile", conn)
        income_cohorts = pd.read_sql_query("SELECT * FROM v_cohort_income_decile", conn)
        risk_flags = pd.read_sql_query("SELECT * FROM v_cohort_risk_flags", conn)

        summary_row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_rows,
                SUM(SeriousDlqin2yrs) AS total_defaults,
                ROUND(100.0 * AVG(SeriousDlqin2yrs), 4) AS default_rate_pct,
                SUM(age_zero_flag) AS age_zero_count,
                SUM(missing_income_flag) AS missing_income_count,
                SUM(missing_dependents_flag) AS missing_dependents_count,
                SUM(special_delinq_code_flag) AS special_delinq_96_98_count,
                SUM(debt_ratio_gt_1_flag) AS debt_ratio_gt_1_count,
                SUM(debt_ratio_extreme_flag) AS debt_ratio_extreme_count,
                SUM(utilization_gt_1_flag) AS utilization_gt_1_count
            FROM credit_features
            """
        ).fetchone()

        summary = {
            "total_rows": int(summary_row[0]),
            "total_defaults": int(summary_row[1]),
            "default_rate_pct": float(summary_row[2]),
            "age_zero_count": int(summary_row[3]),
            "missing_income_count": int(summary_row[4]),
            "missing_dependents_count": int(summary_row[5]),
            "special_delinq_96_98_count": int(summary_row[6]),
            "debt_ratio_gt_1_count": int(summary_row[7]),
            "debt_ratio_extreme_count": int(summary_row[8]),
            "utilization_gt_1_count": int(summary_row[9]),
            "age_deciles": age_cohorts.to_dict(orient="records"),
            "income_deciles": income_cohorts.to_dict(orient="records"),
            "risk_flag_cohorts": risk_flags.to_dict(orient="records"),
        }

        age_cohorts.to_csv(REPORTS_DIR / "sql_age_deciles.csv", index=False)
        income_cohorts.to_csv(REPORTS_DIR / "sql_income_deciles.csv", index=False)
        risk_flags.to_csv(REPORTS_DIR / "sql_risk_flag_cohorts.csv", index=False)
        (REPORTS_DIR / "sql_cohort_summary.json").write_text(
            json.dumps(summary, indent=2), encoding="utf-8"
        )
    finally:
        conn.close()

    return summary


def sync_warehouse_to_mysql(df_raw: pd.DataFrame, batch_size: int = 5000) -> dict:
    """Upload raw_borrowers in batches and execute credit_features_mysql.sql in TiDB/MySQL."""
    if not is_mysql_configured():
        raise RuntimeError("TiDB/MySQL env vars missing; set TIDB_HOST, TIDB_USER, TIDB_PASSWORD.")

    ensure_audit_table()
    safe_db = TIDB_DATABASE.replace("`", "")
    conn = get_mysql_connection(use_database=False)
    try:
        with conn.cursor() as cur:
            cur.execute(f"CREATE DATABASE IF NOT EXISTS `{safe_db}`;")
            cur.execute(f"USE `{safe_db}`;")
            cur.execute("DROP TABLE IF EXISTS raw_borrowers;")
            cur.execute(
                """
                CREATE TABLE raw_borrowers (
                    borrower_id INT PRIMARY KEY,
                    SeriousDlqin2yrs INT NOT NULL,
                    RevolvingUtilizationOfUnsecuredLines DOUBLE NULL,
                    age INT NULL,
                    `NumberOfTime30-59DaysPastDueNotWorse` INT NULL,
                    DebtRatio DOUBLE NULL,
                    MonthlyIncome DOUBLE NULL,
                    NumberOfOpenCreditLinesAndLoans INT NULL,
                    NumberOfTimes90DaysLate INT NULL,
                    NumberRealEstateLoansOrLines INT NULL,
                    `NumberOfTime60-89DaysPastDueNotWorse` INT NULL,
                    NumberOfDependents INT NULL
                );
                """
            )

            insert_sql = """
                INSERT INTO raw_borrowers (
                    borrower_id,
                    SeriousDlqin2yrs,
                    RevolvingUtilizationOfUnsecuredLines,
                    age,
                    `NumberOfTime30-59DaysPastDueNotWorse`,
                    DebtRatio,
                    MonthlyIncome,
                    NumberOfOpenCreditLinesAndLoans,
                    NumberOfTimes90DaysLate,
                    NumberRealEstateLoansOrLines,
                    `NumberOfTime60-89DaysPastDueNotWorse`,
                    NumberOfDependents
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
            """
            cols = [
                "borrower_id",
                "SeriousDlqin2yrs",
                "RevolvingUtilizationOfUnsecuredLines",
                "age",
                "NumberOfTime30-59DaysPastDueNotWorse",
                "DebtRatio",
                "MonthlyIncome",
                "NumberOfOpenCreditLinesAndLoans",
                "NumberOfTimes90DaysLate",
                "NumberRealEstateLoansOrLines",
                "NumberOfTime60-89DaysPastDueNotWorse",
                "NumberOfDependents",
            ]
            clean_df = df_raw[cols].astype(object).where(pd.notnull(df_raw[cols]), None)
            rows = list(clean_df.itertuples(index=False, name=None))
            for start in range(0, len(rows), batch_size):
                cur.executemany(insert_sql, rows[start : start + batch_size])

            mysql_script = MYSQL_SQL_PATH.read_text(encoding="utf-8")
            for raw_stmt in mysql_script.split(";"):
                lines = [
                    ln for ln in raw_stmt.splitlines() if ln.strip() and not ln.strip().startswith("--")
                ]
                stmt = "\n".join(lines).strip()
                if stmt:
                    cur.execute(stmt)

            cur.execute("SELECT COUNT(*) AS cnt FROM credit_features;")
            feature_count = int((cur.fetchone() or {"cnt": 0})["cnt"])
            cur.execute("SELECT COUNT(*) AS cnt FROM v_cohort_age_decile;")
            age_decile_count = int((cur.fetchone() or {"cnt": 0})["cnt"])
            cur.execute("SELECT COUNT(*) AS cnt FROM v_cohort_risk_flags;")
            risk_cohort_count = int((cur.fetchone() or {"cnt": 0})["cnt"])

        return {
            "database": TIDB_DATABASE,
            "raw_rows_uploaded": len(rows),
            "credit_features_rows": feature_count,
            "age_decile_cohorts": age_decile_count,
            "risk_flag_cohorts": risk_cohort_count,
        }
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest CreditGuard CSV to SQLite and optionally TiDB/MySQL.")
    parser.add_argument(
        "--mysql",
        action="store_true",
        help="Also upload raw_borrowers and build cohort tables/views in configured TiDB/MySQL.",
    )
    args = parser.parse_args()

    result = ingest_and_build_features()
    print("SQLite ingestion & feature engineering complete:")
    print(f"  Total rows: {result['total_rows']:,}")
    print(f"  Defaults:   {result['total_defaults']:,} ({result['default_rate_pct']:.2f}%)")
    print(f"  age==0:     {result['age_zero_count']}")
    print(f"  Null Income:{result['missing_income_count']:,}")
    print(f"  96/98 Codes:{result['special_delinq_96_98_count']}")

    if args.mysql:
        raw_df = pd.read_csv(RAW_CSV_PATH)
        if "Unnamed: 0" in raw_df.columns:
            raw_df = raw_df.rename(columns={"Unnamed: 0": "borrower_id"})
        elif "borrower_id" not in raw_df.columns:
            raw_df.insert(0, "borrower_id", range(1, len(raw_df) + 1))
        mysql_res = sync_warehouse_to_mysql(raw_df)
        print("TiDB/MySQL warehouse sync complete:", mysql_res)
