from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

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
    DEFAULT_STRUCTURAL_ADAPTER_CONTRACTS,
    MatchStatus,
    build_proof_plan,
    call_frame_construction_evidence,
    generic_operation_evidence,
    getitem_construction_evidence,
    instantiate_rocq,
    load_global_construction_evidence,
    match_rule,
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
                        templates=(),
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )
                with patch(
                    "tools.cpython_specialize.templates.pipeline."
                    "match_normalized_rule",
                    side_effect=AssertionError("leaf matcher was called"),
                ):
                    plan = build_proof_plan(
                        rule, construction_evidence=evidence
                    )
                self.assertEqual(plan.match_status, MatchStatus.UNIQUE)
                self.assertEqual(
                    plan.extraction_adapter_id, "effect-ir.call-cache.v1"
                )
                self.assertIsNotNone(plan.automatic_adapter)
                assert plan.automatic_adapter is not None
                self.assertEqual(plan.automatic_adapter.profile_kind, kind)

                with patch(
                    "tools.cpython_specialize.templates.instantiate.match_rule",
                    side_effect=AssertionError("leaf matcher was called"),
                ):
                    generated = instantiate_rocq(
                        rule,
                        installation_report=self.installations,
                        construction_evidence=evidence,
                    )
                self.assertIn(
                    "automatic-adapter-schema: effect-ir.call-cache.v1",
                    generated,
                )
                self.assertIn(
                    "Automatically synthesized CALL/cache extraction adapter",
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

    def test_getitem_cache_skips_leaf_search(self) -> None:
        with patch(
            "tools.cpython_specialize.templates.pipeline.match_normalized_rule",
            side_effect=AssertionError("leaf matcher was called"),
        ):
            plan = build_proof_plan(
                self.getitem_rule,
                generic_evidence=self.getitem_generic,
                construction_evidence=self.getitem_evidence,
            )
        self.assertEqual(plan.match_status, MatchStatus.UNIQUE)
        self.assertEqual(
            plan.extraction_adapter_id, "effect-ir.call-cache.v1"
        )
        self.assertIsNotNone(plan.automatic_adapter)
        assert plan.automatic_adapter is not None
        self.assertEqual(plan.automatic_adapter.profile_kind, "cache")

        with patch(
            "tools.cpython_specialize.templates.instantiate.match_rule",
            side_effect=AssertionError("leaf matcher was called"),
        ):
            generated = instantiate_rocq(
                self.getitem_rule,
                generic_evidence=self.getitem_generic,
                installation_report=self.installations,
                construction_evidence=self.getitem_evidence,
            )
        self.assertIn(
            "automatic-adapter-schema: effect-ir.call-cache.v1",
            generated,
        )

    def test_known_protocol_drift_fails_before_leaf_fallback(self) -> None:
        drifted = replace(
            self.call_evidence,
            execution_protocol="mutated-frame-entry-protocol",
        )
        with patch(
            "tools.cpython_specialize.templates.pipeline.match_normalized_rule",
            side_effect=AssertionError("leaf matcher was called"),
        ):
            plan = build_proof_plan(
                self.call_rule, construction_evidence=drifted
            )
        self.assertEqual(plan.match_status, MatchStatus.UNSUPPORTED)
        self.assertTrue(
            any("protocol drifted" in item for item in plan.diagnostics)
        )
        with self.assertRaisesRegex(
            CodegenError, "automatic CALL/cache adapter rejected"
        ):
            instantiate_rocq(
                self.call_rule,
                construction_evidence=drifted,
            )

    def test_structural_contract_identity_drift_is_rejected(self) -> None:
        relevant = next(
            contract
            for contract in DEFAULT_STRUCTURAL_ADAPTER_CONTRACTS
            if contract.construction_key()
            == (
                self.call_evidence.evidence_kind,
                self.call_evidence.generic_operation,
                self.call_evidence.installation_invariant,
                self.call_evidence.producer_consumer_protocol,
                self.call_evidence.stability_protocol,
                self.call_evidence.execution_protocol,
            )
        )
        broken = replace(relevant, semantic_sha256="0" * 64)
        contracts = tuple(
            broken if item is relevant else item
            for item in DEFAULT_STRUCTURAL_ADAPTER_CONTRACTS
        )
        plan = build_proof_plan(
            self.call_rule,
            construction_evidence=self.call_evidence,
            structural_adapter_contracts=contracts,
        )
        self.assertEqual(plan.match_status, MatchStatus.UNSUPPORTED)
        self.assertTrue(
            any("identity drift" in item for item in plan.diagnostics)
        )


if __name__ == "__main__":
    unittest.main()
