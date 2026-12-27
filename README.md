# CreditGuard — Cost-Sensitive Credit Default & Expected-Loss Underwriting Platform

CreditGuard is a standalone, end-to-end consumer credit underwriting system built on the **Give Me Some Credit** dataset (`150,000` borrowers, `6.68%` baseline 2-year severe delinquency rate). Instead of using a naive `0.50` classification cut-off, CreditGuard optimizes an asymmetric underwriting cost matrix on a standard `₹1,00,000` loan (**FN Default Loss = -₹50,000** vs. **FP Lost Interest Yield = -₹12,000** / **TN Yield = +₹12,000**) to maximize net portfolio profit, Recall, and `F1`.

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
│       │       ├── AuditLogPanel.jsx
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
│   │   │   └── routes_underwriting.py       # GET /presets, POST /score-application, GET /audit-logs
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── config.py                    # Canonical paths, .env loader & Settings singleton
│   │   │   └── constants.py                 # Unit economics, risk-tier cut-offs & StrEnums
│   │   ├── ml/
│   │   │   ├── __init__.py
│   │   │   └── features.py                  # Stateless CreditFeatureEngineer & underwriting economics
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   └── underwriting.py              # Pydantic v2 validation schemas
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── mysql_store.py               # PyMySQL + TLS helper for TiDB Cloud audit logging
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
│   │   └── credit_underwriter.joblib        # Winning RandomForest pipeline + tau* bundle
│   ├── sql/
│   │   ├── credit_features.sql              # SQLite CTEs, NTILE(10) deciles, PERCENT_RANK & risk cohorts
│   │   └── credit_features_mysql.sql        # TiDB Cloud / MySQL 8.0 warehouse & cohort views
│   ├── .env.example                         # TIDB_* environment variable template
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

All models share the same leakage-safe `ColumnTransformer` + `Pipeline` (`SimpleImputer(strategy="median", add_indicator=True)` + `StandardScaler`), tuned via `GridSearchCV` (`refit="f1"`) on `StratifiedKFold(n_splits=5)` after freezing the `20%` (`30,000`-row) holdout split:

| Model Family | CV Accuracy (0.50) | CV F1 (0.50) | OOF Optimal `tau*` | OOF `F1 @ tau*` | OOF `Recall @ tau*` | OOF Profit / App (`tau*` vs. `0.50`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **RandomForest** | **0.9368** | 0.2587 | **0.20** | **0.4408** | 0.5118 | **₹8,916.33** vs. ₹8,318.28 |
| LogisticRegression_L2 | 0.9367 | 0.2665 | 0.17 | 0.4297 | **0.5286** | ₹8,874.88 vs. ₹8,335.22 |
| LogisticRegression_L1 | 0.9367 | 0.2667 | 0.17 | 0.4296 | **0.5286** | ₹8,874.48 vs. ₹8,335.73 |
| DecisionTree | 0.9364 | **0.2809** | 0.20 | 0.4311 | 0.4940 | ₹8,866.95 vs. ₹8,366.58 |

## Untouched 20% Holdout Evaluation (30,000 Borrowers)

Evaluated **once** on the frozen `30,000`-borrower holdout set using the winning `RandomForest` pipeline:

| Underwriting Policy | Decision Threshold | Accuracy | Precision | Recall | F1 Score | Approval Rate | Net Portfolio Profit | Profit / Applicant | Asymmetric Cost |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Cost-Optimal (`tau*`)** | **0.20** | 0.9138 | 0.3893 | **0.5087** | **0.4411** | 91.27% | **₹26,74,90,000** | **₹8,916.33** | **₹6,84,50,000** |
| Naive Default (`0.50`) | 0.50 | **0.9371** | **0.6081** | 0.1656 | 0.2603 | 98.18% | ₹24,97,22,000 | ₹8,324.07 | ₹8,62,18,000 |
| **Policy Lift (`tau*` vs `0.50`)** | **-0.30** | -0.0233 | -0.2188 | **+0.3431** | **+0.1808** | -6.91% | **+₹1,77,68,000** | **+₹592.26** | **-₹1,77,68,000** |

## Canonical Borrower Presets (Live Model Output at `tau* = 0.20`)

| Preset Archetype | Default Probability (`PD`) | Decision (`tau* = 0.20`) | Risk Tier | Expected EV / Loan |
| :--- | :---: | :---: | :---: | :---: |
| Prime Low-Risk | `1.33%` (`0.013257`) | `APPROVE` | `PRIME` | `+₹11,178.09` |
| Borderline High-DTI | `12.47%` (`0.124652`) | `APPROVE` | `STANDARD` | `+₹4,271.58` |
| Severe Delinquency | `68.86%` (`0.688630`) | `DECLINE` | `HIGH_RISK` | `-₹30,695.07` |

## Reproducing & Running the Platform

```rust
# 1. Install Python dependencies (from server/)
cd server
pip install -r requirements.txt

# 2. Ingest cs-training.csv into SQLite (& optionally sync 150k rows + views to TiDB Cloud MySQL)
python -m evaluation.ingest_and_sql
# Optional TiDB / MySQL sync (requires TIDB_* vars in server/.env):
python -m evaluation.ingest_and_sql --mysql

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
