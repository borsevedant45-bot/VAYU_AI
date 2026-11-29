"""Read-only, evidence-filtered Action Library context endpoints."""

from fastapi import APIRouter, HTTPException

from backend.app.schemas.api import IndoorActionLibraryResponse
from backend.app.services.action_library import get_reviewed_indoor_actions


router = APIRouter(prefix="/action-library", tags=["Action Library"])


@router.get("/indoor", response_model=IndoorActionLibraryResponse)
def get_indoor_action_library() -> IndoorActionLibraryResponse:
    """Return only source-checked indoor actions with resolved evidence references."""
    try:
        return get_reviewed_indoor_actions()
    except ValueError as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "ACTION_LIBRARY_UNAVAILABLE", "message": "Reviewed action content is unavailable."},
        ) from exc
