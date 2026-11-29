"""Health & Readiness API Schemas"""

from datetime import datetime
from typing import Dict
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = Field("ok", description="Overall service status")
    app_name: str = Field(..., description="Application name")
    version: str = Field(..., description="Application version")
    environment: str = Field(..., description="Active environment (e.g. development, production)")
    timestamp: datetime = Field(..., description="Current server timestamp")


class ReadinessResponse(BaseModel):
    status: str = Field("ready", description="Overall readiness status")
    checks: Dict[str, str] = Field(..., description="Status of individual system readiness checks")
    timestamp: datetime = Field(..., description="Current server timestamp")
