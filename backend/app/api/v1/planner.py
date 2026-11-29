"""Privacy-minimizing planner endpoints; routine text is handled in memory only."""

from fastapi import APIRouter

from backend.app.schemas.planner import (
    PlannerRuntimeStatus,
    RoutineInterpretationResult,
    RoutineTextRequest,
)
from backend.app.services.planner import interpret_routine_text, planner_service

router = APIRouter(prefix="/planner", tags=["planner"])


@router.get("/status", response_model=PlannerRuntimeStatus)
def planner_status() -> PlannerRuntimeStatus:
    """Report provider gate without exposing model credentials or runtime details."""
    return PlannerRuntimeStatus(**planner_service.runtime_status())


@router.post("/routine", response_model=RoutineInterpretationResult)
def parse_routine(request: RoutineTextRequest) -> RoutineInterpretationResult:
    """Parse generic time/activity syntax; request text is not logged or persisted."""
    return interpret_routine_text(request.description)
