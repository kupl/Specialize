"""Concrete probes for the two recursion-boundary verification failures.

Run this file with the pinned CPython 3.15.0b4 executable.  The coordinator
starts fresh worker processes so that an un-warmed generic call site can be
compared with a call site that is known, through ``dis``, to have specialized.

This is a runtime reproduction aid, not part of the trusted Rocq proof base.
Its output must only be treated as a successful reproduction when the opcode
checks and the observed result checks both pass.
"""

from __future__ import annotations

import argparse
import dis
import json
import subprocess
import sys
from collections.abc import Callable
from typing import Any


PINNED_VERSION = (3, 15, 0, "beta", 4)
CASES = ("call-ex-py", "call-kw-bound-method")
MODES = ("control", "specialized")


_EMPTY_ARGS: tuple[()] = ()
_call_ex_boundary_claimed = False
_call_ex_target_hits = 0
_call_kw_boundary_claimed = False
_call_kw_target_hits = 0


def _call_ex_target() -> int:
    global _call_ex_target_hits
    _call_ex_target_hits += 1
    return 42


class _Receiver:
    def target(self, *, value: int) -> int:
        global _call_kw_target_hits
        _call_kw_target_hits += 1
        return value


_BOUND_TARGET = _Receiver().target


def _call_ex_probe(warm: bool) -> int:
    """Execute one shared CALL_FUNCTION_EX site in warm or boundary mode."""

    global _call_ex_boundary_claimed
    while not warm:
        try:
            return _call_ex_probe(False)
        except RecursionError:
            # Only the deepest active probe may attempt the target call.  If
            # the generic target call raises RecursionError, outer handlers
            # re-raise it instead of retrying after one frame has unwound.
            if _call_ex_boundary_claimed:
                raise
            _call_ex_boundary_claimed = True
            # Return through the loop header.  This prevents the compiler from
            # cloning the following call into separate exception-handler
            # epilogues, so warmup and boundary execution share one cache.
            warm = True
    # Both the warmup exception and the first recursion-boundary exception
    # must join this single source call site.  The worker verifies that the
    # compiler emitted exactly one matching adaptive opcode.
    return _call_ex_target(*_EMPTY_ARGS)


def _call_kw_bound_method_probe(warm: bool) -> int:
    """Execute one shared bound-method CALL_KW site in warm or boundary mode."""

    global _call_kw_boundary_claimed
    while not warm:
        try:
            return _call_kw_bound_method_probe(False)
        except RecursionError:
            if _call_kw_boundary_claimed:
                raise
            _call_kw_boundary_claimed = True
            warm = True
    return _BOUND_TARGET(value=43)


def _version_payload() -> dict[str, Any]:
    return {
        "implementation": sys.implementation.name,
        "version": sys.version,
        "version_info": [
            sys.version_info.major,
            sys.version_info.minor,
            sys.version_info.micro,
            sys.version_info.releaselevel,
            sys.version_info.serial,
        ],
        "git": list(getattr(sys, "_git", ())),
        "executable": sys.executable,
    }


def _is_pinned_interpreter() -> bool:
    actual = (
        sys.version_info.major,
        sys.version_info.minor,
        sys.version_info.micro,
        sys.version_info.releaselevel,
        sys.version_info.serial,
    )
    return sys.implementation.name == "cpython" and actual == PINNED_VERSION


def _opnames(function: Callable[..., Any]) -> list[str]:
    return [
        instruction.opname
        for instruction in dis.get_instructions(
            function, adaptive=True, show_caches=False
        )
    ]


def _case_configuration(
    case: str,
) -> tuple[Callable[[bool], int], str, str, Callable[[], int]]:
    if case == "call-ex-py":
        return (
            _call_ex_probe,
            "CALL_FUNCTION_EX",
            "CALL_EX_PY",
            lambda: _call_ex_target_hits,
        )
    if case == "call-kw-bound-method":
        return (
            _call_kw_bound_method_probe,
            "CALL_KW",
            "CALL_KW_BOUND_METHOD",
            lambda: _call_kw_target_hits,
        )
    raise ValueError(f"unknown case: {case}")


def _run_worker(
    case: str,
    mode: str,
    warmup: int,
    recursion_limit: int,
    allow_other_version: bool,
) -> dict[str, Any]:
    function, generic_opcode, specialized_opcode, target_hits = (
        _case_configuration(case)
    )
    result: dict[str, Any] = {
        "case": case,
        "mode": mode,
        "interpreter": _version_payload(),
        "warmup_iterations": warmup if mode == "specialized" else 0,
        "recursion_limit": recursion_limit,
        "expected_generic_opcode": generic_opcode,
        "expected_specialized_opcode": specialized_opcode,
    }

    if not allow_other_version and not _is_pinned_interpreter():
        result.update(
            status="unsupported-interpreter",
            detail="expected CPython 3.15.0b4; pass --allow-other-version only for exploratory runs",
        )
        return result

    before = _opnames(function)
    result["opnames_before_warmup"] = before
    if mode == "specialized":
        for _ in range(warmup):
            observed = function(True)
            if observed not in (42, 43):
                result.update(
                    status="warmup-failure",
                    detail=f"unexpected warmup result: {observed!r}",
                )
                return result

    ready = _opnames(function)
    result["opnames_before_boundary"] = ready
    expected_opcode = specialized_opcode if mode == "specialized" else generic_opcode
    expected_opcode_count = ready.count(expected_opcode)
    result["expected_opcode_count_before_boundary"] = expected_opcode_count
    if expected_opcode_count != 1:
        result.update(
            status="opcode-mismatch",
            detail=(
                f"expected exactly one {expected_opcode} before boundary "
                f"execution, found {expected_opcode_count}"
            ),
            target_hits_before_boundary=target_hits(),
        )
        return result

    sys.setrecursionlimit(recursion_limit)
    result["target_hits_before_boundary"] = target_hits()
    try:
        value = function(False)
    except RecursionError as error:
        observation: dict[str, Any] = {
            "kind": "recursion-error",
            "message": str(error),
        }
    except BaseException as error:  # pragma: no cover - diagnostic reporting.
        observation = {
            "kind": "unexpected-exception",
            "type": type(error).__name__,
            "message": str(error),
        }
    else:
        observation = {"kind": "returned", "value": value}

    after = _opnames(function)
    result.update(
        status="observed",
        observation=observation,
        target_hits_after_boundary=target_hits(),
        opnames_after_boundary=after,
        opcode_stable=(after.count(expected_opcode) == 1),
    )
    return result


