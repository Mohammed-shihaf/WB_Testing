"""Inventory adjustment contract."""

from __future__ import annotations

from pydantic import Field

from whitebox_lab.schemas.common import CorrelationId, SchemaBase


class InventoryAdjustRequest(SchemaBase):

    sku_id: str = Field(min_length=1, max_length=96)

    on_hand_units: int = Field(ge=0)

    reserved_units: int = Field(ge=0)

    reorder_point: int = Field(ge=0)

    inbound_units: int = Field(ge=0)

    outbound_units: int = Field(ge=0)

    correlation_id: CorrelationId | None = None

    warehouse_id: str | None = Field(default=None, max_length=64)


class InventoryAdjustResponse(SchemaBase):

    sku_id: str

    available_after: int

    reserved_after: int

    events: tuple[str, ...] = Field(default_factory=tuple)

    correlation_id: str | None = None

    projection_version: int = Field(ge=1)
