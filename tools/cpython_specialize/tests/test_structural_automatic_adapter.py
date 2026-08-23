from __future__ import annotations

import os
import inspect
import subprocess
import tempfile
import unittest
from dataclasses import fields, replace
from pathlib import Path

from tools.cpython_specialize.call_construction import (
    build_call_construction_report,
)
from tools.cpython_specialize.extractor import analyze_cpython, extract_from_session
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.legacy_rocq_codegen import CodegenError
from tools.cpython_specialize.load_global_construction import (
    build_load_global_construction_report,
)
from tools.cpython_specialize.subscript_getitem_construction import (
    build_subscript_getitem_construction_report,
)
from tools.cpython_specialize.templates import (
    DEFAULT_ATOMIC_CONTRACT_CATALOG,
    DEFAULT_STRUCTURAL_RENDERER_CAPABILITIES,
    MatchStatus,
    build_proof_plan,
    call_frame_construction_evidence,
    generic_operation_evidence,
    getitem_construction_evidence,
    instantiate_rocq,
    load_global_construction_evidence,
    match_rule,
)
from tools.cpython_specialize.templates.contract_lint import (
    lint_selected_contracts,
)
from tools.cpython_specialize.templates.normalize import (
    NormalizedActionPrecondition,
    normalize_rule,
)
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


class StructuralAutomaticAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        repository = Path(__file__).resolve().parents[3]
        default = repository.parent / "cpython-3.15.0b4"
        cls.repository = repository
        cls.cpython_root = Path(os.environ.get("CPYTHON_ROOT", default))
        if not cls.cpython_root.is_dir():
            raise unittest.SkipTest(
                f"CPython checkout not found: {cls.cpython_root}"
            )
        cls.session = analyze_cpython(cls.cpython_root)
        cls.installations = build_installation_report(cls.cpython_root)

        cls.call_rule = extract_from_session(
            cls.session, "CALL_PY_EXACT_ARGS"
        )
        call_report = build_call_construction_report(cls.cpython_root)
        cls.call_evidence = call_frame_construction_evidence(
            cls.call_rule, call_report
        )

        cls.cache_rule = extract_from_session(
            cls.session, "LOAD_GLOBAL_MODULE"
        )
        cache_report = build_load_global_construction_report(cls.cpython_root)
        cls.cache_evidence = load_global_construction_evidence(
            cls.cache_rule, cache_report
        )

        cls.getitem_rule = extract_from_session(
            cls.session, "BINARY_OP_SUBSCR_GETITEM"
        )
        cls.getitem_generic = generic_operation_evidence(
            cls.getitem_rule, cls.installations
        )
        getitem_report = build_subscript_getitem_construction_report(
            cls.cpython_root, cls.getitem_rule.name
        )
        cls.getitem_evidence = getitem_construction_evidence(
            cls.getitem_rule, getitem_report
        )

    def _cases(self):
        return (
            ("call", self.call_rule, self.call_evidence),
            ("cache", self.cache_rule, self.cache_evidence),
        )

    def test_call_and_cache_skip_leaf_search(self) -> None:
        for kind, rule, evidence in self._cases():
            with self.subTest(kind=kind):
                self.assertEqual(
                    match_rule(
                        rule,
                        construction_evidence=evidence,
                        adapters=(),
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )
                plan = build_proof_plan(
                    rule, construction_evidence=evidence
                )
                self.assertEqual(
                    plan.match_status, MatchStatus.UNIQUE, msg=plan.diagnostics
                )
                self.assertEqual(
                    plan.extraction_adapter_id, "effect-ir.semantic-atoms.v1"
                )
                self.assertIsNotNone(plan.automatic_adapter)
                assert plan.automatic_adapter is not None
                self.assertEqual(plan.automatic_adapter.profile_kind, kind)
                self.assertEqual(
                    plan.automatic_adapter.blueprint_id,
                    plan.automatic_adapter.semantic_contract_id,
                )
                self.assertEqual(
                    lint_selected_contracts((plan,), catalog=()), ()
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
                if kind == "call":
                    self.assertIn(
                        "counter-transition-safety",
                        fast_bridge.component_kinds,
                    )
                    self.assertIn(
                        "frame-entry-safety", fast_bridge.component_kinds
                    )
                else:
                    self.assertIn(
                        "installer-establishes-cache-invariant",
                        fast_bridge.component_kinds,
                    )
                    self.assertIn(
                        "cache-stability-or-invalidation",
                        fast_bridge.component_kinds,
                    )
                bridge_payload = repr(bridge_plan.to_dict())
                self.assertNotIn(rule.name, bridge_payload)
                self.assertNotIn(rule.family, bridge_payload)
                if kind == "call":
                    counter_atoms = tuple(
                        atom
                        for atom in plan.automatic_adapter.semantic_binding_ir.extracted_atoms
                        if atom.kind.value == "counter"
                    )
                    self.assertEqual(
                        tuple(
                            (atom.semantic_id, dict(atom.parameters))
                            for atom in counter_atoms
                        ),
                        (
                            (
                                "postfix-decrement",
                                {
                                    "conditional": "false",
                                    "delta": "-1",
                                    "role": "auxiliary",
                                },
                            ),
                            (
                                "read",
                                {
                                    "conditional": "false",
                                    "delta": "0",
                                    "role": "guard",
                                },
                            ),
                        ),
                    )

                generated = instantiate_rocq(
                    rule,
                    installation_report=self.installations,
                    construction_evidence=evidence,
                )
                self.assertIn(
                    "automatic-adapter-schema: effect-ir.semantic-atoms.v1",
                    generated,
                )
                self.assertIn(
                    "Automatically synthesized stateful extraction adapter",
                    generated,
                )
                self.assertIn(
                    "CPythonEffectBridges.assemble_selected_stage_obligations",
                    generated,
                )
                self.assertNotIn(
                    "CPythonEffectBridges.assemble_stage_obligations",
                    generated,
                )
                if kind == "call":
                    self.assertIn(
                        "CPythonEffectBridges.CounterTransitionSafety",
                        generated,
                    )
                    self.assertIn(
                        "CPythonEffectBridges.FrameEntrySafety", generated
                    )
                else:
                    self.assertIn(
                        "CPythonEffectBridges."
                        "InstallerEstablishesCacheInvariant",
                        generated,
                    )
                    self.assertIn(
                        "CPythonEffectBridges.CacheStabilityOrInvalidation",
                        generated,
                    )

    def test_generated_call_and_cache_adapters_kernel_check(self) -> None:
        rocq = self.repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            for kind, rule, evidence in self._cases():
                generated = instantiate_rocq(
                    rule,
                    installation_report=self.installations,
                    construction_evidence=evidence,
                )
                source = Path(directory) / f"Automatic{kind.title()}Adapter.v"
                source.write_text(generated)
                result = subprocess.run(
                    [
                        str(rocq),
                        "compile",
                        "-Q",
                        "CRIS/itreeS",
                        "ITreeS",
                        "-Q",
                        "CRIS/theories",
                        "CRIS",
                        "-Q",
                        "CRIS/library",
                        "CRIS",
                        "-Q",
                        "CRIS/extract",
                        "CRIS",
                        "-Q",
                        "sequential",
                        "CRIS",
                        str(source),
                    ],
                    cwd=self.repository,
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                self.assertEqual(
                    result.returncode,
                    0,
                    msg=(
                        f"{kind} automatic adapter kernel failure:\n"
                        f"{result.stdout}\n{result.stderr}"
                    ),
                )

    def test_load_global_uses_guard_directed_source_generic(self) -> None:
        plan = build_proof_plan(
            self.cache_rule,
            construction_evidence=self.cache_evidence,
            source_root=self.cpython_root,
            installation_report=self.installations,
        )
        self.assertEqual(plan.match_status, MatchStatus.UNIQUE)
        self.assertIsNotNone(plan.generic_path_ir)
        assert plan.generic_path_ir is not None
        self.assertEqual(
            plan.generic_path_ir.extraction_kind,
            "guard-directed-source-effect-slice",
        )
        self.assertEqual(
            plan.generic_path_ir.semantic_operation,
            "ordered-global-lookup",
        )
        generated = instantiate_rocq(
            self.cache_rule,
            installation_report=self.installations,
            construction_evidence=self.cache_evidence,
            generic_path_ir=plan.generic_path_ir,
        )
        self.assertIn("generic_path_binding_sha256", generated)
        self.assertNotIn("source_generic_step_sound", generated)
        self.assertNotIn("Axiom source_installation_sound", generated)

        rocq = self.repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "GuardDirectedLoadGlobal.v"
            source.write_text(generated)
            result = subprocess.run(
                [
                    str(rocq),
                    "compile",
                    "-Q", "CRIS/itreeS", "ITreeS",
                    "-Q", "CRIS/theories", "CRIS",
                    "-Q", "CRIS/library", "CRIS",
                    "-Q", "CRIS/extract", "CRIS",
                    "-Q", "sequential", "CRIS",
                    str(source),
                ],
                cwd=self.repository,
                check=False,
                capture_output=True,
                text=True,
                timeout=120,
            )
            self.assertEqual(
                result.returncode,
                0,
                msg=f"LOAD_GLOBAL source-path kernel failure:\n{result.stdout}\n{result.stderr}",
            )

    def test_getitem_cache_skips_leaf_search(self) -> None:
        plan = build_proof_plan(
            self.getitem_rule,
            generic_evidence=self.getitem_generic,
            construction_evidence=self.getitem_evidence,
        )
        self.assertEqual(plan.match_status, MatchStatus.UNIQUE)
        self.assertEqual(
            plan.extraction_adapter_id, "effect-ir.semantic-atoms.v1"
        )
        self.assertIsNotNone(plan.automatic_adapter)
        assert plan.automatic_adapter is not None
        self.assertEqual(plan.automatic_adapter.profile_kind, "cache")
        counter_atoms = tuple(
            atom
            for atom in plan.automatic_adapter.semantic_binding_ir.extracted_atoms
            if atom.kind.value == "counter"
        )
        self.assertEqual(
            tuple(
                (atom.semantic_id, dict(atom.parameters))
                for atom in counter_atoms
            ),
            (
                (
                    "postfix-decrement",
                    {
                        "conditional": "false",
                        "delta": "-1",
                        "role": "auxiliary",
                    },
                ),
            ),
        )

        generated = instantiate_rocq(
            self.getitem_rule,
            generic_evidence=self.getitem_generic,
            installation_report=self.installations,
            construction_evidence=self.getitem_evidence,
        )
        self.assertIn(
            "automatic-adapter-schema: effect-ir.semantic-atoms.v1",
            generated,
        )

    def test_unknown_protocol_atom_fails_before_renderer_fallback(self) -> None:
        drifted = replace(
            self.call_evidence,
            execution_protocol="mutated-frame-entry-protocol",
        )
        plan = build_proof_plan(
            self.call_rule, construction_evidence=drifted
        )
        self.assertEqual(plan.match_status, MatchStatus.UNSUPPORTED)
        self.assertTrue(
            any(
                "execution/mutated-frame-entry-protocol" in item
                for item in plan.diagnostics
            )
        )
        with self.assertRaisesRegex(
            CodegenError, "automatic stateful adapter rejected"
        ):
            instantiate_rocq(
                self.call_rule,
                construction_evidence=drifted,
            )

    def test_blueprint_has_no_leaf_profile_input(self) -> None:
        normalized = normalize_rule(
            self.call_rule,
            construction_evidence=self.call_evidence,
        )
        self.assertNotIn(
            "contracts", inspect.signature(synthesize_structural_adapter).parameters
        )
        result = synthesize_structural_adapter(
            normalized,
            lower_proof_effect_ir(normalized),
        )
        self.assertEqual(result.status, "ready", msg=result.diagnostics)
        self.assertIsNotNone(result.blueprint)
        assert result.blueprint is not None
        self.assertNotIn(
            "variant", result.blueprint.semantic_payload()
        )
        self.assertTrue(result.blueprint.semantic_binding_sha256)

    def test_synthesis_has_no_exact_profile_lookup_key(self) -> None:
        source = inspect.getsource(synthesize_structural_adapter)
        self.assertNotIn("construction_variant_id", source)
        self.assertNotIn("relational_contracts", source)
        self.assertNotIn("construction_key", source)

    def test_renderer_capability_cannot_encode_six_field_profile(self) -> None:
        legacy_protocol_fields = {
            "installation_invariant",
            "producer_consumer_protocol",
            "stability_protocol",
            "execution_protocol",
            "source_variant_id",
        }
        capability_fields = {
            field.name
            for field in fields(DEFAULT_STRUCTURAL_RENDERER_CAPABILITIES[0])
        }
        self.assertTrue(legacy_protocol_fields.isdisjoint(capability_fields))
        self.assertTrue(
            all(
                capability.construction_operations
                and capability.macro_effects
                and capability.semantic_scope_id.startswith(
                    "semantic-capability."
                )
                for capability in DEFAULT_STRUCTURAL_RENDERER_CAPABILITIES
            )
        )

    def test_unlisted_variant_uses_source_assembled_contract_bundle(self) -> None:
        unlisted = replace(
            self.call_evidence,
            variant_id="unlisted-known-atom-combination",
        )
        plan = build_proof_plan(
            self.call_rule,
            construction_evidence=unlisted,
        )
        self.assertEqual(
            plan.match_status, MatchStatus.UNIQUE, msg=plan.diagnostics
        )
        self.assertTrue(
            any(
                contract.semantic_boundary
                == "source-assembled-specialized-transition"
                for contract in plan.contracts
            )
        )
        generated = instantiate_rocq(
            self.call_rule,
            construction_evidence=unlisted,
        )
        self.assertIn(
            "Automatically synthesized stateful extraction adapter",
            generated,
        )

    def test_unknown_action_atom_fails_inside_relational_scope(self) -> None:
        normalized = normalize_rule(
            self.call_rule,
            construction_evidence=self.call_evidence,
        )
        drifted = replace(
            normalized,
            action=replace(
                normalized.action,
                semantic_features=(
                    *normalized.action.semantic_features,
                    "unreviewed-frame-transition",
                ),
            ),
        )
        result = synthesize_structural_adapter(
            drifted, lower_proof_effect_ir(drifted)
        )
        self.assertEqual(result.status, "rejected")
        self.assertTrue(
            any(
                "unreviewed-frame-transition" in item
                and "relational scope" in item
                for item in result.diagnostics
            ),
            msg=result.diagnostics,
        )

    def test_unknown_action_precondition_fails_inside_relational_scope(
        self,
    ) -> None:
        normalized = normalize_rule(
            self.call_rule,
            construction_evidence=self.call_evidence,
        )
        drifted = replace(
            normalized,
            action=replace(
                normalized.action,
                preconditions=(
                    *normalized.action.preconditions,
                    NormalizedActionPrecondition(
                        predicate=None,
                        semantic_kind="unresolved",
                        stack_offsets=(),
                        physical_offsets=(),
                        condition="UNREVIEWED_ASSERTION ( value )",
                    ),
                ),
            ),
        )
        result = synthesize_structural_adapter(
            drifted, lower_proof_effect_ir(drifted)
        )
        self.assertEqual(result.status, "rejected")
        self.assertTrue(
            any(
                "action-precondition/unresolved" in item
                and "relational scope" in item
                for item in result.diagnostics
            ),
            msg=result.diagnostics,
        )

    def test_common_catalog_identity_drift_is_rejected(self) -> None:
        broken = replace(
            DEFAULT_ATOMIC_CONTRACT_CATALOG,
            semantic_sha256="0" * 64,
        )
        plan = build_proof_plan(
            self.call_rule,
            construction_evidence=self.call_evidence,
            atomic_contract_catalog=broken,
        )
        self.assertEqual(plan.match_status, MatchStatus.UNSUPPORTED)
        self.assertTrue(
            any("identity drift" in item for item in plan.diagnostics)
        )


if __name__ == "__main__":
    unittest.main()
