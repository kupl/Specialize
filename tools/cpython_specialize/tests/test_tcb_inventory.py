from __future__ import annotations

import tempfile
from dataclasses import replace
from pathlib import Path
import unittest

from tools.cpython_specialize.templates.manifest import (
    OBSERVATION_BOUNDARY_ID,
    PROOF_PROFILE_ID,
    RunManifest,
    canonical_json,
    sha256_text,
)
from tools.cpython_specialize.templates.tcb import (
    TCBInventory,
    build_tcb_inventory,
    validate_tcb_inventory,
)


class TCBInventoryTests(unittest.TestCase):
    def _manifest(self) -> RunManifest:
        manifest = RunManifest(
            schema_version=2,
            run_id="",
            selection_mode="all-discovered",
            kernel_check_requested=True,
            command_profile=("python", "--all-discovered", "--kernel-check"),
            source_version="3.test",
            source_commit="a" * 40,
            source_tracked_dirty=False,
            source_analyzer_sha256="b" * 64,
            project_revision="c" * 40,
            project_tracked_dirty=False,
            proof_implementation_sha256="d" * 64,
            template_registry_sha256="e" * 64,
            contract_registry_sha256="f" * 64,
            semantic_backend_sha256="0" * 64,
            selected_contracts_sha256=sha256_text(canonical_json([])),
            proof_profile_id=PROOF_PROFILE_ID,
            proof_profile_sha256="1" * 64,
            observation_boundary_id=OBSERVATION_BOUNDARY_ID,
            cris_revision="2" * 40,
            cris_tracked_dirty=False,
            rocq_version="The Rocq Prover, version test",
            python_version="3.test",
        )
        return replace(manifest, run_id=manifest.expected_run_id())

    def test_inventory_is_deterministic_and_binds_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            boundary = root / "sequential/cpython_common/Specialization.v"
            boundary.parent.mkdir(parents=True)
            boundary.write_text("Theorem observation_boundary : True. exact I. Qed.\n")
            (boundary.parent / "PureBinaryTemplate.v").write_text(
                "Theorem conditional_contextual_refinement : True. exact I. Qed.\n"
            )
            (boundary.parent / "TemplateCore.v").write_text(
                "Theorem conditional_contextual_refinement : True. exact I. Qed.\n"
            )
            compare = root / "sequential/cpython_compare_op/CompareOp.v"
            compare.parent.mkdir(parents=True)
            compare.write_text("Theorem dispatch_matches_generic : True. exact I. Qed.\n")
            cris = root / "CRIS/theories"
            cris.mkdir(parents=True)
            (cris / "Refinement.v").write_text("Theorem cris : True. exact I. Qed.\n")
            manifest = self._manifest()
            first = build_tcb_inventory(
                manifest=manifest, plans=(), project_root=root
            )
            second = build_tcb_inventory(
                manifest=manifest, plans=(), project_root=root
            )

        self.assertEqual(first, second)
        self.assertEqual(first.inventory_id, first.expected_inventory_id())
        self.assertEqual(first.run_id, manifest.run_id)
        self.assertEqual(validate_tcb_inventory(first, manifest), ())
        self.assertEqual(len(first.components), 13)
        self.assertIn(
            "template-soundness-theorems",
            {component.component_id for component in first.components},
        )
        self.assertEqual(first.selected_contract_count, 0)
        self.assertEqual(first.selected_trusted_contract_count, 0)
        self.assertEqual(first.selected_derived_contract_count, 0)
        self.assertEqual(first.selected_reviewed_helper_contract_count, 0)
        self.assertEqual(first.selected_reviewed_whole_transition_count, 0)
        self.assertEqual(first.selected_reviewed_frontier_count, 0)
        self.assertEqual(first.selected_reviewed_other_count, 0)

    def test_inventory_mutation_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            boundary = root / "sequential/cpython_common/Specialization.v"
            boundary.parent.mkdir(parents=True)
            boundary.write_text("boundary\n")
            (boundary.parent / "PureBinaryTemplate.v").write_text("soundness\n")
            (boundary.parent / "TemplateCore.v").write_text("core\n")
            compare = root / "sequential/cpython_compare_op/CompareOp.v"
            compare.parent.mkdir(parents=True)
            compare.write_text("soundness\n")
            cris = root / "CRIS"
            cris.mkdir()
            (cris / "Refinement.v").write_text("cris\n")
            manifest = self._manifest()
            inventory = build_tcb_inventory(
                manifest=manifest, plans=(), project_root=root
            )

        changed: TCBInventory = replace(inventory, run_id="wrong")
        errors = validate_tcb_inventory(changed, manifest)
        self.assertTrue(any("inventory id" in error for error in errors))
        self.assertTrue(any("run id" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
