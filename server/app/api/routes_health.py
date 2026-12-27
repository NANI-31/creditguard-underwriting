"""Health check API route."""

from fastapi import APIRouter

from app.schemas.underwriting import HealthResponse
from app.services.scoring_service import get_health_status

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Return service status, loaded model name, and optimal decision cut-off."""
    return get_health_status()
