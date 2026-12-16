"""Underwriting simulation & scoring API routes."""

from fastapi import APIRouter, Depends

from app.api.deps import get_scoring_service
from app.schemas.underwriting import BorrowerApplication, ScoringResponse
from app.services.scoring_service import ScoringService

router = APIRouter(tags=["underwriting"])


@router.get("/presets")
def get_presets(
    service: ScoringService = Depends(get_scoring_service),
) -> dict:
    """Return canonical borrower simulation presets, optimal tau*, and benchmark metrics."""
    return service.get_presets_payload()


@router.post("/score-application", response_model=ScoringResponse)
def score_application(
    payload: BorrowerApplication,
    service: ScoringService = Depends(get_scoring_service),
) -> ScoringResponse:
    """Score a validated borrower application and compute expected underwriting economics."""
    return service.score_borrower_application(payload)
