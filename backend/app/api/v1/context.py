"""Versioned locality and air-quality context endpoints."""

from fastapi import APIRouter, HTTPException, Query

from backend.app.integrations.service import AirQualityService, LocalityRecord
from backend.app.schemas.api import (
    ForecastContextResponse,
    LocalityContextResponse,
    ObservationContextResponse,
    ProfileValidationRequest,
    ProfileValidationResponse,
)
from backend.app.services.orchestration import (
    ApiOrchestrationError,
    locality_context,
    validate_profile,
)
from backend.app.services.air_quality_sharing import air_quality_shareability


router = APIRouter(tags=["Golden path context"])
air_quality_service = AirQualityService()


def _locality_or_404(locality_id: str) -> LocalityRecord:
    locality = air_quality_service.get_locality(locality_id)
    if locality is None:
        raise HTTPException(404, detail={"code": "LOCALITY_NOT_FOUND", "message": "Select a supported locality."})
    return locality


@router.get("/localities", response_model=list[LocalityContextResponse])
def get_localities() -> list[LocalityContextResponse]:
    """Return supported coarse locality and mapped station metadata."""
    return [locality_context(row) for row in air_quality_service.list_localities().values()]


@router.get("/localities/{locality_id}", response_model=LocalityContextResponse)
def get_locality(locality_id: str) -> LocalityContextResponse:
    return locality_context(_locality_or_404(locality_id))


@router.get("/air-quality/{locality_id}/observation", response_model=ObservationContextResponse)
async def get_observation(locality_id: str) -> ObservationContextResponse:
    """Return normalized observed/modelled context with its original provenance."""
    _locality_or_404(locality_id)
    result = await air_quality_service.get_current_observation(locality_id)
    if not result.success or result.data is None:
        raise HTTPException(503, detail={
            "code": "OBSERVATION_UNAVAILABLE",
            "message": "No validated current air-quality context is available.",
            "provider_reason": result.error_code.value if result.error_code else "PROVIDER_ERROR",
        })
    return ObservationContextResponse(
        observation=result.data,
        shareability=air_quality_shareability(result.data),
    )


@router.get("/air-quality/{locality_id}/forecast", response_model=ForecastContextResponse)
async def get_forecast(
    locality_id: str,
    hours: int = Query(default=24, ge=1, le=48),
) -> ForecastContextResponse:
    """Return the verified forecast product with native hourly and grid resolution."""
    _locality_or_404(locality_id)
    result = await air_quality_service.get_hourly_forecast(locality_id, hours=hours)
    if not result.success or result.data is None:
        raise HTTPException(503, detail={
            "code": "FORECAST_UNAVAILABLE",
            "message": "The hourly forecast is currently unavailable.",
            "provider_reason": result.error_code.value if result.error_code else "PROVIDER_ERROR",
        })
    return ForecastContextResponse(forecast=result.data)


@router.post("/profiles/validate", response_model=ProfileValidationResponse)
def validate_confirmed_profile(request: ProfileValidationRequest) -> ProfileValidationResponse:
    """Validate a full-day profile in memory; no household profile is persisted."""
    try:
        return validate_profile(request.profile, air_quality_service)
    except ApiOrchestrationError as exc:
        raise HTTPException(exc.status_code, detail={"code": exc.code, "message": exc.message}) from exc
