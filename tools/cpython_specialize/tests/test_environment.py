from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ci.cpython_environment import (
    EnvironmentValidationError,
    resolve_rocq,
    validate_environment,
)


class EnvironmentValidationTests(unittest.TestCase):
    def test_local_rocq_is_preferred_without_path_lookup(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            local = root / "_opam/bin/rocq"
            local.parent.mkdir(parents=True)
            local.touch()
            with mock.patch(
                "ci.cpython_environment.shutil.which"
            ) as which:
                self.assertEqual(resolve_rocq(root), local)
            which.assert_not_called()

    def test_commit_mismatch_fails_before_kernel_invocation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            cpython = Path(temporary) / "cpython"
            (cpython / "Python").mkdir(parents=True)
            (cpython / "Python/bytecodes.c").touch()
            with mock.patch(
                "ci.cpython_environment.cpython_source_identity",
                return_value=("3.15.0b4", "unexpected"),
            ), mock.patch(
                "ci.cpython_environment.resolve_rocq"
            ) as resolve:
                with self.assertRaisesRegex(
                    EnvironmentValidationError, "commit mismatch"
                ):
                    validate_environment(
                        project_root=Path(temporary),
                        cpython_root=cpython,
                        expected_version="3.15.0b4",
                        expected_commit="expected",
                        require_source_clean=True,
                    )
            resolve.assert_not_called()

    def test_tracked_source_modification_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            cpython = Path(temporary) / "cpython"
            (cpython / "Python").mkdir(parents=True)
            (cpython / "Python/bytecodes.c").touch()
            with mock.patch(
                "ci.cpython_environment.cpython_source_identity",
                return_value=("3.15.0b4", "expected"),
            ), mock.patch(
                "ci.cpython_environment.source_tracked_dirty",
                return_value=True,
            ), mock.patch(
                "ci.cpython_environment.resolve_rocq"
            ) as resolve:
                with self.assertRaisesRegex(
                    EnvironmentValidationError, "tracked modifications"
                ):
                    validate_environment(
                        project_root=Path(temporary),
                        cpython_root=cpython,
                        expected_version="3.15.0b4",
                        expected_commit="expected",
                        require_source_clean=True,
                    )
            resolve.assert_not_called()

    def test_expected_environment_reports_source_and_kernel(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            cpython = root / "cpython"
            (cpython / "Python").mkdir(parents=True)
            (cpython / "Python/bytecodes.c").touch()
            rocq = root / "rocq"
            rocq.touch()
            with mock.patch(
                "ci.cpython_environment.cpython_source_identity",
                return_value=("3.15.0b4", "expected"),
            ), mock.patch(
                "ci.cpython_environment.source_tracked_dirty",
                return_value=False,
            ), mock.patch(
                "ci.cpython_environment.resolve_rocq",
                return_value=rocq,
            ), mock.patch(
                "ci.cpython_environment.subprocess.run",
                return_value=subprocess.CompletedProcess(
                    [str(rocq), "--version"], 0, "Rocq 9.0.0\n", ""
                ),
            ):
                report = validate_environment(
                    project_root=root,
                    cpython_root=cpython,
                    expected_version="3.15.0b4",
                    expected_commit="expected",
                    require_source_clean=True,
                )
            self.assertEqual(report.source_commit, "expected")
            self.assertFalse(report.source_tracked_dirty)
            self.assertEqual(report.rocq_binary, str(rocq))
            self.assertEqual(report.rocq_version, "Rocq 9.0.0")


if __name__ == "__main__":
    unittest.main()
