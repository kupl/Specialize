from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from unittest.mock import patch

from ci.cpython_guard_replay import (
    _runtime_payload,
    portable_guard_report_errors,
)
from tools.cpython_specialize.templates.manifest import canonical_json


class PortableGuardReplayTests(unittest.TestCase):
    def _read(self, payload: dict[str, object]) -> dict[str, object]:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "runtime.json"
            path.write_text(json.dumps(payload))
            return _runtime_payload(path)

    def test_projection_artifact_normalizes_only_interpreter_path(self) -> None:
        common: dict[str, object] = {
            "interpreter": "/build/python",
            "interpreter_version": "Python 3.15.0b4",
            "observation": {"diverges": True, "result": "witness"},
        }
        left = self._read(common)
        common["interpreter"] = "/different/python"
        right = self._read(common)
        self.assertEqual(canonical_json(left), canonical_json(right))

        common["observation"] = {"diverges": False, "result": "witness"}
        changed = self._read(common)
        self.assertNotEqual(canonical_json(left), canonical_json(changed))

    def test_reproducer_artifact_normalizes_build_local_identity(self) -> None:
        def payload(path: str, revision: str, version: str) -> dict[str, object]:
            return {
                "interpreter": path,
                "payload": {
                    "results": [
                        {
                            "case": "call-ex-py",
                            "reproduced": True,
                            "interpreter": {
                                "executable": path,
                                "git": ["CPython", "tags/v3.15.0b4", revision],
                                "implementation": "cpython",
                                "version": version,
                                "version_info": [3, 15, 0, "beta", 4],
                            },
                        }
                    ]
                },
            }

        left = self._read(payload("/first/python", "0a6fa62", "first build"))
        right = self._read(
            payload("/second/python", "0a6fa6274a6", "second build")
        )
        self.assertEqual(canonical_json(left), canonical_json(right))

    def test_only_build_local_original_vo_errors_are_portable(self) -> None:
        diagnostics = [
            "CALL_LEN original guard artifact is missing",
            "FOR_ITER_GEN original guard artifact hash mismatch",
            "guard analysis implementation drift",
            "CALL_LEN original guard lacks theorem",
        ]
        with patch(
            "ci.cpython_guard_replay.validate_guard_analysis_report",
            return_value=diagnostics,
        ):
            self.assertEqual(
                portable_guard_report_errors({}, project_root=Path(".")),
                diagnostics[2:],
            )


if __name__ == "__main__":
    unittest.main()
