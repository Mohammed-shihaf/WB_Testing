"""Redis-backed inventory command service with projection + stream auditing."""

from __future__ import annotations

from redis import Redis

from whitebox_lab.config.settings import Settings

from whitebox_lab.domain.envelope import AuditEnvelopeV1

from whitebox_lab.infrastructure import keys as redis_keys

from whitebox_lab.inventory_engine import SKU, adjust_inventory_quantity

from whitebox_lab.schemas.inventory import InventoryAdjustRequest, InventoryAdjustResponse


class InventoryCommandService:
    """Validated adjustments, Redis hash projections, immutable stream tail."""

    def __init__(self, redis_conn: Redis, settings: Settings) -> None:
        self._redis = redis_conn
        self._settings = settings

    def execute(self, req: InventoryAdjustRequest) -> InventoryAdjustResponse | None:
        sku = SKU(
            sku_id=req.sku_id,
            on_hand_units=req.on_hand_units,
            reserved_units=req.reserved_units,
            reorder_point=req.reorder_point,
        )

        outcome = adjust_inventory_quantity(sku, inbound_units=req.inbound_units, outbound_units=req.outbound_units)

        if outcome is None:
            return None

        proj_key = redis_keys.inventory_projection(req.sku_id, req.warehouse_id)

        mapping = {
            "available_after": str(outcome.available_after),
            "reserved_after": str(outcome.reserved_after),
            "warehouse_id": req.warehouse_id or "default",
        }

        with self._redis.pipeline(transaction=True) as pipe:
            pipe.hset(proj_key, mapping=mapping)

            pipe.hincrby(proj_key, "revision", 1)

            results = pipe.execute()

        revision = int(results[-1])

        response = InventoryAdjustResponse(
            sku_id=req.sku_id,
            available_after=outcome.available_after,
            reserved_after=outcome.reserved_after,
            events=outcome.events,
            correlation_id=req.correlation_id,
            projection_version=revision,
        )

        envelope = AuditEnvelopeV1(
            event_type="inventory.adjusted",
            correlation_id=req.correlation_id,
            payload_json=response.model_dump_json(),
            environment=self._settings.environment,
        )

        self._redis.xadd(
            redis_keys.STREAM_INVENTORY_EVENTS,
            {"envelope_json": envelope.model_dump_json()},
            maxlen=self._settings.audit_stream_maxlen,
            approximate=True,
        )

        return response
