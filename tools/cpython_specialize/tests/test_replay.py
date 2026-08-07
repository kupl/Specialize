from __future__ import annotations

import json
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from tools.cpython_specialize.templates.manifest import canonical_json, sha256_text
from tools.cpython_specialize.templates.replay import (
    ReplayError,
    main as replay_main,
    replay_report,
)


class ReplayTests(unittest.TestCase):
    def _report_text(self) -> str:
        return json.dumps(
            {
                "schema_version": 5,
                "run_manifest": {
                    "run_id": "run-test",
                    "selection_mode": "all-discovered",
                    "source_commit": "a" * 40,
                    "kernel_check_requested": True,
                },
                "tcb_inventory": {"inventory_id": "tcb-test"},
                "discovery": {"selected": []},
                "plans": [],
            },
            indent=2,
            sort_keys=True,
        ) + "\n"

    def test_replay_uses_fixed_cli_and_compares_complete_report(self) -> None:
        expected = self._report_text()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            report_path = root / "stored.json"
            report_path.write_text(expected)

            def fake_run(command: tuple[str, ...], **_: object) -> None:
                self.assertIn("tools.cpython_specialize.templates.cli", command)
                self.assertIn("--all-discovered", command)
                self.assertIn("--kernel-check", command)
                output = Path(command[command.index("--report-out") + 1])
                output.write_text(expected)

            with patch(
                "tools.cpython_specialize.templates.replay._source_commit",
                return_value="a" * 40,
            ), patch(
                "tools.cpython_specialize.templates.replay.subprocess.run",
                side_effect=fake_run,
            ):
                run_id = replay_report(
                    report_path=report_path,
                    cpython_root=root,
                    project_root=root,
                )

        self.assertEqual(run_id, "run-test")

    def test_replay_rejects_wrong_source_commit_before_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            report_path = root / "stored.json"
            report_path.write_text(self._report_text())
            with patch(
                "tools.cpython_specialize.templates.replay._source_commit",
                return_value="b" * 40,
            ):
                with self.assertRaisesRegex(ReplayError, "checkout commit"):
                    replay_report(
                        report_path=report_path,
                        cpython_root=root,
                        project_root=root,
                    )

    def test_cli_writes_and_checks_content_addressed_replay_receipt(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            report_path = root / "stored.json"
            result_path = root / "replay-result.json"
            report_path.write_text(self._report_text())
            with patch(
                "tools.cpython_specialize.templates.replay.replay_report",
                return_value="run-test",
            ):
                self.assertEqual(
                    replay_main(
                        [
                            "--report",
                            str(report_path),
                            "--cpython-root",
                            str(root),
                            "--project-root",
                            str(root),
                            "--result-out",
                            str(result_path),
                        ]
                    ),
                    0,
                )
                result = json.loads(result_path.read_text())
                expected_id = result.pop("result_id")
                result["result_id"] = ""
                self.assertEqual(expected_id, sha256_text(canonical_json(result)))
                self.assertEqual(result["status"], "verified")
                self.assertEqual(
                    replay_main(
                        [
                            "--report",
                            str(report_path),
                            "--cpython-root",
                            str(root),
                            "--project-root",
                            str(root),
                            "--result-out",
                            str(result_path),
                            "--check-result",
                        ]
                    ),
                    0,
                )


if __name__ == "__main__":
    unittest.main()
