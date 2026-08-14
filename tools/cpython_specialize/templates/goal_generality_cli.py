from __future__ import annotations

import argparse
import json
from pathlib import Path

from .goal_generality import (
    build_goal_generality_report,
    render_goal_generality_markdown,
)


def _write_or_check(path: Path, text: str, check: bool) -> bool:
    if check:
        return path.is_file() and path.read_text() == text
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--before-generality", type=Path, required=True)
    parser.add_argument("--project-root", type=Path, default=Path("."))
    parser.add_argument("--json-out", type=Path, required=True)
    parser.add_argument("--markdown-out", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    inventory = json.loads(args.inventory.read_text())
    before = json.loads(args.before_generality.read_text())
    report = build_goal_generality_report(
        inventory, before, project_root=args.project_root
    )
    rendered_json = json.dumps(report, indent=2, sort_keys=True) + "\n"
    rendered_markdown = render_goal_generality_markdown(report)
    okay = _write_or_check(args.json_out, rendered_json, args.check)
    okay = _write_or_check(args.markdown_out, rendered_markdown, args.check) and okay
    return 0 if okay else 1


if __name__ == "__main__":
    raise SystemExit(main())
