"""Provider-backed, fail-closed plan generation endpoint."""

from fastapi import APIRouter, Depends, HTTPException

from backend.app.core.rate_limit import enforce_plan_request_limit
from backend.app.integrations.service import AirQualityService
from backend.app.schemas.api import PlanGenerationRequest, PlanGenerationResponse
from backend.app.services.orchestration import ApiOrchestrationError, generate_plan


router = APIRouter(prefix="/plans", tags=["Plans"])
air_quality_service = AirQualityService()


@router.post("", response_model=PlanGenerationResponse, dependencies=[Depends(enforce_plan_request_limit)])
async def create_plan(request: PlanGenerationRequest) -> PlanGenerationResponse:
    """Retrieve current provider context, apply data gates, and return a plan or abstention."""
    try:
        return await generate_plan(request, air_quality_service)
    except ApiOrchestrationError as exc:
        raise HTTPException(exc.status_code, detail={"code": exc.code, "message": exc.message}) from exc
