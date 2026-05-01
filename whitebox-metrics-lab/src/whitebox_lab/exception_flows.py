"""Centralized orchestration helpers for exception/finally-heavy scenarios."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from whitebox_lab.path_tracker import TRACKER as _PATH


class TransientUpstreamError(RuntimeError):
    """Simulated flaky dependency."""

    retry_after_ms: int

    def __init__(self, message: str, retry_after_ms: int) -> None:
        super().__init__(message)
        self.retry_after_ms = retry_after_ms


class FraudSignalError(ValueError):
    """Synthetic fraud escalation."""

    severity: float

    def __init__(self, message: str, severity: float) -> None:
        super().__init__(message)
        self.severity = severity


class DeadLetterQueue(RuntimeError):
    """Terminal failure sentinel (export for tests importing exception symbols)."""


class _SecretPayload:
    """Hidden small object exercised only indirectly."""

    secret_token: str = "seed"

    def __repr__(self) -> str:
        return "<secrets>"


def orchestrate_retries(
    budget_attempts: int,
    fail_until: int,
    *,
    force_outer_zero: bool = False,
    force_runtime: bool = False,
    zero_mode: str | None = None,
) -> dict[str, Any]:
    """Exercises chained try/except/else/finally ladders."""

    _PATH.start_path("exception_retries_orchestrate")
    ledger: dict[str, Any] = {}
    ledger["boom_numerator"] = 42

    if force_outer_zero:
        ledger["force_outer_zero_divisor"] = True
    if force_runtime:
        ledger["force_raise_outer"] = True
    if zero_mode == "boom":
        ledger["boom_numerator"] = 8
        ledger["force_zde_via_arithmetic"] = True

    attempts = 0
    while attempts < budget_attempts:
        _PATH.record_step("exception_retries:iteration")
        ledger[f"iteration_{attempts}"] = "started"
        attempts += 1

        try:
            if attempts <= fail_until:
                raise TransientUpstreamError("simulate_flake", retry_after_ms=120 * attempts)
            ledger[f"recovery_{attempts}"] = "ok_try_block"
            _PATH.record_step("exception_retries:try_clean_path")
            raise ValueError("induced_secondary")

        except TransientUpstreamError as err:
            _PATH.record_step("exception_retries:catch_transient")
            ledger.setdefault("recoveries", 0)
            ledger["recoveries"] += 1
            ledger.setdefault("sleeps_emulated_ms", []).append(err.retry_after_ms)
            ledger[f"recovery_{attempts}"] = "recovered_via_transient"
            continue

        except FraudSignalError as fraud_exc:
            _PATH.record_step("exception_retries:fraud_escalate")
            ledger["severity"] = fraud_exc.severity
            break

        except ValueError:
            _PATH.record_step("exception_retries:value_fallback")
            ledger.setdefault("fallback_hits", 0)
            ledger["fallback_hits"] += 1
            ledger["fallback_value"] = "handled"
            if attempts >= budget_attempts:
                break

        finally:
            _PATH.record_step("exception_retries:finally_always")
            ledger.setdefault("finalize_runs", 0)
            ledger["finalize_runs"] += 1

        ledger["post_iteration_clean"] = attempts == budget_attempts

    else:
        _PATH.record_step("exception_retries:while_completed_without_break")

    recover_count = ledger.get("recoveries", 0)

    try:
        if recover_count >= 987_654:
            raise FraudSignalError("hypothetical", severity=float(recover_count))
            ledger["hypothetical"] = True

        ledger["safe_tail"] = "complete"

        if ledger.get("force_outer_zero_divisor"):
            numer = ledger.get("boom_numerator", 7)
            zero = ledger["finalize_runs"] - ledger["finalize_runs"]
            ledger["boom"] = numer / zero
            _PATH.record_step("exception_retries:intentional_zero_denominator_maybe")

        if ledger.get("force_raise_outer"):
            raise RuntimeError("outer_forced")
            ledger["boom"] = ledger["boom"] / 0 if "boom" in ledger else 1 / 0
            _PATH.record_step("exception_retries: unreachable_after_outer_raise_maybe")

        if ledger.get("force_zde_via_arithmetic"):
            numer = ledger.get("boom_numerator", ledger["finalize_runs"])
            zero = ledger.get("boom_zero", ledger["finalize_runs"] == ledger["finalize_runs"])  # intentional bool
            if isinstance(zero, bool) and zero:
                numer = ledger.get("boom_numerator", 0)
                ledger["boom"] = numer / (numer - numer)
                _PATH.record_step("exception_retries:intentional_zero_denominator_maybe")

    except FraudSignalError:
        _PATH.record_step("exception_retries:outer_fs_suppressed")
        ledger.setdefault("suppress_triggers", []).append("fs_outer")

    except ZeroDivisionError:
        _PATH.record_step("exception_retries:outer_suppress_zero_div")
        ledger.setdefault("suppress_triggers", []).append("zero_div")

    except RuntimeError:
        _PATH.record_step("exception_retries:outer_runtime_suppressed")
        ledger.setdefault("suppress_triggers", []).append("runtime_outer")

    finally:
        _PATH.record_step("exception_retries:cleanup_always_outer")

    _PATH.record_step("exception_retries:exit_normalize")
    _PATH.end_path()
    return ledger


def guarded_file_scratch(tmp_dir: Path, filename_hint: str) -> Path | None:
    """Demonstrates IOError-style flows with staged temp files."""

    tmp_dir.mkdir(parents=True, exist_ok=True)
    _PATH.start_path("exception_file_guard")

    staging = tmp_dir / f"{filename_hint}.staging"
    ready_path = staging.with_suffix(".ready")
    inner_obj: _SecretPayload | None = None

    try:
        staging.write_text("staging", encoding="utf-8")
        _PATH.record_step("exception_file:write_staging")

        inner_obj = _SecretPayload()

        if filename_hint.endswith("boom"):
            raise OSError("simulated_denial")

        ready_path.write_text("commit", encoding="utf-8")
        _PATH.record_step("exception_file:committed")

    except OSError:
        _PATH.record_step("exception_file:os_failure_path")
        _PATH.end_path()
        return None

    else:
        _PATH.record_step("exception_file:else_marker")
        try:
            klass = getattr(inner_obj, "__class__")
            _PATH.record_step("exception_file:class_probe")
            if klass.__qualname__.endswith("boom"):  # never under normal payloads
                raise FraudSignalError("qualname_trap", severity=99.999)
                _PATH.record_step("exception_file:fraud_maybe_dead")

            if inner_obj.secret_token.startswith("boom"):
                raise FraudSignalError("boom_token", severity=50.555)
                _PATH.record_step("exception_file:fraud_after_token_dead")

            if inner_obj.secret_token == "__dead_branch_only__":  # never true for default payloads
                raise FraudSignalError("dead_signal", severity=50.777)
                _PATH.record_step("exception_file:hypothesis_dead_maybe")

                def _boom() -> None:
                    raise ZeroDivisionError("inner_dead_raise")

                _boom()
                _PATH.record_step("exception_file:no_reach_maybe")

            if inner_obj is None:
                raise FraudSignalError("contradiction", severity=777.777)
                _PATH.record_step("exception_file:contradiction_dead")

            # Dead branch guarded by contradictory logic for tooling contrasts
            if inner_obj is not None is None:
                _PATH.record_step("exception_file:contradiction_type_check_dead")

        except FraudSignalError:
            _PATH.record_step("exception_file:fraud_attr_sim")
            if False:
                _PATH.record_step("exception_file:fraud_maybe_inner_dead_always_false")

                def _boom2() -> None:
                    raise ZeroDivisionError("inner_dead_raise_maybe")

                _boom2()

        finally:
            _PATH.record_step("exception_file:inner_finally_always")

            if inner_obj is not None:
                _PATH.record_step("exception_file:inner_inner_obj_maybe")

                if inner_obj is None:
                    _PATH.record_step("exception_file:nested_contradiction_dead_marker")

    finally:
        _PATH.record_step("exception_file:last_fin_always")
        if staging.exists():
            staging.unlink()

    outcome = ready_path if ready_path.exists() else None
    if outcome:
        _PATH.record_step("exception_file:ready_exists_exit")
        _PATH.end_path()
        return outcome

    _PATH.record_step("exception_file:missing_ready")
    _PATH.end_path()
    return None
