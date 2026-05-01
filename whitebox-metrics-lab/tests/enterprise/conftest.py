"""Enterprise integration surface (FastAPI + fakeredis)."""

from __future__ import annotations

import fakeredis

import pytest

from fakeredis import FakeRedis

from fastapi.testclient import TestClient

from whitebox_lab.web.main import create_application


@pytest.fixture(name="fake_redis_conn")

def _fake_redis_conn() -> FakeRedis:

    return fakeredis.FakeRedis(decode_responses=True)


@pytest.fixture(name="monkeypatched_app")

def _monkeypatched_app(fake_redis_conn: FakeRedis, monkeypatch: pytest.MonkeyPatch):

    monkeypatch.setattr(
        "whitebox_lab.infrastructure.redis_client.create_redis_connection",
        lambda _settings: fake_redis_conn,
    )

    return create_application()


@pytest.fixture(name="client")

def _client(monkeypatched_app) -> TestClient:

    return TestClient(monkeypatched_app)
