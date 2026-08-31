from __future__ import annotations

from dataclasses import dataclass, replace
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
from tools.cpython_specialize.templates.fact_provenance import (
    CONTRACT_DERIVED,
    SOURCE_DERIVED,
    FactProvenanceError,
    build_fact_provenance,
    fact_provenance_sha256,
    validate_fact_provenance,
    validate_fact_provenance_structure,
)
from tools.cpython_specialize.templates.schema import ContractRequirement


@dataclass(frozen=True)
class _SyntheticNSIR:
    def semantic_dict(self) -> dict[str, object]:
        return {
            "guards": [{"semantic_kind": "exact-type"}],
            "action": {"semantic_operation": "add"},
            "deopt_target": "BINARY_OP",
        }


class FactProvenanceTests(unittest.TestCase):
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

    def _build(self, root: Path):
        python = root / "Python"
        python.mkdir()
        (python / "bytecodes.c").write_text("macro(BINARY_OP_ADD_INT)\n")
        (python / "specialize.c").write_text("specialize binary add\n")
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
            self._rule(),
            _SyntheticNSIR(),  # type: ignore[arg-type]
            contracts=contracts,
            source_evidence=("Python/specialize.c:1:specialization site",),
            source_root=root,
        )
        return facts

    def test_builder_labels_source_and_contract_facts(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            facts = self._build(root)
            digest = fact_provenance_sha256(facts)
            validate_fact_provenance(
                facts,
                expected_sha256=digest,
                source_root=root,
            )

        source_facts = tuple(
            fact for fact in facts if fact.origin == SOURCE_DERIVED
        )
        contract_facts = tuple(
            fact for fact in facts if fact.origin == CONTRACT_DERIVED
        )
        self.assertGreater(len(source_facts), 0)
        self.assertTrue(all(fact.source_spans for fact in source_facts))
        self.assertTrue(
            all(
                span.content_sha256
                for fact in source_facts
                for span in fact.source_spans
            )
        )
        self.assertEqual(len(contract_facts), 1)
        self.assertEqual(contract_facts[0].contract_id, "compact-long-add.v1")
        self.assertEqual(contract_facts[0].source_spans, ())

    def test_configured_build_receipt_accepts_root_makefile(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            python = root / "Python"
            python.mkdir()
            (python / "bytecodes.c").write_text(
                "macro(BINARY_OP_ADD_INT)\n"
            )
            (root / "Makefile").write_text("OPT=-DNDEBUG\n")
            facts = build_fact_provenance(
                self._rule(),
                _SyntheticNSIR(),  # type: ignore[arg-type]
                contracts=(),
                source_evidence=(
                    "Makefile:1-1:configured-build:Makefile:OPT",
                ),
                source_root=root,
            )
            validate_fact_provenance(
                facts,
                expected_sha256=fact_provenance_sha256(facts),
                source_root=root,
            )

    def test_source_mutation_invalidates_recorded_fact(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            facts = self._build(root)
            digest = fact_provenance_sha256(facts)
            (root / "Python" / "bytecodes.c").write_text(
                "macro(BINARY_OP_ADD_INT_CHANGED)\n"
            )
            with self.assertRaisesRegex(
                FactProvenanceError, "source span content hash changed"
            ):
                validate_fact_provenance(
                    facts,
                    expected_sha256=digest,
                    source_root=root,
                )

    def test_ledger_and_origin_mutations_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            facts = self._build(root)
        digest = fact_provenance_sha256(facts)

        changed_value = (replace(facts[0], value_sha256="0" * 64),) + facts[1:]
        with self.assertRaisesRegex(FactProvenanceError, "ledger hash changed"):
            validate_fact_provenance_structure(
                changed_value,
                expected_sha256=digest,
            )

        source_index = next(
            index
            for index, fact in enumerate(facts)
            if fact.origin == SOURCE_DERIVED
        )
        changed_origin = tuple(
            replace(fact, origin=CONTRACT_DERIVED, contract_id="invented")
            if index == source_index
            else fact
            for index, fact in enumerate(facts)
        )
        with self.assertRaisesRegex(FactProvenanceError, "origin binding"):
            validate_fact_provenance_structure(
                changed_origin,
                expected_sha256=fact_provenance_sha256(changed_origin),
            )

        reordered = tuple(reversed(facts))
        with self.assertRaisesRegex(FactProvenanceError, "not canonical"):
            validate_fact_provenance_structure(
                reordered,
                expected_sha256=fact_provenance_sha256(reordered),
            )


if __name__ == "__main__":
    unittest.main()
