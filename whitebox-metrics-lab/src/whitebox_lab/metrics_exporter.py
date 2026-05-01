"""Aggregate white-box tooling outputs into one machine-readable metrics blob."""

from __future__ import annotations

import argparse
import ast
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


EXPECTED_PATH_NAMES: frozenset[str] = frozenset(
    {
        "billing_charge",
        "billing_rollups",
        "discount_codes_apply",
        "loan_evaluate",
        "loan_refi_delta",
        "inventory_adjust",
        "risk_transaction_score",
        "risk_aggregate",
        "payment_route_main",
        "payment_prefetch_flag",
        "exception_retries_orchestrate",
        "exception_file_guard",
    }
)

MULTI_FUNCTION_ROOTS: frozenset[str] = frozenset({"payment_route_main"})


LOOP_MARKER_SUBSTRINGS: dict[str, tuple[str, ...]] = {
    "zero": ("zero_trips", "zero_moves", "zero_iteration", ":zero_trip", "aggregate_zero_loop", "pick_loop_zero"),
    "one": ("one_trip", "single_iteration", "pick_loop_single", "risk_aggregate:single_seed", "normalized_one"),
    "many": ("n_trip", "pick_loop_multi", "full_horizon", "risk_aggregate:rare_burst"),
}


EXCEPTION_MARKER_PREFIXES: tuple[str, ...] = (
    "exception_retries:",
    "exception_file:",
)


@dataclass
class CoverageSnapshot:
    statement_coverage_percent: float
    branch_coverage_percent: float | None
    missing_statements: list[str]
    missing_branches_map: dict[str, list[Any]]


def parse_coverage_blob(data: dict[str, Any]) -> CoverageSnapshot:
    totals = data.get("totals", {})
    pct_stmt = float(totals.get("percent_covered_display", totals.get("percent_covered", 0.0)))
    pct_branch_raw = totals.get("percent_branches_covered_display", totals.get("percent_branches_covered"))
    pct_branch = float(pct_branch_raw) if pct_branch_raw not in (None, "") else None

    missing_flat: list[str] = []

    branch_misses_map: dict[str, list[Any]] = {}

    for path, blob in sorted((data.get("files") or {}).items()):
        if not isinstance(blob, dict):
            continue

        summary = blob.get("summary") if isinstance(blob.get("summary"), dict) else {}
        misses = []

        ml = blob.get("missing_lines")

        if isinstance(ml, list):
            misses = ml

        elif isinstance(summary.get("missing_lines"), list):
            misses = summary["missing_lines"]

        misses = sorted(int(x) for x in misses if isinstance(x, (int, float)))

        for line_no in misses:
            missing_flat.append(f"{path}:{line_no}")

        misses_branches = blob.get("missing_branches") or summary.get("missing_branches")

        payload: list[Any] = []

        if isinstance(misses_branches, list):

            for entry in misses_branches:

                payload.append(entry)

                if isinstance(entry, dict):
                    payload.append(entry.get("line"))

        if payload:
            branch_misses_map[path] = payload

    return CoverageSnapshot(
        statement_coverage_percent=pct_stmt,
        branch_coverage_percent=pct_branch,
        missing_statements=sorted(set(missing_flat)),
        missing_branches_map=branch_misses_map,
    )


def load_recorded_paths(path: Path | None) -> list[dict[str, Any]]:
    if path is None or not path.exists():
        return []

    blob = json.loads(path.read_text(encoding="utf-8"))
    paths = blob.get("paths", [])

    if not isinstance(paths, list):

        return []

    return [item for item in paths if isinstance(item, dict)]


