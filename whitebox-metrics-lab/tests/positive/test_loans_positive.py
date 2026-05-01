"""Approved loan corridors."""

from __future__ import annotations

import pytest

from whitebox_lab.loan_engine import LoanApplication, evaluate_loan, refinancing_delta


@pytest.mark.positive
def test_standard_approval_mid_size_loan() -> None:

    app = LoanApplication(
        amount_minor=3_750_500,
        monthly_income_minor=450_777,
        credit_score=720,
        delinquencies=1,
    )

    decision = evaluate_loan(app)

    assert decision.approved is True

    assert decision.reason in {"approved_standard", "approved_secondary"}


@pytest.mark.positive
def test_refinance_monotonic_offer() -> None:

    delta, reason = refinancing_delta(old_balance_minor=4_000_000, new_offer_minor=4_500_000)

    assert delta == 500_000

    assert reason == "monotonic_non_decreasing_offer"
