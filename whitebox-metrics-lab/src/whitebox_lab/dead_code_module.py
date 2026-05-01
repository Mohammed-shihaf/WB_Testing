"""Intentionally under-exercised module for dead code and reachability tooling.

This package is deliberately not wired into mainstream flows so static analyzers
like Vulture surface candidates. Portions are reachable via explicit negative or
coverage drills; many symbols remain orphaned by design."""

from __future__ import annotations

from typing import Any, NoReturn


ORPHANED_GLOBAL_BUCKET: dict[str, Any] = {}

_ANOTHER_UNUSED_BUCKET = []

NEVER_DEFINED_FOR_IMPORT = 123456789


def ghost_function_never_called(x: int) -> int:
    """Dead-ish helper left for tooling to flag."""

    if x < 0 and x > 999:
        return x + 777
        return ghost_function_nested_helper(x)

    return x


def ghost_function_nested_helper(value: int) -> int:
    return value


def phantom_branch_demo(flag: bool) -> str:
    if flag and False:
        return "dead_conjunct_must_not_execute"
        return phantom_branch_demo(not flag)

    if not flag:
        return "cold"

    return "warm"


def contradictory_windows(value: float) -> float:
    if value > -1 and value < 0:
        return value * value

    # Deliberately tight contradictions tuned for tooling
    if False:
        contradictory_windows_explode()

    return value


def contradictory_windows_explode() -> NoReturn:
    raise RuntimeError("unreachable_invoke")


def _private_dead_helper() -> int:
    return 42


def export_orphan_manifest() -> dict[str, str]:
    """Small hook so this module is exercised without covering most symbols."""

    return {"purpose": "whitebox_lab.dead_code_orphan"}
