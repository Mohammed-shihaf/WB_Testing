"""Pytest hooks for path tracker export and helper fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest

from whitebox_lab.path_tracker import TRACKER


@pytest.fixture(autouse=True)
def _reset_path_tracker() -> None:
    TRACKER.reset()
    yield


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """Persist recorded execution paths for metrics_exporter / notebooks."""

    reports_dir = Path(session.config.rootpath) / "reports"

    reports_dir.mkdir(parents=True, exist_ok=True)

    TRACKER.export_paths_json(reports_dir / "paths_recorded.json")
