"""Shared application constants and underwriting policy thresholds."""

import os

APP_NAME = "creditguard-underwriting-api"
APP_TITLE = "CreditGuard Underwriting API"
APP_DESCRIPTION = "Cost-sensitive consumer credit default & expected-loss underwriting service."
APP_VERSION = "1.0.0"
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

# Asymmetric underwriting unit economics (per ₹1,00,000 average 24-month facility)
UNIT_YIELD_TN_INR = 12000.0
UNIT_LOSS_FN_INR = 50000.0
UNIT_OPP_COST_FP_INR = 12000.0

# Discrete PD cut-offs for underwriting risk tiers
PRIME_MAX_PD = 0.06
STANDARD_MAX_PD = 0.15
SUBPRIME_MAX_PD = 0.30

DECISION_APPROVE = "APPROVE"
DECISION_DECLINE = "DECLINE"

TIER_PRIME = "PRIME"
TIER_STANDARD = "STANDARD"
TIER_SUBPRIME = "SUBPRIME"
TIER_HIGH_RISK = "HIGH_RISK"
