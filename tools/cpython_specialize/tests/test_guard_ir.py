from __future__ import annotations

from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import unittest

from tools.cpython_specialize.guard_analysis import _conjuncts
from tools.cpython_specialize.guard_cegis import (
    GuardOracleResult,
    OracleVerdict,
    search_guard_lattice,
)
from tools.cpython_specialize.guard_ir import (
    GuardAtom,
    GuardAtomKind,
    GuardExprKind,
    atom,
    build_guard_lattice,
    guard_and,
    guard_or,
    implies,
    join,
    meet,
    parse_exit_admission,
)


class GuardIRTests(unittest.TestCase):
    def test_and_or_meet_join_are_canonical_and_order_independent(self) -> None:
        exact = atom(GuardAtom(GuardAtomKind.TYPE_EXACT, "x", value="int"))
        compact = atom(GuardAtom(GuardAtomKind.COMPACTNESS, "x"))
        self.assertEqual(guard_and(exact, compact), guard_and(compact, exact))
        self.assertEqual(guard_or(exact, compact), guard_or(compact, exact))
        self.assertEqual(meet(exact, compact), guard_and(exact, compact))
        self.assertEqual(join(exact, compact), guard_or(exact, compact))

    def test_type_and_threshold_implication(self) -> None:
        exact = atom(GuardAtom(GuardAtomKind.TYPE_EXACT, "x", value="int"))
        subtype = atom(
            GuardAtom(GuardAtomKind.TYPE_SUBTYPE, "x", value="int")
        )
        gt_one = atom(
            GuardAtom(
                GuardAtomKind.INTEGER_THRESHOLD,
                "remaining",
                relation=">",
                value="1",
            )
        )
        gt_zero = atom(
            GuardAtom(
                GuardAtomKind.INTEGER_THRESHOLD,
                "remaining",
                relation=">",
                value="0",
            )
        )
        self.assertTrue(implies(exact, subtype))
        self.assertFalse(implies(subtype, exact))
        self.assertTrue(implies(gt_one, gt_zero))
        self.assertFalse(implies(gt_zero, gt_one))

    def test_exact_compact_contract_builds_diamond_lattice(self) -> None:
        lattice = build_guard_lattice(
            {
                "predicate": "! _PyLong_CheckExactAndCompact ( value_o )",
                "semantic_helper": "_PyLong_CheckExactAndCompact",
                "uop": "renamed-uop-is-ignored",
            }
        )
        by_kind = {
            candidate.mutation_kind: candidate
            for candidate in lattice.relaxations
        }
        self.assertEqual(
            set(by_kind),
            {
                "compactness-deletion",
                "exact-type-to-subclass",
                "exact-and-compact-deletion",
            },
        )
        joined = by_kind["exact-and-compact-deletion"]
        self.assertTrue(
            lattice.broader_than(joined, by_kind["compactness-deletion"])
        )
        self.assertTrue(
            lattice.broader_than(joined, by_kind["exact-type-to-subclass"])
        )

    def test_recursion_threshold_is_derived_without_opcode_identity(self) -> None:
        left = build_guard_lattice(
            {
                "predicate": "tstate -> py_recursion_remaining <= 1",
                "semantic_helper": "",
                "uop": "old-name",
            }
        )
        right = build_guard_lattice(
            {
                "predicate": "tstate -> py_recursion_remaining <= 1",
                "semantic_helper": "",
                "uop": "arbitrary-renaming",
                "opcode": "held-out-opcode",
                "family": "held-out-family",
            }
        )
        self.assertEqual(left, right)
        self.assertEqual(
            [item.exit_predicate for item in left.relaxations],
            ["tstate -> py_recursion_remaining <= 0", "false"],
        )

    def test_version_layout_and_descriptor_guards_fail_closed(self) -> None:
        for predicate, expected in (
            ("version != cached_version", "version-equality"),
            ("layout != expected_layout", "layout-predicate"),
            ("descriptor == NULL", "descriptor-predicate"),
        ):
            with self.subTest(predicate=predicate):
                lattice = build_guard_lattice({"predicate": predicate})
                self.assertEqual(lattice.relaxations, ())
                self.assertEqual(lattice.excluded_guard_class, expected)
                self.assertIsNotNone(lattice.diagnostic)

    def test_normalization_is_independent_of_conjunct_order(self) -> None:
        a = atom(GuardAtom(GuardAtomKind.IDENTITY, "a"))
        b = atom(GuardAtom(GuardAtomKind.ROUTING, "b"))
        c = atom(GuardAtom(GuardAtomKind.CAPACITY, "c"))
        left = guard_and(a, guard_and(b, c))
        right = guard_and(c, a, b)
        self.assertEqual(left, right)
        self.assertEqual(left.kind, GuardExprKind.AND)
        self.assertEqual(left.semantic_sha256, right.semantic_sha256)

    def test_compound_exit_predicates_use_de_morgan_and_ignore_order(self) -> None:
        left = parse_exit_admission("missing || ! capacity_ok")
        right = parse_exit_admission("! capacity_ok || missing")
        self.assertEqual(left, right)
        self.assertEqual(left.kind, GuardExprKind.AND)
        joined = parse_exit_admission("missing && ! capacity_ok")
        self.assertEqual(joined.kind, GuardExprKind.OR)

    def test_heldout_candidates_ignore_all_rule_identities_and_conjunct_order(
        self,
    ) -> None:
        project_root = Path(__file__).resolve().parents[3]
        heldout = json.loads((
            project_root
            / "tools/cpython_specialize/generated/evaluation/"
            "CPython314Branch8ece4daCounterEffectInventory.json"
        ).read_text())

        def signature(conjunct):
            lattice = build_guard_lattice(conjunct)
            return (
                lattice.original_admission.semantic_key(),
                tuple(
                    (
                        item.mutation_kind,
                        item.exit_predicate,
                        item.admission.semantic_key(),
                        item.contract_ids,
                    )
                    for item in lattice.relaxations
                ),
                lattice.excluded_guard_class,
            )

        compared = 0
        for plan_index, plan in enumerate(heldout["plans"]):
            conjuncts = _conjuncts(plan)
            original = Counter(signature(item) for item in conjuncts)
            reordered = Counter(
                signature(item) for item in reversed(conjuncts)
            )
            self.assertEqual(original, reordered)
            for conjunct_index, conjunct in enumerate(conjuncts):
                renamed = deepcopy(conjunct)
                renamed.update({
                    "opcode": f"UNREGISTERED_HELDOUT_{plan_index}",
                    "family": f"UNREGISTERED_FAMILY_{plan_index}",
                    "template_id": "unregistered.template.v999",
                    "uop": f"RENAMED_UOP_{plan_index}_{conjunct_index}",
                })
                self.assertEqual(
                    signature(conjunct),
                    signature(renamed),
                )
                compared += 1
        self.assertGreater(compared, 0)


