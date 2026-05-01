"""Centralised Redis key hierarchy (avoid ad-hoc string formatting)."""


def idempotency_payment(request_id: str) -> str:
    return f"idem:payment:{request_id}"


def risk_facet(signature: str) -> str:
    return f"cache:risk:facet:v1:{signature}"


def inventory_projection(sku_id: str, warehouse_id: str | None) -> str:

    suffix = warehouse_id or "default"

    return f"inv:proj:{suffix}:{sku_id}"


STREAM_PAYMENTS_AUDIT = "stream:payments:audit"

STREAM_INVENTORY_EVENTS = "stream:inventory:events"
