from __future__ import annotations

import argparse
import json
from pathlib import Path

from .template_minimality import (
    TemplateMinimalityError,
    build_template_minimality_report,
    render_template_minimality_markdown,
    validate_template_minimality_report,
)


def _load(path: Path) -> dict[str, object]:
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise TemplateMinimalityError(f"expected JSON object: {path}")
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="audit template minimality and merges")
    parser.add_argument("--inventory", required=True, type=Path)
    parser.add_argument("--generality", required=True, type=Path)
    parser.add_argument("--meta-templates", required=True, type=Path)
    parser.add_argument("--json-out", required=True, type=Path)
    parser.add_argument("--markdown-out", required=True, type=Path)
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    try:
        inventory = _load(args.inventory)
        generality = _load(args.generality)
        meta = _load(args.meta_templates)
        kwargs = {
            "inventory": inventory,
            "inventory_path": args.inventory,
            "generality": generality,
            "generality_path": args.generality,
            "meta_templates": meta,
            "meta_path": args.meta_templates,
            "project_root": args.project_root,
        }
        report = build_template_minimality_report(**kwargs)
        markdown = render_template_minimality_markdown(report)
        if args.check:
            recorded = _load(args.json_out)
            validate_template_minimality_report(recorded, **kwargs)
            if args.markdown_out.read_text() != markdown:
                raise TemplateMinimalityError("template minimality Markdown drifted")
            return 0
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.markdown_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        args.markdown_out.write_text(markdown)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(error)
        return 2
    print(f"template minimality report verified: {report['report_id']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
