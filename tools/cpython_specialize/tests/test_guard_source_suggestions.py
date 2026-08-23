from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import unittest

from tools.cpython_specialize.guard_source_suggestions import (
    GuardSourceSuggestionError,
    validate_guard_source_suggestion_index,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]
BASELINE_ROOT = PROJECT_ROOT.parent / "cpython-callkw-315b4"
BUNDLE_ROOT = (
    PROJECT_ROOT
    / "tools/cpython_specialize/generated/evaluation/"
    "current_guard_source_suggestions"
)


@unittest.skipUnless(BASELINE_ROOT.is_dir(), "CPython 3.15 baseline checkout unavailable")
class GuardSourceSuggestionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.index = json.loads((BUNDLE_ROOT / "index.json").read_text())
        cls.artifacts = {
            str(entry[key]): (BUNDLE_ROOT / str(entry[key])).read_text()
            for category in ("counterexample_repairs", "safe_relaxations")
            for entry in cls.index[category]
            for key in ("manifest", "patch")
        }

    def test_bundle_covers_all_current_recommendations(self) -> None:
        validate_guard_source_suggestion_index(
            self.index, artifacts=self.artifacts
        )
        self.assertEqual(
            self.index["counts"],
            {
                "counterexample_repairs": 2,
                "safe_relaxations": 21,
                "total": 23,
            },
        )
        self.assertEqual(len(self.artifacts), 46)
        self.assertFalse(self.index["safety"]["automatic_application"])
        self.assertTrue(self.index["safety"]["runtime_evaluation_required"])
        self.assertFalse(self.index["safety"]["upstream_ready"])
        for repair in self.index["counterexample_repairs"]:
            manifest = json.loads(self.artifacts[repair["manifest"]])
            self.assertFalse(
                manifest["source_synthesis"]["opcode_lookup_table_used"]
            )
            self.assertEqual(
                manifest["source_synthesis"]["strategy"],
                "extracted-runtime-inert-recording-prefix",
            )

    def test_repair_diffs_identify_exact_c_locations(self) -> None:
        repairs = self.index["counterexample_repairs"]
        by_opcode = {entry["opcode"]: entry for entry in repairs}
        call_ex = self.artifacts[by_opcode["CALL_EX_PY"]["patch"]]
        call_kw = self.artifacts[by_opcode["CALL_KW_BOUND_METHOD"]["patch"]]
        self.assertIn(
            "+            _CHECK_RECURSION_REMAINING +\n             _CHECK_PEP_523 +",
            call_ex,
        )
        self.assertIn(
            "+            _CHECK_RECURSION_REMAINING +\n             _CHECK_PEP_523 +",
            call_kw,
        )

    def test_index_and_artifact_tampering_fail_closed(self) -> None:
        changed_index = deepcopy(self.index)
        changed_index["counts"]["total"] = 0
        with self.assertRaisesRegex(
            GuardSourceSuggestionError, "identity mismatch"
        ):
            validate_guard_source_suggestion_index(changed_index)

        changed_artifacts = dict(self.artifacts)
        patch_name = self.index["counterexample_repairs"][0]["patch"]
        changed_artifacts[patch_name] += "\n"
        with self.assertRaisesRegex(
            GuardSourceSuggestionError, "patch hash mismatch"
        ):
            validate_guard_source_suggestion_index(
                self.index, artifacts=changed_artifacts
            )


if __name__ == "__main__":
    unittest.main()
