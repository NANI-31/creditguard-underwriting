"""Shared leakage-safe feature engineering and underwriting economics for CreditGuard."""

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.metrics import confusion_matrix, fbeta_score, precision_score, recall_score

RAW_FEATURE_COLUMNS = [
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

TARGET_COLUMN = "SeriousDlqin2yrs"

NUMERIC_MODEL_FEATURES = [
    "RevolvingUtilizationOfUnsecuredLines",
    "log1p_utilization",
    "age_clean",
    "past_due_30_59_clean",
    "past_due_60_89_clean",
    "past_due_90_plus_clean",
    "DebtRatio",
    "log1p_debt_ratio",
    "MonthlyIncome",
    "log1p_monthly_income",
    "NumberOfOpenCreditLinesAndLoans",
    "NumberRealEstateLoansOrLines",
    "NumberOfDependents",
    "weighted_delinq_score",
    "real_estate_line_ratio",
]

FLAG_MODEL_FEATURES = [
    "age_zero_flag",
    "special_delinq_code_flag",
    "any_delinquency_flag",
    "severe_delinquency_flag",
    "debt_ratio_gt_1_flag",
    "utilization_gt_1_flag",
]

# Asymmetric underwriting unit economics (per $10,000 average 24-month facility)
UNIT_YIELD_TN = 1200.0        # Net interest margin on performing approved loan
UNIT_LOSS_FN = 5000.0         # Expected loss given default on approved defaulter
UNIT_OPP_COST_FP = 1200.0     # Lost interest margin on declined performing applicant


class CreditFeatureEngineer(BaseEstimator, TransformerMixin):
    """Stateless row-level feature engineering transformer (zero cross-row leakage)."""

    def fit(self, X: pd.DataFrame, y=None):
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        df = X.copy()
        for col in RAW_FEATURE_COLUMNS:
            if col not in df.columns:
                df[col] = np.nan
            df[col] = pd.to_numeric(df[col], errors="coerce")

        util = df["RevolvingUtilizationOfUnsecuredLines"].to_numpy(dtype=float)
        age = df["age"].to_numpy(dtype=float)
        p30 = df["NumberOfTime30-59DaysPastDueNotWorse"].to_numpy(dtype=float)
        p60 = df["NumberOfTime60-89DaysPastDueNotWorse"].to_numpy(dtype=float)
        p90 = df["NumberOfTimes90DaysLate"].to_numpy(dtype=float)
        debt_ratio = df["DebtRatio"].to_numpy(dtype=float)
        income = df["MonthlyIncome"].to_numpy(dtype=float)
        open_lines = df["NumberOfOpenCreditLinesAndLoans"].to_numpy(dtype=float)
        re_loans = df["NumberRealEstateLoansOrLines"].to_numpy(dtype=float)
        dependents = df["NumberOfDependents"].to_numpy(dtype=float)

        age_zero_flag = np.where(np.isnan(age), 0.0, (age == 0).astype(float))
        age_clean = np.where(age == 0, np.nan, age)

        special_96_98 = (
            np.isin(p30, [96, 98]) | np.isin(p60, [96, 98]) | np.isin(p90, [96, 98])
        ).astype(float)

        p30_clean = np.where(np.isin(p30, [96, 98]), np.nan, p30)
        p60_clean = np.where(np.isin(p60, [96, 98]), np.nan, p60)
        p90_clean = np.where(np.isin(p90, [96, 98]), np.nan, p90)

        p30_zero = np.nan_to_num(p30_clean, nan=0.0)
        p60_zero = np.nan_to_num(p60_clean, nan=0.0)
        p90_zero = np.nan_to_num(p90_clean, nan=0.0)

        weighted_delinq = p30_zero + 2.0 * p60_zero + 3.0 * p90_zero
        any_delinq = (
            (np.nan_to_num(p30, nan=0.0) > 0)
            | (np.nan_to_num(p60, nan=0.0) > 0)
            | (np.nan_to_num(p90, nan=0.0) > 0)
        ).astype(float)
        severe_delinq = (np.nan_to_num(p90, nan=0.0) > 0).astype(float)

        out = pd.DataFrame(index=df.index)
        out["RevolvingUtilizationOfUnsecuredLines"] = np.clip(util, 0.0, 20.0)
        out["log1p_utilization"] = np.log1p(np.clip(util, 0.0, None))
        out["age_clean"] = age_clean
        out["past_due_30_59_clean"] = p30_clean
        out["past_due_60_89_clean"] = p60_clean
        out["past_due_90_plus_clean"] = p90_clean
        out["DebtRatio"] = np.clip(debt_ratio, 0.0, 500.0)
        out["log1p_debt_ratio"] = np.log1p(np.clip(debt_ratio, 0.0, None))
        out["MonthlyIncome"] = np.clip(income, 0.0, 250000.0)
        out["log1p_monthly_income"] = np.log1p(np.clip(income, 0.0, None))
        out["NumberOfOpenCreditLinesAndLoans"] = open_lines
        out["NumberRealEstateLoansOrLines"] = re_loans
        out["NumberOfDependents"] = dependents
        out["weighted_delinq_score"] = weighted_delinq
        out["real_estate_line_ratio"] = np.where(
            np.isnan(re_loans) | np.isnan(open_lines),
            np.nan,
            re_loans / (np.clip(open_lines, 0.0, None) + 1.0),
        )
        out["age_zero_flag"] = age_zero_flag
        out["special_delinq_code_flag"] = special_96_98
        out["any_delinquency_flag"] = any_delinq
        out["severe_delinquency_flag"] = severe_delinq
        out["debt_ratio_gt_1_flag"] = np.where(np.isnan(debt_ratio), 0.0, (debt_ratio > 1.0).astype(float))
        out["utilization_gt_1_flag"] = np.where(np.isnan(util), 0.0, (util > 1.0).astype(float))
        return out


def compute_underwriting_economics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float) -> dict:
    """Compute confusion counts, F2, net portfolio profit, and asymmetric cost at threshold."""
    y_true_arr = np.asarray(y_true, dtype=int)
    y_prob_arr = np.asarray(y_prob, dtype=float)
    y_pred = (y_prob_arr >= threshold).astype(int)

    tn, fp, fn, tp = (
        int(v)
        for v in confusion_matrix(y_true_arr, y_pred, labels=[0, 1]).ravel()
    )

    precision = float(precision_score(y_true_arr, y_pred, zero_division=0))
    recall = float(recall_score(y_true_arr, y_pred, zero_division=0))
    f2 = float(fbeta_score(y_true_arr, y_pred, beta=2.0, zero_division=0))

    # Net Booked Profit: TN earns yield, FN incurs default loss; declined loans yield 0
    net_profit = tn * UNIT_YIELD_TN - fn * UNIT_LOSS_FN
    # Asymmetric Misclassification Cost (Regret): FN default loss + FP lost yield
    asymmetric_cost = fn * UNIT_LOSS_FN + fp * UNIT_OPP_COST_FP
    approval_rate = (tn + fn) / len(y_true_arr) if len(y_true_arr) > 0 else 0.0

    return {
        "threshold": round(float(threshold), 4),
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": round(float(precision), 6),
        "recall": round(float(recall), 6),
        "f2": round(float(f2), 6),
        "approval_rate": round(float(approval_rate), 6),
        "net_profit": float(net_profit),
        "profit_per_applicant": round(float(net_profit / len(y_true_arr)), 2),
        "asymmetric_cost": float(asymmetric_cost),
        "cost_per_applicant": round(float(asymmetric_cost / len(y_true_arr)), 2),
    }