class GuardCEGISTests(unittest.TestCase):
    def _exact_compact(self):
        return build_guard_lattice(
            {
                "predicate": "! _PyLong_CheckExactAndCompact ( x )",
                "semantic_helper": "_PyLong_CheckExactAndCompact",
            }
        )

    def test_counterexample_eliminates_semantically_broader_candidates(self) -> None:
        lattice = self._exact_compact()
        calls: list[str] = []

        def oracle(candidate):
            calls.append(candidate.mutation_kind)
            if candidate.mutation_kind == "compactness-deletion":
                return GuardOracleResult(
                    OracleVerdict.REFUTED,
                    evidence_id="proof-compact",
                    witness_id="witness-noncompact",
                )
            return GuardOracleResult(
                OracleVerdict.SAFE,
                evidence_id=f"proof-{candidate.mutation_kind}",
            )

        result = search_guard_lattice(lattice, oracle)
        # The joined relaxation admits the non-compact counterexample and is
        # removed without an oracle query.  The incomparable subtype branch
        # remains queryable and becomes the sole maximal safe result.
        self.assertNotIn("exact-and-compact-deletion", calls)
        self.assertIn("exact-type-to-subclass", calls)
        self.assertEqual(len(result.maximal_safe_candidate_ids), 1)
        inferred = [
            step
            for step in result.steps
            if step.action == "eliminate-by-counterexample"
        ]
        self.assertEqual(len(inferred), 1)
        self.assertEqual(inferred[0].witness_id, "witness-noncompact")

    def test_returns_all_incomparable_maximal_safe_relaxations(self) -> None:
        lattice = self._exact_compact()

        def oracle(candidate):
            if candidate.mutation_kind == "exact-and-compact-deletion":
                return GuardOracleResult(
                    OracleVerdict.REFUTED,
                    witness_id="combined-witness",
                )
            return GuardOracleResult(OracleVerdict.SAFE, evidence_id="proof")

        result = search_guard_lattice(
            lattice, oracle, require_direct_evidence=True
        )
        maximal_kinds = {
            candidate.mutation_kind
            for candidate in lattice.relaxations
            if candidate.semantic_sha256 in result.maximal_safe_candidate_ids
        }
        self.assertEqual(
            maximal_kinds,
            {"compactness-deletion", "exact-type-to-subclass"},
        )

    def test_open_candidate_prevents_false_completeness_claim(self) -> None:
        lattice = self._exact_compact()

        def oracle(candidate):
            if candidate.mutation_kind == "exact-and-compact-deletion":
                return GuardOracleResult(OracleVerdict.OPEN)
            return GuardOracleResult(OracleVerdict.SAFE, evidence_id="proof")

        result = search_guard_lattice(
            lattice, oracle, require_direct_evidence=True
        )
        self.assertFalse(result.complete_for_finite_lattice)
        self.assertEqual(result.status, "open-obligation")


if __name__ == "__main__":
    unittest.main()
