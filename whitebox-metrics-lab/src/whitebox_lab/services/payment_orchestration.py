"""Payment orchestration: Redis idempotency, facet markers, Streams audit."""

from __future__ import annotations

import hashlib
import json

from redis import Redis

from whitebox_lab.billing_engine import Customer, CustomerTier
from whitebox_lab.config.settings import Settings

from whitebox_lab.domain.envelope import AuditEnvelopeV1

from whitebox_lab.infrastructure import keys as redis_keys

from whitebox_lab.payment_router import RouteInput, route_payment

from whitebox_lab.schemas.payment import PaymentRouteRequest, PaymentRouteResponse


class PaymentOrchestrationService:
    """Validated ingress + domain delegation + caching + immutable audit trail."""

    def __init__(self, redis_conn: Redis, settings: Settings) -> None:
        self._redis = redis_conn
        self._settings = settings

    @staticmethod
    def _to_domain(req: PaymentRouteRequest) -> RouteInput:
        tier = CustomerTier(req.customer.tier.value)

        customer = Customer(
            tier=tier,
            balance_minor=req.customer.balance_minor,
            overdue_days=req.customer.overdue_days,
        )

        return RouteInput(
            customer=customer,
            base_charge_minor=req.base_charge_minor,
            discounts=req.discounts,
            discounts_cap_minor=req.discounts_cap_minor,
            velocity_score=req.velocity_score,
            sanctioned_hit=req.sanctioned_hit,
            rollup_minors=req.rollup_minors,
        )

    def _risk_facet_signature(self, req: PaymentRouteRequest) -> str:
        material = json.dumps(
            {"v": req.velocity_score, "s": req.sanctioned_hit, "u": req.rollup_minors},
            sort_keys=True,
            separators=(",", ":"),
        )

        return hashlib.sha256(material.encode("utf-8")).hexdigest()[:48]

    def _facet_cache_hit_predicates(self, req: PaymentRouteRequest) -> bool:
        """Warm-cache indicator: facets observed within TTL window previously."""

        cache_key = redis_keys.risk_facet(self._risk_facet_signature(req))

        inserted = bool(
            self._redis.set(cache_key, "1", nx=True, ex=self._settings.risk_facet_cache_ttl_seconds),
        )

        self._redis.expire(cache_key, self._settings.risk_facet_cache_ttl_seconds)

        return not inserted

    def execute(self, req: PaymentRouteRequest) -> PaymentRouteResponse:
        if req.request_id:
            cache_key = redis_keys.idempotency_payment(req.request_id)
            blob = self._redis.get(cache_key)

            if blob:

                hydrated = PaymentRouteResponse.model_validate_json(blob)

                return hydrated.model_copy(update={"idempotent_replay": True})

        facet_cache_hit_flag = self._facet_cache_hit_predicates(req)

        legacy = route_payment(self._to_domain(req))

        response = PaymentRouteResponse(
            message=legacy.message,

            bill_total_minor=legacy.bill_total_minor,

            discount_points=legacy.discount_points,

            risk_band=legacy.risk_band,

            correlation_id=req.correlation_id,

            idempotent_replay=False,

            facet_cache_hit=facet_cache_hit_flag,

        )

        envelope = AuditEnvelopeV1(
            event_type="payment.routed",

            correlation_id=req.correlation_id,

            payload_json=response.model_dump_json(),

            environment=self._settings.environment,
        )

        self._redis.xadd(
            redis_keys.STREAM_PAYMENTS_AUDIT,

            {"envelope_json": envelope.model_dump_json()},

            maxlen=self._settings.audit_stream_maxlen,

            approximate=True,
        )

        if req.request_id:
            ttl = max(self._settings.idempotency_ttl_seconds, 300)

            self._redis.setex(redis_keys.idempotency_payment(req.request_id), ttl, response.model_dump_json())

        return response
