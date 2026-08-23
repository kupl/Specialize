from __future__ import annotations

import inspect
import unittest
from dataclasses import replace

from tools.cpython_specialize.ir import (
    DeoptEdge,
    ExitCondition,
    FastAction,
    GuardAtom,
    SCHEMA_VERSION,
    SourceRef,
    SpecializationRule,
    StackEffect,
    StackSlot,
    UopPart,
)
from tools.cpython_specialize.predicate_semantics import (
    PREDICATE_SEMANTIC_CATALOG,
)
from tools.cpython_specialize.templates.evidence import GenericOperationEvidence
from tools.cpython_specialize.templates.action_precondition_semantics import (
    classify_action_precondition,
)
from tools.cpython_specialize.templates.normalize import (
    NormalizedActionPrecondition,
    normalize_rule,
)
from tools.cpython_specialize.templates.pipeline import build_proof_plan
from tools.cpython_specialize.templates.proof_effect_lowering import (
    lower_proof_effect_ir,
)
from tools.cpython_specialize.templates.proof_synthesis import (
    bind_semantic_contracts,
    select_contracts_by_semantic_schema,
    synthesize_proof_goal,
    validate_goal,
)
from tools.cpython_specialize.templates.schema import (
    ContractPredicate,
    ContractRequirement,
    GoalSynthesisStatus,
    MatchStatus,
)
import tools.cpython_specialize.templates.proof_synthesis as proof_synthesis


def _slot(name: str, *, peek: bool = True) -> StackSlot:
    return StackSlot(name=name, size="1", peek=peek, used=True)


def _rule() -> SpecializationRule:
    left = _slot("left")
    right = _slot("right")
    result = _slot("result", peek=False)
    guard_left = UopPart(
        kind="uop",
        name="_GUARD_LEFT",
        source_line=20,
        annotations=("pure",),
        stack=StackEffect(inputs=(left,), outputs=(left,)),
        caches=(),
    )
    guard_right = replace(guard_left, name="_GUARD_RIGHT", source_line=21)
    action = UopPart(
        kind="uop",
        name="_FAST_ACTION",
        source_line=22,
        annotations=("pure",),
        stack=StackEffect(inputs=(left, right), outputs=(result,)),
        caches=(),
    )
    guards = (
        GuardAtom(
            uop=guard_left.name,
            exit_kind="deopt",
            condition="!_PyLong_CheckExactAndCompact(left)",
            predicate="_PyLong_CheckExactAndCompact",
            operands=("left",),
            stack_offsets=(1,),
            stack_offset_expressions=("1",),
            source_line=20,
        ),
        GuardAtom(
            uop=guard_right.name,
            exit_kind="deopt",
            condition="!_PyLong_CheckExactAndCompact(right)",
            predicate="_PyLong_CheckExactAndCompact",
            operands=("right",),
            stack_offsets=(0,),
            stack_offset_expressions=("0",),
            source_line=21,
        ),
    )
    return SpecializationRule(
        schema_version=SCHEMA_VERSION,
        name="NOVEL_BINARY_MEMBER",
        opcode=999,
        family="NOVEL_BINARY_FAMILY",
        source=SourceRef(
            cpython_version="test",
            commit="0" * 40,
            file="Python/bytecodes.c",
            line=10,
        ),
        parts=(guard_left, guard_right, action),
        exits=tuple(
            ExitCondition(
                uop=guard.uop,
                exit_kind="deopt",
                condition=guard.condition,
                classification="guard_failure",
                source_line=guard.source_line,
            )
            for guard in guards
        ),
        runtime_effects=(),
        guards=guards,
        fast_action=FastAction(
            kind="uop",
            uop=action.name,
            helper="novel_helper",
            semantic_operation="novel-operation",
            inputs=("left", "right"),
            outputs=("result",),
            source_line=22,
            body="result = novel_helper(left, right);",
            trusted_contract="trusted:novel-helper",
        ),
        deopt=DeoptEdge(target="NOVEL_BINARY_FAMILY", reason="guard-failure"),
    )


def _generic() -> GenericOperationEvidence:
    return GenericOperationEvidence(
        operation="novel-operation",
        switch_cases=("NOVEL_SELECTOR",),
        provenance=("synthetic generic implementation",),
    )


