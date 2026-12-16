# CreditGuard — Cost-Sensitive Credit Default & Expected-Loss Underwriting Platform

CreditGuard is a standalone, end-to-end consumer credit underwriting system built on the **Give Me Some Credit** dataset (`150,000` borrowers, `6.68%` baseline 2-year severe delinquency rate). Instead of using a naive `0.50` classification cut-off, CreditGuard optimizes an asymmetric underwriting cost matrix (**FN Default Loss = -\$5,000** vs. **FP Lost Interest Yield = -\$1,200** / **TN Yield = +\$1,200**) to maximize net portfolio profit and recall-weighted `F2`.

## Architecture & Project Structure

```rust
03_creditguard_underwriting/
├── client/                                  # React + Vite + Tailwind v4 + Axios (.jsx/.js only)
│   ├── index.html                           # Inter + JetBrains Mono fonts, light Blade canvas body
│   ├── package.json
│   ├── README.md                            # Client UI & Blade design system guide
│   ├── vite.config.js                       # Configures @tailwindcss/vite & '@' -> './src' alias
│   └── src/
│       ├── components/
│       │   ├── common/
│       │   │   ├── ErrorBoundary.jsx        # React crash recovery fallback
│       │   │   └── WarmupBanner.jsx         # /health probe & offline fallback notification
│       │   ├── layout/
│       │   │   └── AppShell.jsx             # Fixed 240px navy sidebar & scrollable viewport
│       │   ├── ui/
│       │   │   ├── Badge.jsx                # Status & risk-tier badges
│       │   │   ├── Button.jsx               # Blade-styled button variants
│       │   │   └── Card.jsx                 # Surface Card, CardTitle & CardDescription
│       │   └── underwriting/
│       │       ├── ApplicationControls.jsx
│       │       ├── BenchmarkDashboard.jsx
│       │       ├── DecisionSummary.jsx
│       │       └── PresetSelector.jsx
│       ├── config/
│       │   └── env.js                       # API base URL configuration
│       ├── data/
│       │   └── presets.json                 # Offline borrower presets & metrics fallback
│       ├── lib/
│       │   ├── apiClient.js                 # Axios client + health check + offline estimator
│       │   └── cn.js                        # clsx + tailwind-merge helper
│       ├── pages/
│       │   └── UnderwritingPage.jsx         # Simulator & CV/Holdout Benchmarks views
│       ├── App.jsx
│       ├── index.css                        # Tailwind v4 @theme Blade tokens & scrollbars
│       └── main.jsx
├── server/                                  # FastAPI, SQLite ETL, ML Pipeline, Notebook & Reports
│   ├── README.md                            # Step-by-step server code reading guide
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                          # FastAPI entrypoint (uvicorn app.main:app)
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── deps.py                      # FastAPI Depends(get_scoring_service) injector
│   │   │   ├── routes_health.py             # GET /health
│   │   │   └── routes_underwriting.py       # GET /presets, POST /score-application
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── config.py                    # Canonical paths & Settings singleton
│   │   │   └── constants.py                 # Unit economics, risk-tier cut-offs & StrEnums
│   │   ├── ml/
│   │   │   ├── __init__.py
│   │   │   └── features.py                  # Stateless CreditFeatureEngineer & underwriting economics
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   └── underwriting.py              # Pydantic v2 validation schemas
│   │   └── services/
│   │       ├── __init__.py
│   │       └── scoring_service.py           # ScoringService, joblib loader & presets service
│   ├── data/
│   │   └── raw/                             # cs-training.csv (gitignored; 150,000 rows)
│   ├── evaluation/
│   │   ├── __init__.py
│   │   ├── ingest_and_sql.py                # CSV -> SQLite ETL & cohort summary export
│   │   ├── train.py                         # Stratified 80/20 split, 5-fold CV, tau* sweep & holdout eval
│   │   ├── verify_system.py                 # Standalone verification (joblib parity, split, TestClient)
│   │   ├── notebooks/
│   │   │   └── 01_creditguard_walkthrough.ipynb  # Executed end-to-end walkthrough notebook
│   │   └── reports/
│   │       ├── figures/                     # 4 diagnostic Matplotlib PNGs
│   │       ├── cv_benchmark.csv
│   │       ├── metrics_summary.json
│   │       ├── split_manifest.json
│   │       ├── sql_age_deciles.csv
│   │       ├── sql_cohort_summary.json
│   │       ├── sql_income_deciles.csv
│   │       ├── sql_risk_flag_cohorts.csv
│   │       └── threshold_sweep.csv
│   ├── models/
│   │   └── credit_underwriter.joblib        # Winning HistGradientBoosting pipeline + tau* bundle
│   ├── sql/
│   │   └── credit_features.sql              # SQLite CTEs, NTILE(10) deciles, PERCENT_RANK & risk cohorts
│   └── requirements.txt
├── .gitignore
└── README.md
```

## SQLite Cohort & Data Quality Findings

