"""VAYU FastAPI Application Factory and Lifespan Setup"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.api.router import api_router
from backend.app.core.config import settings
from backend.app.core.errors import (
    VayuException,
    general_exception_handler,
    vayu_exception_handler,
)
from backend.app.core.logging import logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s v%s in %s mode", settings.APP_NAME, settings.VERSION, settings.ENVIRONMENT)
    logger.info("API routes mounted on %s", settings.API_V1_PREFIX)
    yield
    logger.info("Shutting down %s", settings.APP_NAME)


def create_app() -> FastAPI:
    app = FastAPI(
        title=f"{settings.APP_NAME} — Clean-Air Decision Intelligence",
        description="Backend API service for VAYU (Counterfactual Clean-Air Planner).",
        version=settings.VERSION,
        docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
        redoc_url="/redoc" if settings.ENVIRONMENT != "production" else None,
        lifespan=lifespan,
    )

    # Configure CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    # Register centralized exception handlers
    app.add_exception_handler(VayuException, vayu_exception_handler)
    app.add_exception_handler(Exception, general_exception_handler)

    # Mount API routers
    app.include_router(api_router, prefix=settings.API_V1_PREFIX)

    return app


app = create_app()