class GoalDirectedProofSynthesisTests(unittest.TestCase):
    def test_alpha_renaming_does_not_change_goal(self) -> None:
        rule = _rule()
        renamed_parts = tuple(
            replace(part, name=f"_ALPHA_{index}")
            for index, part in enumerate(rule.parts)
        )
        renamed_guards = tuple(
            replace(guard, uop=renamed_parts[index].name)
            for index, guard in enumerate(rule.guards)
        )
        renamed = replace(
            rule,
            name="ALPHA_OPCODE",
            opcode=1001,
            family="ALPHA_FAMILY",
            parts=renamed_parts,
            guards=renamed_guards,
            exits=tuple(
                replace(exit, uop=renamed_parts[index].name)
                for index, exit in enumerate(rule.exits)
            ),
            fast_action=replace(
                rule.fast_action,
                uop=renamed_parts[-1].name,
                helper="alpha_helper",
                body="result = alpha_helper(left, right);",
                trusted_contract="trusted:alpha-helper",
            ),
            deopt=replace(rule.deopt, target="ALPHA_FAMILY"),
        )

        original_goal = synthesize_proof_goal(
            lower_proof_effect_ir(normalize_rule(rule, _generic()))
        )
        renamed_goal = synthesize_proof_goal(
            lower_proof_effect_ir(normalize_rule(renamed, _generic()))
        )

        self.assertEqual(original_goal.status, GoalSynthesisStatus.READY)
        self.assertEqual(original_goal.semantic_sha256, renamed_goal.semantic_sha256)
        self.assertEqual(original_goal.proof_schema_id, renamed_goal.proof_schema_id)
        self.assertEqual(
            tuple(item.kind for item in original_goal.obligations),
            tuple(item.kind for item in renamed_goal.obligations),
        )

    def test_guard_reordering_does_not_change_goal(self) -> None:
        rule = _rule()
        reordered = replace(
            rule,
            parts=(rule.parts[1], rule.parts[0], rule.parts[2]),
            guards=tuple(reversed(rule.guards)),
            exits=tuple(reversed(rule.exits)),
        )

        original_goal = synthesize_proof_goal(
            lower_proof_effect_ir(normalize_rule(rule, _generic()))
        )
        reordered_goal = synthesize_proof_goal(
            lower_proof_effect_ir(normalize_rule(reordered, _generic()))
        )

        self.assertEqual(original_goal.semantic_sha256, reordered_goal.semantic_sha256)

    def test_unknown_leaf_still_gets_effect_derived_proof_plan(self) -> None:
        plan = build_proof_plan(_rule(), generic_evidence=_generic())

        self.assertEqual(plan.match_status, MatchStatus.UNSUPPORTED)
        self.assertIsNone(plan.template_id)
        self.assertIsNone(plan.extraction_adapter_id)
        self.assertIsNotNone(plan.goal_directed_proof)
        assert plan.goal_directed_proof is not None
        self.assertEqual(
            plan.goal_directed_proof.status,
            GoalSynthesisStatus.READY,
        )
        self.assertIn("guard-sufficiency", plan.obligations)
        self.assertIn("fast-generic-agreement", plan.obligations)
        self.assertIn("effect-free-deopt", plan.obligations)
        self.assertIn("conditional-dispatch-refinement", plan.obligations)

    def test_contract_binding_uses_semantic_schema_not_exact_id(self) -> None:
        goal = synthesize_proof_goal(
            lower_proof_effect_ir(normalize_rule(_rule(), _generic()))
        )
        first = ContractRequirement(
            contract_id="exact:first",
            source_contract="trusted:first",
            semantic_boundary="pure binary primitive",
            provenance="source A",
            exclusions=("allocation failure",),
            preconditions=(ContractPredicate("operand", "domain", "compact-int"),),
            postconditions=(ContractPredicate("result", "value", "addition"),),
        )
        alpha = replace(
            first,
            contract_id="exact:renamed",
            source_contract="trusted:renamed",
            provenance="source B",
            preconditions=(ContractPredicate("operand", "domain", "alpha-domain"),),
            postconditions=(ContractPredicate("result", "value", "alpha-op"),),
        )

        first_goal = bind_semantic_contracts(goal, (first,))
        alpha_goal = bind_semantic_contracts(goal, (alpha,))

        self.assertEqual(
            first_goal.semantic_contract_schema_ids,
            alpha_goal.semantic_contract_schema_ids,
        )
        self.assertEqual(first_goal.semantic_sha256, alpha_goal.semantic_sha256)

    def test_ambiguous_semantic_contract_schema_fails_closed(self) -> None:
        first = ContractRequirement(
            contract_id="exact:first",
            source_contract="trusted:first",
            semantic_boundary="primitive",
            provenance="source A",
            exclusions=(),
        )
        second = replace(
            first,
            contract_id="exact:second",
            source_contract="trusted:second",
            provenance="source B",
        )

        with self.assertRaisesRegex(ValueError, "ambiguous semantic contract"):
            select_contracts_by_semantic_schema((first, second))

    def test_unresolved_action_precondition_rejects_goal(self) -> None:
        nsir = normalize_rule(_rule(), _generic())
        precondition = replace(
            nsir.action,
            preconditions=(
                replace(
                    # Build the record through the normalized action type so
                    # this test follows schema changes automatically.
                    nsir.action.preconditions[0],
                    semantic_kind="unresolved",
                )
                if nsir.action.preconditions
                else NormalizedActionPrecondition(
                    predicate=None,
                    semantic_kind="unresolved",
                    stack_offsets=(),
                    physical_offsets=(),
                    condition="unknown(source)",
                ),
            ),
        )
        goal = synthesize_proof_goal(
            lower_proof_effect_ir(replace(nsir, action=precondition))
        )

        self.assertEqual(goal.status, GoalSynthesisStatus.REJECTED)
        self.assertIn("unresolved action-precondition semantics", goal.diagnostics)
        self.assertFalse(validate_goal(goal))

    def test_call_cache_action_preconditions_use_common_catalog(self) -> None:
        cases = (
            (
                "next_instr -> op . code == POP_TOP",
                "contract:producer-selector-invariant",
            ),
            (
                "( oparg & 1 ) == 0",
                "contract:producer-selector-invariant",
            ),
            (
                "type_version != 0",
                "contract:installed-callable-invariant",
            ),
            (
                "func_version != 0",
                "contract:installed-callable-invariant",
            ),
            (
                "Py_IS_TYPE ( getattribute , & PyFunction_Type )",
                "contract:installed-callable-invariant",
            ),
            (
                "code -> co_argcount == 2",
                "contract:installed-callable-invariant",
            ),
        )
        for condition, expected in cases:
            with self.subTest(condition=condition):
                semantic = classify_action_precondition(
                    NormalizedActionPrecondition(
                        predicate=None,
                        semantic_kind="unresolved",
                        stack_offsets=(),
                        physical_offsets=(),
                        condition=condition,
                    )
                )
                self.assertIsNotNone(semantic)
                assert semantic is not None
                self.assertEqual(semantic.effect_relation, expected)
                if condition != "( oparg & 1 ) == 0":
                    self.assertIsNone(
                        classify_action_precondition(
                            NormalizedActionPrecondition(
                                predicate=None,
                                semantic_kind="unresolved",
                                stack_offsets=(),
                                physical_offsets=(),
                                condition=condition + " MUTATED",
                            )
                        )
                    )

    def test_stale_predicate_semantic_binding_rejects_goal(self) -> None:
        rule = _rule()
        entry = PREDICATE_SEMANTIC_CATALOG.entry(
            "cpython.predicate.exact-compact-int.v1"
        )
        bound = replace(
            rule.guards[0],
            predicate_semantic_id=entry.entry_id,
            predicate_semantic_sha256=entry.semantic_sha256,
        )
        stale = replace(bound, predicate="PyTuple_Check")
        changed = replace(rule, guards=(stale, rule.guards[1]))
        goal = synthesize_proof_goal(
            lower_proof_effect_ir(normalize_rule(changed, _generic()))
        )

        self.assertEqual(goal.status, GoalSynthesisStatus.REJECTED)
        self.assertIn(
            "guard predicate semantic binding mismatch", goal.diagnostics
        )

    def test_proof_synthesis_has_no_leaf_dispatch_import(self) -> None:
        source = inspect.getsource(proof_synthesis)
        for forbidden in (
            "templates.registry",
            "from .registry",
            "from .matcher",
            "TEMPLATE_ROCQ_BACKENDS",
            "registered_extraction_adapters",
            "match_normalized_rule",
        ):
            self.assertNotIn(forbidden, source)


if __name__ == "__main__":
    unittest.main()
