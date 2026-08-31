from __future__ import annotations

from dataclasses import replace
import hashlib
import unittest

from tools.cpython_specialize.ir import (
    DeoptEdge,
    ExitCondition,
    FastAction,
    GuardAtom,
    RuntimeEffect,
    SourceRef,
    SpecializationRule,
    StackEffect,
    StackSlot,
    UopPart,
)
from tools.cpython_specialize.templates.source_rule_coherence import (
    source_rule_coherence_diagnostics,
)


class SourceRuleCoherenceTests(unittest.TestCase):
    def _rule(self) -> SpecializationRule:
        body = "{ ERROR_IF ( failed ) ; }"
        slot = StackSlot("value", "", False, True)
        action = UopPart(
            "uop",
            "_ACTION",
            10,
            (),
            StackEffect((slot,), (slot,)),
            (),
            hashlib.sha256(body.encode()).hexdigest(),
            body_text=body,
        )
        condition = "value == missing"
        exit = ExitCondition(
            "_GUARD", "EXIT_IF", condition, "specialization_guard", 9
        )
        guard = GuardAtom(
            "_GUARD", "EXIT_IF", condition, None, ("value",), (0,), ("0",), 9
        )
        return SpecializationRule(
            10,
            "RULE",
            1,
            "FAMILY",
            SourceRef("test", "commit", "source.c", 1),
            (action,),
            (exit,),
            (RuntimeEffect("_ACTION", "ERROR_IF", "failed", "python_exception", 10),),
            (guard,),
            FastAction("uop", "_ACTION", None, None, ("value",), ("value",), 10, body, "trusted:uop:_ACTION"),
            DeoptEdge("FAMILY", "guard"),
        )

    def test_redundant_source_projections_must_agree(self) -> None:
        rule = self._rule()
        self.assertEqual(source_rule_coherence_diagnostics(rule), ())
        self.assertIn(
            "fast-action body differs from its source-member witness",
            source_rule_coherence_diagnostics(
                replace(rule, fast_action=replace(rule.fast_action, body="{ changed ; }"))
            ),
        )
        self.assertIn(
            "guard projection differs from specialization exits",
            source_rule_coherence_diagnostics(
                replace(
                    rule,
                    guards=(replace(rule.guards[0], condition="value != missing"),),
                )
            ),
        )
        self.assertIn(
            "runtime-effect projection differs from source-member bodies",
            source_rule_coherence_diagnostics(
                replace(
                    rule,
                    runtime_effects=(
                        replace(rule.runtime_effects[0], classification="internal_only"),
                    ),
                )
            ),
        )

    def test_consistent_local_alpha_renaming_is_allowed(self) -> None:
        rule = self._rule()
        renamed_body = rule.fast_action.body.replace("failed", "renamed_failed")
        renamed = replace(
            rule,
            fast_action=replace(rule.fast_action, body=renamed_body),
            runtime_effects=(
                replace(rule.runtime_effects[0], condition="renamed_failed"),
            ),
        )
        self.assertEqual(source_rule_coherence_diagnostics(renamed), ())

    def test_helper_and_projection_removal_are_rejected(self) -> None:
        body = "{ ERROR_IF ( helper ( value ) ) ; }"
        rule = self._rule()
        part = replace(
            rule.parts[0],
            body_text=body,
            body_sha256=hashlib.sha256(body.encode()).hexdigest(),
        )
        sourced = replace(
            rule,
            parts=(part,),
            fast_action=replace(rule.fast_action, body=body),
            runtime_effects=(
                replace(rule.runtime_effects[0], condition="helper ( value )"),
            ),
        )
        changed_helper = replace(
            sourced,
            fast_action=replace(
                sourced.fast_action,
                body=sourced.fast_action.body.replace("helper", "changed_helper"),
            ),
        )
        self.assertIn(
            "fast-action body differs from its source-member witness",
            source_rule_coherence_diagnostics(changed_helper),
        )
        self.assertIn(
            "runtime-effect projection differs from source-member bodies",
            source_rule_coherence_diagnostics(
                replace(sourced, runtime_effects=())
            ),
        )

    def test_fast_action_stack_projection_must_match_source_members(self) -> None:
        rule = self._rule()
        self.assertIn(
            "fast-action stack projection differs from its source-member witness",
            source_rule_coherence_diagnostics(
                replace(
                    rule,
                    fast_action=replace(
                        rule.fast_action, inputs=("unexpected",)
                    ),
                )
            ),
        )

        macro = replace(
            rule,
            fast_action=replace(
                rule.fast_action,
                kind="macro",
                uop="macro:RULE",
                body=f"/* _ACTION */ {rule.fast_action.body}",
            ),
        )
        self.assertEqual(source_rule_coherence_diagnostics(macro), ())
        self.assertIn(
            "fast-action stack projection differs from its macro-member witnesses",
            source_rule_coherence_diagnostics(
                replace(
                    macro,
                    fast_action=replace(
                        macro.fast_action, outputs=("unexpected",)
                    ),
                )
            ),
        )


if __name__ == "__main__":
    unittest.main()
