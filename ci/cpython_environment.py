"""Fail-closed checks for the pinned specialization-verifier environment."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path

from tools.cpython_specialize.extractor import cpython_source_identity


class EnvironmentValidationError(RuntimeError):
    """The requested proof environment does not match its declared identity."""


@dataclass(frozen=True)
class EnvironmentReport:
    cpython_root: str
    source_version: str
    source_commit: str
    source_tracked_dirty: bool
    rocq_binary: str
    rocq_version: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _run(command: list[str], *, cwd: Path | None = None) -> str:
    try:
        result = subprocess.run(
            command,
            cwd=cwd,
            check=True,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as error:
        raise EnvironmentValidationError(
            f"required executable is missing: {command[0]}"
        ) from error
    except subprocess.CalledProcessError as error:
        diagnostic = (error.stderr or error.stdout).strip()
        suffix = f": {diagnostic}" if diagnostic else ""
        raise EnvironmentValidationError(
            f"command failed: {' '.join(command)}{suffix}"
        ) from error
    return result.stdout.strip()


def resolve_rocq(project_root: Path) -> Path:
    local = project_root.resolve() / "_opam/bin/rocq"
    if local.is_file():
        return local
    discovered = shutil.which("rocq")
    if discovered is None:
        raise EnvironmentValidationError(
            "Rocq is unavailable; install it or provide _opam/bin/rocq"
        )
    return Path(discovered).resolve()


def source_tracked_dirty(cpython_root: Path) -> bool:
    status = _run(
        ["git", "status", "--porcelain", "--untracked-files=no"],
        cwd=cpython_root,
    )
    return bool(status)


def validate_environment(
    *,
    project_root: Path,
    cpython_root: Path,
    expected_version: str,
    expected_commit: str,
    require_source_clean: bool,
) -> EnvironmentReport:
    project_root = project_root.resolve()
    cpython_root = cpython_root.resolve()
    if not (cpython_root / "Python/bytecodes.c").is_file():
        raise EnvironmentValidationError(
            f"CPython bytecode source is missing: {cpython_root}"
        )

    source_version, source_commit = cpython_source_identity(cpython_root)
    if source_version != expected_version:
        raise EnvironmentValidationError(
            "CPython version mismatch: "
            f"expected {expected_version}, got {source_version}"
        )
    if source_commit != expected_commit:
        raise EnvironmentValidationError(
            "CPython commit mismatch: "
            f"expected {expected_commit}, got {source_commit}"
        )

    dirty = source_tracked_dirty(cpython_root)
    if require_source_clean and dirty:
        raise EnvironmentValidationError(
            f"CPython checkout has tracked modifications: {cpython_root}"
        )

    rocq = resolve_rocq(project_root)
    rocq_version = _run([str(rocq), "--version"])
    return EnvironmentReport(
        cpython_root=str(cpython_root),
        source_version=source_version,
        source_commit=source_commit,
        source_tracked_dirty=dirty,
        rocq_binary=str(rocq),
        rocq_version=rocq_version,
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", type=Path, required=True)
    parser.add_argument("--cpython-root", type=Path, required=True)
    parser.add_argument("--expected-version", required=True)
    parser.add_argument("--expected-commit", required=True)
    parser.add_argument("--require-source-clean", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        report = validate_environment(
            project_root=args.project_root,
            cpython_root=args.cpython_root,
            expected_version=args.expected_version,
            expected_commit=args.expected_commit,
            require_source_clean=args.require_source_clean,
        )
    except EnvironmentValidationError as error:
        print(f"environment validation failed: {error}")
        return 2
    print(json.dumps(report.to_dict(), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
