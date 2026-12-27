"""Underwriting model loading, presets, and expected-loss scoring functions."""

import json
from pathlib import Path

import joblib
import pandas as pd

from app.core.config import METRICS_PATH, MODEL_PATH
from app.core.constants import (
    DECISION_APPROVE,
    DECISION_DECLINE,
    PRIME_MAX_PD,
    STANDARD_MAX_PD,
    SUBPRIME_MAX_PD,
    TIER_HIGH_RISK,
    TIER_PRIME,
    TIER_STANDARD,
    TIER_SUBPRIME,
    UNIT_LOSS_FN_INR,
    UNIT_YIELD_TN_INR,
)
from app.ml.features import RAW_FEATURE_COLUMNS, engineer_features
from app.schemas.underwriting import (
    AuditLogsResponse,
    BorrowerApplication,
    HealthResponse,
    ScoringResponse,
)
from app.services.mysql_store import (
    fetch_recent_audit_logs,
    log_scoring_decision,
    ping_mysql,
)

BORROWER_PRESETS = [
    {
        "id": "prime_low_risk",
        "label": "Prime Low-Risk",
        "description": "Low revolving utilization (12%), clean payment history, steady ₹9,500/mo income, manageable DTI.",
        "application": {
            "revolving_utilization": 0.12,
            "age": 45,
            "past_due_30_59": 0,
            "debt_ratio": 0.24,
            "monthly_income": 9500.0,
            "open_credit_lines": 8,
            "past_due_90_plus": 0,
            "real_estate_loans": 2,
            "past_due_60_89": 0,
            "dependents": 1,
        },
    },
    {
        "id": "borderline_high_dti",
        "label": "Borderline High-DTI",
        "description": "Elevated utilization (68%), one 30-59d late notice, higher debt ratio (0.62) on ₹4,200/mo income.",
        "application": {
            "revolving_utilization": 0.68,
            "age": 33,
            "past_due_30_59": 1,
            "debt_ratio": 0.62,
            "monthly_income": 4200.0,
            "open_credit_lines": 11,
            "past_due_90_plus": 0,
            "real_estate_loans": 1,
            "past_due_60_89": 0,
            "dependents": 2,
        },
    },
    {
        "id": "severe_delinquency",
        "label": "Severe Delinquency",
        "description": "Maxed revolving lines (108%), multiple 60-89d and 90+d delinquencies, high debt ratio (1.15).",
        "application": {
            "revolving_utilization": 1.08,
            "age": 29,
            "past_due_30_59": 3,
            "debt_ratio": 1.15,
            "monthly_income": 2800.0,
            "open_credit_lines": 6,
            "past_due_90_plus": 2,
            "real_estate_loans": 0,
            "past_due_60_89": 2,
            "dependents": 3,
        },
    },
]

_MODEL_BUNDLE_CACHE: dict[Path, dict] = {}
_METRICS_SUMMARY_CACHE: dict[Path, dict] = {}


def load_model_bundle(model_path: Path = MODEL_PATH) -> dict:
    """Load persisted joblib underwriting bundle once per path."""
    if model_path in _MODEL_BUNDLE_CACHE:
        return _MODEL_BUNDLE_CACHE[model_path]
    if not model_path.exists():
        raise FileNotFoundError(
            f"Trained model artifact missing at {model_path}. Run evaluation/train.py first."
        )
    bundle = joblib.load(model_path)
    _MODEL_BUNDLE_CACHE[model_path] = bundle
    return bundle


def load_metrics_summary(metrics_path: Path = METRICS_PATH) -> dict:
    """Load holdout and CV metrics summary JSON once per path."""
    if metrics_path in _METRICS_SUMMARY_CACHE:
        return _METRICS_SUMMARY_CACHE[metrics_path]
    if not metrics_path.exists():
        return {}
    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    _METRICS_SUMMARY_CACHE[metrics_path] = metrics
    return metrics


def build_risk_drivers(app_payload: BorrowerApplication) -> list[str]:
    """Summarize top borrower risk drivers for underwriting decision transparency."""
    drivers = []
    if app_payload.past_due_90_plus > 0:
        drivers.append(f"Severe 90+ day delinquency count: {app_payload.past_due_90_plus}")
    if app_payload.past_due_60_89 > 0:
        drivers.append(f"Recent 60-89 day delinquency count: {app_payload.past_due_60_89}")
    if app_payload.past_due_30_59 > 0:
        drivers.append(f"30-59 day past-due incidents: {app_payload.past_due_30_59}")
    if app_payload.revolving_utilization > 0.75:
        drivers.append(
            f"High revolving credit utilization ({app_payload.revolving_utilization * 100:.0f}%)"
        )
    elif app_payload.revolving_utilization < 0.25:
        drivers.append(
            f"Conservative revolving utilization ({app_payload.revolving_utilization * 100:.0f}%)"
        )
    if app_payload.debt_ratio > 0.50:
        drivers.append(f"Elevated debt-to-income ratio ({app_payload.debt_ratio:.2f})")
    if app_payload.monthly_income is None:
        drivers.append("Monthly income not disclosed (imputed with missingness flag)")
    if app_payload.age == 0:
        drivers.append("Anomalous age=0 flagged and imputed")
    if not drivers:
        drivers.append("Clean 24-month payment history and balanced credit utilization")
    return drivers[:4]


