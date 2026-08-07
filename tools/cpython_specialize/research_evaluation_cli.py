from __future__ import annotations

import argparse
import json
from pathlib import Path

from .research_evaluation import (
    ResearchEvaluationError,
    build_research_evaluation,
    write_research_evaluation,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--project-root", type=Path, default=Path("."))
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    try:
        evaluation = build_research_evaluation(
            args.config, project_root=args.project_root
        )
        if evaluation["all_completion_conditions_met"] is not True:
            missing = [
                key for key, value in evaluation["completion"].items() if not value
            ]
            raise ResearchEvaluationError(
                "research completion conditions are false: " + ", ".join(missing)
            )
        if args.check:
            expected = json.loads(args.out.read_text())
            if evaluation != expected:
                raise ResearchEvaluationError("research evaluation drift")
            print(f"research evaluation preserved: {evaluation['evaluation_id']}")
        else:
            write_research_evaluation(args.out, evaluation)
            print(f"research evaluation generated: {evaluation['evaluation_id']}")
        return 0
    except (OSError, ValueError, json.JSONDecodeError, ResearchEvaluationError) as error:
        print(f"research evaluation failed: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
