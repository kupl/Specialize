from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from tools.cpython_specialize.templates.contract_identity import (
    contract_provenance_identity,
    semantic_contract_schema_id,
)
from tools.cpython_specialize.templates.generality import (
    build_generality_report,
    generality_report_errors,
    render_generality_markdown,
)
from tools.cpython_specialize.templates.generality_cli import main as cli_main


ROOT = Path(__file__).resolve().parents[3]
INVENTORY = ROOT / "tools/cpython_specialize/generated/CPython315TemplateInventory.json"


class ContractIdentityTests(unittest.TestCase):
    def test_semantic_id_ignores_provenance_id_and_parameter_value(self) -> None:
        base = {
            "contract_id": "one",
            "source_contract": "source:one",
            "semantic_boundary": "direct-uop",
            "provenance": "a.c:1",
            "exclusions": ["allocation-failure"],
            "preconditions": [
                {"subject": "result", "relation": "operation", "value": "add"}
            ],
            "postconditions": [],
        }
        changed = deepcopy(base)
        changed.update(contract_id="two", source_contract="source:two", provenance="b.c:9")
        changed["preconditions"][0]["value"] = "subtract"
        self.assertEqual(
            semantic_contract_schema_id(base), semantic_contract_schema_id(changed)
        )
        self.assertNotEqual(
            contract_provenance_identity(base), contract_provenance_identity(changed)
        )


class GeneralityReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.inventory = json.loads(INVENTORY.read_text())

    def test_current_baseline_is_recomputed(self) -> None:
        report = build_generality_report(
            inventory=self.inventory,
            inventory_path=INVENTORY,
            project_root=ROOT,
        )
        metrics = report["metrics"]
        self.assertEqual(metrics["specialization_rule_count"], 91)
        self.assertEqual(metrics["unique_template_count"], 38)
        self.assertEqual(metrics["singleton_template_count"], 11)
        self.assertEqual(metrics["one_or_two_member_template_count"], 24)
        self.assertEqual(metrics["contract_selection_count"], 260)
        self.assertEqual(metrics["unique_contract_id_count"], 243)
        self.assertEqual(metrics["exact_bundle_count"], 86)
        self.assertEqual(metrics["singleton_exact_bundle_count"], 83)
        self.assertEqual(metrics["normalized_bundle_count"], 51)
        self.assertEqual(metrics["singleton_normalized_bundle_count"], 30)
        self.assertIn("Template details", render_generality_markdown(report))

    def test_validator_recomputes_instead_of_trusting_metrics(self) -> None:
        report = build_generality_report(
            inventory=self.inventory,
            inventory_path=INVENTORY,
            project_root=ROOT,
        )
        report["metrics"]["unique_template_count"] = 1
        self.assertTrue(
            generality_report_errors(
                report,
                inventory=self.inventory,
                inventory_path=INVENTORY,
                project_root=ROOT,
            )
        )

    def test_previous_comparison_flags_schema_per_rule_growth(self) -> None:
        current = build_generality_report(
            inventory=self.inventory,
            inventory_path=INVENTORY,
            project_root=ROOT,
        )
        previous = deepcopy(current)
        previous["rule_semantic_ids"] = previous["rule_semantic_ids"][:-1]
        previous["normalized_bundle_ids"] = previous["normalized_bundle_ids"][:-1]
        previous["metrics"]["specialization_rule_count"] -= 1
        previous["metrics"]["normalized_bundle_count"] -= 1
        compared = build_generality_report(
            inventory=self.inventory,
            inventory_path=INVENTORY,
            project_root=ROOT,
            previous=previous,
        )
        self.assertEqual(
            compared["comparison"]["memorization_risk"], "new-schema-per-new-rule"
        )

    def test_cli_generate_and_check(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            json_out = Path(directory) / "generality.json"
            markdown_out = Path(directory) / "generality.md"
            args = [
                "--inventory", str(INVENTORY),
                "--json-out", str(json_out),
                "--markdown-out", str(markdown_out),
                "--project-root", str(ROOT),
            ]
            self.assertEqual(cli_main(args), 0)
            self.assertEqual(cli_main([*args, "--check"]), 0)


if __name__ == "__main__":
    unittest.main()
