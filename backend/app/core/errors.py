"""Centralized Exception Definitions and Error Handlers"""

from fastapi import Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, Any
from backend.app.core.logging import logger


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Optional[Any] = None


class ErrorResponse(BaseModel):
    error: ErrorDetail


class VayuException(Exception):
    def __init__(self, code: str, message: str, status_code: int = status.HTTP_400_BAD_REQUEST, details: Optional[Any] = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details


class ResourceNotFoundException(VayuException):
    def __init__(self, resource: str, identifier: str):
        super().__init__(
            code="RESOURCE_NOT_FOUND",
            message=f"{resource} '{identifier}' not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class ProviderUnavailableException(VayuException):
    def __init__(self, provider: str, reason: str):
        super().__init__(
            code="PROVIDER_UNAVAILABLE",
            message=f"Air quality provider '{provider}' is currently unavailable: {reason}",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )


class AbstentionException(VayuException):
    def __init__(self, reason_code: str, message: str):
        super().__init__(
            code=f"ABSTENTION_{reason_code}",
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            details={"abstention_reason": reason_code},
        )


async def vayu_exception_handler(request: Request, exc: VayuException) -> JSONResponse:
    logger.warning("VayuException on %s %s: [%s] %s", request.method, request.url.path, exc.code, exc.message)
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": exc.message, "details": exc.details}},
    )


async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    # Keep exception messages and traceback locals out of logs because they can contain input values.
    logger.error("Unhandled exception on %s %s (error_type=%s)",
                 request.method, request.url.path, type(exc).__name__)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected internal error occurred. Please try again later.",
            }
        },
    )
