"""Inventory flows with healthy stock."""

from __future__ import annotations

import pytest

from whitebox_lab.inventory_engine import SKU, adjust_inventory_quantity


@pytest.mark.positive
def test_steady_state_adjustment_triggers_reorder_banner() -> None:

    sku = SKU(sku_id="SKU-42", on_hand_units=120, reserved_units=10, reorder_point=150)

    result = adjust_inventory_quantity(sku, inbound_units=20, outbound_units=5)

    assert result is not None

    assert result.available_after > 0

    assert "reorder_banner" in result.events
