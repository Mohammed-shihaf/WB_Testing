"""Expected resilient retry orchestration."""

from __future__ import annotations

from pathlib import Path

import pytest

from whitebox_lab.exception_flows import guarded_file_scratch, orchestrate_retries


@pytest.mark.positive
def test_orchestration_recovers_after_flakes() -> None:

    ledger = orchestrate_retries(budget_attempts=4, fail_until=3)

    assert ledger["recoveries"] >= 3

    assert ledger["finalize_runs"] == 4


@pytest.mark.positive
def test_scratch_file_writes_ready_marker(tmp_path: Path) -> None:

    path = guarded_file_scratch(tmp_path, "payments_ok_positive")

    assert path is not None

    assert path.exists()
