from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import unittest

from tools.cpython_specialize.extractor import (
    analyze_cpython,
    extract_from_session,
)
from tools.cpython_specialize.generic_path_ir import (
    extract_always_true_guard_directed_generic_path,
    extract_truthiness_guard_directed_generic_path,
)
from tools.cpython_specialize.guarded_observation_ir import (
    GuardedObservationLoweringError,
    lower_guarded_unary_observation,
)
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.ir import UopPart
from tools.cpython_specialize.templates.evidence import (
    always_true_construction_evidence,
    truthiness_evidence,
)
from tools.cpython_specialize.to_bool_construction import (
    build_to_bool_always_true_construction_report,
)


class GuardedUnaryObservationIRTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        project = Path(__file__).resolve().parents[3]
        cls.cpython = project.parent / "cpython-3.15.0b4"
        if not cls.cpython.is_dir():
            raise unittest.SkipTest("clean CPython 3.16 checkout is unavailable")
        cls.session = analyze_cpython(cls.cpython)
        cls.installations = build_installation_report(cls.cpython)

    def _lower(self, name: str):
        rule = extract_from_session(self.session, name)
        truth = truthiness_evidence(rule, self.installations)
        path = extract_truthiness_guard_directed_generic_path(
            rule,
            self.cpython,
            truth,
            defer_action_agreement_to_c=True,
        )
        return rule, truth, path, lower_guarded_unary_observation(
            rule, self.cpython, path
        )

    def test_bool_int_and_none_share_one_name_independent_grammar(self) -> None:
        bool_rule, _truth, bool_path, boolean = self._lower("TO_BOOL_BOOL")
        int_rule, _truth, int_path, integer = self._lower("TO_BOOL_INT")
        none_rule, _truth, none_path, none = self._lower("TO_BOOL_NONE")
        self.assertEqual(bool_path.semantic_frontier, ())
        self.assertEqual(int_path.semantic_frontier, ())
        self.assertEqual(none_path.semantic_frontier, ())
        self.assertEqual(boolean.grammar_id, integer.grammar_id)
        self.assertEqual(integer.grammar_id, none.grammar_id)
        self.assertEqual(
            boolean.canonical_term.kind,
            "guard-domain-bool-projection",
        )
        self.assertEqual(
            boolean.canonical_term.projection_domain, "exact-bool"
        )
        self.assertEqual(integer.canonical_term.kind, "opaque-predicate-bool")
        self.assertEqual(
            integer.canonical_term.predicate_polarity, "negated"
        )
        self.assertEqual(none.canonical_term.kind, "constant-bool")
        self.assertIs(none.canonical_term.constant_value, False)

        # Opcode identity is provenance only.  The typed grammar consumes the
        # guard/action/path structure and therefore survives alpha-renaming.
        renamed = replace(int_rule, name="RENAMED_TRUTH_RULE")
        renamed_ir = lower_guarded_unary_observation(
            renamed, self.cpython, int_path
        )
        self.assertEqual(
            renamed_ir.semantic_sha256, integer.semantic_sha256
        )
        self.assertEqual(renamed_ir.provenance_rule, "RENAMED_TRUTH_RULE")
        self.assertEqual(none_rule.family, int_rule.family)
        self.assertEqual(bool_rule.family, int_rule.family)

    def test_reviewed_agreement_frontier_is_not_accepted(self) -> None:
        rule = extract_from_session(self.session, "TO_BOOL_INT")
        truth = truthiness_evidence(rule, self.installations)
        legacy = extract_truthiness_guard_directed_generic_path(
            rule, self.cpython, truth
        )
        self.assertTrue(legacy.semantic_frontier)
        with self.assertRaisesRegex(
            GuardedObservationLoweringError,
            "not a deferred guard-selected unary observation",
        ):
            lower_guarded_unary_observation(rule, self.cpython, legacy)

    def test_list_lowers_through_a_natural_measure_capability(self) -> None:
        _rule, _truth, _path, observation = self._lower("TO_BOOL_LIST")
        invariant = observation.representation_invariant
        self.assertIsNotNone(invariant)
        invariant.validate()
        self.assertEqual(invariant.kind, "measure-nonnegative")
        self.assertEqual(invariant.guard_domain, "exact-list")
        self.assertEqual(
            observation.canonical_term.kind, "natural-measure-bool"
        )
        self.assertEqual(
            observation.canonical_term.projection_domain, "exact-list"
        )
        self.assertRegex(invariant.semantic_sha256, r"[0-9a-f]{64}")
        self.assertRegex(invariant.binding_sha256, r"[0-9a-f]{64}")

    def test_string_lowers_through_singleton_measure_capability(self) -> None:
        _rule, _truth, _path, observation = self._lower("TO_BOOL_STR")
        invariant = observation.representation_invariant
        self.assertIsNotNone(invariant)
        invariant.validate()
        self.assertEqual(invariant.kind, "singleton-iff-zero-measure")
        self.assertEqual(invariant.guard_domain, "exact-string")
        self.assertEqual(
            observation.canonical_term.kind, "singleton-measure-bool"
        )
        self.assertEqual(
            observation.canonical_term.projection_domain, "exact-string"
        )

    def test_always_true_separates_action_agreement_from_stateful_frontier(
        self,
    ) -> None:
        for cpython in (
            self.cpython,
            self.cpython.parent / "cpython-fresh-3.14-8ece4da",
        ):
            if not cpython.is_dir():
                continue
            with self.subTest(cpython=cpython.name):
                session = analyze_cpython(cpython)
                rule = extract_from_session(session, "TO_BOOL_ALWAYS_TRUE")
                report = build_to_bool_always_true_construction_report(
                    cpython
                )
                construction = always_true_construction_evidence(
                    rule, report
                )
                path = extract_always_true_guard_directed_generic_path(
                    rule, cpython, construction
                )
                observation = lower_guarded_unary_observation(
                    rule, cpython, path
                )
                self.assertEqual(
                    observation.canonical_term.kind, "constant-bool"
                )
                self.assertIs(
                    observation.canonical_term.constant_value, True
                )
                self.assertEqual(
                    observation.guard_domain,
                    "to-bool-always-true-construction",
                )
                self.assertEqual(
                    len(observation.context_frontier_bindings), 1
                )
                self.assertIn(
                    "type-version tags preserve absence",
                    observation.context_frontier_bindings[0][1],
                )
                self.assertGreaterEqual(
                    len(observation.fast_source_bindings), 2
                )

    def test_314_if_else_actions_use_the_same_term_grammar(self) -> None:
        cpython = self.cpython.parent / "cpython-fresh-3.14-8ece4da"
        if not cpython.is_dir():
            self.skipTest("clean CPython 3.14 checkout is unavailable")
        session = analyze_cpython(cpython)
        installations = build_installation_report(cpython)
        expected = {
            "TO_BOOL_BOOL": "guard-domain-bool-projection",
            "TO_BOOL_INT": "opaque-predicate-bool",
            "TO_BOOL_LIST": "natural-measure-bool",
            "TO_BOOL_NONE": "constant-bool",
            "TO_BOOL_STR": "singleton-measure-bool",
        }
        for name, term_kind in expected.items():
            with self.subTest(name=name):
                rule = extract_from_session(session, name)
                truth = truthiness_evidence(rule, installations)
                path = extract_truthiness_guard_directed_generic_path(
                    rule,
                    cpython,
                    truth,
                    defer_action_agreement_to_c=True,
                )
                observation = lower_guarded_unary_observation(
                    rule, cpython, path
                )
                self.assertEqual(observation.grammar_id, (
                    "guarded-unary-observation.boolean-term.v5"
                ))
                self.assertEqual(observation.canonical_term.kind, term_kind)

    def test_fast_generic_predicate_disagreement_fails_closed(self) -> None:
        rule, _truth, path, _observation = self._lower("TO_BOOL_INT")
        changed_body = rule.fast_action.body.replace(
            "_PyLong_IsZero", "_PyLong_IsNegative"
        )
        changed_hash = sha256(changed_body.encode()).hexdigest()
        changed_parts = tuple(
            replace(
                part,
                body_text=changed_body,
                body_sha256=changed_hash,
            )
            if isinstance(part, UopPart)
            and part.name == rule.fast_action.uop
            else part
            for part in rule.parts
        )
        changed = replace(
            rule,
            parts=changed_parts,
            fast_action=replace(rule.fast_action, body=changed_body),
        )
        with self.assertRaisesRegex(
            GuardedObservationLoweringError,
            "do not share one source leaf",
        ):
            lower_guarded_unary_observation(changed, self.cpython, path)

    def test_selected_source_content_drift_fails_closed(self) -> None:
        rule, _truth, path, _observation = self._lower("TO_BOOL_NONE")
        first = path.steps[0]
        changed_span = replace(first.source_span, content_sha256="0" * 64)
        changed_path = replace(
            path,
            steps=(replace(first, source_span=changed_span), *path.steps[1:]),
        )
        with self.assertRaisesRegex(
            GuardedObservationLoweringError, "source span is stale"
        ):
            lower_guarded_unary_observation(
                rule, self.cpython, changed_path
            )


if __name__ == "__main__":
    unittest.main()
