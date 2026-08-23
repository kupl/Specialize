from __future__ import annotations

import argparse
from pathlib import Path

from .effect_pilot import build_effect_pilot, validate_report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate or validate the typed-effect generality pilot"
    )
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--cpython-root", type=Path)
    parser.add_argument(
        "--generated-dir", type=Path,
        default=Path("tools/cpython_specialize/generated"),
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("tools/cpython_specialize/generated/effect_pilot"),
    )
    parser.add_argument(
        "--certificate-dir", type=Path,
        default=Path("sequential/cpython_effect_pilot/generated"),
    )
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        names = (
            "CPython315EffectSummaries.json",
            "CPython315EffectSolverResults.json",
            "CPython315EffectProvenanceLedger.json",
            "CPython315EffectCertificates.json",
            "CPython315EffectRepairs.json",
        )
        errors = [
            f"{name}: {error}"
            for name in names
            for error in validate_report(args.output_dir / name)
        ]
        if errors:
            raise SystemExit("\n".join(errors))
        return 0
    if args.cpython_root is None:
        parser.error("--cpython-root is required unless --check is used")
    outputs = build_effect_pilot(
        project_root=args.project_root,
        cpython_root=args.cpython_root,
        generated_dir=args.generated_dir,
        output_dir=args.output_dir,
        certificate_dir=args.certificate_dir,
    )
    for kind, path in outputs.items():
        print(f"{kind}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
