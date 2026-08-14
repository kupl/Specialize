from __future__ import annotations

import argparse
import json
from pathlib import Path

from .load_cache_contracts import (
    LoadCacheContractError,
    build_load_cache_contract_report,
    compile_cache_certificate,
    render_load_cache_contract_markdown,
    validate_load_cache_contract_report,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="derive minimal LOAD_ATTR cache contracts")
    parser.add_argument("--cpython-root", required=True, type=Path)
    parser.add_argument("--generated-dir", required=True, type=Path)
    parser.add_argument("--json-out", required=True, type=Path)
    parser.add_argument("--markdown-out", required=True, type=Path)
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.check:
            recorded = json.loads(args.json_out.read_text())
            validate_load_cache_contract_report(
                recorded, cpython_root=args.cpython_root,
                generated_dir=args.generated_dir, project_root=args.project_root,
            )
            markdown = render_load_cache_contract_markdown(recorded)
            if args.markdown_out.read_text() != markdown:
                raise LoadCacheContractError("LOAD cache Markdown differs from report")
            return 0
        base = build_load_cache_contract_report(
            cpython_root=args.cpython_root, generated_dir=args.generated_dir,
            project_root=args.project_root,
        )
        certificate = compile_cache_certificate(
            project_root=args.project_root,
            instances=base["instances"],
            binding_hash=base["source_binding_sha256"],
        )
        report = build_load_cache_contract_report(
            cpython_root=args.cpython_root, generated_dir=args.generated_dir,
            project_root=args.project_root, certificate=certificate,
        )
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.markdown_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        args.markdown_out.write_text(render_load_cache_contract_markdown(report))
    except (LoadCacheContractError, OSError, ValueError, KeyError) as error:
        print(error)
        return 2
    print(f"LOAD cache contract report verified: {report['report_id']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
