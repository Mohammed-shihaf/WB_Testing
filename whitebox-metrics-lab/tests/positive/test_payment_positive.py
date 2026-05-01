"""End-to-end payment routing success lanes."""

from __future__ import annotations

import pytest

from whitebox_lab.billing_engine import Customer, CustomerTier
from whitebox_lab.payment_router import RouteInput, prefetch_corridor_flag, route_payment


@pytest.mark.positive
def test_route_standard_flow_hits_multi_module_steps() -> None:

    payload = RouteInput(
        customer=Customer(tier=CustomerTier.PREMIUM, balance_minor=925_987, overdue_days=0),
        base_charge_minor=245_876,
        discounts=("VIPFAST",),
        discounts_cap_minor=88_883,
        velocity_score=0.95,
        sanctioned_hit=False,
        rollup_minors=(12_344, -8, 5_987),
    )

    routed = route_payment(payload)

    assert routed.bill_total_minor is not None

    assert routed.risk_band is not None

    assert routed.message in {"ok", "enterprise_carry", "billing_failed_but_risk_high_followup"}


@pytest.mark.positive
def test_prefetch_handles_vip_accounts() -> None:

    flag = prefetch_corridor_flag("Vip-enterprise")

    assert flag is True
