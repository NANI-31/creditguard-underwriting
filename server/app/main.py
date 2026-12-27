"""FastAPI application entrypoint serving CreditGuard cost-sensitive underwriting predictions."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_health import router as health_router
from app.api.routes_underwriting import router as underwriting_router
from app.core.config import get_cors_origins
from app.core.constants import APP_DESCRIPTION, APP_TITLE, APP_VERSION

app = FastAPI(
    title=APP_TITLE,
    description=APP_DESCRIPTION,
    version=APP_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(underwriting_router)
