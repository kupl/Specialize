from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import subprocess

from tools.cpython_specialize.guard_analysis import (
    _adapter_kind,
    _compile_adapter,
    build_guard_analysis_report,
    validate_guard_analysis_report,
)
from tools.cpython_specialize.guard_analysis_cli import main as guard_cli_main
from tools.cpython_specialize.templates.manifest import canonical_json, sha256_text


class GuardAnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.project_root = Path(__file__).resolve().parents[3]
        cls.inventory = (
            cls.project_root
            / "tools/cpython_specialize/generated/CPython315TemplateInventory.json"
        )
        if not cls.inventory.is_file():
            raise unittest.SkipTest("pinned template inventory is unavailable")

    def _report(self) -> dict[str, object]:
        return build_guard_analysis_report(
            self.inventory,
            project_root=self.project_root,
            kernel_check=False,
        )

    def test_all_typed_guard_conjuncts_are_in_the_mutation_denominator(self) -> None:
        report = self._report()
        self.assertEqual(report["rules_total"], 91)
        self.assertEqual(report["rules_with_guard_nsir"], 89)
        self.assertEqual(report["rules_without_guard_nsir"], 2)
        self.assertEqual(report["guard_conjunct_count"], 244)
        self.assertEqual(report["mutation_count"], 244)
        self.assertEqual(report["mutation_coverage"], 1.0)
        self.assertEqual(
            report["original_guard_status"],
            {
                "guard-sufficient": 87,
                "guard-unavailable": 2,
                "insufficient-guard": 2,
            },
        )

    def test_family_grammar_covers_required_mutation_kinds(self) -> None:
        report = self._report()
        kinds = {mutation["mutation_kind"] for mutation in report["mutations"]}
        self.assertTrue(
            {
                "exact-type-to-subclass",
                "version-equality-deletion",
                "descriptor-predicate-deletion",
                "layout-predicate-deletion",
                "conjunct-deletion",
            }.issubset(kinds)
        )
        for mutation in report["mutations"]:
            self.assertTrue(mutation["conjunct"]["provenance"])
            self.assertEqual(len(mutation["source_rule_sha256"]), 64)
            self.assertEqual(len(mutation["positive_obligation_sha256"]), 64)
            self.assertEqual(len(mutation["negative_obligation_sha256"]), 64)

    def test_missing_kernel_attempt_never_becomes_a_guard_conclusion(self) -> None:
        report = self._report()
        selected = [
            mutation
            for mutation in report["mutations"]
            if _adapter_kind(
                next(
                    plan
                    for plan in json.loads(self.inventory.read_text())["plans"]
                    if plan["opcode"] == mutation["opcode"]
                ),
                mutation["conjunct"],
                mutation["mutation_kind"],
            )
            is not None
        ]
        self.assertEqual(len(selected), 4)
        self.assertTrue(
            all(mutation["status"] == "open-obligation" for mutation in selected)
        )
        self.assertTrue(all(mutation["evidence"] is None for mutation in selected))

    def test_three_structural_families_have_kernel_compilable_adapters(self) -> None:
        report = self._report()
        selected = [
            mutation
            for mutation in report["mutations"]
            if mutation["opcode"]
            in {
                "BINARY_OP_ADD_INT",
                "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK",
                "CALL_PY_EXACT_ARGS",
            }
            and (
                mutation["conjunct"]["uop"]
                in {
                    "_GUARD_TOS_INT",
                    "_GUARD_NOS_INT",
                    "_GUARD_TYPE_VERSION",
                    "_CHECK_RECURSION_REMAINING",
                }
            )
        ]
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        compiled_kinds: set[str] = set()
        with tempfile.TemporaryDirectory(prefix="guard-adapter-test-") as tmp:
            root = Path(tmp)
            for mutation in selected:
                kind = _adapter_kind(
                    plans[mutation["opcode"]],
                    mutation["conjunct"],
                    mutation["mutation_kind"],
                )
                if kind is None:
                    continue
                compiled = _compile_adapter(
                    project_root=self.project_root,
                    artifact_root=root,
                    mutation_id=mutation["mutation_id"],
                    adapter_kind=kind,
                )
                self.assertEqual(compiled["kernel_status"], "passed")
                compiled_kinds.add(kind)
        self.assertEqual(
            compiled_kinds,
            {
                "add-int-left-subclass-refutation",
                "add-int-right-subclass-refutation",
                "load-attr-metaclass-version-refutation",
                "call-py-recursion-safe-relaxation",
            },
        )

    def test_validator_rejects_a_conclusion_without_kernel_evidence(self) -> None:
        report = self._report()
        mutated = deepcopy(report)
        mutated["mutations"][0]["status"] = "guard-necessary"
        mutated["mutation_status"] = {
            "guard-necessary": 1,
            "open-obligation": len(mutated["mutations"]) - 1,
        }
        # Rebinding the outer report identity must not hide the missing proof.
        from tools.cpython_specialize.guard_analysis import _identity

        mutated["report_id"] = _identity(mutated, "report_id")
        errors = validate_guard_analysis_report(
            mutated, project_root=self.project_root
        )
        self.assertTrue(
            any("without kernel evidence" in error for error in errors), errors
        )

    def test_kernel_timeout_is_not_a_negative_witness(self) -> None:
        with tempfile.TemporaryDirectory(prefix="guard-timeout-test-") as tmp:
            with patch(
                "tools.cpython_specialize.guard_analysis.subprocess.run",
                side_effect=subprocess.TimeoutExpired(["coqc"], 60),
            ):
                compiled = _compile_adapter(
                    project_root=self.project_root,
                    artifact_root=Path(tmp),
                    mutation_id="0" * 64,
                    adapter_kind="add-int-left-subclass-refutation",
                )
        self.assertEqual(compiled["kernel_status"], "timeout")

    def test_replay_cli_writes_and_checks_content_addressed_receipt(self) -> None:
        with tempfile.TemporaryDirectory(prefix="guard-replay-receipt-") as tmp:
            root = Path(tmp)
            report_path = root / "guard.json"
            result_path = root / "replay.json"
            report_path.write_text(
                json.dumps(
                    {
                        "report_id": "guard-report",
                        "source_commit": "c" * 40,
                        "proof_implementation_sha256": "f" * 64,
                    },
                    sort_keys=True,
                )
            )
            with patch(
                "tools.cpython_specialize.guard_analysis_cli."
                "replay_guard_analysis_report",
                return_value="guard-report",
            ):
                self.assertEqual(
                    guard_cli_main(
                        [
                            "replay",
                            "--report",
                            str(report_path),
                            "--project-root",
                            str(root),
                            "--result-out",
                            str(result_path),
                        ]
                    ),
                    0,
                )
                result = json.loads(result_path.read_text())
                result_id = result.pop("result_id")
                result["result_id"] = ""
                self.assertEqual(result_id, sha256_text(canonical_json(result)))
                self.assertEqual(
                    guard_cli_main(
                        [
                            "replay",
                            "--report",
                            str(report_path),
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
