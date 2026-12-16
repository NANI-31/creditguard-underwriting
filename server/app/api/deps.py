"""FastAPI dependency injectors for CreditGuard API routes."""

from app.services.scoring_service import ScoringService

_scoring_service = None


def get_scoring_service() -> ScoringService:
    """Return a shared ScoringService instance for route dependency injection."""
    global _scoring_service
    if _scoring_service is None:
        _scoring_service = ScoringService()
    return _scoring_service
