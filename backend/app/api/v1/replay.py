"""Explicit historical replay endpoint; never returns current-data labels."""

from fastapi import APIRouter, HTTPException

from backend.app.schemas.replay import HistoricalReplayRequest, HistoricalReplayResponse
from backend.app.services.replay import HistoricalReplayError, replay_archived_forecast


router = APIRouter(prefix="/replay", tags=["Historical replay"])


@router.post("", response_model=HistoricalReplayResponse)
async def create_historical_replay(request: HistoricalReplayRequest) -> HistoricalReplayResponse:
    """Replay the pinned archive record and return a validated abstention/demo."""
    try:
        return await replay_archived_forecast(request)
    except HistoricalReplayError as exc:
        raise HTTPException(exc.status_code, detail={"code": exc.code, "message": exc.message}) from exc
