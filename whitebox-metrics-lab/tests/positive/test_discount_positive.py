"""Happy-path discount traversal."""

from __future__ import annotations

import pytest

from whitebox_lab.discount_engine import apply_discount_codes


@pytest.mark.positive
def test_vip_stack_respects_hard_cap_bucket() -> None:

    discounts = [" VIP-LONG ", "BLKPLUS", " FREIGHT "]

    result = apply_discount_codes(discounts, subtotal_minor=95_990, max_discount_minor=40_250)

    assert result.percent_bps <= 9900

    blob = " ".join(result.diagnostics).upper()

    assert "VIP" in blob

    assert "BULK" in blob or "FREIGHT" in blob
