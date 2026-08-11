from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

from tools.cpython_specialize.cache_construction import (
    CacheConstructionError,
    _significant,
    build_cache_construction_report,
)
from tools.cpython_specialize.cache_rocq_codegen import (
    generate_cache_construction_rocq,
)
from tools.cpython_specialize.call_construction import (
    _bound_method_dispatcher_evidence,
    _discover_python_call_targets,
    _builtin_installation_evidence,
    _fixed_purpose_installation_evidence,
    _method_descriptor_installation_evidence,
    _non_py_installation_evidence,
    _one_arg_installation_evidence,
    build_call_construction_report,
)
from tools.cpython_specialize.call_construction_rocq_codegen import (
    generate_call_construction_rocq,
)
from tools.cpython_specialize.call_capability_construction import (
    build_builtin_fast_call_construction_report,
    build_fixed_purpose_one_arg_call_construction_report,
    build_method_descriptor_call_construction_report,
    build_non_python_general_call_construction_report,
    build_one_arg_builtin_class_call_construction_report,
    build_python_frame_call_construction_report,
    combine_call_capability_reports,
)
from tools.cpython_specialize.call_ex_construction import (
    NON_PY_TARGET as CALL_EX_NON_PY_TARGET,
    PY_TARGET as CALL_EX_PY_TARGET,
    _discover_call_ex_targets,
    build_call_ex_construction_report,
)
from tools.cpython_specialize.call_ex_construction_rocq_codegen import (
    CallExConstructionCodegenError,
    generate_call_ex_construction_rocq,
)
from tools.cpython_specialize.call_kw_construction import (
    BOUND_METHOD_TARGET as CALL_KW_BOUND_METHOD_TARGET,
    NON_PY_TARGET as CALL_KW_NON_PY_TARGET,
    PY_TARGET as CALL_KW_PY_TARGET,
    _discover_call_kw_targets,
    build_call_kw_construction_report,
)
from tools.cpython_specialize.call_kw_construction_rocq_codegen import (
    generate_call_kw_construction_rocq,
)
from tools.cpython_specialize.call_kw_capability_construction import (
    build_bound_method_call_kw_construction_report,
    build_non_python_call_kw_construction_report,
    build_python_frame_call_kw_construction_report,
    combine_call_kw_capability_reports,
)
from tools.cpython_specialize.call_kw_capability_construction_rocq_codegen import (
    generate_bound_method_call_kw_construction_rocq,
    generate_non_python_call_kw_construction_rocq,
    generate_python_frame_call_kw_construction_rocq,
)
from tools.cpython_specialize.call_purpose_construction import (
    BUILTIN_CLASS as CALL_PURPOSE_BUILTIN_CLASS,
    ISINSTANCE as CALL_PURPOSE_ISINSTANCE,
    LIST_APPEND as CALL_PURPOSE_LIST_APPEND,
    build_call_purpose_construction_report,
)
from tools.cpython_specialize.call_purpose_construction_rocq_codegen import (
    CallPurposeConstructionCodegenError,
    generate_call_purpose_construction_rocq,
)
from tools.cpython_specialize.contains_op_construction import (
    build_contains_op_construction_report,
)
from tools.cpython_specialize.contains_op_construction_rocq_codegen import (
    ContainsOpConstructionCodegenError,
    generate_contains_op_construction_rocq,
)
from tools.cpython_specialize.control_flow_construction import (
    JUMP_JIT,
    JUMP_NO_JIT,
    RESUME_CHECK,
    RESUME_CHECK_JIT,
    build_control_flow_construction_report,
)
from tools.cpython_specialize.control_flow_construction_rocq_codegen import (
    ControlFlowConstructionCodegenError,
    generate_control_flow_construction_rocq,
)
from tools.cpython_specialize.coverage_report import build_coverage_report
from tools.cpython_specialize.for_iter_construction import (
    build_for_iter_construction_report,
)
from tools.cpython_specialize.final_rules_construction import (
    build_final_rules_report,
)
from tools.cpython_specialize.final_rules_construction_rocq_codegen import (
    generate_call_alloc_init_rocq,
    generate_final_rules_rocq,
)
from tools.cpython_specialize.call_alloc_init_construction import (
    build_call_alloc_init_construction_report,
)
from tools.cpython_specialize.for_iter_construction_rocq_codegen import (
    ForIterConstructionCodegenError,
    generate_for_iter_construction_rocq,
)
from tools.cpython_specialize.get_iter_construction import (
    build_get_iter_construction_report,
)
from tools.cpython_specialize.get_iter_construction_rocq_codegen import (
    GetIterConstructionCodegenError,
    generate_get_iter_construction_rocq,
)
from tools.cpython_specialize.extractor import (
    analyze_cpython,
    analyze_cpython_source_file,
    extract_from_session,
    extract_specialization,
)
from tools.cpython_specialize.ir import SCHEMA_VERSION, FlushPart
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.installation_certificates import (
    build_installation_certificate_report,
)
from tools.cpython_specialize.installation_certificate_rocq_codegen import (
    generate_installation_certificate_rocq,
)
from tools.cpython_specialize.load_method_construction import (
    build_load_method_construction_report,
)
from tools.cpython_specialize.load_method_construction_rocq_codegen import (
    generate_load_method_construction_rocq,
)
from tools.cpython_specialize.load_class_construction import (
    build_load_class_construction_report,
)
from tools.cpython_specialize.load_class_construction_rocq_codegen import (
    generate_load_class_construction_rocq,
)
from tools.cpython_specialize.load_global_construction import (
    build_load_global_construction_report,
)
from tools.cpython_specialize.load_global_construction_rocq_codegen import (
    LoadGlobalConstructionCodegenError,
    generate_load_global_construction_rocq,
)
from tools.cpython_specialize.load_super_attr_construction import (
    _compiler_evidence as _load_super_attr_compiler_evidence,
    build_load_super_attr_construction_report,
)
from tools.cpython_specialize.load_super_attr_construction_rocq_codegen import (
    LoadSuperAttrConstructionCodegenError,
    generate_load_super_attr_construction_rocq,
)
from tools.cpython_specialize.obligations import build_obligation_report
from tools.cpython_specialize.patterns import build_pattern_report
from tools.cpython_specialize.legacy_rocq_codegen import (
    CodegenError,
    generate_legacy_rocq,
    registered_legacy_backends,
)
from tools.cpython_specialize.send_construction import (
    _marker_origin as _send_marker_origin,
    build_send_construction_report,
)
from tools.cpython_specialize.send_construction_rocq_codegen import (
    SendConstructionCodegenError,
    generate_send_construction_rocq,
)
from tools.cpython_specialize.store_attr_construction import (
    build_store_attr_construction_report,
)
from tools.cpython_specialize.store_attr_construction_rocq_codegen import (
    generate_store_attr_construction_rocq,
)
from tools.cpython_specialize.store_subscr_construction import (
    build_store_subscr_construction_report,
)
from tools.cpython_specialize.store_subscr_construction_rocq_codegen import (
    StoreSubscrConstructionCodegenError,
    generate_store_subscr_construction_rocq,
)
from tools.cpython_specialize.subscript_getitem_construction import (
    _cache_constructor_evidence,
    _type_invalidation_site,
    build_subscript_getitem_construction_report,
)
from tools.cpython_specialize.subscript_getitem_construction_rocq_codegen import (
    generate_subscript_getitem_construction_rocq,
)
from tools.cpython_specialize.to_bool_construction import (
    build_to_bool_always_true_construction_report,
)
from tools.cpython_specialize.to_bool_construction_rocq_codegen import (
    generate_to_bool_always_true_construction_rocq,
)
from tools.cpython_specialize.unicode_add_construction import (
    build_unicode_add_construction_report,
)
from tools.cpython_specialize.unicode_add_construction_rocq_codegen import (
    UnicodeAddConstructionCodegenError,
    generate_unicode_add_construction_rocq,
)
from tools.cpython_specialize.unpack_installation import (
    build_unpack_installation_report,
)
from tools.cpython_specialize.unpack_installation_rocq_codegen import (
    generate_unpack_installation_rocq,
)
from tools.cpython_specialize.version_invalidation import (
    build_type_invalidation_report,
    build_version_invalidation_report,
)
from tools.cpython_specialize.version_rocq_codegen import (
    generate_version_invalidation_rocq,
)
from tools.cpython_specialize.versioned_property import (
    build_versioned_property_report,
)
from tools.cpython_specialize.versioned_property_rocq_codegen import (
    generate_versioned_property_rocq,
)


class BinaryOpAddIntExtractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        repository = Path(__file__).resolve().parents[3]
        cls.cpython_root = Path(
            os.environ.get("CPYTHON_ROOT", repository.parent / "cpython-3.15.0b4")
        )
        if not cls.cpython_root.is_dir():
            raise unittest.SkipTest(f"CPython checkout not found: {cls.cpython_root}")
        cls.session = analyze_cpython(cls.cpython_root)
        cls.rule = extract_from_session(cls.session, "BINARY_OP_ADD_INT")

    def test_source_identity(self) -> None:
        self.assertEqual(self.rule.source.cpython_version, "3.15.0b4")
        self.assertEqual(
            self.rule.source.commit,
            "0a6fa6274a6c0ab38758302e85e1625920dbd2ad",
        )
        self.assertEqual(self.rule.source.file, "Python/bytecodes.c")

    def test_family_and_deopt_edge(self) -> None:
        self.assertEqual(self.rule.family, "BINARY_OP")
        self.assertEqual(self.rule.deopt.target, "BINARY_OP")

    def test_exact_compact_guards_cover_tos_and_nos(self) -> None:
        self.assertEqual(
            [(guard.stack_offsets, guard.predicate) for guard in self.rule.guards],
            [
                ((0,), "_PyLong_CheckExactAndCompact"),
                ((1,), "_PyLong_CheckExactAndCompact"),
            ],
        )

    def test_fast_helper_and_stack_inputs(self) -> None:
        self.assertEqual(self.rule.fast_action.kind, "uop")
        self.assertEqual(self.rule.fast_action.uop, "_BINARY_OP_ADD_INT")
        self.assertEqual(self.rule.fast_action.helper, "_PyCompactLong_Add")
        self.assertEqual(self.rule.fast_action.semantic_operation, "add")
        self.assertEqual(self.rule.fast_action.inputs, ("left", "right"))
        self.assertIn("_PyCompactLong_Add", self.rule.fast_action.body)

    def test_fast_action_assertions_are_typed_and_stack_bound(self) -> None:
        self.assertEqual(
            [
                (
                    item.predicate,
                    item.semantic_kind,
                    item.stack_operands,
                    item.stack_offsets,
                    item.stack_offset_expressions,
                )
                for item in self.rule.fast_action.preconditions
            ],
            [
                ("PyLong_CheckExact", "exact-int", ("left",), (1,), ("1",)),
                ("PyLong_CheckExact", "exact-int", ("right",), (0,), ("0",)),
                (
                    "_PyLong_BothAreCompact",
                    "compact-int-pair",
                    ("left", "right"),
                    (1, 0),
                    ("1", "0"),
                ),
            ],
        )

    def test_excluded_allocation_exit_is_preserved_in_ir(self) -> None:
        allocation_exit = next(
            exit_condition
            for exit_condition in self.rule.exits
            if exit_condition.classification == "allocation_failure"
        )
        self.assertEqual(allocation_exit.uop, "_BINARY_OP_ADD_INT")
        self.assertIn("PyStackRef_IsNull", allocation_exit.condition)

    def test_null_sentinel_and_exact_arg_checks_are_specialization_guards(
        self,
    ) -> None:
        exact_call = extract_from_session(self.session, "CALL_PY_EXACT_ARGS")
        exact_arg_guard = next(
            guard
            for guard in exact_call.guards
            if guard.uop == "_CHECK_FUNCTION_EXACT_ARGS"
        )
        self.assertEqual(
            exact_arg_guard.condition,
            "code -> co_argcount != oparg + "
            "( ! PyStackRef_IsNull ( self_or_null ) )",
        )
        self.assertEqual(exact_arg_guard.stack_offsets, (2, 1))
        self.assertEqual(
            exact_arg_guard.stack_offset_expressions,
            ("oparg + 1", "oparg"),
        )
        version_guard = next(
            guard
            for guard in exact_call.guards
            if guard.condition == "func -> func_version != func_version"
        )
        self.assertEqual(version_guard.stack_offset_expressions, ("oparg + 1",))
        call_len = extract_from_session(self.session, "CALL_LEN")
        null_guard = next(
            guard for guard in call_len.guards if guard.uop == "_GUARD_NOS_NULL"
        )
        self.assertEqual(
            null_guard.condition,
            "! PyStackRef_IsNull ( null )",
        )

        allocation_exits = [
            exit_condition
            for name in (
                "BINARY_OP_ADD_INT",
                "BINARY_OP_MULTIPLY_INT",
                "BINARY_OP_SUBTRACT_INT",
            )
            for exit_condition in extract_from_session(self.session, name).exits
            if exit_condition.classification == "allocation_failure"
        ]
        self.assertEqual(len(allocation_exits), 3)
        self.assertTrue(
            all(
                exit_condition.condition == "PyStackRef_IsNull ( res )"
                for exit_condition in allocation_exits
            )
        )

    def test_recursion_counter_accesses_are_extracted_from_uop_bodies(
        self,
    ) -> None:
        exact_call = extract_from_session(self.session, "CALL_PY_EXACT_ARGS")
        push = next(
            part
            for part in exact_call.parts
            if getattr(part, "name", None) == "_PUSH_FRAME"
        )
        self.assertEqual(len(push.body_sha256), 64)
        self.assertEqual(
            [
                (
                    access.target,
                    access.access_kind,
                    access.delta,
                    access.condition,
                )
                for access in push.state_counter_accesses
            ],
            [("tstate->py_recursion_remaining", "postfix-decrement", -1, "")],
        )

        alloc = extract_from_session(
            self.session, "CALL_ALLOC_AND_ENTER_INIT"
        )
        effects = {
            part.name: part.state_counter_accesses
            for part in alloc.parts
            if getattr(part, "name", None)
            in {"_CREATE_INIT_FRAME", "_PUSH_FRAME"}
        }
        self.assertEqual(set(effects), {"_CREATE_INIT_FRAME", "_PUSH_FRAME"})
        for accesses in effects.values():
            self.assertEqual(len(accesses), 1)
            self.assertEqual(accesses[0].access_kind, "postfix-decrement")
            self.assertEqual(accesses[0].delta, -1)
            self.assertEqual(accesses[0].condition, "")

    def test_changed_recursion_counter_write_is_extracted_fail_closed(
        self,
    ) -> None:
        source_path = self.cpython_root / "Python" / "bytecodes.c"
        source = source_path.read_text()
        start = source.index("        op(_PUSH_FRAME")
        end = source.index(
            "        macro(CALL_BOUND_METHOD_EXACT_ARGS)", start
        )
        push_body = source[start:end]
        original = "tstate->py_recursion_remaining--;"
        self.assertEqual(push_body.count(original), 1)
        mutated_body = push_body.replace(
            original,
            "tstate->py_recursion_remaining -= 2;",
        )
        mutated_source = source[:start] + mutated_body + source[end:]

        with tempfile.TemporaryDirectory(
            prefix="recursion-counter-mutation-"
        ) as temporary:
            bytecodes = Path(temporary) / "bytecodes.c"
            bytecodes.write_text(mutated_source)
            session = analyze_cpython_source_file(
                self.cpython_root, bytecodes
            )
            rule = extract_from_session(session, "CALL_PY_EXACT_ARGS")

        push = next(
            part
            for part in rule.parts
            if getattr(part, "name", None) == "_PUSH_FRAME"
        )
        self.assertEqual(len(push.state_counter_accesses), 1)
        access = push.state_counter_accesses[0]
        self.assertEqual(access.access_kind, "unsupported-write")
        self.assertEqual(access.delta, 0)

    def test_macro_expansion_is_preserved(self) -> None:
        self.assertEqual(
            [part.name for part in self.rule.parts],
            [
                "_GUARD_TOS_INT",
                "_GUARD_NOS_INT",
                "unused/5",
                "_BINARY_OP_ADD_INT",
                "_POP_TOP_INT",
                "_POP_TOP_INT",
            ],
        )

    def test_with_hint_recovers_guards_from_enclosing_if_blocks(self) -> None:
        rule = extract_from_session(self.session, "LOAD_ATTR_WITH_HINT")
        guards = [guard.condition for guard in rule.guards]
        for fragment in (
            "tp_version_tag",
            "dict == NULL",
            "hint >=",
            "dk_kind != DICT_KEYS_UNICODE",
            "me_key ) != name",
            "attr_o == NULL",
        ):
            self.assertTrue(
                any(fragment in guard for guard in guards),
                f"missing recovered guard: {fragment}",
            )
        excluded = [
            item
            for item in rule.exits
            if item.classification == "free_threaded_retry"
        ]
        self.assertEqual(len(excluded), 2)
        self.assertTrue(
            any("_Py_IsOwnedByCurrentThread" in item.condition for item in excluded)
        )
        self.assertTrue(any("! increfed" in item.condition for item in excluded))
        generated = generate_legacy_rocq(rule, build_installation_report(self.cpython_root))
        self.assertIn("Module LoadAttrWithHintExtracted", generated)
        self.assertIn("hint_installed_cache_sound", generated)
        self.assertIn("extracted_conditional_contextual_refinement", generated)

    def test_instance_value_recovers_free_threaded_retry_condition(self) -> None:
        rule = extract_from_session(self.session, "LOAD_ATTR_INSTANCE_VALUE")
        retry = next(
            item
            for item in rule.exits
            if item.classification == "free_threaded_retry"
        )
        self.assertEqual(retry.condition, "! increfed")

    def test_module_cache_rule_has_checked_backend(self) -> None:
        rule = extract_from_session(self.session, "LOAD_ATTR_MODULE")
        self.assertEqual(
            [part.name for part in rule.parts],
            [
                "unused/1",
                "_LOAD_ATTR_MODULE",
                "_POP_TOP",
                "unused/5",
                "_PUSH_NULL_CONDITIONAL",
            ],
        )
        self.assertEqual(
            [guard.uop for guard in rule.guards],
            ["_LOAD_ATTR_MODULE", "_LOAD_ATTR_MODULE", "_LOAD_ATTR_MODULE"],
        )
        generated = generate_legacy_rocq(rule, build_installation_report(self.cpython_root))
        self.assertIn("Module LoadAttrModuleExtracted", generated)
        self.assertIn("module_installed_cache_sound", generated)
        self.assertIn("extracted_dispatch_matches_generic", generated)

    def test_rocq_backend_emits_executable_rule(self) -> None:
        installations = build_installation_report(self.cpython_root)
        generated = generate_legacy_rocq(self.rule, installations)
        self.assertIn("specialization installation path was checked", generated)
        self.assertIn("Python/specialize.c:2394", generated)
        self.assertIn("Definition extracted_guard", generated)
        self.assertIn("is_exact_compact_int slot1", generated)
        self.assertIn("trusted_PyCompactLong_Add lhs rhs", generated)
        self.assertIn("Definition extracted_dispatch", generated)
        self.assertIn("Theorem extracted_add_int_refinement", generated)
        self.assertIn("Definition extracted_proof_obligations", generated)
        self.assertIn("Definition extracted_action_precondition", generated)
        self.assertIn("Theorem extracted_guard_sufficient", generated)
        self.assertNotIn("add_int_guard_sufficient", generated)
        self.assertNotIn("CPythonAddInt.fast_path_precondition", generated)
        self.assertIn("extracted_conditional_contextual_refinement", generated)
        self.assertIn("Theorem extracted_dispatch_matches_generic", generated)

    def test_unpack_tuple_extracts_direct_body_and_both_exits(self) -> None:
        rule = extract_from_session(self.session, "UNPACK_SEQUENCE_TUPLE")
        self.assertEqual(rule.family, "UNPACK_SEQUENCE")
        self.assertEqual(
            [(guard.uop, guard.exit_kind, guard.predicate) for guard in rule.guards],
            [
                ("_GUARD_TOS_TUPLE", "EXIT_IF", "PyTuple_CheckExact"),
                ("_UNPACK_SEQUENCE_TUPLE", "EXIT_IF", None),
            ],
        )
        self.assertEqual(rule.fast_action.uop, "_UNPACK_SEQUENCE_TUPLE")
        self.assertIsNone(rule.fast_action.helper)
        self.assertIn("PyTuple_GET_SIZE", rule.fast_action.body)
        self.assertEqual(
            rule.fast_action.trusted_contract,
            "trusted:uop:_UNPACK_SEQUENCE_TUPLE",
        )
        generated = generate_legacy_rocq(rule)
        self.assertIn("Definition extracted_specialized_unpack", generated)
        self.assertIn("Theorem extracted_unpack_tuple_refinement", generated)
        self.assertIn("Definition extracted_proof_obligations", generated)
        self.assertIn("extracted_framework_dispatch_matches_generic", generated)
        self.assertIn("Theorem extracted_dispatch_matches_generic", generated)

    def test_unpack_list_recovers_type_lock_and_arity_guards(self) -> None:
        rule = extract_from_session(self.session, "UNPACK_SEQUENCE_LIST")
        self.assertEqual(rule.family, "UNPACK_SEQUENCE")
        self.assertEqual(
            [
                (guard.uop, guard.exit_kind, guard.predicate, guard.condition)
                for guard in rule.guards
            ],
            [
                (
                    "_GUARD_TOS_LIST",
                    "EXIT_IF",
                    "PyList_CheckExact",
                    "! PyList_CheckExact ( o )",
                ),
                (
                    "_UNPACK_SEQUENCE_LIST",
                    "DEOPT_IF",
                    "LOCK_OBJECT",
                    "! LOCK_OBJECT ( seq_o )",
                ),
                (
                    "_UNPACK_SEQUENCE_LIST",
                    "DEOPT_IF",
                    None,
                    "PyList_GET_SIZE ( seq_o ) != oparg",
                ),
            ],
        )
        self.assertEqual(
            rule.fast_action.trusted_contract,
            "trusted:uop:_UNPACK_SEQUENCE_LIST",
        )
        generated = generate_legacy_rocq(
            rule, build_installation_report(self.cpython_root)
        )
        self.assertIn("Module UnpackSequenceListExtracted", generated)
        self.assertIn("lock_available &&", generated)
        self.assertIn("unpack_list_guard_sufficient", generated)
        self.assertIn("extracted_framework_dispatch_matches_generic", generated)

    def test_unpack_two_tuple_uses_source_derived_fixed_operand(self) -> None:
        report = build_unpack_installation_report(self.cpython_root)
        constructions = {
            item.target_opcode: item for item in report.constructions
        }
        two_tuple = constructions["UNPACK_SEQUENCE_TWO_TUPLE"]
        self.assertEqual(two_tuple.fixed_arity, 2)
        self.assertTrue(two_tuple.fixed_arity_branch)
        self.assertTrue(two_tuple.arity_gate.failure_branch_returns)
        self.assertEqual(
            [
                (fact.condition, fact.branch_taken)
                for fact in two_tuple.installation_branch_facts
            ],
            [
                ("PyTuple_CheckExact ( seq )", True),
                ("PyTuple_GET_SIZE ( seq ) == 2", True),
            ],
        )

        certificate = generate_unpack_installation_rocq(report)
        self.assertIn("Definition two_tuple_installed_oparg : nat := 2", certificate)
        self.assertIn("two_tuple_installed_oparg_is_two", certificate)
        self.assertNotIn("Axiom ", certificate)
        self.assertNotIn("Parameter ", certificate)

        rule = extract_from_session(self.session, "UNPACK_SEQUENCE_TWO_TUPLE")
        self.assertEqual(
            [guard.condition for guard in rule.guards],
            [
                "! PyTuple_CheckExact ( o )",
                "PyTuple_GET_SIZE ( seq_o ) != 2",
            ],
        )
        generated = generate_legacy_rocq(
            rule, build_installation_report(self.cpython_root)
        )
        self.assertIn(
            "Definition extracted_oparg : nat := two_tuple_installed_oparg",
            generated,
        )
        self.assertIn("unpack_two_tuple_guard_sufficient", generated)
        self.assertIn("extracted_framework_dispatch_matches_generic", generated)

    def test_store_attr_slot_joins_construction_cache_and_execution(self) -> None:
        report = build_store_attr_construction_report(self.cpython_root)
        slot = report.slot
        self.assertEqual(
            [(item.name, item.offset, item.size) for item in report.cache_layout],
            [("counter", 0, 1), ("version", 1, 2), ("index", 3, 1)],
        )
        self.assertEqual(slot.construction_function, "_Py_Specialize_StoreAttr")
        self.assertEqual(slot.construction_case, "OBJECT_SLOT")
        self.assertEqual(slot.descriptor_analysis_function, "analyze_descriptor_store")
        self.assertEqual(slot.install_source_line, 1087)
        self.assertEqual(
            [
                (
                    item.offset,
                    item.size,
                    item.layout_field,
                    item.written_value,
                    item.execution_name,
                )
                for item in slot.cache_bindings
            ],
            [
                (1, 2, "version", "tp_version", "type_version"),
                (3, 1, "index", "( uint16_t ) offset", "index"),
            ],
        )
        checks = [item.condition for item in slot.failure_checks]
        for fragment in (
            "_PyType_IsReady",
            "PyModule_CheckExact",
            "tp_version == 0",
            "PyObject_TypeCheck",
            "_Py_AFTER_ITEMS",
            "Py_READONLY",
            "offset != ( uint16_t ) offset",
        ):
            self.assertTrue(any(fragment in condition for condition in checks))

        certificate = generate_store_attr_construction_rocq(report)
        self.assertIn("Record InstalledInput", certificate)
        self.assertIn("Theorem installed_cache_sound", certificate)
        self.assertIn('["tp_version"; "( uint16_t ) offset"]', certificate)
        self.assertIn("Record InstanceValueInstalledInput", certificate)
        self.assertIn("Record WithHintInstalledInput", certificate)
        self.assertIn("instance_value_installed_cache_sound", certificate)
        self.assertIn("with_hint_installed_cache_sound", certificate)
        self.assertNotIn("Axiom ", certificate)
        self.assertNotIn("Parameter ", certificate)

    def test_store_attr_managed_paths_join_absent_routing_and_cache(self) -> None:
        report = build_store_attr_construction_report(self.cpython_root)
        expected = {
            "STORE_ATTR_INSTANCE_VALUE": (
                report.instance_value,
                "specialize_dict_access_inline",
                658,
                "( uint16_t ) offset",
                "offset",
                ((0,), (0,), (0,)),
            ),
            "STORE_ATTR_WITH_HINT": (
                report.with_hint,
                "specialize_dict_access_hint",
                690,
                "( uint16_t ) index",
                "hint",
                ((0,), (1, 0), (1, 0), (1, 0), (1, 0), (1, 0)),
            ),
        }
        for opcode, (
            construction,
            function,
            install_line,
            written_index,
            execution_index,
            stack_offsets,
        ) in expected.items():
            with self.subTest(opcode=opcode):
                self.assertEqual(construction.construction_function, function)
                self.assertEqual(construction.install_source_line, install_line)
                self.assertEqual(construction.target_origin_line, 1114)
                self.assertEqual(
                    construction.target_origin_switch_cases, ("ABSENT",)
                )
                self.assertEqual(
                    [
                        (
                            item.offset,
                            item.size,
                            item.layout_field,
                            item.written_value,
                            item.execution_name,
                        )
                        for item in construction.cache_bindings
                    ],
                    [
                        (1, 2, "version", "tp_version", "type_version"),
                        (3, 1, "index", written_index, execution_index),
                    ],
                )
                self.assertEqual(
                    construction.execution_guard_stack_offsets, stack_offsets
                )
        self.assertEqual(
            [item.branch_taken for item in report.instance_value.routing_path_conditions],
            [False, True, True],
        )
        self.assertEqual(
            [item.branch_taken for item in report.with_hint.routing_path_conditions],
            [False, False, False],
        )

    def test_store_attr_slot_backend_uses_source_certified_contract(self) -> None:
        rule = extract_from_session(self.session, "STORE_ATTR_SLOT")
        self.assertEqual(rule.family, "STORE_ATTR")
        self.assertEqual(
            [part.name for part in rule.parts],
            [
                "unused/1",
                "_RECORD_TOS_TYPE",
                "_GUARD_TYPE_VERSION",
                "_STORE_ATTR_SLOT",
                "_POP_TOP",
            ],
        )
        self.assertEqual(
            [guard.condition for guard in rule.guards],
            [
                "FT_ATOMIC_LOAD_UINT_RELAXED ( tp -> tp_version_tag ) != type_version",
                "! LOCK_OBJECT ( owner_o )",
            ],
        )
        generated = generate_legacy_rocq(
            rule, build_installation_report(self.cpython_root)
        )
        self.assertIn("Module StoreAttrSlotExtracted", generated)
        self.assertIn("apply installed_cache_sound", generated)
        self.assertIn("Theorem extracted_refinement", generated)
        self.assertIn("Theorem extracted_dispatch_matches_generic", generated)

    def test_store_attr_managed_backends_use_source_certified_contracts(self) -> None:
        installations = build_installation_report(self.cpython_root)
        expected = {
            "STORE_ATTR_INSTANCE_VALUE": (
                "StoreAttrInstanceValueExtracted",
                "instance_value_installed_cache_sound",
                "instance_value_guarded_refinement",
            ),
            "STORE_ATTR_WITH_HINT": (
                "StoreAttrWithHintExtracted",
                "with_hint_installed_cache_sound",
                "with_hint_guarded_refinement",
            ),
        }
        for opcode, (module, construction_sound, refinement) in expected.items():
            with self.subTest(opcode=opcode):
                rule = extract_from_session(self.session, opcode)
                generated = generate_legacy_rocq(rule, installations)
                self.assertIn(f"Module {module}", generated)
                self.assertIn(f"apply {construction_sound}", generated)
                self.assertIn(f"apply {refinement}", generated)
                self.assertIn("Theorem extracted_dispatch_matches_generic", generated)

    def test_store_attr_instance_backend_rejects_owner_stack_alias_drift(self) -> None:
        rule = extract_from_session(self.session, "STORE_ATTR_INSTANCE_VALUE")
        changed_lock = replace(rule.guards[0], stack_offsets=(1,))
        changed_rule = replace(
            rule, guards=(changed_lock,) + rule.guards[1:]
        )
        with self.assertRaisesRegex(CodegenError, "guard stack dataflow changed"):
            generate_legacy_rocq(
                changed_rule, build_installation_report(self.cpython_root)
            )

    def test_store_attr_managed_backend_rejects_absent_provenance_drift(self) -> None:
        report = build_installation_report(self.cpython_root)
        changed_sites = tuple(
            replace(
                site,
                target_provenance=tuple(
                    replace(provenance, switch_cases=())
                    if provenance.target == "STORE_ATTR_INSTANCE_VALUE"
                    else provenance
                    for provenance in site.target_provenance
                ),
            )
            if site.function == "specialize_dict_access_inline"
            else site
            for site in report.sites
        )
        changed_report = replace(report, sites=changed_sites)
        rule = extract_from_session(self.session, "STORE_ATTR_INSTANCE_VALUE")
        with self.assertRaisesRegex(CodegenError, "installation path changed"):
            generate_legacy_rocq(rule, changed_report)

    def test_multiply_int_reuses_parameterized_integer_backend(self) -> None:
        rule = extract_from_session(self.session, "BINARY_OP_MULTIPLY_INT")
        self.assertEqual(rule.fast_action.helper, "_PyCompactLong_Multiply")
        generated = generate_legacy_rocq(rule)
        self.assertIn("Module BinaryOpMultiplyIntExtracted", generated)
        self.assertIn("trusted_PyCompactLong_Multiply lhs rhs", generated)
        self.assertIn("Definition extracted_proof_obligations", generated)
        self.assertIn("Theorem extracted_multiply_int_refinement", generated)

    def test_subtract_int_reuses_parameterized_integer_backend(self) -> None:
        rule = extract_from_session(self.session, "BINARY_OP_SUBTRACT_INT")
        self.assertEqual(rule.fast_action.helper, "_PyCompactLong_Subtract")
        generated = generate_legacy_rocq(rule)
        self.assertIn("Module BinaryOpSubtractIntExtracted", generated)
        self.assertIn("trusted_PyCompactLong_Subtract lhs rhs", generated)
        self.assertIn("Theorem extracted_subtract_int_refinement", generated)

    def test_float_pattern_reuses_parameterized_direct_uop_backend(self) -> None:
        expected = {
            "BINARY_OP_ADD_FLOAT": (
                "BinaryOpAddFloatExtracted",
                "trusted_BinaryOpAddFloat lhs rhs",
                "extracted_add_float_refinement",
            ),
            "BINARY_OP_MULTIPLY_FLOAT": (
                "BinaryOpMultiplyFloatExtracted",
                "trusted_BinaryOpMultiplyFloat lhs rhs",
                "extracted_multiply_float_refinement",
            ),
            "BINARY_OP_SUBTRACT_FLOAT": (
                "BinaryOpSubtractFloatExtracted",
                "trusted_BinaryOpSubtractFloat lhs rhs",
                "extracted_subtract_float_refinement",
            ),
        }
        for opcode, (module, action, theorem) in expected.items():
            with self.subTest(opcode=opcode):
                rule = extract_from_session(self.session, opcode)
                self.assertEqual(
                    [guard.predicate for guard in rule.guards],
                    ["PyFloat_CheckExact", "PyFloat_CheckExact"],
                )
                self.assertIsNone(rule.fast_action.helper)
                self.assertEqual(
                    rule.fast_action.semantic_operation,
                    opcode.removeprefix("BINARY_OP_")
                    .removesuffix("_FLOAT")
                    .lower(),
                )
                generated = generate_legacy_rocq(rule)
                self.assertIn(f"Module {module}", generated)
                self.assertIn(action, generated)
                self.assertIn(theorem, generated)
                self.assertIn(
                    '"allocation_failure:ERROR_NO_POP"', generated
                )
                self.assertEqual(
                    [
                        (effect.primitive, effect.classification)
                        for effect in rule.runtime_effects
                        if effect.uop == rule.fast_action.uop
                    ],
                    [("ERROR_NO_POP", "allocation_failure")],
                )

    def test_compare_backends_bind_extracted_guards_and_dispatch(self) -> None:
        installations = build_installation_report(self.cpython_root)
        expected = {
            "COMPARE_OP_INT": (
                "CompareOpIntExtracted",
                ["_PyLong_CheckExactAndCompact"] * 2,
                "CInt",
                "_COMPARE_OP_INT",
            ),
            "COMPARE_OP_FLOAT": (
                "CompareOpFloatExtracted",
                ["PyFloat_CheckExact"] * 2,
                "CFloat",
                "_COMPARE_OP_FLOAT",
            ),
            "COMPARE_OP_STR": (
                "CompareOpStrExtracted",
                ["PyUnicode_CheckExact"] * 2,
                "CString",
                "_COMPARE_OP_STR",
            ),
        }
        for opcode, (module, predicates, kind, action) in expected.items():
            with self.subTest(opcode=opcode):
                rule = extract_from_session(self.session, opcode)
                self.assertEqual(rule.family, "COMPARE_OP")
                self.assertEqual(rule.deopt.target, "COMPARE_OP")
                self.assertEqual(
                    [guard.predicate for guard in rule.guards], predicates
                )
                self.assertEqual(rule.fast_action.uop, action)
                generated = generate_legacy_rocq(rule, installations)
                self.assertIn(f"Module {module}", generated)
                self.assertIn(f"extracted_kind : compare_kind := {kind}", generated)
                self.assertIn("extracted_guard_sufficient", generated)
                self.assertIn("extracted_refinement", generated)
                self.assertIn("extracted_deopt_preservation", generated)
                self.assertIn("extracted_dispatch_matches_generic", generated)
                self.assertIn(
                    "extracted_installed_dispatch_matches_generic", generated
                )
                self.assertIn("_Py_Specialize_CompareOp", generated)

    def test_to_bool_family_uses_one_parameterized_semantic_schema(self) -> None:
        installations = build_installation_report(self.cpython_root)
        expected = {
            "TO_BOOL_BOOL": ("ToBoolBoolExtracted", "KBool"),
            "TO_BOOL_INT": ("ToBoolIntExtracted", "KInt"),
            "TO_BOOL_LIST": ("ToBoolListExtracted", "KList"),
            "TO_BOOL_NONE": ("ToBoolNoneExtracted", "KNone"),
            "TO_BOOL_STR": ("ToBoolStrExtracted", "KString"),
        }
        for opcode, (module, kind) in expected.items():
            with self.subTest(opcode=opcode):
                rule = extract_from_session(self.session, opcode)
                self.assertEqual(rule.family, "TO_BOOL")
                self.assertEqual(rule.deopt.target, "TO_BOOL")
                generated = generate_legacy_rocq(rule, installations)
                self.assertIn(f"Module {module}", generated)
                self.assertIn(f"extracted_kind : truth_kind := {kind}", generated)
                self.assertIn("Definition extracted_proof_obligations", generated)
                self.assertIn("extracted_dispatch_matches_generic", generated)
                self.assertIn("_Py_Specialize_ToBool", generated)

    def test_to_bool_always_true_joins_validation_cache_and_guard(self) -> None:
        report = build_to_bool_always_true_construction_report(self.cpython_root)
        self.assertEqual(report.schema_version, 3)
        self.assertEqual(
            [check.slot for check in report.validator.slot_checks],
            ["nb_bool", "mp_length", "sq_length"],
        )
        self.assertEqual(report.validator.accepted_return, "0")
        self.assertEqual(
            report.installation.validation_arguments,
            ("Py_TYPE ( value )", "check_type_always_true", "& version"),
        )
        self.assertEqual(report.installation.cache_write_line, 2905)
        self.assertEqual(report.installation.version_initializer, "0")
        self.assertEqual(report.installation.version_initializer_line, 2892)
        self.assertEqual(report.installation.target_assignment_line, 2906)
        self.assertEqual(report.type_validate.version_assignment_line, 6472)
        self.assertEqual(report.execution.guard_uop, "_GUARD_TYPE_VERSION")
        self.assertEqual(report.execution.cache_name, "type_version")
        self.assertEqual(report.execution.cache_size, 2)
        self.assertEqual(report.invalidation.version_clear_lines, (1233,))

        certificate = generate_to_bool_always_true_construction_rocq(report)
        self.assertIn("Record ValidatedInstallation", certificate)
        self.assertIn("Definition certify_construction", certificate)
        self.assertIn("Definition remaining_invalidation_contract", certificate)
        self.assertIn("Record InstalledInput", certificate)
        self.assertNotIn("Axiom ", certificate)
        self.assertNotIn("Parameter ", certificate)

        installations = build_installation_report(self.cpython_root)
        rule = extract_from_session(self.session, "TO_BOOL_ALWAYS_TRUE")
        generated = generate_legacy_rocq(rule, installations)
        self.assertIn("Module ToBoolAlwaysTrueExtracted", generated)
        self.assertIn("ToBoolAlwaysTrueConstructionExtracted", generated)
        self.assertIn("Theorem extracted_cache_sound", generated)
        self.assertIn("Theorem extracted_refinement", generated)
        self.assertIn("extracted_dispatch_matches_generic", generated)
        self.assertIn("_Py_Specialize_ToBool", generated)

    def test_codegen_rejects_source_operation_semantics_drift(self) -> None:
        rule = extract_from_session(self.session, "BINARY_OP_ADD_FLOAT")
        changed_action = replace(rule.fast_action, semantic_operation="subtract")
        changed_rule = replace(rule, fast_action=changed_action)
        with self.assertRaisesRegex(CodegenError, "semantic operation"):
            generate_legacy_rocq(changed_rule)

    def test_direct_subscript_family_generates_source_certificates(self) -> None:
        installations = build_installation_report(self.cpython_root)
        expected = {
            "BINARY_OP_SUBSCR_LIST_INT": (
                "BinaryOpSubscrListIntExtracted", "KListInt", False
            ),
            "BINARY_OP_SUBSCR_TUPLE_INT": (
                "BinaryOpSubscrTupleIntExtracted", "KTupleInt", False
            ),
            "BINARY_OP_SUBSCR_STR_INT": (
                "BinaryOpSubscrStrIntExtracted", "KStrInt", False
            ),
            "BINARY_OP_SUBSCR_USTR_INT": (
                "BinaryOpSubscrUstrIntExtracted", "KUstrInt", False
            ),
            "BINARY_OP_SUBSCR_DICT": (
                "BinaryOpSubscrDictExtracted", "KDict", True
            ),
            "BINARY_OP_SUBSCR_LIST_SLICE": (
                "BinaryOpSubscrListSliceExtracted", "KListSlice", True
            ),
        }
        for opcode, (module, kind, models_exception) in expected.items():
            with self.subTest(opcode=opcode):
                rule = extract_from_session(self.session, opcode)
                self.assertEqual(rule.family, "BINARY_OP")
                self.assertEqual(rule.deopt.target, "BINARY_OP")
                generated = generate_legacy_rocq(rule, installations)
                self.assertIn(f"Module {module}", generated)
                self.assertIn(
                    f"extracted_kind : subscript_kind := {kind}", generated
                )
                self.assertIn("extracted_conditional_contextual_refinement", generated)
                self.assertIn("extracted_dispatch_matches_generic", generated)
                self.assertIn("_Py_Specialize_BinaryOp", generated)
                if models_exception:
                    self.assertIn("python_exception:ERROR_NO_POP", generated)
                else:
                    self.assertIn(
                        "modeled_runtime_effects : list string :=\n    []",
                        generated,
                    )

    def test_subscript_backend_rejects_guard_semantics_drift(self) -> None:
        rule = extract_from_session(self.session, "BINARY_OP_SUBSCR_TUPLE_INT")
        changed_guard = replace(
            rule.guards[-1], condition="index > PyTuple_GET_SIZE ( tuple )"
        )
        changed_rule = replace(
            rule, guards=rule.guards[:-1] + (changed_guard,)
        )
        with self.assertRaisesRegex(CodegenError, "guard semantics changed"):
            generate_legacy_rocq(changed_rule)

    def test_subscript_getitem_joins_cache_construction_and_invalidation(self) -> None:
        report = build_subscript_getitem_construction_report(self.cpython_root)
        self.assertEqual(report.schema_version, 3)
        self.assertEqual(
            report.installation.specialization_gate_protocol,
            "specialization-enabled-api",
        )
        self.assertEqual(
            report.execution.execution_protocol,
            "python-frame-entry-two-positional",
        )
        self.assertEqual(report.installation.install_source_line, 2475)
        self.assertEqual(
            report.installation.lookup_call.arguments,
            (
                "container_type",
                "& _Py_ID ( __getitem__ )",
                "& tp_version",
            ),
        )
        self.assertEqual(
            (
                report.cache_constructor.pointer_store.writer,
                report.cache_constructor.pointer_store.target,
                report.cache_constructor.pointer_store.value,
            ),
            (
                "FT_ATOMIC_STORE_PTR_RELEASE",
                "ht -> _spec_cache . getitem",
                "descriptor",
            ),
        )
        self.assertEqual(report.cache_constructor.rejection_return, "0")
        self.assertEqual(report.cache_constructor.success_guard, "can_cache")
        self.assertEqual(report.cache_constructor.final_return, "can_cache")
        self.assertEqual(
            report.cache_constructor.excluded_feature_context,
            ("defined(Py_GIL_DISABLED)",),
        )
        self.assertEqual(
            (
                report.cache_constructor.version_store.writer,
                report.cache_constructor.version_store.target,
                report.cache_constructor.version_store.value,
            ),
            (
                "FT_ATOMIC_STORE_UINT32_RELAXED",
                "ht -> _spec_cache . getitem_version",
                "version",
            ),
        )
        self.assertEqual(
            [site.function for site in report.invalidation.type_sites],
            ["type_modified_unlocked", "type_mro_modified"],
        )
        self.assertEqual(
            [
                site.pointer_clear.source_line
                for site in report.invalidation.type_sites
            ],
            [1237, 1321],
        )
        self.assertEqual(
            [site.pointer_clear_guard for site in report.invalidation.type_sites],
            [
                "PyType_HasFeature ( type , Py_TPFLAGS_HEAPTYPE )",
                "PyType_HasFeature ( type , Py_TPFLAGS_HEAPTYPE )",
            ],
        )
        self.assertEqual(
            report.execution.macro_parts,
            (
                "_RECORD_NOS",
                "unused/5",
                "_CHECK_PEP_523",
                "_BINARY_OP_SUBSCR_CHECK_FUNC",
                "_BINARY_OP_SUBSCR_INIT_CALL",
                "_PUSH_FRAME",
            ),
        )
        certificate = generate_subscript_getitem_construction_rocq(report)
        self.assertIn("Record SuccessfulSourcePath", certificate)
        self.assertIn("Theorem source_initial_cache_is_sound", certificate)
        self.assertIn("Theorem source_runtime_cache_sound", certificate)
        self.assertIn("runtime_getitem_cache_contract", certificate)
        self.assertIn("cache_write_guard_line", certificate)
        self.assertIn("getitem_pointer_clear_guard_lines", certificate)
        self.assertNotIn("Axiom ", certificate)
        self.assertNotIn("Parameter ", certificate)

    def test_subscript_getitem_rejects_cache_writes_outside_success_branch(
        self,
    ) -> None:
        source_path = self.cpython_root / "Objects" / "typeobject.c"
        source = source_path.read_text()
        original = """\
    if (can_cache) {
        FT_ATOMIC_STORE_PTR_RELEASE(ht->_spec_cache.getitem, descriptor);
        FT_ATOMIC_STORE_UINT32_RELAXED(ht->_spec_cache.getitem_version, version);
    }
"""
        mutated = """\
    if (can_cache) {
    }
    FT_ATOMIC_STORE_PTR_RELEASE(ht->_spec_cache.getitem, descriptor);
    FT_ATOMIC_STORE_UINT32_RELAXED(ht->_spec_cache.getitem_version, version);
"""
        self.assertEqual(source.count(original), 1)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "Objects" / "typeobject.c"
            path.parent.mkdir(parents=True)
            path.write_text(source.replace(original, mutated))
            session = SimpleNamespace(
                cpython_root=root,
                analyzer=self.session.analyzer,
            )
            with self.assertRaisesRegex(
                CacheConstructionError,
                "FT_ATOMIC_STORE_PTR_RELEASE",
            ):
                _cache_constructor_evidence(session)

    def test_subscript_getitem_rejects_commented_out_rejection_guard(
        self,
    ) -> None:
        source_path = self.cpython_root / "Objects" / "typeobject.c"
        source = source_path.read_text()
        original = "    if (!descriptor || !tp_version) {\n"
        mutated = (
            "    // if (!descriptor || !tp_version)\n"
            "    if (!descriptor) {\n"
        )
        self.assertEqual(source.count(original), 1)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "Objects" / "typeobject.c"
            path.parent.mkdir(parents=True)
            path.write_text(source.replace(original, mutated))
            session = SimpleNamespace(
                cpython_root=root,
                analyzer=self.session.analyzer,
            )
            with self.assertRaisesRegex(
                CacheConstructionError,
                "rejection branch changed",
            ):
                _cache_constructor_evidence(session)

    def test_subscript_getitem_rejects_clear_outside_heap_type_branch(
        self,
    ) -> None:
        source_path = self.cpython_root / "Objects" / "typeobject.c"
        source = source_path.read_text()
        original = """\
    set_version_unlocked(type, 0); /* 0 is not a valid version tag */
    if (PyType_HasFeature(type, Py_TPFLAGS_HEAPTYPE)) {
        // This field *must* be invalidated if the type is modified (see the
        // comment on struct _specialization_cache):
        FT_ATOMIC_STORE_PTR_RELAXED(
            ((PyHeapTypeObject *)type)->_spec_cache.getitem, NULL);
    }
"""
        mutated = """\
    set_version_unlocked(type, 0); /* 0 is not a valid version tag */
    if (PyType_HasFeature(type, Py_TPFLAGS_HEAPTYPE)) {
        // This field *must* be invalidated if the type is modified (see the
        // comment on struct _specialization_cache):
    }
    FT_ATOMIC_STORE_PTR_RELAXED(
        ((PyHeapTypeObject *)type)->_spec_cache.getitem, NULL);
"""
        self.assertEqual(source.count(original), 1)
        lexer = self.session.analyzer.lexer
        mutated_tokens = _significant(
            lexer.tokenize(
                source.replace(original, mutated),
                filename=str(source_path),
            ),
            lexer,
        )
        with self.assertRaisesRegex(
            CacheConstructionError,
            "FT_ATOMIC_STORE_PTR_RELAXED",
        ):
            _type_invalidation_site(
                mutated_tokens,
                "type_modified_unlocked",
                True,
            )

    def test_subscript_getitem_backend_is_source_linked(self) -> None:
        installations = build_installation_report(self.cpython_root)
        rule = extract_from_session(self.session, "BINARY_OP_SUBSCR_GETITEM")
        generated = generate_legacy_rocq(rule, installations)
        self.assertIn("Module BinaryOpSubscrGetitemExtracted", generated)
        self.assertIn("SubscriptGetitemConstructionExtracted", generated)
        self.assertIn("source_runtime_cache_sound", generated)
        self.assertIn("extracted_conditional_contextual_refinement", generated)
        self.assertIn("extracted_dispatch_matches_generic", generated)

    def test_subscript_getitem_backend_rejects_version_guard_drift(self) -> None:
        rule = extract_from_session(self.session, "BINARY_OP_SUBSCR_GETITEM")
        version_guard = replace(
            rule.guards[3], condition="getitem_o != cached_getitem"
        )
        changed_rule = replace(
            rule,
            guards=rule.guards[:3] + (version_guard,) + rule.guards[4:],
        )
        with self.assertRaisesRegex(CodegenError, "execution guards changed"):
            generate_legacy_rocq(changed_rule)

    def test_python_call_joins_source_construction_and_execution(self) -> None:
        report = build_call_construction_report(self.cpython_root)
        self.assertEqual(report.schema_version, 8)
        self.assertEqual(report.dispatcher.function, "_Py_Specialize_Call")
        self.assertEqual(
            report.dispatcher.exact_function_condition,
            "PyFunction_Check ( callable )",
        )
        self.assertEqual(
            report.bound_method_dispatcher.method_condition,
            "PyMethod_Check ( callable )",
        )
        self.assertEqual(
            report.bound_method_dispatcher.function_condition,
            "PyFunction_Check ( func )",
        )
        self.assertEqual(
            report.bound_method_dispatcher.specialize_py_call.arguments,
            ("( PyFunctionObject * ) func", "instr", "nargs", "true"),
        )
        self.assertEqual(report.cache_size, 3)
        self.assertEqual(
            [
                (field.name, field.offset, field.size)
                for field in report.cache_layout
            ],
            [("counter", 0, 1), ("func_version", 1, 2)],
        )
        self.assertEqual(
            [
                (fact.condition, fact.branch_taken)
                for fact in report.installation.selector_facts
            ],
            [
                ("argcount == nargs + bound_method", True),
                ("bound_method", False),
            ],
        )
        self.assertEqual(
            report.execution.guard_offset_expressions,
            (
                (),
                ("oparg + 1",),
                ("oparg + 1",),
                ("oparg + 1", "oparg"),
                ("oparg + 1",),
                (),
            ),
        )
        self.assertEqual(
            [
                (fact.condition, fact.branch_taken)
                for fact in report.installation.bound_method_selector_facts
            ],
            [
                ("argcount == nargs + bound_method", True),
                ("bound_method", True),
            ],
        )
        self.assertEqual(
            report.bound_method_execution.opcode,
            "CALL_BOUND_METHOD_EXACT_ARGS",
        )

        self.assertIn(
            "_INIT_CALL_BOUND_METHOD_EXACT_ARGS",
            report.bound_method_execution.macro_parts,
        )
        self.assertIn("flush", report.bound_method_execution.macro_parts)
        self.assertEqual(report.general_execution.opcode, "CALL_PY_GENERAL")
        self.assertEqual(
            report.bound_method_general_execution.opcode,
            "CALL_BOUND_METHOD_GENERAL",
        )
        self.assertEqual(
            [
                (fact.condition, fact.branch_taken)
                for fact in report.installation.general_selector_facts
            ],
            [
                ("argcount == nargs + bound_method", False),
                ("bound_method", False),
            ],
        )
        self.assertEqual(
            [
                (fact.condition, fact.branch_taken)
                for fact in
                report.installation.bound_method_general_selector_facts
            ],
            [
                ("argcount == nargs + bound_method", False),
                ("bound_method", True),
            ],
        )
        self.assertIn(
            "_PY_FRAME_GENERAL", report.general_execution.macro_parts
        )
        self.assertEqual(
            [
                (effect.primitive, effect.classification)
                for effect in report.general_execution.runtime_effects
            ],
            [("ERROR_NO_POP", "python_exception")],
        )
        self.assertIn("PyFunction_SetVectorcall", report.invalidation.mutators)
        self.assertEqual(
            [site.function for site in report.non_py_installation.sites],
            [
                "specialize_class_call",
                "specialize_method_descriptor",
                "specialize_c_call",
                "_Py_Specialize_Call",
            ],
        )
        self.assertEqual(
            report.non_py_execution.opcode,
            "CALL_NON_PY_GENERAL",
        )
        self.assertEqual(
            [
                (effect.primitive, effect.classification)
                for effect in report.non_py_execution.runtime_effects
            ],
            [
                ("ERROR_IF", "python_exception"),
                ("ERROR_IF", "python_exception"),
            ],
        )
        fixed_installation = report.fixed_purpose_installation
        self.assertEqual(
            fixed_installation.function_nonnull_check.condition,
            "PyCFunction_GET_FUNCTION ( callable ) == NULL",
        )
        self.assertEqual(
            fixed_installation.one_argument_check.condition,
            "nargs != 1",
        )
        self.assertEqual(
            [
                (fact.condition, fact.branch_taken)
                for fact in fixed_installation.builtin_o.branch_facts
            ],
            [
                (
                    "callable == interp -> callable_cache . len && "
                    "instr -> op . arg == 1",
                    False,
                )
            ],
        )
        self.assertEqual(
            [
                (fact.condition, fact.branch_taken)
                for fact in fixed_installation.length.branch_facts
            ],
            [
                (
                    "callable == interp -> callable_cache . len && "
                    "instr -> op . arg == 1",
                    True,
                )
            ],
        )
        self.assertEqual(
            report.fixed_purpose_execution.builtin_o.guard_offset_expressions,
            (
                ("oparg + 1", "oparg"),
                ("oparg + 1", "oparg"),
                ("oparg + 1", "oparg"),
                (),
            ),
        )
        self.assertEqual(
            [
                (effect.primitive, effect.classification)
                for effect in
                report.fixed_purpose_execution.length.runtime_effects
            ],
            [
                ("ERROR_NO_POP", "python_exception"),
                ("ERROR_NO_POP", "python_exception"),
            ],
        )
        self.assertEqual(
            report.builtin_installation.fast.switch_cases,
            ("METH_FASTCALL",),
        )
        self.assertEqual(
            report.builtin_installation.fast_with_keywords.switch_cases,
            ("METH_FASTCALL | METH_KEYWORDS",),
        )
        self.assertEqual(
            report.builtin_execution.fast.guard_offset_expressions,
            (("oparg + 1",), ("oparg + 1",)),
        )
        self.assertEqual(
            report.builtin_execution.fast_with_keywords.opcode,
            "CALL_BUILTIN_FAST_WITH_KEYWORDS",
        )
        self.assertEqual(
            (
                report.method_descriptor_installation.fast.switch_cases,
                report.method_descriptor_installation.fast_with_keywords.switch_cases,
                report.method_descriptor_installation.noargs.switch_cases,
                report.method_descriptor_installation.one_arg.switch_cases,
            ),
            (
                ("METH_FASTCALL",),
                ("METH_FASTCALL | METH_KEYWORDS",),
                ("METH_NOARGS",),
                ("METH_O",),
            ),
        )
        descriptor_offsets = ("oparg + 1", "oparg", "0")
        self.assertEqual(
            report.method_descriptor_execution.fast.guard_offset_expressions,
            (descriptor_offsets,) * 4,
        )
        self.assertEqual(
            report.method_descriptor_execution.noargs.guard_offset_expressions,
            (descriptor_offsets,) * 4 + ((),),
        )
        self.assertEqual(
            [
                (effect.primitive, effect.classification)
                for effect in report.method_descriptor_execution.one_arg.runtime_effects
            ],
            [
                ("ERROR_NO_POP", "python_exception"),
                ("ERROR_IF", "python_exception"),
            ],
        )
        self.assertEqual(
            [
                site.source_line
                for site in (
                    report.one_arg_installation.type_one,
                    report.one_arg_installation.str_one,
                    report.one_arg_installation.tuple_one,
                )
            ],
            [1659, 1655, 1663],
        )
        for site in (
            report.one_arg_installation.type_one,
            report.one_arg_installation.str_one,
            report.one_arg_installation.tuple_one,
        ):
            self.assertIn(
                ("nargs == 1 && oparg == 1", True),
                [
                    (fact.condition, fact.branch_taken)
                    for fact in site.branch_facts
                ],
            )
        self.assertEqual(
            report.one_arg_execution.type_one.guard_offset_expressions,
            (("1",), ("2",)),
        )
        self.assertEqual(
            [
                (effect.primitive, effect.classification)
                for effect in report.one_arg_execution.str_one.runtime_effects
            ],
            [
                ("ERROR_NO_POP", "python_exception"),
                ("ERROR_IF", "python_exception"),
            ],
        )
        generated = generate_call_construction_rocq(report)
        self.assertIn("Record SuccessfulSourcePath", generated)
        self.assertIn("Theorem source_runtime_call_sound", generated)
        self.assertIn("Record NonPyInstalledInput", generated)
        self.assertIn("Theorem source_non_py_runtime_sound", generated)
        self.assertIn("Record BuiltinInstalledInput", generated)
        self.assertIn("Theorem source_builtin_runtime_sound", generated)
        self.assertIn("Record MethodDescriptorInstalledInput", generated)
        self.assertIn(
            "Theorem source_method_descriptor_runtime_sound", generated
        )
        self.assertIn("Record OneArgInstalledInput", generated)
        self.assertIn("Theorem source_one_arg_arity_sound", generated)
        self.assertIn("Theorem source_one_arg_runtime_sound", generated)
        self.assertIn("Record FixedPurposeInstalledInput", generated)
        self.assertIn("Theorem source_fixed_precondition_sound", generated)
        self.assertIn("Theorem source_fixed_runtime_sound", generated)
        self.assertIn("execution_guard_physical_offsets", generated)
        self.assertNotIn("Axiom ", generated)
        self.assertNotIn("Parameter ", generated)

    def test_call_capability_reports_are_independent_and_legacy_equivalent(
        self,
    ) -> None:
        reports = (
            build_python_frame_call_construction_report(self.cpython_root),
            build_non_python_general_call_construction_report(self.cpython_root),
            build_builtin_fast_call_construction_report(self.cpython_root),
            build_method_descriptor_call_construction_report(self.cpython_root),
            build_one_arg_builtin_class_call_construction_report(
                self.cpython_root
            ),
            build_fixed_purpose_one_arg_call_construction_report(
                self.cpython_root
            ),
        )
        expected_owned_fields = (
            {"dispatcher", "installation", "execution", "invalidation"},
            {"non_py_installation", "non_py_execution"},
            {"builtin_installation", "builtin_execution"},
            {
                "method_descriptor_installation",
                "method_descriptor_execution",
            },
            {"one_arg_installation", "one_arg_execution"},
            {"fixed_purpose_installation", "fixed_purpose_execution"},
        )
        all_capability_fields = set().union(*expected_owned_fields)

        for report, owned_fields in zip(reports, expected_owned_fields):
            with self.subTest(report=type(report).__name__):
                payload = report.to_dict()
                self.assertEqual(report.schema_version, 1)
                self.assertTrue(owned_fields <= payload.keys())
                self.assertFalse(
                    (all_capability_fields - owned_fields) & payload.keys()
                )

        combined = combine_call_capability_reports(*reports)
        legacy = build_call_construction_report(self.cpython_root)
        self.assertEqual(combined.to_dict(), legacy.to_dict())

    def test_python_call_targets_are_discovered_from_selector_paths(self) -> None:
        installations = build_installation_report(self.cpython_root)
        call_site = next(
            site
            for site in installations.sites
            if site.function == "specialize_py_call"
        )
        renamings = {
            target: f"RENAMED_PYTHON_CALL_{index}"
            for index, target in enumerate(call_site.target_candidates)
        }
        renamed_site = replace(
            call_site,
            target_candidates=tuple(
                renamings[target] for target in call_site.target_candidates
            ),
            target_provenance=tuple(
                replace(item, target=renamings[item.target])
                for item in call_site.target_provenance
            ),
        )
        renamed_report = replace(
            installations,
            sites=tuple(
                renamed_site if site is call_site else site
                for site in installations.sites
            ),
        )
        targets = _discover_python_call_targets(renamed_report)
        self.assertEqual(
            {
                targets.direct_exact,
                targets.bound_exact,
                targets.direct_general,
                targets.bound_general,
            },
            set(renamings.values()),
        )

    def test_python_call_backends_are_source_linked(self) -> None:
        installations = build_installation_report(self.cpython_root)
        for opcode, module in (
            ("CALL_PY_EXACT_ARGS", "CallPyExactArgsExtracted"),
            (
                "CALL_BOUND_METHOD_EXACT_ARGS",
                "CallBoundMethodExactArgsExtracted",
            ),
            ("CALL_PY_GENERAL", "CallPyGeneralExtracted"),
            (
                "CALL_BOUND_METHOD_GENERAL",
                "CallBoundMethodGeneralExtracted",
            ),
            ("CALL_NON_PY_GENERAL", "CallNonPyGeneralExtracted"),
            ("CALL_BUILTIN_FAST", "CallBuiltinFastExtracted"),
            (
                "CALL_BUILTIN_FAST_WITH_KEYWORDS",
                "CallBuiltinFastWithKeywordsExtracted",
            ),
            (
                "CALL_METHOD_DESCRIPTOR_FAST",
                "CallMethodDescriptorFastExtracted",
            ),
            (
                "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
                "CallMethodDescriptorFastWithKeywordsExtracted",
            ),
            (
                "CALL_METHOD_DESCRIPTOR_NOARGS",
                "CallMethodDescriptorNoArgsExtracted",
            ),
            (
                "CALL_METHOD_DESCRIPTOR_O",
                "CallMethodDescriptorOExtracted",
            ),
            ("CALL_STR_1", "CallStrOneExtracted"),
            ("CALL_TUPLE_1", "CallTupleOneExtracted"),
            ("CALL_TYPE_1", "CallTypeOneExtracted"),
            ("CALL_BUILTIN_O", "CallBuiltinOExtracted"),
            ("CALL_LEN", "CallLenExtracted"),
        ):
            with self.subTest(opcode=opcode):
                rule = extract_from_session(self.session, opcode)
                generated = generate_legacy_rocq(rule, installations)
                self.assertIn(f"Module {module}", generated)
                self.assertIn("ConstructionExtracted", generated)
                self.assertIn("rule_local_ctx_refines", generated)
                if opcode == "CALL_NON_PY_GENERAL":
                    self.assertIn("source_non_py_runtime_sound", generated)
                elif opcode.startswith("CALL_BUILTIN_FAST"):
                    self.assertIn("source_builtin_runtime_sound", generated)
                elif opcode.startswith("CALL_METHOD_DESCRIPTOR"):
                    self.assertIn(
                        "source_method_descriptor_runtime_sound", generated
                    )
                elif opcode in ("CALL_STR_1", "CALL_TUPLE_1", "CALL_TYPE_1"):
                    self.assertIn("source_one_arg_arity_sound", generated)
                    self.assertIn("source_one_arg_runtime_sound", generated)
                elif opcode in ("CALL_BUILTIN_O", "CALL_LEN"):
                    self.assertIn("source_fixed_precondition_sound", generated)
                    self.assertIn("source_fixed_runtime_sound", generated)
                else:
                    self.assertIn("source_runtime_call_sound", generated)
                self.assertIn("guard_physical_offset_expressions", generated)
                self.assertIn("extracted_dispatch_matches_generic", generated)
                if opcode in ("CALL_PY_GENERAL", "CALL_BOUND_METHOD_GENERAL"):
                    self.assertIn(
                        "_PY_FRAME_GENERAL:ERROR_NO_POP:python_exception",
                        generated,
                    )
                if opcode == "CALL_NON_PY_GENERAL":
                    self.assertIn(
                        "_CHECK_PERIODIC_AT_END:ERROR_IF:python_exception",
                        generated,
                    )
                if opcode.startswith("CALL_BUILTIN_FAST"):
                    self.assertIn(
                        "_CHECK_PERIODIC_AT_END:ERROR_IF:python_exception",
                        generated,
                    )
                if opcode == "CALL_BUILTIN_O":
                    self.assertIn(
                        "_CHECK_PERIODIC_AT_END:ERROR_IF:python_exception",
                        generated,
                    )
                if opcode.startswith("CALL_METHOD_DESCRIPTOR"):
                    self.assertIn(
                        "_CHECK_PERIODIC_AT_END:ERROR_IF:python_exception",
                        generated,
                    )
                if opcode in ("CALL_STR_1", "CALL_TUPLE_1"):
                    self.assertIn(
                        "_CHECK_PERIODIC_AT_END:ERROR_IF:python_exception",
                        generated,
                    )

    def test_call_non_py_backend_rejects_guard_offset_drift(self) -> None:
        rule = extract_from_session(self.session, "CALL_NON_PY_GENERAL")
        changed_guard = replace(
            rule.guards[0], stack_offset_expressions=("2",)
        )
        changed_rule = replace(
            rule, guards=(changed_guard,) + rule.guards[1:]
        )
        with self.assertRaisesRegex(CodegenError, "execution guards changed"):
            generate_legacy_rocq(changed_rule)

    def test_call_non_py_backend_rejects_periodic_effect_drift(self) -> None:
        rule = extract_from_session(self.session, "CALL_NON_PY_GENERAL")
        changed_periodic = replace(
            rule.runtime_effects[1], classification="excluded_signal"
        )
        changed_rule = replace(
            rule,
            runtime_effects=(rule.runtime_effects[0], changed_periodic),
        )
        with self.assertRaisesRegex(CodegenError, "runtime effects changed"):
            generate_legacy_rocq(changed_rule)

    def test_call_non_py_construction_rejects_missing_install_route(self) -> None:
        report = build_installation_report(self.cpython_root)
        changed_report = replace(
            report,
            sites=tuple(
                site
                for site in report.sites
                if not (
                    site.function == "specialize_c_call"
                    and "CALL_NON_PY_GENERAL" in site.target_candidates
                )
            ),
        )
        with self.assertRaisesRegex(
            CacheConstructionError, "installation routes changed"
        ):
            _non_py_installation_evidence(
                self.cpython_root, changed_report
            )

    def test_call_builtin_backend_rejects_exact_type_guard_drift(self) -> None:
        rule = extract_from_session(self.session, "CALL_BUILTIN_FAST")
        changed_guard = replace(
            rule.guards[0],
            condition="! PyCFunction_Check ( callable_o )",
        )
        changed_rule = replace(
            rule, guards=(changed_guard,) + rule.guards[1:]
        )
        with self.assertRaisesRegex(CodegenError, "execution guards changed"):
            generate_legacy_rocq(changed_rule)

    def test_call_builtin_backend_rejects_periodic_effect_drift(self) -> None:
        rule = extract_from_session(
            self.session, "CALL_BUILTIN_FAST_WITH_KEYWORDS"
        )
        changed_periodic = replace(
            rule.runtime_effects[1], classification="excluded_signal"
        )
        changed_rule = replace(
            rule,
            runtime_effects=(rule.runtime_effects[0], changed_periodic),
        )
        with self.assertRaisesRegex(CodegenError, "runtime effects changed"):
            generate_legacy_rocq(changed_rule)

    def test_call_builtin_construction_rejects_missing_install_route(
        self,
    ) -> None:
        report = build_installation_report(self.cpython_root)
        changed_report = replace(
            report,
            sites=tuple(
                site
                for site in report.sites
                if "CALL_BUILTIN_FAST_WITH_KEYWORDS"
                not in site.target_candidates
            ),
        )
        with self.assertRaisesRegex(
            CacheConstructionError, "expected one .* installation site"
        ):
            _builtin_installation_evidence(
                self.cpython_root, changed_report
            )

    def test_call_method_descriptor_backend_rejects_receiver_offset_drift(
        self,
    ) -> None:
        rule = extract_from_session(
            self.session, "CALL_METHOD_DESCRIPTOR_FAST"
        )
        changed_guard = replace(
            rule.guards[3], stack_offset_expressions=("2", "1", "0")
        )
        changed_rule = replace(
            rule,
            guards=rule.guards[:3] + (changed_guard,) + rule.guards[4:],
        )
        with self.assertRaisesRegex(CodegenError, "execution guards changed"):
            generate_legacy_rocq(changed_rule)

    def test_call_method_descriptor_backend_rejects_recursion_guard_drift(
        self,
    ) -> None:
        rule = extract_from_session(
            self.session, "CALL_METHOD_DESCRIPTOR_NOARGS"
        )
        changed_guard = replace(
            rule.guards[-1],
            condition="_Py_ReachedRecursionLimitUnchecked ( tstate )",
        )
        changed_rule = replace(
            rule, guards=rule.guards[:-1] + (changed_guard,)
        )
        with self.assertRaisesRegex(CodegenError, "execution guards changed"):
            generate_legacy_rocq(changed_rule)

    def test_call_method_descriptor_backend_rejects_periodic_effect_drift(
        self,
    ) -> None:
        rule = extract_from_session(self.session, "CALL_METHOD_DESCRIPTOR_O")
        changed_periodic = replace(
            rule.runtime_effects[1], classification="excluded_signal"
        )
        changed_rule = replace(
            rule,
            runtime_effects=(rule.runtime_effects[0], changed_periodic),
        )
        with self.assertRaisesRegex(CodegenError, "runtime effects changed"):
            generate_legacy_rocq(changed_rule)

    def test_call_method_descriptor_construction_rejects_missing_route(
        self,
    ) -> None:
        report = build_installation_report(self.cpython_root)
        changed_report = replace(
            report,
            sites=tuple(
                site
                for site in report.sites
                if "CALL_METHOD_DESCRIPTOR_O" not in site.target_candidates
            ),
        )
        with self.assertRaisesRegex(
            CacheConstructionError, "expected one .* installation site"
        ):
            _method_descriptor_installation_evidence(
                self.cpython_root, changed_report
            )

    def test_call_one_arg_backend_rejects_callable_offset_drift(self) -> None:
        rule = extract_from_session(self.session, "CALL_TYPE_1")
        changed_guard = replace(
            rule.guards[1], stack_offset_expressions=("oparg + 1",)
        )
        changed_rule = replace(
            rule, guards=(rule.guards[0], changed_guard)
        )
        with self.assertRaisesRegex(CodegenError, "execution guards changed"):
            generate_legacy_rocq(changed_rule)

    def test_call_one_arg_backend_rejects_periodic_effect_drift(self) -> None:
        rule = extract_from_session(self.session, "CALL_STR_1")
        changed_periodic = replace(
            rule.runtime_effects[1], classification="excluded_signal"
        )
        changed_rule = replace(
            rule,
            runtime_effects=(rule.runtime_effects[0], changed_periodic),
        )
        with self.assertRaisesRegex(CodegenError, "runtime effects changed"):
            generate_legacy_rocq(changed_rule)

    def test_call_one_arg_construction_rejects_missing_route(self) -> None:
        report = build_installation_report(self.cpython_root)
        changed_report = replace(
            report,
            sites=tuple(
                site
                for site in report.sites
                if "CALL_TUPLE_1" not in site.target_candidates
            ),
        )
        with self.assertRaisesRegex(
            CacheConstructionError, "expected one .* installation site"
        ):
            _one_arg_installation_evidence(
                self.cpython_root, changed_report
            )

    def test_call_one_arg_construction_rejects_arity_path_drift(self) -> None:
        report = build_installation_report(self.cpython_root)
        changed_sites = tuple(
            replace(
                site,
                target_provenance=tuple(
                    replace(
                        provenance,
                        branch_facts=tuple(
                            replace(fact, condition="nargs == 1")
                            if fact.condition == "nargs == 1 && oparg == 1"
                            else fact
                            for fact in provenance.branch_facts
                        ),
                    )
                    if provenance.target == "CALL_TYPE_1"
                    else provenance
                    for provenance in site.target_provenance
                ),
            )
            if "CALL_TYPE_1" in site.target_candidates
            else site
            for site in report.sites
        )
        with self.assertRaisesRegex(
            CacheConstructionError, "selector path changed"
        ):
            _one_arg_installation_evidence(
                self.cpython_root, replace(report, sites=changed_sites)
            )

    def test_call_builtin_o_backend_rejects_callable_offset_drift(
        self,
    ) -> None:
        rule = extract_from_session(self.session, "CALL_BUILTIN_O")
        changed_guard = replace(
            rule.guards[0], stack_offset_expressions=("oparg + 1",)
        )
        changed_rule = replace(
            rule, guards=(changed_guard,) + rule.guards[1:]
        )
        with self.assertRaisesRegex(CodegenError, "execution guards changed"):
            generate_legacy_rocq(changed_rule)

    def test_call_len_backend_rejects_allocation_effect_drift(self) -> None:
        rule = extract_from_session(self.session, "CALL_LEN")
        changed_effect = replace(
            rule.runtime_effects[1], classification="allocation_failure"
        )
        changed_rule = replace(
            rule,
            runtime_effects=(rule.runtime_effects[0], changed_effect),
        )
        with self.assertRaisesRegex(CodegenError, "runtime effects changed"):
            generate_legacy_rocq(changed_rule)

    def test_call_fixed_construction_rejects_missing_builtin_o_route(
        self,
    ) -> None:
        report = build_installation_report(self.cpython_root)
        changed_report = replace(
            report,
            sites=tuple(
                site
                for site in report.sites
                if "CALL_BUILTIN_O" not in site.target_candidates
            ),
        )
        source_path = self.cpython_root / "Python" / "specialize.c"
        lexer = self.session.analyzer.lexer
        tokens = _significant(
            lexer.tokenize(
                source_path.read_text(), filename=str(source_path)
            ),
            lexer,
        )
        with self.assertRaisesRegex(
            CacheConstructionError,
            "expected one CALL_BUILTIN_O installation site",
        ):
            _fixed_purpose_installation_evidence(
                self.cpython_root, tokens, changed_report
            )

    def test_call_fixed_construction_rejects_len_selector_drift(
        self,
    ) -> None:
        report = build_installation_report(self.cpython_root)
        changed_sites = tuple(
            replace(
                site,
                target_provenance=tuple(
                    replace(
                        provenance,
                        branch_facts=tuple(
                            replace(
                                fact,
                                condition=(
                                    "callable == interp -> callable_cache . "
                                    "len"
                                ),
                            )
                            for fact in provenance.branch_facts
                        ),
                    )
                    if provenance.target == "CALL_LEN"
                    else provenance
                    for provenance in site.target_provenance
                ),
            )
            if "CALL_LEN" in site.target_candidates
            else site
            for site in report.sites
        )
        source_path = self.cpython_root / "Python" / "specialize.c"
        lexer = self.session.analyzer.lexer
        tokens = _significant(
            lexer.tokenize(
                source_path.read_text(), filename=str(source_path)
            ),
            lexer,
        )
        with self.assertRaisesRegex(
            CacheConstructionError, "CALL_LEN selector path changed"
        ):
            _fixed_purpose_installation_evidence(
                self.cpython_root,
                tokens,
                replace(report, sites=changed_sites),
            )

    def test_call_general_backend_rejects_exception_effect_drift(self) -> None:
        rule = extract_from_session(self.session, "CALL_PY_GENERAL")
        changed_effect = replace(
            rule.runtime_effects[0], classification="allocation_failure"
        )
        changed_rule = replace(rule, runtime_effects=(changed_effect,))
        with self.assertRaisesRegex(CodegenError, "runtime effects changed"):
            generate_legacy_rocq(changed_rule)

    def test_call_exact_args_backend_rejects_physical_offset_drift(self) -> None:
        rule = extract_from_session(self.session, "CALL_PY_EXACT_ARGS")
        exact_args_index = next(
            index
            for index, guard in enumerate(rule.guards)
            if guard.uop == "_CHECK_FUNCTION_EXACT_ARGS"
        )
        changed_guard = replace(
            rule.guards[exact_args_index],
            stack_offset_expressions=("2", "1"),
        )
        changed_rule = replace(
            rule,
            guards=(
                rule.guards[:exact_args_index]
                + (changed_guard,)
                + rule.guards[exact_args_index + 1 :]
            ),
        )
        with self.assertRaisesRegex(CodegenError, "execution guards changed"):
            generate_legacy_rocq(changed_rule)

    def test_bound_method_exact_args_backend_rejects_method_guard_drift(
        self,
    ) -> None:
        rule = extract_from_session(
            self.session, "CALL_BOUND_METHOD_EXACT_ARGS"
        )
        method_index = next(
            index
            for index, guard in enumerate(rule.guards)
            if "PyMethod_Type" in guard.condition
        )
        changed_guard = replace(
            rule.guards[method_index],
            condition="Py_TYPE ( callable ) != & PyFunction_Type",
        )
        changed_rule = replace(
            rule,
            guards=(
                rule.guards[:method_index]
                + (changed_guard,)
                + rule.guards[method_index + 1 :]
            ),
        )
        with self.assertRaisesRegex(CodegenError, "execution guards changed"):
            generate_legacy_rocq(changed_rule)

    def test_call_construction_rejects_bound_function_dispatch_drift(
        self,
    ) -> None:
        source_path = self.cpython_root / "Python" / "specialize.c"
        source = source_path.read_text()
        original = (
            "        if (PyFunction_Check(func)) {\n"
            "            fail = specialize_py_call((PyFunctionObject *)func, "
            "instr, nargs, true);\n"
        )
        mutated = original.replace(
            "PyFunction_Check(func)", "PyFunction_CheckExact(func)"
        )
        self.assertEqual(source.count(original), 1)
        lexer = self.session.analyzer.lexer
        tokens = _significant(
            lexer.tokenize(
                source.replace(original, mutated),
                filename=str(source_path),
            ),
            lexer,
        )
        with self.assertRaisesRegex(
            CacheConstructionError,
            r"PyFunction_Check \( func \)",
        ):
            _bound_method_dispatcher_evidence(tokens)

    def test_ustr_backend_rejects_compact_ascii_branch_drift(self) -> None:
        report = build_installation_report(self.cpython_root)
        changed_sites = tuple(
            replace(
                site,
                target_provenance=tuple(
                    replace(
                        provenance,
                        branch_facts=tuple(
                            replace(fact, branch_taken=True)
                            if "PyUnicode_IS_COMPACT_ASCII" in fact.condition
                            else fact
                            for fact in provenance.branch_facts
                        ),
                    )
                    if provenance.target == "BINARY_OP_SUBSCR_USTR_INT"
                    else provenance
                    for provenance in site.target_provenance
                ),
            )
            if "BINARY_OP_SUBSCR_USTR_INT" in site.target_candidates
            else site
            for site in report.sites
        )
        changed_report = replace(report, sites=changed_sites)
        rule = extract_from_session(self.session, "BINARY_OP_SUBSCR_USTR_INT")
        with self.assertRaisesRegex(CodegenError, "installation path changed"):
            generate_legacy_rocq(rule, changed_report)

    def test_codegen_rejects_specialize_selector_drift(self) -> None:
        report = build_installation_report(self.cpython_root)
        changed_sites = tuple(
            replace(site, lexical_conditions=())
            if site.target_candidates == ("BINARY_OP_ADD_INT",)
            else site
            for site in report.sites
        )
        changed_report = replace(report, sites=changed_sites)
        with self.assertRaisesRegex(CodegenError, "installation path changed"):
            generate_legacy_rocq(self.rule, changed_report)

    def test_compare_string_backend_rejects_selector_provenance_drift(self) -> None:
        report = build_installation_report(self.cpython_root)
        changed_sites = tuple(
            replace(
                site,
                target_provenance=tuple(
                    replace(
                        provenance,
                        branch_facts=tuple(
                            fact
                            for fact in provenance.branch_facts
                            if "cmp != Py_EQ" not in fact.condition
                        ),
                    )
                    if provenance.target == "COMPARE_OP_STR"
                    else provenance
                    for provenance in site.target_provenance
                ),
            )
            if site.function == "_Py_Specialize_CompareOp"
            else site
            for site in report.sites
        )
        changed_report = replace(report, sites=changed_sites)
        rule = extract_from_session(self.session, "COMPARE_OP_STR")
        with self.assertRaisesRegex(CodegenError, "installation path changed"):
            generate_legacy_rocq(rule, changed_report)

    def test_load_attr_extracts_non_predicate_version_guard(self) -> None:
        rule = extract_from_session(self.session, "LOAD_ATTR_INSTANCE_VALUE")
        version_guard = next(
            guard for guard in rule.guards if guard.uop == "_GUARD_TYPE_VERSION"
        )
        self.assertIsNone(version_guard.predicate)
        self.assertIn("tp_version_tag", version_guard.condition)
        self.assertEqual(version_guard.stack_offsets, (0,))
        self.assertEqual(rule.fast_action.uop, "_LOAD_ATTR_INSTANCE_VALUE")
        self.assertIsNone(rule.fast_action.helper)
        self.assertEqual(
            rule.fast_action.trusted_contract,
            "trusted:uop:_LOAD_ATTR_INSTANCE_VALUE",
        )
        generated = generate_legacy_rocq(rule)
        self.assertIn("required_hybrid_invariant", generated)
        self.assertIn("cache_sound cache s", generated)
        self.assertIn("Theorem extracted_load_attr_refinement", generated)
        self.assertIn("type_version_layout_contract construction", generated)
        self.assertIn("extracted_installed_cache_dispatch_matches_generic", generated)

    def test_execution_ir_preserves_inline_cache_operands(self) -> None:
        rule = extract_from_session(self.session, "LOAD_ATTR_PROPERTY")
        cache_operands = [
            (part.name, cache.name, cache.size)
            for part in rule.parts
            if hasattr(part, "caches")
            for cache in part.caches
        ]
        self.assertEqual(
            cache_operands,
            [
                ("_GUARD_TYPE_VERSION", "type_version", 2),
                ("_LOAD_ATTR_PROPERTY_FRAME", "func_version", 2),
                ("_LOAD_ATTR_PROPERTY_FRAME", "fget", 4),
            ],
        )

    def test_compare_selector_provenance_generates_typed_rocq_certificate(
        self,
    ) -> None:
        report = build_installation_certificate_report(self.cpython_root)
        self.assertEqual(report.schema_version, 1)
        certificate = report.compare_selector
        self.assertEqual(certificate.target, "COMPARE_OP_STR")
        self.assertEqual(certificate.assignment_line, 2569)
        self.assertEqual(
            certificate.source_condition, "cmp != Py_EQ && cmp != Py_NE"
        )
        self.assertFalse(certificate.branch_taken)
        self.assertEqual(certificate.accepted_selectors, ("Py_EQ", "Py_NE"))
        generated = generate_installation_certificate_rocq(report)
        self.assertIn("Definition source_rejects_selector", generated)
        self.assertIn(
            "Theorem false_branch_implies_string_selector_valid", generated
        )
        self.assertIn("Record InstalledStringInput", generated)
        self.assertIn("Definition certify_string_installation", generated)
        self.assertNotIn("Axiom ", generated)
        self.assertNotIn("Parameter ", generated)

    def test_load_attr_cache_construction_is_joined_by_layout(self) -> None:
        report = build_cache_construction_report(self.cpython_root)
        self.assertEqual(report.cpython_version, "3.15.0b4")
        self.assertEqual(report.commit, self.rule.source.commit)
        self.assertEqual(report.total_constructions, 2)
        constructions = {
            construction.target_opcode: construction
            for construction in report.constructions
        }

        property_construction = constructions["LOAD_ATTR_PROPERTY"]
        self.assertEqual(property_construction.descriptor_case, "PROPERTY")
        self.assertEqual(property_construction.cache_type, "_PyLoadMethodCache")
        self.assertEqual(property_construction.cache_size, 9)
        self.assertEqual(
            [
                (binding.offset, binding.layout_field, binding.execution_name)
                for binding in property_construction.cache_bindings
            ],
            [
                (1, "type_version", "type_version"),
                (3, "keys_version", "func_version"),
                (5, "descr", "fget"),
            ],
        )
        self.assertIn(
            ("fget", "( ( _PyPropertyObject * ) descr ) -> prop_get"),
            [
                (binding.name, binding.expression)
                for binding in property_construction.source_bindings
            ],
        )
        deferred_check = next(
            check
            for check in property_construction.failure_checks
            if "_PyObject_HasDeferredRefcount" in check.condition
        )
        self.assertEqual(
            deferred_check.feature_condition,
            ("defined(Py_GIL_DISABLED)",),
        )

        getattribute = constructions["LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN"]
        self.assertEqual(
            [binding.execution_name for binding in getattribute.cache_bindings],
            ["type_version", "func_version", "getattribute"],
        )
        self.assertEqual(
            [binding.written_value for binding in getattribute.cache_bindings],
            ["tp_version", "version", "descr"],
        )

        generated = generate_cache_construction_rocq(report)
        self.assertIn("Definition property_cache_offsets", generated)
        self.assertIn("[1; 3; 5]", generated)
        self.assertIn("Theorem source_installed_cache_sound", generated)

    def test_callable_load_attr_backends_consume_joined_cache_contract(self) -> None:
        expected = {
            "LOAD_ATTR_PROPERTY": (
                "Module LoadAttrPropertyExtracted",
                "extracted_kind : call_kind := KProperty",
                "extracted_property_refinement",
                '"type_version"; "func_version"; "fget"',
            ),
            "LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN": (
                "Module LoadAttrGetAttributeOverriddenExtracted",
                "extracted_kind : call_kind := KGetAttribute",
                "extracted_getattribute_refinement",
                '"type_version"; "func_version"; "getattribute"',
            ),
        }
        for opcode, snippets in expected.items():
            with self.subTest(opcode=opcode):
                rule = extract_from_session(self.session, opcode)
                generated = generate_legacy_rocq(rule)
                for snippet in snippets:
                    self.assertIn(snippet, generated)
                self.assertIn("source_installed_cache_sound", generated)
                self.assertIn("extracted_dispatch_matches_generic", generated)

    def test_method_nondescriptor_paths_join_union_cache_layout(self) -> None:
        report = build_load_method_construction_report(self.cpython_root)
        self.assertEqual(report.cache_size, 9)
        self.assertEqual(
            [
                (field.name, field.offset, field.size, field.alternative_group)
                for field in report.cache_layout
            ],
            [
                ("counter", 0, 1, None),
                ("type_version", 1, 2, None),
                ("keys_version", 3, 2, "union@3"),
                ("dict_offset", 3, 1, "union@3"),
                ("descr", 5, 4, None),
            ],
        )
        constructions = {
            item.target_opcode: item for item in report.constructions
        }
        self.assertEqual(
            set(constructions),
            {
                "LOAD_ATTR_METHOD_WITH_VALUES",
                "LOAD_ATTR_METHOD_NO_DICT",
                "LOAD_ATTR_METHOD_LAZY_DICT",
                "LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES",
                "LOAD_ATTR_NONDESCRIPTOR_NO_DICT",
            },
        )
        self.assertEqual(
            [
                (binding.offset, binding.layout_field, binding.execution_name)
                for binding in constructions[
                    "LOAD_ATTR_METHOD_WITH_VALUES"
                ].cache_bindings
            ],
            [
                (1, "type_version", "type_version"),
                (3, "keys_version", "keys_version"),
                (5, "descr", "descr"),
            ],
        )
        lazy = constructions["LOAD_ATTR_METHOD_LAZY_DICT"]
        self.assertEqual(
            [
                (binding.offset, binding.layout_field, binding.execution_name)
                for binding in lazy.cache_bindings
            ],
            [
                (1, "type_version", "type_version"),
                (3, "dict_offset", "dictoffset"),
                (5, "descr", "descr"),
            ],
        )
        self.assertIn(
            ("dictoffset == 0", False),
            [
                (fact.condition, fact.branch_taken)
                for fact in lazy.installation_branch_facts
            ],
        )
        certificate = generate_load_method_construction_rocq(report)
        self.assertIn("Record InstalledInput", certificate)
        self.assertIn("Theorem installed_cache_sound", certificate)
        self.assertIn("write", report.constructions[0].cache_writes[0].writer)
        self.assertNotIn("Axiom ", certificate)
        self.assertNotIn("Parameter ", certificate)

    def test_method_nondescriptor_backends_share_checked_semantics(self) -> None:
        installations = build_installation_report(self.cpython_root)
        expected_modules = {
            "LOAD_ATTR_METHOD_WITH_VALUES": "LoadAttrMethodWithValuesExtracted",
            "LOAD_ATTR_METHOD_NO_DICT": "LoadAttrMethodNoDictExtracted",
            "LOAD_ATTR_METHOD_LAZY_DICT": "LoadAttrMethodLazyDictExtracted",
            "LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES":
                "LoadAttrNondescriptorWithValuesExtracted",
            "LOAD_ATTR_NONDESCRIPTOR_NO_DICT":
                "LoadAttrNondescriptorNoDictExtracted",
        }
        for opcode, module in expected_modules.items():
            with self.subTest(opcode=opcode):
                generated = generate_legacy_rocq(
                    extract_from_session(self.session, opcode), installations
                )
                self.assertIn(f"Module {module}", generated)
                self.assertIn("LoadAttrMethodConstructionExtracted", generated)
                self.assertIn("Theorem extracted_refinement", generated)
                self.assertIn("extracted_dispatch_matches_generic", generated)
                self.assertIn("specialize_attr_loadclassattr", generated)

    def test_class_paths_join_class_and_metaclass_versions(self) -> None:
        report = build_load_class_construction_report(self.cpython_root)
        constructions = {item.target_opcode: item for item in report.constructions}
        self.assertEqual(
            [
                (binding.offset, binding.layout_field, binding.written_value)
                for binding in constructions["LOAD_ATTR_CLASS"].cache_bindings
            ],
            [(1, "type_version", "tp_version"), (5, "descr", "descr")],
        )
        self.assertEqual(
            [
                (binding.offset, binding.layout_field, binding.written_value)
                for binding in constructions[
                    "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK"
                ].cache_bindings
            ],
            [
                (1, "type_version", "meta_version"),
                (3, "keys_version", "tp_version"),
                (5, "descr", "descr"),
            ],
        )
        certificate = generate_load_class_construction_rocq(report)
        self.assertIn("Record InstalledInput", certificate)
        self.assertIn("Theorem installed_cache_sound", certificate)
        self.assertNotIn("Axiom ", certificate)
        self.assertNotIn("Parameter ", certificate)

    def test_class_backends_model_metaclass_guard(self) -> None:
        installations = build_installation_report(self.cpython_root)
        expected = {
            "LOAD_ATTR_CLASS": (
                "LoadAttrClassExtracted",
                "LoadAttrClassImmutableConstructionExtracted",
            ),
            "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK": (
                "LoadAttrClassWithMetaclassCheckExtracted",
                "LoadAttrClassMetaclassConstructionExtracted",
            ),
        }
        for opcode, (module, construction_module) in expected.items():
            with self.subTest(opcode=opcode):
                generated = generate_legacy_rocq(
                    extract_from_session(self.session, opcode), installations
                )
                self.assertIn(f"Module {module}", generated)
                self.assertIn(construction_module, generated)
                sibling_module = (
                    "LoadAttrClassMetaclassConstructionExtracted"
                    if opcode == "LOAD_ATTR_CLASS"
                    else "LoadAttrClassImmutableConstructionExtracted"
                )
                self.assertNotIn(sibling_module, generated)
                self.assertIn("Theorem extracted_refinement", generated)
                self.assertIn("extracted_dispatch_matches_generic", generated)

    def test_versioned_property_cache_join_covers_inline_slot_hint_and_module(self) -> None:
        report = build_versioned_property_report(self.cpython_root)
        self.assertEqual(report.schema_version, 4)
        self.assertEqual(report.cache_size, 4)
        self.assertEqual(
            [(field.name, field.offset, field.size) for field in report.cache_layout],
            [("counter", 0, 1), ("version", 1, 2), ("index", 3, 1)],
        )
        constructions = {item.construction_kind: item for item in report.constructions}
        self.assertEqual(
            set(constructions),
            {
                "INLINE_VALUES",
                "OBJECT_SLOT",
                "DUNDER_CLASS",
                "MATERIALIZED_DICT_HINT",
                "MODULE_DICT",
            },
        )
        inline = constructions["INLINE_VALUES"]
        self.assertEqual(inline.install_source_line, 658)
        self.assertEqual(inline.target_origin_line, 971)
        self.assertEqual(inline.target_expression, "values_op")
        self.assertEqual(
            [
                (binding.offset, binding.layout_field, binding.execution_name)
                for binding in inline.cache_bindings
            ],
            [(1, "version", "type_version"), (3, "index", "offset")],
        )
        for kind in ("OBJECT_SLOT", "DUNDER_CLASS"):
            self.assertEqual(
                [
                    (binding.offset, binding.layout_field, binding.execution_name)
                    for binding in constructions[kind].cache_bindings
                ],
                [(1, "version", "type_version"), (3, "index", "index")],
            )
        hint = constructions["MATERIALIZED_DICT_HINT"]
        self.assertEqual(hint.target_origin_line, 971)
        self.assertEqual(
            [binding.execution_name for binding in hint.cache_bindings],
            ["type_version", "hint"],
        )
        self.assertEqual(
            hint.excluded_exit_classes,
            ("free_threaded_retry", "free_threaded_retry"),
        )
        self.assertTrue(
            any("! increfed" in item for item in hint.excluded_exit_conditions)
        )
        module = constructions["MODULE_DICT"]
        self.assertEqual(module.install_source_line, 444)
        self.assertEqual(
            [
                (binding.written_value, binding.execution_name)
                for binding in module.cache_bindings
            ],
            [("keys_version", "dict_version"), ("( uint16_t ) index", "index")],
        )
        generated = generate_versioned_property_rocq(report)
        self.assertIn("Record InlineInstalledInput", generated)
        self.assertIn("Theorem inline_installed_cache_sound", generated)
        self.assertIn("inline_values_target_origin_line : nat := 971", generated)
        self.assertIn("Record InstalledInput", generated)
        self.assertIn("Theorem installed_cache_sound", generated)
        self.assertIn("with_hint_target_origin_line : nat := 971", generated)
        self.assertIn("Theorem module_installed_cache_sound", generated)

    def test_type_and_function_invalidation_evidence_is_extracted(self) -> None:
        type_report = build_type_invalidation_report(self.cpython_root)
        report = build_version_invalidation_report(self.cpython_root)
        type_evidence = report.type_invalidation
        self.assertEqual(type_report.type_invalidation, type_evidence)
        self.assertEqual(
            [call.source_line for call in type_evidence.recursive_calls],
            [1206],
        )
        self.assertEqual(
            [call.arguments for call in type_evidence.version_clear_calls],
            [("type", "0")],
        )
        self.assertEqual(
            [item.value for item in type_evidence.guarded_version_returns],
            ["entry_version", "version_tag"],
        )
        function_evidence = report.function_invalidation
        self.assertEqual(
            function_evidence.cleared_assignment.value,
            "FUNC_VERSION_CLEARED",
        )
        self.assertEqual(
            function_evidence.clear_protocol,
            "synchronized-wrapper-delegation",
        )
        self.assertEqual(len(function_evidence.mutators), 7)
        generated = generate_version_invalidation_rocq(report)
        self.assertIn("Definition remaining_invalidation_contract", generated)
        self.assertIn("Theorem remaining_boundary_is_explicit", generated)

    def test_exported_recursive_type_invalidator_is_structurally_accepted(
        self,
    ) -> None:
        source_path = self.cpython_root / "Objects" / "typeobject.c"
        source = source_path.read_text()
        self.assertIn("type_modified_unlocked", source)
        changed = source.replace(
            "type_modified_unlocked", "_PyType_Modified_Unlocked"
        )
        with tempfile.TemporaryDirectory() as directory:
            override = Path(directory) / "typeobject.c"
            override.write_text(changed)
            report = build_type_invalidation_report(
                self.cpython_root,
                type_source=override,
            )
        evidence = report.type_invalidation
        self.assertEqual(
            evidence.invalidator_function,
            "_PyType_Modified_Unlocked",
        )
        self.assertEqual(
            [call.callee for call in evidence.recursive_calls],
            ["_PyType_Modified_Unlocked"],
        )
        self.assertEqual(
            [call.arguments for call in evidence.version_clear_calls],
            [("type", "0")],
        )

    def test_cli_supports_extraction_without_a_rocq_backend(self) -> None:
        repository = Path(__file__).resolve().parents[3]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "rule.json"
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "tools.cpython_specialize.cli",
                    "--cpython-root",
                    str(self.cpython_root),
                    "--opcode",
                    "BINARY_OP_MULTIPLY_INT",
                    "--json-out",
                    str(output),
                ],
                cwd=repository,
                check=True,
            )
            self.assertIn(
                f'"schema_version": {SCHEMA_VERSION}', output.read_text()
            )
            self.assertIn('"name": "BINARY_OP_MULTIPLY_INT"', output.read_text())

    def test_multi_uop_fast_path_is_preserved_as_macro_contract(self) -> None:
        rule = extract_from_session(self.session, "FOR_ITER_LIST")
        self.assertEqual(rule.fast_action.kind, "macro")
        self.assertEqual(rule.fast_action.uop, "macro:FOR_ITER_LIST")
        self.assertEqual(
            rule.fast_action.trusted_contract,
            "trusted:macro:FOR_ITER_LIST",
        )
        self.assertIn("_ITER_JUMP_LIST", rule.fast_action.body)
        self.assertIn("_ITER_NEXT_LIST", rule.fast_action.body)

    def test_get_iter_joins_installer_generic_helper_and_execution(self) -> None:
        report = build_get_iter_construction_report(self.cpython_root)
        self.assertEqual(report.schema_version, 1)
        self.assertEqual(report.installation_function, "_Py_Specialize_GetIter")
        self.assertEqual(report.generic_helper.function, "_PyEval_GetIter")
        self.assertEqual(
            [
                (fact.condition, fact.branch_taken)
                for fact in report.self_installation.branch_facts
            ],
            [
                ("tp -> _tp_iteritem != NULL", False),
                ("tp -> tp_iter == PyObject_SelfIter", True),
            ],
        )
        self.assertEqual(
            report.generic_helper.virtual_branch.body,
            "* index_or_null = PyStackRef_TagInt ( 0 ) ; return iterable ;",
        )
        self.assertLess(
            report.generic_helper.virtual_branch.source_line,
            report.generic_helper.null_assignment_line,
        )
        self.assertLess(
            report.generic_helper.null_assignment_line,
            report.generic_helper.self_branch.source_line,
        )

        certificate = generate_get_iter_construction_rocq(report)
        self.assertIn("Record InstalledInput", certificate)
        self.assertIn("Theorem source_installation_sound", certificate)
        self.assertIn("source_generic_branch_order_sound", certificate)
        self.assertNotIn("Axiom ", certificate)
        self.assertNotIn("Parameter ", certificate)

    def test_get_iter_backends_are_source_linked(self) -> None:
        installations = build_installation_report(self.cpython_root)
        expected = {
            "GET_ITER_SELF": (
                "_GUARD_ITERATOR",
                "tp -> tp_iter != PyObject_SelfIter",
                "GetIterSelfExtracted",
            ),
            "GET_ITER_VIRTUAL": (
                "_GUARD_ITER_VIRTUAL",
                "tp -> _tp_iteritem == NULL",
                "GetIterVirtualExtracted",
            ),
        }
        for opcode, (uop, condition, module) in expected.items():
            with self.subTest(opcode=opcode):
                rule = extract_from_session(self.session, opcode)
                self.assertEqual(rule.family, "GET_ITER")
                self.assertEqual(rule.deopt.target, "GET_ITER")
                self.assertEqual(
                    [
                        (
                            guard.uop,
                            guard.condition,
                            guard.stack_offsets,
                            guard.stack_offset_expressions,
                        )
                        for guard in rule.guards
                    ],
                    [(uop, condition, (0,), ("0",))],
                )
                self.assertEqual(rule.runtime_effects, ())
                generated = generate_legacy_rocq(rule, installations)
                self.assertIn(f"Module {module}", generated)
                self.assertIn("GetIterConstructionExtracted", generated)
                self.assertIn("source_generic_branch_order_sound", generated)
                self.assertIn("extracted_dispatch_matches_generic", generated)

    def test_get_iter_backend_rejects_guard_drift(self) -> None:
        rule = extract_from_session(self.session, "GET_ITER_SELF")
        changed_guard = replace(rule.guards[0], stack_offset_expressions=("1",))
        changed_rule = replace(rule, guards=(changed_guard,))
        with self.assertRaisesRegex(CodegenError, "execution guards changed"):
            generate_legacy_rocq(changed_rule)

    def test_get_iter_construction_rejects_lost_self_fallthrough(self) -> None:
        report = build_get_iter_construction_report(self.cpython_root)
        changed_self = replace(
            report.self_installation,
            branch_facts=report.self_installation.branch_facts[1:],
        )
        with self.assertRaisesRegex(
            GetIterConstructionCodegenError, "selector paths changed"
        ):
            generate_get_iter_construction_rocq(
                replace(report, self_installation=changed_self)
            )

    def test_for_iter_joins_get_iter_installer_and_generic_next(self) -> None:
        report = build_for_iter_construction_report(self.cpython_root)
        self.assertEqual(report.schema_version, 1)
        self.assertEqual(report.installation_function, "_Py_Specialize_ForIter")
        self.assertEqual(
            report.generic_next.function, "_PyForIter_VirtualIteratorNext"
        )
        self.assertEqual(report.marker_origin.function, "_PyEval_GetIter")
        self.assertEqual(
            [path.target for path in report.installation_paths],
            [
                "FOR_ITER_RANGE",
                "FOR_ITER_GEN",
                "FOR_ITER_LIST",
                "FOR_ITER_TUPLE",
                "FOR_ITER_VIRTUAL",
            ],
        )
        virtual = next(
            path
            for path in report.installation_paths
            if path.target == "FOR_ITER_VIRTUAL"
        )
        self.assertEqual(
            [
                (fact.condition, fact.branch_taken)
                for fact in virtual.branch_facts
            ],
            [("PyStackRef_IsNull ( null_or_index )", False)],
        )
        self.assertTrue(report.generic_next.updates_tagged_index)
        self.assertTrue(
            report.generic_next.distinguishes_error_from_exhaustion
        )
        self.assertTrue(report.generic_next.clears_stop_iteration)
        certificate = generate_for_iter_construction_rocq(report)
        self.assertIn("Record InstalledInput", certificate)
        self.assertIn("source_generic_step_sound", certificate)
        self.assertIn("source_virtual_path", certificate)
        self.assertNotIn("Axiom ", certificate)
        self.assertNotIn("Parameter ", certificate)

    def test_for_iter_backends_are_source_linked(self) -> None:
        installations = build_installation_report(self.cpython_root)
        expected = {
            "FOR_ITER_LIST": "ForIterListExtracted",
            "FOR_ITER_TUPLE": "ForIterTupleExtracted",
            "FOR_ITER_RANGE": "ForIterRangeExtracted",
            "FOR_ITER_GEN": "ForIterGenExtracted",
            "FOR_ITER_VIRTUAL": "ForIterVirtualExtracted",
        }
        for opcode, module in expected.items():
            with self.subTest(opcode=opcode):
                rule = extract_from_session(self.session, opcode)
                self.assertEqual(rule.family, "FOR_ITER")
                self.assertEqual(rule.deopt.target, "FOR_ITER")
                generated = generate_legacy_rocq(rule, installations)
                self.assertIn(f"Module {module}", generated)
                self.assertIn("ForIterConstructionExtracted", generated)
                self.assertIn("source_generic_step_sound", generated)
                self.assertIn("extracted_dispatch_matches_generic", generated)

    def test_for_iter_backend_rejects_guard_and_effect_drift(self) -> None:
        rule = extract_from_session(self.session, "FOR_ITER_RANGE")
        changed_guard = replace(
            rule.guards[0], stack_offset_expressions=("0",)
        )
        with self.assertRaisesRegex(CodegenError, "execution guards changed"):
            generate_legacy_rocq(
                replace(rule, guards=(changed_guard,) + rule.guards[1:])
            )

        virtual = extract_from_session(self.session, "FOR_ITER_VIRTUAL")
        changed_effect = replace(
            virtual.runtime_effects[0], classification="allocation_failure"
        )
        with self.assertRaisesRegex(CodegenError, "runtime effects changed"):
            generate_legacy_rocq(
                replace(virtual, runtime_effects=(changed_effect,))
            )

    def test_for_iter_construction_rejects_lost_get_iter_protocol(self) -> None:
        report = build_for_iter_construction_report(self.cpython_root)
        changed_marker = replace(
            report.marker_origin,
            virtual_selector="tp -> _tp_iteritem == NULL",
        )
        with self.assertRaisesRegex(
            ForIterConstructionCodegenError,
            "generic/helper protocol evidence changed",
        ):
            generate_for_iter_construction_rocq(
                replace(report, marker_origin=changed_marker)
            )

    def test_send_joins_installer_generic_dispatch_and_marker_producers(
        self,
    ) -> None:
        report = build_send_construction_report(self.cpython_root)
        self.assertEqual(report.schema_version, 2)
        self.assertEqual(report.installation_function, "_Py_Specialize_Send")
        self.assertEqual(report.generic_send.op, "_SEND")
        self.assertEqual(
            [path.target for path in report.installation_paths],
            ["SEND_GEN", "SEND_VIRTUAL", "SEND_ASYNC_GEN"],
        )
        async_path = next(
            path
            for path in report.installation_paths
            if path.target == "SEND_ASYNC_GEN"
        )
        self.assertEqual(
            [
                (fact.condition, fact.branch_taken)
                for fact in async_path.branch_facts
            ],
            [
                ("tp == & PyGen_Type || tp == & PyCoro_Type", False),
                ("tp -> _tp_iteritem != NULL", False),
                ("tp == & _PyAsyncGenASend_Type", True),
            ],
        )
        self.assertTrue(report.generic_send.dispatches_inlined_frame)
        self.assertTrue(report.generic_send.iter_send_is_virtual_else)
        self.assertIn("PUSH_NULL", report.marker_origin.await_sequence)
        certificate = generate_send_construction_rocq(report)
        self.assertIn("Record InstalledInput", certificate)
        self.assertIn("source_generic_step_sound", certificate)
        self.assertIn("source_async_gen_path", certificate)
        self.assertNotIn("Axiom ", certificate)
        self.assertNotIn("Parameter ", certificate)

    def test_send_marker_follows_split_codegen_implementation(self) -> None:
        source_path = self.cpython_root / "Python" / "codegen.c"
        source = source_path.read_text()
        original = "codegen_visit_expr(compiler *c, expr_ty e)"
        replacement = (
            "codegen_visit_expr_impl(compiler *c, expr_ty e, "
            "bool result_is_unused)"
        )
        self.assertEqual(source.count(original), 1)
        changed = source.replace(original, replacement)
        lexer = self.session.analyzer.lexer
        tokens = _significant(
            lexer.tokenize(changed, filename=str(source_path)),
            lexer,
        )
        marker = _send_marker_origin(self.cpython_root, tokens)
        self.assertEqual(
            marker.await_codegen_function,
            "codegen_visit_expr_impl",
        )
        self.assertIn("PUSH_NULL", marker.await_sequence)

    def test_send_backends_are_source_linked(self) -> None:
        installations = build_installation_report(self.cpython_root)
        expected = {
            "SEND_GEN": "SendGenExtracted",
            "SEND_VIRTUAL": "SendVirtualExtracted",
            "SEND_ASYNC_GEN": "SendAsyncGenExtracted",
        }
        for opcode, module in expected.items():
            with self.subTest(opcode=opcode):
                rule = extract_from_session(self.session, opcode)
                self.assertEqual(rule.family, "SEND")
                self.assertEqual(rule.deopt.target, "SEND")
                generated = generate_legacy_rocq(rule, installations)
                self.assertIn(f"Module {module}", generated)
                self.assertIn("SendConstructionExtracted", generated)
                self.assertIn("source_generic_step_sound", generated)
                self.assertIn("extracted_dispatch_matches_generic", generated)

    def test_send_backend_rejects_guard_and_effect_drift(self) -> None:
        rule = extract_from_session(self.session, "SEND_ASYNC_GEN")
        changed_guard = replace(
            rule.guards[0], stack_offset_expressions=("1",)
        )
        with self.assertRaisesRegex(CodegenError, "execution guards changed"):
            generate_legacy_rocq(replace(rule, guards=(changed_guard,)))

        virtual = extract_from_session(self.session, "SEND_VIRTUAL")
        changed_effect = replace(
            virtual.runtime_effects[0], classification="allocation_failure"
        )
        with self.assertRaisesRegex(CodegenError, "runtime effects changed"):
            generate_legacy_rocq(
                replace(virtual, runtime_effects=(changed_effect,))
            )

    def test_send_construction_rejects_lost_fallthrough_or_marker(self) -> None:
        report = build_send_construction_report(self.cpython_root)
        async_path = next(
            path
            for path in report.installation_paths
            if path.target == "SEND_ASYNC_GEN"
        )
        changed_path = replace(
            async_path, branch_facts=async_path.branch_facts[1:]
        )
        changed_paths = tuple(
            changed_path if path.target == "SEND_ASYNC_GEN" else path
            for path in report.installation_paths
        )
        with self.assertRaisesRegex(
            SendConstructionCodegenError, "selector path changed"
        ):
            generate_send_construction_rocq(
                replace(report, installation_paths=changed_paths)
            )

        changed_marker = replace(report.marker_origin, await_sequence="")
        with self.assertRaisesRegex(
            SendConstructionCodegenError,
            "generic/marker protocol evidence changed",
        ):
            generate_send_construction_rocq(
                replace(report, marker_origin=changed_marker)
            )

    def test_store_subscr_joins_installer_generic_and_fast_paths(self) -> None:
        report = build_store_subscr_construction_report(self.cpython_root)
        self.assertEqual(report.schema_version, 1)
        self.assertEqual(
            report.installation_function, "_Py_Specialize_StoreSubscr"
        )
        self.assertEqual(report.generic_store.op, "_STORE_SUBSCR")
        self.assertEqual(
            [path.target for path in report.installation_paths],
            ["STORE_SUBSCR_LIST_INT", "STORE_SUBSCR_DICT"],
        )
        list_path = report.installation_paths[0]
        self.assertEqual(len(list_path.branch_facts), 3)
        self.assertTrue(all(fact.branch_taken for fact in list_path.branch_facts))
        self.assertIn("PyObject_SetItem", report.generic_store.setitem_call)
        self.assertTrue(report.generic_store.decref_precedes_error_check)
        self.assertIn("LOCK_OBJECT", report.fast_store.list_lock_guard)
        self.assertIn(
            "FT_ATOMIC_STORE_PTR_RELEASE", report.fast_store.list_update
        )
        self.assertIn(
            "_PyDict_SetItem_Take2", report.fast_store.dict_update_call
        )
        certificate = generate_store_subscr_construction_rocq(report)
        self.assertIn("Record InstalledInput", certificate)
        self.assertIn("source_generic_step_sound", certificate)
        self.assertNotIn("Axiom ", certificate)
        self.assertNotIn("Parameter ", certificate)

    def test_store_subscr_construction_rejects_lost_source_evidence(self) -> None:
        report = build_store_subscr_construction_report(self.cpython_root)
        changed_generic = replace(report.generic_store, setitem_call="")
        with self.assertRaisesRegex(
            StoreSubscrConstructionCodegenError,
            "generic/fast evidence changed",
        ):
            generate_store_subscr_construction_rocq(
                replace(report, generic_store=changed_generic)
            )

        list_path = report.installation_paths[0]
        changed_path = replace(
            list_path, branch_facts=list_path.branch_facts[1:]
        )
        with self.assertRaisesRegex(
            StoreSubscrConstructionCodegenError, "selector path changed"
        ):
            generate_store_subscr_construction_rocq(
                replace(
                    report,
                    installation_paths=(
                        changed_path,
                        report.installation_paths[1],
                    ),
                )
            )

    def test_store_subscr_backends_are_source_linked(self) -> None:
        installations = build_installation_report(self.cpython_root)
        expected = {
            "STORE_SUBSCR_LIST_INT": "StoreSubscrListIntExtracted",
            "STORE_SUBSCR_DICT": "StoreSubscrDictExtracted",
        }
        for opcode, module in expected.items():
            with self.subTest(opcode=opcode):
                rule = extract_from_session(self.session, opcode)
                generated = generate_legacy_rocq(rule, installations)
                self.assertIn(f"Module {module}", generated)
                self.assertIn("StoreSubscrConstructionExtracted", generated)
                self.assertIn("source_generic_step_sound", generated)
                self.assertIn("extracted_dispatch_matches_generic", generated)

    def test_store_subscr_backend_rejects_guard_and_effect_drift(self) -> None:
        list_rule = extract_from_session(self.session, "STORE_SUBSCR_LIST_INT")
        changed_guard = replace(
            list_rule.guards[0], stack_offset_expressions=("1",)
        )
        with self.assertRaisesRegex(CodegenError, "execution guards changed"):
            generate_legacy_rocq(replace(list_rule, guards=(changed_guard,) + list_rule.guards[1:]))

        dict_rule = extract_from_session(self.session, "STORE_SUBSCR_DICT")
        changed_effect = replace(
            dict_rule.runtime_effects[0], classification="allocation_failure"
        )
        with self.assertRaisesRegex(CodegenError, "runtime effects changed"):
            generate_legacy_rocq(
                replace(dict_rule, runtime_effects=(changed_effect,))
            )

    def test_load_global_joins_installer_cache_and_execution_paths(self) -> None:
        report = build_load_global_construction_report(self.cpython_root)
        self.assertEqual(report.schema_version, 1)
        self.assertTrue(report.wrapper_uses_two_object_critical_section)
        self.assertEqual(
            [path.target for path in report.installation_paths],
            ["LOAD_GLOBAL_MODULE", "LOAD_GLOBAL_BUILTIN"],
        )
        self.assertEqual(
            [
                (fact.condition, fact.branch_taken)
                for fact in report.installation_paths[1].branch_facts
            ],
            [("index != DKIX_EMPTY", False)],
        )
        self.assertEqual(
            [(write.target, write.field) for write in report.cache_writes],
            [
                ("LOAD_GLOBAL_MODULE", "index"),
                ("LOAD_GLOBAL_MODULE", "module_keys_version"),
                ("LOAD_GLOBAL_BUILTIN", "index"),
                ("LOAD_GLOBAL_BUILTIN", "module_keys_version"),
                ("LOAD_GLOBAL_BUILTIN", "builtin_keys_version"),
            ],
        )
        self.assertEqual(len(report.cache_bindings), 5)
        self.assertEqual(report.generic_load.op, "_LOAD_GLOBAL")
        self.assertIn(
            "_PyEval_LoadGlobalStackRef", report.generic_load.helper_call
        )
        certificate = generate_load_global_construction_rocq(report)
        self.assertIn("Record InstalledInput", certificate)
        self.assertIn("installed_cache_relation", certificate)
        self.assertIn("source_generic_step_sound", certificate)
        self.assertNotIn("Axiom ", certificate)
        self.assertNotIn("Parameter ", certificate)

    def test_load_global_construction_rejects_lost_provenance(self) -> None:
        report = build_load_global_construction_report(self.cpython_root)
        changed_binding = replace(report.cache_bindings[0], written_value="")
        with self.assertRaisesRegex(
            LoadGlobalConstructionCodegenError, "cache write/read join changed"
        ):
            generate_load_global_construction_rocq(
                replace(
                    report,
                    cache_bindings=(changed_binding,) + report.cache_bindings[1:],
                )
            )

        builtin_path = report.installation_paths[1]
        changed_path = replace(builtin_path, branch_facts=())
        with self.assertRaisesRegex(
            LoadGlobalConstructionCodegenError, "selector path changed"
        ):
            generate_load_global_construction_rocq(
                replace(
                    report,
                    installation_paths=(
                        report.installation_paths[0],
                        changed_path,
                    ),
                )
            )

    def test_load_global_backends_are_source_linked(self) -> None:
        installations = build_installation_report(self.cpython_root)
        expected = {
            "LOAD_GLOBAL_MODULE": "LoadGlobalModuleExtracted",
            "LOAD_GLOBAL_BUILTIN": "LoadGlobalBuiltinExtracted",
        }
        for opcode, module in expected.items():
            with self.subTest(opcode=opcode):
                rule = extract_from_session(self.session, opcode)
                generated = generate_legacy_rocq(rule, installations)
                self.assertIn(f"Module {module}", generated)
                self.assertIn("LoadGlobalConstructionExtracted", generated)
                self.assertIn("source_generic_step_sound", generated)
                self.assertIn("extracted_dispatch_matches_generic", generated)

    def test_load_global_backend_rejects_guard_and_exit_drift(self) -> None:
        module_rule = extract_from_session(self.session, "LOAD_GLOBAL_MODULE")
        changed_guard = replace(module_rule.guards[0], condition="false")
        with self.assertRaisesRegex(CodegenError, "execution guards changed"):
            generate_legacy_rocq(
                replace(
                    module_rule,
                    guards=(changed_guard,) + module_rule.guards[1:],
                )
            )

        builtin_rule = extract_from_session(self.session, "LOAD_GLOBAL_BUILTIN")
        changed_exit = replace(
            builtin_rule.exits[-1], classification="specialization_guard"
        )
        with self.assertRaisesRegex(CodegenError, "exits changed"):
            generate_legacy_rocq(
                replace(
                    builtin_rule,
                    exits=builtin_rule.exits[:-1] + (changed_exit,),
                )
            )

    def test_contains_op_joins_installer_protocol_and_helpers(self) -> None:
        report = build_contains_op_construction_report(self.cpython_root)
        self.assertEqual(report.schema_version, 1)
        self.assertEqual(
            [path.target for path in report.installation_paths],
            ["CONTAINS_OP_DICT", "CONTAINS_OP_SET"],
        )
        self.assertEqual(
            [
                (fact.condition, fact.branch_taken)
                for fact in report.installation_paths[1].branch_facts
            ],
            [
                ("PyAnyDict_CheckExact ( value )", False),
                (
                    "PySet_CheckExact ( value ) || "
                    "PyFrozenSet_CheckExact ( value )",
                    True,
                ),
            ],
        )
        self.assertEqual(report.generic_step.op, "_CONTAINS_OP")
        self.assertIn(
            "PySequence_Contains", report.generic_step.helper_call
        )
        self.assertEqual(report.dict_fast_step.op, "_CONTAINS_OP_DICT")
        self.assertIn("PyDict_Contains", report.dict_fast_step.helper_call)
        self.assertEqual(report.set_fast_step.op, "_CONTAINS_OP_SET")
        self.assertIn("_PySet_Contains", report.set_fast_step.helper_call)
        protocol = report.protocol_dispatch
        self.assertTrue(protocol.calls_sq_contains)
        self.assertTrue(protocol.iterator_fallback)
        self.assertTrue(protocol.dict_direct_and_slot_share_helper)
        self.assertTrue(protocol.dict_and_frozendict_share_sequence_table)
        self.assertTrue(protocol.set_slot_delegates_to_direct_helper)
        self.assertTrue(protocol.set_and_frozenset_share_sequence_table)
        certificate = generate_contains_op_construction_rocq(report)
        self.assertIn("Record InstalledInput", certificate)
        self.assertIn("source_generic_step_sound", certificate)
        self.assertNotIn("Axiom ", certificate)
        self.assertNotIn("Parameter ", certificate)

    def test_contains_op_construction_rejects_lost_source_evidence(self) -> None:
        report = build_contains_op_construction_report(self.cpython_root)
        set_path = report.installation_paths[1]
        changed_path = replace(
            set_path, branch_facts=set_path.branch_facts[1:]
        )
        with self.assertRaisesRegex(
            ContainsOpConstructionCodegenError, "selector path changed"
        ):
            generate_contains_op_construction_rocq(
                replace(
                    report,
                    installation_paths=(
                        report.installation_paths[0],
                        changed_path,
                    ),
                )
            )

        changed_protocol = replace(
            report.protocol_dispatch,
            set_slot_delegates_to_direct_helper=False,
        )
        with self.assertRaisesRegex(
            ContainsOpConstructionCodegenError,
            "protocol-dispatch evidence changed",
        ):
            generate_contains_op_construction_rocq(
                replace(report, protocol_dispatch=changed_protocol)
            )

    def test_contains_op_backends_are_source_linked(self) -> None:
        installations = build_installation_report(self.cpython_root)
        expected = {
            "CONTAINS_OP_DICT": "ContainsOpDictExtracted",
            "CONTAINS_OP_SET": "ContainsOpSetExtracted",
        }
        for opcode, module in expected.items():
            with self.subTest(opcode=opcode):
                rule = extract_from_session(self.session, opcode)
                generated = generate_legacy_rocq(rule, installations)
                self.assertIn(f"Module {module}", generated)
                self.assertIn("ContainsOpConstructionExtracted", generated)
                self.assertIn("source_generic_step_sound", generated)
                self.assertIn(
                    "extracted_dispatch_matches_generic", generated
                )

    def test_contains_op_backend_rejects_guard_and_effect_drift(self) -> None:
        dict_rule = extract_from_session(self.session, "CONTAINS_OP_DICT")
        changed_guard = replace(dict_rule.guards[0], condition="false")
        with self.assertRaisesRegex(CodegenError, "execution guards changed"):
            generate_legacy_rocq(
                replace(dict_rule, guards=(changed_guard,))
            )

        set_rule = extract_from_session(self.session, "CONTAINS_OP_SET")
        changed_effect = replace(
            set_rule.runtime_effects[0], classification="allocation_failure"
        )
        with self.assertRaisesRegex(CodegenError, "runtime effects changed"):
            generate_legacy_rocq(
                replace(set_rule, runtime_effects=(changed_effect,))
            )

    def test_unicode_add_joins_installer_protocol_helpers_and_store(self) -> None:
        report = build_unicode_add_construction_report(self.cpython_root)
        self.assertEqual(report.schema_version, 3)
        self.assertEqual(
            [path.target for path in report.installation_paths],
            [
                "BINARY_OP_ADD_UNICODE",
                "BINARY_OP_INPLACE_ADD_UNICODE",
            ],
        )
        expected_prefix = [
            ("! Py_IS_TYPE ( lhs , Py_TYPE ( rhs ) )", False),
            ("PyUnicode_CheckExact ( lhs )", True),
        ]
        self.assertEqual(
            [
                (fact.condition, fact.branch_taken)
                for fact in report.installation_paths[0].branch_facts
            ],
            expected_prefix
            + [
                (
                    "to_store && PyStackRef_AsPyObjectBorrow "
                    "( locals [ next . op . arg ] ) == lhs",
                    False,
                )
            ],
        )
        self.assertEqual(
            [
                (fact.condition, fact.branch_taken)
                for fact in report.installation_paths[1].branch_facts
            ],
            expected_prefix
            + [
                (
                    "to_store && PyStackRef_AsPyObjectBorrow "
                    "( locals [ next . op . arg ] ) == lhs",
                    True,
                )
            ],
        )
        generic = report.generic_protocol
        self.assertEqual(generic.generic_op, "_BINARY_OP")
        self.assertEqual(generic.add_dispatch_helper, "PyNumber_Add")
        self.assertEqual(
            generic.inplace_dispatch_helper, "PyNumber_InPlaceAdd"
        )
        self.assertTrue(generic.add_falls_back_to_sq_concat)
        self.assertTrue(
            generic.inplace_falls_back_to_sq_inplace_or_concat
        )
        self.assertEqual(
            generic.success_cleanup_protocol,
            "retained-inputs+cleanup-uops",
        )
        self.assertTrue(
            report.unicode_helpers.sequence_concat_is_unicode_concat
        )
        self.assertEqual(
            report.unicode_helpers.modifiable_helper,
            "_PyUnicode_IsModifiable",
        )
        self.assertEqual(report.plain_fast_step.error_primitive, "ERROR_NO_POP")
        self.assertTrue(report.plain_fast_step.preserves_inputs_until_error)
        self.assertEqual(report.plain_fast_step.output_arity, 3)
        self.assertIsNone(report.plain_fast_step.guard_exit_primitive)
        self.assertTrue(report.inplace_fast_step.requires_next_store_fast)
        self.assertTrue(report.inplace_fast_step.guards_target_local_alias)
        self.assertTrue(report.inplace_fast_step.closes_left_before_append)
        self.assertEqual(report.inplace_fast_step.error_primitive, "ERROR_IF")
        self.assertFalse(report.inplace_fast_step.preserves_inputs_until_error)
        self.assertEqual(report.inplace_fast_step.output_arity, 1)
        self.assertEqual(report.inplace_fast_step.guard_exit_primitive, "EXIT_IF")
        certificate = generate_unicode_add_construction_rocq(report)
        self.assertIn("Record InstalledInput", certificate)
        self.assertIn("installed_precondition", certificate)
        self.assertIn("source_generic_step_sound", certificate)
        self.assertNotIn("Axiom ", certificate)
        self.assertNotIn("Parameter ", certificate)

    def test_unicode_add_construction_rejects_lost_store_or_slot_evidence(
        self,
    ) -> None:
        report = build_unicode_add_construction_report(self.cpython_root)
        with self.assertRaisesRegex(
            UnicodeAddConstructionCodegenError,
            "unicode-add construction schema changed",
        ):
            generate_unicode_add_construction_rocq(
                replace(report, schema_version=2)
            )

        inplace_path = report.installation_paths[1]
        changed_path = replace(
            inplace_path, branch_facts=inplace_path.branch_facts[:-1]
        )
        with self.assertRaisesRegex(
            UnicodeAddConstructionCodegenError, "selector path changed"
        ):
            generate_unicode_add_construction_rocq(
                replace(
                    report,
                    installation_paths=(
                        report.installation_paths[0],
                        changed_path,
                    ),
                )
            )

        changed_helpers = replace(
            report.unicode_helpers,
            sequence_concat_is_unicode_concat=False,
        )
        with self.assertRaisesRegex(
            UnicodeAddConstructionCodegenError,
            "unicode helper/slot evidence changed",
        ):
            generate_unicode_add_construction_rocq(
                replace(report, unicode_helpers=changed_helpers)
            )

    def test_unicode_add_backends_are_source_linked(self) -> None:
        installations = build_installation_report(self.cpython_root)
        expected = {
            "BINARY_OP_ADD_UNICODE": "BinaryOpAddUnicodeExtracted",
            "BINARY_OP_INPLACE_ADD_UNICODE":
                "BinaryOpInplaceAddUnicodeExtracted",
        }
        for opcode, module in expected.items():
            with self.subTest(opcode=opcode):
                rule = extract_from_session(self.session, opcode)
                generated = generate_legacy_rocq(rule, installations)
                self.assertIn(f"Module {module}", generated)
                self.assertIn(
                    "UnicodeAddConstructionExtracted", generated
                )
                self.assertIn("source_generic_step_sound", generated)
                self.assertIn(
                    "extracted_dispatch_matches_generic", generated
                )

    def test_unicode_add_backend_rejects_guard_and_effect_drift(self) -> None:
        plain = extract_from_session(self.session, "BINARY_OP_ADD_UNICODE")
        changed_guard = replace(plain.guards[0], condition="false")
        with self.assertRaisesRegex(CodegenError, "execution guards changed"):
            generate_legacy_rocq(
                replace(
                    plain,
                    guards=(changed_guard,) + plain.guards[1:],
                )
            )

        inplace = extract_from_session(
            self.session, "BINARY_OP_INPLACE_ADD_UNICODE"
        )
        changed_effect = replace(
            inplace.runtime_effects[0], primitive="ERROR_NO_POP"
        )
        with self.assertRaisesRegex(CodegenError, "runtime effects changed"):
            generate_legacy_rocq(
                replace(inplace, runtime_effects=(changed_effect,))
            )

    def test_load_super_attr_joins_compiler_installer_and_protocol(self) -> None:
        report = build_load_super_attr_construction_report(self.cpython_root)
        self.assertEqual(report.schema_version, 1)
        self.assertEqual(
            [path.target for path in report.installation_paths],
            ["LOAD_SUPER_ATTR_ATTR", "LOAD_SUPER_ATTR_METHOD"],
        )
        self.assertEqual(
            [
                [
                    (fact.condition, fact.branch_taken)
                    for fact in path.branch_facts
                ]
                for path in report.installation_paths
            ],
            [[("load_method", False)], [("load_method", True)]],
        )
        self.assertTrue(report.compiler.excludes_dunder_class)
        self.assertTrue(report.compiler.requires_global_implicit_super)
        self.assertTrue(report.compiler.accepts_exactly_zero_or_two_args)
        self.assertTrue(report.compiler.method_emits_following_call)
        self.assertEqual(
            (report.compiler.attr_low_bits, report.compiler.method_low_bits),
            (2, 3),
        )
        self.assertTrue(report.generic_step.constructs_super_with_vectorcall)
        self.assertTrue(report.generic_step.gets_attribute_from_super_object)
        self.assertTrue(report.method_fast_step.returns_self_or_null_call_shape)
        self.assertTrue(
            report.super_protocol.getattro_special_cases_dunder_class
        )
        certificate = generate_load_super_attr_construction_rocq(report)
        self.assertIn("Inductive SuccessfulSourcePath", certificate)
        self.assertIn("Record InstalledInput", certificate)
        self.assertIn("source_generic_context_sound", certificate)
        self.assertNotIn("Axiom ", certificate)
        self.assertNotIn("Parameter ", certificate)

    def test_load_super_attr_rejects_lost_compiler_exclusion(self) -> None:
        source_path = self.cpython_root / "Python" / "codegen.c"
        source = source_path.read_text()
        original = (
            '_PyUnicode_EqualToASCIIString(attr->v.Attribute.attr, '
            '"__class__")'
        )
        mutated = (
            '_PyUnicode_EqualToASCIIString(attr->v.Attribute.attr, '
            '"__not_class__")'
        )
        self.assertEqual(source.count(original), 1)
        lexer = self.session.analyzer.lexer
        tokens = _significant(
            lexer.tokenize(
                source.replace(original, mutated), filename=str(source_path)
            ),
            lexer,
        )
        with self.assertRaisesRegex(
            CacheConstructionError, "can_optimize_super_call source fragment"
        ):
            _load_super_attr_compiler_evidence(tokens)

        report = build_load_super_attr_construction_report(self.cpython_root)
        changed_compiler = replace(
            report.compiler, excludes_dunder_class=False
        )
        with self.assertRaisesRegex(
            LoadSuperAttrConstructionCodegenError,
            "compiler evidence changed",
        ):
            generate_load_super_attr_construction_rocq(
                replace(report, compiler=changed_compiler)
            )

    def test_load_super_attr_backends_are_source_linked(self) -> None:
        installations = build_installation_report(self.cpython_root)
        expected = {
            "LOAD_SUPER_ATTR_ATTR": (
                "LoadSuperAttrAttrExtracted",
                "extracted_dispatch input =\n      extracted_generic input",
            ),
            "LOAD_SUPER_ATTR_METHOD": (
                "LoadSuperAttrMethodExtracted",
                "observe_method (extracted_dispatch input) =",
            ),
        }
        for opcode, (module, observation) in expected.items():
            with self.subTest(opcode=opcode):
                rule = extract_from_session(self.session, opcode)
                generated = generate_legacy_rocq(rule, installations)
                self.assertIn(f"Module {module}", generated)
                self.assertIn(
                    "LoadSuperAttrConstructionExtracted", generated
                )
                self.assertIn("source_generic_context_sound", generated)
                self.assertIn(
                    "extracted_dispatch_observation_matches_generic",
                    generated,
                )
                self.assertIn(observation, generated)

    def test_load_super_attr_backend_rejects_guard_and_body_drift(self) -> None:
        attr = extract_from_session(self.session, "LOAD_SUPER_ATTR_ATTR")
        changed_guard = replace(attr.guards[0], condition="false")
        with self.assertRaisesRegex(CodegenError, "execution guards changed"):
            generate_legacy_rocq(
                replace(
                    attr,
                    guards=(changed_guard,) + attr.guards[1:],
                )
            )

        method = extract_from_session(
            self.session, "LOAD_SUPER_ATTR_METHOD"
        )
        changed_action = replace(
            method.fast_action,
            body=method.fast_action.body.replace(
                "_PySuper_Lookup", "_PySuper_Search"
            ),
        )
        with self.assertRaisesRegex(CodegenError, "fast body changed"):
            generate_legacy_rocq(replace(method, fast_action=changed_action))

    def test_unconditional_specialization_can_have_no_guards(self) -> None:
        rule = extract_from_session(self.session, "JUMP_BACKWARD_NO_JIT")
        self.assertEqual(rule.guards, ())
        self.assertEqual(rule.fast_action.kind, "macro")

    def test_flush_boundary_is_preserved(self) -> None:
        rule = extract_from_session(self.session, "CALL_BOUND_METHOD_EXACT_ARGS")
        self.assertTrue(any(isinstance(part, FlushPart) for part in rule.parts))
        self.assertEqual(rule.fast_action.kind, "macro")

    def test_all_cpython_specializations_are_extractable(self) -> None:
        report = build_coverage_report(self.cpython_root)
        self.assertEqual(report.total_specializations, 91)
        self.assertEqual(report.extractable, report.total_specializations)
        self.assertEqual(report.extraction_unsupported, 0)
        self.assertEqual(report.rocq_backends_validated, 89)
        self.assertEqual(report.rocq_backends_rejected, 0)
        self.assertEqual(report.proofs_refuted, 2)
        self.assertEqual(report.proofs_open, 0)

        bound_method = next(
            entry
            for entry in report.entries
            if entry.name == CALL_KW_BOUND_METHOD_TARGET
        )
        self.assertEqual(bound_method.rocq_backend_status, "none")
        self.assertEqual(bound_method.verification_status, "refuted")
        self.assertIn("RecursionError", bound_method.verification_reason)
        self.assertIn(
            "source_call_kw_bound_method_refinement_refuted",
            bound_method.verification_evidence,
        )

        call_ex_py = next(
            entry for entry in report.entries if entry.name == CALL_EX_PY_TARGET
        )
        self.assertEqual(call_ex_py.rocq_backend_status, "none")
        self.assertEqual(call_ex_py.verification_status, "refuted")
        self.assertIn("RecursionError", call_ex_py.verification_reason)
        self.assertIn(
            "source_call_ex_py_refinement_failure_region",
            call_ex_py.verification_evidence,
        )

    def test_final_rules_source_certificate(self) -> None:
        report = build_final_rules_report(self.cpython_root)
        self.assertEqual(report.binary_extend.target, "BINARY_OP_EXTEND")
        self.assertEqual(report.descriptor_count, 40)
        self.assertEqual(
            report.call_alloc_init.target, "CALL_ALLOC_AND_ENTER_INIT"
        )
        binary_rocq, call_rocq = generate_final_rules_rocq(report)
        self.assertIn("source_refinement", binary_rocq)
        self.assertIn("source_refinement", call_rocq)

    def test_call_alloc_init_construction_is_independent_of_binary_extend(
        self,
    ) -> None:
        report = build_call_alloc_init_construction_report(self.cpython_root)
        self.assertEqual(report.protocol, "retained-split-guards")
        self.assertEqual(
            report.call_alloc_init.target, "CALL_ALLOC_AND_ENTER_INIT"
        )
        self.assertFalse(hasattr(report, "binary_extend"))
        generated = generate_call_alloc_init_rocq(report)
        self.assertIn("source_refinement", generated)
        self.assertNotIn("BinaryOpExtend", generated)

    def test_call_kw_construction_reports_proved_and_refuted_rules(self) -> None:
        report = build_call_kw_construction_report(self.cpython_root)
        self.assertEqual(report.schema_version, 2)
        execution = {item.target: item for item in report.execution}
        self.assertTrue(execution[CALL_KW_PY_TARGET].has_recursion_guard)
        self.assertFalse(
            execution[CALL_KW_BOUND_METHOD_TARGET].has_recursion_guard
        )
        self.assertFalse(execution[CALL_KW_NON_PY_TARGET].has_recursion_guard)
        results = {item.target: item for item in report.verification_results}
        self.assertEqual(results[CALL_KW_PY_TARGET].status, "proved")
        self.assertEqual(
            results[CALL_KW_BOUND_METHOD_TARGET].status, "refuted"
        )
        self.assertEqual(results[CALL_KW_NON_PY_TARGET].status, "proved")
        self.assertEqual(
            results[CALL_KW_BOUND_METHOD_TARGET].missing_source_guard,
            "_CHECK_RECURSION_REMAINING",
        )

        generated = generate_call_kw_construction_rocq(report)
        self.assertIn("source_call_kw_py_refinement", generated)
        self.assertIn("source_call_kw_non_py_refinement", generated)
        self.assertIn(
            "source_call_kw_bound_method_refinement_refuted", generated
        )

    def test_call_kw_capability_reports_are_independent_and_legacy_equivalent(
        self,
    ) -> None:
        python = build_python_frame_call_kw_construction_report(
            self.cpython_root
        )
        bound = build_bound_method_call_kw_construction_report(
            self.cpython_root
        )
        non_python = build_non_python_call_kw_construction_report(
            self.cpython_root
        )
        self.assertEqual(python.schema_version, 1)
        self.assertEqual(bound.schema_version, 1)
        self.assertEqual(non_python.schema_version, 1)
        self.assertFalse(hasattr(non_python, "cache_layout"))
        self.assertFalse(hasattr(non_python, "generic_recursion"))
        self.assertEqual(
            combine_call_kw_capability_reports(
                python, bound, non_python
            ).to_dict(),
            build_call_kw_construction_report(self.cpython_root).to_dict(),
        )
        generated = (
            generate_python_frame_call_kw_construction_rocq(python),
            generate_bound_method_call_kw_construction_rocq(bound),
            generate_non_python_call_kw_construction_rocq(non_python),
        )
        self.assertIn("source_call_kw_py_refinement", generated[0])
        self.assertNotIn("source_call_kw_non_py_refinement", generated[0])
        self.assertIn(
            "source_call_kw_bound_method_refinement_refuted", generated[1]
        )
        self.assertNotIn("source_call_kw_py_refinement", generated[1])
        self.assertIn("source_call_kw_non_py_refinement", generated[2])
        self.assertNotIn(
            "source_call_kw_bound_method_refinement_refuted", generated[2]
        )

    def test_call_kw_bound_method_guard_addition_selects_positive_variant(
        self,
    ) -> None:
        source = (self.cpython_root / "Python" / "bytecodes.c").read_text()
        scope_start = source.index("macro(CALL_KW_BOUND_METHOD)")
        scope_end = source.index(
            "specializing op(_SPECIALIZE_CALL_KW", scope_start
        )
        fragment = source[scope_start:scope_end]
        old = "            _PY_FRAME_KW +\n"
        self.assertEqual(fragment.count(old), 1)
        repaired_fragment = fragment.replace(
            old,
            "            _CHECK_RECURSION_REMAINING +\n" + old,
            1,
        )
        repaired_source = (
            source[:scope_start] + repaired_fragment + source[scope_end:]
        )

        with tempfile.TemporaryDirectory(
            prefix="cpython-call-kw-bound-guard-test-"
        ) as temporary:
            bytecodes = Path(temporary) / "Python" / "bytecodes.c"
            bytecodes.parent.mkdir(parents=True)
            bytecodes.write_text(repaired_source)
            session = analyze_cpython_source_file(self.cpython_root, bytecodes)
            rule = extract_from_session(session, CALL_KW_BOUND_METHOD_TARGET)
            report = build_bound_method_call_kw_construction_report(
                self.cpython_root, bytecodes_source=bytecodes
            )

        self.assertTrue(
            any(
                "py_recursion_remaining" in guard.condition
                for guard in rule.guards
            )
        )
        self.assertEqual(report.execution.variant_id, "keyword-bound-python")
        self.assertTrue(report.execution.has_recursion_guard)
        self.assertEqual(report.verification_result.status, "proved")
        self.assertEqual(
            report.verification_result.theorem,
            "CPythonCallKw.call_kw_bound_method_guarded_refinement",
        )
        generated = generate_bound_method_call_kw_construction_rocq(report)
        self.assertIn("source_call_kw_bound_method_refinement", generated)
        self.assertNotIn(
            "source_call_kw_bound_method_refinement_refuted", generated
        )

    def test_call_kw_targets_are_discovered_from_selector_paths(self) -> None:
        installations = build_installation_report(self.cpython_root)
        functions = {"specialize_py_call_kw", "_Py_Specialize_CallKw"}
        original_targets = {
            provenance.target
            for site in installations.sites
            if site.function in functions
            for provenance in site.target_provenance
        }
        renamings = {
            target: f"RENAMED_CALL_KW_{index}"
            for index, target in enumerate(sorted(original_targets))
        }
        renamed_sites = tuple(
            replace(
                site,
                target_candidates=tuple(
                    renamings.get(target, target)
                    for target in site.target_candidates
                ),
                target_provenance=tuple(
                    replace(
                        provenance,
                        target=renamings.get(
                            provenance.target, provenance.target
                        ),
                    )
                    for provenance in site.target_provenance
                ),
            )
            if site.function in functions
            else site
            for site in installations.sites
        )
        targets = _discover_call_kw_targets(
            replace(installations, sites=renamed_sites)
        )
        self.assertEqual(
            {targets.python, targets.bound_method, targets.non_python},
            set(renamings.values()),
        )

    def test_call_kw_passing_backends_are_source_linked(self) -> None:
        for opcode, module, construction in (
            (
                CALL_KW_PY_TARGET,
                "CallKwPyExtracted",
                "CallKwPythonFrameConstructionExtracted",
            ),
            (
                CALL_KW_NON_PY_TARGET,
                "CallKwNonPyExtracted",
                "CallKwNonPythonConstructionExtracted",
            ),
        ):
            generated = generate_legacy_rocq(
                extract_from_session(self.session, opcode),
                build_installation_report(self.cpython_root),
            )
            self.assertIn(f"Module {module}.", generated)
            self.assertIn("extracted_proof_obligations", generated)
            self.assertIn(construction, generated)

    def test_call_kw_backend_rejects_guard_drift(self) -> None:
        rule = extract_from_session(self.session, CALL_KW_PY_TARGET)
        changed = replace(
            rule.guards[0], condition="IS_OTHER_HOOKED ( tstate )"
        )
        with self.assertRaisesRegex(CodegenError, "execution guards changed"):
            generate_legacy_rocq(replace(rule, guards=(changed,) + rule.guards[1:]))

    def test_call_ex_construction_reports_failure_region_and_proof(self) -> None:
        report = build_call_ex_construction_report(self.cpython_root)
        self.assertEqual(report.schema_version, 2)
        execution = {item.target: item for item in report.execution}
        self.assertFalse(execution[CALL_EX_PY_TARGET].has_recursion_guard)
        self.assertTrue(
            execution[CALL_EX_PY_TARGET].callargs_conversion_before_callable_guard
        )
        self.assertFalse(
            execution[
                CALL_EX_NON_PY_TARGET
            ].callargs_conversion_before_callable_guard
        )
        results = {item.target: item for item in report.verification_results}
        self.assertEqual(results[CALL_EX_PY_TARGET].status, "refuted")
        self.assertEqual(results[CALL_EX_NON_PY_TARGET].status, "proved")
        self.assertEqual(
            results[CALL_EX_PY_TARGET].missing_source_guard,
            "_CHECK_RECURSION_REMAINING",
        )
        self.assertEqual(len(report.verification_failure_regions), 1)
        region = report.verification_failure_regions[0]
        self.assertEqual(region.target, CALL_EX_PY_TARGET)
        self.assertFalse(region.bug_classification)
        self.assertIn("py_recursion_remaining = 0", region.state_predicate)

        generated = generate_call_ex_construction_rocq(report)
        self.assertIn("source_call_ex_non_py_refinement", generated)
        self.assertIn(
            "source_call_ex_py_refinement_failure_region", generated
        )

    def test_call_ex_targets_are_discovered_from_selector_paths(self) -> None:
        installations = build_installation_report(self.cpython_root)
        function = "_Py_Specialize_CallFunctionEx"
        sites = tuple(
            site for site in installations.sites if site.function == function
        )
        original_targets = {
            provenance.target
            for site in sites
            for provenance in site.target_provenance
        }
        renamings = {
            target: f"RENAMED_CALL_EX_{index}"
            for index, target in enumerate(sorted(original_targets))
        }
        renamed = replace(
            installations,
            sites=tuple(
                replace(
                    item,
                    target_candidates=tuple(
                        renamings.get(target, target)
                        for target in item.target_candidates
                    ),
                    target_provenance=tuple(
                        replace(
                            provenance,
                            target=renamings.get(
                                provenance.target, provenance.target
                            ),
                        )
                        for provenance in item.target_provenance
                    ),
                )
                if item.function == function
                else item
                for item in installations.sites
            ),
        )
        report = build_call_ex_construction_report(self.cpython_root)
        targets = _discover_call_ex_targets(
            renamed, report.installer.exact_python_selector
        )
        self.assertEqual(
            {targets.python, targets.non_python}, set(renamings.values())
        )

    def test_call_ex_non_py_backend_is_source_linked(self) -> None:
        generated = generate_legacy_rocq(
            extract_from_session(self.session, CALL_EX_NON_PY_TARGET),
            build_installation_report(self.cpython_root),
        )
        self.assertIn("Module CallExNonPyGeneralExtracted.", generated)
        self.assertIn("CallExConstructionExtracted", generated)
        self.assertIn("extracted_proof_obligations", generated)

    def test_call_ex_backend_rejects_guard_drift(self) -> None:
        rule = extract_from_session(self.session, CALL_EX_NON_PY_TARGET)
        changed = replace(
            rule.guards[0], condition="Py_TYPE ( func ) == & Other_Type"
        )
        with self.assertRaisesRegex(CodegenError, "execution guards changed"):
            generate_legacy_rocq(replace(rule, guards=(changed,)))

    def test_call_ex_codegen_rejects_failure_region_reclassification(self) -> None:
        report = build_call_ex_construction_report(self.cpython_root)
        region = replace(
            report.verification_failure_regions[0], bug_classification=True
        )
        with self.assertRaisesRegex(
            CallExConstructionCodegenError,
            "verification-failure regions changed",
        ):
            generate_call_ex_construction_rocq(
                replace(report, verification_failure_regions=(region,))
            )

    def test_call_purpose_construction_tracks_source_and_observations(self) -> None:
        report = build_call_purpose_construction_report(self.cpython_root)
        self.assertEqual(report.schema_version, 3)
        self.assertEqual(
            [item.target for item in report.installations],
            [
                CALL_PURPOSE_BUILTIN_CLASS,
                CALL_PURPOSE_ISINSTANCE,
                CALL_PURPOSE_LIST_APPEND,
            ],
        )
        self.assertEqual(
            [item.target for item in report.execution],
            [
                CALL_PURPOSE_BUILTIN_CLASS,
                CALL_PURPOSE_ISINSTANCE,
                CALL_PURPOSE_LIST_APPEND,
            ],
        )
        execution = {item.target: item for item in report.execution}
        self.assertTrue(report.generic_call.uses_instrumented_vectorcall)
        self.assertTrue(report.generic_call.checks_periodic_at_end)
        self.assertEqual(report.generic_call.periodic_helper, "check_periodics")
        self.assertEqual(
            report.generic_call.periodic_definition_source_file,
            "Python/ceval_macros.h",
        )
        self.assertGreater(report.generic_call.periodic_definition_line, 0)
        self.assertTrue(report.generic_call.handles_pending_events)
        self.assertIsNone(report.generic_call.periodic_suppression_condition)
        self.assertTrue(execution[CALL_PURPOSE_BUILTIN_CLASS].has_periodic_check)
        self.assertFalse(execution[CALL_PURPOSE_ISINSTANCE].has_periodic_check)
        self.assertFalse(execution[CALL_PURPOSE_LIST_APPEND].has_periodic_check)
        self.assertTrue(execution[CALL_PURPOSE_LIST_APPEND].observes_heap)
        self.assertEqual(
            [item.target for item in report.verification_failure_regions],
            [CALL_PURPOSE_ISINSTANCE, CALL_PURPOSE_LIST_APPEND],
        )
        self.assertTrue(
            all(
                item.scope == "outside_initial_signal_quiescent_profile"
                for item in report.verification_failure_regions
            )
        )

        generated = generate_call_purpose_construction_rocq(report)
        self.assertIn("Record InstalledInput", generated)
        self.assertIn("source_purpose_refinement", generated)
        self.assertIn("source_isinstance_periodic_failure_region", generated)
        self.assertIn("source_list_append_periodic_failure_region", generated)
        self.assertNotIn("Axiom ", generated)
        self.assertNotIn("Parameter ", generated)

    def test_call_purpose_construction_rejects_lost_observation_evidence(self) -> None:
        report = build_call_purpose_construction_report(self.cpython_root)
        with self.assertRaisesRegex(
            CallPurposeConstructionCodegenError,
            "generic CALL evidence changed",
        ):
            generate_call_purpose_construction_rocq(
                replace(
                    report,
                    generic_call=replace(
                        report.generic_call,
                        checks_periodic_at_end=False,
                    ),
                )
            )

        execution = tuple(
            replace(item, observes_heap=False)
            if item.target == CALL_PURPOSE_LIST_APPEND
            else item
            for item in report.execution
        )
        with self.assertRaisesRegex(
            CallPurposeConstructionCodegenError,
            "observation boundary changed",
        ):
            generate_call_purpose_construction_rocq(
                replace(report, execution=execution)
            )

        changed_region = replace(
            report.verification_failure_regions[0],
            scope="in_profile",
        )
        with self.assertRaisesRegex(
            CallPurposeConstructionCodegenError,
            "verification-failure regions changed",
        ):
            generate_call_purpose_construction_rocq(
                replace(
                    report,
                    verification_failure_regions=(changed_region,)
                    + report.verification_failure_regions[1:],
                )
            )

    def test_call_purpose_backends_are_source_linked(self) -> None:
        installations = build_installation_report(self.cpython_root)
        for opcode, module in (
            (CALL_PURPOSE_BUILTIN_CLASS, "CallBuiltinClassExtracted"),
            (CALL_PURPOSE_ISINSTANCE, "CallIsInstanceExtracted"),
            (CALL_PURPOSE_LIST_APPEND, "CallListAppendExtracted"),
        ):
            with self.subTest(opcode=opcode):
                generated = generate_legacy_rocq(
                    extract_from_session(self.session, opcode), installations
                )
                self.assertIn(f"Module {module}.", generated)
                self.assertIn("CallPurposeConstructionExtracted", generated)
                self.assertIn("source_purpose_refinement", generated)
                self.assertIn("extracted_dispatch_matches_generic", generated)

    def test_call_purpose_backends_reject_guard_and_effect_drift(self) -> None:
        isinstance_rule = extract_from_session(
            self.session, CALL_PURPOSE_ISINSTANCE
        )
        changed_guard = replace(
            isinstance_rule.guards[0], condition="false"
        )
        with self.assertRaisesRegex(CodegenError, "execution guards changed"):
            generate_legacy_rocq(
                replace(
                    isinstance_rule,
                    guards=(changed_guard,) + isinstance_rule.guards[1:],
                )
            )

        list_append = extract_from_session(
            self.session, CALL_PURPOSE_LIST_APPEND
        )
        changed_effect = replace(
            list_append.runtime_effects[0], primitive="ERROR_IF"
        )
        with self.assertRaisesRegex(CodegenError, "runtime effects changed"):
            generate_legacy_rocq(
                replace(list_append, runtime_effects=(changed_effect,))
            )

    def test_control_flow_construction_tracks_hybrid_boundaries(self) -> None:
        report = build_control_flow_construction_report(self.cpython_root)
        self.assertEqual(report.schema_version, 1)
        self.assertEqual(
            [item.target for item in report.execution],
            [JUMP_NO_JIT, JUMP_JIT, RESUME_CHECK, RESUME_CHECK_JIT],
        )
        self.assertEqual(
            [item.target for item in report.installations],
            [JUMP_NO_JIT, JUMP_JIT, RESUME_CHECK, RESUME_CHECK_JIT],
        )
        self.assertTrue(report.jit.calls_try_initialize_tracing)
        self.assertTrue(report.jit.enters_tracing_on_success)
        self.assertIn(
            "tier-2 tracing or executor entry has the same eventual "
            "Python-level outcome as continued tier-1 execution",
            report.remaining_trusted_contracts,
        )
        generated = generate_control_flow_construction_rocq(report)
        self.assertIn("Record InstalledInput", generated)
        self.assertIn("source_control_refinement", generated)
        self.assertNotIn("Axiom ", generated)
        self.assertNotIn("Parameter ", generated)

    def test_control_flow_construction_rejects_lost_jit_evidence(self) -> None:
        report = build_control_flow_construction_report(self.cpython_root)
        changed_jit = replace(report.jit, enters_tracing_on_success=False)
        with self.assertRaisesRegex(
            ControlFlowConstructionCodegenError, "_JIT evidence changed"
        ):
            generate_control_flow_construction_rocq(
                replace(report, jit=changed_jit)
            )

    def test_control_flow_backends_are_source_linked(self) -> None:
        installations = build_installation_report(self.cpython_root)
        expected = {
            JUMP_NO_JIT: "JumpBackwardNoJitExtracted",
            JUMP_JIT: "JumpBackwardJitExtracted",
            RESUME_CHECK: "ResumeCheckExtracted",
            RESUME_CHECK_JIT: "ResumeCheckJitExtracted",
        }
        for opcode, module in expected.items():
            with self.subTest(opcode=opcode):
                generated = generate_legacy_rocq(
                    extract_from_session(self.session, opcode), installations
                )
                self.assertIn(f"Module {module}.", generated)
                self.assertIn("ControlFlowConstructionExtracted", generated)
                self.assertIn("source_control_refinement", generated)
                self.assertIn(
                    "extracted_dispatch_matches_generic", generated
                )

    def test_control_flow_backend_rejects_guard_and_effect_drift(self) -> None:
        resume = extract_from_session(self.session, RESUME_CHECK)
        changed_guard = replace(resume.guards[0], condition="false")
        with self.assertRaisesRegex(CodegenError, "execution guards changed"):
            generate_legacy_rocq(
                replace(
                    resume,
                    guards=(changed_guard,) + resume.guards[1:],
                )
            )

        jump = extract_from_session(self.session, JUMP_NO_JIT)
        changed_effect = replace(
            jump.runtime_effects[0], primitive="ERROR_NO_POP"
        )
        with self.assertRaisesRegex(CodegenError, "runtime effects changed"):
            generate_legacy_rocq(
                replace(jump, runtime_effects=(changed_effect,))
            )

    def test_all_specialization_installation_targets_are_resolved(self) -> None:
        report = build_installation_report(self.cpython_root)
        self.assertEqual(report.schema_version, 2)
        self.assertEqual(report.total_specializations, 91)
        self.assertEqual(report.total_install_sites, 78)
        self.assertEqual(report.direct_sites, 71)
        self.assertEqual(report.dataflow_resolved_sites, 7)
        self.assertEqual(report.unresolved_sites, 0)
        self.assertEqual(report.covered_specializations, 91)
        self.assertEqual(report.not_statically_installed, ())

        add_int = next(
            site
            for site in report.sites
            if site.target_candidates == ("BINARY_OP_ADD_INT",)
        )
        self.assertEqual(add_int.function, "_Py_Specialize_BinaryOp")
        self.assertEqual(add_int.switch_cases, ("NB_ADD", "NB_INPLACE_ADD"))
        self.assertTrue(
            any(
                "_PyLong_CheckExactAndCompact" in condition
                for condition in add_int.lexical_conditions
            )
        )

        jump = next(
            site
            for site in report.sites
            if "JUMP_BACKWARD_JIT" in site.target_candidates
        )
        self.assertEqual(jump.source_file, "Python/bytecodes.c")
        self.assertEqual(jump.installation_kind, "bytecode_atomic_store")
        self.assertEqual(jump.resolution, "dataflow")

        compare = next(
            site
            for site in report.sites
            if site.function == "_Py_Specialize_CompareOp"
        )
        string_origin = next(
            provenance
            for provenance in compare.target_provenance
            if provenance.target == "COMPARE_OP_STR"
        )
        self.assertEqual(string_origin.origin_line, 2569)
        self.assertEqual(
            [
                (fact.condition, fact.branch_taken)
                for fact in string_origin.branch_facts
            ],
            [
                ("PyUnicode_CheckExact ( lhs )", True),
                ("cmp != Py_EQ && cmp != Py_NE", False),
            ],
        )

    def test_rocq_backend_registry_matches_end_to_end_cases(self) -> None:
        self.assertEqual(
            registered_legacy_backends(),
            (
                "BINARY_OP_ADD_FLOAT",
                "BINARY_OP_ADD_INT",
                "BINARY_OP_ADD_UNICODE",
                "BINARY_OP_EXTEND",
                "BINARY_OP_INPLACE_ADD_UNICODE",
                "BINARY_OP_MULTIPLY_FLOAT",
                "BINARY_OP_MULTIPLY_INT",
                "BINARY_OP_SUBSCR_DICT",
                "BINARY_OP_SUBSCR_GETITEM",
                "BINARY_OP_SUBSCR_LIST_INT",
                "BINARY_OP_SUBSCR_LIST_SLICE",
                "BINARY_OP_SUBSCR_STR_INT",
                "BINARY_OP_SUBSCR_TUPLE_INT",
                "BINARY_OP_SUBSCR_USTR_INT",
                "BINARY_OP_SUBTRACT_FLOAT",
                "BINARY_OP_SUBTRACT_INT",
                "CALL_ALLOC_AND_ENTER_INIT",
                "CALL_BOUND_METHOD_EXACT_ARGS",
                "CALL_BOUND_METHOD_GENERAL",
                "CALL_BUILTIN_CLASS",
                "CALL_BUILTIN_FAST",
                "CALL_BUILTIN_FAST_WITH_KEYWORDS",
                "CALL_BUILTIN_O",
                "CALL_EX_NON_PY_GENERAL",
                "CALL_ISINSTANCE",
                "CALL_KW_NON_PY",
                "CALL_KW_PY",
                "CALL_LEN",
                "CALL_LIST_APPEND",
                "CALL_METHOD_DESCRIPTOR_FAST",
                "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
                "CALL_METHOD_DESCRIPTOR_NOARGS",
                "CALL_METHOD_DESCRIPTOR_O",
                "CALL_NON_PY_GENERAL",
                "CALL_PY_EXACT_ARGS",
                "CALL_PY_GENERAL",
                "CALL_STR_1",
                "CALL_TUPLE_1",
                "CALL_TYPE_1",
                "COMPARE_OP_FLOAT",
                "COMPARE_OP_INT",
                "COMPARE_OP_STR",
                "CONTAINS_OP_DICT",
                "CONTAINS_OP_SET",
                "FOR_ITER_GEN",
                "FOR_ITER_LIST",
                "FOR_ITER_RANGE",
                "FOR_ITER_TUPLE",
                "FOR_ITER_VIRTUAL",
                "GET_ITER_SELF",
                "GET_ITER_VIRTUAL",
                "JUMP_BACKWARD_JIT",
                "JUMP_BACKWARD_NO_JIT",
                "LOAD_ATTR_CLASS",
                "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK",
                "LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN",
                "LOAD_ATTR_INSTANCE_VALUE",
                "LOAD_ATTR_METHOD_LAZY_DICT",
                "LOAD_ATTR_METHOD_NO_DICT",
                "LOAD_ATTR_METHOD_WITH_VALUES",
                "LOAD_ATTR_MODULE",
                "LOAD_ATTR_NONDESCRIPTOR_NO_DICT",
                "LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES",
                "LOAD_ATTR_PROPERTY",
                "LOAD_ATTR_SLOT",
                "LOAD_ATTR_WITH_HINT",
                "LOAD_GLOBAL_BUILTIN",
                "LOAD_GLOBAL_MODULE",
                "LOAD_SUPER_ATTR_ATTR",
                "LOAD_SUPER_ATTR_METHOD",
                "RESUME_CHECK",
                "RESUME_CHECK_JIT",
                "SEND_ASYNC_GEN",
                "SEND_GEN",
                "SEND_VIRTUAL",
                "STORE_ATTR_INSTANCE_VALUE",
                "STORE_ATTR_SLOT",
                "STORE_ATTR_WITH_HINT",
                "STORE_SUBSCR_DICT",
                "STORE_SUBSCR_LIST_INT",
                "TO_BOOL_ALWAYS_TRUE",
                "TO_BOOL_BOOL",
                "TO_BOOL_INT",
                "TO_BOOL_LIST",
                "TO_BOOL_NONE",
                "TO_BOOL_STR",
                "UNPACK_SEQUENCE_LIST",
                "UNPACK_SEQUENCE_TUPLE",
                "UNPACK_SEQUENCE_TWO_TUPLE",
            ),
        )

    def test_proof_obligations_cover_every_specialization(self) -> None:
        report = build_obligation_report(self.cpython_root)
        self.assertEqual(report.total_specializations, 91)
        self.assertEqual(report.total_obligations, 91 * 4)
        self.assertEqual(report.registered_semantic_backends, 89)
        self.assertEqual(report.refuted_semantic_backends, 2)
        self.assertEqual(report.open_semantic_backends, 0)
        bound_method = next(
            rule
            for rule in report.rules
            if rule.name == CALL_KW_BOUND_METHOD_TARGET
        )
        self.assertEqual(bound_method.semantic_backend, "refuted")
        self.assertEqual(bound_method.verification_status, "refuted")
        add_int = next(rule for rule in report.rules if rule.name == "BINARY_OP_ADD_INT")
        self.assertEqual(
            [obligation.kind for obligation in add_int.obligations],
            [
                "guard_sufficiency",
                "guarded_refinement",
                "deopt_preservation",
                "conditional_dispatch_refinement",
            ],
        )

    def test_pattern_report_finds_reusable_semantic_families(self) -> None:
        report = build_pattern_report(self.cpython_root)
        self.assertEqual(report.total_specializations, 91)
        self.assertEqual(report.total_patterns, 86)
        self.assertEqual(report.reusable_patterns, 3)
        self.assertEqual(report.specializations_in_reusable_patterns, 8)

        member_sets = {
            tuple(member.name for member in pattern.members): pattern
            for pattern in report.patterns
        }
        int_pattern = member_sets[
            (
                "BINARY_OP_ADD_INT",
                "BINARY_OP_MULTIPLY_INT",
                "BINARY_OP_SUBTRACT_INT",
            )
        ]
        self.assertEqual(
            int_pattern.signature.helper_family,
            "_PyCompactLong_<binary-op>",
        )
        self.assertEqual(int_pattern.registered_members, 3)
        self.assertEqual(int_pattern.open_members, 0)

        float_pattern = member_sets[
            (
                "BINARY_OP_ADD_FLOAT",
                "BINARY_OP_MULTIPLY_FLOAT",
                "BINARY_OP_SUBTRACT_FLOAT",
            )
        ]
        self.assertEqual(float_pattern.signature.semantic_boundary, "direct-uop")
        self.assertEqual(float_pattern.registered_members, 3)
        self.assertEqual(float_pattern.open_members, 0)


if __name__ == "__main__":
    unittest.main()
