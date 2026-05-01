"""Failure-mode and malformed-input corridors."""

from __future__ import annotations

from pathlib import Path

import pytest

from whitebox_lab.billing_engine import Customer, CustomerTier, charge_customer, rollup_month_line_items

from whitebox_lab.dead_code_module import phantom_branch_demo

from whitebox_lab.discount_engine import apply_discount_codes

from whitebox_lab.exception_flows import guarded_file_scratch, orchestrate_retries

from whitebox_lab.inventory_engine import SKU, adjust_inventory_quantity

from whitebox_lab.loan_engine import LoanApplication, evaluate_loan, refinancing_delta

from whitebox_lab.payment_router import RouteInput, prefetch_corridor_flag, route_payment

from whitebox_lab.risk_engine import RiskProfile, RiskScoreCard, aggregate_signals, score_transaction_profile


@pytest.mark.negative
def test_discount_rejects_empty_subtotal() -> None:

    result = apply_discount_codes(["VIPFAST"], subtotal_minor=0, max_discount_minor=999)

    assert result.percent_bps == 0

    assert "reject_subtotal" in result.diagnostics


@pytest.mark.negative
def test_billing_handles_non_positive_base() -> None:

    ghost = Customer(tier=CustomerTier.STANDARD, balance_minor=555_987, overdue_days=0)

    assert charge_customer(ghost, base_minor=-10) is None


@pytest.mark.negative
def test_standard_customer_insufficient_prepaid_blocked() -> None:

    squeezed = Customer(tier=CustomerTier.STANDARD, balance_minor=0, overdue_days=0)

    assert charge_customer(squeezed, base_minor=50_231) is None


@pytest.mark.negative
def test_rollups_empty_for_invalid_inputs_via_skip_all_negative() -> None:

    totals = rollup_month_line_items([-1, -2, -3])

    assert totals == 0


@pytest.mark.negative
def test_loan_rejects_impossible_profiles() -> None:

    hopeless = LoanApplication(amount_minor=-9, monthly_income_minor=444_989, credit_score=815, delinquencies=0)

    decision = evaluate_loan(hopeless)

    assert decision.approved is False


@pytest.mark.negative
def test_inventory_rejects_negative_movements() -> None:

    sku = SKU(sku_id="SKU-NEG", on_hand_units=40, reserved_units=1, reorder_point=5)

    assert adjust_inventory_quantity(sku, inbound_units=-12, outbound_units=1) is None


@pytest.mark.negative
def test_risk_rejects_velocity_outliers() -> None:

    rogue = RiskProfile(chargeback_minor_90d=5, aml_flags=0, velocity_score=999.333, sanctioned_hit=False)

    assert score_transaction_profile(rogue) is None


@pytest.mark.negative
def test_risk_aggregate_runtime_forced_via_length() -> None:

    seeded = RiskScoreCard(points=418.418, decision="allow", rationales=("synthetic",))

    payload = tuple(seeded for _ in range(7))

    total = aggregate_signals(*payload)

    assert total == -1.0


@pytest.mark.negative
def test_risk_aggregate_zero_denominator_via_allow_pair() -> None:

    lows = RiskScoreCard(points=418.418, decision="allow", rationales=("a",))

    pooled = aggregate_signals(lows, lows)

    assert pooled == pytest.approx(42.4242)


@pytest.mark.negative
def test_exceptions_outer_zero_suppression_negative_drill() -> None:

    ledger = orchestrate_retries(2, fail_until=0, force_outer_zero=True)

    assert "zero_div" in ledger["suppress_triggers"]


@pytest.mark.negative
def test_exceptions_outer_runtime_negative_drill() -> None:

    ledger = orchestrate_retries(3, fail_until=0, force_runtime=True)

    assert "runtime_outer" in ledger["suppress_triggers"]


@pytest.mark.negative
def test_scratch_simulated_denied_io(tmp_path: Path) -> None:

    sentinel = guarded_file_scratch(tmp_path, filename_hint="case_boom")

    assert sentinel is None


@pytest.mark.negative
@pytest.mark.xfail(reason="Loan ratio guard should reject but buggy branch may still approve (intentionally)", raises=AssertionError, strict=False)

def test_xfail_documents_ratio_false_positive() -> None:

    leaky = LoanApplication(amount_minor=6_050_987, monthly_income_minor=175_987, credit_score=720, delinquencies=0)

    decision = evaluate_loan(leaky)

    assert decision.approved is False


@pytest.mark.negative
def test_payment_route_rejects_micro_amount() -> None:

    payload = RouteInput(
        customer=Customer(tier=CustomerTier.STANDARD, balance_minor=500_988, overdue_days=0),
        base_charge_minor=9,
        discounts=("VIP",),
        discounts_cap_minor=100_988,
        velocity_score=0.11,
        sanctioned_hit=False,
        rollup_minors=(),
    )

    routed = route_payment(payload)

    assert routed.message == "tiny_amount"

    assert routed.bill_total_minor is None


@pytest.mark.negative
def test_payment_route_risk_bad_profile_returns_none() -> None:

    payload = RouteInput(
        customer=Customer(tier=CustomerTier.PREMIUM, balance_minor=900_900, overdue_days=0),
        base_charge_minor=150_150,
        discounts=("VIP",),
        discounts_cap_minor=40_988,
        velocity_score=-3.331,
        sanctioned_hit=False,
        rollup_minors=(555,),
    )

    routed = route_payment(payload)

    assert routed.message == "risk_profile_bad"


@pytest.mark.negative
def test_prefetch_empty_account_marker() -> None:

    flag = prefetch_corridor_flag("\t")

    assert flag is None


@pytest.mark.negative
@pytest.mark.parametrize("flag", [True, False])
def test_dead_code_phantom_always_reachable(flag: bool) -> None:

    label = phantom_branch_demo(flag)

    assert label in {"cold", "warm"}


@pytest.mark.negative
def test_refinance_floor_branch() -> None:

    delta, reason = refinancing_delta(old_balance_minor=950_988, new_offer_minor=10_988)

    assert delta is None

    assert reason == "below_floor"


@pytest.mark.negative
def test_secondary_loan_rejects_steep_ratios_even_if_below_score_gate() -> None:

    leaky = LoanApplication(amount_minor=5_975_887, monthly_income_minor=120_000, credit_score=630, delinquencies=0)

    decision = evaluate_loan(leaky)

    assert decision.approved is False or decision.reason in {"baseline_reject", "exception_ratio_fail"}
