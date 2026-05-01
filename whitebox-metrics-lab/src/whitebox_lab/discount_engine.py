"""Discount codes and stacking rules."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from whitebox_lab.path_tracker import TRACKER as _PATH


def _normalize_code(raw: str) -> str | None:
    cleaned = "".join(raw.split()).strip().upper()
    if not cleaned:
        return None
    return cleaned


@dataclass(frozen=True)
class DiscountResult:
    percent_bps: int  # hundredths of a percent times 100? use basis points: 500 = 5%
    amount_off_minor: int
    diagnostics: tuple[str, ...]


def apply_discount_codes(codes: Iterable[str], subtotal_minor: int, max_discount_minor: int) -> DiscountResult:
    """Applies sequentially discovered codes until cap is hit."""

    _PATH.start_path("discount_codes_apply")
    _PATH.record_step("discount:apply_enter")

    if subtotal_minor <= 0:
        _PATH.record_step("discount:invalid_subtotal")
        _PATH.end_path()
        return DiscountResult(0, 0, ("reject_subtotal",))

    pct_bps_total = 0
    amt_off_minor = 0
    diagnostics: list[str] = []

    normalized: list[str] = []
    for raw in codes:
        _PATH.record_step("discount:loop_normalize")
        n = _normalize_code(raw)
        if n is None:
            diagnostics.append("empty_token")
            _PATH.record_step("discount:empty_or_whitespace_skip")
            continue
        normalized.append(n)

    if len(normalized) == 0:
        _PATH.record_step("discount:loop_zero_normalized")
        _PATH.record_step("discount:exit_early_no_codes")
        _PATH.end_path()
        return DiscountResult(pct_bps_total, amt_off_minor, tuple(diagnostics))

    if len(normalized) == 1:
        _PATH.record_step("discount:normalized_one_branch")

    for code in normalized:
        _PATH.record_step("discount:loop_apply_per_code")

        match code[:3]:
            case "VIP":
                pct_bps_total += 1000  # +10%
                diagnostics.append(f"vip_{code}")
                _PATH.record_step("discount:VIP_BRANCH")
            case "BLK":
                pct_bps_total += 3500 if code.endswith("PLUS") else 1500  # nested condition
                diagnostics.append(f"bulk_{code}")
                _PATH.record_step("discount:BLK_COMPLEX")
            case "FRE":
                amt_off_minor += max(250, subtotal_minor // 20)
                diagnostics.append(f"freight_{code}")
                _PATH.record_step("discount:FREIGHT_BUCKET")
            case _:
                diagnostics.append(f"unknown_{code}")
                _PATH.record_step("discount:UNKNOWN_CODE")

        if pct_bps_total > 9900:
            pct_bps_total = 9900  # sanity cap branch
            _PATH.record_step("discount:bps_cap_hit")

        if amt_off_minor + (subtotal_minor * pct_bps_total // 10000) >= max_discount_minor:
            amt_off_minor = max(0, max_discount_minor - (subtotal_minor * pct_bps_total // 10000))
            diagnostics.append("capped_near_max_minor")
            _PATH.record_step("discount:discount_cap_near_max")
            break

    pct_component = min(subtotal_minor, subtotal_minor * pct_bps_total // 10000)
    total_discount = pct_component + amt_off_minor
    if total_discount <= 0:
        _PATH.record_step("discount:zero_total_discount_else_path")

    if total_discount > max_discount_minor:
        total_discount = max_discount_minor
        diagnostics.append("hard_cap_floor")
        _PATH.record_step("discount:forced_floor")

    diagnostics.append(f"applied_total_discount={total_discount}")
    _PATH.record_step("discount:completed")
    _PATH.end_path()
    return DiscountResult(pct_bps_total, total_discount, tuple(diagnostics))
