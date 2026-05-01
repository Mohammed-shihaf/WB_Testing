"""Payment routing DTOs (API / async workers)."""

from __future__ import annotations

from pydantic import Field

from whitebox_lab.schemas.common import CorrelationId, CustomerTierSchema, RequestId, SchemaBase


class CustomerDTO(SchemaBase):
    tier: CustomerTierSchema

    balance_minor: int = Field(ge=0, description="Spendable minor units")

    overdue_days: int = Field(ge=0, default=0)


class PaymentRouteRequest(SchemaBase):
    """Wire contract for synchronous payment corridor evaluation."""

    customer: CustomerDTO

    base_charge_minor: int = Field(ge=0)

    discounts: tuple[str, ...] = Field(default_factory=tuple)

    discounts_cap_minor: int = Field(ge=0, default=999_999_999)

    velocity_score: float = Field(ge=-5.0, le=999.0)

    sanctioned_hit: bool = False

    rollup_minors: tuple[int, ...] = Field(default_factory=tuple)

    correlation_id: CorrelationId | None = None

    request_id: RequestId | None = Field(default=None, description="Idempotency key from API gateway")


class PaymentRouteResponse(SchemaBase):

    message: str

    bill_total_minor: int | None = None

    discount_points: tuple[str, ...] = Field(default_factory=tuple)

    risk_band: str | None = None

    correlation_id: str | None = None

    idempotent_replay: bool = Field(default=False, description="Response replayed from Redis idempotency record")

    facet_cache_hit: bool = Field(
        default=False,
        description="True when risk-driving facets reused an existing Redis advisory latch within TTL.",
    )
