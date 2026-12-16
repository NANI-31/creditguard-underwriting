"""Leakage-safe training, 5-fold CV benchmarking, cost-threshold optimization, and holdout evaluation."""

import json
import sqlite3
import sys
import time
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    precision_recall_curve,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

SERVER_ROOT = Path(__file__).resolve().parents[1]
if str(SERVER_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVER_ROOT))

from app.core.config import DB_PATH, FIGURES_DIR, MODELS_DIR, REPORTS_DIR
from app.ml.features import (
    FLAG_MODEL_FEATURES,
    NUMERIC_MODEL_FEATURES,
    RAW_FEATURE_COLUMNS,
    TARGET_COLUMN,
    UNIT_LOSS_FN,
    UNIT_OPP_COST_FP,
    UNIT_YIELD_TN,
    CreditFeatureEngineer,
    compute_underwriting_economics,
)

RANDOM_STATE = 42


def build_preprocessor() -> ColumnTransformer:
    """Create ColumnTransformer with median imputation + missingness indicators + scaling."""
    numeric_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median", add_indicator=True)),
            ("scaler", StandardScaler()),
        ]
    )
    flag_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="constant", fill_value=0.0)),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("num", numeric_pipe, NUMERIC_MODEL_FEATURES),
            ("flags", flag_pipe, FLAG_MODEL_FEATURES),
        ],
        remainder="drop",
    )


def build_pipeline(classifier) -> Pipeline:
    """Assemble full raw-input -> feature engineering -> preprocessor -> classifier pipeline."""
    return Pipeline(
        steps=[
            ("engineer", CreditFeatureEngineer()),
            ("preprocess", build_preprocessor()),
            ("clf", classifier),
        ]
    )


def sweep_thresholds(y_true: np.ndarray, y_prob: np.ndarray) -> tuple[pd.DataFrame, float, float]:
    """Sweep tau in [0.05, 0.95] and return sweep DataFrame, profit-optimal tau*, and F2-optimal tau."""
    taus = np.round(np.arange(0.05, 0.96, 0.01), 2)
    rows = [compute_underwriting_economics(y_true, y_prob, float(tau)) for tau in taus]
    sweep_df = pd.DataFrame(rows)
    best_profit_idx = int(sweep_df["net_profit"].idxmax())
    best_f2_idx = int(sweep_df["f2"].idxmax())
    tau_star = float(sweep_df.loc[best_profit_idx, "threshold"])
    tau_f2 = float(sweep_df.loc[best_f2_idx, "threshold"])
    return sweep_df, tau_star, tau_f2


