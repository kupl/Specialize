from __future__ import annotations

import argparse
import json
from pathlib import Path

from .meta_templates import (
    build_meta_template_report,
    render_meta_template_markdown,
    validate_meta_template_report,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate meta-template sharing report")
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    parser.add_argument("--markdown-out", type=Path, required=True)
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    inventory = json.loads(args.inventory.read_text())
    expected = build_meta_template_report(
        inventory, project_root=args.project_root
    )
    markdown = render_meta_template_markdown(expected)
    if args.check:
        recorded = json.loads(args.json_out.read_text())
        validate_meta_template_report(
            recorded, inventory=inventory, project_root=args.project_root
        )
        if args.markdown_out.read_text() != markdown:
            raise SystemExit("meta-template Markdown differs from recomputation")
        return 0
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.markdown_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(expected, indent=2, sort_keys=True) + "\n")
    args.markdown_out.write_text(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

