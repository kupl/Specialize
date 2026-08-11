"""CLI for the derived RQ3 v2 recursion/state scope report."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .rq3_v2_recursion_scope import (
    RQ3V2RecursionScopeError,
    build_rq3_v2_recursion_scope,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="derive the recursion/state-only RQ3 v2 report"
    )
    parser.add_argument("--broad-v21-report", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    try:
        broad = json.loads(args.broad_v21_report.read_text())
        if not isinstance(broad, dict):
            raise RQ3V2RecursionScopeError("broad v2.1 report is not an object")
        content = json.dumps(
            build_rq3_v2_recursion_scope(broad), indent=2, sort_keys=True
        ) + "\n"
        if args.check:
            if not args.output.is_file() or args.output.read_text() != content:
                raise RQ3V2RecursionScopeError(
                    f"recursion scope report is stale: {args.output}"
                )
        else:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(content)
    except (
        RQ3V2RecursionScopeError,
        OSError,
        UnicodeError,
        ValueError,
        json.JSONDecodeError,
    ) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
