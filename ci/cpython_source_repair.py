"""Fail-closed validation for the pinned recursion-guard source repair."""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

from .cpython_environment import (
    EnvironmentValidationError as CPythonEnvironmentError,
    validate_environment,
)


class SourceRepairError(RuntimeError):
    pass


def _git(cpython_root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=cpython_root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def validate_source_repair(
    *,
    project_root: Path,
    cpython_root: Path,
    patch_path: Path,
    expected_version: str,
    expected_commit: str,
) -> None:
    project_root = project_root.resolve()
    cpython_root = cpython_root.resolve()
    patch_path = patch_path.resolve()
    validate_environment(
        project_root=project_root,
        cpython_root=cpython_root,
        expected_version=expected_version,
        expected_commit=expected_commit,
        require_source_clean=False,
    )
    expected = patch_path.read_text()
    actual = _git(
        cpython_root,
        "diff",
        "--no-ext-diff",
        "--src-prefix=a/",
        "--dst-prefix=b/",
        "--",
        "Python/bytecodes.c",
    )
    if actual != expected:
        raise SourceRepairError(
            "Python/bytecodes.c does not exactly match the pinned guard repair"
        )
    staged = _git(cpython_root, "diff", "--cached", "--name-only")
    if staged:
        raise SourceRepairError("the repaired CPython checkout has staged changes")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", type=Path, required=True)
    parser.add_argument("--cpython-root", type=Path, required=True)
    parser.add_argument("--patch", type=Path, required=True)
    parser.add_argument("--expected-version", required=True)
    parser.add_argument("--expected-commit", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        validate_source_repair(
            project_root=args.project_root,
            cpython_root=args.cpython_root,
            patch_path=args.patch,
            expected_version=args.expected_version,
            expected_commit=args.expected_commit,
        )
    except (
        CPythonEnvironmentError,
        SourceRepairError,
        OSError,
        subprocess.CalledProcessError,
    ) as error:
        print(f"CPython source repair check failed: {error}")
        return 1
    print("CPython recursion-guard source repair verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