Using `sql/credit_features.sql` on `150,000` raw applications (`10,026` defaults, `6.68%`):

| Data Quality / Cohort Signal | Observed Count / Metric | Underwriting Implication |
| :--- | :---: | :--- |
| Anomalous `age == 0` | `1` row | Replaced with `NaN` + missingness indicator inside `ColumnTransformer` |
| Missing `MonthlyIncome` | `29,731` rows (`19.82%`) | Avg `DebtRatio = 1673.4` yet `5.61%` default rate; captured via indicator |
| Missing `NumberOfDependents` | `3,924` rows (`2.62%`) | Imputed with median + binary missingness indicator |
| Special `96`/`98` Delinquency Codes | `269` rows | Flagged via `special_delinq_code_flag` and sanitized before counting |
| Age Decile 1 (`0–33` yrs) vs. Decile 10 (`72–109` yrs) | `11.41%` vs. `2.19%` default rate | Strong monotonic risk gradient across `NTILE(10)` age cohorts |
| Multi-Flag High Risk (`Any Delinq` + `90+d` + `DR > 1` + `Util > 1`) | `63.72%` default rate (`137 / 215`) | Nearly `10x` the baseline portfolio default rate |

## 5-Fold Stratified Cross-Validation Benchmark (120,000 Training Rows)

All models share the same leakage-safe `ColumnTransformer` + `Pipeline` (`SimpleImputer(strategy="median", add_indicator=True)` + `StandardScaler`), tuned via `GridSearchCV` on `StratifiedKFold(n_splits=5)` after freezing the `20%` (`30,000`-row) holdout split:

| Model Family | CV PR-AUC | CV ROC-AUC | CV Brier | OOF Optimal `tau*` | OOF `F2 @ tau*` | OOF Profit / App (`tau*` vs. `0.50`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **HistGradientBoosting** | **0.4005** | 0.8639 | **0.0490** | **0.17** | **0.5019** | **\$892.37** vs. \$835.99 |
| RandomForest | 0.3988 | **0.8641** | 0.0491 | 0.20 | 0.4808 | \$891.63 vs. \$831.83 |
| LogisticRegression_L1 | 0.3798 | 0.8557 | 0.0500 | 0.19 | 0.4686 | \$887.42 vs. \$833.22 |
| LogisticRegression_L2 | 0.3797 | 0.8557 | 0.0500 | 0.19 | 0.4683 | \$887.40 vs. \$833.28 |
| DecisionTree | 0.3794 | 0.8526 | 0.0498 | 0.19 | 0.4768 | \$888.49 vs. \$837.27 |

## Untouched 20% Holdout Evaluation (30,000 Borrowers)

Evaluated **once** on the frozen `30,000`-borrower holdout set using the winning `HistGradientBoosting` pipeline (`PR-AUC = 0.4041`, `ROC-AUC = 0.8684`, `Brier = 0.0488`):

| Underwriting Policy | Decision Threshold | Precision | Recall | F2 Score | Approval Rate | Net Portfolio Profit | Profit / Applicant | Asymmetric Cost |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Cost-Optimal (`tau*`)** | **0.17** | 0.3607 | **0.5661** | **0.5082** | 89.51% | **\$26,829,600** | **\$894.32** | **\$6,764,400** |
| Naive Default (`0.50`) | 0.50 | 0.6013 | 0.1880 | 0.2180 | 97.91% | \$25,154,000 | \$838.47 | \$8,440,000 |
| **Policy Lift (`tau*` vs `0.50`)** | **-0.33** | -0.2406 | **+0.3781** | **+0.2902** | -8.40% | **+\$1,675,600** | **+\$55.85** | **-\$1,675,600** |

## Canonical Borrower Presets (Live Model Output at `tau* = 0.17`)

| Preset Archetype | Default Probability (`PD`) | Decision (`tau* = 0.17`) | Risk Tier | Expected EV / Loan |
| :--- | :---: | :---: | :---: | :---: |
| Prime Low-Risk | `1.05%` (`0.010476`) | `APPROVE` | `PRIME` | `+$1,135.05` |
| Borderline High-DTI | `12.66%` (`0.126563`) | `APPROVE` | `STANDARD` | `+$415.31` |
| Severe Delinquency | `78.58%` (`0.785841`) | `DECLINE` | `HIGH_RISK` | `-\$3,672.22` |

## Reproducing & Running the Platform

```rust
# 1. Install Python dependencies (from server/)
cd server
pip install -r requirements.txt

# 2. Ingest cs-training.csv into SQLite & build cohort feature views
python -m evaluation.ingest_and_sql

# 3. Train, benchmark, optimize tau*, and evaluate untouched 20% holdout
python -u -m evaluation.train

# 4. Run standalone end-to-end verification (joblib parity, zero split overlap, FastAPI TestClient)
python -m evaluation.verify_system

# 5. Start FastAPI backend
uvicorn app.main:app --reload --port 8000

# 6. Start React + Tailwind + Axios simulator client (new terminal from project root)
cd client
npm install
npm run dev
```
