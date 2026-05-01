"""FastAPI compose root."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from redis import Redis

from fastapi import FastAPI

from fastapi.middleware.cors import CORSMiddleware

from whitebox_lab.config.settings import Settings

from whitebox_lab.infrastructure.redis_client import create_redis_connection

from whitebox_lab.web.routers import health, inventory, payments


def create_application() -> FastAPI:
    """Factory used by uvicorn and contract tests."""

    settings = Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        conn: Redis = create_redis_connection(settings)

        app.state.settings = settings

        app.state.redis = conn

        yield

        conn.close()

    app = FastAPI(
        title=settings.app_name,
        description=(
            "Enterprise-style ingress: validated DTOs, Redis idempotency/facets, Streams audit, inventory projections."
        ),
        version="2.0.0",
        lifespan=lifespan,
    )

    if settings.cors_origins_list:

        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins_list,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    app.include_router(payments.router, prefix="/api", tags=["payments"])

    app.include_router(inventory.router, prefix="/api", tags=["inventory"])

    app.include_router(health.router, tags=["health"])

    return app
