"""Generate or verify manifest-bound template generality artifacts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .generality import (
    GeneralityError,
    build_generality_report,
    generality_report_errors,
    render_generality_markdown,
)


def _load(path: Path, label: str) -> dict[str, object]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise GeneralityError(f"cannot read {label}: {error}") from error
    if not isinstance(value, dict):
        raise GeneralityError(f"{label} must be an object")
    return value


def _write_or_check(path: Path, content: str, check: bool) -> None:
    if check:
        try:
            actual = path.read_text()
        except OSError as error:
            raise GeneralityError(f"cannot read frozen artifact {path}: {error}") from error
        if actual != content:
            raise GeneralityError(f"generality artifact drifted: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="build template generality metrics")
    parser.add_argument("--inventory", required=True, type=Path)
    parser.add_argument("--json-out", required=True, type=Path)
    parser.add_argument("--markdown-out", required=True, type=Path)
    parser.add_argument("--previous-report", type=Path)
    parser.add_argument(
        "--project-root", type=Path, default=Path(__file__).resolve().parents[3]
    )
    parser.add_argument("--check", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        inventory = _load(args.inventory, "inventory")
        previous = (
            None if args.previous_report is None else _load(args.previous_report, "previous report")
        )
        report = build_generality_report(
            inventory=inventory,
            inventory_path=args.inventory,
            project_root=args.project_root,
            previous=previous,
            previous_path=args.previous_report,
        )
        errors = generality_report_errors(
            report,
            inventory=inventory,
            inventory_path=args.inventory,
            project_root=args.project_root,
            previous=previous,
            previous_path=args.previous_report,
        )
        if errors:
            raise GeneralityError("\n".join(errors))
        json_content = json.dumps(report, indent=2, sort_keys=True) + "\n"
        markdown_content = render_generality_markdown(report)
        _write_or_check(args.json_out, json_content, args.check)
        _write_or_check(args.markdown_out, markdown_content, args.check)
    except (GeneralityError, OSError, KeyError, TypeError, ValueError) as error:
        print(error)
        return 2
    print(f"generality report verified: {report['report_id']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

