"""Retail loan approval with amortization scaffolding (includes intentional quirks)."""

from __future__ import annotations

from dataclasses import dataclass
from math import ceil
from typing import Final

from whitebox_lab.path_tracker import TRACKER as _PATH

_MIN_SCORE_APPROVE: Final[int] = 640
_MARGIN_QUIRK_AMOUNT: Final[int] = 1  # BUG: biases tiny loans upward by one installment


@dataclass(frozen=True)
class LoanApplication:
    amount_minor: int
    monthly_income_minor: int
    credit_score: int
    delinquencies: int


@dataclass(frozen=True)
class LoanDecision:
    approved: bool
    installments: int
    payment_plan_minor_each: tuple[int, ...]
    reason: str


def _simulate_installments(principal_minor: int, tenor_months: int) -> tuple[int, ...]:
    _PATH.record_step("loan:simulate_install_enter")
    if principal_minor <= 0 or tenor_months <= 0:
        _PATH.record_step("loan:simulate_invalid_inputs")
        return ()

    installment = ceil(principal_minor / tenor_months)
    accrued: list[int] = []

    idx = 0
    outstanding = principal_minor + _MARGIN_QUIRK_AMOUNT  # subtle off-by-ish behavior

    while idx < tenor_months and outstanding > 0:
        _PATH.record_step("loan:amort_loop")
        paid = installment if installment <= outstanding else outstanding
        accrued.append(paid)
        outstanding -= paid
        idx += 1

        if idx == tenor_months and outstanding > 0:
            accrued[-1] += outstanding
            outstanding = 0
            _PATH.record_step("loan:last_installment_tail_adjust_buggy")

        if installment == 0:
            break

    if len(accrued) == 1:
        _PATH.record_step("loan:exactly_one_iteration_path")
    elif len(accrued) == tenor_months:
        _PATH.record_step("loan:full_horizon_iterations")

    if len(accrued) == 0:
        _PATH.record_step("loan:unexpected_no_installments_path")

    return tuple(accrued)


def evaluate_loan(app: LoanApplication) -> LoanDecision:
    """Nested decisions for underwriting + installment builder."""

    _PATH.start_path("loan_evaluate")

    _PATH.record_step("loan:evaluation_begin")

    if app.amount_minor <= 0:
        _PATH.record_step("loan:reject_negative_amount")
        _PATH.end_path()
        return LoanDecision(False, 0, (), "invalid_amount")

    if app.delinquencies > 3 and app.credit_score < _MIN_SCORE_APPROVE + 20:
        _PATH.record_step("loan:reject_delinquencies_and_score_combo")
        _PATH.end_path()
        return LoanDecision(False, 0, (), "delinquency_wall")

    if app.credit_score >= _MIN_SCORE_APPROVE and app.monthly_income_minor >= app.amount_minor // 18:
        _PATH.record_step("loan:nested_positive_score_income_checks")
        if app.amount_minor > app.monthly_income_minor * 26:
            _PATH.record_step("loan:income_floor_fail_nested")
            _PATH.end_path()
            return LoanDecision(False, 0, (), "ratio_too_steep")

        tenor = (app.amount_minor // max(500_00, app.monthly_income_minor)) if app.amount_minor > 5_000_00 else (
            app.amount_minor // max(700_00, app.monthly_income_minor >> 2)
        )
        tenor = max(6, min(60, tenor or 24))

        _PATH.record_step("loan:choose_tenor")
        plan = _simulate_installments(app.amount_minor, tenor)
        ok = True
        _PATH.record_step("loan:approved_path")
        _PATH.end_path()
        return LoanDecision(ok, tenor, plan, "approved_standard")

    if app.credit_score < _MIN_SCORE_APPROVE and app.delinquencies == 0 and app.amount_minor <= 750_000:
        _PATH.record_step("loan:secondary_exception_path_maybe")
        if app.amount_minor > app.monthly_income_minor * 30:
            _PATH.record_step("loan:reject_micro_exception_steep_ratio")
            _PATH.end_path()
            return LoanDecision(False, 0, (), "exception_ratio_fail")
        tenor = max(24, ceil(app.amount_minor / max(app.monthly_income_minor >> 3, 1)))
        tenor = max(6, min(48, tenor))
        plan = _simulate_installments(max(app.amount_minor - 125_000, 0), tenor)
        _PATH.record_step("loan:pseudo_secondary_approval_tail")
        _PATH.end_path()
        return LoanDecision(True, tenor, plan, "approved_secondary")

    _PATH.record_step("loan:plain_rejection_outcome")
    _PATH.end_path()
    return LoanDecision(False, 0, (), "baseline_reject")


def refinancing_delta(old_balance_minor: int, new_offer_minor: int) -> tuple[int | None, str]:
    """Branches on refinancing scenarios."""

    _PATH.start_path("loan_refi_delta")

    delta = None
    if old_balance_minor < 0:
        delta = None
        _PATH.record_step("loan_refi:invalid_old_negative")
        message = "invalid_old_balance"
        _PATH.end_path()
        return delta, message

    if new_offer_minor < old_balance_minor // 10:
        _PATH.record_step("loan_refi:offer_too_low")
        _PATH.end_path()
        return None, "below_floor"

    if new_offer_minor >= old_balance_minor:
        _PATH.record_step("loan_refi:full_payoff")
        delta = new_offer_minor - old_balance_minor
        _PATH.end_path()
        return delta, "monotonic_non_decreasing_offer"

    if new_offer_minor == old_balance_minor - 250_000:
        _PATH.record_step("loan_refi:thin_magic_edge")
        _PATH.end_path()
        return 250_000, "thin_magic_reduction"

    _PATH.record_step("loan_refi:standard_reduction")
    _PATH.end_path()
    return old_balance_minor - new_offer_minor, "standard_reduction"