def generate_figures(
    cv_df: pd.DataFrame,
    sweep_df: pd.DataFrame,
    tau_star: float,
    y_holdout: np.ndarray,
    holdout_probs: np.ndarray,
    holdout_at_star: dict,
    holdout_at_default: dict,
    age_deciles_path: Path,
) -> list[str]:
    """Generate publication-grade underwriting plots in evaluation/reports/figures/."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"axes.grid": True, "grid.alpha": 0.25, "font.size": 10})
    saved_files = []

    # 1. CV Model Benchmark
    fig, ax = plt.subplots(figsize=(9, 4.8))
    x = np.arange(len(cv_df))
    w = 0.36
    bars1 = ax.bar(x - w / 2, cv_df["cv_pr_auc"], width=w, label="CV PR-AUC", color="#1d4ed8")
    bars2 = ax.bar(x + w / 2, cv_df["cv_roc_auc"], width=w, label="CV ROC-AUC", color="#0f766e")
    ax.set_xticks(x)
    ax.set_xticklabels(cv_df["model"], rotation=15, ha="right")
    ax.set_ylim(0, 1.0)
    ax.set_ylabel("Score")
    ax.set_title("5-Fold Stratified CV Benchmark (120,000 Training Borrowers)")
    ax.legend(loc="upper left")
    for b in list(bars1) + list(bars2):
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, h + 0.015, f"{h:.3f}", ha="center", va="bottom", fontsize=8)
    fig.tight_layout()
    p1 = FIGURES_DIR / "01_cv_model_benchmark.png"
    fig.savefig(p1, dpi=150)
    plt.close(fig)
    saved_files.append(p1.name)

    # 2. Cost-Threshold Sweep
    fig, ax1 = plt.subplots(figsize=(9.5, 5.0))
    ax1.plot(
        sweep_df["threshold"],
        sweep_df["profit_per_applicant"],
        color="#15803d",
        linewidth=2.4,
        label="Expected Net Profit / Applicant ($)",
    )
    ax1.axvline(tau_star, color="#b91c1c", linestyle="--", linewidth=1.8, label=f"Optimal tau* = {tau_star:.2f}")
    ax1.axvline(0.50, color="#64748b", linestyle=":", linewidth=1.8, label="Naive tau = 0.50")
    ax1.set_xlabel("Decision Threshold tau (Decline if PD >= tau)")
    ax1.set_ylabel("Net Profit per Applicant ($)", color="#15803d")
    ax1.tick_params(axis="y", labelcolor="#15803d")

    ax2 = ax1.twinx()
    ax2.plot(
        sweep_df["threshold"],
        sweep_df["f2"],
        color="#1d4ed8",
        linewidth=2.0,
        linestyle="-.",
        label="F2 Score (Recall-Weighted)",
    )
    ax2.set_ylabel("F2 Score", color="#1d4ed8")
    ax2.tick_params(axis="y", labelcolor="#1d4ed8")
    ax2.grid(False)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="lower left")
    ax1.set_title("Expected-Loss Cost-Threshold Sweep (Out-of-Fold CV)")
    fig.tight_layout()
    p2 = FIGURES_DIR / "02_cost_threshold_sweep.png"
    fig.savefig(p2, dpi=150)
    plt.close(fig)
    saved_files.append(p2.name)

    # 3. Holdout ROC & PR Curves
    fpr, tpr, _ = roc_curve(y_holdout, holdout_probs)
    prec, rec, _ = precision_recall_curve(y_holdout, holdout_probs)
    roc_auc = roc_auc_score(y_holdout, holdout_probs)
    pr_auc = average_precision_score(y_holdout, holdout_probs)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
    axes[0].plot(fpr, tpr, color="#1d4ed8", linewidth=2.2, label=f"ROC-AUC = {roc_auc:.4f}")
    axes[0].plot([0, 1], [0, 1], color="#94a3b8", linestyle="--")
    fpr_star = holdout_at_star["fp"] / (holdout_at_star["fp"] + holdout_at_star["tn"])
    tpr_star = holdout_at_star["recall"]
    fpr_def = holdout_at_default["fp"] / (holdout_at_default["fp"] + holdout_at_default["tn"])
    tpr_def = holdout_at_default["recall"]
    axes[0].scatter([fpr_star], [tpr_star], color="#b91c1c", s=70, zorder=5, label=f"tau*={tau_star:.2f}")
    axes[0].scatter([fpr_def], [tpr_def], color="#475569", s=70, marker="s", zorder=5, label="tau=0.50")
    axes[0].set_title("Holdout ROC Curve (30,000 Untouched Borrowers)")
    axes[0].set_xlabel("False Positive Rate")
    axes[0].set_ylabel("True Positive Rate (Recall)")
    axes[0].legend(loc="lower right")

    axes[1].plot(rec, prec, color="#0f766e", linewidth=2.2, label=f"PR-AUC = {pr_auc:.4f}")
    axes[1].axhline(float(np.mean(y_holdout)), color="#94a3b8", linestyle="--", label=f"Base Rate = {np.mean(y_holdout):.4f}")
    axes[1].scatter([holdout_at_star["recall"]], [holdout_at_star["precision"]], color="#b91c1c", s=70, zorder=5, label=f"tau*={tau_star:.2f}")
    axes[1].scatter([holdout_at_default["recall"]], [holdout_at_default["precision"]], color="#475569", s=70, marker="s", zorder=5, label="tau=0.50")
    axes[1].set_title("Holdout Precision-Recall Curve")
    axes[1].set_xlabel("Recall")
    axes[1].set_ylabel("Precision")
    axes[1].legend(loc="upper right")

    fig.tight_layout()
    p3 = FIGURES_DIR / "03_holdout_roc_pr_curves.png"
    fig.savefig(p3, dpi=150)
    plt.close(fig)
    saved_files.append(p3.name)

    # 4. Profit & Cohort Risk Comparison
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
    labels = [f"tau* = {tau_star:.2f}", "Naive tau = 0.50"]
    profits = [holdout_at_star["net_profit"] / 1e6, holdout_at_default["net_profit"] / 1e6]
    colors = ["#15803d", "#64748b"]
    bars = axes[0].bar(labels, profits, color=colors, width=0.5)
    axes[0].set_title("Holdout Net Portfolio Profit ($ Millions)")
    axes[0].set_ylabel("Net Profit ($M)")
    for b in bars:
        h = b.get_height()
        axes[0].text(b.get_x() + b.get_width() / 2, h + 0.3, f"${h:.2f}M", ha="center", va="bottom", fontweight="bold")

    if age_deciles_path.exists():
        age_df = pd.read_csv(age_deciles_path)
        axes[1].plot(age_df["age_decile"], age_df["default_rate_pct"], marker="o", color="#b91c1c", linewidth=2.2)
        axes[1].set_title("SQL Cohort Analysis: Default Rate by Age Decile")
        axes[1].set_xlabel("Age Decile (1 = Youngest, 10 = Oldest)")
        axes[1].set_ylabel("Default Rate (%)")
        axes[1].set_xticks(age_df["age_decile"])
    fig.tight_layout()
    p4 = FIGURES_DIR / "04_profit_and_cohort_risk.png"
    fig.savefig(p4, dpi=150)
    plt.close(fig)
    saved_files.append(p4.name)

    return saved_files


def train_and_evaluate() -> dict:
    """Run full stratified holdout freeze, CV benchmark, threshold optimization, and holdout evaluation."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at {DB_PATH}. Run evaluation/ingest_and_sql.py first."
        )

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    try:
        df = pd.read_sql_query(
            "SELECT * FROM raw_borrowers ORDER BY borrower_id ASC", conn
        )
    finally:
        conn.close()

    X = df[RAW_FEATURE_COLUMNS].copy()
    y = df[TARGET_COLUMN].astype(int).to_numpy()
    borrower_ids = df["borrower_id"].astype(int).to_numpy()

    # Step 1: Freeze 20% stratified holdout BEFORE any preprocessing or statistics
    (
        X_train,
        X_holdout,
        y_train,
        y_holdout,
        ids_train,
        ids_holdout,
    ) = train_test_split(
        X,
        y,
        borrower_ids,
        test_size=0.20,
        stratify=y,
        random_state=RANDOM_STATE,
    )

    assert len(set(ids_train).intersection(set(ids_holdout))) == 0, "Split leakage detected!"
    split_manifest = {
        "random_state": RANDOM_STATE,
        "test_size": 0.20,
        "train_count": int(len(ids_train)),
        "holdout_count": int(len(ids_holdout)),
        "train_default_rate": round(float(np.mean(y_train)), 6),
        "holdout_default_rate": round(float(np.mean(y_holdout)), 6),
        "train_borrower_ids": ids_train.tolist(),
        "holdout_borrower_ids": ids_holdout.tolist(),
    }
    (REPORTS_DIR / "split_manifest.json").write_text(
        json.dumps(split_manifest), encoding="utf-8"
    )

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)

    candidates = [
        (
            "LogisticRegression_L1",
            LogisticRegression(solver="liblinear", l1_ratio=1.0, tol=1e-3, max_iter=300, random_state=RANDOM_STATE),
            {"clf__C": [0.05, 0.25, 1.0]},
        ),
        (
            "LogisticRegression_L2",
            LogisticRegression(solver="liblinear", l1_ratio=0.0, tol=1e-3, max_iter=300, random_state=RANDOM_STATE),
            {"clf__C": [0.05, 0.25, 1.0]},
        ),
        (
            "DecisionTree",
            DecisionTreeClassifier(random_state=RANDOM_STATE),
            {"clf__max_depth": [5, 8], "clf__min_samples_leaf": [50, 150]},
        ),
        (
            "RandomForest",
            RandomForestClassifier(n_estimators=100, random_state=RANDOM_STATE, n_jobs=-1),
            {"clf__max_depth": [8, 12], "clf__min_samples_leaf": [40]},
        ),
        (
            "HistGradientBoosting",
            HistGradientBoostingClassifier(random_state=RANDOM_STATE),
            {
                "clf__max_iter": [150, 250],
                "clf__learning_rate": [0.05, 0.08],
                "clf__max_leaf_nodes": [31, 63],
                "clf__min_samples_leaf": [40],
            },
        ),
    ]

    cv_results = []
    best_estimators = {}

    for model_name, clf, param_grid in candidates:
        t0 = time.perf_counter()
        pipe = build_pipeline(clf)
        n_jobs_cv = 1 if model_name in ("RandomForest", "HistGradientBoosting") else 4
        search = GridSearchCV(
            estimator=pipe,
            param_grid=param_grid,
            scoring={"average_precision": "average_precision", "roc_auc": "roc_auc"},
            refit="average_precision",
            cv=cv,
            n_jobs=n_jobs_cv,
            verbose=0,
        )
        search.fit(X_train, y_train)
        best_est = search.best_estimator_
        oof_probs = cross_val_predict(
            best_est,
            X_train,
            y_train,
            cv=cv,
            method="predict_proba",
            n_jobs=n_jobs_cv,
        )[:, 1]

        cv_pr_auc = float(average_precision_score(y_train, oof_probs))
        cv_roc_auc = float(roc_auc_score(y_train, oof_probs))
        cv_brier = float(brier_score_loss(y_train, oof_probs))
        _, model_tau_star, model_tau_f2 = sweep_thresholds(y_train, oof_probs)
        oof_econ_star = compute_underwriting_economics(y_train, oof_probs, model_tau_star)
        oof_econ_def = compute_underwriting_economics(y_train, oof_probs, 0.50)
        elapsed = round(time.perf_counter() - t0, 2)

        cv_results.append(
            {
                "model": model_name,
                "best_params": json.dumps(search.best_params_),
                "cv_pr_auc": round(cv_pr_auc, 6),
                "cv_roc_auc": round(cv_roc_auc, 6),
                "cv_brier": round(cv_brier, 6),
                "oof_tau_star": model_tau_star,
                "oof_tau_f2": model_tau_f2,
                "oof_f2_at_tau_star": oof_econ_star["f2"],
                "oof_profit_per_app_star": oof_econ_star["profit_per_applicant"],
                "oof_profit_per_app_050": oof_econ_def["profit_per_applicant"],
                "fit_seconds": elapsed,
            }
        )
        best_estimators[model_name] = (best_est, oof_probs, search.best_params_)
        print(
            f"[{model_name}] PR-AUC={cv_pr_auc:.4f} | ROC-AUC={cv_roc_auc:.4f} | "
            f"tau*={model_tau_star:.2f} | OOF $/app=${oof_econ_star['profit_per_applicant']:.2f} ({elapsed}s)",
            flush=True,
        )

    cv_df = pd.DataFrame(cv_results).sort_values("cv_pr_auc", ascending=False).reset_index(drop=True)
    cv_df.to_csv(REPORTS_DIR / "cv_benchmark.csv", index=False)

    winner_name = str(cv_df.loc[0, "model"])
    winner_pipeline, winner_oof_probs, winner_params = best_estimators[winner_name]

    sweep_df, tau_star, tau_f2 = sweep_thresholds(y_train, winner_oof_probs)
    sweep_df.to_csv(REPORTS_DIR / "threshold_sweep.csv", index=False)

    # Evaluate untouched 20% holdout ONCE
    holdout_probs = winner_pipeline.predict_proba(X_holdout)[:, 1]
    holdout_pr_auc = float(average_precision_score(y_holdout, holdout_probs))
    holdout_roc_auc = float(roc_auc_score(y_holdout, holdout_probs))
    holdout_brier = float(brier_score_loss(y_holdout, holdout_probs))

    holdout_at_star = compute_underwriting_economics(y_holdout, holdout_probs, tau_star)
    holdout_at_default = compute_underwriting_economics(y_holdout, holdout_probs, 0.50)

    profit_lift = holdout_at_star["net_profit"] - holdout_at_default["net_profit"]
    profit_lift_per_app = holdout_at_star["profit_per_applicant"] - holdout_at_default["profit_per_applicant"]
    cost_reduction = holdout_at_default["asymmetric_cost"] - holdout_at_star["asymmetric_cost"]

    saved_figures = generate_figures(
        cv_df=cv_df,
        sweep_df=sweep_df,
        tau_star=tau_star,
        y_holdout=y_holdout,
        holdout_probs=holdout_probs,
        holdout_at_star=holdout_at_star,
        holdout_at_default=holdout_at_default,
        age_deciles_path=REPORTS_DIR / "sql_age_deciles.csv",
    )

    metrics_summary = {
        "dataset": {
            "total_rows": int(len(df)),
            "train_rows": int(len(X_train)),
            "holdout_rows": int(len(X_holdout)),
            "base_default_rate": round(float(np.mean(y)), 6),
        },
        "unit_economics": {
            "unit_yield_tn_usd": UNIT_YIELD_TN,
            "unit_loss_fn_usd": UNIT_LOSS_FN,
            "unit_opp_cost_fp_usd": UNIT_OPP_COST_FP,
            "theoretical_bayes_breakeven": round(UNIT_YIELD_TN / (UNIT_YIELD_TN + UNIT_LOSS_FN), 4),
        },
        "winning_model": {
            "name": winner_name,
            "best_params": winner_params,
            "optimal_threshold_tau_star": tau_star,
            "f2_maximizing_threshold_oof": tau_f2,
        },
        "cv_benchmark": cv_results,
        "holdout_evaluation": {
            "pr_auc": round(holdout_pr_auc, 6),
            "roc_auc": round(holdout_roc_auc, 6),
            "brier_score": round(holdout_brier, 6),
            "at_optimal_tau": holdout_at_star,
            "at_default_050": holdout_at_default,
            "profit_lift_vs_050_usd": round(float(profit_lift), 2),
            "profit_lift_per_applicant_usd": round(float(profit_lift_per_app), 2),
            "asymmetric_cost_reduction_usd": round(float(cost_reduction), 2),
        },
        "figures": saved_figures,
    }

    (REPORTS_DIR / "metrics_summary.json").write_text(
        json.dumps(metrics_summary, indent=2), encoding="utf-8"
    )

    bundle = {
        "pipeline": winner_pipeline,
        "model_name": winner_name,
        "best_params": winner_params,
        "optimal_threshold": tau_star,
        "default_threshold": 0.50,
        "raw_feature_columns": RAW_FEATURE_COLUMNS,
        "unit_economics": metrics_summary["unit_economics"],
        "metrics_summary": metrics_summary,
    }
    joblib.dump(bundle, MODELS_DIR / "credit_underwriter.joblib", compress=3)

    return metrics_summary


if __name__ == "__main__":
    summary = train_and_evaluate()
    h = summary["holdout_evaluation"]
    print("\n=== Untouched 20% Holdout Summary ===")
    print(f"Winner:    {summary['winning_model']['name']}")
    print(f"tau*:      {summary['winning_model']['optimal_threshold_tau_star']:.2f}")
    print(f"PR-AUC:    {h['pr_auc']:.4f} | ROC-AUC: {h['roc_auc']:.4f} | Brier: {h['brier_score']:.4f}")
    print(
        f"Profit@tau*: ${h['at_optimal_tau']['net_profit']:,.0f} "
        f"(${h['at_optimal_tau']['profit_per_applicant']:.2f}/app, F2={h['at_optimal_tau']['f2']:.4f})"
    )
    print(
        f"Profit@0.50: ${h['at_default_050']['net_profit']:,.0f} "
        f"(${h['at_default_050']['profit_per_applicant']:.2f}/app, F2={h['at_default_050']['f2']:.4f})"
    )
    print(f"Profit Lift: +${h['profit_lift_vs_050_usd']:,.0f} (+${h['profit_lift_per_applicant_usd']:.2f}/app)")
