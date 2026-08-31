from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest

from tools.cpython_specialize.templates.contract_lint import (
    PURE_BINARY_CONTRACT_CATALOG,
    ContractLintCode,
    ContractLintSeverity,
    contract_lint_summary,
    lint_selected_contracts,
)
from tools.cpython_specialize.templates.contracts import (
    ApprovedContract,
    PROFILE_EXCLUSIONS,
    lint_contract,
)
from tools.cpython_specialize.templates.schema import (
    ContractPredicate,
    ContractRequirement,
)
from tools.cpython_specialize.templates.manifest import (
    _contract_registry_hash,
    _contract_registry_paths,
)


class ContractLintTests(unittest.TestCase):
    def _contract(self, **changes: object) -> ContractRequirement:
        base = ContractRequirement(
            contract_id="cpython.compact-long-representation.add.v1",
            source_contract=(
                "trusted:medium_value+medium_from_stwodigits/"
                "object-representation-allocation-and-null-exit"
            ),
            semantic_boundary=(
                "compact-long-object-representation-allocation-and-null-exit"
            ),
            provenance=(
                "Python/bytecodes.c:123; source-bound C verification receipt "
                + "a" * 64
            ),
            exclusions=PROFILE_EXCLUSIONS,
            preconditions=(
                ContractPredicate(
                    "left", "python-value-domain", "exact-compact-int"
                ),
                ContractPredicate(
                    "right", "python-value-domain", "exact-compact-int"
                ),
                ContractPredicate(
                    "c-arithmetic",
                    "verification-status",
                    "source-bound-kernel-proved",
                ),
                ContractPredicate("c-arithmetic", "binary-operation", "add"),
                ContractPredicate("result-allocation", "outcome", "success"),
            ),
            postconditions=(
                ContractPredicate("result", "python-value-domain", "exact-int"),
                ContractPredicate(
                    "result", "denotes-verified-c-arithmetic", "add"
                ),
            ),
        )
        return replace(base, **changes)

    def _plan(
        self,
        opcode: str,
        contract: ContractRequirement,
        *,
        profile: tuple[str, ...] = PROFILE_EXCLUSIONS,
    ) -> SimpleNamespace:
        return SimpleNamespace(
            opcode=opcode,
            contracts=(contract,),
            profile_exclusions=profile,
        )

    def test_current_contract_shape_passes(self) -> None:
        diagnostics = lint_selected_contracts(
            (self._plan("BINARY_OP_ADD_INT", self._contract()),),
            catalog=(),
        )
        self.assertEqual(diagnostics, ())

    def test_compcert_derived_contract_is_not_linted_as_trusted(self) -> None:
        evidence_id = "b" * 64
        contract = self._contract(
            source_contract=(
                "compcert-identical-unary-truth:" + evidence_id
            ),
            semantic_boundary=(
                "compcert-identical-unary-truth-observation"
            ),
            provenance=(
                "CompCert 3.17 evidence " + evidence_id
                + "; extracted_action_execution_agreement"
            ),
        )
        diagnostics = lint_selected_contracts(
            (self._plan("TO_BOOL_ALWAYS_TRUE", contract),),
            catalog=(),
        )
        self.assertEqual(diagnostics, ())

    def test_unbound_compcert_label_is_rejected(self) -> None:
        contract = self._contract(
            source_contract="compcert-identical-unary-truth:" + "b" * 64,
            semantic_boundary=(
                "compcert-identical-unary-truth-observation"
            ),
            provenance="CompCert 3.17 without the evidence identity",
        )
        diagnostics = lint_selected_contracts(
            (self._plan("TO_BOOL_ALWAYS_TRUE", contract),),
            catalog=(),
        )
        self.assertIn(
            ContractLintCode.MISSING_TRUSTED_SOURCE,
            {diagnostic.code for diagnostic in diagnostics},
        )

    def test_content_bound_source_precondition_is_not_reviewed_contract(
        self,
    ) -> None:
        evidence_id = "c" * 64
        contract = self._contract(
            source_contract=(
                "source-derived-observable-precondition:" + evidence_id
            ),
            semantic_boundary="source-effect-observable-precondition",
            provenance=(
                "source-derived condition extracted from Python/bytecodes.c; "
                + evidence_id
            ),
        )
        diagnostics = lint_selected_contracts(
            (self._plan("CALL_BUILTIN_FAST", contract),),
            catalog=(),
        )
        self.assertEqual(diagnostics, ())

    def test_unbound_source_precondition_is_rejected(self) -> None:
        contract = self._contract(
            source_contract=(
                "source-derived-observable-precondition:" + "c" * 64
            ),
            semantic_boundary="source-effect-observable-precondition",
            provenance="source-derived condition without its identity",
        )
        diagnostics = lint_selected_contracts(
            (self._plan("CALL_BUILTIN_FAST", contract),),
            catalog=(),
        )
        self.assertIn(
            ContractLintCode.MISSING_TRUSTED_SOURCE,
            {diagnostic.code for diagnostic in diagnostics},
        )

    def test_missing_provenance_is_typed_error(self) -> None:
        diagnostics = lint_selected_contracts(
            (
                self._plan(
                    "BINARY_OP_ADD_INT",
                    self._contract(provenance="   "),
                ),
            ),
            catalog=(),
        )
        self.assertEqual(
            tuple(diagnostic.code for diagnostic in diagnostics),
            (ContractLintCode.MISSING_PROVENANCE,),
        )

    def test_hidden_profile_difference_is_rejected(self) -> None:
        contract = self._contract(exclusions=PROFILE_EXCLUSIONS[:-1])
        diagnostics = lint_selected_contracts(
            (self._plan("BINARY_OP_ADD_INT", contract),),
            catalog=(),
        )
        self.assertIn(
            ContractLintCode.PROFILE_EXCLUSION_MISMATCH,
            {diagnostic.code for diagnostic in diagnostics},
        )

    def test_same_contract_id_with_conflicting_boundary_is_rejected(self) -> None:
        diagnostics = lint_selected_contracts(
            (
                self._plan("BINARY_OP_ADD_INT", self._contract()),
                self._plan(
                    "BINARY_OP_SUBTRACT_INT",
                    self._contract(semantic_boundary="exact-compact-int-subtract"),
                ),
            ),
            catalog=(),
        )
        conflict = tuple(
            diagnostic
            for diagnostic in diagnostics
            if diagnostic.code is ContractLintCode.CONFLICTING_CONTRACT_ID
        )
        self.assertEqual(len(conflict), 1)
        self.assertEqual(
            conflict[0].opcodes,
            ("BINARY_OP_ADD_INT", "BINARY_OP_SUBTRACT_INT"),
        )

    def test_same_helper_boundary_with_conflicting_profile_is_rejected(self) -> None:
        diagnostics = lint_selected_contracts(
            (
                self._plan("BINARY_OP_ADD_INT", self._contract()),
                self._plan(
                    "BINARY_OP_ADD_INT_ALT",
                    self._contract(
                        contract_id=(
                            "cpython.compact-long-representation.add-alt.v1"
                        ),
                        exclusions=PROFILE_EXCLUSIONS + ("extra-effect",),
                    ),
                    profile=PROFILE_EXCLUSIONS + ("extra-effect",),
                ),
            ),
            catalog=(),
        )
        self.assertIn(
            ContractLintCode.CONFLICTING_HELPER_SCOPE,
            {diagnostic.code for diagnostic in diagnostics},
        )

    def test_unused_catalog_contract_is_a_machine_readable_warning(self) -> None:
        summary = contract_lint_summary(
            (self._plan("BINARY_OP_ADD_INT", self._contract()),)
        )
        self.assertEqual(summary["status"], "passed-with-warnings")
        self.assertEqual(summary["code_counts"], {"unused-contract": 11})
        diagnostics = summary["diagnostics"]
        self.assertEqual(len(diagnostics), 11)
        self.assertTrue(
            all(
                item["severity"] == ContractLintSeverity.WARNING.value
                for item in diagnostics
            )
        )

    def test_catalog_semantic_drift_is_a_typed_error(self) -> None:
        changed = replace(
            self._contract(),
            postconditions=(
                ContractPredicate("result", "python-value-domain", "exact-int"),
                ContractPredicate(
                    "result", "denotes-verified-c-arithmetic", "subtract"
                ),
            ),
        )
        diagnostics = lint_selected_contracts(
            (self._plan("BINARY_OP_ADD_INT", changed),),
            catalog=(PURE_BINARY_CONTRACT_CATALOG[0],),
        )
        self.assertIn(
            ContractLintCode.CATALOG_SEMANTICS_MISMATCH,
            {diagnostic.code for diagnostic in diagnostics},
        )

    def test_over_strong_precondition_is_a_typed_warning(self) -> None:
        changed = replace(
            self._contract(),
            preconditions=self._contract().preconditions
            + (ContractPredicate("interpreter", "mode", "single-threaded"),),
        )
        diagnostics = lint_selected_contracts(
            (self._plan("BINARY_OP_ADD_INT", changed),),
            catalog=(PURE_BINARY_CONTRACT_CATALOG[0],),
        )
        warning = next(
            diagnostic
            for diagnostic in diagnostics
            if diagnostic.code is ContractLintCode.OVER_STRONG_PRECONDITION
        )
        self.assertIs(warning.severity, ContractLintSeverity.WARNING)

    def test_overlapping_helper_contracts_reject_contradictory_posts(self) -> None:
        alternate = replace(
            self._contract(),
            contract_id=(
                "cpython.compact-long-representation.add-alternate.v1"
            ),
            postconditions=(
                ContractPredicate("result", "python-value-domain", "exact-float"),
                ContractPredicate(
                    "result", "denotes-verified-c-arithmetic", "add"
                ),
            ),
        )
        diagnostics = lint_selected_contracts(
            (
                self._plan("BINARY_OP_ADD_INT", self._contract()),
                self._plan("BINARY_OP_ADD_INT_ALT", alternate),
            ),
            catalog=(),
        )
        self.assertIn(
            ContractLintCode.CONTRADICTORY_POSTCONDITION,
            {diagnostic.code for diagnostic in diagnostics},
        )

    def test_contract_registry_digest_binds_the_explicit_catalog(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for path in _contract_registry_paths(root):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("\n")
            catalog = (
                root / "tools/cpython_specialize/templates/contract_lint.py"
            )
            catalog.write_text("catalog = ('contract-a.v1',)\n")
            before = _contract_registry_hash(root)
            catalog.write_text("catalog = ('contract-a.v1', 'contract-b.v1')\n")
            after = _contract_registry_hash(root)
        self.assertNotEqual(before, after)

    def test_generator_rejects_circular_refinement_contract(self) -> None:
        contract = ApprovedContract(
            contract_id="cpython.synthetic.circular.v1",
            semantic_boundary="synthetic",
            value_domain="synthetic values",
            operation="synthetic operation",
            helper="synthetic_helper",
            precondition="synthetic precondition",
            postcondition="specialized refines generic",
            provenance="reviewed synthetic contract",
            exclusions=PROFILE_EXCLUSIONS,
        )
        with self.assertRaisesRegex(ValueError, "refinement conclusion"):
            lint_contract(contract)


if __name__ == "__main__":
    unittest.main()
