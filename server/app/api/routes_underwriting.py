"""Underwriting simulation & scoring API routes."""

from fastapi import APIRouter, Query

from app.schemas.underwriting import AuditLogsResponse, BorrowerApplication, ScoringResponse
from app.services.scoring_service import (
    get_audit_logs,
    get_presets_payload,
    score_borrower_application,
)

router = APIRouter(tags=["underwriting"])


@router.get("/presets")
def get_presets() -> dict:
    """Return canonical borrower simulation presets, optimal tau*, and benchmark metrics."""
    return get_presets_payload()


@router.post("/score-application", response_model=ScoringResponse)
def score_application(
    payload: BorrowerApplication,
    persist: bool = Query(default=False, description="Persist scored decision to TiDB/MySQL audit log."),
) -> ScoringResponse:
    """Score a validated borrower application and compute expected underwriting economics."""
    return score_borrower_application(payload, persist=persist)


@router.get("/audit-logs", response_model=AuditLogsResponse)
def read_audit_logs(
    limit: int = Query(default=15, ge=1, le=50),
) -> AuditLogsResponse:
    """Return recent scored underwriting applications persisted in TiDB/MySQL."""
    return get_audit_logs(limit=limit)
