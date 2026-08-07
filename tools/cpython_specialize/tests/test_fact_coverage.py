from __future__ import annotations

from dataclasses import replace
import tempfile
import unittest
from pathlib import Path

from tools.cpython_specialize.ir import (
    DeoptEdge,
    FastAction,
    GuardAtom,
    RuntimeEffect,
    SCHEMA_VERSION,
    SourceRef,
    SpecializationRule,
    StackEffect,
    UopPart,
)
from tools.cpython_specialize.templates.fact_coverage import (
    FactCoverageError,
    validate_live_fact_coverage,
)
from tools.cpython_specialize.templates.fact_provenance import (
    build_fact_provenance,
    fact_provenance_sha256,
)
from tools.cpython_specialize.templates.normalize import normalize_rule
from tools.cpython_specialize.templates.proof_validation import (
    build_positive_proof_binding,
)
from tools.cpython_specialize.templates.schema import ContractRequirement


class FactCoverageTests(unittest.TestCase):
    def _rule(self) -> SpecializationRule:
        return SpecializationRule(
            schema_version=SCHEMA_VERSION,
            name="BINARY_OP_ADD_INT",
            opcode=5,
            family="BINARY_OP",
            source=SourceRef(
                cpython_version="3.test",
                commit="a" * 40,
                file="Python/bytecodes.c",
                line=1,
            ),
            parts=(
                UopPart(
                    kind="uop",
                    name="_BINARY_OP_ADD_INT",
                    source_line=1,
                    annotations=("pure",),
                    stack=StackEffect(inputs=(), outputs=()),
                    caches=(),
                ),
            ),
            exits=(),
            runtime_effects=(
                RuntimeEffect(
                    uop="_BINARY_OP_ADD_INT",
                    primitive="integer addition",
                    condition=None,
                    classification="result",
                    source_line=1,
                ),
            ),
            guards=(
                GuardAtom(
                    uop="_BINARY_OP_ADD_INT",
                    exit_kind="deopt",
                    condition="exact compact ints",
                    predicate="_PyLong_CheckExactAndCompact",
                    operands=("left", "right"),
                    stack_offsets=(1, 0),
                    stack_offset_expressions=("1", "0"),
                    source_line=1,
                ),
            ),
            fast_action=FastAction(
                kind="uop",
                uop="_BINARY_OP_ADD_INT",
                helper="_PyCompactLong_Add",
                semantic_operation="add",
                inputs=("left", "right"),
                outputs=("res",),
                source_line=1,
                body="res = _PyCompactLong_Add(left, right);",
                trusted_contract="trusted:compact-long-add",
            ),
            deopt=DeoptEdge(target="BINARY_OP", reason="guard-failure"),
        )

    def _artifacts(self, root: Path):
        python = root / "Python"
        python.mkdir()
        (python / "bytecodes.c").write_text("macro(BINARY_OP_ADD_INT)\n")
        rule = self._rule()
        nsir = normalize_rule(rule)
        contracts = (
            ContractRequirement(
                contract_id="compact-long-add.v1",
                source_contract="trusted:compact-long-add",
                semantic_boundary="exact compact integer addition",
                provenance="reviewed imaginary specification",
                exclusions=("allocation failure",),
            ),
        )
        facts = build_fact_provenance(
            rule,
            nsir,
            contracts=contracts,
            source_evidence=(),
            source_root=root,
        )
        binding = build_positive_proof_binding(
            rule,
            nsir,
            template_id="pure-binary-op.v1",
            template_bindings=(),
            obligations=("guard-sufficiency",),
            contracts=contracts,
            profile_exclusions=("allocation failure",),
            source_evidence=(),
            fact_provenance=facts,
            fact_provenance_sha256=fact_provenance_sha256(facts),
        )
        return rule, nsir, contracts, facts, binding

    def test_complete_live_coverage_passes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            artifacts = self._artifacts(Path(temporary))
        rule, nsir, contracts, facts, binding = artifacts
        validate_live_fact_coverage(
            rule,
            nsir,
            contracts=contracts,
            source_evidence=(),
            facts=facts,
            positive_binding=binding,
        )

    def test_missing_guard_fact_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            artifacts = self._artifacts(Path(temporary))
        rule, nsir, contracts, facts, binding = artifacts
        mutated = tuple(fact for fact in facts if fact.fact_path != "rule.guards")
        with self.assertRaisesRegex(FactCoverageError, "path mismatch"):
            validate_live_fact_coverage(
                rule,
                nsir,
                contracts=contracts,
                source_evidence=(),
                facts=mutated,
                positive_binding=replace(
                    binding,
                    fact_provenance=mutated,
                    fact_provenance_sha256=fact_provenance_sha256(mutated),
                ),
            )

    def test_relabelled_action_fact_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            artifacts = self._artifacts(Path(temporary))
        rule, nsir, contracts, facts, binding = artifacts
        mutated = tuple(
            replace(fact, fact_path="rule.fast_action.unchecked")
            if fact.fact_path == "rule.fast_action"
            else fact
            for fact in facts
        )
        with self.assertRaisesRegex(FactCoverageError, "path mismatch"):
            validate_live_fact_coverage(
                rule,
                nsir,
                contracts=contracts,
                source_evidence=(),
                facts=mutated,
                positive_binding=replace(
                    binding,
                    fact_provenance=mutated,
                    fact_provenance_sha256=fact_provenance_sha256(mutated),
                ),
            )

    def test_nsir_semantic_hash_mutation_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            artifacts = self._artifacts(Path(temporary))
        rule, nsir, contracts, facts, binding = artifacts
        with self.assertRaisesRegex(FactCoverageError, "NSIR semantic hash"):
            validate_live_fact_coverage(
                rule,
                nsir,
                contracts=contracts,
                source_evidence=(),
                facts=facts,
                positive_binding=replace(
                    binding,
                    nsir_semantic_sha256="0" * 64,
                ),
            )


if __name__ == "__main__":
    unittest.main()
