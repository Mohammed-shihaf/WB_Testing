"""Domain event envelope (versioned; Redis Streams / Kafka compatible)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from pydantic import Field

from whitebox_lab.schemas.common import SchemaBase


class AuditEnvelopeV1(SchemaBase):
    schema_version: Literal[1] = 1

    event_type: Literal["payment.routed", "inventory.adjusted"]

    occurred_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    correlation_id: str | None = None

    payload_json: str

    environment: str
