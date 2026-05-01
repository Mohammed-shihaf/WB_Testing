"""Process + dependency probes."""

from __future__ import annotations

from redis.exceptions import RedisError

from fastapi import APIRouter, HTTPException, Request

router = APIRouter()


@router.get("/health/live")
def live() -> dict[str, str]:
    return {"status": "alive"}


@router.get("/health/ready")
def ready(request: Request) -> dict[str, str]:
    redis_conn = getattr(request.app.state, "redis", None)

    if redis_conn is None:

        raise HTTPException(status_code=503, detail="redis_not_initialized")

    try:

        redis_conn.ping()

    except RedisError as exc:  # pragma: no cover - defensive

        raise HTTPException(status_code=503, detail=f"redis_unavailable:{exc.__class__.__name__}") from exc

    return {"status": "ready"}
