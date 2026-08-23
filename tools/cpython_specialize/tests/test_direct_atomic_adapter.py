from __future__ import annotations

from dataclasses import replace
import inspect
import os
from pathlib import Path
import unittest

from tools.cpython_specialize.extractor import analyze_cpython, extract_from_session
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.templates import (
    DEFAULT_ATOMIC_CONTRACT_CATALOG,
    build_proof_plan,
    instantiate_rocq,
)
from tools.cpython_specialize.templates.direct_adapter_synthesis import (
    synthesize_direct_adapter,
)
from tools.cpython_specialize.templates.direct_adapter_semantics import (
    DEFAULT_DIRECT_RENDERER_CAPABILITIES,
)
from tools.cpython_specialize.templates.contract_lint import (
    lint_selected_contracts,
)
from tools.cpython_specialize.templates.evidence import (
    comparison_evidence,
    generic_operation_evidence,
    subscript_evidence,
    truthiness_evidence,
    unpack_sequence_evidence,
)
from tools.cpython_specialize.templates.normalize import normalize_rule
from tools.cpython_specialize.templates.proof_effect_lowering import (
    lower_proof_effect_ir,
)
from tools.cpython_specialize.templates.schema import (
    DirectAutomaticAdapterSpec,
    MatchStatus,
)
from tools.cpython_specialize.unpack_installation import (
    build_unpack_installation_report,
)


class DirectAtomicAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        default = Path(__file__).resolve().parents[4] / "cpython-3.15.0b4"
        cls.cpython_root = Path(os.environ.get("CPYTHON_ROOT", default))
        if not cls.cpython_root.is_dir():
            raise unittest.SkipTest(
                f"CPython checkout not found: {cls.cpython_root}"
            )
        cls.session = analyze_cpython(cls.cpython_root)
        cls.installations = build_installation_report(cls.cpython_root)
        cls.unpack_installations = build_unpack_installation_report(
            cls.cpython_root
        )

    def _case(self, name: str):
        rule = extract_from_session(self.session, name)
        kwargs = {}
        if name.endswith("_FLOAT") and name.startswith("BINARY_OP_"):
            kwargs["generic_evidence"] = generic_operation_evidence(
                rule, self.installations
            )
        elif name.startswith("TO_BOOL_"):
            kwargs["truth_evidence"] = truthiness_evidence(
                rule, self.installations
            )
        elif name.startswith("COMPARE_OP_"):
            kwargs["comparison_evidence"] = comparison_evidence(
                rule, self.installations
            )
        elif name.startswith("BINARY_OP_SUBSCR_"):
            kwargs["generic_evidence"] = generic_operation_evidence(
                rule, self.installations
            )
            kwargs["subscript_evidence"] = subscript_evidence(
                rule, self.installations
            )
        elif name.startswith("UNPACK_SEQUENCE_"):
            kwargs["unpack_evidence"] = unpack_sequence_evidence(
                rule, self.unpack_installations
            )
        else:
            raise AssertionError(f"unknown direct test rule: {name}")
        return rule, kwargs

    def test_all_current_direct_profiles_skip_leaf_selection(self) -> None:
        names = (
            *(f"BINARY_OP_{op}_FLOAT" for op in ("ADD", "MULTIPLY", "SUBTRACT")),
            "TO_BOOL_BOOL",
            "TO_BOOL_INT",
            "TO_BOOL_LIST",
            "TO_BOOL_NONE",
            "TO_BOOL_STR",
            "COMPARE_OP_INT",
            "COMPARE_OP_FLOAT",
            "COMPARE_OP_STR",
            "BINARY_OP_SUBSCR_LIST_INT",
            "BINARY_OP_SUBSCR_TUPLE_INT",
            "BINARY_OP_SUBSCR_STR_INT",
            "BINARY_OP_SUBSCR_USTR_INT",
            "BINARY_OP_SUBSCR_DICT",
            "BINARY_OP_SUBSCR_LIST_SLICE",
            "UNPACK_SEQUENCE_TUPLE",
            "UNPACK_SEQUENCE_LIST",
            "UNPACK_SEQUENCE_TWO_TUPLE",
        )
        for name in names:
            with self.subTest(name=name):
                rule, kwargs = self._case(name)
                plan = build_proof_plan(rule, **kwargs)
                self.assertEqual(
                    plan.extraction_adapter_id, "effect-ir.semantic-atoms.v1"
                )
                self.assertIsInstance(
                    plan.automatic_adapter, DirectAutomaticAdapterSpec
                )
                assert plan.automatic_adapter is not None
                self.assertTrue(
                    plan.automatic_adapter.semantic_binding_ir.semantic_sha256
                )
                self.assertEqual(
                    lint_selected_contracts((plan,), catalog=()), ()
                )

    def test_action_feature_drift_is_one_unreviewed_atom(self) -> None:
        rule, kwargs = self._case("BINARY_OP_SUBSCR_LIST_INT")
        normalized = normalize_rule(rule, **kwargs)
        changed = replace(
            normalized,
            action=replace(
                normalized.action,
                semantic_features=(
                    *normalized.action.semantic_features,
                    "unreviewed-new-primitive",
                ),
            ),
        )
        result = synthesize_direct_adapter(
            changed, lower_proof_effect_ir(changed)
        )
        self.assertEqual(result.status, "rejected")
        self.assertTrue(
            any(
                "action-primitive/unreviewed-new-primitive" in diagnostic
                for diagnostic in result.diagnostics
            ),
            msg=result.diagnostics,
        )

    def test_deopt_drift_cannot_rewrite_its_own_contract(self) -> None:
        rule, kwargs = self._case("BINARY_OP_SUBSCR_LIST_INT")
        normalized = normalize_rule(rule, **kwargs)
        changed = replace(normalized, deopt_target="UNRELATED_FALLBACK")
        result = synthesize_direct_adapter(
            changed, lower_proof_effect_ir(changed)
        )
        self.assertEqual(result.status, "rejected")
        self.assertTrue(
            any(
                "deopt/different-target" in diagnostic
                for diagnostic in result.diagnostics
            ),
            msg=result.diagnostics,
        )

    def test_renderer_output_carries_atomic_binding_identity(self) -> None:
        for name in (
            "BINARY_OP_ADD_FLOAT",
            "COMPARE_OP_INT",
            "BINARY_OP_SUBSCR_LIST_INT",
            "UNPACK_SEQUENCE_LIST",
        ):
            with self.subTest(name=name):
                rule, kwargs = self._case(name)
                generated = instantiate_rocq(rule, **kwargs)
                self.assertIn(
                    "Automatically synthesized atomic extraction adapter",
                    generated,
                )
                self.assertIn("semantic-binding-ir-sha256:", generated)

    def test_production_pipeline_has_no_leaf_contract_input(self) -> None:
        rule, kwargs = self._case("BINARY_OP_ADD_FLOAT")
        self.assertNotIn(
            "contracts", inspect.signature(synthesize_direct_adapter).parameters
        )
        self.assertNotIn(
            "direct_adapter_contracts",
            inspect.signature(build_proof_plan).parameters,
        )
        plan = build_proof_plan(rule, **kwargs)
        self.assertEqual(plan.match_status, MatchStatus.UNIQUE)
        self.assertIn("Automatically synthesized", instantiate_rocq(rule, **kwargs))

    def test_missing_common_catalog_atom_fails_closed(self) -> None:
        rule, kwargs = self._case("BINARY_OP_ADD_FLOAT")
        normalized = normalize_rule(rule, **kwargs)
        scope = next(
            capability.semantic_scope_id
            for capability in DEFAULT_DIRECT_RENDERER_CAPABILITIES
            if capability.renderer_id == "pure.exact-float-binary.v1"
        )
        entries = tuple(
            entry
            for entry in DEFAULT_ATOMIC_CONTRACT_CATALOG.entries
            if not (
                scope in entry.scopes
                and entry.semantic_kind == "guard"
            )
        )
        self.assertLess(len(entries), len(DEFAULT_ATOMIC_CONTRACT_CATALOG.entries))
        incomplete = replace(
            DEFAULT_ATOMIC_CONTRACT_CATALOG,
            entries=entries,
            semantic_sha256="",
        ).with_identity()
        result = synthesize_direct_adapter(
            normalized,
            lower_proof_effect_ir(normalized),
            atomic_catalog=incomplete,
        )
        self.assertEqual(result.status, "rejected")
        self.assertTrue(
            any("lacks a complete atomic semantic binding" in item for item in result.diagnostics),
            msg=result.diagnostics,
        )


if __name__ == "__main__":
    unittest.main()