def classify_risk_tier(pd_prob: float) -> str:
    """Map predicted default probability into discrete underwriting risk tier."""
    if pd_prob < PRIME_MAX_PD:
        return TIER_PRIME
    if pd_prob < STANDARD_MAX_PD:
        return TIER_STANDARD
    if pd_prob < SUBPRIME_MAX_PD:
        return TIER_SUBPRIME
    return TIER_HIGH_RISK


def get_health_status(model_path: Path = MODEL_PATH) -> HealthResponse:
    """Return service health metadata from loaded model bundle."""
    bundle = load_model_bundle(model_path)
    return HealthResponse(
        status="ok",
        model_loaded=True,
        model_name=str(bundle["model_name"]),
        optimal_threshold=float(bundle["optimal_threshold"]),
        mysql_connected=ping_mysql(),
    )


def get_presets_payload(
    model_path: Path = MODEL_PATH,
    metrics_path: Path = METRICS_PATH,
) -> dict:
    """Return borrower simulation presets, optimal policy threshold, and benchmark metrics."""
    bundle = load_model_bundle(model_path)
    metrics = load_metrics_summary(metrics_path)
    return {
        "presets": BORROWER_PRESETS,
        "optimal_threshold": float(bundle["optimal_threshold"]),
        "model_name": str(bundle["model_name"]),
        "unit_economics": bundle.get("unit_economics", {}),
        "metrics_summary": metrics,
    }


def score_borrower_application(
    payload: BorrowerApplication,
    persist: bool = False,
    model_path: Path = MODEL_PATH,
) -> ScoringResponse:
    """Score a validated borrower application and compute expected underwriting economics."""
    bundle = load_model_bundle(model_path)
    pipeline = bundle["pipeline"]
    optimal_tau = float(bundle["optimal_threshold"])
    tau = float(payload.threshold_tau) if payload.threshold_tau is not None else optimal_tau

    row = {
        "RevolvingUtilizationOfUnsecuredLines": payload.revolving_utilization,
        "age": payload.age,
        "NumberOfTime30-59DaysPastDueNotWorse": payload.past_due_30_59,
        "DebtRatio": payload.debt_ratio,
        "MonthlyIncome": payload.monthly_income,
        "NumberOfOpenCreditLinesAndLoans": payload.open_credit_lines,
        "NumberOfTimes90DaysLate": payload.past_due_90_plus,
        "NumberRealEstateLoansOrLines": payload.real_estate_loans,
        "NumberOfTime60-89DaysPastDueNotWorse": payload.past_due_60_89,
        "NumberOfDependents": payload.dependents,
    }
    raw_df = pd.DataFrame([row], columns=RAW_FEATURE_COLUMNS)
    input_df = engineer_features(raw_df)
    pd_prob = float(pipeline.predict_proba(input_df)[0, 1])

    decision = DECISION_DECLINE if pd_prob >= tau else DECISION_APPROVE
    expected_yield = (1.0 - pd_prob) * UNIT_YIELD_TN_INR
    expected_loss = pd_prob * UNIT_LOSS_FN_INR
    expected_profit = expected_yield - expected_loss

    response = ScoringResponse(
        default_probability=round(pd_prob, 6),
        threshold_used=round(tau, 4),
        optimal_threshold=round(optimal_tau, 4),
        decision=decision,
        risk_tier=classify_risk_tier(pd_prob),
        expected_profit_inr=round(expected_profit, 2),
        expected_loss_inr=round(expected_loss, 2),
        expected_yield_inr=round(expected_yield, 2),
        model_name=str(bundle["model_name"]),
        key_risk_drivers=build_risk_drivers(payload),
    )
    if persist:
        persisted, row_id = log_scoring_decision(payload, response)
        response.persisted_to_db = persisted
        response.audit_log_id = row_id
    return response


def get_audit_logs(limit: int = 15) -> AuditLogsResponse:
    """Fetch recent underwriting decisions stored in TiDB/MySQL."""
    return AuditLogsResponse(**fetch_recent_audit_logs(limit=limit))
