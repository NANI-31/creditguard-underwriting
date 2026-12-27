-- CreditGuard Analytical Feature Store & Cohort Risk Queries (MySQL 8.0 / TiDB Cloud)
-- Operates on `raw_borrowers` synced from data/raw/cs-training.csv

DROP TABLE IF EXISTS credit_features;

CREATE TABLE credit_features (
    borrower_id INT PRIMARY KEY,
    SeriousDlqin2yrs INT NOT NULL,
    RevolvingUtilizationOfUnsecuredLines DOUBLE NULL,
    age INT NULL,
    age_zero_flag TINYINT NOT NULL,
    age_valid INT NULL,
    age_decile INT NOT NULL,
    past_due_30_59 INT NULL,
    past_due_60_89 INT NULL,
    past_due_90_plus INT NULL,
    DebtRatio DOUBLE NULL,
    debt_ratio_pct_rank DOUBLE NOT NULL,
    debt_ratio_gt_1_flag TINYINT NOT NULL,
    debt_ratio_extreme_flag TINYINT NOT NULL,
    utilization_gt_1_flag TINYINT NOT NULL,
    MonthlyIncome DOUBLE NULL,
    missing_income_flag TINYINT NOT NULL,
    income_decile INT NOT NULL,
    open_credit_lines INT NULL,
    real_estate_loans INT NULL,
    dependents INT NULL,
    missing_dependents_flag TINYINT NOT NULL,
    special_delinq_code_flag TINYINT NOT NULL,
    any_delinquency_flag TINYINT NOT NULL,
    severe_delinquency_flag TINYINT NOT NULL,
    weighted_delinq_score INT NULL,
    INDEX idx_credit_features_target (SeriousDlqin2yrs)
);

INSERT INTO credit_features (
    borrower_id,
    SeriousDlqin2yrs,
    RevolvingUtilizationOfUnsecuredLines,
    age,
    age_zero_flag,
    age_valid,
    age_decile,
    past_due_30_59,
    past_due_60_89,
    past_due_90_plus,
    DebtRatio,
    debt_ratio_pct_rank,
    debt_ratio_gt_1_flag,
    debt_ratio_extreme_flag,
    utilization_gt_1_flag,
    MonthlyIncome,
    missing_income_flag,
    income_decile,
    open_credit_lines,
    real_estate_loans,
    dependents,
    missing_dependents_flag,
    special_delinq_code_flag,
    any_delinquency_flag,
    severe_delinquency_flag,
    weighted_delinq_score
)
WITH cleaned_base AS (
    SELECT
        borrower_id,
        SeriousDlqin2yrs,
        RevolvingUtilizationOfUnsecuredLines,
        age,
        CASE WHEN age = 0 THEN 1 ELSE 0 END AS age_zero_flag,
        CASE WHEN age = 0 THEN NULL ELSE age END AS age_valid,
        `NumberOfTime30-59DaysPastDueNotWorse` AS past_due_30_59,
        DebtRatio,
        MonthlyIncome,
        CASE WHEN MonthlyIncome IS NULL THEN 1 ELSE 0 END AS missing_income_flag,
        NumberOfOpenCreditLinesAndLoans AS open_credit_lines,
        NumberOfTimes90DaysLate AS past_due_90_plus,
        NumberRealEstateLoansOrLines AS real_estate_loans,
        `NumberOfTime60-89DaysPastDueNotWorse` AS past_due_60_89,
        NumberOfDependents AS dependents,
        CASE WHEN NumberOfDependents IS NULL THEN 1 ELSE 0 END AS missing_dependents_flag
    FROM raw_borrowers
),
cohort_windows AS (
    SELECT
        *,
        NTILE(10) OVER (ORDER BY COALESCE(age_valid, 0)) AS age_decile,
        CASE
            WHEN MonthlyIncome IS NOT NULL THEN NTILE(10) OVER (
                PARTITION BY CASE WHEN MonthlyIncome IS NOT NULL THEN 1 ELSE 0 END
                ORDER BY MonthlyIncome
            )
            ELSE 0
        END AS income_decile,
        ROUND(PERCENT_RANK() OVER (ORDER BY DebtRatio), 4) AS debt_ratio_pct_rank
    FROM cleaned_base
),
engineered AS (
    SELECT
        borrower_id,
        SeriousDlqin2yrs,
        RevolvingUtilizationOfUnsecuredLines,
        age,
        age_zero_flag,
        age_valid,
        age_decile,
        past_due_30_59,
        past_due_60_89,
        past_due_90_plus,
        DebtRatio,
        debt_ratio_pct_rank,
        CASE WHEN DebtRatio > 1.0 THEN 1 ELSE 0 END AS debt_ratio_gt_1_flag,
        CASE WHEN DebtRatio > 10.0 THEN 1 ELSE 0 END AS debt_ratio_extreme_flag,
        CASE WHEN RevolvingUtilizationOfUnsecuredLines > 1.0 THEN 1 ELSE 0 END AS utilization_gt_1_flag,
        MonthlyIncome,
        missing_income_flag,
        income_decile,
        open_credit_lines,
        real_estate_loans,
        dependents,
        missing_dependents_flag,
        CASE
            WHEN past_due_30_59 IN (96, 98)
              OR past_due_60_89 IN (96, 98)
              OR past_due_90_plus IN (96, 98)
            THEN 1 ELSE 0
        END AS special_delinq_code_flag,
        CASE
            WHEN past_due_30_59 > 0 OR past_due_60_89 > 0 OR past_due_90_plus > 0
            THEN 1 ELSE 0
        END AS any_delinquency_flag,
        CASE WHEN past_due_90_plus > 0 THEN 1 ELSE 0 END AS severe_delinquency_flag,
        (
            CASE WHEN COALESCE(past_due_30_59, 0) IN (96, 98) THEN 0 ELSE COALESCE(past_due_30_59, 0) END
            + 2 * (CASE WHEN COALESCE(past_due_60_89, 0) IN (96, 98) THEN 0 ELSE COALESCE(past_due_60_89, 0) END)
            + 3 * (CASE WHEN COALESCE(past_due_90_plus, 0) IN (96, 98) THEN 0 ELSE COALESCE(past_due_90_plus, 0) END)
        ) AS weighted_delinq_score
    FROM cohort_windows
)
SELECT
    borrower_id,
    SeriousDlqin2yrs,
    RevolvingUtilizationOfUnsecuredLines,
    age,
    age_zero_flag,
    age_valid,
    age_decile,
    past_due_30_59,
    past_due_60_89,
    past_due_90_plus,
    DebtRatio,
    debt_ratio_pct_rank,
    debt_ratio_gt_1_flag,
    debt_ratio_extreme_flag,
    utilization_gt_1_flag,
    MonthlyIncome,
    missing_income_flag,
    income_decile,
    open_credit_lines,
    real_estate_loans,
    dependents,
    missing_dependents_flag,
    special_delinq_code_flag,
    any_delinquency_flag,
    severe_delinquency_flag,
    weighted_delinq_score
