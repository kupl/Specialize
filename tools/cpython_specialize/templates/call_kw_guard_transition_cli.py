from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess

from .call_kw_guard_transition_evaluation import (
    CallKwGuardTransitionEvaluationError,
    build_call_kw_guard_transition_evaluation,
    validate_call_kw_guard_transition_evaluation,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="kernel-check the CALL_KW recursion-guard transition"
    )
    parser.add_argument("--cpython-root", required=True, type=Path)
    parser.add_argument("--project-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = build_call_kw_guard_transition_evaluation(
            args.cpython_root, project_root=args.project_root
        )
        validate_call_kw_guard_transition_evaluation(report)
        rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
        if args.check:
            if not args.output.is_file() or args.output.read_text() != rendered:
                raise CallKwGuardTransitionEvaluationError(
                    f"CALL_KW guard-transition evaluation is stale: {args.output}"
                )
        else:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered)
    except (
        CallKwGuardTransitionEvaluationError,
        OSError,
        subprocess.SubprocessError,
        ValueError,
    ) as error:
        print(error)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
