"""Standalone end-to-end verification script for CreditGuard (no pytest)."""

import json
import sqlite3
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

SERVER_ROOT = Path(__file__).resolve().parents[1]
if str(SERVER_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVER_ROOT))

from app.core.config import DB_PATH, METRICS_PATH, MODEL_PATH, REPORTS_DIR, SPLIT_MANIFEST_PATH
from app.main import app
from app.ml.features import (
    RAW_FEATURE_COLUMNS,
    TARGET_COLUMN,
    compute_underwriting_economics,
    engineer_features,
)
from app.services.scoring_service import BORROWER_PRESETS


def run_verification() -> None:
    print("=== CreditGuard System Verification ===")

    # 1. Verify required artifacts exist
    required_paths = [
        DB_PATH,
        MODEL_PATH,
        METRICS_PATH,
        SPLIT_MANIFEST_PATH,
        REPORTS_DIR / "cv_benchmark.csv",
        REPORTS_DIR / "threshold_sweep.csv",
    ]
    for p in required_paths:
        assert p.exists(), f"Missing required artifact: {p}"
    print("[PASS] All model, database, and report artifacts exist.")

    # 2. Verify zero train/holdout index overlap
    manifest = json.loads(SPLIT_MANIFEST_PATH.read_text(encoding="utf-8"))
    train_ids = set(manifest["train_borrower_ids"])
    holdout_ids = set(manifest["holdout_borrower_ids"])
    assert len(train_ids) == 120000, f"Expected 120000 train IDs, got {len(train_ids)}"
    assert len(holdout_ids) == 30000, f"Expected 30000 holdout IDs, got {len(holdout_ids)}"
    assert len(train_ids.intersection(holdout_ids)) == 0, "Train and holdout borrower IDs overlap!"
    assert len(train_ids.union(holdout_ids)) == 150000, "Split does not cover all 150000 rows!"
    print("[PASS] Zero train/holdout index overlap verified (120,000 train / 30,000 holdout).")

    # 3. Verify Joblib reload & np.isclose parity against saved holdout metrics
    bundle_a = joblib.load(MODEL_PATH)
    bundle_b = joblib.load(MODEL_PATH)
    assert "preprocess" in bundle_a["pipeline"].named_steps and "clf" in bundle_a["pipeline"].named_steps, (
        "Model bundle pipeline must contain 'preprocess' and 'clf' steps"
    )
    metrics_summary = json.loads(METRICS_PATH.read_text(encoding="utf-8"))

    conn = sqlite3.connect(DB_PATH)
    try:
        df_all = pd.read_sql_query("SELECT * FROM raw_borrowers ORDER BY borrower_id ASC", conn)
    finally:
        conn.close()

    df_holdout = df_all[df_all["borrower_id"].isin(holdout_ids)].reset_index(drop=True)
    X_holdout = engineer_features(df_holdout[RAW_FEATURE_COLUMNS])
    y_holdout = df_holdout[TARGET_COLUMN].astype(int).to_numpy()

    probs_a = bundle_a["pipeline"].predict_proba(X_holdout)[:, 1]
    probs_b = bundle_b["pipeline"].predict_proba(X_holdout)[:, 1]
    assert np.all(np.isclose(probs_a, probs_b, rtol=1e-12, atol=1e-12)), "Joblib reload predictions differ!"

    tau_star = float(bundle_a["optimal_threshold"])
    saved_holdout = metrics_summary["holdout_evaluation"]
    econ_star = compute_underwriting_economics(y_holdout, probs_a, tau_star)
    econ_def = compute_underwriting_economics(y_holdout, probs_a, 0.50)

    for metric_key in ("accuracy", "precision", "recall", "f1", "net_profit"):
        assert np.isclose(
            econ_star[metric_key], saved_holdout["at_optimal_tau"][metric_key], atol=1e-2 if metric_key == "net_profit" else 1e-5
        ), f"Holdout {metric_key}@tau* mismatch!"
        assert np.isclose(
            econ_def[metric_key], saved_holdout["at_default_050"][metric_key], atol=1e-2 if metric_key == "net_profit" else 1e-5
        ), f"Holdout {metric_key}@0.50 mismatch!"

    assert econ_star["net_profit"] > econ_def["net_profit"], (
        "Expected optimal tau* to outperform naive 0.50 threshold on net profit!"
    )
    print(
        f"[PASS] Joblib reload np.isclose parity verified "
        f"(Acc={econ_star['accuracy']:.4f}, Prec={econ_star['precision']:.4f}, "
        f"Rec={econ_star['recall']:.4f}, F1={econ_star['f1']:.4f}, tau*={tau_star:.2f})."
    )

    # 4. Verify FastAPI TestClient endpoints & Pydantic HTTP 422 checks
    client = TestClient(app)

    health_resp = client.get("/health")
    assert health_resp.status_code == 200, f"/health failed: {health_resp.text}"
    health_data = health_resp.json()
    assert health_data["status"] == "ok" and health_data["model_loaded"] is True

    presets_resp = client.get("/presets")
    assert presets_resp.status_code == 200, f"/presets failed: {presets_resp.text}"
    presets_data = presets_resp.json()
    assert len(presets_data["presets"]) == 3

    preset_probs = {}
    for preset in BORROWER_PRESETS:
        resp = client.post("/score-application", json=preset["application"])
        assert resp.status_code == 200, f"Preset {preset['id']} failed: {resp.text}"
        body = resp.json()
        assert 0.0 <= body["default_probability"] <= 1.0
        assert body["decision"] in ("APPROVE", "DECLINE")
        preset_probs[preset["id"]] = body

    assert preset_probs["prime_low_risk"]["decision"] == "APPROVE"
    assert preset_probs["severe_delinquency"]["decision"] == "DECLINE"
    assert (
        preset_probs["prime_low_risk"]["default_probability"]
        < preset_probs["borderline_high_dti"]["default_probability"]
        < preset_probs["severe_delinquency"]["default_probability"]
    ), f"Non-monotonic preset risk ordering: {preset_probs}"

    # Verify API probability matches direct joblib pipeline via np.isclose
    prime_app = BORROWER_PRESETS[0]["application"]
    prime_row = pd.DataFrame(
        [
            {
                "RevolvingUtilizationOfUnsecuredLines": prime_app["revolving_utilization"],
                "age": prime_app["age"],
                "NumberOfTime30-59DaysPastDueNotWorse": prime_app["past_due_30_59"],
                "DebtRatio": prime_app["debt_ratio"],
                "MonthlyIncome": prime_app["monthly_income"],
                "NumberOfOpenCreditLinesAndLoans": prime_app["open_credit_lines"],
                "NumberOfTimes90DaysLate": prime_app["past_due_90_plus"],
                "NumberRealEstateLoansOrLines": prime_app["real_estate_loans"],
                "NumberOfTime60-89DaysPastDueNotWorse": prime_app["past_due_60_89"],
                "NumberOfDependents": prime_app["dependents"],
            }
        ],
        columns=RAW_FEATURE_COLUMNS,
    )
    direct_pd = float(bundle_a["pipeline"].predict_proba(engineer_features(prime_row))[0, 1])
    assert np.isclose(
        preset_probs["prime_low_risk"]["default_probability"], direct_pd, atol=1e-5
    ), "API vs Joblib prediction mismatch!"

    # Verify anomalous age=0 and null monthly_income edge case succeeds cleanly
    edge_payload = dict(prime_app)
    edge_payload["age"] = 0
    edge_payload["monthly_income"] = None
    edge_resp = client.post("/score-application", json=edge_payload)
    assert edge_resp.status_code == 200, f"Edge case age=0/null income failed: {edge_resp.text}"

    # Verify HTTP 422 validation errors
    invalid_cases = [
        {**prime_app, "age": -5},
        {**prime_app, "monthly_income": -100.0},
        {**prime_app, "threshold_tau": 1.25},
        {**prime_app, "unexpected_field": 99},
        {"age": 35},
    ]
    for bad_payload in invalid_cases:
        bad_resp = client.post("/score-application", json=bad_payload)
        assert bad_resp.status_code == 422, f"Expected HTTP 422 for {bad_payload}, got {bad_resp.status_code}"

    # Verify /audit-logs endpoint and live MySQL persistence when configured
    audit_resp = client.get("/audit-logs?limit=5")
    assert audit_resp.status_code == 200, f"/audit-logs failed: {audit_resp.text}"
    audit_body = audit_resp.json()
    assert "mysql_connected" in audit_body and isinstance(audit_body["logs"], list)

    if health_data.get("mysql_connected"):
        persist_resp = client.post("/score-application?persist=true", json=prime_app)
        assert persist_resp.status_code == 200, f"Persist failed: {persist_resp.text}"
        persist_body = persist_resp.json()
        assert persist_body["persisted_to_db"] is True and persist_body["audit_log_id"] is not None

    print("[PASS] FastAPI TestClient (/health, /presets, /score-application, /audit-logs, HTTP 422) verified.")
    print("=== ALL VERIFICATION CHECKS PASSED ===")


if __name__ == "__main__":
    run_verification()
