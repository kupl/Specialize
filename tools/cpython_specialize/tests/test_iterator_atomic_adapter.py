from __future__ import annotations

import os
from dataclasses import replace
from pathlib import Path
import subprocess
import tempfile
import unittest

from tools.cpython_specialize.extractor import analyze_cpython, extract_from_session
from tools.cpython_specialize.for_iter_construction import (
    build_for_iter_construction_report,
)
from tools.cpython_specialize.get_iter_construction import (
    build_get_iter_construction_report,
)
from tools.cpython_specialize.templates import (
    MatchStatus,
    build_proof_plan,
    for_iter_construction_evidence,
    get_iter_construction_evidence,
    instantiate_rocq,
)
from tools.cpython_specialize.templates.schema import (
    StructuralAutomaticAdapterSpec,
)
from tools.cpython_specialize.templates.normalize import normalize_rule
from tools.cpython_specialize.templates.proof_effect_lowering import (
    lower_proof_effect_ir,
)
from tools.cpython_specialize.templates.proof_bridges import (
    CAPABILITY_CONJUNCTION_BRIDGE,
    synthesize_capability_bridge_plan,
)
from tools.cpython_specialize.templates.structural_adapter_synthesis import (
    synthesize_structural_adapter,
)


class IteratorAtomicAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        default = Path(__file__).resolve().parents[4] / "cpython-3.15.0b4"
        cls.cpython_root = Path(os.environ.get("CPYTHON_ROOT", default))
        if not cls.cpython_root.is_dir():
            raise unittest.SkipTest(
                f"CPython checkout not found: {cls.cpython_root}"
            )
        cls.session = analyze_cpython(cls.cpython_root)
        cls.get_iter_report = build_get_iter_construction_report(
            cls.cpython_root
        )
        cls.for_iter_report = build_for_iter_construction_report(
            cls.cpython_root
        )

    def test_all_iterator_profiles_skip_leaf_selection(self) -> None:
        cases = (
            *(
                (name, self.get_iter_report, get_iter_construction_evidence)
                for name in ("GET_ITER_SELF", "GET_ITER_VIRTUAL")
            ),
            *(
                (name, self.for_iter_report, for_iter_construction_evidence)
                for name in (
                    "FOR_ITER_LIST",
                    "FOR_ITER_TUPLE",
                    "FOR_ITER_RANGE",
                    "FOR_ITER_GEN",
                    "FOR_ITER_VIRTUAL",
                )
            ),
        )
        for name, report, evidence_builder in cases:
            with self.subTest(name=name):
                rule = extract_from_session(self.session, name)
                evidence = evidence_builder(rule, report)
                plan = build_proof_plan(
                    rule, construction_evidence=evidence
                )
                self.assertEqual(
                    plan.match_status, MatchStatus.UNIQUE, msg=plan.diagnostics
                )
                self.assertEqual(
                    plan.extraction_adapter_id, "effect-ir.semantic-atoms.v1"
                )
                self.assertIsInstance(
                    plan.automatic_adapter, StructuralAutomaticAdapterSpec
                )
                assert plan.automatic_adapter is not None
                self.assertEqual(plan.automatic_adapter.profile_kind, "stateful")
                self.assertTrue(
                    plan.automatic_adapter.semantic_binding_ir.semantic_sha256
                )
                self.assertIsNotNone(plan.goal_directed_proof)
                assert plan.goal_directed_proof is not None
                bridge_plan = synthesize_capability_bridge_plan(
                    plan.goal_directed_proof
                )
                fast_bridge = next(
                    bridge
                    for bridge in bridge_plan.bridges
                    if bridge.target_obligation == "fast-generic-agreement"
                )
                self.assertEqual(
                    fast_bridge.bridge_schema_id,
                    CAPABILITY_CONJUNCTION_BRIDGE,
                )
                self.assertIn(
                    "selector-order-agreement", fast_bridge.component_kinds
                )
                self.assertNotIn(name, repr(bridge_plan.to_dict()))

    def test_source_effect_atom_set_is_content_bound(self) -> None:
        rule = extract_from_session(self.session, "GET_ITER_SELF")
        evidence = get_iter_construction_evidence(
            rule, self.get_iter_report
        )
        normalized = normalize_rule(
            rule, construction_evidence=evidence
        )
        self.assertTrue(normalized.construction_source_semantic_atoms)
        drifted = replace(
            normalized,
            construction_source_semantic_atoms=(
                *normalized.construction_source_semantic_atoms,
                "invented-source-effect-atom",
            ),
        )
        result = synthesize_structural_adapter(
            drifted, lower_proof_effect_ir(drifted)
        )
        self.assertEqual(result.status, "rejected")
        self.assertIn(
            "source-effect semantic atom binding identity drift",
            result.diagnostics,
        )

    def test_iterator_bridge_certificate_kernel_checks(self) -> None:
        rule = extract_from_session(self.session, "FOR_ITER_LIST")
        evidence = for_iter_construction_evidence(
            rule, self.for_iter_report
        )
        generated = instantiate_rocq(
            rule, construction_evidence=evidence
        )
        self.assertIn(
            "CPythonEffectBridges.assemble_selected_stage_obligations",
            generated,
        )
        self.assertIn(
            "CPythonEffectBridges.SelectorOrderAgreement", generated
        )
        self.assertNotIn(
            "CPythonEffectBridges.assemble_stage_obligations", generated
        )
        self.assertIn("capability-bridge-plan-sha256", generated)

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam" / "bin" / "rocq"
        dependencies = (
            repository / "sequential/cpython_for_iter/ForIter.vo",
            repository
            / "sequential/cpython_for_iter/generated/ForIterConstructionExtracted.vo",
            repository / "sequential/cpython_common/Specialization.vo",
        )
        if not rocq.is_file() or not all(path.is_file() for path in dependencies):
            self.skipTest("local iterator Rocq dependencies are not built")
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "CapabilityBridgedForIter.v"
            source.write_text(generated)
            subprocess.run(
                [
                    str(rocq),
                    "compile",
                    "-Q", "CRIS/itreeS", "ITreeS",
                    "-Q", "CRIS/theories", "CRIS",
                    "-Q", "CRIS/library", "CRIS",
                    "-Q", "CRIS/extract", "CRIS",
                    "-Q", "sequential/cpython_for_iter", "CRIS.cpython_for_iter",
                    "-Q", "sequential/cpython_common", "CRIS.cpython_common",
                    str(source),
                ],
                cwd=repository,
                check=True,
                capture_output=True,
                text=True,
                timeout=60,
            )


if __name__ == "__main__":
    unittest.main()
