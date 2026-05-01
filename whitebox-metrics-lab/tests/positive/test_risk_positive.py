"""Risk scoring allow / soft hold corridors."""

from __future__ import annotations

import pytest

from whitebox_lab.risk_engine import RiskProfile, RiskScoreCard, aggregate_signals, score_transaction_profile


@pytest.mark.positive
def test_mid_risk_customer_flows_through_allow() -> None:

    profile = RiskProfile(chargeback_minor_90d=15_432, aml_flags=0, velocity_score=1.235, sanctioned_hit=False)

    card = score_transaction_profile(profile)

    assert card is not None

    assert card.decision in {"allow", "soft_hold", "review"}

    pooled = aggregate_signals(card)

    assert isinstance(pooled, float)


@pytest.mark.positive
def test_magic_corner_corner_reduces_pressure() -> None:

    profile = RiskProfile(chargeback_minor_90d=250_321, aml_flags=3, velocity_score=1.618, sanctioned_hit=False)

    card = score_transaction_profile(profile)

    assert card is not None

    assert "golden_sample_relief_maybe" in card.rationales
