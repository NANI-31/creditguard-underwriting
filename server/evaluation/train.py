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
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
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
    compute_underwriting_economics,
    engineer_features,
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
    """Assemble preprocessor -> classifier pipeline."""
    return Pipeline(
        steps=[
            ("preprocess", build_preprocessor()),
            ("clf", classifier),
        ]
    )


def sweep_thresholds(y_true: np.ndarray, y_prob: np.ndarray) -> tuple[pd.DataFrame, float, float]:
    """Sweep tau in [0.05, 0.95] and return sweep DataFrame, profit-optimal tau*, and F1-optimal tau."""
    taus = np.round(np.arange(0.05, 0.96, 0.01), 2)
    rows = [compute_underwriting_economics(y_true, y_prob, float(tau)) for tau in taus]
    sweep_df = pd.DataFrame(rows)
    best_profit_idx = int(sweep_df["net_profit"].idxmax())
    best_f1_idx = int(sweep_df["f1"].idxmax())
    tau_star = float(sweep_df.loc[best_profit_idx, "threshold"])
    tau_f1 = float(sweep_df.loc[best_f1_idx, "threshold"])
    return sweep_df, tau_star, tau_f1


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

    # 1. CV Model Benchmark (OOF F1 @ tau* vs OOF F1 @ 0.50 + OOF Profit/Applicant)
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6))
    x = np.arange(len(cv_df))
    w = 0.36
    bars1 = axes[0].bar(x - w / 2, cv_df["oof_f1_at_tau_star"], width=w, label="F1 @ tau*", color="#1d4ed8")
    bars2 = axes[0].bar(x + w / 2, cv_df["cv_f1"], width=w, label="F1 @ 0.50", color="#0f766e")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(cv_df["model"], rotation=15, ha="right")
    axes[0].set_ylim(0, 0.70)
    axes[0].set_ylabel("F1 Score")
    axes[0].set_title("5-Fold CV F1 Score (Cost-Optimal tau* vs 0.50)")
    axes[0].legend(loc="upper right")
    for b in list(bars1) + list(bars2):
        h = b.get_height()
        axes[0].text(b.get_x() + b.get_width() / 2, h + 0.01, f"{h:.3f}", ha="center", va="bottom", fontsize=8)

    bars_p = axes[1].bar(x, cv_df["oof_profit_per_app_star"], width=0.52, color="#15803d")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(cv_df["model"], rotation=15, ha="right")
    axes[1].set_ylim(8750, max(cv_df["oof_profit_per_app_star"]) + 80)
    axes[1].set_ylabel("OOF Profit / Applicant (INR)")
    axes[1].set_title("5-Fold CV Profit per Applicant @ tau*")
    for b in bars_p:
        h = b.get_height()
        axes[1].text(b.get_x() + b.get_width() / 2, h + 4, f"₹{h:,.0f}", ha="center", va="bottom", fontsize=8, fontweight="bold")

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
        label="Expected Net Profit / Applicant (INR)",
    )
    ax1.axvline(tau_star, color="#b91c1c", linestyle="--", linewidth=1.8, label=f"Optimal tau* = {tau_star:.2f}")
    ax1.axvline(0.50, color="#64748b", linestyle=":", linewidth=1.8, label="Naive tau = 0.50")
    ax1.set_xlabel("Decision Threshold tau (Decline if PD >= tau)")
    ax1.set_ylabel("Net Profit per Applicant (INR)", color="#15803d")
    ax1.tick_params(axis="y", labelcolor="#15803d")

    ax2 = ax1.twinx()
    ax2.plot(
        sweep_df["threshold"],
        sweep_df["f1"],
        color="#1d4ed8",
        linewidth=2.0,
        linestyle="-.",
        label="F1 Score",
    )
    ax2.set_ylabel("F1 Score", color="#1d4ed8")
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

    # 3. Holdout Classification Metrics Across Thresholds & Policy Comparison
    holdout_sweep, _, _ = sweep_thresholds(y_holdout, holdout_probs)
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6))

    axes[0].plot(holdout_sweep["threshold"], holdout_sweep["precision"], label="Precision", color="#0f766e", linewidth=2.1)
    axes[0].plot(holdout_sweep["threshold"], holdout_sweep["recall"], label="Recall", color="#b91c1c", linewidth=2.1)
    axes[0].plot(holdout_sweep["threshold"], holdout_sweep["f1"], label="F1 Score", color="#1d4ed8", linewidth=2.2)
    axes[0].plot(holdout_sweep["threshold"], holdout_sweep["accuracy"], label="Accuracy", color="#7c3aed", linewidth=1.8, linestyle="--")
    axes[0].axvline(tau_star, color="#b91c1c", linestyle=":", linewidth=1.6, label=f"tau*={tau_star:.2f}")
    axes[0].axvline(0.50, color="#64748b", linestyle=":", linewidth=1.6, label="tau=0.50")
    axes[0].set_title("Holdout Metrics Across Thresholds (30,000 Borrowers)")
    axes[0].set_xlabel("Decision Threshold tau")
    axes[0].set_ylabel("Score")
    axes[0].set_ylim(0, 1.02)
    axes[0].legend(loc="center right", fontsize=8.5)

    metric_names = ["Accuracy", "Precision", "Recall", "F1 Score"]
    star_vals = [holdout_at_star["accuracy"], holdout_at_star["precision"], holdout_at_star["recall"], holdout_at_star["f1"]]
    def_vals = [holdout_at_default["accuracy"], holdout_at_default["precision"], holdout_at_default["recall"], holdout_at_default["f1"]]
    mx = np.arange(len(metric_names))
    b_star = axes[1].bar(mx - w / 2, star_vals, width=w, label=f"Cost-Optimal (tau*={tau_star:.2f})", color="#1d4ed8")
    b_def = axes[1].bar(mx + w / 2, def_vals, width=w, label="Naive (tau=0.50)", color="#64748b")
    axes[1].set_xticks(mx)
    axes[1].set_xticklabels(metric_names)
    axes[1].set_ylim(0, 1.08)
    axes[1].set_ylabel("Score")
    axes[1].set_title("Holdout Policy Comparison: tau* vs 0.50")
    axes[1].legend(loc="upper right", fontsize=8.5)
    for b in list(b_star) + list(b_def):
        h = b.get_height()
        axes[1].text(b.get_x() + b.get_width() / 2, h + 0.015, f"{h:.3f}", ha="center", va="bottom", fontsize=8)

    fig.tight_layout()
    p3 = FIGURES_DIR / "03_holdout_threshold_metrics.png"
    fig.savefig(p3, dpi=150)
    plt.close(fig)
    saved_files.append(p3.name)

    old_roc_fig = FIGURES_DIR / "03_holdout_roc_pr_curves.png"
    if old_roc_fig.exists():
        old_roc_fig.unlink()

    # 4. Profit & Cohort Risk Comparison
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
    labels = [f"tau* = {tau_star:.2f}", "Naive tau = 0.50"]
    profits = [holdout_at_star["net_profit"] / 1e7, holdout_at_default["net_profit"] / 1e7]
    colors = ["#15803d", "#64748b"]
    bars = axes[0].bar(labels, profits, color=colors, width=0.5)
    axes[0].set_title("Holdout Net Portfolio Profit (₹ Crores)")
    axes[0].set_ylabel("Net Profit (₹ Crores)")
    for b in bars:
        h = b.get_height()
        axes[0].text(b.get_x() + b.get_width() / 2, h + 0.3, f"₹{h:.2f} Cr", ha="center", va="bottom", fontweight="bold")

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
    X_train_eng = engineer_features(X_train)
    X_holdout_eng = engineer_features(X_holdout)

    candidates = [
        (
            "LogisticRegression_L1",
            LogisticRegression,
            {"solver": "liblinear", "l1_ratio": 1.0, "tol": 1e-3, "max_iter": 300, "random_state": RANDOM_STATE},
            {"clf__C": [0.05, 0.25, 1.0]},
        ),
        (
            "LogisticRegression_L2",
            LogisticRegression,
            {"solver": "liblinear", "l1_ratio": 0.0, "tol": 1e-3, "max_iter": 300, "random_state": RANDOM_STATE},
            {"clf__C": [0.05, 0.25, 1.0]},
        ),
        (
            "DecisionTree",
            DecisionTreeClassifier,
            {"random_state": RANDOM_STATE},
            {"clf__max_depth": [5, 8], "clf__min_samples_leaf": [50, 150]},
        ),
        (
            "RandomForest",
            RandomForestClassifier,
            {"n_estimators": 100, "random_state": RANDOM_STATE, "n_jobs": -1},
            {"clf__max_depth": [8, 12], "clf__min_samples_leaf": [40]},
        ),
    ]

    cv_results = []
    best_estimators = {}

    for model_name, model_cls, fixed_params, param_grid in candidates:
        t0 = time.perf_counter()
        pipe = build_pipeline(model_cls(**fixed_params))
        n_jobs_cv = 1 if model_name == "RandomForest" else 4
        search = GridSearchCV(
            estimator=pipe,
            param_grid=param_grid,
            scoring={
                "f1": "f1",
                "accuracy": "accuracy",
                "precision": "precision",
                "recall": "recall",
            },
            refit="f1",
            cv=cv,
            n_jobs=n_jobs_cv,
            verbose=0,
        )
        search.fit(X_train_eng, y_train)
        best_est = search.best_estimator_

        best_clf_params = {k.replace("clf__", ""): v for k, v in search.best_params_.items()}
        oof_probs = np.zeros(len(X_train_eng), dtype=float)
        for fold_train_idx, fold_val_idx in cv.split(X_train_eng, y_train):
            fold_pipe = build_pipeline(model_cls(**fixed_params, **best_clf_params))
            fold_pipe.fit(X_train_eng.iloc[fold_train_idx], y_train[fold_train_idx])
            oof_probs[fold_val_idx] = fold_pipe.predict_proba(X_train_eng.iloc[fold_val_idx])[:, 1]

        oof_preds_050 = (oof_probs >= 0.50).astype(int)

        cv_accuracy = float(accuracy_score(y_train, oof_preds_050))
        cv_precision = float(precision_score(y_train, oof_preds_050, zero_division=0))
        cv_recall = float(recall_score(y_train, oof_preds_050, zero_division=0))
        cv_f1 = float(f1_score(y_train, oof_preds_050, zero_division=0))

        _, model_tau_star, model_tau_f1 = sweep_thresholds(y_train, oof_probs)
        oof_econ_star = compute_underwriting_economics(y_train, oof_probs, model_tau_star)
        oof_econ_def = compute_underwriting_economics(y_train, oof_probs, 0.50)
        elapsed = round(time.perf_counter() - t0, 2)

        cv_results.append(
            {
                "model": model_name,
                "best_params": json.dumps(search.best_params_),
                "cv_accuracy": round(cv_accuracy, 6),
                "cv_precision": round(cv_precision, 6),
                "cv_recall": round(cv_recall, 6),
                "cv_f1": round(cv_f1, 6),
                "oof_tau_star": model_tau_star,
                "oof_tau_f1": model_tau_f1,
                "oof_accuracy_at_tau_star": oof_econ_star["accuracy"],
                "oof_precision_at_tau_star": oof_econ_star["precision"],
                "oof_recall_at_tau_star": oof_econ_star["recall"],
                "oof_f1_at_tau_star": oof_econ_star["f1"],
                "oof_profit_per_app_star": oof_econ_star["profit_per_applicant"],
                "oof_profit_per_app_050": oof_econ_def["profit_per_applicant"],
                "fit_seconds": elapsed,
            }
        )
        best_estimators[model_name] = (best_est, oof_probs, search.best_params_)
        print(
            f"[{model_name}] Acc(0.50)={cv_accuracy:.4f} | F1(0.50)={cv_f1:.4f} | "
            f"tau*={model_tau_star:.2f} | F1@tau*={oof_econ_star['f1']:.4f} | "
            f"OOF ₹/app=₹{oof_econ_star['profit_per_applicant']:,.2f} ({elapsed}s)",
            flush=True,
        )

    cv_df = pd.DataFrame(cv_results).sort_values("oof_profit_per_app_star", ascending=False).reset_index(drop=True)
    cv_df.to_csv(REPORTS_DIR / "cv_benchmark.csv", index=False)

    winner_name = str(cv_df.loc[0, "model"])
    winner_pipeline, winner_oof_probs, winner_params = best_estimators[winner_name]

    sweep_df, tau_star, tau_f1 = sweep_thresholds(y_train, winner_oof_probs)
    sweep_df.to_csv(REPORTS_DIR / "threshold_sweep.csv", index=False)

    # Evaluate untouched 20% holdout ONCE
    holdout_probs = winner_pipeline.predict_proba(X_holdout_eng)[:, 1]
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
            "unit_yield_tn_inr": UNIT_YIELD_TN,
            "unit_loss_fn_inr": UNIT_LOSS_FN,
            "unit_opp_cost_fp_inr": UNIT_OPP_COST_FP,
            "theoretical_bayes_breakeven": round(UNIT_YIELD_TN / (UNIT_YIELD_TN + UNIT_LOSS_FN), 4),
        },
        "winning_model": {
            "name": winner_name,
            "best_params": winner_params,
            "optimal_threshold_tau_star": tau_star,
            "f1_maximizing_threshold_oof": tau_f1,
        },
        "cv_benchmark": cv_results,
        "holdout_evaluation": {
            "at_optimal_tau": holdout_at_star,
            "at_default_050": holdout_at_default,
            "profit_lift_vs_050_inr": round(float(profit_lift), 2),
            "profit_lift_per_applicant_inr": round(float(profit_lift_per_app), 2),
            "asymmetric_cost_reduction_inr": round(float(cost_reduction), 2),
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
    print(
        f"Policy@tau*: Acc={h['at_optimal_tau']['accuracy']:.4f}, Prec={h['at_optimal_tau']['precision']:.4f}, "
        f"Rec={h['at_optimal_tau']['recall']:.4f}, F1={h['at_optimal_tau']['f1']:.4f}, "
        f"Profit=₹{h['at_optimal_tau']['net_profit']:,.0f} (₹{h['at_optimal_tau']['profit_per_applicant']:,.2f}/app)"
    )
    print(
        f"Policy@0.50: Acc={h['at_default_050']['accuracy']:.4f}, Prec={h['at_default_050']['precision']:.4f}, "
        f"Rec={h['at_default_050']['recall']:.4f}, F1={h['at_default_050']['f1']:.4f}, "
        f"Profit=₹{h['at_default_050']['net_profit']:,.0f} (₹{h['at_default_050']['profit_per_applicant']:,.2f}/app)"
    )
    print(f"Profit Lift: +₹{h['profit_lift_vs_050_inr']:,.0f} (+₹{h['profit_lift_per_applicant_inr']:,.2f}/app)")
