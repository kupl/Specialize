from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.cpython_specialize.extractor import analyze_cpython_source_file
from tools.cpython_specialize.source_effect_ir import (
    AtomicContract,
    CapabilityQuery,
    GuardSelectedBranchQuery,
    ProofCapabilityQuery,
    SourceCallGraphEdge,
    SourceEffectError,
    SourceEffectIndex,
    SourceSpan,
    extend_source_primitive_catalog,
)
from tools.cpython_specialize.reviewed_atomic_catalog import (
    DEFAULT_ATOMIC_CONTRACT_CATALOG,
)


class SourceEffectIRTests(unittest.TestCase):
    def _index(
        self,
        source: str,
        *,
        source_contracts: dict[str, AtomicContract] | None = None,
    ) -> SourceEffectIndex:
        # Use the checkout selected by the normal CPYTHON_ROOT test contract
        # for its cases-generator lexer, while indexing a temporary C file.
        import os

        cpython_root = Path(os.environ["CPYTHON_ROOT"]).resolve()
        session = analyze_cpython_source_file(
            cpython_root, cpython_root / "Python" / "bytecodes.c"
        )
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "probe.c"
        path.write_text(source)
        catalog = (
            DEFAULT_ATOMIC_CONTRACT_CATALOG
            if source_contracts is None
            else extend_source_primitive_catalog(source_contracts)
        )
        # The index requires paths relative to its root.
        return SourceEffectIndex.build(
            Path(temporary.name),
            session.analyzer.lexer,
            ("probe.c",),
            atomic_contract_catalog=catalog,
        )

    @staticmethod
    def _membership_contracts(
        *,
        generic: str = "generic_dispatch",
        provider: str = "direct_provider",
    ) -> dict[str, AtomicContract]:
        return {
            generic: AtomicContract(
                "generic-membership-dispatch",
                "protocol-dispatch",
                True,
                "test-reviewed generic membership dispatch",
            ),
            provider: AtomicContract(
                "dict-membership",
                "membership-operation",
                True,
                "test-reviewed dictionary membership",
            ),
            "fallback": AtomicContract(
                "iterator-membership-fallback",
                "protocol-dispatch",
                True,
                "test-reviewed iterator fallback",
            ),
        }

    @staticmethod
    def _membership_source(
        *,
        generic: str = "generic_dispatch",
        provider: str = "direct_provider",
        table: str = "sequence_table",
        first_type: str = "first_type",
        second_type: str = "second_type",
        slot_field: str = "sq_contains",
        second_consumer: bool = True,
    ) -> str:
        extra_consumer = (
            f"static TypeObject {second_type} = "
            f"{{ .tp_as_sequence = &{table} }};"
            if second_consumer
            else ""
        )
        return f"""
            typedef int (*containsproc)(void *, void *);
            typedef struct {{
                containsproc sq_contains;
            }} SequenceMethods;
            typedef struct {{
                SequenceMethods *tp_as_sequence;
            }} TypeObject;

            static int {provider}(void *object, void *key) {{
                return object != key;
            }}
            static int fallback(void *object, void *key) {{
                return object == key;
            }}
            static int {generic}(TypeObject *type, void *object, void *key) {{
                SequenceMethods *protocol = type->tp_as_sequence;
                if (protocol != 0 && protocol->sq_contains != 0) {{
                    return (*protocol->sq_contains)(object, key);
                }}
                return fallback(object, key);
            }}

            static SequenceMethods {table} = {{
                .{slot_field} = {provider},
            }};
            static TypeObject {first_type} = {{
                .tp_as_sequence = &{table},
            }};
            {extra_consumer}
        """

    def test_protocol_slot_binding_is_alpha_rename_invariant(self) -> None:
        first = self._index(
            self._membership_source(),
            source_contracts=self._membership_contracts(),
        )
        second = self._index(
            self._membership_source(
                generic="renamed_dispatch",
                provider="renamed_provider",
                table="renamed_table",
                first_type="renamed_first",
                second_type="renamed_second",
            ),
            source_contracts=self._membership_contracts(
                generic="renamed_dispatch",
                provider="renamed_provider",
            ),
        )
        left = first.protocol_slot_resolution("dict-membership").binding
        right = second.protocol_slot_resolution("dict-membership").binding
        self.assertEqual(
            left.source_effect_semantic_hash,
            right.source_effect_semantic_hash,
        )
        self.assertEqual(left.atomic_contract_hash, right.atomic_contract_hash)
        self.assertEqual(
            left.interprocedural_binding_hash,
            right.interprocedural_binding_hash,
        )
        self.assertNotEqual(left.source_content_hash, right.source_content_hash)

    def test_designated_dispatch_array_is_indexed_as_bindings(self) -> None:
        index = self._index(
            """
            typedef void *(*binaryfunc)(void *, void *);
            void *first(void *left, void *right) { return left; }
            void *second(void *left, void *right) { return right; }
            const binaryfunc dispatch[] = {
                [SELECT_FIRST] = first,
                [SELECT_SECOND] = second,
            };
            """
        )
        regions = tuple(
            region
            for region in index.regions
            if region.region_kind == "initializer"
            and region.provenance_name == "dispatch"
        )
        self.assertEqual(len(regions), 1)
        self.assertEqual(
            tuple(
                (effect.subject, effect.value)
                for effect in regions[0].effects_of("bind")
            ),
            (
                ("SELECT_FIRST", "first"),
                ("SELECT_SECOND", "second"),
            ),
        )

    def test_designated_initializer_keeps_complete_value_expression(
        self,
    ) -> None:
        index = self._index(
            """
            typedef struct { unsigned long tp_flags; } RuntimeType;
            enum { FEATURE_A = 1, FEATURE_B = 2 };
            RuntimeType exact_type = {
                .tp_flags = FEATURE_A | (1UL << 7) | FEATURE_B,
            };
            """
        )
        regions = tuple(
            region
            for region in index.regions
            if region.region_kind == "initializer"
            and region.provenance_name == "exact_type"
        )
        self.assertEqual(len(regions), 1)
        bindings = regions[0].effects_of("bind")
        self.assertEqual(len(bindings), 1)
        self.assertEqual(bindings[0].subject, "tp_flags")
        self.assertEqual(bindings[0].arguments[0], "RuntimeType")
        self.assertEqual(
            bindings[0].arguments[1].replace(" ", ""),
            "FEATURE_A|(1UL<<7)|FEATURE_B",
        )

    def test_function_pointer_member_uses_declarator_name_in_layout(
        self,
    ) -> None:
        index = self._index(
            """
            typedef struct {
                void *ctx;
                void (*release)(void *ctx, void *value);
            } CallbackRecord;
            void callback(void *ctx, void *value) {}
            CallbackRecord callbacks = { 0, callback };
            """
        )
        regions = tuple(
            region
            for region in index.regions
            if region.region_kind == "initializer"
            and region.provenance_name == "callbacks"
        )
        self.assertEqual(len(regions), 1)
        self.assertEqual(
            tuple(
                effect.subject for effect in regions[0].effects_of("bind")
            ),
            ("release",),
        )

    def test_protocol_slot_field_mutation_fails_closed(self) -> None:
        index = self._index(
            self._membership_source(slot_field="sq_other"),
            source_contracts=self._membership_contracts(),
        )
        with self.assertRaises(SourceEffectError):
            index.protocol_slot_resolution("dict-membership")

    def test_protocol_slot_missing_consumer_fails_closed(self) -> None:
        source = self._membership_source(second_consumer=False).replace(
            ".tp_as_sequence = &sequence_table,", ".unrelated = &sequence_table,"
        )
        index = self._index(
            source,
            source_contracts=self._membership_contracts(),
        )
        with self.assertRaises(SourceEffectError):
            index.protocol_slot_resolution("dict-membership")

    def test_protocol_slot_non_equivalent_candidates_are_ambiguous(self) -> None:
        source = self._membership_source() + """
            static int second_provider(void *object, void *key) {
                return object != key;
            }
            static SequenceMethods second_table = {
                .sq_contains = second_provider,
            };
            static TypeObject third_type = {
                .tp_as_sequence = &second_table,
            };
        """
        contracts = self._membership_contracts()
        contracts["second_provider"] = contracts["direct_provider"]
        index = self._index(source, source_contracts=contracts)
        with self.assertRaises(SourceEffectError):
            index.protocol_slot_resolution("dict-membership")

    def test_embedded_backtick_literal_is_masked_without_skipping_file(self) -> None:
        index = self._index(
            """
            EMBEDDED_SCRIPT({
                value = `runtime ${process.versions.runtime}`;
            })
            static void provider(_Py_CODEUNIT *instr) {
                choose_opcode(instr, TARGET_AFTER_EMBEDDED_SCRIPT);
            }
            """
        )
        region = index.installing("TARGET_AFTER_EMBEDDED_SCRIPT")
        self.assertEqual(region.provenance_name, "provider")
        self.assertTrue(region.semantic_hash)
        self.assertGreater(region.span.start_line, 1)

    def test_discovers_installation_without_root_function_name(self) -> None:
        index = self._index(
            """
            static void renamed(PyObject *value, _Py_CODEUNIT *instr) {
                if (PyLong_CheckExact(value)) {
                    choose_opcode(instr, TARGET_EXACT_INT);
                    return;
                }
            }
            """
        )
        region = index.installing("TARGET_EXACT_INT")
        self.assertEqual(region.provenance_name, "renamed")
        self.assertEqual(len(region.effects_of("branch")), 1)
        self.assertTrue(region.semantic_hash)
        self.assertTrue(region.source_hash)

    def test_equivalent_installation_candidates_are_coalesced(self) -> None:
        index = self._index(
            """
            static void first(_Py_CODEUNIT *instr) {
                choose_opcode(instr, TARGET_EXACT_INT);
            }
            static void second(_Py_CODEUNIT *instr) {
                choose_opcode(instr, TARGET_EXACT_INT);
            }
            """
        )
        self.assertEqual(
            index.installing("TARGET_EXACT_INT").semantic_hash,
            index.matching(
                CapabilityQuery(installed_targets=("TARGET_EXACT_INT",))
            )[1].semantic_hash,
        )

    def test_non_equivalent_installation_candidates_fail_closed(self) -> None:
        index = self._index(
            """
            static void first(_Py_CODEUNIT *instr) {
                choose_opcode(instr, TARGET_EXACT_INT);
            }
            static void second(PyObject *obj, _Py_CODEUNIT *instr) {
                if (PyLong_CheckExact(obj)) {
                    choose_opcode(instr, TARGET_EXACT_INT);
                }
            }
            """
        )
        with self.assertRaises(SourceEffectError):
            index.installing("TARGET_EXACT_INT")

    def test_terminating_selector_records_false_fallthrough_path(self) -> None:
        index = self._index(
            """
            static void select(PyObject *object, _Py_CODEUNIT *instr) {
                if (FirstPredicate(object)) {
                    choose_opcode(instr, TARGET_FIRST);
                    return;
                }
                if (SecondPredicate(object)) {
                    choose_opcode(instr, TARGET_SECOND);
                    return;
                }
            }
            """
        )
        second = index.installing("TARGET_SECOND")
        install = tuple(
            effect
            for effect in second.effects_of("install")
            if effect.value == "TARGET_SECOND"
        )[0]
        self.assertEqual(
            install.branch_conditions,
            ("FirstPredicate ( object )", "SecondPredicate ( object )"),
        )
        self.assertEqual(install.branch_directions, ("false", "true"))

    def test_capability_query_uses_effects_not_region_name(self) -> None:
        index = self._index(
            """
            static int arbitrary_name(PyObject *obj) {
                if (obj->slot != NULL) {
                    obj->counter--;
                    return invoke(obj);
                }
                return -1;
            }
            """
        )
        region = index.unique(
            CapabilityQuery(
                region_kinds=("function",),
                required_effect_kinds=("branch", "call", "read", "write", "return"),
                required_reads=("slot",),
                required_writes=("counter",),
                minimum_returns=2,
            ),
            purpose="slot-dispatch with counter transition",
        )
        self.assertEqual(region.provenance_name, "arbitrary_name")

    def test_capability_query_can_require_an_unconditional_region(self) -> None:
        index = self._index(
            """
            static int unconditional(PyObject *obj) {
                return consume(obj);
            }
            static int conditional(PyObject *obj) {
                if (obj->slot != NULL) {
                    return consume(obj);
                }
                return -1;
            }
            """
        )
        region = index.unique(
            CapabilityQuery(
                region_kinds=("function",),
                required_effect_kinds=("call", "return"),
                maximum_branches=0,
            ),
            purpose="unconditional producer",
        )
        self.assertEqual(region.provenance_name, "unconditional")

    def test_local_function_pointer_shadows_same_named_global(self) -> None:
        index = self._index(
            """
            static PyObject *func(PyObject *object) { return object; }
            static PyObject *dispatch(PyObject *iterator) {
                unaryfunc func = iterator->tp_iternext;
                return func(iterator);
            }
            """
        )
        region = index.unique(
            CapabilityQuery(
                region_kinds=("function",),
                required_atomic_contracts=("iterator-boundary",),
                required_field_kinds=("iterator-state",),
                reject_unknown_calls=True,
            ),
            purpose="def-use-certified indirect iterator dispatch",
        )
        self.assertEqual(region.provenance_name, "dispatch")
        self.assertFalse(region.unknown_calls)
        self.assertTrue(any(
            effect.semantic_subject == "contract:iterator-boundary"
            for effect in region.effects_of("call")
        ))

    def test_member_iterator_slot_calls_use_terminal_field_contract(self) -> None:
        index = self._index(
            """
            static PyObject *dispatch(PyObject *iterator, Py_ssize_t index) {
                Pair pair = Py_TYPE(iterator)->_tp_iteritem(iterator, index);
                PyObject *item = Py_TYPE(iterator)->tp_iternext(iterator);
                return pair.object != NULL ? pair.object : item;
            }
            """
        )
        region = index.unique(
            CapabilityQuery(
                region_kinds=("function",),
                required_atomic_contracts=("iterator-boundary",),
                required_field_kinds=("iterator-state",),
                reject_unknown_calls=True,
            ),
            purpose="member iterator slot dispatch",
        )
        contracted_subjects = {
            effect.subject
            for effect in region.effects_of("call")
            if effect.atomic_contract_id == "iterator-boundary"
        }
        self.assertTrue(
            any("_tp_iteritem" in subject for subject in contracted_subjects)
        )
        self.assertTrue(
            any("tp_iternext" in subject for subject in contracted_subjects)
        )

    def test_interprocedural_query_starts_after_structural_selection(self) -> None:
        index = self._index(
            """
            static int leaf(PyObject *obj) { return obj->value; }
            static int root(PyObject *obj, _Py_CODEUNIT *instr) {
                choose_opcode(instr, TARGET_VALUE);
                return leaf(obj);
            }
            """
        )
        root = index.installing("TARGET_VALUE")
        self.assertEqual(
            tuple(region.provenance_name for region in index.callees(root)),
            ("leaf",),
        )

    def test_alpha_renaming_preserves_semantic_ir_and_binding_hashes(self) -> None:
        first = self._index(
            """
            static void producer(PyObject *object, Cache *cache,
                                 _Py_CODEUNIT *instr) {
                if (PyLong_CheckExact(object)) {
                    cache->version = object->tp_version_tag;
                    choose_opcode(instr, TARGET_EXACT_INT);
                }
            }
            """
        )
        second = self._index(
            """
            static void alpha_renamed(PyObject *renamed_object,
                                      Cache *renamed_cache,
                                      _Py_CODEUNIT *renamed_instr) {
                if (PyLong_CheckExact(renamed_object)) {
                    renamed_cache->version = renamed_object->tp_version_tag;
                    choose_opcode(renamed_instr, TARGET_EXACT_INT);
                }
            }
            """
        )
        left = first.installing("TARGET_EXACT_INT")
        right = second.installing("TARGET_EXACT_INT")
        self.assertEqual(left.semantic_hash, right.semantic_hash)
        self.assertEqual(left.dataflow_hash, right.dataflow_hash)
        self.assertEqual(left.atomic_contract_hash, right.atomic_contract_hash)
        self.assertNotEqual(left.source_hash, right.source_hash)
        query = ProofCapabilityQuery(
            "installer-establishes-cache-invariant",
            installed_target="TARGET_EXACT_INT",
        )
        left_binding = first.query_capability(query)
        right_binding = second.query_capability(query)
        self.assertEqual(
            left_binding.source_effect_semantic_hash,
            right_binding.source_effect_semantic_hash,
        )
        self.assertEqual(
            left_binding.interprocedural_binding_hash,
            right_binding.interprocedural_binding_hash,
        )
        self.assertNotEqual(
            left_binding.source_content_hash,
            right_binding.source_content_hash,
        )

    def test_branch_direction_and_def_use_are_explicit(self) -> None:
        index = self._index(
            """
            static int choose(PyObject *object) {
                int result = object->value;
                if (result) {
                    return result;
                }
                else {
                    return 0;
                }
            }
            """
        )
        region = index.matching(CapabilityQuery(minimum_returns=2))[0]
        returns = region.effects_of("return")
        self.assertIn("true", returns[0].branch_directions)
        self.assertIn("false", returns[1].branch_directions)
        self.assertTrue(
            any(edge.definition_order >= 0 for edge in region.dataflow_edges)
        )
        self.assertEqual(
            len(region.order_edges), max(0, len(region.effects) - 1)
        )

    def test_exact_selected_span_ignores_unselected_branch_mutation(
        self,
    ) -> None:
        def bind(unselected_call: str):
            index = self._index(
                f"""static int selected_send(int guard) {{
    int result = 0;
    if (guard) {{
        result = selected_step();
        return result;
    }}
    result = {unselected_call}();
    return result;
}}
"""
            )
            region = index.matching(CapabilityQuery(minimum_returns=2))[0]
            selected = tuple(
                (region, effect)
                for effect in region.effects
                if 4 <= effect.source_line <= 5
            )
            return index.bind_regions(
                "guard-selected-branch",
                (region,),
                selected_effects=selected,
                selected_source_spans=(SourceSpan("probe.c", 4, 5),),
                reject_unknown_calls=False,
            )

        first = bind("unselected_step")
        second = bind("mutated_unselected_step")
        self.assertNotEqual(
            first.region_semantic_hashes, second.region_semantic_hashes
        )
        self.assertEqual(
            first.selected_source_spans,
            (SourceSpan("probe.c", 4, 5),),
        )
        self.assertEqual(
            first.source_effect_semantic_hash,
            second.source_effect_semantic_hash,
        )
        self.assertEqual(
            first.source_content_hash, second.source_content_hash
        )
        self.assertEqual(
            first.interprocedural_binding_hash,
            second.interprocedural_binding_hash,
        )

    def test_explicit_path_predicate_is_part_of_binding_identity(self) -> None:
        index = self._index(
            """static int choose(int guard) {
    if (guard) {
        return 1;
    }
    return 0;
}
"""
        )
        region = index.matching(CapabilityQuery(minimum_returns=2))[0]
        fallback = tuple(
            (region, effect)
            for effect in region.effects
            if effect.kind == "return" and effect.subject == "0"
        )
        self.assertEqual(len(fallback), 1)
        false_path = index.bind_regions(
            "selected-fallthrough",
            (region,),
            selected_effects=fallback,
            path_predicates=(("guard", "false"),),
            reject_unknown_calls=False,
        )
        true_path = index.bind_regions(
            "selected-fallthrough",
            (region,),
            selected_effects=fallback,
            path_predicates=(("guard", "true"),),
            reject_unknown_calls=False,
        )
        self.assertEqual(
            false_path.path_predicates, (("guard", "false"),)
        )
        self.assertNotEqual(
            false_path.source_effect_semantic_hash,
            true_path.source_effect_semantic_hash,
        )
        self.assertNotEqual(
            false_path.interprocedural_binding_hash,
            true_path.interprocedural_binding_hash,
        )
        self.assertEqual(
            false_path.source_content_hash, true_path.source_content_hash
        )

    def test_exact_selected_span_hash_reads_source_override(self) -> None:
        import os

        cpython_root = Path(os.environ["CPYTHON_ROOT"]).resolve()
        session = analyze_cpython_source_file(
            cpython_root, cpython_root / "Python" / "bytecodes.c"
        )
        original_directory = tempfile.TemporaryDirectory()
        override_directory = tempfile.TemporaryDirectory()
        self.addCleanup(original_directory.cleanup)
        self.addCleanup(override_directory.cleanup)
        original = Path(original_directory.name) / "probe.c"
        override = Path(override_directory.name) / "probe.c"
        source = """static int selected_send(int guard) {
    int result = 0;
    if (guard) {
        result = selected_step();
        return result;
    }
    return 0;
}
"""
        original.write_text(source)
        override.write_text(source.replace(
            "result = selected_step();",
            "result = selected_step(); /* receipt mutation */",
        ))

        def binding(index: SourceEffectIndex):
            region = index.matching(
                CapabilityQuery(minimum_returns=2)
            )[0]
            selected = tuple(
                (region, effect)
                for effect in region.effects
                if 4 <= effect.source_line <= 5
            )
            return index.bind_regions(
                "guard-selected-branch",
                (region,),
                selected_effects=selected,
                selected_source_spans=(SourceSpan("probe.c", 4, 5),),
                reject_unknown_calls=False,
            )

        baseline = binding(SourceEffectIndex.build(
            Path(original_directory.name),
            session.analyzer.lexer,
            ("probe.c",),
        ))
        changed = binding(SourceEffectIndex.build(
            Path(original_directory.name),
            session.analyzer.lexer,
            ("probe.c",),
            source_overrides={"probe.c": override},
        ))
        self.assertEqual(
            baseline.source_effect_semantic_hash,
            changed.source_effect_semantic_hash,
        )
        self.assertEqual(
            baseline.interprocedural_binding_hash,
            changed.interprocedural_binding_hash,
        )
        self.assertNotEqual(
            baseline.source_content_hash,
            changed.source_content_hash,
        )

    def test_wrapper_move_is_followed_interprocedurally(self) -> None:
        index = self._index(
            """
            static void wrapper(PyObject *object, Cache *cache) {
                if (PyLong_CheckExact(object)) {
                    cache->version = object->tp_version_tag;
                }
            }
            static void root(PyObject *object, Cache *cache,
                             _Py_CODEUNIT *instr) {
                wrapper(object, cache);
                choose_opcode(instr, TARGET_EXACT_INT);
            }
            """
        )
        binding = index.query_capability(
            ProofCapabilityQuery(
                "installer-establishes-cache-invariant",
                installed_target="TARGET_EXACT_INT",
                max_call_depth=1,
            )
        )
        self.assertEqual(len(binding.region_semantic_hashes), 2)
        self.assertTrue(binding.interprocedural_binding_hash)

    def test_opcode_selector_is_propagated_through_two_wrappers(self) -> None:
        index = self._index(
            """
            op(TARGET_FIRST, (--)) { }
            op(TARGET_SECOND, (--)) { }
            static void sink(_Py_CODEUNIT *instruction, int selector) {
                specialize(instruction, selector);
            }
            static void wrapper(_Py_CODEUNIT *instruction, int selector) {
                sink(instruction, selector);
            }
            static void root(_Py_CODEUNIT *instruction) {
                wrapper(instruction, TARGET_FIRST);
            }
            """
        )
        installation = index.installing("TARGET_FIRST")
        self.assertEqual(installation.provenance_name, "sink")
        self.assertFalse(installation.unknown_calls)
        self.assertEqual(
            [effect.value for effect in installation.effects_of("install")],
            ["TARGET_FIRST"],
        )
        routes = index.installation_dataflow_routes("TARGET_FIRST")
        self.assertEqual(len(routes), 1)
        self.assertEqual(
            [region.provenance_name for region in routes[0].regions],
            ["root", "wrapper", "sink"],
        )
        self.assertEqual(len(routes[0].call_edges), 2)
        self.assertTrue(routes[0].binding.interprocedural_binding_hash)
        with self.assertRaises(SourceEffectError):
            index.installing("TARGET_SECOND")

    def test_interprocedural_opcode_selector_is_alpha_rename_invariant(self) -> None:
        first = self._index(
            """
            op(TARGET_FIRST, (--)) { }
            static void sink(_Py_CODEUNIT *instruction, int selector) {
                specialize(instruction, selector);
            }
            static void wrapper(_Py_CODEUNIT *instruction, int selector) {
                sink(instruction, selector);
            }
            static void root(_Py_CODEUNIT *instruction) {
                wrapper(instruction, TARGET_FIRST);
            }
            """
        )
        second = self._index(
            """
            op(TARGET_FIRST, (--)) { }
            static void renamed_sink(_Py_CODEUNIT *code, int chosen) {
                specialize(code, chosen);
            }
            static void renamed_wrapper(_Py_CODEUNIT *code, int chosen) {
                renamed_sink(code, chosen);
            }
            static void renamed_root(_Py_CODEUNIT *code) {
                renamed_wrapper(code, TARGET_FIRST);
            }
            """
        )
        left = first.installing("TARGET_FIRST")
        right = second.installing("TARGET_FIRST")
        self.assertEqual(left.semantic_hash, right.semantic_hash)
        self.assertEqual(left.atomic_contract_hash, right.atomic_contract_hash)
        self.assertEqual(left.dataflow_hash, right.dataflow_hash)
        self.assertNotEqual(left.source_hash, right.source_hash)
        left_route = first.installation_dataflow_routes("TARGET_FIRST")[0]
        right_route = second.installation_dataflow_routes("TARGET_FIRST")[0]
        self.assertEqual(
            left_route.binding.source_effect_semantic_hash,
            right_route.binding.source_effect_semantic_hash,
        )
        self.assertEqual(
            left_route.binding.interprocedural_binding_hash,
            right_route.binding.interprocedural_binding_hash,
        )
        self.assertNotEqual(
            left_route.binding.source_content_hash,
            right_route.binding.source_content_hash,
        )

    def test_conditional_local_opcode_selector_follows_boolean_caller(self) -> None:
        index = self._index(
            """
            op(TARGET_FIRST, (--)) { }
            op(TARGET_SECOND, (--)) { }
            static void choose(_Py_CODEUNIT *instruction, bool alternate) {
                int opcode = alternate ? TARGET_SECOND : TARGET_FIRST;
                specialize(instruction, opcode);
            }
            static void root(_Py_CODEUNIT *instruction) {
                choose(instruction, false);
            }
            """
        )
        routes = index.installation_dataflow_routes("TARGET_FIRST")
        self.assertEqual(len(routes), 1)
        self.assertEqual(
            [region.provenance_name for region in routes[0].regions],
            ["root", "choose"],
        )
        self.assertEqual(len(routes[0].call_edges), 1)
        self.assertEqual(
            index.installation_dataflow_routes("TARGET_SECOND"),
            (),
        )

    def test_local_nonparameter_opcode_selector_is_a_direct_route(self) -> None:
        index = self._index(
            """
            op(TARGET_FIRST, (--)) { }
            static void choose(_Py_CODEUNIT *instruction, int count) {
                int opcode;
                if (count == 1) {
                    opcode = TARGET_FIRST;
                }
                specialize(instruction, opcode);
            }
            """
        )
        routes = index.installation_dataflow_routes("TARGET_FIRST")
        self.assertEqual(len(routes), 1)
        self.assertEqual(
            [region.provenance_name for region in routes[0].regions],
            ["choose"],
        )

    def test_version_invalidation_write_is_explicit_and_deletion_is_rejected(self) -> None:
        present = self._index(
            """
            static void invalidate(Function *function) {
                function->func_version = FUNC_VERSION_CLEARED;
            }
            """
        )
        matches = present.matching(CapabilityQuery(
            required_atomic_contracts=("version-invalidation-write",),
            required_field_kinds=("cache-version",),
            reject_unknown_calls=True,
        ))
        self.assertEqual(len(matches), 1)

        deleted = self._index(
            """
            static void invalidate(Function *function) {
                (void)function;
            }
            """
        )
        self.assertEqual(
            deleted.matching(CapabilityQuery(
                required_atomic_contracts=("version-invalidation-write",),
                required_field_kinds=("cache-version",),
                reject_unknown_calls=True,
            )),
            (),
        )

    def test_dsl_type_version_input_is_a_cache_version_read(self) -> None:
        index = self._index(
            """
            op(_GUARD_TYPE_VERSION, (type_version/2, owner -- owner)) {
                EXIT_IF(owner->tp_version_tag != type_version);
            }
            """
        )
        region = next(
            region for region in index.regions
            if region.provenance_name == "_GUARD_TYPE_VERSION"
        )
        version_reads = tuple(
            effect for effect in region.effects
            if effect.kind == "read" and effect.field_kind == "cache-version"
        )
        self.assertEqual(len(version_reads), 2)
        self.assertTrue(any(
            effect.value == "dsl-cache-width:2" for effect in version_reads
        ))
        self.assertTrue(any(
            "tp_version_tag" in effect.subject for effect in version_reads
        ))

    def test_branch_version_condition_does_not_reclassify_index_write(self) -> None:
        index = self._index(
            """
            static void install(Cache *cache, unsigned int tp_version,
                                unsigned int offset) {
                if (tp_version == 0) {
                    return;
                }
                cache->index = offset;
            }
            """
        )
        region = next(
            region for region in index.regions
            if region.provenance_name == "install"
        )
        write = next(effect for effect in region.effects if effect.kind == "write")
        self.assertEqual(write.field_kind, "cache-index")
        self.assertIn("tp_version == 0", write.branch_conditions)

    def test_immediate_function_pointer_invocation_is_not_lost(self) -> None:
        index = self._index(
            """
            static Result *invoke(Entry entry, Object *object) {
                return _PyCFunctionFast_CAST(entry)(object, NULL, 0);
            }
            """
        )
        region = index.matching(CapabilityQuery(
            required_atomic_contracts=("native-fast-call-boundary",),
            reject_unknown_calls=True,
        ))[0]
        calls = tuple(
            effect for effect in region.effects
            if effect.atomic_contract_id == "native-fast-call-boundary"
        )
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].kind, "call")

    def test_indirect_method_entrypoint_call_uses_def_use_contract(self) -> None:
        index = self._index(
            """
            static Result *invoke(Method *method, Object *object) {
                Entry function = method->ml_meth;
                return function(object, NULL);
            }
            """
        )
        matches = index.matching(CapabilityQuery(
            required_atomic_contracts=(
                "method-descriptor-indirect-call-boundary",
            ),
            required_field_kinds=("method-descriptor-state",),
            reject_unknown_calls=True,
        ))
        self.assertEqual(len(matches), 1)

    def test_builtin_entrypoint_storage_is_not_method_descriptor_state(self) -> None:
        index = self._index(
            """
            static Entry builtin_entry(BuiltinObject *callable) {
                return CAST_BUILTIN(callable)->m_ml->ml_meth;
            }
            """
        )
        matches = index.matching(CapabilityQuery(
            required_field_kinds=("builtin-cfunction-state",),
        ))
        self.assertEqual(len(matches), 1)
        self.assertNotIn(
            "method-descriptor-state",
            {effect.field_kind for effect in matches[0].effects},
        )

    def test_interprocedural_opcode_dataflow_mutation_is_rejected(self) -> None:
        index = self._index(
            """
            op(TARGET_FIRST, (--)) { }
            op(TARGET_SECOND, (--)) { }
            static void sink(_Py_CODEUNIT *instruction, int selector) {
                specialize(instruction, selector);
            }
            static void root(_Py_CODEUNIT *instruction) {
                sink(instruction, TARGET_SECOND);
            }
            """
        )
        with self.assertRaises(SourceEffectError):
            index.installing("TARGET_FIRST")
        self.assertEqual(
            index.installing("TARGET_SECOND").provenance_name,
            "sink",
        )

    def test_distinct_interprocedural_install_candidates_are_ambiguous(self) -> None:
        index = self._index(
            """
            op(TARGET_FIRST, (--)) { }
            static void plain_sink(_Py_CODEUNIT *instruction, int selector) {
                specialize(instruction, selector);
            }
            static void guarded_sink(PyObject *object,
                                     _Py_CODEUNIT *instruction,
                                     int selector) {
                if (PyLong_CheckExact(object)) {
                    specialize(instruction, selector);
                }
            }
            static void root(PyObject *object, _Py_CODEUNIT *instruction) {
                plain_sink(instruction, TARGET_FIRST);
                guarded_sink(object, instruction, TARGET_FIRST);
            }
            """
        )
        with self.assertRaises(SourceEffectError):
            index.installing("TARGET_FIRST")

    def test_unrelated_ambiguous_callee_does_not_abort_capability_search(self) -> None:
        index = self._index(
            """
            static int duplicate(int value) { return value; }
            static int duplicate(int value) { return value + 1; }
            static int unrelated(int value) { return duplicate(value); }

            static int transition(ThreadState *state) {
                state->recursion_remaining -= 1;
                if (state->recursion_remaining <= 0) {
                    return _Py_EnterRecursivePy(state);
                }
                return 0;
            }
            """
        )
        binding = index.query_capability(
            ProofCapabilityQuery(
                capability="recursion-counter-transition",
                max_call_depth=1,
            )
        )
        self.assertTrue(binding.source_effect_semantic_hash)

    def test_recursion_capability_is_scoped_by_dsl_target(self) -> None:
        index = self._index(
            """
            op(_TRANSITION, (--)) {
                tstate->recursion_remaining -= 1;
                DEOPT_IF(tstate->recursion_remaining <= 0);
            }
            macro(TARGET_CALL) = _TRANSITION;

            static int unrelated(ThreadState *state) {
                state->recursion_remaining -= 2;
                if (state->recursion_remaining <= 0) {
                    return _Py_EnterRecursivePy(state);
                }
                return 0;
            }
            """
        )
        binding = index.query_capability(
            ProofCapabilityQuery(
                capability="recursion-counter-transition",
                installed_target="TARGET_CALL",
                max_call_depth=1,
            )
        )
        self.assertEqual(len(binding.source_spans), 2)

    def test_machine_stack_recursion_predicate_is_reviewed_boundary(self) -> None:
        index = self._index(
            """
            static int guard(ThreadState *state) {
                return _Py_ReachedRecursionLimit(state);
            }
            """
        )
        matches = index.matching(CapabilityQuery(
            required_atomic_contracts=("recursion-check",),
            reject_unknown_calls=True,
        ))
        self.assertEqual(len(matches), 1)

    def test_one_argument_builtin_operations_have_distinct_contracts(self) -> None:
        index = self._index(
            """
            static Object *project(Object *value) { return Py_TYPE(value); }
            static Object *stringify(Object *value) { return PyObject_Str(value); }
            static Object *tupleize(Object *value) { return PySequence_Tuple(value); }
            """
        )
        for contract in (
            "exact-type-projection",
            "string-conversion-boundary",
            "tuple-conversion-boundary",
        ):
            self.assertEqual(len(index.matching(CapabilityQuery(
                required_atomic_contracts=(contract,),
                reject_unknown_calls=True,
            ))), 1)

        tuple_region = next(
            region for region in index.regions
            if any(
                effect.atomic_contract_id == "tuple-conversion-boundary"
                for effect in region.effects
            )
        )
        tuple_effect = next(
            effect for effect in tuple_region.effects
            if effect.atomic_contract_id == "tuple-conversion-boundary"
        )
        self.assertIsNone(tuple_effect.field_kind)

    def test_generic_object_call_and_checked_frame_dispatch_are_boundaries(self) -> None:
        index = self._index(
            """
            static Object *invoke(Object *callable, Object *args, Object *kwargs) {
                Object *result = PyObject_Call(callable, args, kwargs);
                DISPATCH_INLINED(result);
                return result;
            }
            """
        )
        matches = index.matching(CapabilityQuery(
            required_atomic_contracts=(
                "generic-call-boundary", "checked-frame-dispatch",
            ),
            reject_unknown_calls=True,
        ))
        self.assertEqual(len(matches), 1)

    def test_extended_call_helpers_stop_at_reviewed_boundaries(self) -> None:
        index = self._index(
            """
            static Frame *prepare(State *state, Object *func, Object *args) {
                if (_Py_Check_ArgsIterable(state, func, args) < 0) {
                    return NULL;
                }
                return _PyEvalFramePushAndInit_Ex(
                    state, func, NULL, 0, args, NULL, NULL);
            }
            """
        )
        matches = index.matching(CapabilityQuery(
            required_atomic_contracts=(
                "argument-iterable-check", "frame-entry",
            ),
            reject_unknown_calls=True,
        ))
        self.assertEqual(len(matches), 1)

    def test_length_and_boxing_helpers_stop_at_reviewed_boundaries(self) -> None:
        index = self._index(
            """
            static Object *length(Object *value) {
                Size result = PyObject_Length(value);
                return PyLong_FromSsize_t(result);
            }
            """
        )
        matches = index.matching(CapabilityQuery(
            required_atomic_contracts=(
                "length-query-boundary", "ssize-int-boxing-boundary",
            ),
            reject_unknown_calls=True,
        ))
        self.assertEqual(len(matches), 1)

    def test_fixed_purpose_call_operations_have_observable_contracts(self) -> None:
        index = self._index(
            """
            static Object *construct(Type *type, Object **args) {
                return type->tp_vectorcall(type, args, 1, NULL);
            }
            static int instance(Object *value, Object *classinfo) {
                return PyObject_IsInstance(value, classinfo);
            }
            static int append(List *list, Object *value) {
                return _PyList_AppendTakeRef(list, value);
            }
            """
        )
        for contract in (
            "type-vectorcall-boundary",
            "isinstance-call-boundary",
            "list-append-mutation-boundary",
        ):
            self.assertEqual(len(index.matching(CapabilityQuery(
                required_atomic_contracts=(contract,),
                reject_unknown_calls=True,
            ))), 1)

    def test_alloc_init_helpers_have_reviewed_effect_boundaries(self) -> None:
        index = self._index(
            """
            static Object *allocate(Type *type) { return PyType_GenericAlloc(type, 0); }
            static Frame *shim(State *state, Code *code, Frame *frame) {
                return _PyFrame_PushTrampolineUnchecked(state, code, 1, frame);
            }
            static int space(State *state, Size size) {
                return _PyThreadState_HasStackSpace(state, size);
            }
            """
        )
        for contract in (
            "object-allocation-boundary", "frame-entry", "stack-space-predicate",
        ):
            self.assertEqual(len(index.matching(CapabilityQuery(
                required_atomic_contracts=(contract,),
                reject_unknown_calls=True,
            ))), 1)

    def test_type_init_cache_has_distinct_field_kind(self) -> None:
        index = self._index(
            """
            static void cache(Type *type, Object *init) {
                FT_ATOMIC_STORE_PTR_RELEASE(type->_spec_cache.init, init);
            }
            """
        )
        matches = index.matching(CapabilityQuery(
            required_field_kinds=("type-init-cache",),
        ))
        self.assertEqual(len(matches), 1)
        self.assertTrue(any(
            effect.atomic_contract_id == "atomic-store"
            and effect.field_kind == "type-init-cache"
            for effect in matches[0].effects
        ))

    def test_type_cache_lock_is_a_reviewed_nonobservable_boundary(self) -> None:
        index = self._index(
            """
            static void cache(Type *type) {
                BEGIN_TYPE_LOCK();
                type->version = 1;
                END_TYPE_LOCK();
            }
            """
        )
        self.assertEqual(len(index.matching(CapabilityQuery(
            required_atomic_contracts=("type-lock-boundary",),
            reject_unknown_calls=True,
        ))), 1)

    def test_tuple_length_projection_and_bound_method_fields_are_explicit(self) -> None:
        index = self._index(
            """
            static Size keywords(Tuple *names) { return PyTuple_GET_SIZE(names); }
            static Object *function(Method *method) { return method->im_func; }
            """
        )
        self.assertEqual(len(index.matching(CapabilityQuery(
            required_atomic_contracts=("tuple-length-read",),
            reject_unknown_calls=True,
        ))), 1)
        self.assertEqual(len(index.matching(CapabilityQuery(
            required_field_kinds=("bound-method-state",),
        ))), 1)

    def test_frame_transfer_observable_fields_are_typed(self) -> None:
        index = self._index(
            """
            static void transfer(State *tstate, Frame *frame,
                                 Frame *pushed, Gen *gen, int oparg) {
                gen->gi_exc_state.previous_item = tstate->exc_info;
                tstate->exc_info = &gen->gi_exc_state;
                frame->return_offset = oparg;
                pushed->previous = frame;
                frame = tstate->current_frame = pushed;
                tstate->py_recursion_remaining--;
            }
            """
        )
        required = (
            "exception-link-state",
            "return-offset",
            "frame-previous-link",
            "current-frame",
            "recursion-counter",
        )
        region = index.unique(
            CapabilityQuery(
                region_kinds=("function",),
                required_field_kinds=required,
            ),
            purpose="observable frame-transfer fields",
        )
        definitions = {
            (definition, effect.field_kind)
            for effect in region.effects_of("write")
            for definition in effect.definitions
        }
        self.assertTrue({
            ("field:previous_item", "exception-link-state"),
            ("field:exc_info", "exception-link-state"),
            ("field:return_offset", "return-offset"),
            ("field:previous", "frame-previous-link"),
            ("field:current_frame", "current-frame"),
            ("field:py_recursion_remaining", "recursion-counter"),
        } <= definitions)

    def test_scoped_recursion_capability_rejects_deleted_decrement(self) -> None:
        index = self._index(
            """
            op(_TRANSITION, (--)) {
                DEOPT_IF(tstate->recursion_remaining <= 0);
            }
            macro(TARGET_CALL) = _TRANSITION;
            """
        )
        with self.assertRaises(SourceEffectError):
            index.query_capability(
                ProofCapabilityQuery(
                    capability="recursion-counter-transition",
                    installed_target="TARGET_CALL",
                    max_call_depth=1,
                )
            )

    def test_action_effect_profile_is_alpha_rename_invariant(self) -> None:
        first = self._index(
            """
            op(_STEP, (--)) {
                if (ready) {
                    JUMPBY(oparg);
                }
                ERROR_IF(failed);
            }
            macro(TARGET_ACTION) = _STEP;
            """
        )
        second = self._index(
            """
            op(_RENAMED_STEP, (--)) {
                if (ready) {
                    JUMPBY(oparg);
                }
                ERROR_IF(failed);
            }
            macro(TARGET_ACTION) = _RENAMED_STEP;
            """
        )
        query = ProofCapabilityQuery(
            capability="action-effect-profile",
            installed_target="TARGET_ACTION",
            required_atomic_contracts=(
                "control-transfer", "exception-boundary",
            ),
            minimum_branches=1,
            max_call_depth=1,
        )
        left = first.query_capability(query)
        right = second.query_capability(query)
        self.assertEqual(
            left.source_effect_semantic_hash,
            right.source_effect_semantic_hash,
        )
        self.assertEqual(
            left.interprocedural_binding_hash,
            right.interprocedural_binding_hash,
        )
        self.assertNotEqual(left.source_content_hash, right.source_content_hash)

    def test_action_effect_profile_rejects_unreviewed_call(self) -> None:
        index = self._index(
            """
            op(_STEP, (--)) {
                JUMPBY(oparg);
                opaque_observable_call();
                ERROR_IF(failed);
            }
            macro(TARGET_ACTION) = _STEP;
            """
        )
        with self.assertRaises(SourceEffectError):
            index.query_capability(ProofCapabilityQuery(
                capability="action-effect-profile",
                installed_target="TARGET_ACTION",
                required_atomic_contracts=(
                    "control-transfer", "exception-boundary",
                ),
                max_call_depth=1,
                reject_unknown_calls=True,
            ))

    def test_ordered_atomic_sequence_rejects_deletion_and_reordering(self) -> None:
        valid = """
            static int compile_expr(compiler *c, expr_ty e) {
                switch (e->kind) {
                case Await_kind:
                    VISIT(c, expr, e->v.Await.value);
                    ADDOP_I(c, loc, GET_AWAITABLE, 0);
                    ADDOP(c, loc, PUSH_NULL);
                    ADDOP_LOAD_CONST(c, loc, Py_None);
                    ADD_YIELD_FROM(c, loc, 1);
                }
                return 0;
            }
        """
        ordered = (
            "await-expression-case", "await-value-compilation",
            "bytecode-emit-get-awaitable", "bytecode-emit-null-marker",
            "bytecode-emit-none-marker", "bytecode-emit-yield-from",
        )
        query = ProofCapabilityQuery(
            capability="ordered-atomic-sequence",
            required_atomic_contracts=ordered,
            ordered_atomic_contracts=ordered,
        )
        self.assertTrue(
            self._index(valid).query_capability(query).source_effect_semantic_hash
        )
        for changed in (
            valid.replace("ADDOP_LOAD_CONST(c, loc, Py_None);", ""),
            valid.replace(
                "ADDOP(c, loc, PUSH_NULL);\n"
                "                    ADDOP_LOAD_CONST(c, loc, Py_None);",
                "ADDOP_LOAD_CONST(c, loc, Py_None);\n"
                "                    ADDOP(c, loc, PUSH_NULL);",
            ),
        ):
            with self.subTest(source=changed):
                with self.assertRaises(SourceEffectError):
                    self._index(changed).query_capability(query)

    def test_ordered_atomic_sequence_rejects_non_equivalent_candidates(self) -> None:
        source = """
            static int first(compiler *c, expr_ty e) {
                switch (e->kind) {
                case Await_kind:
                    VISIT(c, expr, e->v.Await.value);
                    ADDOP_I(c, loc, GET_AWAITABLE, 0);
                    ADDOP_LOAD_CONST(c, loc, Py_None);
                    ADD_YIELD_FROM(c, loc, 1);
                }
                return 0;
            }
            static int second(compiler *c, expr_ty e) {
                switch (e->kind) {
                case Await_kind:
                    if (e->flag) {
                        VISIT(c, expr, e->v.Await.value);
                        ADDOP_I(c, loc, GET_AWAITABLE, 0);
                        ADDOP_LOAD_CONST(c, loc, Py_None);
                        ADD_YIELD_FROM(c, loc, 1);
                    }
                }
                return 0;
            }
        """
        ordered = (
            "await-expression-case", "await-value-compilation",
            "bytecode-emit-get-awaitable", "bytecode-emit-none-marker",
            "bytecode-emit-yield-from",
        )
        with self.assertRaisesRegex(SourceEffectError, "ambiguous"):
            self._index(source).query_capability(ProofCapabilityQuery(
                capability="ordered-atomic-sequence",
                required_atomic_contracts=ordered,
                ordered_atomic_contracts=ordered,
            ))

    def test_action_installation_follows_one_wrapper_without_provider_name(self) -> None:
        index = self._index(
            """
            static void arbitrary_wrapper(_Py_CODEUNIT *instruction) {
                choose_opcode(instruction, TARGET_WRAPPED);
            }
            op(_INSTALL_COMPONENT, (--)) {
                arbitrary_wrapper(this_instr);
            }
            macro(GENERIC_COMPONENT) = _INSTALL_COMPONENT;
            """
        )
        region, effect, regions, edges = index.action_installation(
            "GENERIC_COMPONENT", "TARGET_WRAPPED", max_call_depth=2
        )
        self.assertEqual(region.region_kind, "function")
        self.assertEqual(effect.value, "TARGET_WRAPPED")
        self.assertEqual(len(regions), 3)
        self.assertEqual(len(edges), 2)

    def test_action_installation_lifts_atomic_opcode_store_by_effect(self) -> None:
        index = self._index(
            """
            op(_INSTALL_COMPONENT, (--)) {
                if (this_instr->op.code == GENERIC_COMPONENT) {
                    renamed_atomic_store(
                        this_instr->op.code, TARGET_ATOMIC_STORE);
                }
            }
            macro(GENERIC_COMPONENT) = _INSTALL_COMPONENT;
            """,
            source_contracts={
                "renamed_atomic_store": AtomicContract(
                    "atomic-store",
                    "atomic-access",
                    False,
                    "test-reviewed atomic store",
                ),
            },
        )
        region, effect, _, _ = index.action_installation(
            "GENERIC_COMPONENT", "TARGET_ATOMIC_STORE", max_call_depth=2
        )
        self.assertEqual(region.provenance_name, "_INSTALL_COMPONENT")
        self.assertEqual(effect.atomic_contract_id, "opcode-install")
        self.assertEqual(effect.field_kind, "opcode-field")
        self.assertEqual(
            effect.branch_conditions,
            ("this_instr -> op . code == GENERIC_COMPONENT",),
        )

    def test_atomic_store_without_opcode_destination_is_not_installation(self) -> None:
        index = self._index(
            """
            op(_INSTALL_COMPONENT, (--)) {
                renamed_atomic_store(cache->counter, TARGET_NOT_AN_OPCODE_WRITE);
            }
            macro(GENERIC_COMPONENT) = _INSTALL_COMPONENT;
            """,
            source_contracts={
                "renamed_atomic_store": AtomicContract(
                    "atomic-store",
                    "atomic-access",
                    False,
                    "test-reviewed atomic store",
                ),
            },
        )
        with self.assertRaisesRegex(SourceEffectError, "got 0"):
            index.action_installation(
                "GENERIC_COMPONENT",
                "TARGET_NOT_AN_OPCODE_WRITE",
                max_call_depth=2,
            )

    def test_action_installation_rejects_two_reachable_providers(self) -> None:
        index = self._index(
            """
            static void first_wrapper(_Py_CODEUNIT *instruction) {
                choose_opcode(instruction, TARGET_AMBIGUOUS);
            }
            static void second_wrapper(_Py_CODEUNIT *instruction) {
                if (instruction->flag) {
                    choose_opcode(instruction, TARGET_AMBIGUOUS);
                }
            }
            op(_INSTALL_COMPONENT, (--)) {
                first_wrapper(this_instr);
                second_wrapper(this_instr);
            }
            macro(GENERIC_COMPONENT) = _INSTALL_COMPONENT;
            """
        )
        with self.assertRaisesRegex(SourceEffectError, "got 2"):
            index.action_installation(
                "GENERIC_COMPONENT", "TARGET_AMBIGUOUS", max_call_depth=2
            )

    def test_irrelevant_reviewed_helper_and_dead_statement_do_not_change_slice(self) -> None:
        base = self._index(
            """
            static void producer(PyObject *object, Cache *cache,
                                 _Py_CODEUNIT *instr) {
                if (PyLong_CheckExact(object)) {
                    cache->version = object->tp_version_tag;
                    choose_opcode(instr, TARGET_EXACT_INT);
                }
            }
            """
        )
        changed = self._index(
            """
            static void producer(PyObject *object, Cache *cache,
                                 _Py_CODEUNIT *instr) {
                int dead = 41;
                reviewed_pure_helper(dead);
                if (PyLong_CheckExact(object)) {
                    cache->version = object->tp_version_tag;
                    choose_opcode(instr, TARGET_EXACT_INT);
                }
            }
            """,
            source_contracts={
                "reviewed_pure_helper": AtomicContract(
                    "reviewed-pure-helper",
                    "pure",
                    False,
                    "test-reviewed no-observation helper",
                )
            },
        )
        query = ProofCapabilityQuery(
            "installer-establishes-cache-invariant",
            installed_target="TARGET_EXACT_INT",
        )
        left = base.query_capability(query)
        right = changed.query_capability(query)
        self.assertEqual(
            left.source_effect_semantic_hash,
            right.source_effect_semantic_hash,
        )
        self.assertEqual(
            left.interprocedural_binding_hash,
            right.interprocedural_binding_hash,
        )
        self.assertNotEqual(left.source_content_hash, right.source_content_hash)

    def test_cache_write_deletion_target_and_order_mutations_are_rejected(self) -> None:
        query = ProofCapabilityQuery(
            "installer-establishes-cache-invariant",
            installed_target="TARGET_EXACT_INT",
        )
        mutations = (
            """
            static void producer(PyObject *object, Cache *cache,
                                 _Py_CODEUNIT *instr) {
                if (PyLong_CheckExact(object))
                    choose_opcode(instr, TARGET_EXACT_INT);
            }
            """,
            """
            static void producer(PyObject *object, Cache *cache,
                                 _Py_CODEUNIT *instr) {
                if (PyLong_CheckExact(object)) {
                    choose_opcode(instr, TARGET_EXACT_INT);
                    cache->version = object->tp_version_tag;
                }
            }
            """,
        )
        for source in mutations:
            with self.subTest(source=source), self.assertRaises(SourceEffectError):
                self._index(source).query_capability(query)

    def test_cache_producer_consumer_dataflow_mutations_are_rejected(self) -> None:
        query = ProofCapabilityQuery(
            "cache-producer-consumer-agreement",
            installed_target="TARGET_VALUE",
            field_kind="cache-version",
        )
        valid = """
            static void producer(Cache *cache, Type *type,
                                 _Py_CODEUNIT *instr) {
                cache->version = type->tp_version_tag;
                choose_opcode(instr, TARGET_VALUE);
            }
            static int consumer(Cache *cache, Type *type) {
                if (cache->version != type->tp_version_tag) return -1;
                return 0;
            }
        """
        self.assertTrue(self._index(valid).query_capability(query).interprocedural_binding_hash)
        mutations = (
            valid.replace("cache->version = type->tp_version_tag;", ""),
            valid.replace("cache->version =", "cache->index ="),
            valid.replace(
                "cache->version = type->tp_version_tag;",
                "cache->version = type->tp_flags;",
            ),
            valid.replace(
                "cache->version != type->tp_version_tag",
                "cache->version != type->tp_flags",
            ),
        )
        for source in mutations:
            with self.subTest(source=source), self.assertRaises(SourceEffectError):
                self._index(source).query_capability(query)

    def test_invalidation_deletion_is_rejected(self) -> None:
        query = ProofCapabilityQuery("cache-stability-or-invalidation")
        valid = """
            static void invalidate(Type *type) {
                if (type->tp_version_tag != 0)
                    type->tp_version_tag = 0;
            }
        """
        self.assertTrue(self._index(valid).query_capability(query).source_effect_semantic_hash)
        with self.assertRaises(SourceEffectError):
            self._index(valid.replace("type->tp_version_tag = 0;", "")).query_capability(query)

    def test_added_observable_exception_path_is_rejected(self) -> None:
        source = """
            static void producer(PyObject *object, Cache *cache,
                                 _Py_CODEUNIT *instr) {
                if (PyLong_CheckExact(object)) {
                    PyErr_SetString(PyExc_TypeError, "changed");
                    cache->version = object->tp_version_tag;
                    choose_opcode(instr, TARGET_EXACT_INT);
                }
            }
        """
        with self.assertRaises(SourceEffectError):
            self._index(source).query_capability(
                ProofCapabilityQuery(
                    "installer-establishes-cache-invariant",
                    installed_target="TARGET_EXACT_INT",
                )
            )

    def test_non_equivalent_capability_candidates_are_ambiguous(self) -> None:
        source = """
            static void first(PyObject *object, Cache *cache,
                              _Py_CODEUNIT *instr) {
                if (PyLong_CheckExact(object)) {
                    cache->version = object->tp_version_tag;
                    choose_opcode(instr, TARGET_EXACT_INT);
                }
            }
            static void second(PyObject *object, Cache *cache,
                               _Py_CODEUNIT *instr) {
                if (PyLong_CheckExact(object)) {
                    cache->counter = 1;
                    choose_opcode(instr, TARGET_EXACT_INT);
                }
            }
        """
        with self.assertRaisesRegex(SourceEffectError, "ambiguous"):
            self._index(source).query_capability(
                ProofCapabilityQuery(
                    "installer-establishes-cache-invariant",
                    installed_target="TARGET_EXACT_INT",
                )
            )



    def test_indirect_iterator_call_is_classified_by_def_use(self) -> None:
        source = """
            static int renamed(PyObject *object) {
                unaryfunc step = Py_TYPE(object)->tp_iternext;
                if (step == NULL) return -1;
                PyObject *result = step(object);
                if (result == NULL) {
                    _PyErr_Clear(tstate);
                    JUMPBY(1);
                    DISPATCH();
                }
                return 0;
            }
        """
        index = self._index(source)
        region = index.unique(
            CapabilityQuery(
                region_kinds=("function",),
                required_atomic_contracts=(
                    "control-transfer", "exception-boundary",
                    "iterator-boundary",
                ),
                required_field_kinds=("iterator-state",),
                reject_unknown_calls=True,
            ),
            purpose="indirect iterator dispatch",
        )
        indirect = tuple(
            effect
            for effect in region.effects_of("call")
            if effect.atomic_contract_id == "iterator-boundary"
        )
        self.assertEqual(len(indirect), 1)
        self.assertNotIn(indirect[0], region.unknown_calls)

        binding = index.query_capability(
            ProofCapabilityQuery("iterator-dispatch-safety")
        )
        self.assertTrue(binding.atomic_contract_hash)
        self.assertTrue(binding.interprocedural_binding_hash)

    def test_unbound_indirect_iterator_call_fails_closed(self) -> None:
        source = """
            static int renamed(PyObject *object) {
                unaryfunc step = object->unreviewed_slot;
                if (step == NULL) return -1;
                return step(object) == NULL;
            }
        """
        index = self._index(source)
        self.assertFalse(
            index.matching(
                CapabilityQuery(
                    region_kinds=("function",),
                    required_atomic_contracts=("iterator-boundary",),
                    reject_unknown_calls=True,
                )
            )
        )

    def test_tokenizer_fallback_masks_multiline_c_literal_contents(self) -> None:
        index = self._index(
            '''
            static const char *doc = "prefix\\
@classmethod";
            static void renamed(_Py_CODEUNIT *instr) {
                choose_opcode(instr, TARGET_LITERAL_SAFE);
            }
            '''
        )
        self.assertEqual(
            index.installing("TARGET_LITERAL_SAFE").provenance_name,
            "renamed",
        )

    def test_macro_cache_layout_is_not_an_unknown_composed_call(self) -> None:
        index = self._index(
            '''
            op(_PART_A, (--)) {}
            op(_PART_B, (--)) {}
            macro(TARGET_MACRO) = _PART_A + unused/3 + _PART_B;
            '''
        )
        macro = index.unique(
            CapabilityQuery(
                region_kinds=("macro",),
                required_effect_kinds=("compose", "cache-skip"),
                required_atomic_contracts=("inline-cache-layout",),
            ),
            purpose="macro with inline-cache layout",
        )
        self.assertEqual(
            tuple(effect.kind for effect in macro.effects),
            ("compose", "cache-skip", "compose"),
        )
        self.assertEqual(macro.effects_of("cache-skip")[0].value, "3")
        self.assertEqual(macro.unknown_calls, ())

    def test_ternary_opcode_install_records_both_branch_directions(self) -> None:
        index = self._index(
            '''
            static void renamed(int bound, _Py_CODEUNIT *instr) {
                specialize(instr, bound ? TARGET_TRUE : TARGET_FALSE);
            }
            '''
        )
        true_install = next(
            effect for effect in index.installing("TARGET_TRUE").effects_of("install")
            if effect.value == "TARGET_TRUE"
        )
        false_install = next(
            effect for effect in index.installing("TARGET_FALSE").effects_of("install")
            if effect.value == "TARGET_FALSE"
        )
        self.assertEqual(true_install.branch_directions, ("true",))
        self.assertEqual(false_install.branch_directions, ("false",))
        self.assertEqual(
            true_install.branch_conditions,
            false_install.branch_conditions,
        )

    def test_conditional_reaching_opcode_definitions_are_all_preserved(self) -> None:
        index = self._index(
            '''
            static void renamed(int bound, _Py_CODEUNIT *instr) {
                int opcode;
                if (bound) {
                    opcode = TARGET_TRUE;
                }
                else {
                    opcode = TARGET_FALSE;
                }
                specialize(instr, opcode);
            }
            '''
        )
        self.assertTrue(index.installing("TARGET_TRUE"))
        self.assertTrue(index.installing("TARGET_FALSE"))
        directions = {
            target: next(
                effect for effect in index.installing(target).effects_of("install")
                if effect.value == target
            ).branch_directions
            for target in ("TARGET_TRUE", "TARGET_FALSE")
        }
        self.assertEqual(directions["TARGET_TRUE"], ("true",))
        self.assertEqual(directions["TARGET_FALSE"], ("false",))

    def test_local_variable_named_opcode_is_not_an_installation(self) -> None:
        index = self._index(
            '''
            static int observe(int opcode) {
                int result = opcode + 1;
                return result;
            }
            '''
        )
        self.assertFalse(
            any(region.effects_of("install") for region in index.regions)
        )

    @staticmethod
    def _guard_selected_contracts() -> dict[str, AtomicContract]:
        return {
            "prepare": AtomicContract(
                "path-prefix", "pure", False, "test path prefix"
            ),
            "selected": AtomicContract(
                "path-selector", "predicate", False,
                "test selected-path predicate",
            ),
            "enter": AtomicContract(
                "frame-entry", "frame", True, "test frame entry"
            ),
            "dispatch": AtomicContract(
                "checked-frame-dispatch", "control", True,
                "test checked dispatch",
            ),
            "fallback": AtomicContract(
                "generic-call-boundary", "call", True,
                "test unselected fallback",
            ),
            "prior": AtomicContract(
                "prior-selector", "predicate", False,
                "test prior selector",
            ),
            "noise": AtomicContract(
                "unrelated-side-effect", "write", True,
                "test unrelated observable effect",
            ),
        }

    @staticmethod
    def _guard_selected_query(
        *,
        prefix_policy: str = "pre-branch-and-condition-evaluation",
        require_contiguous_span: bool = False,
    ) -> GuardSelectedBranchQuery:
        return GuardSelectedBranchQuery(
            required_descendant_atomic_contracts=(
                "frame-entry", "checked-frame-dispatch",
            ),
            required_selected_atomic_contracts=(
                "path-prefix", "path-selector", "frame-entry",
                "checked-frame-dispatch",
            ),
            forbidden_selected_atomic_contracts=(
                "generic-call-boundary",
            ),
            prefix_policy=prefix_policy,
            require_contiguous_span=require_contiguous_span,
        )

    @staticmethod
    def _terminal_fallthrough_query(
        *, selected_instruction: str = "CALL",
    ) -> GuardSelectedBranchQuery:
        return GuardSelectedBranchQuery(
            direction="false",
            required_descendant_atomic_contracts=(
                "frame-entry", "checked-frame-dispatch",
            ),
            required_selected_atomic_contracts=(
                "path-prefix", "path-selector",
                "generic-call-boundary",
            ),
            forbidden_selected_atomic_contracts=(
                "frame-entry", "checked-frame-dispatch",
            ),
            prefix_policy="terminal-complement-fallthrough",
            selected_instruction=selected_instruction,
        )

    def test_guard_selected_branch_excludes_later_fallback(self) -> None:
        base = """
            static void route(void *value) {
                prepare(value);
                if (selected(value)) {
                    enter(value);
                    dispatch(value);
                }
                fallback(value);
            }
        """
        changed = base.replace("fallback(value)", "unreviewed(value)")
        before_index = self._index(
            base, source_contracts=self._guard_selected_contracts()
        )
        after_index = self._index(
            changed, source_contracts=self._guard_selected_contracts()
        )
        before_region = next(
            region for region in before_index.regions
            if region.provenance_name == "route"
        )
        after_region = next(
            region for region in after_index.regions
            if region.provenance_name == "route"
        )
        def selected_and_fallback_edges(region):
            by_subject = {
                effect.subject: effect
                for effect in region.effects_of("call")
            }
            selected_subject = "enter"
            fallback_subject = (
                "fallback"
                if "fallback" in by_subject
                else "unreviewed"
            )
            return tuple(
                SourceCallGraphEdge(
                    caller_semantic_hash=region.semantic_hash,
                    callee_semantic_hash=f"callee-{subject}",
                    call_order=index,
                    argument_bindings=(),
                    source_file=region.span.source_file,
                    source_line=by_subject[subject].source_line,
                )
                for index, subject in enumerate((
                    selected_subject, fallback_subject
                ))
            )
        before_slice, before = before_index.bind_guard_selected_branch(
            "test-selected-frame-path",
            (before_region,),
            self._guard_selected_query(),
            call_edges=selected_and_fallback_edges(before_region),
        )
        after_slice, after = after_index.bind_guard_selected_branch(
            "test-selected-frame-path",
            (after_region,),
            self._guard_selected_query(),
            call_edges=selected_and_fallback_edges(after_region),
        )
        self.assertEqual(before_slice.direction, "true")
        self.assertEqual(
            before.path_predicates,
            ((before_slice.condition, "true"),),
        )
        self.assertNotIn(
            "generic-call-boundary",
            before_slice.selected_atomic_contracts,
        )
        self.assertEqual(len(before_slice.selected_call_edges), 1)
        self.assertEqual(
            before_slice.selected_call_edges[0].source_line,
            next(
                effect.source_line
                for effect in before_region.effects_of("call")
                if effect.subject == "enter"
            ),
        )
        self.assertEqual(
            before.source_effect_semantic_hash,
            after.source_effect_semantic_hash,
        )
        self.assertEqual(
            before.interprocedural_binding_hash,
            after.interprocedural_binding_hash,
        )
        self.assertEqual(before.source_content_hash, after.source_content_hash)
        self.assertEqual(
            before_slice.selected_source_spans,
            after_slice.selected_source_spans,
        )

    def test_guard_selected_branch_requires_selected_prefix_contract(self) -> None:
        index = self._index(
            """
            static void route(void *value) {
                if (selected(value)) {
                    enter(value);
                    dispatch(value);
                }
                fallback(value);
            }
            """,
            source_contracts=self._guard_selected_contracts(),
        )
        region = next(
            item for item in index.regions
            if item.provenance_name == "route"
        )
        with self.assertRaisesRegex(SourceEffectError, "missing"):
            index.guard_selected_branch_slice(
                (region,), self._guard_selected_query()
            )

    def test_guard_selected_contiguous_slice_rejects_enclosed_effect(self) -> None:
        index = self._index(
            """
            static void route(void *value) {
                prepare(value);
                if (prior(value)) {
                    noise(value);
                }
                if (selected(value)) {
                    enter(value);
                    dispatch(value);
                }
                fallback(value);
            }
            """,
            source_contracts=self._guard_selected_contracts(),
        )
        region = next(
            item for item in index.regions
            if item.provenance_name == "route"
        )
        with self.assertRaisesRegex(SourceEffectError, "missing"):
            index.guard_selected_branch_slice(
                (region,),
                self._guard_selected_query(
                    prefix_policy="unconditioned-to-first-descendant",
                    require_contiguous_span=True,
                ),
            )

    def test_terminal_complement_selects_implicit_false_fallthrough(
        self,
    ) -> None:
        base = """
            static void route(void *value) {
                prepare(value);
                if (selected(value)) {
                    enter(value);
                    unselected_detail(value);
                    dispatch(value);
                }
                fallback(value, opcode == INSTRUMENTED_CALL);
            }
        """
        changed = base.replace(
            "unselected_detail(value)",
            "unknown_frame_detail(value)",
        )
        indexes = tuple(
            self._index(
                source,
                source_contracts=self._guard_selected_contracts(),
            )
            for source in (base, changed)
        )
        bound = []
        slices = []
        for index in indexes:
            region = next(
                item for item in index.regions
                if item.provenance_name == "route"
            )
            selected, binding = index.bind_guard_selected_branch(
                "test-terminal-complement",
                (region,),
                self._terminal_fallthrough_query(),
            )
            slices.append(selected)
            bound.append(binding)
        selected = slices[0]
        self.assertEqual(selected.direction, "false")
        self.assertEqual(len(selected.path_predicates), 2)
        self.assertEqual(selected.path_predicates[-1], (
            "opcode == INSTRUMENTED_CALL", "false"
        ))
        self.assertIn(
            "generic-call-boundary", selected.selected_atomic_contracts
        )
        self.assertNotIn(
            "frame-entry", selected.selected_atomic_contracts
        )
        self.assertNotIn(
            "checked-frame-dispatch", selected.selected_atomic_contracts
        )
        self.assertGreaterEqual(len(selected.selected_source_spans), 2)
        self.assertEqual(
            bound[0].source_effect_semantic_hash,
            bound[1].source_effect_semantic_hash,
        )
        self.assertEqual(
            bound[0].interprocedural_binding_hash,
            bound[1].interprocedural_binding_hash,
        )
        self.assertEqual(
            bound[0].source_content_hash,
            bound[1].source_content_hash,
        )

    def test_terminal_complement_instruction_selector_uses_join_key(
        self,
    ) -> None:
        index = self._index(
            """
            static void route(void *value) {
                prepare(value);
                if (selected(value)) {
                    enter(value);
                    dispatch(value);
                }
                fallback(value, opcode == INSTRUMENTED_CALL);
            }
            """,
            source_contracts=self._guard_selected_contracts(),
        )
        region = next(
            item for item in index.regions
            if item.provenance_name == "route"
        )
        selected = index.guard_selected_branch_slice(
            (region,),
            self._terminal_fallthrough_query(
                selected_instruction="INSTRUMENTED_CALL"
            ),
        )
        self.assertEqual(selected.path_predicates[-1], (
            "opcode == INSTRUMENTED_CALL", "true"
        ))

    def test_terminal_complement_requires_terminal_capability(self) -> None:
        index = self._index(
            """
            static void route(void *value) {
                prepare(value);
                if (selected(value)) {
                    enter(value);
                }
                fallback(value, opcode == INSTRUMENTED_CALL);
            }
            """,
            source_contracts=self._guard_selected_contracts(),
        )
        region = next(
            item for item in index.regions
            if item.provenance_name == "route"
        )
        with self.assertRaisesRegex(SourceEffectError, "missing"):
            index.guard_selected_branch_slice(
                (region,), self._terminal_fallthrough_query()
            )

    def test_terminal_complement_requires_instruction_selector_evidence(
        self,
    ) -> None:
        index = self._index(
            """
            static void route(void *value) {
                prepare(value);
                if (selected(value)) {
                    enter(value);
                    dispatch(value);
                }
                fallback(value);
            }
            """,
            source_contracts=self._guard_selected_contracts(),
        )
        region = next(
            item for item in index.regions
            if item.provenance_name == "route"
        )
        with self.assertRaisesRegex(SourceEffectError, "missing"):
            index.guard_selected_branch_slice(
                (region,), self._terminal_fallthrough_query()
            )


if __name__ == "__main__":
    unittest.main()
