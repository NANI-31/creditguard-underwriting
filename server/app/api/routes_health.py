"""Health check API route."""

from fastapi import APIRouter, Depends

from app.api.deps import get_scoring_service
from app.schemas.underwriting import HealthResponse
from app.services.scoring_service import ScoringService

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(
    service: ScoringService = Depends(get_scoring_service),
) -> HealthResponse:
    """Return service status, loaded model name, and optimal decision cut-off."""
    return service.get_health_status()
