"""Health and Readiness API Endpoints"""

import os
from datetime import datetime, timezone
from fastapi import APIRouter
from backend.app.core.config import settings
from backend.app.schemas.health import HealthResponse, ReadinessResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
async def get_health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        app_name=settings.APP_NAME,
        version=settings.VERSION,
        environment=settings.ENVIRONMENT,
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/ready", response_model=ReadinessResponse)
async def get_readiness() -> ReadinessResponse:
    checks = {
        "configuration": "ok",
        "source_registry": "ok" if os.path.exists("data/source_registry.json") else "missing",
        "policy_registry": "ok" if os.path.exists("data/policy_registry.json") else "missing",
        "action_library": "ok" if os.path.exists("data/action_library.json") else "missing",
    }
    all_ok = all(status == "ok" for status in checks.values())
    return ReadinessResponse(
        status="ready" if all_ok else "degraded",
        checks=checks,
        timestamp=datetime.now(timezone.utc),
    )
