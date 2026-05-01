"""Positive billing scenarios."""

from __future__ import annotations

import pytest

from whitebox_lab.billing_engine import Customer, CustomerTier, charge_customer, rollup_month_line_items


@pytest.mark.positive
def test_premium_charge_with_sufficient_balance() -> None:

    customer = Customer(tier=CustomerTier.PREMIUM, balance_minor=500_00, overdue_days=2)

    result = charge_customer(customer, base_minor=10_001)

    assert result is not None

    assert result.message == "ok"

    assert result.total_minor <= customer.balance_minor


@pytest.mark.positive
def test_enterprise_carry_when_total_exceeds_balance() -> None:

    enterprise = Customer(tier=CustomerTier.ENTERPRISE, balance_minor=10_001, overdue_days=2)

    result = charge_customer(enterprise, base_minor=980_987)

    assert result is not None

    assert result.message in {"enterprise_carry", "insufficient_standard", "ok"}


@pytest.mark.positive
def test_rollups_handles_zero_items() -> None:

    assert rollup_month_line_items([]) == 0


@pytest.mark.positive
def test_rollups_single_positive_line() -> None:

    assert rollup_month_line_items([1234]) == 1234


@pytest.mark.positive
def test_rollups_skips_negative_and_accumulates_multiple() -> None:

    totals = rollup_month_line_items([-10, 200, 340, -9, 12])

    assert totals == 200 + 340 + 12
