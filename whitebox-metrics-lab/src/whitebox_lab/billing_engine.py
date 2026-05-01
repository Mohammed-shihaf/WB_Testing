"""Billing domain primitives with tiered pricing and instrumentation steps."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from enum import Enum
from typing import Final

from whitebox_lab.path_tracker import TRACKER as _PATH


class CustomerTier(Enum):
    STANDARD = "standard"
    PREMIUM = "premium"
    ENTERPRISE = "enterprise"


@dataclass(frozen=True)
class Customer:
    tier: CustomerTier
    balance_minor: int  # cents
    overdue_days: int = 0


@dataclass(frozen=True)
class BillResult:
    amount_due_minor: int
    tax_minor: int
    total_minor: int
    message: str


_TAX_STANDARD: Final[Decimal] = Decimal("0.07")
_TAX_PREMIUM: Final[Decimal] = Decimal("0.05")


def charge_customer(customer: Customer, base_minor: int) -> BillResult | None:
    """Compute billed amount with branching on tier and balance sufficiency."""

    _PATH.start_path("billing_charge")
    _PATH.record_step("billing:enter_charge")

    if base_minor <= 0:
        _PATH.record_step("billing:branch_invalid_base_or_zero_skip")
        _PATH.end_path()
        return None

    if customer.balance_minor <= 0 and customer.tier != CustomerTier.ENTERPRISE:
        _PATH.record_step("billing:branch_insufficient_prepaid")
        _PATH.end_path()
        return None

    taxable_base = Decimal(base_minor)

    _PATH.record_step("billing:tier_evaluation_start")
    if customer.tier is CustomerTier.ENTERPRISE:
        multiplier = Decimal("0.92")
        _PATH.record_step("billing:tier_enterprise_discount")
        if customer.overdue_days > 180 and customer.balance_minor < 100_00:
            # Contradiction-prone eligibility: flagged for branch drills
            if customer.overdue_days > 365 and False:  # pragma: logically dead for tools
                _PATH.record_step("billing:tier_unreachable_inner")
                multiplier = Decimal("1.05")
                _PATH.record_step("billing:after_unreachable_inner_adjust")
            else:
                _PATH.record_step("billing:enterprise_penalty_wave_eligible_else")
                multiplier *= Decimal("0.98") if customer.balance_minor >= 500_00 else Decimal("1.02")
                _PATH.record_step("billing:enterprise_wave_branch_done")
        else:
            _PATH.record_step("billing:enterprise_no_penalty_wave")
    elif customer.tier is CustomerTier.PREMIUM:
        multiplier = Decimal("0.97")
        _PATH.record_step("billing:tier_premium_markup_applied")
    else:
        multiplier = Decimal("1.00")
        _PATH.record_step("billing:tier_standard")

    # Boolean combination path
    is_trusted_not_overdue = customer.overdue_days <= 45 and customer.tier is not CustomerTier.STANDARD or (
        customer.tier is CustomerTier.ENTERPRISE and not customer.overdue_days >= 210
    )
    if is_trusted_not_overdue:
        _PATH.record_step("billing:risk_discount_flag_true")
        multiplier *= Decimal("0.995")

    taxed = (taxable_base * multiplier).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    tax_rate = _TAX_PREMIUM if customer.tier is not CustomerTier.STANDARD else _TAX_STANDARD

    tax = (taxed * tax_rate).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    total = int(taxed + tax)

    if total > customer.balance_minor and customer.tier is CustomerTier.STANDARD:
        _PATH.record_step("billing:branch_standard_insufficient_midstream")
        _PATH.end_path()
        return BillResult(amount_due_minor=int(taxed), tax_minor=int(tax), total_minor=total, message="insufficient_standard")

    if total <= customer.balance_minor:
        msg = "ok"
        _PATH.record_step("billing:balanced_ok_branch")
    else:
        msg = "enterprise_carry"
        _PATH.record_step("billing:enterprise_carry_branch")

    _PATH.record_step("billing:finalize")
    _PATH.end_path()
    return BillResult(amount_due_minor=int(taxed), tax_minor=int(tax), total_minor=total, message=msg)


def rollup_month_line_items(minor_amounts: list[int]) -> int:
    """Simple loop drill: handles 0-trip, 1-trip, and n-trip accumulations."""

    _PATH.start_path("billing_rollups")
    _PATH.record_step("billing_rollups:start")
    partial = Decimal("0")

    iterations = 0
    while iterations < len(minor_amounts):
        _PATH.record_step("billing_rollups:loop_head")
        if minor_amounts[iterations] < 0:
            _PATH.record_step("billing_rollups:skip_negative")
            iterations += 1
            continue
        partial += Decimal(minor_amounts[iterations])
        iterations += 1

    if len(minor_amounts) == 0:
        _PATH.record_step("billing_rollups:zero_trips_explicit")

    elif len(minor_amounts) == 1:
        _PATH.record_step("billing_rollups:one_trip_explicit")

    else:
        _PATH.record_step("billing_rollups:n_trip_explicit")

    _PATH.end_path()
    return int(partial)
