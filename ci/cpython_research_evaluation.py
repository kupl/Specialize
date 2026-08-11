"""Portable validation of the frozen RQ1/RQ2 research evaluation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ci.cpython_guard_replay import portable_guard_report_errors
from tools.cpython_specialize import research_evaluation
from tools.cpython_specialize.research_evaluation import ResearchEvaluationError


def validate_portable_research_evaluation(
    *, config_path: Path, expected_path: Path, project_root: Path
) -> str:
    """Rebuild the evaluation while delegating guard checks to portable replay.

    The evaluation is content-addressed except for original-guard Rocq [.vo]
    byte hashes.  Those build-local binaries are separately recompiled and
    stable-bound by ``ci.cpython_guard_replay`` in the same CI gate.
    """

    original_validator = research_evaluation.validate_guard_analysis_report

    def portable_validator(report: dict[str, object], *, project_root: Path) -> list[str]:
        return portable_guard_report_errors(report, project_root=project_root)

    research_evaluation.validate_guard_analysis_report = portable_validator
    try:
        actual = research_evaluation.build_research_evaluation(
            config_path, project_root=project_root
        )
    finally:
        research_evaluation.validate_guard_analysis_report = original_validator

    expected = json.loads(expected_path.read_text())
    if actual != expected:
        raise ResearchEvaluationError("portable research evaluation drift")
    if actual.get("all_completion_conditions_met") is not True:
        raise ResearchEvaluationError("research completion conditions are false")
    evaluation_id = actual.get("evaluation_id")
    if not isinstance(evaluation_id, str) or not evaluation_id:
        raise ResearchEvaluationError("research evaluation identity is missing")
    return evaluation_id


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--expected", type=Path, required=True)
    parser.add_argument("--project-root", type=Path, default=Path("."))
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        evaluation_id = validate_portable_research_evaluation(
            config_path=args.config,
            expected_path=args.expected,
            project_root=args.project_root.resolve(),
        )
    except (OSError, ValueError, json.JSONDecodeError, ResearchEvaluationError) as error:
        print(f"portable research evaluation failed: {error}")
        return 1
    print(f"portable research evaluation preserved: {evaluation_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
