# CreditGuard Server — Step-by-Step Code Reading Guide

This guide explains **the exact order** to read every file in `server/` so you can understand how the FastAPI underwriting service, SQLite cohort ETL, cost-sensitive ML training pipeline, and verification harness work together.

---

## How Everything Connects (Big Picture)

```rust
Client Request (GET /health, GET /presets, POST /score-application)
   │
   ▼
app/main.py (FastAPI + CORS + health & underwriting routers)
   │
   ├──► Configuration & Domain Constants:
   │      core/constants.py (unit economics, risk-tier cut-offs, enums)
   │      └──► core/config.py (canonical paths + Settings instance)
   │
   ├──► Thin HTTP Routers & Dependency Injection:
   │      api/deps.py (Depends(get_scoring_service))
   │      ├──► api/routes_health.py (GET /health)
   │      └──► api/routes_underwriting.py (GET /presets, POST /score-application)
   │
   ├──► Scoring & ML Pipeline:
   │      schemas/underwriting.py (Pydantic v2 strict validation & aliases)
   │      └──► services/scoring_service.py (ScoringService + joblib bundle)
   │             └──► ml/features.py (CreditFeatureEngineer + economics math)
   │
   └──► Offline ETL, Training & Verification (evaluation/):
          sql/credit_features.sql ──► evaluation/ingest_and_sql.py (SQLite ETL)
          ──► evaluation/train.py (80/20 stratified split, 5-fold CV, tau* sweep)
          ──► evaluation/verify_system.py (joblib parity & FastAPI TestClient)
```

---

## Recommended Reading Order (4 Stages)

### Stage 1 — Configuration, Constants & App Startup
*Goal: Understand how underwriting economics constants, file paths, CORS settings, and FastAPI routers are wired.*

| Order | File | What to Look For |
| :---: | :--- | :--- |
| 1 | `requirements.txt` | Runtime & ML packages (`fastapi`, `uvicorn`, `pydantic`, `scikit-learn`, `joblib`, `pandas`, `numpy`). |
| 2 | `app/core/constants.py` | `UNIT_YIELD_TN_INR` (`₹12,000`), `UNIT_LOSS_FN_INR` (`₹50,000`), `PRIME_MAX_PD` / `STANDARD_MAX_PD` / `SUBPRIME_MAX_PD`, and `RiskTier` / `UnderwritingDecision` enums. |
| 3 | `app/core/config.py` | `SERVER_ROOT`, `MODEL_PATH`, `METRICS_PATH`, `DB_PATH`, and `Settings` (`cors_origins_list`, `settings` singleton). |
| 4 | `app/main.py` | Instantiates `app = FastAPI(...)`, registers CORS middleware, and mounts `health_router` and `underwriting_router`. |

---

### Stage 2 — Dependency Injection, Schemas & Thin Routers
*Goal: Trace how incoming HTTP requests are validated by Pydantic v2 and delegated to `ScoringService` via `Depends(...)`.*

| Order | File | What to Look For |
| :---: | :--- | :--- |
| 5 | `app/schemas/underwriting.py` | `BorrowerApplication` (field bounds, `extra="forbid"`, Kaggle alias support), `ScoringResponse`, and `HealthResponse`. |
| 6 | `app/api/deps.py` | `get_scoring_service()` cached FastAPI dependency returning `ScoringService`. |
| 7 | `app/api/routes_health.py` | Thin `GET /health` route delegating to `service.get_health_status()`. |
| 8 | `app/api/routes_underwriting.py` | Thin `GET /presets` and `POST /score-application` routes delegating to `ScoringService`. |

---

### Stage 3 — Feature Engineering & Inference Service
*Goal: Inspect how raw borrower attributes pass through the leakage-safe pipeline and produce expected-profit underwriting decisions.*

| Order | File | What to Look For |
| :---: | :--- | :--- |
| 9 | `app/ml/features.py` | Stateless `CreditFeatureEngineer` (`age==0` and `96`/`98` sanitization, log transforms, delinquency flags) and `compute_underwriting_economics()`. |
| 10 | `app/services/scoring_service.py` | `ScoringService` loading `models/credit_underwriter.joblib`, `BORROWER_PRESETS`, `classify_risk_tier()`, `build_risk_drivers()`, and `score_borrower_application()`. |

---

### Stage 4 — SQLite Cohort ETL, Training & Verification (`evaluation/`)
*Goal: See how the `150,000`-row dataset is stratified, benchmarked across 4 models (`LogisticRegression_L1`, `LogisticRegression_L2`, `DecisionTree`, `RandomForest`), threshold-optimized for `tau*`, and verified.*

| Order | File | What to Look For |
| :---: | :--- | :--- |
| 11 | `sql/credit_features.sql` | SQLite CTEs, `NTILE(10)` age/income deciles, and high-risk delinquency cohort queries. |
| 12 | `evaluation/ingest_and_sql.py` | Loads `data/raw/cs-training.csv` into `data/credit.db` and exports cohort CSV/JSON summaries. |
| 13 | `evaluation/train.py` | Freezes `80/20` stratified holdout (`split_manifest.json`), runs 5-fold CV, sweeps `tau* = 0.20`, and writes `models/credit_underwriter.joblib`. |
| 14 | `evaluation/verify_system.py` | Asserts zero train/holdout overlap, `np.isclose` joblib reload parity, and `TestClient` `/health`, `/presets`, `/score-application`, and HTTP `422` checks. |

---

## Quick Verification Commands (Run Inside `server/`)

```rust
# 1. Run standalone end-to-end verification (artifacts, split parity, TestClient)
python -m evaluation.verify_system

# 2. Start the FastAPI server and inspect Swagger UI at http://127.0.0.1:8000/docs
uvicorn app.main:app --reload --port 8000
```
