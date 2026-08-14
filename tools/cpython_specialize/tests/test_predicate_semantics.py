from __future__ import annotations

from dataclasses import replace
import os
from pathlib import Path
import unittest

from tools.cpython_specialize.extractor import (
    analyze_cpython,
    extract_from_session,
)
from tools.cpython_specialize.installations import (
    build_installation_report,
    predicate_semantic_bindings_for_target,
)
from tools.cpython_specialize.predicate_semantics import (
    PREDICATE_SEMANTIC_CATALOG,
    PredicateSemanticCatalog,
    PredicateSemanticEntry,
    PredicateSemanticError,
    rule_predicate_semantic_bindings,
    scan_c_predicate_bindings,
)
from tools.cpython_specialize.rocq_codegen import (
    CodegenError,
    _catalog_rocq_predicate,
    _validate_compact_int_action_preconditions,
    _validate_installation,
)


class PredicateSemanticCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        repository = Path(__file__).resolve().parents[3]
        cls.cpython_root = Path(
            os.environ.get(
                "CPYTHON_ROOT", repository.parent / "cpython-callkw-315b4"
            )
        )
        if not cls.cpython_root.is_dir():
            raise unittest.SkipTest("pinned CPython checkout is unavailable")
        cls.session = analyze_cpython(cls.cpython_root)
        cls.installations = build_installation_report(cls.cpython_root)

    def test_float_predicate_has_one_meaning_in_all_three_contexts(self) -> None:
        rule = extract_from_session(self.session, "BINARY_OP_ADD_FLOAT")
        guard = next(
            item for item in rule.guards if item.predicate == "PyFloat_CheckExact"
        )
        assertion = next(
            item
            for item in rule.fast_action.preconditions
            if item.predicate == "PyFloat_CheckExact"
        )
        installation = next(
            item
            for item in predicate_semantic_bindings_for_target(
                self.installations, rule.name
            )
            if item.c_predicate == "PyFloat_CheckExact"
        )
        self.assertEqual(
            {
                guard.predicate_semantic_id,
                assertion.predicate_semantic_id,
                installation.entry_id,
            },
            {"cpython.predicate.exact-float.v1"},
        )
        self.assertEqual(
            {
                guard.predicate_semantic_sha256,
                assertion.predicate_semantic_sha256,
                installation.semantic_sha256,
            },
            {
                PREDICATE_SEMANTIC_CATALOG.entry(
                    "cpython.predicate.exact-float.v1"
                ).semantic_sha256
            },
        )

    def test_conflicting_entry_and_arity_fail_closed(self) -> None:
        entry = PREDICATE_SEMANTIC_CATALOG.entry(
            "cpython.predicate.exact-int.v1"
        )
        with self.assertRaisesRegex(PredicateSemanticError, "conflicting"):
            PredicateSemanticCatalog(
                (
                    entry,
                    replace(entry, entry_id="conflict", rocq_predicate="other"),
                )
            )
        with self.assertRaisesRegex(PredicateSemanticError, "arity mismatch"):
            scan_c_predicate_bindings(
                "PyLong_CheckExact(lhs, rhs)",
                source_context="installation",
            )

    def test_bad_context_and_stack_binding_fail_closed(self) -> None:
        with self.assertRaisesRegex(PredicateSemanticError, "not registered"):
            PREDICATE_SEMANTIC_CATALOG.resolve(
                "_PyLong_BothAreCompact", 2, "installation"
            )
        with self.assertRaisesRegex(PredicateSemanticError, "physical stack"):
            PREDICATE_SEMANTIC_CATALOG.bind(
                predicate="PyLong_CheckExact",
                arity=1,
                source_context="guard",
                operands=("value",),
                logical_bindings=("value",),
                physical_bindings=(),
            )

    def test_exact_dict_guard_allows_contextual_non_stack_binding(self) -> None:
        binding = PREDICATE_SEMANTIC_CATALOG.bind(
            predicate="PyDict_CheckExact",
            arity=1,
            source_context="guard",
            operands=("dict",),
            logical_bindings=("dict",),
            physical_bindings=(),
        )
        self.assertIsNotNone(binding)
        self.assertEqual(binding.entry_id, "cpython.predicate.exact-dict.v1")
        with self.assertRaisesRegex(PredicateSemanticError, "physical stack"):
            PREDICATE_SEMANTIC_CATALOG.bind(
                predicate="PyLong_CheckExact",
                arity=1,
                source_context="guard",
                operands=("value",),
                logical_bindings=("value",),
                physical_bindings=(),
            )

    def test_managed_dict_assert_tracks_owner_stack_provenance(self) -> None:
        for target in ("LOAD_ATTR_WITH_HINT", "STORE_ATTR_WITH_HINT"):
            rule = extract_from_session(self.session, target)
            precondition = next(
                item
                for item in rule.fast_action.preconditions
                if item.predicate == "PyDict_CheckExact"
            )
            self.assertEqual(
                precondition.predicate_semantic_id,
                "cpython.predicate.exact-dict.v1",
            )
            self.assertEqual(precondition.stack_operands, ("owner",))
            self.assertEqual(precondition.stack_offsets, (0,))
            self.assertEqual(precondition.stack_offset_expressions, ("0",))

    def test_guard_footprint_is_distinct_from_predicate_dataflow(self) -> None:
        rule = extract_from_session(self.session, "CALL_BOUND_METHOD_EXACT_ARGS")
        guard = next(
            item
            for item in rule.guards
            if item.condition == "! PyStackRef_IsNull ( null )"
        )
        self.assertEqual(
            guard.stack_offset_expressions, ("oparg + 1", "oparg")
        )
        self.assertEqual(guard.predicate_operands, ("null",))
        self.assertEqual(guard.predicate_logical_bindings, ("null",))
        self.assertEqual(guard.predicate_physical_bindings, ("oparg",))

    def test_compound_predicate_head_is_not_a_catalog_binding(self) -> None:
        if "BINARY_OP_SUBSCR_DICT" not in self.session.analysis.instructions:
            self.skipTest("compound dict subscript guard is unavailable")
        rule = extract_from_session(self.session, "BINARY_OP_SUBSCR_DICT")
        guards = tuple(
            item for item in rule.guards if "tp_as_mapping" in item.condition
        )
        if not guards:
            self.skipTest("compound dict subscript guard is unavailable")
        guard = guards[0]
        self.assertEqual(guard.predicate, "Py_TYPE")
        self.assertEqual(guard.predicate_operands, ())
        self.assertEqual(guard.predicate_logical_bindings, ())
        self.assertEqual(guard.predicate_physical_bindings, ())
        self.assertIsNone(guard.predicate_semantic_id)
        self.assertIsNone(guard.predicate_semantic_sha256)

    def test_guard_predicate_delete_name_and_binding_mutations_fail(self) -> None:
        rule = extract_from_session(self.session, "BINARY_OP_ADD_INT")
        guard = rule.guards[0]
        with self.assertRaisesRegex(CodegenError, "unresolved"):
            _catalog_rocq_predicate(
                replace(
                    guard,
                    predicate=None,
                    predicate_semantic_id=None,
                    predicate_semantic_sha256=None,
                )
            )
        with self.assertRaisesRegex(CodegenError, "unresolved"):
            _catalog_rocq_predicate(replace(guard, predicate="RenamedPredicate"))
        with self.assertRaisesRegex(
            PredicateSemanticError, "physical stack binding"
        ):
            rule_predicate_semantic_bindings(
                replace(
                    rule,
                    guards=(
                        replace(guard, predicate_physical_bindings=()),
                        *rule.guards[1:],
                    ),
                )
            )

    def test_action_predicate_delete_name_arity_and_binding_mutations_fail(self) -> None:
        rule = extract_from_session(self.session, "BINARY_OP_ADD_INT")
        preconditions = list(rule.fast_action.preconditions)
        for changed in (
            preconditions[1:],
            [replace(preconditions[0], predicate="RenamedPredicate"), *preconditions[1:]],
            [
                replace(
                    preconditions[0],
                    operands=("left_o", "right_o"),
                    stack_operands=("left", "right"),
                    stack_offsets=(1, 0),
                    stack_offset_expressions=("1", "0"),
                ),
                *preconditions[1:],
            ],
            [
                replace(
                    preconditions[0],
                    stack_offsets=(0,),
                    stack_offset_expressions=("0",),
                ),
                *preconditions[1:],
            ],
        ):
            with self.subTest(changed=changed[0].condition):
                with self.assertRaises((CodegenError, PredicateSemanticError)):
                    _validate_compact_int_action_preconditions(
                        replace(
                            rule,
                            fast_action=replace(
                                rule.fast_action,
                                preconditions=tuple(changed),
                            ),
                        )
                    )

    def test_installation_binding_delete_and_corruption_fail_closed(self) -> None:
        rule = extract_from_session(self.session, "BINARY_OP_ADD_INT")
        site_index = next(
            index
            for index, site in enumerate(self.installations.sites)
            if rule.name in site.target_candidates
        )
        site = self.installations.sites[site_index]
        deleted = replace(
            site,
            lexical_predicate_semantics=(),
            target_provenance=tuple(
                replace(
                    path,
                    branch_facts=tuple(
                        replace(fact, predicate_semantics=())
                        for fact in path.branch_facts
                    ),
                )
                for path in site.target_provenance
            ),
        )
        sites = list(self.installations.sites)
        sites[site_index] = deleted
        with self.assertRaisesRegex(CodegenError, "lacks catalog binding"):
            _validate_installation(
                rule, replace(self.installations, sites=tuple(sites))
            )

        binding = site.lexical_predicate_semantics[0]
        corrupted = replace(
            site,
            lexical_predicate_semantics=(
                replace(binding, semantic_sha256="0" * 64),
                *site.lexical_predicate_semantics[1:],
            ),
        )
        sites[site_index] = corrupted
        with self.assertRaisesRegex(CodegenError, "binding drift"):
            _validate_installation(
                rule, replace(self.installations, sites=tuple(sites))
            )


if __name__ == "__main__":
    unittest.main()
