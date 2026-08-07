from __future__ import annotations

import argparse
import json
from pathlib import Path

from .source_mutation_evaluation import (
    SourceMutationEvaluationError,
    build_source_mutation_evaluation,
    validate_source_mutation_evaluation,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="run source-to-extractor specialization mutations"
    )
    parser.add_argument("--cpython-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--check", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        report = build_source_mutation_evaluation(args.cpython_root)
        validate_source_mutation_evaluation(report)
        rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
        if args.check:
            if not args.output.is_file() or args.output.read_text() != rendered:
                raise SourceMutationEvaluationError(
                    f"source mutation evaluation is stale: {args.output}"
                )
        else:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered)
    except (SourceMutationEvaluationError, OSError, ValueError) as error:
        print(error)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
