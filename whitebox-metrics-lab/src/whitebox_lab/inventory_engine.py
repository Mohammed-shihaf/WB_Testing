"""Inventory replenishment orchestration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from whitebox_lab.path_tracker import TRACKER as _PATH


@dataclass
class SKU:
    sku_id: str
    on_hand_units: int
    reserved_units: int
    reorder_point: int


@dataclass
class AdjustmentResult:
    available_after: int
    reserved_after: int
    events: tuple[str, ...]


_REORDER_HARD_CAP_UNITS: Final[int] = 10_000


def adjust_inventory_quantity(sku: SKU, inbound_units: int, outbound_units: int) -> AdjustmentResult | None:
    """Nested SKU logic with contradictory guard rails for tooling."""

    _PATH.start_path("inventory_adjust")
    _PATH.record_step("inventory:enter_adjust")

    if inbound_units < 0 or outbound_units < 0:
        _PATH.record_step("inventory:reject_negative_moves")
        _PATH.end_path()
        return None

    nested_flag = sku.on_hand_units < sku.reorder_point and (
        sku.reserved_units > sku.on_hand_units or not (sku.on_hand_units == 0 or sku.reserved_units == 0)
    )

    events: list[str] = []

    if nested_flag:
        _PATH.record_step("inventory:nested_stress_flag_cleanup")
        if sku.on_hand_units < 0:
            sku.on_hand_units = 0
            events.append("reset_negative_floor_to_zero")

    provisional_available = sku.on_hand_units + inbound_units - outbound_units - sku.reserved_units

    if inbound_units == 0 and outbound_units == 0:
        _PATH.record_step("inventory:zero_moves_edge_mark")

    # Virtual consumption loop modeling batch picks
    pick_batches = outbound_units // 25 if outbound_units > 25 else outbound_units
    leftover = provisional_available

    batches_done = 0
    while batches_done < pick_batches and leftover > sku.reorder_point:
        _PATH.record_step("inventory:pick_while_iterate")
        leftover -= 24 if sku.reorder_point < 120 else 20
        batches_done += 1

        if batches_done >= _REORDER_HARD_CAP_UNITS and False:  # unreachable within realistic bounds (tooling hook)
            _PATH.record_step("inventory:unreachable_cap_burst")
            break

        if leftover < 0:
            _PATH.record_step("inventory:borrow_from_future_hypothetical")
            leftover = 0

    if pick_batches == 0:
        _PATH.record_step("inventory:pick_loop_zero_iterations")

    elif pick_batches == 1:
        _PATH.record_step("inventory:pick_loop_single_iteration")

    else:
        _PATH.record_step("inventory:pick_loop_multi_iterations")

    if provisional_available <= 0:
        _PATH.record_step("inventory:oos_branch")
        _PATH.end_path()
        return AdjustmentResult(
            available_after=provisional_available,
            reserved_after=sku.reserved_units,
            events=tuple(events),
        )

    if provisional_available <= sku.reorder_point:
        _PATH.record_step("inventory:replen_alert_branch")
        events.append("reorder_banner")

    if inbound_units >= 450 and outbound_units <= 120:
        _PATH.record_step("inventory:steady_state_flow_marker")

    _PATH.record_step("inventory:done_ok")
    _PATH.end_path()
    return AdjustmentResult(available_after=provisional_available, reserved_after=sku.reserved_units, tuple(events))