def summarize_paths(recorded_paths: Iterable[dict[str, Any]]) -> dict[str, Any]:
    seen_names: set[str] = set()

    unreachable_steps_observed: set[str] = set()

    loop_flags = {"zero": False, "one": False, "many": False}

    multi_hit = False
    exceptions_hit = False

    unreachable_tokens = ("unreachable", ":dead_", "hypothesis_dead", "never_written", "boom_maybe_dead")


    def _tag_loops(lower_step: str) -> None:

        for key, subs in LOOP_MARKER_SUBSTRINGS.items():

            if any(sub.lower() in lower_step for sub in subs):
                loop_flags[key] = True

        return None

    for item in recorded_paths:

        raw_name = item.get("name")

        if isinstance(raw_name, str):

            seen_names.add(raw_name)

            base_name = raw_name.split("::", maxsplit=1)[-1]
            if base_name in MULTI_FUNCTION_ROOTS:
                multi_hit = True

        for step in item.get("steps", []) or []:

            if not isinstance(step, str):
                continue

            lower = step.lower()

            _tag_loops(lower)

            if any(step.startswith(prefix) for prefix in EXCEPTION_MARKER_PREFIXES):
                exceptions_hit = True

            if any(token in lower for token in unreachable_tokens):
                unreachable_steps_observed.add(step)

    base_names = {name.split("::", maxsplit=1)[-1] for name in seen_names if isinstance(name, str)}

    missing_paths_list = sorted(EXPECTED_PATH_NAMES - base_names)

    return {
        "covered_path_names": sorted(base_names),
        "missing_paths": missing_paths_list,
        "unreachable_steps_observed": sorted(unreachable_steps_observed),
        "loop_flags": dict(loop_flags),
        "exceptions_hit": exceptions_hit,
        "multi_function_hit": multi_hit,
        "recorded_sequences": recorded_paths,
    }


def summarize_paths_normalized(recorded_paths_iter: Iterable[dict[str, Any]]) -> dict[str, Any]:
    payload = summarize_paths(recorded_paths_iter)

    lf = payload["loop_flags"]

    return {
        "covered_path_names": payload["covered_path_names"],
        "missing_paths": payload["missing_paths"],
        "unreachable_steps_observed": payload["unreachable_steps_observed"],
        "loop_zero_trip_covered": lf["zero"],
        "loop_one_trip_covered": lf["one"],
        "loop_n_trip_covered": lf["many"],
        "exception_paths_covered": payload["exceptions_hit"],
        "multi_function_paths_covered": payload["multi_function_hit"],
    }


def parse_vulture(path: Path | None) -> list[str]:
    if path is None or not path.exists():
        return []

    lines: list[str] = []

    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        candidate = raw.strip()

        if not candidate:
            continue

        if re.search(r"# reachable", candidate, re.I):
            continue

        lines.append(candidate)

    return lines


def parse_radon(path: Path | None) -> dict[str, Any]:
    if path is None or not path.exists():
        return {"status": "missing", "files": 0, "average_cc": None}

    try:
        data = json.loads(path.read_text(encoding="utf-8"))

    except json.JSONDecodeError:
        return {"status": "invalid_json", "files": 0, "average_cc": None}

    complexities: list[int] = []
    touched_files = 0

    for _, defs in data.items():

        if not isinstance(defs, list):
            continue

        touched_files += 1

        for block in defs:
            if isinstance(block, dict):
                cyclo_raw = None

                for candidate in (block.get("complexity"), block.get("complexity_estimate")):

                    try:
                        if candidate is None:
                            continue

                        cyclo_raw = float(candidate)

                    except (ValueError, TypeError):
                        continue

                    complexities.append(max(int(round(cyclo_raw)), 1))

    average_cc = (sum(complexities) / len(complexities)) if complexities else None

    return {
        "files_scanned_approx": touched_files,
        "average_cc": average_cc,
        "function_blocks_counted": len(complexities),
    }


MARKER_REGEX = re.compile(r"@pytest\.mark\.(?P<mark>positive|negative|partial)\b")


def ingest_test_marker_totals(tests_dir: Path) -> dict[str, int]:

    counts = {"positive": 0, "negative": 0, "partial": 0}

    if not tests_dir.exists():

        return counts

    for path in sorted(tests_dir.rglob("test_*.py")):
        tree = ""

        try:
            tree = path.read_text(encoding="utf-8", errors="ignore")

        except OSError:
            continue

        for marker in MARKER_REGEX.finditer(tree):

            bucket = marker.group("mark")

            if bucket in counts:

                counts[bucket] += 1

    return counts



