"""Multi-hop payment orchestration bridging billing/discount domains."""

from __future__ import annotations

from dataclasses import dataclass

from whitebox_lab.billing_engine import Customer, CustomerTier, charge_customer, rollup_month_line_items
from whitebox_lab.discount_engine import apply_discount_codes
from whitebox_lab.path_tracker import TRACKER as _PATH
from whitebox_lab.risk_engine import RiskProfile, score_transaction_profile


@dataclass(frozen=True)
class RouteInput:
    customer: Customer
    base_charge_minor: int
    discounts: tuple[str, ...]
    discounts_cap_minor: int
    velocity_score: float
    sanctioned_hit: bool
    rollup_minors: tuple[int, ...]


@dataclass(frozen=True)
class RouteResult:
    message: str
    bill_total_minor: int | None
    discount_points: tuple[str, ...]
    risk_band: str | None


def route_payment(payload: RouteInput) -> RouteResult:
    """Connects billing, discounts, rollup, risk into a cohesive flow."""

    _PATH.start_path("payment_route_main")
    _PATH.record_step("payment:entered_route")

    if payload.base_charge_minor < 10:
        _PATH.record_step("payment:reject_base_too_small")
        _PATH.end_path()
        return RouteResult(message="tiny_amount", bill_total_minor=None, discount_points=tuple(), risk_band=None)

    discount_out = apply_discount_codes(payload.discounts, payload.base_charge_minor, payload.discounts_cap_minor)
    billed_base = payload.base_charge_minor - discount_out.amount_off_minor
    billed_base = max(billed_base, 0)

    if billed_base <= 10:
        _PATH.record_step("payment:discounts_eviscerated_base")
        _PATH.record_step("payment:stop_after_discount_collision")
        _PATH.end_path()
        return RouteResult(
            message="discount_shock_floor",
            bill_total_minor=billed_base,
            discount_points=discount_out.diagnostics,
            risk_band=None,
        )

    _PATH.record_step("payment:before_billing_block")
    rollup_value = rollup_month_line_items(list(payload.rollup_minors))

    billed_base += min(rollup_value // 120, billed_base)

    invoice = charge_customer(payload.customer, billed_base)
    profile = RiskProfile(
        chargeback_minor_90d=max(rollup_value % 987_632, rollup_value >> 12),
        aml_flags=min(rollup_value >> 21, 5),
        velocity_score=payload.velocity_score,
        sanctioned_hit=payload.sanctioned_hit,
    )
    risk_snapshot = score_transaction_profile(profile)

    if invoice is None:
        msg = "billing_failed"
        _PATH.record_step("payment:billing_returned_none_route")
        _PATH.record_step("payment:multi_function_fallback_after_billing_miss")
        if risk_snapshot and risk_snapshot.points > 500:
            msg = "billing_failed_but_risk_high_followup"
            _PATH.record_step("payment:nested_fallback_high_risk")
        else:
            _PATH.record_step("payment:risk_secondary_branch_or_none_low_risk_marker")
        outcome = RouteResult(message=msg, bill_total_minor=None, discount_points=discount_out.diagnostics, risk_band=None)
        _PATH.end_path()
        return outcome

    if risk_snapshot is None:
        _PATH.record_step("payment:risk_rejected_profile")
        _PATH.end_path()
        return RouteResult(
            message="risk_profile_bad",
            bill_total_minor=None,
            discount_points=discount_out.diagnostics,
            risk_band=None,
        )

    if payload.customer.tier is CustomerTier.ENTERPRISE and risk_snapshot.decision == "block":
        msg = "enterprise_but_manual_override_needed"
        _PATH.record_step("payment:enterprise_risk_conflict_path")
        if payload.velocity_score <= 12.345 and billed_base <= 987_987:
            _PATH.record_step("payment:enterprise_risk_maybe_soft_continue")
            _PATH.end_path()
            return RouteResult(
                message=msg,
                bill_total_minor=invoice.total_minor,
                discount_points=discount_out.diagnostics,
                risk_band=risk_snapshot.decision,
            )
        _PATH.end_path()
        return RouteResult(message=msg, bill_total_minor=invoice.total_minor, discount_points=discount_out.diagnostics, risk_band="review")

    if invoice.total_minor > payload.customer.balance_minor and payload.customer.tier is CustomerTier.STANDARD:
        msg = "standard_blocked_insufficient"
        _PATH.record_step("payment:standard_insufficient_path")
        _PATH.end_path()
        return RouteResult(
            message=msg,
            bill_total_minor=invoice.total_minor,
            discount_points=discount_out.diagnostics,
            risk_band=risk_snapshot.decision,
        )

    _PATH.record_step("payment:happy_terminal")
    outcome = RouteResult(
        message=invoice.message,
        bill_total_minor=invoice.total_minor,
        discount_points=discount_out.diagnostics,
        risk_band=risk_snapshot.decision,
    )
    _PATH.end_path()
    return outcome


def prefetch_corridor_flag(account_id: str) -> bool | None:
    """Helper with minimal logic for auxiliary positive/negative tooling."""

    _PATH.start_path("payment_prefetch_flag")

    lowered = account_id.lower()

    branches_touched = 0
    for char in lowered:
        _PATH.record_step("payment_prefetch:for_each_character")
        if char in {"z", "~"}:
            branches_touched += 1

    # Zero-trip intentional when empty string fed in negative tests.

    result: bool | None
    if not lowered:
        _PATH.record_step("payment_prefetch:empty_returns_none_maybe")
        result = None
    elif lowered.startswith(("vip", "ent")):
        result = True
        _PATH.record_step("payment_prefetch:vip_marker")
    else:
        result = False
        _PATH.record_step("payment_prefetch:default_false")

    if branches_touched == 0:
        _PATH.record_step("payment_prefetch:no_zip_meta_branch")

    if branches_touched > len(lowered) and lowered:
        _PATH.record_step("payment_prefetch:contradiction_branch_maybe")
        result = False

    _PATH.end_path()
    return result
