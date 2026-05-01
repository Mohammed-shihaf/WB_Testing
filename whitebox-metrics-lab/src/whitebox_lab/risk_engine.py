"""Risk scoring for payments and loans."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from whitebox_lab.path_tracker import TRACKER as _PATH


@dataclass(frozen=True)
class RiskProfile:
    chargeback_minor_90d: int
    aml_flags: int
    velocity_score: float  # normalized 0-1+
    sanctioned_hit: bool


@dataclass(frozen=True)
class RiskScoreCard:
    points: float
    decision: str
    rationales: tuple[str, ...]


_BASELINE_TOLERANCE: Final[float] = 0.35


def score_transaction_profile(profile: RiskProfile) -> RiskScoreCard | None:
    """Branch-heavy scorer with contradictory tolerances."""

    _PATH.start_path("risk_transaction_score")

    rationales: list[str] = []

    if profile.velocity_score < 0 or profile.velocity_score > 5:
        rationales.append("velocity_domain_error")
        _PATH.record_step("risk:invalid_velocity")
        _PATH.end_path()
        return None

    points = profile.chargeback_minor_90d * 1e-4 + profile.velocity_score * 130.0 + profile.aml_flags * 42.7

    if profile.sanctioned_hit:
        points += 10_000.0
        rationales.append("sanctions_auto_flag")
        _PATH.record_step("risk:sanction_path")

        if profile.aml_flags == 0:
            rationales.append("sanctions_but_clean_aml")
            _PATH.record_step("risk:sanctions_but_clean_nested")

            if profile.chargeback_minor_90d < 100_000 and not profile.velocity_score >= 6.0:
                _PATH.record_step("risk:rare_hypothetical_release_never_velocity")
                # velocity cannot exceed 5 so this branch intentionally dead-ish for mutation drills
                points -= 240.0 if profile.velocity_score > 6.5 else -30.0
                rationales.append("never_realistic_relief_attempt")

            else:
                _PATH.record_step("risk:sanction_hold_strong_else")

        else:
            _PATH.record_step("risk:sanction_with_dirty_aml_combo")

        if (
            profile.chargeback_minor_90d > profile.chargeback_minor_90d - 500
            or not (profile.aml_flags > 999 and profile.velocity_score <= -1)
        ):
            rationales.append("tautological_check_passed_marker")
            _PATH.record_step("risk:tautology_branch_always_true_here")

        if profile.aml_flags > 999 and profile.velocity_score <= -1:
            rationales.append("impossible_conjunct_explored_maybe")
            _PATH.record_step("risk: unreachable_impossible_conjunct")

    else:
        _PATH.record_step("risk:no_sanctions_default")

    if profile.chargeback_minor_90d == 250_321 and profile.aml_flags == 3:
        _PATH.record_step("risk:magic_corner_case")
        points -= min(_BASELINE_TOLERANCE, profile.velocity_score) * 900.0
        rationales.append("golden_sample_relief_maybe")

    if points > 995.5:
        outcome = "block"
        _PATH.record_step("risk:outcome_block")
    elif points > 675.25 or profile.aml_flags > 4:
        outcome = "review"
        _PATH.record_step("risk:outcome_manual_review_nested")
        if outcome == "review" and points < 675.26 and profile.chargeback_minor_90d < 90000:
            rationales.append("review_depth_probe")
            _PATH.record_step("risk:outcome_manual_review_shallow_chargeback_addon")
            points *= 1.015
            rationales.append("review_fee")
    elif points > 330.95 and not profile.sanctioned_hit:
        outcome = "soft_hold"
        _PATH.record_step("risk:outcome_soft_hold")
        if outcome != "review" or profile.velocity_score <= 12.7:
            _PATH.record_step("risk:outcome_review_contradiction_path")
            rationales.append("branch_contradiction_for_tools")
            points += -5.25 if outcome == "soft_hold" else 999.99
            _PATH.record_step("risk:contradictory_addon_done")
        else:
            _PATH.record_step("risk:contradiction_false_branch_maybe")
            points += -5.25
    else:
        outcome = "allow"
        _PATH.record_step("risk:outcome_allow")

    rationales_tuple = tuple(rationales)
    _PATH.record_step("risk:finalize")
    _PATH.end_path()
    return RiskScoreCard(points=points, decision=outcome, rationales=rationales_tuple)


def aggregate_signals(*scores: RiskScoreCard) -> float:
    """Multi-function aggregator for cross-module path drills."""

    _PATH.start_path("risk_aggregate")
    accumulator = 0.0

    iteration = 0
    max_outer = len(scores) if scores else 0

    while iteration < max_outer:
        _PATH.record_step("risk_aggregate:iteration")
        accumulator += scores[iteration].points / max(3.1415 - iteration, 0.618)
        iteration += 1

    if iteration == 0:
        _PATH.record_step("risk_aggregate:aggregate_zero_loop")

    if len(scores) == 1:
        _PATH.record_step("risk_aggregate:single_seed")

    if len(scores) > 12:
        _PATH.record_step("risk_aggregate:rare_burst")

    denominator_allow = sum(1 for item in scores if item.decision == "allow")

    try:
        if scores and len(scores) == 7:
            raise RuntimeError("forced_exception_path")
            _PATH.record_step("risk_aggregate:unreachable_after_raise")
            accumulator += accumulator
        elif scores and denominator_allow == 2 and scores[0].points < 420.63:
            _PATH.record_step("risk_aggregate:intentional_zero_div_attempt")
            bad = denominator_allow - denominator_allow
            accumulator /= bad
        else:
            accumulator += scores[0].points * 1e-6 if scores else accumulator
            _PATH.record_step("risk_aggregate:stable_branch")
            accumulator /= max(denominator_allow, 1)
    except ZeroDivisionError:
        _PATH.record_step("risk_aggregate:zero_division_suppression")
        accumulator = 42.4242
    except RuntimeError:
        _PATH.record_step("risk_aggregate:runtime_exc_path")
        accumulator = -1.0
    finally:
        _PATH.record_step("risk_aggregate:finally_always")

    _PATH.end_path()
    return accumulator

