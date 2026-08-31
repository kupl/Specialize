from __future__ import annotations

import ast
from dataclasses import replace
from hashlib import sha256
import inspect
import os
from pathlib import Path
import unittest

from tools.cpython_specialize.effect_ir import EffectKind
from tools.cpython_specialize.extractor import analyze_cpython, extract_from_session
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.ir import RuntimeEffect, UopPart
from tools.cpython_specialize.predicate_semantics import PREDICATE_SEMANTIC_CATALOG
from tools.cpython_specialize.templates import (
    MatchStatus,
    build_proof_plan,
    instantiate_rocq,
    mark_positive_binding_validated,
    match_rule,
    normalize_rule,
    truthiness_evidence,
)
from tools.cpython_specialize.templates.evidence import TruthinessEvidence
from tools.cpython_specialize.templates.families import truthiness
from tools.cpython_specialize.templates.proof_effect_lowering import (
    lower_proof_effect_ir,
)
from tools.cpython_specialize.templates.proof_synthesis import (
    synthesize_proof_goal,
)


class TruthinessCompositionTests(unittest.TestCase):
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
        cls.rule = extract_from_session(cls.session, "TO_BOOL_INT")
        cls.evidence = truthiness_evidence(cls.rule, cls.installations)

    @staticmethod
    def _exact_int_retaining_rule(rule):
        exact = PREDICATE_SEMANTIC_CATALOG.entry(
            "cpython.predicate.exact-int.v1"
        )
        guard = replace(
            rule.guards[0],
            predicate=exact.c_predicate,
            condition="! PyLong_CheckExact ( value_o )",
            predicate_semantic_id=exact.entry_id,
            predicate_semantic_sha256=exact.semantic_sha256,
        )
        exits = tuple(
            replace(exit_condition, condition=guard.condition)
            if exit_condition.uop == guard.uop
            else exit_condition
            for exit_condition in rule.exits
        )
        parts = []
        for part in rule.parts:
            if not isinstance(part, UopPart) or part.name != guard.uop:
                parts.append(part)
                continue
            body = part.body_text.replace(
                "_PyLong_CheckExactAndCompact", "PyLong_CheckExact"
            )
            parts.append(replace(
                part,
                body_text=body,
                body_sha256=sha256(body.encode()).hexdigest(),
            ))
        return replace(
            rule, guards=(guard,), exits=exits, parts=tuple(parts)
        )

    def test_exact_int_retained_input_cleanup_composes_without_variant(self) -> None:
        rule = self._exact_int_retaining_rule(self.rule)
        result = match_rule(rule, truth_evidence=self.evidence)

        self.assertIs(result.status, MatchStatus.UNIQUE)
        bindings = dict(result.bindings)
        self.assertEqual(bindings["truth_kind"], "KIntExact")
        self.assertEqual(
            bindings["truth_stack_protocol"], "retained-input-then-pop"
        )

        ir = lower_proof_effect_ir(
            normalize_rule(rule, truth_evidence=self.evidence)
        )
        kinds = {effect.kind for effect in ir.effects}
        self.assertTrue(
            {
                EffectKind.GUARD_PREDICATE,
                EffectKind.SEMANTIC_PRIMITIVE,
                EffectKind.CLEANUP_TRANSITION,
                EffectKind.STACK_PROTOCOL,
                EffectKind.GUARD_PREFIX,
                EffectKind.INSTALLER_PROTOCOL,
                EffectKind.DEOPT,
            }.issubset(kinds)
        )
        stack = next(
            effect
            for effect in ir.effects
            if effect.kind is EffectKind.STACK_PROTOCOL
        )
        self.assertEqual(stack.relation, "replace-one-with-one")
        self.assertEqual(stack.value, "retained-input-then-pop")
        goal = synthesize_proof_goal(ir)
        self.assertIn(
            "stack-transition-safety",
            tuple(item.kind for item in goal.obligations),
        )

        generated = instantiate_rocq(rule, truth_evidence=self.evidence)
        self.assertIn(
            "extracted_stack_protocol : truth_stack_protocol :=\n"
            "    TruthRetainedInputThenPop",
            generated,
        )
        self.assertIn("extracted_stack_protocol_sound", generated)
        self.assertIn("dispatch_with_stack", generated)

    def test_cleanup_and_action_stack_mutations_fail_closed(self) -> None:
        rule = self._exact_int_retaining_rule(self.rule)
        nsir = normalize_rule(rule, truth_evidence=self.evidence)
        cleanup_index = next(
            index
            for index, part in enumerate(nsir.parts)
            if part.role == "cleanup-pop"
        )
        action_index = next(
            index
            for index, part in enumerate(nsir.parts)
            if part.role == "action"
        )
        cleanup = rule.parts[cleanup_index]

        deleted = replace(
            rule,
            parts=rule.parts[:cleanup_index] + rule.parts[cleanup_index + 1 :],
        )
        duplicated = replace(rule, parts=rule.parts + (cleanup,))
        reordered_parts = list(rule.parts)
        reordered_parts.pop(cleanup_index)
        reordered_parts.insert(action_index, cleanup)
        reordered = replace(rule, parts=tuple(reordered_parts))
        changed_action_stack = replace(
            rule,
            fast_action=replace(
                rule.fast_action,
                outputs=rule.fast_action.outputs + ("unexpected",),
            ),
        )
        for changed in (
            deleted,
            duplicated,
            reordered,
            changed_action_stack,
        ):
            with self.subTest(mutation=changed):
                self.assertIs(
                    match_rule(changed, truth_evidence=self.evidence).status,
                    MatchStatus.UNSUPPORTED,
                )

    def test_semantic_installer_and_observation_mutations_fail_closed(self) -> None:
        rule = self._exact_int_retaining_rule(self.rule)
        list_entry = PREDICATE_SEMANTIC_CATALOG.entry(
            "cpython.predicate.exact-list.v1"
        )
        wrong_guard = replace(
            rule,
            guards=(
                replace(
                    rule.guards[0],
                    predicate=list_entry.c_predicate,
                    condition="!PyList_CheckExact(value)",
                    predicate_semantic_id=list_entry.entry_id,
                    predicate_semantic_sha256=list_entry.semantic_sha256,
                ),
            ),
        )
        changed_action = replace(
            rule,
            fast_action=replace(
                rule.fast_action,
                body=rule.fast_action.body.replace(
                    "_PyLong_IsZero", "_PyLong_IsPositive"
                ),
            ),
        )
        observable = replace(
            rule,
            runtime_effects=rule.runtime_effects
            + (
                RuntimeEffect(
                    uop=rule.fast_action.uop,
                    primitive="ERROR_IF",
                    condition="observable_mutation",
                    classification="python_exception",
                    source_line=rule.fast_action.source_line,
                ),
            ),
        )
        for changed in (wrong_guard, changed_action, observable):
            self.assertIs(
                match_rule(changed, truth_evidence=self.evidence).status,
                MatchStatus.UNSUPPORTED,
            )

        string_entry = PREDICATE_SEMANTIC_CATALOG.entry(
            "cpython.predicate.exact-string.v1"
        )
        wrong_installation = TruthinessEvidence(
            value_domain=string_entry.semantic_kind,
            selector_predicate=string_entry.c_predicate,
            installation_locations=self.evidence.installation_locations,
            provenance=("synthetic incompatible installer",),
            selector_semantic_id=string_entry.entry_id,
            selector_semantic_sha256=string_entry.semantic_sha256,
        )
        self.assertIs(
            match_rule(rule, truth_evidence=wrong_installation).status,
            MatchStatus.UNSUPPORTED,
        )

        stale_installation_contract = replace(
            self.evidence,
            selector_semantic_sha256="0" * 64,
        )
        self.assertIs(
            match_rule(
                rule,
                truth_evidence=stale_installation_contract,
            ).status,
            MatchStatus.UNSUPPORTED,
        )

    def test_uop_alpha_renaming_preserves_effect_ir_and_proof_plan(self) -> None:
        rule = self._exact_int_retaining_rule(self.rule)
        uop_names = {
            part.name for part in rule.parts if isinstance(part, UopPart)
        }
        mapping = {
            name: f"_ALPHA_TRUTH_{index}"
            for index, name in enumerate(sorted(uop_names))
        }
        action_name = mapping[rule.fast_action.uop]
        trusted = rule.fast_action.trusted_contract
        if trusted == f"trusted:uop:{rule.fast_action.uop}":
            trusted = f"trusted:uop:{action_name}"
        renamed = replace(
            rule,
            name="ALPHA_TRUTHINESS",
            opcode=65530,
            parts=tuple(
                replace(part, name=mapping[part.name])
                if isinstance(part, UopPart)
                else part
                for part in rule.parts
            ),
            guards=tuple(
                replace(guard, uop=mapping[guard.uop])
                for guard in rule.guards
            ),
            exits=tuple(
                replace(exit, uop=mapping[exit.uop]) for exit in rule.exits
            ),
            fast_action=replace(
                rule.fast_action,
                uop=action_name,
                trusted_contract=trusted,
            ),
        )

        first = normalize_rule(rule, truth_evidence=self.evidence)
        second = normalize_rule(renamed, truth_evidence=self.evidence)
        self.assertEqual(first.fingerprint(), second.fingerprint())
        first_ir = lower_proof_effect_ir(first)
        second_ir = lower_proof_effect_ir(second)
        self.assertEqual(first_ir.to_dict(), second_ir.to_dict())
        self.assertEqual(
            synthesize_proof_goal(first_ir).semantic_sha256,
            synthesize_proof_goal(second_ir).semantic_sha256,
        )

    def test_positive_binding_covers_component_and_contract_hashes(self) -> None:
        plan = build_proof_plan(self.rule, truth_evidence=self.evidence)
        generated = instantiate_rocq(
            self.rule,
            truth_evidence=self.evidence,
            fact_provenance_sha256=plan.fact_provenance_sha256,
        )
        validated = mark_positive_binding_validated(plan, generated)
        self.assertEqual(
            validated.positive_binding_validation_status, "passed"
        )
        self.assertTrue(dict(plan.template_bindings)["truth_component_sha256"])
        self.assertTrue(plan.contracts)
        self.assertIn("proof-goal-sha256", generated)

    def test_matcher_has_no_opcode_uop_or_complete_tuple_dispatch(self) -> None:
        source = inspect.getsource(truthiness)
        tree = ast.parse(source)
        selected_attributes = {
            node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)
        }
        self.assertFalse({"opcode", "uop"} & selected_attributes)
        for forbidden in (
            "TO_BOOL_INT",
            "_GUARD_TOS_EXACT_INT",
            "_POP_TOP_INT",
            "TRUTHINESS_VARIANTS",
            "TruthinessVariantSpec",
            "expected_parts",
        ):
            self.assertNotIn(forbidden, source)


if __name__ == "__main__":
    unittest.main()