def _worker_command(
    case: str,
    mode: str,
    warmup: int,
    recursion_limit: int,
    allow_other_version: bool,
) -> list[str]:
    command = [
        sys.executable,
        __file__,
        "--worker",
        "--case",
        case,
        "--mode",
        mode,
        "--warmup",
        str(warmup),
        "--recursion-limit",
        str(recursion_limit),
    ]
    if allow_other_version:
        command.append("--allow-other-version")
    return command


def _run_coordinator(args: argparse.Namespace) -> int:
    selected_cases = CASES if args.case == "all" else (args.case,)
    results: list[dict[str, Any]] = []
    for case in selected_cases:
        for mode in MODES:
            completed = subprocess.run(
                _worker_command(
                    case,
                    mode,
                    args.warmup,
                    args.recursion_limit,
                    args.allow_other_version,
                ),
                check=False,
                capture_output=True,
                text=True,
            )
            try:
                worker_result = json.loads(completed.stdout)
            except json.JSONDecodeError:
                worker_result = {
                    "case": case,
                    "mode": mode,
                    "status": "worker-failure",
                    "returncode": completed.returncode,
                    "stdout": completed.stdout,
                    "stderr": completed.stderr,
                }
            results.append(worker_result)

    comparisons: list[dict[str, Any]] = []
    for case in selected_cases:
        by_mode = {
            result["mode"]: result
            for result in results
            if result.get("case") == case
        }
        control = by_mode.get("control", {})
        specialized = by_mode.get("specialized", {})
        control_observation = control.get("observation", {})
        specialized_observation = specialized.get("observation", {})
        common = (
            control.get("status") == "observed"
            and specialized.get("status") == "observed"
            and control_observation.get("kind") == "recursion-error"
            and control.get("target_hits_after_boundary")
            == control.get("target_hits_before_boundary")
        )
        if args.expect == "failure-region":
            expectation_met = (
                common
                and specialized_observation.get("kind") == "returned"
                and specialized.get("target_hits_after_boundary")
                == specialized.get("target_hits_before_boundary", 0) + 1
                and control.get("opcode_stable") is True
                and specialized.get("opcode_stable") is True
            )
        else:
            expectation_met = (
                common
                and specialized_observation.get("kind") == "recursion-error"
                and specialized.get("target_hits_after_boundary")
                == specialized.get("target_hits_before_boundary")
            )
        comparisons.append(
            {
                "case": case,
                "expectation": args.expect,
                "expectation_met": expectation_met,
                "reproduced": (
                    expectation_met if args.expect == "failure-region" else False
                ),
                "control_status": control.get("status"),
                "control_observation": control_observation,
                "specialized_status": specialized.get("status"),
                "specialized_observation": specialized_observation,
            }
        )

    payload = {
        "schema_version": 1,
        "purpose": "CPython specialization recursion-boundary reproduction",
        "expected_behavior": args.expect,
        "results": results,
        "comparisons": comparisons,
        "all_expectations_met": all(
            item["expectation_met"] for item in comparisons
        ),
    }
    payload["all_reproduced"] = (
        args.expect == "failure-region" and payload["all_expectations_met"]
    )
    print(json.dumps(payload, indent=2, sort_keys=True))
    if payload["all_expectations_met"]:
        return 0
    if any(result.get("status") == "unsupported-interpreter" for result in results):
        return 2
    return 1


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=("all", *CASES), default="all")
    parser.add_argument("--mode", choices=MODES, help=argparse.SUPPRESS)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--warmup", type=int, default=100)
    parser.add_argument("--recursion-limit", type=int, default=200)
    parser.add_argument(
        "--expect",
        choices=("failure-region", "guarded-equivalence"),
        default="failure-region",
        help=(
            "expected relation between generic and warmed specialized paths"
        ),
    )
    parser.add_argument(
        "--allow-other-version",
        action="store_true",
        help="run outside CPython 3.15.0b4 for exploration",
    )
    return parser


def main() -> int:
    args = _parser().parse_args()
    if args.warmup <= 0:
        raise SystemExit("--warmup must be positive")
    if args.recursion_limit < 100:
        raise SystemExit("--recursion-limit must be at least 100")
    if args.worker:
        if args.case == "all" or args.mode is None:
            raise SystemExit("workers require one --case and --mode")
        print(
            json.dumps(
                _run_worker(
                    args.case,
                    args.mode,
                    args.warmup,
                    args.recursion_limit,
                    args.allow_other_version,
                ),
                sort_keys=True,
            )
        )
        return 0
    return _run_coordinator(args)


if __name__ == "__main__":
    raise SystemExit(main())
