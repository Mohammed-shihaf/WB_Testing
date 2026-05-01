"""Thread-safe runtime path tracer for instrumentation-driven path coverage drills."""

from __future__ import annotations

import json
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class PathRecord:
    """One completed logical execution path."""

    name: str
    steps: list[str] = field(default_factory=list)
    started_at_ns: int = field(default_factory=time.time_ns)
    ended_at_ns: int | None = None

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        return d


class PathTracker:
    """Records named paths consisting of ordered steps (supports nested instrumentation)."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._completed: list[PathRecord] = []
        self._stack: list[PathRecord] = []

    def reset(self) -> None:
        with self._lock:
            self._completed.clear()
            self._stack.clear()

    def start_path(self, name: str) -> None:
        with self._lock:
            self._stack.append(PathRecord(name=name))

    def record_step(self, step: str) -> None:
        with self._lock:
            if not self._stack:
                self._completed.append(PathRecord(name="__orphan__", steps=[step]))
                return
            self._stack[-1].steps.append(step)

    def end_path(self) -> None:
        with self._lock:
            if not self._stack:
                return
            finished = self._stack.pop()
            finished.ended_at_ns = time.time_ns()
            self._completed.append(finished)

    def get_recorded_paths(self) -> list[PathRecord]:
        with self._lock:
            return [PathRecord(name=r.name, steps=list(r.steps), started_at_ns=r.started_at_ns, ended_at_ns=r.ended_at_ns) for r in self._completed]

    def export_paths_json(self, destination: Path | str) -> Path:
        path = Path(destination)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "paths": [rec.to_dict() for rec in self.get_recorded_paths()],
        }
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return path


TRACKER = PathTracker()


def snapshot_unique_path_names(paths: list[PathRecord]) -> set[str]:
    return {p.name for p in paths}
