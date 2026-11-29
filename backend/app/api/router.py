"""VAYU API v1 Central Router"""

from fastapi import APIRouter
from backend.app.api.v1 import actions, claims, context, health, planner, plans, replay

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(claims.router)
api_router.include_router(claims.receipt_router)
api_router.include_router(planner.router)
api_router.include_router(context.router)
api_router.include_router(plans.router)
api_router.include_router(actions.router)
api_router.include_router(replay.router)
