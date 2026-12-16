"""Pydantic v2 request and response schemas for CreditGuard Underwriting API."""

from typing import Any, Literal, Optional
from pydantic import AliasChoices, BaseModel, ConfigDict, Field


class BorrowerApplication(BaseModel):
    """Validated credit underwriting application payload."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    revolving_utilization: float = Field(
        ...,
        ge=0.0,
        le=100000.0,
        validation_alias=AliasChoices(
            "revolving_utilization", "RevolvingUtilizationOfUnsecuredLines"
        ),
        description="Total balance on credit cards and personal lines divided by total credit limits.",
    )
    age: int = Field(
        ...,
        ge=0,
        le=120,
        description="Borrower age in years (0 treated as anomalous missingness by model).",
    )
    past_due_30_59: int = Field(
        ...,
        ge=0,
        le=100,
        validation_alias=AliasChoices(
            "past_due_30_59", "NumberOfTime30-59DaysPastDueNotWorse"
        ),
        description="Number of times 30-59 days past due in past 2 years.",
    )
    debt_ratio: float = Field(
        ...,
        ge=0.0,
        le=500000.0,
        validation_alias=AliasChoices("debt_ratio", "DebtRatio"),
        description="Monthly debt payments, alimony, and living costs divided by monthly gross income.",
    )
    monthly_income: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=10000000.0,
        validation_alias=AliasChoices("monthly_income", "MonthlyIncome"),
        description="Gross monthly income in USD (nullable).",
    )
    open_credit_lines: int = Field(
        ...,
        ge=0,
        le=100,
        validation_alias=AliasChoices(
            "open_credit_lines", "NumberOfOpenCreditLinesAndLoans"
        ),
        description="Number of open loans and lines of credit.",
    )
    past_due_90_plus: int = Field(
        ...,
        ge=0,
        le=100,
        validation_alias=AliasChoices("past_due_90_plus", "NumberOfTimes90DaysLate"),
        description="Number of times 90 days or more past due.",
    )
    real_estate_loans: int = Field(
        ...,
        ge=0,
        le=100,
        validation_alias=AliasChoices(
            "real_estate_loans", "NumberRealEstateLoansOrLines"
        ),
        description="Number of mortgage and real estate loans including HELOCs.",
    )
    past_due_60_89: int = Field(
        ...,
        ge=0,
        le=100,
        validation_alias=AliasChoices(
            "past_due_60_89", "NumberOfTime60-89DaysPastDueNotWorse"
        ),
        description="Number of times 60-89 days past due in past 2 years.",
    )
    dependents: Optional[int] = Field(
        default=0,
        ge=0,
        le=30,
        validation_alias=AliasChoices("dependents", "NumberOfDependents"),
        description="Number of dependents excluding self.",
    )
    threshold_tau: Optional[float] = Field(
        default=None,
        ge=0.05,
        le=0.95,
        description="Optional decision threshold override (defaults to optimal tau*).",
    )


class ScoringResponse(BaseModel):
    """Real-time underwriting decision and expected-loss output."""

    default_probability: float
    threshold_used: float
    optimal_threshold: float
    decision: Literal["APPROVE", "DECLINE"]
    risk_tier: Literal["PRIME", "STANDARD", "SUBPRIME", "HIGH_RISK"]
    expected_profit_usd: float
    expected_loss_usd: float
    expected_yield_usd: float
    model_name: str
    key_risk_drivers: list[str]


class HealthResponse(BaseModel):
    """Service health status."""

    status: str
    model_loaded: bool
    model_name: str
    optimal_threshold: float


class PresetBorrower(BaseModel):
    """Pre-configured borrower profile for risk simulation."""

    id: str
    label: str
    description: str
    application: dict[str, Any]
