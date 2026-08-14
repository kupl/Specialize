from __future__ import annotations

import unittest
from pathlib import Path

from tools.cpython_specialize.templates.goal_generality import (
    build_goal_generality_report,
)


def _goal(schema: str, claim: str, theorem: str) -> dict[str, object]:
    return {
        "schema_version": 1,
        "status": "ready",
        "proof_schema_id": schema,
        "claim_kind": claim,
        "capabilities": [
            {"kind": "specialized-transition"},
            {"kind": "generic-transition"},
        ],
        "obligations": [{"kind": "conditional-dispatch-refinement"}],
        "semantic_contract_schema_ids": ["contract-schema:shape"],
        "composition_theorem": theorem,
        "semantic_sha256": "0" * 64,
        "diagnostics": [],
    }


class GoalGeneralityReportTests(unittest.TestCase):
    def test_report_counts_goal_schemas_and_audits_selector_core(self) -> None:
        root = Path(__file__).resolve().parents[3]
        inventory = {
            "report_id": "inventory",
            "plans": [
                {
                    "opcode": "ALPHA",
                    "extraction_adapter_id": "adapter.alpha",
                    "goal_directed_proof": _goal(
                        "proof-schema.conditional-dispatch.v1",
                        "refinement",
                        "CPythonSpecialization.conditional_contextual_refinement",
                    ),
                },
                {
                    "opcode": "BETA",
                    "extraction_adapter_id": "adapter.beta",
                    "goal_directed_proof": _goal(
                        "proof-schema.observation-refutation.v1",
                        "refinement-refutation",
                        "GoalDirectedRefutation.observation_difference",
                    ),
                },
            ],
        }
        before = {
            "report_id": "before",
            "metrics": {
                "unique_template_count": 38,
                "singleton_template_count": 11,
                "normalized_bundle_count": 51,
                "manual_semantic_loc": 756,
            },
        }

        report = build_goal_generality_report(
            inventory, before, project_root=root
        )

        self.assertEqual(report["before_after"]["after"]["proof_schema_count"], 2)
        self.assertEqual(
            report["before_after"]["after"]["singleton_schema_count"], 2
        )
        self.assertEqual(
            report["name_bypass_audit"]["production_order"]["status"],
            "passed",
        )
        self.assertTrue(all(
            item["status"] == "passed"
            for item in report["name_bypass_audit"]["selector_core"]
        ))
        repository = report["name_bypass_audit"]["production_repository"]
        self.assertEqual(repository["status"], "passed")
        self.assertEqual(
            repository["goal_constructor_users"],
            ["tools/cpython_specialize/templates/proof_synthesis.py"],
        )


if __name__ == "__main__":
    unittest.main()
