"""Shared application constants, domain enums, and underwriting policy thresholds."""

import os
from enum import StrEnum

APP_NAME = "creditguard-underwriting-api"
APP_TITLE = "CreditGuard Underwriting API"
APP_DESCRIPTION = "Cost-sensitive consumer credit default & expected-loss underwriting service."
APP_VERSION = "1.0.0"
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

# Asymmetric underwriting unit economics (per $10,000 average 24-month facility)
UNIT_YIELD_TN_USD = 1200.0
UNIT_LOSS_FN_USD = 5000.0
UNIT_OPP_COST_FP_USD = 1200.0

# Discrete PD cut-offs for underwriting risk tiers
PRIME_MAX_PD = 0.06
STANDARD_MAX_PD = 0.15
SUBPRIME_MAX_PD = 0.30


class UnderwritingDecision(StrEnum):
    APPROVE = "APPROVE"
    DECLINE = "DECLINE"


class RiskTier(StrEnum):
    PRIME = "PRIME"
    STANDARD = "STANDARD"
    SUBPRIME = "SUBPRIME"
    HIGH_RISK = "HIGH_RISK"
