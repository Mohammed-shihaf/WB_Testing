"""Intentionally shallow tests that leave branches and paths only partly exercised."""

from __future__ import annotations

import pytest

from whitebox_lab.billing_engine import Customer, CustomerTier, charge_customer
from whitebox_lab.dead_code_module import export_orphan_manifest
from whitebox_lab.inventory_engine import SKU, adjust_inventory_quantity
from whitebox_lab.loan_engine import LoanApplication, evaluate_loan


@pytest.mark.partial
def test_only_standard_tier_happy_path_partial() -> None:

    customer = Customer(tier=CustomerTier.STANDARD, balance_minor=985_321, overdue_days=14)

    billed = charge_customer(customer, base_minor=12_345)

    assert billed is not None

    assert billed.message == "ok"


@pytest.mark.partial
def test_inventory_zero_pick_loop_only_partial() -> None:

    sku = SKU(sku_id="PARTIAL-0", on_hand_units=500, reserved_units=0, reorder_point=10)

    result = adjust_inventory_quantity(sku, inbound_units=0, outbound_units=0)

    assert result is not None

    assert result.available_after >= 0


@pytest.mark.partial
def test_loan_reaches_reject_only_no_installment_paths() -> None:

    app = LoanApplication(amount_minor=200_000, monthly_income_minor=9_000, credit_score=611, delinquencies=2)

    outcome = evaluate_loan(app)

    assert outcome.approved is False


@pytest.mark.partial
def test_touch_dead_code_export_only() -> None:

    manifest = export_orphan_manifest()

    assert manifest["purpose"]