class _MarkersVisitor(ast.NodeVisitor):
    """Collect stacked decorators on test_* synchronous / async hooks."""

    def __init__(self) -> None:
        super().__init__()
        self.pairs_with_xfail_and_negative = 0

    @staticmethod
    def _decorator_chain(node: ast.expr) -> str | None:
        parts: list[str] = []
        cursor: ast.expr | None = node

        while isinstance(cursor, ast.Attribute):
            parts.append(cursor.attr)
            cursor = cursor.value

        if isinstance(cursor, ast.Name):
            parts.append(cursor.id)

        if not parts:
            return None

        return ".".join(reversed(parts))

    def _markers_from_decorators(self, decos: list[ast.expr]) -> set[str]:
        found: set[str] = set()

        for deco in decos:
            target = deco.func if isinstance(deco, ast.Call) else deco

            chain = self._decorator_chain(target)

            if not chain or not chain.startswith("pytest.mark."):
                continue

            tail = chain.removeprefix("pytest.mark.")

            marker_name = tail.split(".", maxsplit=1)[0]

            found.add(marker_name)

        return found

    def _observe_test(self, name: str, decos: list[ast.expr]) -> None:

        if not name.startswith("test_"):
            return

        marks = self._markers_from_decorators(decos)

        if "negative" in marks and "xfail" in marks:
            self.pairs_with_xfail_and_negative += 1

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:  # noqa: N802

        self._observe_test(node.name, node.decorator_list)

        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:  # noqa: N802

        self._observe_test(node.name, node.decorator_list)

        self.generic_visit(node)


def count_xfailed_negative_tests(tests_dir: Path) -> int:

    total = 0

    if not tests_dir.exists():

        return 0

    for path in sorted(tests_dir.rglob("test_*.py")):
        try:
            module = ast.parse(path.read_text(encoding="utf-8"))

        except (OSError, SyntaxError):
            continue

        visitor = _MarkersVisitor()

        visitor.visit(module)

        total += visitor.pairs_with_xfail_and_negative

    return total

def export_metrics(reports_dir: Path, repo_root: Path | None = None) -> dict[str, Any]:
    repo_root = repo_root or reports_dir.parent

    cov_path = reports_dir / "coverage.json"

    coverage_blob: dict[str, Any] = {}

    if cov_path.exists():
        coverage_blob = json.loads(cov_path.read_text(encoding="utf-8"))

    snapshot = parse_coverage_blob(coverage_blob)

    path_summary = summarize_paths_normalized(load_recorded_paths(reports_dir / "paths_recorded.json"))

    vulture_candidates = parse_vulture(reports_dir / "vulture_dead_code.txt")

    radon_payload = parse_radon(reports_dir / "radon_cc.json")

    marker_counts = ingest_test_marker_totals(repo_root / "tests")

    xfailed_negatives = count_xfailed_negative_tests(repo_root / "tests")

    return {
        "statement_coverage_percent": snapshot.statement_coverage_percent,
        "missing_statements": snapshot.missing_statements,
        "branch_coverage_percent": snapshot.branch_coverage_percent,
        "missing_branches": snapshot.missing_branches_map,
        "covered_paths": path_summary["covered_path_names"],
        "missing_paths": path_summary["missing_paths"],
        "unreachable_paths": path_summary["unreachable_steps_observed"],
        "dead_code_candidates": vulture_candidates,
        "loop_zero_trip_covered": path_summary["loop_zero_trip_covered"],
        "loop_one_trip_covered": path_summary["loop_one_trip_covered"],
        "loop_n_trip_covered": path_summary["loop_n_trip_covered"],
        "exception_paths_covered": path_summary["exception_paths_covered"],
        "multi_function_paths_covered": path_summary["multi_function_paths_covered"],
        "positive_tests_count": marker_counts["positive"],
        "negative_tests_count": marker_counts["negative"],
        "partial_tests_count": marker_counts["partial"],
        "xfailed_negative_tests_count": xfailed_negatives,
        "radon_summary": radon_payload,
        "coverage_tool": "coverage.py/pytest-cov",
        "path_tracker_manifest": sorted(EXPECTED_PATH_NAMES),
        "reports_scanned_directory": str(reports_dir.resolve()),
    }


def write_json(payload: dict[str, Any], destination: Path) -> None:

    destination.parent.mkdir(parents=True, exist_ok=True)

    destination.write_text(json.dumps(payload, indent=2), encoding="utf-8")



def main(argv: list[str] | None = None) -> int:

    parser = argparse.ArgumentParser(description="Aggregate white-box lab metrics.")

    parser.add_argument("--reports-dir", type=Path, default=Path("reports"))

    parser.add_argument("--repo-root", type=Path, default=None)

    parser.add_argument("--out", type=Path, default=Path("reports") / "whitebox_metrics.json")

    args = parser.parse_args(argv)

    metrics = export_metrics(args.reports_dir, args.repo_root or args.reports_dir.parent)

    write_json(metrics, args.out)

    print(json.dumps(metrics, indent=2))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
