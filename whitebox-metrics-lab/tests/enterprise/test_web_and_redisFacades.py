"""FastAPI + Redis façade behaviour."""

from __future__ import annotations

import pytest


@pytest.mark.enterprise
def test_openapi_surface(client) -> None:
    spec = client.get("/openapi.json")

    assert spec.status_code == 200

    schemas = spec.json()["components"]["schemas"]

    assert any(name.endswith("PaymentRouteRequest") for name in schemas)

    assert any(name.endswith("InventoryAdjustResponse") for name in schemas)


@pytest.mark.enterprise
def test_health_ready_with_stacked_redis(client) -> None:
    response = client.get("/health/ready")

    assert response.status_code == 200

    assert response.json()["status"] == "ready"


@pytest.mark.enterprise
def test_inventory_adjustment_writes_projection(client, fake_redis_conn) -> None:
    payload = {
        "sku_id": "SKU-ENT-1",
        "on_hand_units": 200,
        "reserved_units": 15,
        "reorder_point": 120,
        "inbound_units": 30,
        "outbound_units": 10,
        "correlation_id": "abcdefgh-enterprise",
        "warehouse_id": "SEA-1",
    }

    rsp = client.post("/api/v1/inventory/adjustments", json=payload)

    assert rsp.status_code == 200

    data = rsp.json()

    assert data["projection_version"] >= 1

    assert fake_redis_conn.xrange("stream:inventory:events")


@pytest.mark.enterprise
def test_payment_idempotency_and_facet_latch(client, fake_redis_conn) -> None:
    body = {
        "customer": {"tier": "premium", "balance_minor": 925_987, "overdue_days": 0},
        "base_charge_minor": 245_876,
        "discounts": ["VIPFAST"],
        "discounts_cap_minor": 88_883,
        "velocity_score": 0.71,
        "sanctioned_hit": False,
        "rollup_minors": [12_344, -8, 5_987],
        "request_id": "gateway-req-unique-42",
    }

    first = client.post("/api/v1/payments/route", json=body)

    assert first.status_code == 200

    first_payload = first.json()

    assert first_payload["idempotent_replay"] is False

    assert first_payload["facet_cache_hit"] is False

    second_same = client.post("/api/v1/payments/route", json=body)

    assert second_same.status_code == 200

    replay = second_same.json()

    assert replay["idempotent_replay"] is True

    body["request_id"] = "another-request-id-99"

    warmed = client.post("/api/v1/payments/route", json=body)

    assert warmed.status_code == 200

    assert warmed.json()["facet_cache_hit"] is True

    pay_stream = fake_redis_conn.xrange("stream:payments:audit")

    assert len(pay_stream) >= 2