FROM engineered;

CREATE OR REPLACE VIEW v_cohort_age_decile AS
SELECT
    age_decile,
    COUNT(*) AS borrower_count,
    MIN(age) AS min_age,
    MAX(age) AS max_age,
    SUM(SeriousDlqin2yrs) AS default_count,
    ROUND(100.0 * AVG(SeriousDlqin2yrs), 2) AS default_rate_pct,
    ROUND(AVG(RevolvingUtilizationOfUnsecuredLines), 3) AS avg_utilization
FROM credit_features
GROUP BY age_decile
ORDER BY age_decile;

CREATE OR REPLACE VIEW v_cohort_income_decile AS
SELECT
    income_decile,
    COUNT(*) AS borrower_count,
    ROUND(AVG(MonthlyIncome), 2) AS avg_monthly_income,
    ROUND(AVG(DebtRatio), 2) AS avg_debt_ratio,
    SUM(SeriousDlqin2yrs) AS default_count,
    ROUND(100.0 * AVG(SeriousDlqin2yrs), 2) AS default_rate_pct
FROM credit_features
GROUP BY income_decile
ORDER BY income_decile;

CREATE OR REPLACE VIEW v_cohort_risk_flags AS
SELECT
    any_delinquency_flag,
    severe_delinquency_flag,
    debt_ratio_gt_1_flag,
    utilization_gt_1_flag,
    COUNT(*) AS borrower_count,
    SUM(SeriousDlqin2yrs) AS default_count,
    ROUND(100.0 * AVG(SeriousDlqin2yrs), 2) AS default_rate_pct
FROM credit_features
GROUP BY any_delinquency_flag, severe_delinquency_flag, debt_ratio_gt_1_flag, utilization_gt_1_flag
ORDER BY default_rate_pct DESC;
