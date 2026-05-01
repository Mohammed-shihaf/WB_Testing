"""Redis connection factory."""

from __future__ import annotations

from typing import TYPE_CHECKING

import redis

from whitebox_lab.config.settings import Settings

if TYPE_CHECKING:
    from redis import Redis


def create_redis_connection(settings: Settings) -> Redis:
    """Create a synchronous Redis client with enterprise-grade timeouts."""

    return redis.Redis.from_url(
        settings.redis_url_str,
        encoding="utf-8",
        decode_responses=True,
        health_check_interval=settings.redis_health_check_interval,
        socket_connect_timeout=settings.redis_socket_connect_timeout,
        socket_timeout=settings.redis_socket_timeout,
        retry_on_timeout=settings.redis_retry_on_timeout,
    )
