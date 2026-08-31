from __future__ import annotations

import json
import os
import re
import tempfile
import unittest
from dataclasses import fields, replace
from pathlib import Path
from unittest.mock import patch

from tools.cpython_specialize.cache_construction import (
    build_cache_construction_report,
)
from tools.cpython_specialize.call_construction import (
    build_call_construction_report,
)
from tools.cpython_specialize.call_builtin_component_construction import (
    build_builtin_fast_call_construction_report,
)
from tools.cpython_specialize.call_kw_capability_construction import (
    build_bound_method_call_kw_construction_report,
    build_non_python_call_kw_construction_report,
    build_python_frame_call_kw_construction_report,
)
from tools.cpython_specialize.call_ex_construction import (
    build_call_ex_construction_report,
)
from tools.cpython_specialize.call_purpose_construction import (
    build_call_purpose_construction_report,
)
from tools.cpython_specialize.call_alloc_init_construction import (
    build_call_alloc_init_construction_report,
)
from tools.cpython_specialize.control_flow_construction import (
    build_control_flow_construction_report,
)
from tools.cpython_specialize.extractor import (
    ExtractionError,
    analyze_cpython,
    extract_from_session,
)
from tools.cpython_specialize.ir import UopPart
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.load_global_construction import (
    build_load_global_construction_report,
)
from tools.cpython_specialize.load_method_construction import (
    build_load_method_construction_report,
)
from tools.cpython_specialize.load_class_construction import (
    build_load_class_construction_report,
)
from tools.cpython_specialize.store_attr_construction import (
    build_store_attr_construction_report,
)
from tools.cpython_specialize.store_subscr_construction import (
    build_store_subscr_construction_report,
)
from tools.cpython_specialize.contains_op_construction import (
    build_contains_op_construction_report,
)
from tools.cpython_specialize.unicode_add_construction import (
    build_unicode_add_construction_report,
)
from tools.cpython_specialize.binary_extend_construction import (
    build_binary_extend_construction_report,
    descriptor_table_sha256,
)
from tools.cpython_specialize.to_bool_construction import (
    build_to_bool_always_true_construction_report,
)
from tools.cpython_specialize.load_super_attr_construction import (
    build_load_super_attr_construction_report,
)
from tools.cpython_specialize.send_construction import (
    build_send_construction_report,
)
from tools.cpython_specialize.get_iter_construction import (
    build_get_iter_construction_report,
)
from tools.cpython_specialize.for_iter_construction import (
    build_for_iter_construction_report,
)
from tools.cpython_specialize.subscript_getitem_construction import (
    build_subscript_getitem_construction_report,
)
from tools.cpython_specialize.unpack_installation import (
    build_unpack_installation_report,
)
from tools.cpython_specialize.version_invalidation import (
    build_version_invalidation_report,
)
from tools.cpython_specialize.versioned_property import (
    build_versioned_property_report,
)
from tools.cpython_specialize.legacy_rocq_codegen import CodegenError, generate_legacy_rocq
from tools.cpython_specialize.templates import (
    GenericOperationEvidence,
    MatchStatus,
    ProofStatus,
    TrustStatus,
    build_proof_plan,
    comparison_evidence,
    generic_operation_evidence,
    getitem_construction_evidence,
    load_attr_construction_evidence,
    load_attr_callable_construction_evidence,
    load_attr_method_construction_evidence,
    load_attr_class_construction_evidence,
    store_attr_construction_evidence,
    call_frame_construction_evidence,
    call_non_python_construction_evidence,
    call_builtin_construction_evidence,
    call_method_descriptor_construction_evidence,
    call_fixed_purpose_construction_evidence,
    call_purpose_construction_evidence,
    call_alloc_init_construction_evidence,
    call_extended_construction_evidence,
    control_transfer_construction_evidence,
    load_global_construction_evidence,
    send_construction_evidence,
    get_iter_construction_evidence,
    for_iter_construction_evidence,
    store_subscr_construction_evidence,
    contains_op_construction_evidence,
    unicode_add_construction_evidence,
    binary_extend_construction_evidence,
    always_true_construction_evidence,
    load_super_attr_construction_evidence,
    instantiate_rocq,
    match_rule,
    normalize_rule,
    subscript_evidence,
    truthiness_evidence,
    unpack_sequence_evidence,
)
from tools.cpython_specialize.templates.evidence import (
    ComparisonEvidence,
    SubscriptEvidence,
    TruthinessEvidence,
    UnpackSequenceEvidence,
)
from tools.cpython_specialize.templates.schema import ProofClaimKind, ExtractionAdapterSpec
from tools.cpython_specialize.templates.artifacts import artifact_for_plan
from tools.cpython_specialize.templates.cli import main as template_cli_main
from tools.cpython_specialize.templates.capabilities import (
    CALL_ALLOC_INIT_CAPABILITY,
    CALL_BUILTIN_FAST_CAPABILITY,
    CALL_FIXED_PURPOSE_ONE_ARG_CAPABILITY,
    CALL_METHOD_DESCRIPTOR_CAPABILITY,
    CALL_NON_PYTHON_GENERAL_CAPABILITY,
    CALL_ONE_ARG_BUILTIN_CLASS_CAPABILITY,
    CALL_PYTHON_FRAME_CAPABILITY,
    CALL_PURPOSE_CAPABILITY,
    CALL_KW_BOUND_METHOD_CAPABILITY,
    CALL_KW_NON_PYTHON_CAPABILITY,
    CALL_KW_PYTHON_FRAME_CAPABILITY,
    LOAD_ATTR_CALLABLE_CAPABILITY,
    LOAD_ATTR_CALLABLE_GETATTRIBUTE_CAPABILITY,
    LOAD_ATTR_CALLABLE_PROPERTY_CAPABILITY,
    LOAD_ATTR_CLASS_CAPABILITY,
    LOAD_ATTR_CLASS_IMMUTABLE_CAPABILITY,
    LOAD_ATTR_CLASS_METACLASS_CAPABILITY,
    LOAD_ATTR_DIRECT_CAPABILITY,
    LOAD_ATTR_DIRECT_INSTANCE_VALUE_CAPABILITY,
    LOAD_ATTR_DIRECT_MODULE_CAPABILITY,
    LOAD_ATTR_DIRECT_SLOT_CAPABILITY,
    LOAD_ATTR_DIRECT_WITH_HINT_CAPABILITY,
    LOAD_ATTR_METHOD_CAPABILITY,
    call_capability,
    call_kw_capability,
    call_kw_provider_id,
    call_provider_id,
    load_attr_capability,
    load_attr_evidence_capability,
    load_attr_provider_id,
)
from tools.cpython_specialize.templates.validation import REPORT_SCHEMA_VERSION
from tools.cpython_specialize.templates.registry import registered_extraction_adapters
from tools.cpython_specialize.templates.discovery import (
    discovered_selection,
    inventory_for,
)


PURE_BINARY_NAMES = tuple(
    f"BINARY_OP_{operation}_{domain}"
    for domain in ("INT", "FLOAT")
    for operation in ("ADD", "MULTIPLY", "SUBTRACT")
)

UNPACK_NAMES = (
    "UNPACK_SEQUENCE_TUPLE",
    "UNPACK_SEQUENCE_LIST",
    "UNPACK_SEQUENCE_TWO_TUPLE",
)

TRUTHINESS_NAMES = (
    "TO_BOOL_BOOL",
    "TO_BOOL_INT",
    "TO_BOOL_LIST",
    "TO_BOOL_NONE",
    "TO_BOOL_STR",
)

COMPARE_NAMES = (
    "COMPARE_OP_INT",
    "COMPARE_OP_FLOAT",
    "COMPARE_OP_STR",
)

DIRECT_SUBSCRIPT_NAMES = (
    "BINARY_OP_SUBSCR_LIST_INT",
    "BINARY_OP_SUBSCR_TUPLE_INT",
    "BINARY_OP_SUBSCR_STR_INT",
    "BINARY_OP_SUBSCR_USTR_INT",
    "BINARY_OP_SUBSCR_DICT",
    "BINARY_OP_SUBSCR_LIST_SLICE",
)

LOAD_ATTR_METHOD_NAMES = (
    "LOAD_ATTR_METHOD_WITH_VALUES",
    "LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES",
    "LOAD_ATTR_METHOD_NO_DICT",
    "LOAD_ATTR_NONDESCRIPTOR_NO_DICT",
    "LOAD_ATTR_METHOD_LAZY_DICT",
)

LOAD_ATTR_CLASS_NAMES = (
    "LOAD_ATTR_CLASS",
    "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK",
)

STORE_ATTR_NAMES = (
    "STORE_ATTR_SLOT",
    "STORE_ATTR_INSTANCE_VALUE",
    "STORE_ATTR_WITH_HINT",
)

CALL_FRAME_NAMES = (
    "CALL_PY_EXACT_ARGS",
    "CALL_BOUND_METHOD_EXACT_ARGS",
    "CALL_PY_GENERAL",
    "CALL_BOUND_METHOD_GENERAL",
)

CALL_EXTENDED_NAMES = (
    "CALL_KW_PY",
    "CALL_KW_BOUND_METHOD",
    "CALL_KW_NON_PY",
    "CALL_EX_PY",
    "CALL_EX_NON_PY_GENERAL",
)

CALL_NON_PYTHON_NAMES = ("CALL_NON_PY_GENERAL",)

CALL_BUILTIN_NAMES = (
    "CALL_BUILTIN_FAST",
    "CALL_BUILTIN_FAST_WITH_KEYWORDS",
    "CALL_BUILTIN_O",
)

CALL_METHOD_DESCRIPTOR_NAMES = (
    "CALL_METHOD_DESCRIPTOR_FAST",
    "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
    "CALL_METHOD_DESCRIPTOR_NOARGS",
    "CALL_METHOD_DESCRIPTOR_O",
)

CALL_FIXED_PURPOSE_NAMES = (
    "CALL_TYPE_1",
    "CALL_STR_1",
    "CALL_TUPLE_1",
    "CALL_LEN",
)

CALL_PURPOSE_NAMES = (
    "CALL_BUILTIN_CLASS",
    "CALL_ISINSTANCE",
    "CALL_LIST_APPEND",
)

CONTROL_TRANSFER_NAMES = (
    "JUMP_BACKWARD_NO_JIT",
    "JUMP_BACKWARD_JIT",
    "RESUME_CHECK",
    "RESUME_CHECK_JIT",
)

SEND_NAMES = ("SEND_GEN", "SEND_VIRTUAL", "SEND_ASYNC_GEN")

GET_ITER_NAMES = ("GET_ITER_SELF", "GET_ITER_VIRTUAL")

FOR_ITER_NAMES = (
    "FOR_ITER_LIST",
    "FOR_ITER_TUPLE",
    "FOR_ITER_RANGE",
    "FOR_ITER_GEN",
    "FOR_ITER_VIRTUAL",
)

STORE_SUBSCR_NAMES = (
    "STORE_SUBSCR_LIST_INT",
    "STORE_SUBSCR_DICT",
)

CONTAINS_OP_NAMES = (
    "CONTAINS_OP_DICT",
    "CONTAINS_OP_SET",
)

UNICODE_ADD_NAMES = (
    "BINARY_OP_ADD_UNICODE",
    "BINARY_OP_INPLACE_ADD_UNICODE",
)


class PureBinaryTemplateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        default = Path(__file__).resolve().parents[4] / "cpython-3.15.0b4"
        cls.cpython_root = Path(os.environ.get("CPYTHON_ROOT", default))
        if not cls.cpython_root.is_dir():
            raise unittest.SkipTest(f"CPython checkout not found: {cls.cpython_root}")
        cls.session = analyze_cpython(cls.cpython_root)
        cls.installations = build_installation_report(cls.cpython_root)
        cls.rules = {
            name: extract_from_session(cls.session, name)
            for name in PURE_BINARY_NAMES
        }
        cls.generic_evidence = {
            name: generic_operation_evidence(rule, cls.installations)
            for name, rule in cls.rules.items()
        }
        cls.unpack_installations = build_unpack_installation_report(
            cls.cpython_root
        )
        cls.unpack_rules = {
            name: extract_from_session(cls.session, name)
            for name in UNPACK_NAMES
        }
        cls.unpack_evidence = {
            name: unpack_sequence_evidence(rule, cls.unpack_installations)
            for name, rule in cls.unpack_rules.items()
        }
        cls.truthiness_rules = {
            name: extract_from_session(cls.session, name)
            for name in TRUTHINESS_NAMES
        }
        cls.truthiness_evidence = {
            name: truthiness_evidence(rule, cls.installations)
            for name, rule in cls.truthiness_rules.items()
        }
        cls.comparison_rules = {
            name: extract_from_session(cls.session, name)
            for name in COMPARE_NAMES
        }
        cls.comparison_evidence = {
            name: comparison_evidence(rule, cls.installations)
            for name, rule in cls.comparison_rules.items()
        }
        cls.subscript_rules = {
            name: extract_from_session(cls.session, name)
            for name in DIRECT_SUBSCRIPT_NAMES
        }
        cls.subscript_generic_evidence = {
            name: generic_operation_evidence(rule, cls.installations)
            for name, rule in cls.subscript_rules.items()
        }
        cls.subscript_evidence = {
            name: subscript_evidence(rule, cls.installations)
            for name, rule in cls.subscript_rules.items()
        }
        cls.getitem_rule = extract_from_session(
            cls.session, "BINARY_OP_SUBSCR_GETITEM"
        )
        cls.getitem_generic_evidence = generic_operation_evidence(
            cls.getitem_rule, cls.installations
        )
        cls.getitem_construction = (
            build_subscript_getitem_construction_report(
                cls.cpython_root, cls.getitem_rule.name
            )
        )
        cls.getitem_evidence = getitem_construction_evidence(
            cls.getitem_rule, cls.getitem_construction
        )
        cls.load_global_construction = build_load_global_construction_report(
            cls.cpython_root
        )
        cls.load_global_rules = {
            name: extract_from_session(cls.session, name)
            for name in ("LOAD_GLOBAL_MODULE", "LOAD_GLOBAL_BUILTIN")
        }
        cls.load_global_evidence = {
            name: load_global_construction_evidence(
                rule, cls.load_global_construction
            )
            for name, rule in cls.load_global_rules.items()
        }
        cls.load_attr_construction = build_versioned_property_report(
            cls.cpython_root
        )
        cls.load_attr_invalidation = build_version_invalidation_report(
            cls.cpython_root
        )
        cls.load_attr_rules = {
            name: extract_from_session(cls.session, name)
            for name in (
                "LOAD_ATTR_INSTANCE_VALUE",
                "LOAD_ATTR_SLOT",
                "LOAD_ATTR_WITH_HINT",
                "LOAD_ATTR_MODULE",
            )
        }
        cls.load_attr_evidence = {
            name: load_attr_construction_evidence(
                rule,
                cls.load_attr_construction,
                cls.load_attr_invalidation,
            )
            for name, rule in cls.load_attr_rules.items()
        }
        cls.load_attr_callable_construction = build_cache_construction_report(
            cls.cpython_root
        )
        cls.load_attr_callable_rules = {
            name: extract_from_session(cls.session, name)
            for name in (
                "LOAD_ATTR_PROPERTY",
                "LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN",
            )
        }
        cls.load_attr_callable_evidence = {
            name: load_attr_callable_construction_evidence(
                rule,
                cls.load_attr_callable_construction,
                cls.load_attr_invalidation,
            )
            for name, rule in cls.load_attr_callable_rules.items()
        }
        cls.load_attr_method_construction = (
            build_load_method_construction_report(cls.cpython_root)
        )
        cls.load_attr_method_rules = {
            name: extract_from_session(cls.session, name)
            for name in LOAD_ATTR_METHOD_NAMES
        }
        cls.load_attr_method_evidence = {
            name: load_attr_method_construction_evidence(
                rule,
                cls.load_attr_method_construction,
                cls.load_attr_invalidation,
            )
            for name, rule in cls.load_attr_method_rules.items()
        }
        cls.load_attr_class_construction = build_load_class_construction_report(
            cls.cpython_root
        )
        cls.load_attr_class_rules = {
            name: extract_from_session(cls.session, name)
            for name in LOAD_ATTR_CLASS_NAMES
        }
        cls.load_attr_class_evidence = {
            name: load_attr_class_construction_evidence(
                rule,
                cls.load_attr_class_construction,
                cls.load_attr_invalidation,
            )
            for name, rule in cls.load_attr_class_rules.items()
        }
        cls.store_attr_construction = build_store_attr_construction_report(
            cls.cpython_root
        )
        cls.store_attr_rules = {
            name: extract_from_session(cls.session, name)
            for name in STORE_ATTR_NAMES
        }
        cls.store_attr_evidence = {
            name: store_attr_construction_evidence(
                rule,
                cls.store_attr_construction,
                cls.load_attr_invalidation,
            )
            for name, rule in cls.store_attr_rules.items()
        }
        cls.call_construction = build_call_construction_report(
            cls.cpython_root
        )
        cls.call_frame_rules = {
            name: extract_from_session(cls.session, name)
            for name in CALL_FRAME_NAMES
        }
        cls.call_frame_evidence = {
            name: call_frame_construction_evidence(
                rule,
                cls.call_construction,
            )
            for name, rule in cls.call_frame_rules.items()
        }
        cls.call_non_python_rules = {
            name: extract_from_session(cls.session, name)
            for name in CALL_NON_PYTHON_NAMES
        }
        cls.call_non_python_evidence = {
            name: call_non_python_construction_evidence(
                rule,
                cls.call_construction,
            )
            for name, rule in cls.call_non_python_rules.items()
        }
        cls.call_builtin_rules = {
            name: extract_from_session(cls.session, name)
            for name in CALL_BUILTIN_NAMES
        }
        cls.call_builtin_construction = (
            build_builtin_fast_call_construction_report(cls.cpython_root)
        )
        cls.call_builtin_evidence = {
            name: call_builtin_construction_evidence(
                rule,
                cls.call_builtin_construction,
            )
            for name, rule in cls.call_builtin_rules.items()
        }
        cls.call_method_descriptor_rules = {
            name: extract_from_session(cls.session, name)
            for name in CALL_METHOD_DESCRIPTOR_NAMES
        }
        cls.call_method_descriptor_evidence = {
            name: call_method_descriptor_construction_evidence(
                rule,
                cls.call_construction,
            )
            for name, rule in cls.call_method_descriptor_rules.items()
        }
        cls.call_fixed_purpose_rules = {
            name: extract_from_session(cls.session, name)
            for name in CALL_FIXED_PURPOSE_NAMES
        }
        cls.call_fixed_purpose_evidence = {
            name: call_fixed_purpose_construction_evidence(
                rule,
                cls.call_construction,
            )
            for name, rule in cls.call_fixed_purpose_rules.items()
        }
        cls.call_purpose_construction = (
            build_call_purpose_construction_report(cls.cpython_root)
        )
        cls.call_purpose_rules = {
            name: extract_from_session(cls.session, name)
            for name in CALL_PURPOSE_NAMES
        }
        cls.call_purpose_evidence = {
            name: call_purpose_construction_evidence(
                rule, cls.call_purpose_construction
            )
            for name, rule in cls.call_purpose_rules.items()
        }
        cls.call_alloc_init_construction = (
            build_call_alloc_init_construction_report(
                cls.cpython_root
            )
        )
        cls.call_alloc_init_rule = extract_from_session(
            cls.session, "CALL_ALLOC_AND_ENTER_INIT"
        )
        cls.call_alloc_init_evidence = call_alloc_init_construction_evidence(
            cls.call_alloc_init_rule, cls.call_alloc_init_construction
        )
        cls.call_kw_constructions = {
            CALL_KW_PYTHON_FRAME_CAPABILITY: (
                build_python_frame_call_kw_construction_report(
                    cls.cpython_root
                )
            ),
            CALL_KW_BOUND_METHOD_CAPABILITY: (
                build_bound_method_call_kw_construction_report(
                    cls.cpython_root
                )
            ),
            CALL_KW_NON_PYTHON_CAPABILITY: (
                build_non_python_call_kw_construction_report(
                    cls.cpython_root
                )
            ),
        }
        cls.call_ex_construction = build_call_ex_construction_report(
            cls.cpython_root
        )
        cls.call_extended_rules = {
            name: extract_from_session(cls.session, name)
            for name in CALL_EXTENDED_NAMES
        }
        cls.call_extended_evidence = {}
        for name, rule in cls.call_extended_rules.items():
            capability = call_kw_capability(rule)
            cls.call_extended_evidence[name] = (
                call_extended_construction_evidence(
                    rule,
                    call_kw_report=(
                        None
                        if capability is None
                        else cls.call_kw_constructions[capability]
                    ),
                    call_ex_report=cls.call_ex_construction,
                )
            )
        cls.control_transfer_construction = (
            build_control_flow_construction_report(cls.cpython_root)
        )
        cls.control_transfer_rules = {
            name: extract_from_session(cls.session, name)
            for name in CONTROL_TRANSFER_NAMES
        }
        cls.control_transfer_evidence = {
            name: control_transfer_construction_evidence(
                rule, cls.control_transfer_construction
            )
            for name, rule in cls.control_transfer_rules.items()
        }
        cls.send_construction = build_send_construction_report(
            cls.cpython_root
        )
        cls.send_rules = {
            name: extract_from_session(cls.session, name)
            for name in SEND_NAMES
        }
        cls.send_evidence = {
            name: send_construction_evidence(rule, cls.send_construction)
            for name, rule in cls.send_rules.items()
        }
        cls.get_iter_construction = build_get_iter_construction_report(
            cls.cpython_root
        )
        cls.get_iter_rules = {
            name: extract_from_session(cls.session, name)
            for name in GET_ITER_NAMES
        }
        cls.get_iter_evidence = {
            name: get_iter_construction_evidence(
                rule, cls.get_iter_construction
            )
            for name, rule in cls.get_iter_rules.items()
        }
        cls.for_iter_construction = build_for_iter_construction_report(
            cls.cpython_root
        )
        cls.for_iter_rules = {
            name: extract_from_session(cls.session, name)
            for name in FOR_ITER_NAMES
        }
        cls.for_iter_evidence = {
            name: for_iter_construction_evidence(
                rule, cls.for_iter_construction
            )
            for name, rule in cls.for_iter_rules.items()
        }
        cls.store_subscr_construction = (
            build_store_subscr_construction_report(cls.cpython_root)
        )
        cls.store_subscr_rules = {
            name: extract_from_session(cls.session, name)
            for name in STORE_SUBSCR_NAMES
        }
        cls.store_subscr_evidence = {
            name: store_subscr_construction_evidence(
                rule, cls.store_subscr_construction
            )
            for name, rule in cls.store_subscr_rules.items()
        }
        cls.contains_op_construction = build_contains_op_construction_report(
            cls.cpython_root
        )
        cls.contains_op_rules = {
            name: extract_from_session(cls.session, name)
            for name in CONTAINS_OP_NAMES
        }
        cls.contains_op_evidence = {
            name: contains_op_construction_evidence(
                rule, cls.contains_op_construction
            )
            for name, rule in cls.contains_op_rules.items()
        }
        cls.unicode_add_construction = build_unicode_add_construction_report(
            cls.cpython_root
        )
        cls.unicode_add_rules = {
            name: extract_from_session(cls.session, name)
            for name in UNICODE_ADD_NAMES
        }
        cls.unicode_add_evidence = {
            name: unicode_add_construction_evidence(
                rule, cls.unicode_add_construction
            )
            for name, rule in cls.unicode_add_rules.items()
        }
        cls.binary_extend_construction = (
            build_binary_extend_construction_report(cls.cpython_root)
        )
        cls.binary_extend_rule = extract_from_session(
            cls.session, "BINARY_OP_EXTEND"
        )
        cls.binary_extend_evidence = binary_extend_construction_evidence(
            cls.binary_extend_rule, cls.binary_extend_construction
        )
        cls.always_true_construction = (
            build_to_bool_always_true_construction_report(cls.cpython_root)
        )
        cls.always_true_rule = extract_from_session(
            cls.session, "TO_BOOL_ALWAYS_TRUE"
        )
        cls.always_true_evidence = always_true_construction_evidence(
            cls.always_true_rule, cls.always_true_construction
        )
        cls.load_super_attr_construction = (
            build_load_super_attr_construction_report(cls.cpython_root)
        )
        cls.load_super_attr_rules = {
            name: extract_from_session(cls.session, name)
            for name in ("LOAD_SUPER_ATTR_ATTR", "LOAD_SUPER_ATTR_METHOD")
        }
        cls.load_super_attr_evidence = {
            name: load_super_attr_construction_evidence(
                rule, cls.load_super_attr_construction
            )
            for name, rule in cls.load_super_attr_rules.items()
        }

    def assert_shadow_parity(self, structural: str, legacy: str) -> None:
        """Compare the extraction core while checking goal composition."""
        goal_import = "From CRIS.cpython_common Require Import Specialization.\n"
        core = structural.replace(goal_import, "", 1)
        marker = core.rfind(
            "\n(** Capability-parameterized intermediate proof bridges."
        )
        has_capability_bridge = marker >= 0
        if marker < 0:
            marker = core.rfind("\n(** Goal-directed proof binding.")
        if marker >= 0:
            certificate = core[marker:]
            if has_capability_bridge:
                self.assertIn(
                    "\nDefinition extracted_capability_bridge_composition :=",
                    certificate,
                )
            self.assertIn(
                "\nDefinition extracted_goal_directed_composition :=",
                certificate,
            )
            core = core[:marker]
        # The production path now makes the EffectIR-selected lower roles
        # visible to Rocq.  Shadow parity intentionally compares the remaining
        # family/extraction model with the pre-migration renderer, so erase only
        # that generic typed-bridge wrapper before comparing the cores.
        def erase_typed_bridge(source: str) -> str:
            source = re.sub(
                r"\(\*\* Kernel-visible lower obligations selected from "
                r"EffectIR\. \*\)\n.*?(?=Module )",
                "",
                source,
                count=1,
                flags=re.DOTALL,
            )
            source = source.replace(
                "apply (CPythonEffectBridges.assemble_selected_stage_obligations\n"
                "      proof_binding_required_guard_obligations\n"
                "      proof_binding_required_fast_obligations\n"
                "      proof_binding_required_deopt_obligations).",
                "apply CPythonEffectBridges.assemble_stage_obligations.",
            )
            role = (
                r"(?:proof_binding_required_(?:guard|fast|deopt)_obligations|"
                r"__CAPABILITY_BRIDGE_(?:GUARD|FAST|DEOPT)_OBLIGATIONS__)"
            )
            return re.sub(
                r"(Definition extracted_proof_obligations\s*:.*?:=\s*)"
                r"CPythonEffectBridges\.expose_selected_stage_obligations\s+"
                + role + r"\s+" + role + r"\s+" + role
                + r"\s+\((.*?)\)\.",
                r"\1\2.",
                source,
                count=1,
                flags=re.DOTALL,
            )

        self.assertEqual(
            erase_typed_bridge(core), erase_typed_bridge(legacy)
        )

    def assert_semantic_contract_bundle(self, plan) -> None:
        """Assert the stable contract semantics, not a leaf-era bundle size."""

        self.assertTrue(plan.contracts)
        self.assertEqual(
            len({contract.contract_id for contract in plan.contracts}),
            len(plan.contracts),
        )
        self.assertTrue(
            all(
                contract.source_contract
                and contract.semantic_boundary
                and contract.provenance
                for contract in plan.contracts
            )
        )
        self.assertTrue(
            any(contract.postconditions for contract in plan.contracts)
        )

    def assert_source_frontier_contracts(self, plan, evidence) -> None:
        """Check that every extracted human frontier reaches the proof plan."""

        self.assert_semantic_contract_bundle(plan)
        source = evidence.guard_directed_source
        expected_frontier = (
            source.frontier_contracts
            if source is not None
            else evidence.remaining_contracts
        )
        frontier_values = {
            predicate.value
            for contract in plan.contracts
            for predicate in contract.postconditions
            if predicate.subject == "frontier"
            and predicate.relation == "reviewed-observation-boundary"
        }
        self.assertEqual(frontier_values, set(expected_frontier))

    def test_six_rules_match_without_opcode_registry(self) -> None:
        expected = {
            "INT": "pure.exact-compact-int-binary.v1",
            "FLOAT": "pure.exact-float-binary.v1",
        }
        for name, rule in self.rules.items():
            with self.subTest(name=name):
                evidence = self.generic_evidence[name]
                result = match_rule(rule, evidence)
                self.assertEqual(result.status, MatchStatus.UNIQUE)
                self.assertEqual(result.selected_template, expected[name.rsplit("_", 1)[1]])
                plan = build_proof_plan(rule, generic_evidence=evidence)
                self.assertEqual(plan.proof_status, ProofStatus.OPEN)
                self.assertEqual(plan.trust_status, TrustStatus.CONTRACTS_USED)

    def test_source_discovery_accounts_for_every_specialization(self) -> None:
        discovered = discovered_selection(self.session)
        inventory = inventory_for(
            self.session,
            selection_mode="all-discovered",
            selected=discovered,
            reported=discovered,
        )
        self.assertEqual(len(discovered), 91)
        self.assertTrue(inventory.selection_complete)
        self.assertTrue(inventory.source_complete)
        self.assertEqual(inventory.missing_selected, ())
        self.assertEqual(inventory.unexpected_reported, ())
        self.assertEqual(inventory.duplicate_reported, ())

        missing = inventory_for(
            self.session,
            selection_mode="all-discovered",
            selected=discovered,
            reported=discovered[:-1],
        )
        self.assertFalse(missing.selection_complete)
        self.assertFalse(missing.source_complete)
        self.assertEqual(missing.missing_selected, (discovered[-1],))

    def test_artifact_routing_uses_structure_not_opcode_name(self) -> None:
        rule = self.rules["BINARY_OP_ADD_INT"]
        evidence = self.generic_evidence[rule.name]
        original = build_proof_plan(rule, generic_evidence=evidence)
        renamed = build_proof_plan(
            replace(rule, name="A_NEW_SPECIALIZATION", opcode=65535),
            generic_evidence=evidence,
        )
        self.assertEqual(artifact_for_plan(original), artifact_for_plan(renamed))
        artifact = artifact_for_plan(renamed)
        self.assertIsNotNone(artifact)
        assert artifact is not None
        self.assertEqual(
            artifact.generated_rocq,
            "sequential/cpython_add_int/generated/BinaryOpAddIntExtracted.v",
        )

    def test_production_template_cli_cannot_call_legacy_name_dispatch(self) -> None:
        cli_source = (
            Path(__file__).resolve().parents[1] / "templates" / "cli.py"
        ).read_text()
        self.assertNotIn("generate_legacy_rocq", cli_source)
        self.assertNotIn("ROCQ_BACKENDS", cli_source)

    def test_all_discovered_cli_classifies_full_source_inventory(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            result = template_cli_main(
                [
                    "--cpython-root",
                    str(self.cpython_root),
                    "--all-discovered",
                    "--proof-plan-out",
                    str(root / "plans.json"),
                    "--report-out",
                    str(root / "report.json"),
                    "--run-manifest-out",
                    str(root / "run-manifest.json"),
                    "--rocq-root",
                    str(root),
                ]
            )
            self.assertEqual(result, 0)
            report = json.loads((root / "report.json").read_text())
            self.assertEqual(report["total"], 91)
            self.assertEqual(report["extraction_status"], {"ok": 91})
            self.assertEqual(
                report["match_status"],
                {"unique": 91},
            )
            self.assertTrue(report["discovery"]["source_complete"])
            self.assertEqual(report["discovery"]["missing_selected"], [])
            self.assertEqual(report["schema_version"], REPORT_SCHEMA_VERSION)
            self.assertEqual(
                len(report["template_soundness"]["entries"]),
                len(registered_extraction_adapters()),
            )
            self.assertEqual(
                len(report["template_soundness"]["report_id"]),
                64,
            )
            self.assertEqual(
                report["run_manifest"],
                json.loads((root / "run-manifest.json").read_text()),
            )
            self.assertEqual(
                report["run_manifest"]["selection_mode"], "all-discovered"
            )
            generated = [
                plan for plan in report["plans"] if plan["generated_rocq"]
            ]
            self.assertEqual(
                len(generated),
                91,
                msg="\n".join(
                    f"{plan['opcode']}: {'; '.join(plan['diagnostics'])}"
                    for plan in report["plans"]
                    if not plan["generated_rocq"]
                ),
            )
            self.assertTrue(
                all(
                    plan["generic_path_ir"] is not None
                    for plan in report["plans"]
                )
            )
            self.assertTrue(
                all(
                    plan["extraction_adapter_id"]
                    == "effect-ir.semantic-atoms.v1"
                    for plan in generated
                )
            )
            self.assertTrue(
                all(plan["generated_rocq_sha256"] for plan in generated)
            )

            strict_result = template_cli_main(
                [
                    "--cpython-root",
                    str(self.cpython_root),
                    "--all-supported",
                    "--proof-plan-out",
                    str(root / "supported-plans.json"),
                    "--report-out",
                    str(root / "supported-report.json"),
                    "--rocq-root",
                    str(root),
                ]
            )
            self.assertEqual(strict_result, 0)
            supported = json.loads(
                (root / "supported-report.json").read_text()
            )
            self.assertEqual(supported["total"], 91)
            self.assertEqual(supported["match_status"], {"unique": 91})
            self.assertEqual(
                supported["discovery"]["discovered_total"], 91
            )
            self.assertEqual(supported["discovery"]["selected_total"], 91)

    def test_construction_provider_failure_is_scoped_to_consumer_family(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch(
                "tools.cpython_specialize.templates.cli."
                "build_control_flow_construction_report",
                side_effect=ExtractionError("injected control-flow drift"),
            ):
                result = template_cli_main(
                    [
                        "--cpython-root",
                        str(self.cpython_root),
                        "--opcode",
                        "BINARY_OP_ADD_INT",
                        "--opcode",
                        "RESUME_CHECK",
                        "--proof-plan-out",
                        str(root / "plans.json"),
                        "--report-out",
                        str(root / "report.json"),
                        "--rocq-root",
                        str(root),
                    ]
                )

            # Explicit selection remains strict, so the affected rule makes
            # the command non-successful even though a complete report exists.
            self.assertEqual(result, 2)
            report = json.loads((root / "report.json").read_text())
            plans = {plan["opcode"]: plan for plan in report["plans"]}
            binary = plans["BINARY_OP_ADD_INT"]
            resume = plans["RESUME_CHECK"]
            self.assertEqual(binary["extraction_status"], "ok")
            self.assertEqual(binary["match_status"], "unique")
            self.assertIsNotNone(binary["generated_rocq"])
            self.assertEqual(resume["extraction_status"], "extraction-failure")
            self.assertEqual(resume["match_status"], "not-run")
            self.assertIn(
                "evidence provider control-flow-construction failed",
                resume["diagnostics"][0],
            )
            providers = {
                item["provider_id"]: item
                for item in report["evidence_providers"]
            }
            self.assertEqual(
                providers["installation-analysis"]["status"], "passed"
            )
            control_flow = providers["control-flow-construction"]
            self.assertEqual(control_flow["status"], "failed")
            self.assertEqual(
                control_flow["consumer_families"],
                ["JUMP_BACKWARD", "RESUME"],
            )
            self.assertEqual(control_flow["exception_type"], "ExtractionError")

    def test_load_attr_provider_failure_is_scoped_to_evidence_capability(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch(
                "tools.cpython_specialize.templates.cli."
                "build_versioned_property_report",
                side_effect=ExtractionError("injected direct-cache drift"),
            ):
                result = template_cli_main(
                    [
                        "--cpython-root",
                        str(self.cpython_root),
                        "--opcode",
                        "LOAD_ATTR_INSTANCE_VALUE",
                        "--opcode",
                        "LOAD_ATTR_METHOD_NO_DICT",
                        "--proof-plan-out",
                        str(root / "plans.json"),
                        "--report-out",
                        str(root / "report.json"),
                        "--rocq-root",
                        str(root),
                    ]
                )

            self.assertEqual(result, 2)
            report = json.loads((root / "report.json").read_text())
            plans = {plan["opcode"]: plan for plan in report["plans"]}
            direct = plans["LOAD_ATTR_INSTANCE_VALUE"]
            method = plans["LOAD_ATTR_METHOD_NO_DICT"]
            self.assertEqual(
                (direct["extraction_status"], direct["match_status"]),
                ("extraction-failure", "not-run"),
            )
            self.assertIn(
                "load-attr-direct-instance-value-construction failed",
                direct["diagnostics"][0],
            )
            self.assertEqual(method["extraction_status"], "ok")
            self.assertEqual(method["match_status"], "unique")
            self.assertIsNotNone(method["generated_rocq"])

            providers = {
                item["provider_id"]: item
                for item in report["evidence_providers"]
            }
            direct_provider = providers[
                "load-attr-direct-instance-value-construction"
            ]
            method_provider = providers["load-attr-method-construction"]
            self.assertEqual(direct_provider["status"], "failed")
            self.assertEqual(
                direct_provider["consumer_capabilities"],
                ["load-attr-direct-instance-value"],
            )
            self.assertEqual(method_provider["status"], "passed")
            self.assertEqual(
                method_provider["consumer_capabilities"],
                ["load-attr-method"],
            )

    def test_function_invalidation_failure_does_not_mask_type_only_load_attr(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch(
                "tools.cpython_specialize.templates.cli."
                "build_version_invalidation_report",
                side_effect=ExtractionError("injected function-version drift"),
            ):
                result = template_cli_main(
                    [
                        "--cpython-root",
                        str(self.cpython_root),
                        "--opcode",
                        "LOAD_ATTR_PROPERTY",
                        "--opcode",
                        "LOAD_ATTR_METHOD_NO_DICT",
                        "--proof-plan-out",
                        str(root / "plans.json"),
                        "--report-out",
                        str(root / "report.json"),
                        "--rocq-root",
                        str(root),
                    ]
                )

            self.assertEqual(result, 2)
            report = json.loads((root / "report.json").read_text())
            plans = {plan["opcode"]: plan for plan in report["plans"]}
            callable_plan = plans["LOAD_ATTR_PROPERTY"]
            method_plan = plans["LOAD_ATTR_METHOD_NO_DICT"]
            self.assertEqual(
                (
                    callable_plan["extraction_status"],
                    callable_plan["match_status"],
                ),
                ("extraction-failure", "not-run"),
            )
            self.assertIn(
                "load-attr-function-invalidation failed",
                callable_plan["diagnostics"][0],
            )
            self.assertEqual(method_plan["extraction_status"], "ok")
            self.assertEqual(method_plan["match_status"], "unique")
            self.assertIsNotNone(method_plan["generated_rocq"])

            providers = {
                item["provider_id"]: item
                for item in report["evidence_providers"]
            }
            self.assertEqual(
                providers["load-attr-type-invalidation"]["status"], "passed"
            )
            function_provider = providers["load-attr-function-invalidation"]
            self.assertEqual(function_provider["status"], "failed")
            self.assertEqual(
                function_provider["consumer_capabilities"],
                ["load-attr-callable-property"],
            )

    def test_each_load_attr_subprovider_failure_is_sibling_local(self) -> None:
        cases = (
            (
                "build_versioned_property_report",
                build_versioned_property_report,
                "construction_groups",
                ("inline-values",),
                "LOAD_ATTR_INSTANCE_VALUE",
                LOAD_ATTR_DIRECT_INSTANCE_VALUE_CAPABILITY,
                "LOAD_ATTR_SLOT",
                LOAD_ATTR_DIRECT_SLOT_CAPABILITY,
                "LoadAttrSlotConstructionExtracted",
            ),
            (
                "build_versioned_property_report",
                build_versioned_property_report,
                "construction_groups",
                ("object-slot",),
                "LOAD_ATTR_SLOT",
                LOAD_ATTR_DIRECT_SLOT_CAPABILITY,
                "LOAD_ATTR_INSTANCE_VALUE",
                LOAD_ATTR_DIRECT_INSTANCE_VALUE_CAPABILITY,
                "LoadAttrInstanceValueConstructionExtracted",
            ),
            (
                "build_versioned_property_report",
                build_versioned_property_report,
                "construction_groups",
                ("materialized-dict-hint",),
                "LOAD_ATTR_WITH_HINT",
                LOAD_ATTR_DIRECT_WITH_HINT_CAPABILITY,
                "LOAD_ATTR_MODULE",
                LOAD_ATTR_DIRECT_MODULE_CAPABILITY,
                "LoadAttrModuleConstructionExtracted",
            ),
            (
                "build_versioned_property_report",
                build_versioned_property_report,
                "construction_groups",
                ("module-dict",),
                "LOAD_ATTR_MODULE",
                LOAD_ATTR_DIRECT_MODULE_CAPABILITY,
                "LOAD_ATTR_WITH_HINT",
                LOAD_ATTR_DIRECT_WITH_HINT_CAPABILITY,
                "LoadAttrWithHintConstructionExtracted",
            ),
            (
                "build_cache_construction_report",
                build_cache_construction_report,
                "descriptor_cases",
                ("PROPERTY",),
                "LOAD_ATTR_PROPERTY",
                LOAD_ATTR_CALLABLE_PROPERTY_CAPABILITY,
                "LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN",
                LOAD_ATTR_CALLABLE_GETATTRIBUTE_CAPABILITY,
                "LoadAttrGetAttributeConstructionExtracted",
            ),
            (
                "build_cache_construction_report",
                build_cache_construction_report,
                "descriptor_cases",
                ("GETATTRIBUTE_IS_PYTHON_FUNCTION",),
                "LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN",
                LOAD_ATTR_CALLABLE_GETATTRIBUTE_CAPABILITY,
                "LOAD_ATTR_PROPERTY",
                LOAD_ATTR_CALLABLE_PROPERTY_CAPABILITY,
                "LoadAttrPropertyConstructionExtracted",
            ),
            (
                "build_load_class_construction_report",
                build_load_class_construction_report,
                "metaclass_checks",
                (False,),
                "LOAD_ATTR_CLASS",
                LOAD_ATTR_CLASS_IMMUTABLE_CAPABILITY,
                "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK",
                LOAD_ATTR_CLASS_METACLASS_CAPABILITY,
                "LoadAttrClassMetaclassConstructionExtracted",
            ),
            (
                "build_load_class_construction_report",
                build_load_class_construction_report,
                "metaclass_checks",
                (True,),
                "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK",
                LOAD_ATTR_CLASS_METACLASS_CAPABILITY,
                "LOAD_ATTR_CLASS",
                LOAD_ATTR_CLASS_IMMUTABLE_CAPABILITY,
                "LoadAttrClassImmutableConstructionExtracted",
            ),
        )

        for (
            builder_name,
            original_builder,
            selector_name,
            failed_selector,
            failed_opcode,
            failed_capability,
            survivor_opcode,
            survivor_capability,
            survivor_auxiliary,
        ) in cases:
            with self.subTest(capability=failed_capability):
                def selective_failure(*args, **kwargs):
                    if kwargs.get(selector_name) == failed_selector:
                        raise ExtractionError(
                            f"injected {failed_capability} drift"
                        )
                    return original_builder(*args, **kwargs)

                with tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    with patch(
                        "tools.cpython_specialize.templates.cli."
                        + builder_name,
                        side_effect=selective_failure,
                    ):
                        result = template_cli_main(
                            [
                                "--cpython-root",
                                str(self.cpython_root),
                                "--opcode",
                                failed_opcode,
                                "--opcode",
                                survivor_opcode,
                                "--proof-plan-out",
                                str(root / "plans.json"),
                                "--report-out",
                                str(root / "report.json"),
                                "--rocq-root",
                                str(root),
                            ]
                        )

                    self.assertEqual(result, 2)
                    report = json.loads((root / "report.json").read_text())
                    plans = {
                        plan["opcode"]: plan for plan in report["plans"]
                    }
                    failed = plans[failed_opcode]
                    survivor = plans[survivor_opcode]
                    self.assertEqual(
                        (failed["extraction_status"], failed["match_status"]),
                        ("extraction-failure", "not-run"),
                    )
                    self.assertIn(
                        load_attr_provider_id(failed_capability),
                        failed["diagnostics"][0],
                    )
                    self.assertEqual(
                        (survivor["extraction_status"], survivor["match_status"]),
                        ("ok", "unique"),
                    )
                    self.assertIsNotNone(survivor["generated_rocq"])
                    self.assertIsNotNone(survivor["kernel_artifact"])
                    self.assertIn("RuleCRISProof", survivor["kernel_artifact"])

                    providers = {
                        item["provider_id"]: item
                        for item in report["evidence_providers"]
                    }
                    self.assertEqual(
                        providers[load_attr_provider_id(failed_capability)][
                            "status"
                        ],
                        "failed",
                    )
                    self.assertEqual(
                        providers[load_attr_provider_id(survivor_capability)][
                            "status"
                        ],
                        "passed",
                    )
                    generated = (
                        root / survivor["generated_rocq"]
                    ).read_text()
                    self.assertIn(survivor_auxiliary, generated)
                    failed_auxiliary = {
                        LOAD_ATTR_DIRECT_INSTANCE_VALUE_CAPABILITY:
                            "LoadAttrInstanceValueConstructionExtracted",
                        LOAD_ATTR_DIRECT_SLOT_CAPABILITY:
                            "LoadAttrSlotConstructionExtracted",
                        LOAD_ATTR_DIRECT_WITH_HINT_CAPABILITY:
                            "LoadAttrWithHintConstructionExtracted",
                        LOAD_ATTR_DIRECT_MODULE_CAPABILITY:
                            "LoadAttrModuleConstructionExtracted",
                        LOAD_ATTR_CALLABLE_PROPERTY_CAPABILITY:
                            "LoadAttrPropertyConstructionExtracted",
                        LOAD_ATTR_CALLABLE_GETATTRIBUTE_CAPABILITY:
                            "LoadAttrGetAttributeConstructionExtracted",
                        LOAD_ATTR_CLASS_IMMUTABLE_CAPABILITY:
                            "LoadAttrClassImmutableConstructionExtracted",
                        LOAD_ATTR_CLASS_METACLASS_CAPABILITY:
                            "LoadAttrClassMetaclassConstructionExtracted",
                    }[failed_capability]
                    self.assertNotIn(failed_auxiliary, generated)

    def test_load_attr_capability_uses_source_structure_not_opcode_name(
        self,
    ) -> None:
        expected = {
            "LOAD_ATTR_INSTANCE_VALUE": (
                LOAD_ATTR_DIRECT_CAPABILITY,
                LOAD_ATTR_DIRECT_INSTANCE_VALUE_CAPABILITY,
            ),
            "LOAD_ATTR_SLOT": (
                LOAD_ATTR_DIRECT_CAPABILITY,
                LOAD_ATTR_DIRECT_SLOT_CAPABILITY,
            ),
            "LOAD_ATTR_WITH_HINT": (
                LOAD_ATTR_DIRECT_CAPABILITY,
                LOAD_ATTR_DIRECT_WITH_HINT_CAPABILITY,
            ),
            "LOAD_ATTR_MODULE": (
                LOAD_ATTR_DIRECT_CAPABILITY,
                LOAD_ATTR_DIRECT_MODULE_CAPABILITY,
            ),
            "LOAD_ATTR_PROPERTY": (
                LOAD_ATTR_CALLABLE_CAPABILITY,
                LOAD_ATTR_CALLABLE_PROPERTY_CAPABILITY,
            ),
            "LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN": (
                LOAD_ATTR_CALLABLE_CAPABILITY,
                LOAD_ATTR_CALLABLE_GETATTRIBUTE_CAPABILITY,
            ),
            "LOAD_ATTR_METHOD_NO_DICT": (
                LOAD_ATTR_METHOD_CAPABILITY,
                LOAD_ATTR_METHOD_CAPABILITY,
            ),
            "LOAD_ATTR_CLASS": (
                LOAD_ATTR_CLASS_CAPABILITY,
                LOAD_ATTR_CLASS_IMMUTABLE_CAPABILITY,
            ),
            "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK": (
                LOAD_ATTR_CLASS_CAPABILITY,
                LOAD_ATTR_CLASS_METACLASS_CAPABILITY,
            ),
        }
        for opcode, (coarse_capability, evidence_capability) in expected.items():
            with self.subTest(opcode=opcode):
                rule = extract_from_session(self.session, opcode)
                self.assertEqual(load_attr_capability(rule), coarse_capability)
                self.assertEqual(
                    load_attr_evidence_capability(rule), evidence_capability
                )
                renamed = replace(
                    rule,
                    name=f"ALPHA_{opcode}",
                    opcode=65000,
                )
                self.assertEqual(
                    load_attr_capability(renamed),
                    coarse_capability,
                )
                self.assertEqual(
                    load_attr_evidence_capability(renamed),
                    evidence_capability,
                )

    def test_call_capability_uses_source_structure_not_opcode_name(self) -> None:
        expected = {
            "CALL_PY_EXACT_ARGS": CALL_PYTHON_FRAME_CAPABILITY,
            "CALL_NON_PY_GENERAL": CALL_NON_PYTHON_GENERAL_CAPABILITY,
            "CALL_BUILTIN_FAST": CALL_BUILTIN_FAST_CAPABILITY,
            "CALL_METHOD_DESCRIPTOR_O": CALL_METHOD_DESCRIPTOR_CAPABILITY,
            "CALL_TYPE_1": CALL_ONE_ARG_BUILTIN_CLASS_CAPABILITY,
            "CALL_BUILTIN_O": CALL_BUILTIN_FAST_CAPABILITY,
            "CALL_LEN": CALL_FIXED_PURPOSE_ONE_ARG_CAPABILITY,
            "CALL_ISINSTANCE": CALL_PURPOSE_CAPABILITY,
            "CALL_ALLOC_AND_ENTER_INIT": CALL_ALLOC_INIT_CAPABILITY,
        }
        for opcode, capability in expected.items():
            with self.subTest(opcode=opcode):
                rule = extract_from_session(self.session, opcode)
                self.assertEqual(call_capability(rule), capability)
                self.assertEqual(
                    call_capability(
                        replace(rule, name=f"ALPHA_{opcode}", opcode=64999)
                    ),
                    capability,
                )

    def test_call_kw_capability_uses_source_structure_not_opcode_name(
        self,
    ) -> None:
        expected = {
            "CALL_KW_PY": CALL_KW_PYTHON_FRAME_CAPABILITY,
            "CALL_KW_BOUND_METHOD": CALL_KW_BOUND_METHOD_CAPABILITY,
            "CALL_KW_NON_PY": CALL_KW_NON_PYTHON_CAPABILITY,
        }
        for opcode, capability in expected.items():
            with self.subTest(opcode=opcode):
                rule = extract_from_session(self.session, opcode)
                self.assertEqual(call_kw_capability(rule), capability)
                self.assertEqual(
                    call_kw_capability(
                        replace(rule, name=f"ALPHA_{opcode}", opcode=64998)
                    ),
                    capability,
                )

    def test_call_frame_provider_failure_does_not_mask_other_calls(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch(
                "tools.cpython_specialize.templates.cli."
                "build_python_frame_call_construction_report",
                side_effect=ExtractionError("injected Python-call drift"),
            ):
                result = template_cli_main(
                    [
                        "--cpython-root",
                        str(self.cpython_root),
                        "--opcode",
                        "CALL_PY_EXACT_ARGS",
                        "--opcode",
                        "CALL_NON_PY_GENERAL",
                        "--opcode",
                        "CALL_ISINSTANCE",
                        "--proof-plan-out",
                        str(root / "plans.json"),
                        "--report-out",
                        str(root / "report.json"),
                        "--rocq-root",
                        str(root),
                    ]
                )

            self.assertEqual(result, 2)
            report = json.loads((root / "report.json").read_text())
            plans = {plan["opcode"]: plan for plan in report["plans"]}
            core = plans["CALL_PY_EXACT_ARGS"]
            non_python = plans["CALL_NON_PY_GENERAL"]
            purpose = plans["CALL_ISINSTANCE"]
            self.assertEqual(
                (core["extraction_status"], core["match_status"]),
                ("extraction-failure", "not-run"),
            )
            self.assertIn(
                "call-python-frame-construction failed",
                core["diagnostics"][0],
            )
            self.assertEqual(non_python["extraction_status"], "ok")
            self.assertEqual(non_python["match_status"], "unique")
            self.assertEqual(purpose["extraction_status"], "ok")
            self.assertEqual(purpose["match_status"], "unique")
            self.assertIsNotNone(purpose["generated_rocq"])

            providers = {
                item["provider_id"]: item
                for item in report["evidence_providers"]
            }
            self.assertEqual(
                providers["call-python-frame-construction"]["status"],
                "failed",
            )
            self.assertEqual(
                providers["call-non-python-general-construction"]["status"],
                "passed",
            )
            self.assertEqual(
                providers["call-purpose-construction"]["status"], "passed"
            )

    def test_each_call_core_provider_failure_is_capability_local(self) -> None:
        cases = (
            (
                "build_python_frame_call_construction_report",
                "CALL_PY_EXACT_ARGS",
                CALL_PYTHON_FRAME_CAPABILITY,
                "CALL_NON_PY_GENERAL",
                CALL_NON_PYTHON_GENERAL_CAPABILITY,
            ),
            (
                "build_non_python_general_call_construction_report",
                "CALL_NON_PY_GENERAL",
                CALL_NON_PYTHON_GENERAL_CAPABILITY,
                "CALL_BUILTIN_FAST",
                CALL_BUILTIN_FAST_CAPABILITY,
            ),
            (
                "build_builtin_fast_call_construction_report",
                "CALL_BUILTIN_FAST",
                CALL_BUILTIN_FAST_CAPABILITY,
                "CALL_METHOD_DESCRIPTOR_O",
                CALL_METHOD_DESCRIPTOR_CAPABILITY,
            ),
            (
                "build_method_descriptor_call_construction_report",
                "CALL_METHOD_DESCRIPTOR_O",
                CALL_METHOD_DESCRIPTOR_CAPABILITY,
                "CALL_TYPE_1",
                CALL_ONE_ARG_BUILTIN_CLASS_CAPABILITY,
            ),
            (
                "build_one_arg_builtin_class_call_construction_report",
                "CALL_TYPE_1",
                CALL_ONE_ARG_BUILTIN_CLASS_CAPABILITY,
                "CALL_LEN",
                CALL_FIXED_PURPOSE_ONE_ARG_CAPABILITY,
            ),
            (
                "build_fixed_purpose_one_arg_call_construction_report",
                "CALL_LEN",
                CALL_FIXED_PURPOSE_ONE_ARG_CAPABILITY,
                "CALL_PY_EXACT_ARGS",
                CALL_PYTHON_FRAME_CAPABILITY,
            ),
        )

        for (
            builder,
            failed_opcode,
            failed_capability,
            survivor_opcode,
            survivor_capability,
        ) in cases:
            with self.subTest(capability=failed_capability):
                with tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    with patch(
                        f"tools.cpython_specialize.templates.cli.{builder}",
                        side_effect=ExtractionError(
                            f"injected {failed_capability} drift"
                        ),
                    ):
                        result = template_cli_main(
                            [
                                "--cpython-root",
                                str(self.cpython_root),
                                "--opcode",
                                failed_opcode,
                                "--opcode",
                                survivor_opcode,
                                "--proof-plan-out",
                                str(root / "plans.json"),
                                "--report-out",
                                str(root / "report.json"),
                                "--rocq-root",
                                str(root),
                            ]
                        )

                    self.assertEqual(result, 2)
                    report = json.loads((root / "report.json").read_text())
                    plans = {
                        plan["opcode"]: plan for plan in report["plans"]
                    }
                    self.assertEqual(
                        plans[failed_opcode]["extraction_status"],
                        "extraction-failure",
                    )
                    self.assertEqual(
                        plans[survivor_opcode]["extraction_status"], "ok"
                    )
                    self.assertEqual(
                        plans[survivor_opcode]["match_status"], "unique"
                    )
                    self.assertIsNotNone(
                        plans[survivor_opcode]["generated_rocq"]
                    )

                    providers = {
                        item["provider_id"]: item
                        for item in report["evidence_providers"]
                    }
                    self.assertEqual(
                        providers[call_provider_id(failed_capability)]["status"],
                        "failed",
                    )
                    self.assertEqual(
                        providers[call_provider_id(survivor_capability)][
                            "status"
                        ],
                        "passed",
                    )
                    selected_core_provider_ids = {
                        call_provider_id(failed_capability),
                        call_provider_id(survivor_capability),
                    }
                    self.assertEqual(
                        {
                            provider_id
                            for provider_id in providers
                            if provider_id.startswith("call-")
                        },
                        selected_core_provider_ids,
                    )

    def test_each_call_kw_provider_failure_is_capability_local(self) -> None:
        cases = (
            (
                "build_python_frame_call_kw_construction_report",
                "CALL_KW_PY",
                CALL_KW_PYTHON_FRAME_CAPABILITY,
                "CALL_KW_BOUND_METHOD",
                CALL_KW_BOUND_METHOD_CAPABILITY,
            ),
            (
                "build_bound_method_call_kw_construction_report",
                "CALL_KW_BOUND_METHOD",
                CALL_KW_BOUND_METHOD_CAPABILITY,
                "CALL_KW_NON_PY",
                CALL_KW_NON_PYTHON_CAPABILITY,
            ),
            (
                "build_non_python_call_kw_construction_report",
                "CALL_KW_NON_PY",
                CALL_KW_NON_PYTHON_CAPABILITY,
                "CALL_KW_PY",
                CALL_KW_PYTHON_FRAME_CAPABILITY,
            ),
        )
        for (
            builder,
            failed_opcode,
            failed_capability,
            survivor_opcode,
            survivor_capability,
        ) in cases:
            with self.subTest(capability=failed_capability):
                with tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    with patch(
                        f"tools.cpython_specialize.templates.cli.{builder}",
                        side_effect=ExtractionError(
                            f"injected {failed_capability} drift"
                        ),
                    ):
                        result = template_cli_main(
                            [
                                "--cpython-root",
                                str(self.cpython_root),
                                "--opcode",
                                failed_opcode,
                                "--opcode",
                                survivor_opcode,
                                "--proof-plan-out",
                                str(root / "plans.json"),
                                "--report-out",
                                str(root / "report.json"),
                                "--rocq-root",
                                str(root),
                            ]
                        )
                    self.assertEqual(result, 2)
                    report = json.loads((root / "report.json").read_text())
                    plans = {
                        plan["opcode"]: plan for plan in report["plans"]
                    }
                    self.assertEqual(
                        plans[failed_opcode]["extraction_status"],
                        "extraction-failure",
                    )
                    self.assertEqual(
                        plans[survivor_opcode]["extraction_status"], "ok"
                    )
                    self.assertEqual(
                        plans[survivor_opcode]["match_status"], "unique"
                    )
                    self.assertIsNotNone(
                        plans[survivor_opcode]["generated_rocq"]
                    )
                    providers = {
                        item["provider_id"]: item
                        for item in report["evidence_providers"]
                    }
                    self.assertEqual(
                        providers[call_kw_provider_id(failed_capability)][
                            "status"
                        ],
                        "failed",
                    )
                    self.assertEqual(
                        providers[call_kw_provider_id(survivor_capability)][
                            "status"
                        ],
                        "passed",
                    )
                    self.assertEqual(
                        {
                            provider_id
                            for provider_id in providers
                            if provider_id.startswith("call-kw-")
                        },
                        {
                            call_kw_provider_id(failed_capability),
                            call_kw_provider_id(survivor_capability),
                        },
                    )

    def test_call_alloc_provider_failure_does_not_mask_purpose_call(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch(
                "tools.cpython_specialize.templates.cli."
                "build_call_alloc_init_construction_report",
                side_effect=ExtractionError("injected alloc/init drift"),
            ):
                result = template_cli_main(
                    [
                        "--cpython-root",
                        str(self.cpython_root),
                        "--opcode",
                        "CALL_ALLOC_AND_ENTER_INIT",
                        "--opcode",
                        "CALL_ISINSTANCE",
                        "--proof-plan-out",
                        str(root / "plans.json"),
                        "--report-out",
                        str(root / "report.json"),
                        "--rocq-root",
                        str(root),
                    ]
                )

            self.assertEqual(result, 2)
            report = json.loads((root / "report.json").read_text())
            plans = {plan["opcode"]: plan for plan in report["plans"]}
            alloc = plans["CALL_ALLOC_AND_ENTER_INIT"]
            purpose = plans["CALL_ISINSTANCE"]
            self.assertEqual(
                (alloc["extraction_status"], alloc["match_status"]),
                ("extraction-failure", "not-run"),
            )
            self.assertIn(
                "call-alloc-init-construction failed",
                alloc["diagnostics"][0],
            )
            self.assertEqual(purpose["extraction_status"], "ok")
            self.assertEqual(purpose["match_status"], "unique")

            providers = {
                item["provider_id"]: item
                for item in report["evidence_providers"]
            }
            self.assertEqual(
                providers["call-alloc-init-construction"]["status"],
                "failed",
            )
            self.assertEqual(
                providers["call-purpose-construction"]["status"],
                "passed",
            )

    def test_common_installation_failure_is_run_level(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            failure_path = root / "pipeline-failure.json"
            with patch(
                "tools.cpython_specialize.templates.cli."
                "build_installation_report",
                side_effect=ExtractionError("injected installation drift"),
            ):
                result = template_cli_main(
                    [
                        "--cpython-root",
                        str(self.cpython_root),
                        "--opcode",
                        "BINARY_OP_ADD_INT",
                        "--proof-plan-out",
                        str(root / "plans.json"),
                        "--report-out",
                        str(root / "report.json"),
                        "--rocq-root",
                        str(root),
                        "--run-failure-out",
                        str(failure_path),
                    ]
                )

            self.assertEqual(result, 2)
            self.assertFalse((root / "report.json").exists())
            self.assertFalse((root / "plans.json").exists())
            failure = json.loads(failure_path.read_text())
            self.assertEqual(failure["status"], "pipeline-failure")
            self.assertEqual(failure["stage"], "installation-analysis")
            self.assertEqual(
                failure["provider_id"], "installation-analysis"
            )
            self.assertEqual(failure["exception_type"], "ExtractionError")
            self.assertEqual(
                failure["source_version"], self.session.cpython_version
            )
            self.assertEqual(
                failure["source_commit"],
                self.session.commit,
            )

    def test_new_invocation_clears_stale_run_failure(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            failure_path = root / "pipeline-failure.json"
            failure_path.write_text('{"status": "stale"}\n')

            result = template_cli_main(
                [
                    "--cpython-root",
                    str(self.cpython_root),
                    "--opcode",
                    "BINARY_OP_ADD_INT",
                    "--proof-plan-out",
                    str(root / "plans.json"),
                    "--report-out",
                    str(root / "report.json"),
                    "--rocq-root",
                    str(root),
                    "--compcert-clightgen",
                    str(root / "clightgen"),
                    "--run-failure-out",
                    str(failure_path),
                ]
            )

            self.assertEqual(result, 2)
            self.assertFalse(failure_path.exists())

    def test_hybrid_getitem_matches_construction_and_shadow(self) -> None:
        rule = self.getitem_rule
        generic = self.getitem_generic_evidence
        evidence = self.getitem_evidence
        result = match_rule(rule, generic, construction_evidence=evidence)
        self.assertEqual(result.status, MatchStatus.UNIQUE)
        self.assertEqual(
            result.selected_template,
            "subscript.python-getitem-frame.v1",
        )
        plan = build_proof_plan(
            rule,
            generic_evidence=generic,
            construction_evidence=evidence,
        )
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACTS_USED)
        self.assert_semantic_contract_bundle(plan)
        self.assertTrue(
            any("Objects/typeobject.c" in item for item in plan.source_evidence)
        )
        self.assert_shadow_parity(
            instantiate_rocq(
                rule,
                generic_evidence=generic,
                installation_report=self.installations,
                construction_evidence=evidence,
            ),
            generate_legacy_rocq(rule, self.installations),
        )

    def test_hybrid_getitem_opcode_name_is_not_a_selector(self) -> None:
        rule = self.getitem_rule
        renamed_name = "A_NEW_GETITEM_SPECIALIZATION"
        renamed = replace(
            rule,
            name=renamed_name,
            opcode=65529,
            fast_action=replace(
                rule.fast_action,
                uop=f"macro:{renamed_name}",
                trusted_contract=f"trusted:macro:{renamed_name}",
            ),
        )
        original_nsir = normalize_rule(
            rule,
            self.getitem_generic_evidence,
            construction_evidence=self.getitem_evidence,
        )
        renamed_nsir = normalize_rule(
            renamed,
            self.getitem_generic_evidence,
            construction_evidence=self.getitem_evidence,
        )
        self.assertEqual(original_nsir.fingerprint(), renamed_nsir.fingerprint())
        self.assertEqual(
            match_rule(
                renamed,
                self.getitem_generic_evidence,
                construction_evidence=self.getitem_evidence,
            ).status,
            MatchStatus.UNIQUE,
        )
        generated = instantiate_rocq(
            renamed,
            generic_evidence=self.getitem_generic_evidence,
            construction_evidence=self.getitem_evidence,
        )
        self.assertIn(
            f'Definition opcode_name : string := "{renamed_name}".',
            generated,
        )

    def test_hybrid_getitem_requires_valid_construction_evidence(self) -> None:
        rule = self.getitem_rule
        generic = self.getitem_generic_evidence
        self.assertEqual(
            match_rule(rule, generic).status,
            MatchStatus.UNSUPPORTED,
        )
        changed_protocol = replace(
            self.getitem_evidence,
            producer_consumer_protocol="pointer-without-version",
        )
        self.assertEqual(
            match_rule(
                rule,
                generic,
                construction_evidence=changed_protocol,
            ).status,
            MatchStatus.UNSUPPORTED,
        )
        constructor = self.getitem_construction.cache_constructor
        changed_store = replace(
            constructor.pointer_store,
            target="ht -> _spec_cache . unrelated",
        )
        changed_report = replace(
            self.getitem_construction,
            cache_constructor=replace(
                constructor,
                pointer_store=changed_store,
            ),
        )
        with self.assertRaisesRegex(ValueError, "producer/consumer"):
            getitem_construction_evidence(rule, changed_report)

    def test_hybrid_getitem_guard_action_and_contract_mutations_fail_closed(self) -> None:
        rule = self.getitem_rule
        generic = self.getitem_generic_evidence
        evidence = self.getitem_evidence
        version_guard = replace(
            rule.guards[3],
            condition=(
                "( ( PyFunctionObject * ) getitem_o ) -> "
                "func_version == cached_version"
            ),
        )
        self.assertEqual(
            match_rule(
                replace(
                    rule,
                    guards=rule.guards[:3]
                    + (version_guard,)
                    + rule.guards[4:],
                ),
                generic,
                construction_evidence=evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )
        changed_action = replace(
            rule.fast_action,
            body=rule.fast_action.body.replace(
                "FT_ATOMIC_LOAD_PTR_ACQUIRE",
                "MUTATED_POINTER_LOAD",
            ),
        )
        self.assertEqual(
            match_rule(
                replace(rule, fast_action=changed_action),
                generic,
                construction_evidence=evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )
        missing_contract = replace(
            rule,
            fast_action=replace(rule.fast_action, trusted_contract=""),
        )
        self.assertEqual(
            match_rule(
                missing_contract,
                generic,
                construction_evidence=evidence,
            ).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(
            missing_contract,
            generic_evidence=generic,
            construction_evidence=evidence,
        )
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_load_global_variants_share_structural_template_and_shadow(self) -> None:
        expected_kinds = {
            "LOAD_GLOBAL_MODULE": "LoadModule",
            "LOAD_GLOBAL_BUILTIN": "LoadBuiltin",
        }
        for name, rule in self.load_global_rules.items():
            with self.subTest(name=name):
                evidence = self.load_global_evidence[name]
                result = match_rule(rule, construction_evidence=evidence)
                self.assertEqual(result.status, MatchStatus.UNIQUE)
                self.assertEqual(
                    result.selected_template,
                    "load-global.ordered-cache-lookup.v1",
                )
                plan = build_proof_plan(
                    rule, construction_evidence=evidence
                )
                self.assertEqual(plan.trust_status, TrustStatus.CONTRACTS_USED)
                self.assert_semantic_contract_bundle(plan)
                artifact = artifact_for_plan(plan)
                self.assertIsNotNone(artifact)
                assert artifact is not None
                self.assertIn(expected_kinds[name].removeprefix("Load"), artifact.generated_rocq)
                self.assert_shadow_parity(
                    instantiate_rocq(
                        rule,
                        installation_report=self.installations,
                        construction_evidence=evidence,
                    ),
                    generate_legacy_rocq(rule, self.installations),
                )

    def test_load_global_opcode_and_uops_are_alpha_invariant(self) -> None:
        for name, rule in self.load_global_rules.items():
            with self.subTest(name=name):
                evidence = self.load_global_evidence[name]
                mapping = {
                    part.name: f"_RENAMED_LOAD_GLOBAL_{index}"
                    for index, part in enumerate(rule.parts)
                    if isinstance(part, UopPart)
                }
                renamed_name = f"RENAMED_{name}"
                parts = tuple(
                    replace(part, name=mapping[part.name])
                    if isinstance(part, UopPart)
                    else part
                    for part in rule.parts
                )
                guards = tuple(
                    replace(guard, uop=mapping[guard.uop])
                    for guard in rule.guards
                )
                exits = tuple(
                    replace(item, uop=mapping[item.uop])
                    for item in rule.exits
                )
                if rule.fast_action.kind == "macro":
                    action_uop = f"macro:{renamed_name}"
                    source_contract = f"trusted:macro:{renamed_name}"
                else:
                    action_uop = mapping[rule.fast_action.uop]
                    source_contract = f"trusted:uop:{action_uop}"
                renamed = replace(
                    rule,
                    name=renamed_name,
                    opcode=65520,
                    parts=parts,
                    guards=guards,
                    exits=exits,
                    fast_action=replace(
                        rule.fast_action,
                        uop=action_uop,
                        trusted_contract=source_contract,
                    ),
                )
                original = normalize_rule(
                    rule, construction_evidence=evidence
                )
                changed = normalize_rule(
                    renamed, construction_evidence=evidence
                )
                self.assertEqual(original.fingerprint(), changed.fingerprint())
                self.assertEqual(
                    match_rule(
                        renamed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNIQUE,
                )
                generated = instantiate_rocq(
                    renamed, construction_evidence=evidence
                )
                self.assertIn(
                    f'Definition opcode_name : string := "{renamed_name}".',
                    generated,
                )

    def test_load_global_requires_construction_and_ordered_lookup_evidence(self) -> None:
        rule = self.load_global_rules["LOAD_GLOBAL_MODULE"]
        evidence = self.load_global_evidence[rule.name]
        self.assertEqual(match_rule(rule).status, MatchStatus.UNSUPPORTED)
        for changed in (
            replace(evidence, producer_consumer_protocol="version-without-index"),
            replace(evidence, stability_protocol="numeric-version-only"),
            replace(evidence, generic_operation=None),
        ):
            with self.subTest(changed=changed):
                self.assertEqual(
                    match_rule(
                        rule, construction_evidence=changed
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )
        bindings = self.load_global_construction.cache_bindings
        binding_index = next(
            index
            for index, binding in enumerate(bindings)
            if binding.target == rule.name
        )
        changed_report = replace(
            self.load_global_construction,
            cache_bindings=tuple(
                replace(binding, offset=99)
                if index == binding_index
                else binding
                for index, binding in enumerate(bindings)
            ),
        )
        with self.assertRaisesRegex(ValueError, "layout mismatch"):
            load_global_construction_evidence(rule, changed_report)

    def test_load_global_guard_action_and_contract_mutations_fail_closed(self) -> None:
        rule = self.load_global_rules["LOAD_GLOBAL_BUILTIN"]
        evidence = self.load_global_evidence[rule.name]
        changed_guard = replace(
            rule.guards[1],
            condition=rule.guards[1].condition.replace("!= version", "== version"),
        )
        changed_action = replace(
            rule.fast_action,
            body=rule.fast_action.body.replace(
                "DK_UNICODE_ENTRIES", "MUTATED_ENTRY_LAYOUT"
            ),
        )
        for changed in (
            replace(
                rule,
                guards=(rule.guards[0], changed_guard) + rule.guards[2:],
            ),
            replace(rule, fast_action=changed_action),
        ):
            with self.subTest(changed=changed):
                self.assertEqual(
                    match_rule(
                        changed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )
        missing_contract = replace(
            rule,
            fast_action=replace(rule.fast_action, trusted_contract=""),
        )
        self.assertEqual(
            match_rule(
                missing_contract, construction_evidence=evidence
            ).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(
            missing_contract, construction_evidence=evidence
        )
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_load_attr_variants_share_structural_template_and_shadow(self) -> None:
        expected_kinds = {
            "LOAD_ATTR_INSTANCE_VALUE": "InlineValues",
            "LOAD_ATTR_SLOT": "ObjectSlot",
            "LOAD_ATTR_WITH_HINT": "MaterializedDictHint",
            "LOAD_ATTR_MODULE": "ModuleDict",
        }
        expected_suffixes = {
            "LOAD_ATTR_INSTANCE_VALUE": "InstanceValue",
            "LOAD_ATTR_SLOT": "Slot",
            "LOAD_ATTR_WITH_HINT": "WithHint",
            "LOAD_ATTR_MODULE": "Module",
        }
        expected_templates = {
            name: (
                "load-attr.versioned-direct-cache-tier1-owner-close.v1"
                if name == "LOAD_ATTR_MODULE"
                else "load-attr.versioned-direct-cache.v1"
            )
            for name in expected_kinds
        }
        for name, rule in self.load_attr_rules.items():
            with self.subTest(name=name):
                evidence = self.load_attr_evidence[name]
                result = match_rule(rule, construction_evidence=evidence)
                self.assertEqual(result.status, MatchStatus.UNIQUE)
                self.assertEqual(
                    result.selected_template,
                    expected_templates[name],
                )
                self.assertEqual(
                    dict(result.bindings)["load_attr_kind"],
                    expected_kinds[name],
                )
                plan = build_proof_plan(
                    rule, construction_evidence=evidence
                )
                self.assertEqual(plan.trust_status, TrustStatus.CONTRACTS_USED)
                self.assert_semantic_contract_bundle(plan)
                artifact = artifact_for_plan(plan)
                self.assertIsNotNone(artifact)
                assert artifact is not None
                self.assertTrue(
                    artifact.generated_rocq.endswith(
                        f"LoadAttr{expected_suffixes[name]}Extracted.v"
                    )
                )
                self.assert_shadow_parity(
                    instantiate_rocq(
                        rule,
                        installation_report=self.installations,
                        construction_evidence=evidence,
                    ),
                    generate_legacy_rocq(rule, self.installations),
                )

    def test_load_attr_opcode_and_uops_are_alpha_invariant(self) -> None:
        for name, rule in self.load_attr_rules.items():
            with self.subTest(name=name):
                evidence = self.load_attr_evidence[name]
                mapping = {
                    part.name: f"_RENAMED_LOAD_ATTR_{index}"
                    for index, part in enumerate(rule.parts)
                    if isinstance(part, UopPart)
                }
                renamed_name = f"RENAMED_{name}"
                action_uop = mapping[rule.fast_action.uop]
                renamed = replace(
                    rule,
                    name=renamed_name,
                    opcode=65519,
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
                        replace(item, uop=mapping[item.uop])
                        for item in rule.exits
                    ),
                    fast_action=replace(
                        rule.fast_action,
                        uop=action_uop,
                        trusted_contract=f"trusted:uop:{action_uop}",
                    ),
                )
                self.assertEqual(
                    normalize_rule(
                        rule, construction_evidence=evidence
                    ).fingerprint(),
                    normalize_rule(
                        renamed, construction_evidence=evidence
                    ).fingerprint(),
                )
                self.assertEqual(
                    match_rule(
                        renamed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNIQUE,
                )
                generated = instantiate_rocq(
                    renamed, construction_evidence=evidence
                )
                self.assertIn(
                    f'Definition opcode_name : string := "{renamed_name}".',
                    generated,
                )

    def test_load_attr_requires_cache_invalidation_and_generic_evidence(self) -> None:
        rule = self.load_attr_rules["LOAD_ATTR_INSTANCE_VALUE"]
        evidence = self.load_attr_evidence[rule.name]
        self.assertEqual(match_rule(rule).status, MatchStatus.UNSUPPORTED)
        for changed in (
            replace(evidence, producer_consumer_protocol="numeric-offset-only"),
            replace(evidence, stability_protocol="numeric-version-only"),
            replace(evidence, execution_protocol="direct-read-without-generic-effects"),
            replace(evidence, generic_operation=None),
        ):
            with self.subTest(changed=changed):
                self.assertEqual(
                    match_rule(
                        rule, construction_evidence=changed
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )

        constructions = self.load_attr_construction.constructions
        inline_index = next(
            index
            for index, item in enumerate(constructions)
            if item.construction_kind == "INLINE_VALUES"
        )
        inline = constructions[inline_index]
        changed_inline = replace(
            inline,
            cache_bindings=(
                replace(inline.cache_bindings[0], offset=99),
                *inline.cache_bindings[1:],
            ),
        )
        changed_constructions = list(constructions)
        changed_constructions[inline_index] = changed_inline
        with self.assertRaisesRegex(ValueError, "cache join changed"):
            load_attr_construction_evidence(
                rule,
                replace(
                    self.load_attr_construction,
                    constructions=tuple(changed_constructions),
                ),
                self.load_attr_invalidation,
            )

        type_invalidation = self.load_attr_invalidation.type_invalidation
        with self.assertRaisesRegex(ValueError, "incomplete"):
            load_attr_construction_evidence(
                rule,
                self.load_attr_construction,
                replace(
                    self.load_attr_invalidation,
                    type_invalidation=replace(
                        type_invalidation, recursive_calls=()
                    ),
                ),
            )

    def test_load_attr_guard_action_descriptor_and_contract_mutations_fail_closed(self) -> None:
        rule = self.load_attr_rules["LOAD_ATTR_WITH_HINT"]
        evidence = self.load_attr_evidence[rule.name]
        changed_guard = replace(
            rule.guards[0],
            condition=rule.guards[0].condition.replace("!= type_version", "== type_version"),
        )
        changed_action = replace(
            rule.fast_action,
            body=rule.fast_action.body.replace(
                "DK_UNICODE_ENTRIES", "MUTATED_ENTRY_LAYOUT"
            ),
        )
        for changed in (
            replace(rule, guards=(changed_guard,) + rule.guards[1:]),
            replace(rule, fast_action=changed_action),
        ):
            with self.subTest(changed=changed):
                self.assertEqual(
                    match_rule(
                        changed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )

        missing_contract = replace(
            rule,
            fast_action=replace(rule.fast_action, trusted_contract=""),
        )
        self.assertEqual(
            match_rule(
                missing_contract, construction_evidence=evidence
            ).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(
            missing_contract, construction_evidence=evidence
        )
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_callable_load_attr_variants_share_template_and_shadow(self) -> None:
        expected = {
            "LOAD_ATTR_PROPERTY": ("KProperty", "LoadAttrPropertyExtracted.v"),
            "LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN": (
                "KGetAttribute",
                "LoadAttrGetAttributeOverriddenExtracted.v",
            ),
        }
        for name, rule in self.load_attr_callable_rules.items():
            with self.subTest(name=name):
                evidence = self.load_attr_callable_evidence[name]
                result = match_rule(rule, construction_evidence=evidence)
                self.assertEqual(result.status, MatchStatus.UNIQUE)
                self.assertEqual(
                    result.selected_template,
                    "load-attr.callable-frame-entry.v1",
                )
                kind, suffix = expected[name]
                self.assertEqual(
                    dict(result.bindings)["load_attr_callable_kind"], kind
                )
                plan = build_proof_plan(rule, construction_evidence=evidence)
                self.assertEqual(plan.trust_status, TrustStatus.CONTRACTS_USED)
                self.assert_source_frontier_contracts(plan, evidence)
                artifact = artifact_for_plan(plan)
                self.assertIsNotNone(artifact)
                assert artifact is not None
                self.assertTrue(artifact.generated_rocq.endswith(suffix))
                self.assert_shadow_parity(
                    instantiate_rocq(
                        rule,
                        installation_report=self.installations,
                        construction_evidence=evidence,
                    ),
                    generate_legacy_rocq(rule, self.installations),
                )

    def test_callable_load_attr_opcode_and_uops_are_alpha_invariant(self) -> None:
        for name, rule in self.load_attr_callable_rules.items():
            with self.subTest(name=name):
                evidence = self.load_attr_callable_evidence[name]
                mapping = {
                    part.name: f"_RENAMED_CALLABLE_ATTR_{index}"
                    for index, part in enumerate(rule.parts)
                    if isinstance(part, UopPart)
                }
                renamed_name = f"RENAMED_{name}"
                renamed = replace(
                    rule,
                    name=renamed_name,
                    opcode=65518,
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
                        replace(item, uop=mapping[item.uop])
                        for item in rule.exits
                    ),
                    fast_action=replace(
                        rule.fast_action,
                        uop=f"macro:{renamed_name}",
                        trusted_contract=f"trusted:macro:{renamed_name}",
                    ),
                )
                self.assertEqual(
                    normalize_rule(
                        rule, construction_evidence=evidence
                    ).fingerprint(),
                    normalize_rule(
                        renamed, construction_evidence=evidence
                    ).fingerprint(),
                )
                self.assertEqual(
                    match_rule(
                        renamed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNIQUE,
                )
                generated = instantiate_rocq(
                    renamed, construction_evidence=evidence
                )
                self.assertIn(
                    f'Definition opcode_name : string := "{renamed_name}".',
                    generated,
                )

    def test_callable_load_attr_evidence_mutations_fail_closed(self) -> None:
        rule = self.load_attr_callable_rules["LOAD_ATTR_PROPERTY"]
        evidence = self.load_attr_callable_evidence[rule.name]
        self.assertEqual(match_rule(rule).status, MatchStatus.UNSUPPORTED)
        for changed in (
            replace(evidence, producer_consumer_protocol="offsets-without-fields"),
            replace(evidence, stability_protocol="type-version-only"),
            replace(evidence, execution_protocol="frame-entry-without-call-event"),
            replace(evidence, generic_operation=None),
        ):
            with self.subTest(changed=changed):
                self.assertEqual(
                    match_rule(
                        rule, construction_evidence=changed
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )

        constructions = self.load_attr_callable_construction.constructions
        index = next(
            index
            for index, item in enumerate(constructions)
            if item.target_opcode == rule.name
        )
        construction = constructions[index]
        changed_construction = replace(
            construction,
            cache_bindings=(
                replace(construction.cache_bindings[0], offset=99),
                *construction.cache_bindings[1:],
            ),
        )
        changed_constructions = list(constructions)
        changed_constructions[index] = changed_construction
        with self.assertRaisesRegex(ValueError, "writer/reader join changed"):
            load_attr_callable_construction_evidence(
                rule,
                replace(
                    self.load_attr_callable_construction,
                    constructions=tuple(changed_constructions),
                ),
                self.load_attr_invalidation,
            )

        function_invalidation = self.load_attr_invalidation.function_invalidation
        with self.assertRaisesRegex(ValueError, "function invalidation"):
            load_attr_callable_construction_evidence(
                rule,
                self.load_attr_callable_construction,
                replace(
                    self.load_attr_invalidation,
                    function_invalidation=replace(
                        function_invalidation, mutators=()
                    ),
                ),
            )

    def test_callable_load_attr_guard_action_and_contract_mutations_fail_closed(self) -> None:
        rule = self.load_attr_callable_rules[
            "LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN"
        ]
        evidence = self.load_attr_callable_evidence[rule.name]
        version_guard = replace(
            rule.guards[2],
            condition="f -> func_version == func_version",
        )
        action = replace(
            rule.fast_action,
            body=rule.fast_action.body.replace(
                "_PyFrame_PushUnchecked", "MUTATED_FRAME_PUSH"
            ),
        )
        for changed in (
            replace(
                rule,
                guards=rule.guards[:2] + (version_guard,) + rule.guards[3:],
            ),
            replace(rule, fast_action=action),
        ):
            with self.subTest(changed=changed):
                self.assertEqual(
                    match_rule(
                        changed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )

        missing_contract = replace(
            rule,
            fast_action=replace(rule.fast_action, trusted_contract=""),
        )
        self.assertEqual(
            match_rule(
                missing_contract, construction_evidence=evidence
            ).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(
            missing_contract, construction_evidence=evidence
        )
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_method_load_attr_variants_share_template_and_shadow(self) -> None:
        kinds = {
            "LOAD_ATTR_METHOD_WITH_VALUES": "MethodWithValuesTypeVersionOnly",
            "LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES": (
                "NondescriptorWithValuesTypeVersionOnly"
            ),
            "LOAD_ATTR_METHOD_NO_DICT": "MethodNoDict",
            "LOAD_ATTR_NONDESCRIPTOR_NO_DICT": "NondescriptorNoDict",
            "LOAD_ATTR_METHOD_LAZY_DICT": "MethodLazyDict",
        }
        for name, rule in self.load_attr_method_rules.items():
            with self.subTest(name=name):
                evidence = self.load_attr_method_evidence[name]
                result = match_rule(rule, construction_evidence=evidence)
                self.assertEqual(result.status, MatchStatus.UNIQUE)
                self.assertEqual(
                    result.selected_template,
                    "load-attr.method-descriptor-cache.v1",
                )
                self.assertEqual(
                    dict(result.bindings)["load_attr_method_kind"],
                    kinds[name],
                )
                plan = build_proof_plan(
                    rule, construction_evidence=evidence
                )
                self.assertEqual(plan.trust_status, TrustStatus.CONTRACTS_USED)
                self.assert_semantic_contract_bundle(plan)
                artifact = artifact_for_plan(plan)
                self.assertIsNotNone(artifact)
                assert artifact is not None
                self.assertEqual(
                    artifact.kernel_artifact,
                    "sequential/cpython_load_attr/LoadAttrCRISProof.vo",
                )
                self.assert_shadow_parity(
                    instantiate_rocq(
                        rule,
                        installation_report=self.installations,
                        construction_evidence=evidence,
                    ),
                    generate_legacy_rocq(rule, self.installations),
                )

    def test_method_load_attr_opcode_and_uops_are_alpha_invariant(self) -> None:
        for name, rule in self.load_attr_method_rules.items():
            with self.subTest(name=name):
                evidence = self.load_attr_method_evidence[name]
                mapping = {
                    part.name: f"_RENAMED_METHOD_ATTR_{index}"
                    for index, part in enumerate(rule.parts)
                    if isinstance(part, UopPart)
                }
                renamed = replace(
                    rule,
                    name=f"RENAMED_{name}",
                    opcode=65517,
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
                        replace(item, uop=mapping[item.uop])
                        for item in rule.exits
                    ),
                    fast_action=replace(
                        rule.fast_action,
                        uop=mapping[rule.fast_action.uop],
                        trusted_contract=(
                            f"trusted:uop:{mapping[rule.fast_action.uop]}"
                        ),
                    ),
                )
                self.assertEqual(
                    normalize_rule(
                        rule, construction_evidence=evidence
                    ).fingerprint(),
                    normalize_rule(
                        renamed, construction_evidence=evidence
                    ).fingerprint(),
                )
                self.assertEqual(
                    match_rule(
                        renamed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNIQUE,
                )
                generated = instantiate_rocq(
                    renamed, construction_evidence=evidence
                )
                self.assertIn(
                    f'Definition opcode_name : string := "{renamed.name}".',
                    generated,
                )

    def test_method_load_attr_evidence_mutations_fail_closed(self) -> None:
        rule = self.load_attr_method_rules["LOAD_ATTR_METHOD_WITH_VALUES"]
        evidence = self.load_attr_method_evidence[rule.name]
        self.assertEqual(match_rule(rule).status, MatchStatus.UNSUPPORTED)
        for changed in (
            replace(evidence, producer_consumer_protocol="unjoined-cache"),
            replace(evidence, stability_protocol="type-version-only"),
            replace(evidence, execution_protocol="descriptor-without-routing"),
            replace(evidence, generic_operation=None),
        ):
            with self.subTest(changed=changed):
                self.assertEqual(
                    match_rule(
                        rule, construction_evidence=changed
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )

        constructions = self.load_attr_method_construction.constructions
        index = next(
            index
            for index, item in enumerate(constructions)
            if item.target_opcode == rule.name
        )
        item = constructions[index]
        changed_item = replace(
            item,
            cache_bindings=(
                replace(item.cache_bindings[0], offset=99),
                *item.cache_bindings[1:],
            ),
        )
        changed = list(constructions)
        changed[index] = changed_item
        with self.assertRaisesRegex(ValueError, "writer/reader join changed"):
            load_attr_method_construction_evidence(
                rule,
                replace(
                    self.load_attr_method_construction,
                    constructions=tuple(changed),
                ),
                self.load_attr_invalidation,
            )

        type_invalidation = self.load_attr_invalidation.type_invalidation
        with self.assertRaisesRegex(ValueError, "type invalidation"):
            load_attr_method_construction_evidence(
                rule,
                self.load_attr_method_construction,
                replace(
                    self.load_attr_invalidation,
                    type_invalidation=replace(
                        type_invalidation, recursive_calls=()
                    ),
                ),
            )

    def test_method_load_attr_guard_action_and_contract_mutations_fail_closed(self) -> None:
        rule = self.load_attr_method_rules["LOAD_ATTR_METHOD_LAZY_DICT"]
        evidence = self.load_attr_method_evidence[rule.name]
        changed_guard = replace(
            rule.guards[1], condition="dict == NULL"
        )
        changed_action = replace(
            rule.fast_action,
            body=rule.fast_action.body.replace(
                "Py_TPFLAGS_METHOD_DESCRIPTOR", "MUTATED_DESCRIPTOR_FLAG"
            ),
        )
        for changed in (
            replace(rule, guards=(rule.guards[0], changed_guard)),
            replace(rule, fast_action=changed_action),
        ):
            with self.subTest(changed=changed):
                self.assertEqual(
                    match_rule(
                        changed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )

        missing_contract = replace(
            rule,
            fast_action=replace(rule.fast_action, trusted_contract=""),
        )
        self.assertEqual(
            match_rule(
                missing_contract, construction_evidence=evidence
            ).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(
            missing_contract, construction_evidence=evidence
        )
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_class_load_attr_variants_share_template_and_shadow(self) -> None:
        kinds = {
            "LOAD_ATTR_CLASS": "ClassImmutableMetaclass",
            "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK": "ClassWithMetaclassCheck",
        }
        for name, rule in self.load_attr_class_rules.items():
            with self.subTest(name=name):
                evidence = self.load_attr_class_evidence[name]
                result = match_rule(rule, construction_evidence=evidence)
                self.assertEqual(result.status, MatchStatus.UNIQUE)
                self.assertEqual(
                    result.selected_template,
                    "load-attr.class-descriptor-cache.v1",
                )
                self.assertEqual(
                    dict(result.bindings)["load_attr_class_kind"], kinds[name]
                )
                plan = build_proof_plan(
                    rule, construction_evidence=evidence
                )
                self.assertEqual(plan.trust_status, TrustStatus.CONTRACTS_USED)
                self.assert_source_frontier_contracts(plan, evidence)
                artifact = artifact_for_plan(plan)
                self.assertIsNotNone(artifact)
                assert artifact is not None
                self.assertEqual(
                    artifact.kernel_artifact,
                    "sequential/cpython_load_attr/LoadAttrCRISProof.vo",
                )
                self.assert_shadow_parity(
                    instantiate_rocq(
                        rule,
                        installation_report=self.installations,
                        construction_evidence=evidence,
                    ),
                    generate_legacy_rocq(rule, self.installations),
                )

    def test_class_load_attr_opcode_and_uops_are_alpha_invariant(self) -> None:
        for name, rule in self.load_attr_class_rules.items():
            with self.subTest(name=name):
                evidence = self.load_attr_class_evidence[name]
                mapping = {
                    part.name: f"_RENAMED_CLASS_ATTR_{index}"
                    for index, part in enumerate(rule.parts)
                    if isinstance(part, UopPart)
                }
                renamed_name = f"RENAMED_{name}"
                action_uop = (
                    f"macro:{renamed_name}"
                    if rule.fast_action.kind == "macro"
                    else mapping[rule.fast_action.uop]
                )
                action_contract = (
                    f"trusted:macro:{renamed_name}"
                    if rule.fast_action.kind == "macro"
                    else f"trusted:uop:{action_uop}"
                )
                renamed = replace(
                    rule,
                    name=renamed_name,
                    opcode=65516,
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
                        replace(item, uop=mapping[item.uop])
                        for item in rule.exits
                    ),
                    fast_action=replace(
                        rule.fast_action,
                        uop=action_uop,
                        trusted_contract=action_contract,
                    ),
                )
                self.assertEqual(
                    normalize_rule(
                        rule, construction_evidence=evidence
                    ).fingerprint(),
                    normalize_rule(
                        renamed, construction_evidence=evidence
                    ).fingerprint(),
                )
                self.assertEqual(
                    match_rule(
                        renamed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNIQUE,
                )
                generated = instantiate_rocq(
                    renamed, construction_evidence=evidence
                )
                self.assertIn(
                    f'Definition opcode_name : string := "{renamed_name}".',
                    generated,
                )

    def test_class_load_attr_evidence_mutations_fail_closed(self) -> None:
        rule = self.load_attr_class_rules["LOAD_ATTR_CLASS"]
        evidence = self.load_attr_class_evidence[rule.name]
        self.assertEqual(match_rule(rule).status, MatchStatus.UNSUPPORTED)
        for changed in (
            replace(evidence, producer_consumer_protocol="unjoined-cache"),
            replace(evidence, stability_protocol="class-version-only"),
            replace(evidence, execution_protocol="class-check-without-version"),
            replace(evidence, generic_operation=None),
        ):
            with self.subTest(changed=changed):
                self.assertEqual(
                    match_rule(
                        rule, construction_evidence=changed
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )

        constructions = self.load_attr_class_construction.constructions
        index = next(
            index
            for index, item in enumerate(constructions)
            if item.target_opcode == rule.name
        )
        item = constructions[index]
        changed_item = replace(
            item,
            cache_bindings=(
                replace(item.cache_bindings[0], offset=99),
                *item.cache_bindings[1:],
            ),
        )
        changed = list(constructions)
        changed[index] = changed_item
        with self.assertRaisesRegex(ValueError, "writer/reader join changed"):
            load_attr_class_construction_evidence(
                rule,
                replace(
                    self.load_attr_class_construction,
                    constructions=tuple(changed),
                ),
                self.load_attr_invalidation,
            )

        type_invalidation = self.load_attr_invalidation.type_invalidation
        with self.assertRaisesRegex(ValueError, "type invalidation"):
            load_attr_class_construction_evidence(
                rule,
                self.load_attr_class_construction,
                replace(
                    self.load_attr_invalidation,
                    type_invalidation=replace(
                        type_invalidation, recursive_calls=()
                    ),
                ),
            )

    def test_class_load_attr_guard_action_and_contract_mutations_fail_closed(self) -> None:
        rule = self.load_attr_class_rules[
            "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK"
        ]
        evidence = self.load_attr_class_evidence[rule.name]
        changed_guard = replace(
            rule.guards[0],
            condition="FT_ATOMIC_LOAD_UINT_RELAXED ( tp -> tp_version_tag ) "
            "== type_version",
        )
        changed_action = replace(
            rule.fast_action,
            body=rule.fast_action.body.replace("descr != NULL", "descr == NULL"),
        )
        for changed in (
            replace(rule, guards=(changed_guard, *rule.guards[1:])),
            replace(rule, fast_action=changed_action),
        ):
            with self.subTest(changed=changed):
                self.assertEqual(
                    match_rule(
                        changed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )

        missing_contract = replace(
            rule,
            fast_action=replace(rule.fast_action, trusted_contract=""),
        )
        self.assertEqual(
            match_rule(
                missing_contract, construction_evidence=evidence
            ).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(
            missing_contract, construction_evidence=evidence
        )
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_call_frame_guards_have_structural_semantic_kinds(self) -> None:
        expected = {
            "CALL_PY_EXACT_ARGS": (
                "no-pep523-hook",
                "exact-python-function",
                "function-version-match",
                "exact-positional-arity",
                "stack-space",
                "recursion-budget",
            ),
            "CALL_BOUND_METHOD_EXACT_ARGS": (
                "no-pep523-hook",
                "null-self-sentinel",
                "exact-bound-method",
                "exact-python-function",
                "function-version-match",
                "exact-positional-arity",
                "stack-space",
                "recursion-budget",
            ),
            "CALL_PY_GENERAL": (
                "no-pep523-hook",
                "exact-python-function",
                "function-version-match",
                "recursion-budget",
            ),
            "CALL_BOUND_METHOD_GENERAL": (
                "no-pep523-hook",
                "exact-bound-method",
                "exact-python-function",
                "function-version-match",
                "null-self-sentinel",
                "recursion-budget",
            ),
        }
        for name, semantic_kinds in expected.items():
            with self.subTest(name=name):
                rule = extract_from_session(self.session, name)
                normalized = normalize_rule(rule)
                self.assertEqual(
                    tuple(guard.semantic_kind for guard in normalized.guards),
                    semantic_kinds,
                )

        extended = normalize_rule(
            extract_from_session(self.session, "CALL_EX_PY")
        )
        self.assertEqual(
            tuple(guard.semantic_kind for guard in extended.guards),
            (
                "no-pep523-hook",
                "exact-python-function",
                "default-python-vectorcall",
                "recursion-budget",
            ),
        )

    def test_call_frame_variants_share_template_and_shadow(self) -> None:
        kinds = {
            "CALL_PY_EXACT_ARGS": "DirectExact",
            "CALL_BOUND_METHOD_EXACT_ARGS": "BoundExact",
            "CALL_PY_GENERAL": "DirectGeneral",
            "CALL_BOUND_METHOD_GENERAL": "BoundGeneral",
        }
        for name, rule in self.call_frame_rules.items():
            with self.subTest(name=name):
                evidence = self.call_frame_evidence[name]
                result = match_rule(rule, construction_evidence=evidence)
                self.assertEqual(result.status, MatchStatus.UNIQUE)
                self.assertEqual(
                    result.selected_template,
                    "call.python-function-frame-entry.v1",
                )
                self.assertEqual(
                    dict(result.bindings)["call_frame_kind"], kinds[name]
                )
                plan = build_proof_plan(
                    rule, construction_evidence=evidence
                )
                self.assertEqual(plan.trust_status, TrustStatus.CONTRACTS_USED)
                self.assert_source_frontier_contracts(plan, evidence)
                artifact = artifact_for_plan(plan)
                self.assertIsNotNone(artifact)
                assert artifact is not None
                self.assertEqual(
                    artifact.kernel_artifact,
                    artifact.generated_rocq.removesuffix(".v") + ".vo",
                )
                self.assert_shadow_parity(
                    instantiate_rocq(
                        rule,
                        installation_report=self.installations,
                        construction_evidence=evidence,
                    ),
                    generate_legacy_rocq(rule, self.installations),
                )

    def test_call_frame_opcode_and_uops_are_alpha_invariant(self) -> None:
        for name, rule in self.call_frame_rules.items():
            with self.subTest(name=name):
                evidence = self.call_frame_evidence[name]
                mapping = {
                    part.name: f"_RENAMED_CALL_{index}"
                    for index, part in enumerate(rule.parts)
                    if isinstance(part, UopPart)
                }
                renamed_name = f"RENAMED_{name}"
                action_uop = f"macro:{renamed_name}"
                renamed = replace(
                    rule,
                    name=renamed_name,
                    opcode=65514,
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
                        replace(item, uop=mapping[item.uop])
                        for item in rule.exits
                    ),
                    runtime_effects=tuple(
                        replace(effect, uop=mapping[effect.uop])
                        for effect in rule.runtime_effects
                    ),
                    fast_action=replace(
                        rule.fast_action,
                        uop=action_uop,
                        trusted_contract=f"trusted:macro:{renamed_name}",
                    ),
                )
                result = match_rule(
                    renamed, construction_evidence=evidence
                )
                self.assertEqual(result.status, MatchStatus.UNIQUE)
                original_plan = build_proof_plan(
                    rule, construction_evidence=evidence
                )
                renamed_plan = build_proof_plan(
                    renamed, construction_evidence=evidence
                )
                self.assertEqual(
                    artifact_for_plan(original_plan),
                    artifact_for_plan(renamed_plan),
                )
                generated = instantiate_rocq(
                    renamed,
                    installation_report=self.installations,
                    construction_evidence=evidence,
                )
                self.assertIn(renamed_name, generated)

    def test_call_frame_evidence_mutations_fail_closed(self) -> None:
        rule = self.call_frame_rules["CALL_PY_EXACT_ARGS"]
        evidence = self.call_frame_evidence[rule.name]
        mutations = (
            replace(evidence, installation_invariant="unchecked-dispatch"),
            replace(evidence, producer_consumer_protocol="wrong-cache-width"),
            replace(evidence, stability_protocol="no-function-invalidation"),
            replace(evidence, execution_protocol="unchecked-frame-effects"),
        )
        for changed in mutations:
            with self.subTest(changed=changed):
                self.assertEqual(
                    match_rule(
                        rule, construction_evidence=changed
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )

        missing_contracts = replace(evidence, remaining_contracts=())
        plan = build_proof_plan(
            rule, construction_evidence=missing_contracts
        )
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_call_frame_guard_action_effect_and_contract_mutations_fail_closed(
        self,
    ) -> None:
        rule = self.call_frame_rules["CALL_PY_GENERAL"]
        evidence = self.call_frame_evidence[rule.name]
        recursion_index = next(
            index
            for index, guard in enumerate(rule.guards)
            if "py_recursion_remaining" in guard.condition
        )
        changed_guard = replace(
            rule.guards[recursion_index],
            condition="tstate -> py_recursion_remaining <= 0",
        )
        changed_action = replace(
            rule.fast_action,
            body=rule.fast_action.body.replace(
                "tstate -> py_recursion_remaining --", ""
            ),
        )
        changed_effect = replace(
            rule.runtime_effects[0], classification="allocation_failure"
        )
        for changed in (
            replace(
                rule,
                guards=(
                    rule.guards[:recursion_index]
                    + (changed_guard,)
                    + rule.guards[recursion_index + 1 :]
                ),
            ),
            replace(rule, fast_action=changed_action),
            replace(rule, runtime_effects=(changed_effect,)),
        ):
            with self.subTest(changed=changed):
                self.assertEqual(
                    match_rule(
                        changed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )

        missing_contract = replace(
            rule,
            fast_action=replace(rule.fast_action, trusted_contract=""),
        )
        self.assertEqual(
            match_rule(
                missing_contract, construction_evidence=evidence
            ).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(
            missing_contract, construction_evidence=evidence
        )
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_extended_call_variants_share_structural_pipeline(
        self,
    ) -> None:
        expected = {
            "CALL_KW_PY": (
                "call.keyword-python-frame-entry.v1",
                ProofClaimKind.REFINEMENT,
                "KeywordDirectPython",
            ),
            "CALL_KW_BOUND_METHOD": (
                "call.keyword-python-frame-entry.v1",
                ProofClaimKind.REFINEMENT,
                "KeywordBoundPython",
            ),
            "CALL_EX_PY": (
                "call.extended-python-frame-entry.v1",
                ProofClaimKind.REFINEMENT,
                "ExtendedPythonGuarded",
            ),
            "CALL_KW_NON_PY": (
                "call.keyword-non-python-vectorcall.v1",
                ProofClaimKind.REFINEMENT,
                "KeywordNonPython",
            ),
            "CALL_EX_NON_PY_GENERAL": (
                "call.extended-non-python-direct.v1",
                ProofClaimKind.REFINEMENT,
                "ExtendedNonPython",
            ),
        }
        for name, rule in self.call_extended_rules.items():
            with self.subTest(name=name):
                evidence = self.call_extended_evidence[name]
                result = match_rule(rule, construction_evidence=evidence)
                template_id, claim_kind, kind = expected[name]
                self.assertEqual(result.status, MatchStatus.UNIQUE)
                self.assertEqual(result.selected_template, template_id)
                self.assertEqual(
                    dict(result.bindings)["call_extended_kind"], kind
                )
                plan = build_proof_plan(
                    rule, construction_evidence=evidence
                )
                self.assertIs(plan.claim_kind, claim_kind)
                self.assertEqual(plan.trust_status, TrustStatus.CONTRACTS_USED)
                self.assert_semantic_contract_bundle(plan)
                artifact = artifact_for_plan(plan)
                self.assertIsNotNone(artifact)
                generated = instantiate_rocq(
                    rule,
                    installation_report=self.installations,
                    construction_evidence=evidence,
                )
                if claim_kind is ProofClaimKind.REFINEMENT:
                    self.assertEqual(
                        plan.extraction_adapter_id,
                        "effect-ir.semantic-atoms.v1",
                    )
                    self.assertIsNotNone(plan.automatic_adapter)
                    self.assertIn(
                        "Definition extracted_goal_directed_composition :=",
                        generated,
                    )
                    self.assertIsNone(plan.failure_state_predicate)
                else:
                    self.assertIn("extracted_failure_region", generated)
                    self.assertIn("bug_classification : bool := false", generated)
                    self.assertIsNotNone(plan.failure_state_predicate)
                    self.assertIsNotNone(plan.failure_generic_observation)
                    self.assertIsNotNone(plan.failure_specialized_observation)

    def test_current_call_ex_py_recursion_guard_is_positive(self) -> None:
        source = self.call_extended_rules["CALL_EX_PY"]
        evidence = self.call_extended_evidence[source.name]
        self.assertTrue(
            any(
                guard.semantic_kind == "recursion-budget"
                for guard in normalize_rule(
                    source, construction_evidence=evidence
                ).guards
            )
        )
        match = match_rule(source, construction_evidence=evidence)
        self.assertEqual(match.status, MatchStatus.UNIQUE)
        self.assertEqual(
            match.selected_template,
            "call.extended-python-frame-entry.v1",
        )
        self.assertEqual(
            dict(match.bindings)["call_extended_kind"],
            "ExtendedPythonGuarded",
        )
        plan = build_proof_plan(source, construction_evidence=evidence)
        self.assertIs(plan.claim_kind, ProofClaimKind.REFINEMENT)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACTS_USED)
        artifact = artifact_for_plan(plan)
        self.assertIsNotNone(artifact)
        assert artifact is not None
        self.assertEqual(
            artifact.generated_rocq,
            "sequential/cpython_call/generated/CallExPyExtracted.v",
        )
        self.assertEqual(
            artifact.kernel_artifact,
            "sequential/cpython_call/generated/CallExPyExtracted.vo",
        )
        generated = instantiate_rocq(
            source,
            installation_report=self.installations,
            construction_evidence=evidence,
        )
        self.assertIn("Module CallExPyExtracted", generated)
        self.assertIn("source_call_ex_py_refinement", generated)
        self.assertIn("extracted_proof_obligations", generated)
        self.assertIn(
            "extracted_conditional_contextual_refinement", generated
        )
        self.assertNotIn("extracted_failure_region", generated)

    def test_non_python_general_call_uses_structural_pipeline(self) -> None:
        rule = self.call_non_python_rules["CALL_NON_PY_GENERAL"]
        evidence = self.call_non_python_evidence[rule.name]
        result = match_rule(rule, construction_evidence=evidence)
        self.assertEqual(result.status, MatchStatus.UNIQUE)
        self.assertEqual(
            result.selected_template,
            "call.non-python-general-vectorcall.v1",
        )
        self.assertEqual(
            dict(result.bindings)["call_non_python_kind"],
            "GeneralVectorcall",
        )
        plan = build_proof_plan(rule, construction_evidence=evidence)
        self.assertIs(plan.claim_kind, ProofClaimKind.REFINEMENT)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACTS_USED)
        self.assert_semantic_contract_bundle(plan)
        self.assertIsNotNone(artifact_for_plan(plan))
        generated = instantiate_rocq(
            rule,
            installation_report=self.installations,
            construction_evidence=evidence,
        )
        self.assert_shadow_parity(generated, generate_legacy_rocq(rule, self.installations))

    def test_non_python_general_call_is_alpha_invariant(self) -> None:
        rule = self.call_non_python_rules["CALL_NON_PY_GENERAL"]
        evidence = self.call_non_python_evidence[rule.name]
        mapping = {
            part.name: f"_RENAMED_NON_PY_{index}"
            for index, part in enumerate(rule.parts)
            if isinstance(part, UopPart)
        }
        action_uop = mapping[rule.fast_action.uop]
        renamed = replace(
            rule,
            name="RENAMED_NON_PY_GENERAL",
            opcode=65489,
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
                replace(item, uop=mapping[item.uop])
                for item in rule.exits
            ),
            runtime_effects=tuple(
                replace(effect, uop=mapping[effect.uop])
                for effect in rule.runtime_effects
            ),
            fast_action=replace(
                rule.fast_action,
                uop=action_uop,
                trusted_contract=f"trusted:uop:{action_uop}",
            ),
        )
        self.assertEqual(
            normalize_rule(rule, construction_evidence=evidence).fingerprint(),
            normalize_rule(renamed, construction_evidence=evidence).fingerprint(),
        )
        result = match_rule(renamed, construction_evidence=evidence)
        self.assertEqual(result.status, MatchStatus.UNIQUE)
        original_plan = build_proof_plan(rule, construction_evidence=evidence)
        renamed_plan = build_proof_plan(renamed, construction_evidence=evidence)
        self.assertEqual(
            artifact_for_plan(original_plan), artifact_for_plan(renamed_plan)
        )
        generated = instantiate_rocq(
            renamed,
            installation_report=self.installations,
            construction_evidence=evidence,
        )
        self.assertIn("RENAMED_NON_PY_GENERAL", generated)

    def test_non_python_general_call_mutations_fail_closed(self) -> None:
        rule = self.call_non_python_rules["CALL_NON_PY_GENERAL"]
        evidence = self.call_non_python_evidence[rule.name]
        evidence_mutations = (
            replace(evidence, installation_invariant="unchecked-fallback"),
            replace(evidence, execution_protocol="missing-periodic-effect"),
        )
        for changed in evidence_mutations:
            with self.subTest(changed=changed):
                self.assertEqual(
                    match_rule(rule, construction_evidence=changed).status,
                    MatchStatus.UNSUPPORTED,
                )

        changed_guard = replace(
            rule.guards[0],
            condition="! PyFunction_Check ( callable_o )",
        )
        changed_action = replace(
            rule.fast_action,
            body=rule.fast_action.body.replace(
                "_Py_VectorCall_StackRefSteal", "MUTATED_VECTORCALL"
            ),
        )
        for changed in (
            replace(rule, guards=(changed_guard,) + rule.guards[1:]),
            replace(rule, fast_action=changed_action),
            replace(rule, runtime_effects=rule.runtime_effects[:-1]),
        ):
            with self.subTest(changed=changed):
                self.assertEqual(
                    match_rule(changed, construction_evidence=evidence).status,
                    MatchStatus.UNSUPPORTED,
                )

        missing_contract = replace(
            rule,
            fast_action=replace(rule.fast_action, trusted_contract=""),
        )
        self.assertEqual(
            match_rule(
                missing_contract, construction_evidence=evidence
            ).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(
            missing_contract, construction_evidence=evidence
        )
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_builtin_fast_calls_use_one_structural_template(self) -> None:
        kinds = {
            "CALL_BUILTIN_FAST": "BuiltinFast",
            "CALL_BUILTIN_FAST_WITH_KEYWORDS": "BuiltinFastWithKeywords",
            "CALL_BUILTIN_O": "BuiltinO",
        }
        variants = {
            "CALL_BUILTIN_FAST": "builtin-fastcall",
            "CALL_BUILTIN_FAST_WITH_KEYWORDS": (
                "builtin-fastcall-keywords"
            ),
            "CALL_BUILTIN_O": "builtin-o",
        }
        for name, rule in self.call_builtin_rules.items():
            with self.subTest(name=name):
                evidence = self.call_builtin_evidence[name]
                result = match_rule(rule, construction_evidence=evidence)
                self.assertEqual(result.status, MatchStatus.UNIQUE)
                self.assertEqual(
                    result.selected_template,
                    "call.exact-cfunction-fastcall.v1",
                )
                bindings = dict(result.bindings)
                self.assertEqual(bindings["call_builtin_kind"], kinds[name])
                self.assertEqual(
                    bindings["call_builtin_variant"], variants[name]
                )
                plan = build_proof_plan(
                    rule, construction_evidence=evidence
                )
                self.assertIs(plan.claim_kind, ProofClaimKind.REFINEMENT)
                self.assertEqual(
                    plan.trust_status, TrustStatus.CONTRACTS_USED
                )
                self.assert_source_frontier_contracts(plan, evidence)
                artifact = artifact_for_plan(plan)
                self.assertIsNotNone(artifact)
                assert artifact is not None
                self.assertEqual(
                    artifact.kernel_artifact,
                    artifact.generated_rocq.removesuffix(".v") + ".vo",
                )
                generated = instantiate_rocq(
                    rule,
                    installation_report=self.installations,
                    construction_evidence=evidence,
                )
                if name == "CALL_BUILTIN_O":
                    self.assertIn("CallBuiltinFast.", generated)
                    self.assertIn("CPythonCallBuiltinFast", generated)
                    self.assertNotIn("CallFixedPurpose", generated)
                else:
                    self.assert_shadow_parity(
                        generated,
                        generate_legacy_rocq(rule, self.installations),
                    )

    def test_builtin_fast_calls_are_alpha_invariant(self) -> None:
        for name, rule in self.call_builtin_rules.items():
            with self.subTest(name=name):
                evidence = self.call_builtin_evidence[name]
                mapping = {
                    part.name: f"_RENAMED_BUILTIN_{index}"
                    for index, part in enumerate(rule.parts)
                    if isinstance(part, UopPart)
                }
                action_uop = mapping[rule.fast_action.uop]
                renamed_name = f"RENAMED_{name}"
                renamed = replace(
                    rule,
                    name=renamed_name,
                    opcode=65488,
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
                        replace(item, uop=mapping[item.uop])
                        for item in rule.exits
                    ),
                    runtime_effects=tuple(
                        replace(effect, uop=mapping[effect.uop])
                        for effect in rule.runtime_effects
                    ),
                    fast_action=replace(
                        rule.fast_action,
                        uop=action_uop,
                        trusted_contract=f"trusted:uop:{action_uop}",
                    ),
                )
                self.assertEqual(
                    normalize_rule(
                        rule, construction_evidence=evidence
                    ).fingerprint(),
                    normalize_rule(
                        renamed, construction_evidence=evidence
                    ).fingerprint(),
                )
                self.assertEqual(
                    match_rule(
                        renamed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNIQUE,
                )
                self.assertEqual(
                    artifact_for_plan(
                        build_proof_plan(
                            rule, construction_evidence=evidence
                        )
                    ),
                    artifact_for_plan(
                        build_proof_plan(
                            renamed, construction_evidence=evidence
                        )
                    ),
                )
                generated = instantiate_rocq(
                    renamed,
                    installation_report=self.installations,
                    construction_evidence=evidence,
                )
                self.assertIn(renamed_name, generated)

    def test_builtin_fast_evidence_mutations_fail_closed(self) -> None:
        rule = self.call_builtin_rules["CALL_BUILTIN_FAST"]
        report = self.call_construction
        changed_execution = replace(
            report.builtin_execution.fast,
            source_line=report.builtin_execution.fast.source_line + 1,
        )
        changed_report = replace(
            report,
            builtin_execution=replace(
                report.builtin_execution, fast=changed_execution
            ),
        )
        with self.assertRaisesRegex(ValueError, "execution evidence changed"):
            call_builtin_construction_evidence(rule, changed_report)

        changed_installation = replace(
            report.builtin_installation.fast,
            switch_cases=("METH_NOARGS",),
        )
        changed_report = replace(
            report,
            builtin_installation=replace(
                report.builtin_installation, fast=changed_installation
            ),
        )
        with self.assertRaisesRegex(ValueError, "calling convention"):
            call_builtin_construction_evidence(rule, changed_report)

        evidence = self.call_builtin_evidence[rule.name]
        for changed in (
            replace(evidence, installation_invariant="unchecked-selector"),
            replace(evidence, execution_protocol="missing-cleanup"),
        ):
            with self.subTest(changed=changed):
                self.assertEqual(
                    match_rule(
                        rule, construction_evidence=changed
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )

    def test_builtin_fast_guard_action_effect_and_contract_mutations_fail_closed(
        self,
    ) -> None:
        rule = self.call_builtin_rules["CALL_BUILTIN_FAST"]
        evidence = self.call_builtin_evidence[rule.name]
        changed_guard = replace(
            rule.guards[1],
            condition=(
                "PyCFunction_GET_FLAGS ( callable_o ) != METH_NOARGS"
            ),
        )
        changed_action = replace(
            rule.fast_action,
            body=rule.fast_action.body.replace(
                "_Py_BuiltinCallFast_StackRef", "MUTATED_FASTCALL_HELPER"
            ),
        )
        changed_effect = replace(
            rule.runtime_effects[1], classification="signal_only"
        )
        for changed in (
            replace(
                rule,
                guards=(rule.guards[0], changed_guard),
            ),
            replace(rule, fast_action=changed_action),
            replace(
                rule,
                runtime_effects=(rule.runtime_effects[0], changed_effect),
            ),
        ):
            with self.subTest(changed=changed):
                self.assertEqual(
                    match_rule(
                        changed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )

        missing_contract = replace(
            rule,
            fast_action=replace(rule.fast_action, trusted_contract=""),
        )
        self.assertEqual(
            match_rule(
                missing_contract, construction_evidence=evidence
            ).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(
            missing_contract, construction_evidence=evidence
        )
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_method_descriptor_calls_use_one_structural_template(self) -> None:
        kinds = {
            "CALL_METHOD_DESCRIPTOR_FAST": "MethodDescriptorFast",
            "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS": (
                "MethodDescriptorFastWithKeywords"
            ),
            "CALL_METHOD_DESCRIPTOR_NOARGS": "MethodDescriptorNoArgs",
            "CALL_METHOD_DESCRIPTOR_O": "MethodDescriptorO",
        }
        variants = {
            "CALL_METHOD_DESCRIPTOR_FAST": "descriptor-fastcall",
            "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS": (
                "descriptor-fastcall-keywords"
            ),
            "CALL_METHOD_DESCRIPTOR_NOARGS": "descriptor-noargs",
            "CALL_METHOD_DESCRIPTOR_O": "descriptor-one-arg",
        }
        for name, rule in self.call_method_descriptor_rules.items():
            with self.subTest(name=name):
                evidence = self.call_method_descriptor_evidence[name]
                result = match_rule(rule, construction_evidence=evidence)
                self.assertEqual(result.status, MatchStatus.UNIQUE)
                self.assertEqual(
                    result.selected_template,
                    "call.exact-method-descriptor.v1",
                )
                bindings = dict(result.bindings)
                self.assertEqual(
                    bindings["call_method_descriptor_kind"], kinds[name]
                )
                self.assertEqual(
                    bindings["call_method_descriptor_variant"], variants[name]
                )
                plan = build_proof_plan(
                    rule, construction_evidence=evidence
                )
                self.assertIs(plan.claim_kind, ProofClaimKind.REFINEMENT)
                self.assertEqual(
                    plan.trust_status, TrustStatus.CONTRACTS_USED
                )
                self.assert_source_frontier_contracts(plan, evidence)
                artifact = artifact_for_plan(plan)
                self.assertIsNotNone(artifact)
                assert artifact is not None
                self.assertEqual(
                    artifact.kernel_artifact,
                    artifact.generated_rocq.removesuffix(".v") + ".vo",
                )
                self.assert_shadow_parity(
                    instantiate_rocq(
                        rule,
                        installation_report=self.installations,
                        construction_evidence=evidence,
                    ),
                    generate_legacy_rocq(rule, self.installations),
                )

    def test_method_descriptor_calls_are_alpha_invariant(self) -> None:
        for name, rule in self.call_method_descriptor_rules.items():
            with self.subTest(name=name):
                evidence = self.call_method_descriptor_evidence[name]
                mapping = {
                    part.name: f"_RENAMED_DESCRIPTOR_{index}"
                    for index, part in enumerate(rule.parts)
                    if isinstance(part, UopPart)
                }
                action_uop = mapping[rule.fast_action.uop]
                renamed_name = f"RENAMED_{name}"
                renamed = replace(
                    rule,
                    name=renamed_name,
                    opcode=65487,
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
                        replace(item, uop=mapping[item.uop])
                        for item in rule.exits
                    ),
                    runtime_effects=tuple(
                        replace(effect, uop=mapping[effect.uop])
                        for effect in rule.runtime_effects
                    ),
                    fast_action=replace(
                        rule.fast_action,
                        uop=action_uop,
                        trusted_contract=f"trusted:uop:{action_uop}",
                    ),
                )
                self.assertEqual(
                    normalize_rule(
                        rule, construction_evidence=evidence
                    ).fingerprint(),
                    normalize_rule(
                        renamed, construction_evidence=evidence
                    ).fingerprint(),
                )
                self.assertEqual(
                    match_rule(
                        renamed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNIQUE,
                )
                self.assertEqual(
                    artifact_for_plan(
                        build_proof_plan(
                            rule, construction_evidence=evidence
                        )
                    ),
                    artifact_for_plan(
                        build_proof_plan(
                            renamed, construction_evidence=evidence
                        )
                    ),
                )
                generated = instantiate_rocq(
                    renamed, construction_evidence=evidence
                )
                self.assertIn(renamed_name, generated)

    def test_method_descriptor_evidence_mutations_fail_closed(self) -> None:
        rule = self.call_method_descriptor_rules[
            "CALL_METHOD_DESCRIPTOR_FAST"
        ]
        report = self.call_construction
        changed_execution = replace(
            report.method_descriptor_execution.fast,
            source_line=(
                report.method_descriptor_execution.fast.source_line + 1
            ),
        )
        changed_report = replace(
            report,
            method_descriptor_execution=replace(
                report.method_descriptor_execution,
                fast=changed_execution,
            ),
        )
        with self.assertRaisesRegex(ValueError, "execution evidence changed"):
            call_method_descriptor_construction_evidence(rule, changed_report)

        changed_installation = replace(
            report.method_descriptor_installation.fast,
            switch_cases=("METH_NOARGS",),
        )
        changed_report = replace(
            report,
            method_descriptor_installation=replace(
                report.method_descriptor_installation,
                fast=changed_installation,
            ),
        )
        with self.assertRaisesRegex(ValueError, "helper does not match"):
            call_method_descriptor_construction_evidence(rule, changed_report)

        evidence = self.call_method_descriptor_evidence[rule.name]
        for changed in (
            replace(evidence, installation_invariant="unchecked-selector"),
            replace(evidence, execution_protocol="missing-receiver-guard"),
        ):
            with self.subTest(changed=changed):
                self.assertEqual(
                    match_rule(
                        rule, construction_evidence=changed
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )

    def test_method_descriptor_mutations_fail_closed(self) -> None:
        rule = self.call_method_descriptor_rules[
            "CALL_METHOD_DESCRIPTOR_NOARGS"
        ]
        evidence = self.call_method_descriptor_evidence[rule.name]
        changed_guard = replace(
            rule.guards[2], condition="total_args != 2"
        )
        changed_recursion = replace(
            rule.guards[4],
            condition="_Py_ReachedRecursionLimit_MUTATED ( tstate )",
        )
        changed_action = replace(
            rule.fast_action,
            body=rule.fast_action.body.replace(
                "_PyCFunction_TrampolineCall ( cfunc , self , NULL )",
                "MUTATED_DESCRIPTOR_HELPER",
            ),
        )
        changed_effect = replace(
            rule.runtime_effects[1], classification="signal_only"
        )
        for changed in (
            replace(
                rule,
                guards=(
                    rule.guards[0],
                    rule.guards[1],
                    changed_guard,
                    rule.guards[3],
                    rule.guards[4],
                ),
            ),
            replace(
                rule,
                guards=rule.guards[:4] + (changed_recursion,),
            ),
            replace(rule, fast_action=changed_action),
            replace(
                rule,
                runtime_effects=(rule.runtime_effects[0], changed_effect),
            ),
        ):
            with self.subTest(changed=changed):
                self.assertEqual(
                    match_rule(
                        changed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )

        missing_contract = replace(
            rule,
            fast_action=replace(rule.fast_action, trusted_contract=""),
        )
        self.assertEqual(
            match_rule(
                missing_contract, construction_evidence=evidence
            ).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(
            missing_contract, construction_evidence=evidence
        )
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_fixed_purpose_calls_use_structural_templates(self) -> None:
        expected = {
            "CALL_TYPE_1": (
                "call.exact-builtin-class-one-arg.v1",
                "builtin-class-type-one",
                "CallTypeOne",
            ),
            "CALL_STR_1": (
                "call.exact-builtin-class-one-arg.v1",
                "builtin-class-str-one",
                "CallStrOne",
            ),
            "CALL_TUPLE_1": (
                "call.exact-builtin-class-one-arg.v1",
                "builtin-class-tuple-one",
                "CallTupleOne",
            ),
            "CALL_LEN": (
                "call.fixed-purpose-native-one-arg.v1",
                "fixed-len-one",
                "CallLen",
            ),
        }
        for name, rule in self.call_fixed_purpose_rules.items():
            with self.subTest(name=name):
                template_id, variant, kind = expected[name]
                evidence = self.call_fixed_purpose_evidence[name]
                result = match_rule(rule, construction_evidence=evidence)
                self.assertEqual(result.status, MatchStatus.UNIQUE)
                self.assertEqual(result.selected_template, template_id)
                bindings = dict(result.bindings)
                self.assertEqual(
                    bindings["call_fixed_purpose_variant"], variant
                )
                self.assertEqual(bindings["call_fixed_purpose_kind"], kind)
                plan = build_proof_plan(
                    rule, construction_evidence=evidence
                )
                self.assertIs(plan.claim_kind, ProofClaimKind.REFINEMENT)
                self.assertEqual(
                    plan.trust_status, TrustStatus.CONTRACTS_USED
                )
                self.assert_semantic_contract_bundle(plan)
                artifact = artifact_for_plan(plan)
                self.assertIsNotNone(artifact)
                assert artifact is not None
                self.assertEqual(
                    artifact.kernel_artifact,
                    artifact.generated_rocq.removesuffix(".v") + ".vo",
                )
                self.assert_shadow_parity(
                    instantiate_rocq(
                        rule,
                        installation_report=self.installations,
                        construction_evidence=evidence,
                    ),
                    generate_legacy_rocq(rule, self.installations),
                )

    def test_fixed_purpose_calls_are_alpha_invariant(self) -> None:
        for name, rule in self.call_fixed_purpose_rules.items():
            with self.subTest(name=name):
                evidence = self.call_fixed_purpose_evidence[name]
                mapping = {
                    part.name: f"_RENAMED_FIXED_PURPOSE_{index}"
                    for index, part in enumerate(rule.parts)
                    if isinstance(part, UopPart)
                }
                action_uop = mapping[rule.fast_action.uop]
                renamed_name = f"RENAMED_{name}"
                renamed = replace(
                    rule,
                    name=renamed_name,
                    opcode=65486,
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
                        replace(item, uop=mapping[item.uop])
                        for item in rule.exits
                    ),
                    runtime_effects=tuple(
                        replace(effect, uop=mapping[effect.uop])
                        for effect in rule.runtime_effects
                    ),
                    fast_action=replace(
                        rule.fast_action,
                        uop=action_uop,
                        trusted_contract=f"trusted:uop:{action_uop}",
                    ),
                )
                self.assertEqual(
                    normalize_rule(
                        rule, construction_evidence=evidence
                    ).fingerprint(),
                    normalize_rule(
                        renamed, construction_evidence=evidence
                    ).fingerprint(),
                )
                self.assertEqual(
                    match_rule(
                        renamed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNIQUE,
                )
                self.assertEqual(
                    artifact_for_plan(
                        build_proof_plan(
                            rule, construction_evidence=evidence
                        )
                    ),
                    artifact_for_plan(
                        build_proof_plan(
                            renamed, construction_evidence=evidence
                        )
                    ),
                )
                self.assertIn(
                    renamed_name,
                    instantiate_rocq(
                        renamed, construction_evidence=evidence
                    ),
                )

    def test_fixed_purpose_evidence_mutations_fail_closed(self) -> None:
        report = self.call_construction
        type_rule = self.call_fixed_purpose_rules["CALL_TYPE_1"]
        changed_execution = replace(
            report.one_arg_execution.type_one,
            source_line=report.one_arg_execution.type_one.source_line + 1,
        )
        changed_report = replace(
            report,
            one_arg_execution=replace(
                report.one_arg_execution, type_one=changed_execution
            ),
        )
        with self.assertRaisesRegex(ValueError, "execution evidence changed"):
            call_fixed_purpose_construction_evidence(
                type_rule, changed_report
            )

        type_installation = report.one_arg_installation.type_one
        changed_installation = replace(
            type_installation,
            branch_facts=(
                type_installation.branch_facts[0],
                replace(
                    type_installation.branch_facts[1], branch_taken=False
                ),
                *type_installation.branch_facts[2:],
            ),
        )
        changed_report = replace(
            report,
            one_arg_installation=replace(
                report.one_arg_installation,
                type_one=changed_installation,
            ),
        )
        with self.assertRaisesRegex(ValueError, "installer route changed"):
            call_fixed_purpose_construction_evidence(
                type_rule, changed_report
            )

        len_rule = self.call_fixed_purpose_rules["CALL_LEN"]
        changed_fixed = replace(
            report.fixed_purpose_installation,
            function_nonnull_check=replace(
                report.fixed_purpose_installation.function_nonnull_check,
                failure_return="0",
            ),
        )
        changed_report = replace(
            report, fixed_purpose_installation=changed_fixed
        )
        with self.assertRaisesRegex(ValueError, "dominating check changed"):
            call_fixed_purpose_construction_evidence(
                len_rule, changed_report
            )

        for name in ("CALL_TYPE_1", "CALL_LEN"):
            rule = self.call_fixed_purpose_rules[name]
            evidence = self.call_fixed_purpose_evidence[name]
            for changed in (
                replace(evidence, installation_invariant="unchecked-route"),
                replace(evidence, execution_protocol="missing-direct-action"),
            ):
                with self.subTest(name=name, changed=changed):
                    self.assertEqual(
                        match_rule(
                            rule, construction_evidence=changed
                        ).status,
                        MatchStatus.UNSUPPORTED,
                    )

    def test_fixed_purpose_semantic_mutations_fail_closed(self) -> None:
        str_rule = self.call_fixed_purpose_rules["CALL_STR_1"]
        str_evidence = self.call_fixed_purpose_evidence[str_rule.name]
        changed_guard = replace(
            str_rule.guards[1],
            condition="callable_o != ( PyObject * ) & PyTuple_Type",
        )
        changed_action = replace(
            str_rule.fast_action,
            body=str_rule.fast_action.body.replace(
                "PyObject_Str ( arg_o )", "MUTATED_STR_HELPER ( arg_o )"
            ),
        )
        changed_effect = replace(
            str_rule.runtime_effects[1], classification="signal_only"
        )
        for changed in (
            replace(
                str_rule,
                guards=(str_rule.guards[0], changed_guard),
            ),
            replace(str_rule, fast_action=changed_action),
            replace(
                str_rule,
                runtime_effects=(
                    str_rule.runtime_effects[0], changed_effect
                ),
            ),
        ):
            with self.subTest(changed=changed):
                self.assertEqual(
                    match_rule(
                        changed, construction_evidence=str_evidence
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )

        builtin_rule = self.call_builtin_rules["CALL_BUILTIN_O"]
        builtin_evidence = self.call_builtin_evidence[
            builtin_rule.name
        ]
        changed_recursion = replace(
            builtin_rule.guards[3],
            condition="_Py_ReachedRecursionLimit_MUTATED ( tstate )",
        )
        self.assertEqual(
            match_rule(
                replace(
                    builtin_rule,
                    guards=builtin_rule.guards[:3] + (changed_recursion,),
                ),
                construction_evidence=builtin_evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )

        missing_contract = replace(
            str_rule,
            fast_action=replace(str_rule.fast_action, trusted_contract=""),
        )
        self.assertEqual(
            match_rule(
                missing_contract, construction_evidence=str_evidence
            ).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(
            missing_contract, construction_evidence=str_evidence
        )
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_observable_call_purpose_and_alloc_init_use_structural_templates(self) -> None:
        expected = {
            "CALL_BUILTIN_CLASS": ("observable-builtin-class", "CallBuiltinClass"),
            "CALL_ISINSTANCE": ("observable-isinstance", "CallIsInstance"),
            "CALL_LIST_APPEND": ("observable-list-append", "CallListAppend"),
        }
        for name, rule in self.call_purpose_rules.items():
            with self.subTest(name=name):
                variant, kind = expected[name]
                evidence = self.call_purpose_evidence[name]
                result = match_rule(rule, construction_evidence=evidence)
                self.assertEqual(result.status, MatchStatus.UNIQUE)
                self.assertEqual(
                    result.selected_template,
                    "call.fixed-purpose-observable-completion.v1",
                )
                bindings = dict(result.bindings)
                self.assertEqual(bindings["call_fixed_purpose_variant"], variant)
                self.assertEqual(bindings["call_fixed_purpose_kind"], kind)
                plan = build_proof_plan(rule, construction_evidence=evidence)
                self.assertEqual(plan.trust_status, TrustStatus.CONTRACTS_USED)
                self.assert_semantic_contract_bundle(plan)
                artifact = artifact_for_plan(plan)
                self.assertIsNotNone(artifact)
                assert artifact is not None
                self.assertEqual(
                    artifact.kernel_artifact,
                    "sequential/cpython_call/CallPurposeCRISProof.vo",
                )
                self.assert_shadow_parity(
                    instantiate_rocq(
                        rule,
                        installation_report=self.installations,
                        construction_evidence=evidence,
                    ),
                    generate_legacy_rocq(rule, self.installations),
                )

        rule = self.call_alloc_init_rule
        evidence = self.call_alloc_init_evidence
        result = match_rule(rule, construction_evidence=evidence)
        self.assertEqual(result.status, MatchStatus.UNIQUE)
        self.assertEqual(
            result.selected_template, "call.cached-init-frame-entry.v1"
        )
        self.assertEqual(
            dict(result.bindings)["call_alloc_init_variant"],
            "cached-init-frame-entry",
        )
        plan = build_proof_plan(rule, construction_evidence=evidence)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACTS_USED)
        self.assert_semantic_contract_bundle(plan)
        artifact = artifact_for_plan(plan)
        self.assertIsNotNone(artifact)
        assert artifact is not None
        self.assertEqual(
            artifact.kernel_artifact,
            "sequential/cpython_call/CallAllocInitCRISProof.vo",
        )
        self.assert_shadow_parity(
            instantiate_rocq(
                rule,
                installation_report=self.installations,
                construction_evidence=evidence,
            ),
            generate_legacy_rocq(rule, self.installations),
        )

    def test_observable_call_purpose_and_alloc_init_are_alpha_invariant(self) -> None:
        cases = tuple(
            (rule, self.call_purpose_evidence[name])
            for name, rule in self.call_purpose_rules.items()
        ) + ((self.call_alloc_init_rule, self.call_alloc_init_evidence),)
        for case_index, (rule, evidence) in enumerate(cases):
            with self.subTest(name=rule.name):
                mapping = {
                    part.name: f"_RENAMED_FINAL_CALL_{case_index}_{index}"
                    for index, part in enumerate(rule.parts)
                    if isinstance(part, UopPart)
                }
                renamed_name = f"RENAMED_FINAL_{case_index}"
                if rule.fast_action.kind == "macro":
                    action_uop = f"macro:{renamed_name}"
                    source_contract = f"trusted:macro:{renamed_name}"
                else:
                    action_uop = mapping[rule.fast_action.uop]
                    source_contract = f"trusted:uop:{action_uop}"
                renamed = replace(
                    rule,
                    name=renamed_name,
                    opcode=65450 + case_index,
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
                        replace(item, uop=mapping[item.uop])
                        for item in rule.exits
                    ),
                    runtime_effects=tuple(
                        replace(effect, uop=mapping[effect.uop])
                        for effect in rule.runtime_effects
                    ),
                    fast_action=replace(
                        rule.fast_action,
                        uop=action_uop,
                        trusted_contract=source_contract,
                    ),
                )
                self.assertEqual(
                    normalize_rule(
                        rule, construction_evidence=evidence
                    ).fingerprint(),
                    normalize_rule(
                        renamed, construction_evidence=evidence
                    ).fingerprint(),
                )
                self.assertEqual(
                    match_rule(
                        renamed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNIQUE,
                )
                self.assertEqual(
                    artifact_for_plan(
                        build_proof_plan(rule, construction_evidence=evidence)
                    ),
                    artifact_for_plan(
                        build_proof_plan(renamed, construction_evidence=evidence)
                    ),
                )
                self.assertIn(
                    renamed_name,
                    instantiate_rocq(
                        renamed, construction_evidence=evidence
                    ),
                )

    def test_observable_call_construction_mutations_fail_closed(self) -> None:
        report = self.call_purpose_construction
        builtin = self.call_purpose_rules["CALL_BUILTIN_CLASS"]
        with self.assertRaisesRegex(
            ValueError, "generic CALL semantic observation"
        ):
            call_purpose_construction_evidence(
                builtin,
                replace(
                    report,
                    generic_call=replace(
                        report.generic_call, checks_periodic_at_end=False
                    ),
                ),
            )
        semantic = next(
            item
            for item in report.semantic_rules
            if item.target == builtin.name
        )
        without_route_binding = tuple(
            binding
            for binding in report.source_effect_bindings
            if binding.capability != semantic.route_binding_capability
        )
        with self.assertRaisesRegex(ValueError, "SourceEffect binding"):
            call_purpose_construction_evidence(
                builtin,
                replace(
                    report,
                    source_effect_bindings=without_route_binding,
                ),
            )
        isinstance = self.call_purpose_rules["CALL_ISINSTANCE"]
        with self.assertRaisesRegex(ValueError, "failure-region binding"):
            call_purpose_construction_evidence(
                isinstance,
                replace(report, verification_failure_regions=()),
            )

        alloc_report = self.call_alloc_init_construction
        alloc = self.call_alloc_init_rule
        with self.assertRaisesRegex(ValueError, "SourceEffect binding"):
            call_alloc_init_construction_evidence(
                alloc,
                replace(alloc_report, source_effect_bindings=()),
            )
        with self.assertRaisesRegex(ValueError, "action capability"):
            call_alloc_init_construction_evidence(
                alloc,
                replace(alloc_report, action_atomic_contracts=()),
            )
        with self.assertRaisesRegex(ValueError, "semantic variant"):
            call_alloc_init_construction_evidence(
                alloc,
                replace(alloc_report, variant_id="mutated-variant"),
            )

    def test_observable_call_semantic_and_contract_mutations_fail_closed(self) -> None:
        cases = tuple(
            (rule, self.call_purpose_evidence[name])
            for name, rule in self.call_purpose_rules.items()
        ) + ((self.call_alloc_init_rule, self.call_alloc_init_evidence),)
        for rule, evidence in cases:
            with self.subTest(name=rule.name):
                first_guard = rule.guards[0]
                changed_guard = (
                    replace(
                        first_guard,
                        condition=(first_guard.condition or "condition")
                        + " MUTATED",
                    )
                    if first_guard.predicate is None
                    else replace(
                        first_guard,
                        predicate=first_guard.predicate + "_MUTATED",
                    )
                )
                changed_effect = replace(
                    rule.runtime_effects[0], classification="internal_only"
                )
                changed_action = replace(
                    rule.fast_action,
                    body="MUTATED_ACTION_BODY",
                )
                for changed in (
                    replace(rule, guards=(changed_guard,) + rule.guards[1:]),
                    replace(rule, runtime_effects=(changed_effect,) + rule.runtime_effects[1:]),
                    replace(rule, fast_action=changed_action),
                    replace(evidence, execution_protocol="mutated-protocol"),
                ):
                    self.assertEqual(
                        match_rule(
                            changed if hasattr(changed, "fast_action") else rule,
                            construction_evidence=(
                                evidence if hasattr(changed, "fast_action") else changed
                            ),
                        ).status,
                        MatchStatus.UNSUPPORTED,
                    )
                missing_contract = replace(
                    rule,
                    fast_action=replace(rule.fast_action, trusted_contract=""),
                )
                self.assertEqual(
                    match_rule(
                        missing_contract, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNIQUE,
                )
                plan = build_proof_plan(
                    missing_contract, construction_evidence=evidence
                )
                self.assertEqual(plan.proof_status, ProofStatus.OPEN)
                self.assertEqual(
                    plan.trust_status, TrustStatus.CONTRACT_REQUIRED
                )

    def test_control_transfer_and_send_use_structural_templates(self) -> None:
        expected_control = {
            "JUMP_BACKWARD_NO_JIT": (
                "control-flow.backward-transfer.v1",
                "backward-periodic-tier1",
                "JumpBackwardNoJit",
            ),
            "JUMP_BACKWARD_JIT": (
                "control-flow.backward-transfer.v1",
                "backward-periodic-jit",
                "JumpBackwardJit",
            ),
            "RESUME_CHECK": (
                "control-flow.resume-maintenance.v1",
                "resume-maintenance-tier1",
                "ResumeCheck",
            ),
            "RESUME_CHECK_JIT": (
                "control-flow.resume-maintenance.v1",
                "resume-maintenance-jit",
                "ResumeCheckJit",
            ),
        }
        expected_send = {
            "SEND_GEN": ("generator-frame-entry", "SendGen"),
            "SEND_VIRTUAL": ("virtual-indexed-send", "SendVirtual"),
            "SEND_ASYNC_GEN": ("async-generator-asend", "SendAsyncGen"),
        }
        groups = (
            (
                self.control_transfer_rules,
                self.control_transfer_evidence,
                expected_control,
            ),
            (self.send_rules, self.send_evidence, expected_send),
        )
        for rules, evidences, expected in groups:
            for name, rule in rules.items():
                with self.subTest(name=name):
                    evidence = evidences[name]
                    result = match_rule(
                        rule, construction_evidence=evidence
                    )
                    self.assertEqual(result.status, MatchStatus.UNIQUE)
                    bindings = dict(result.bindings)
                    if name in expected_control:
                        template, variant, kind = expected[name]
                        self.assertEqual(result.selected_template, template)
                        self.assertEqual(
                            bindings["control_transfer_variant"], variant
                        )
                        self.assertEqual(
                            bindings["control_transfer_kind"], kind
                        )
                    else:
                        variant, kind = expected[name]
                        self.assertEqual(
                            result.selected_template,
                            "send.ordered-dispatch.v1",
                        )
                        self.assertEqual(bindings["send_variant"], variant)
                        self.assertEqual(bindings["send_kind"], kind)
                    plan = build_proof_plan(
                        rule, construction_evidence=evidence
                    )
                    self.assertIs(
                        plan.claim_kind, ProofClaimKind.REFINEMENT
                    )
                    self.assertEqual(
                        plan.trust_status, TrustStatus.CONTRACTS_USED
                    )
                    self.assert_semantic_contract_bundle(plan)
                    self.assertIsNotNone(artifact_for_plan(plan))
                    self.assert_shadow_parity(
                        instantiate_rocq(
                            rule,
                            installation_report=self.installations,
                            construction_evidence=evidence,
                        ),
                        generate_legacy_rocq(rule, self.installations),
                    )

    def test_control_transfer_and_send_are_alpha_invariant(self) -> None:
        groups = (
            (self.control_transfer_rules, self.control_transfer_evidence),
            (self.send_rules, self.send_evidence),
        )
        for rules, evidences in groups:
            for name, rule in rules.items():
                with self.subTest(name=name):
                    evidence = evidences[name]
                    mapping = {
                        part.name: f"_RENAMED_CONTROL_{index}"
                        for index, part in enumerate(rule.parts)
                        if isinstance(part, UopPart)
                    }
                    renamed_name = f"RENAMED_{name}"
                    if rule.fast_action.kind == "macro":
                        action_uop = f"macro:{renamed_name}"
                        contract = f"trusted:macro:{renamed_name}"
                    else:
                        action_uop = mapping[rule.fast_action.uop]
                        contract = f"trusted:uop:{action_uop}"
                    renamed = replace(
                        rule,
                        name=renamed_name,
                        opcode=65470,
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
                            replace(item, uop=mapping[item.uop])
                            for item in rule.exits
                        ),
                        runtime_effects=tuple(
                            replace(effect, uop=mapping[effect.uop])
                            for effect in rule.runtime_effects
                        ),
                        fast_action=replace(
                            rule.fast_action,
                            uop=action_uop,
                            trusted_contract=contract,
                        ),
                    )
                    self.assertEqual(
                        normalize_rule(
                            rule, construction_evidence=evidence
                        ).fingerprint(),
                        normalize_rule(
                            renamed, construction_evidence=evidence
                        ).fingerprint(),
                    )
                    self.assertEqual(
                        match_rule(
                            renamed, construction_evidence=evidence
                        ).status,
                        MatchStatus.UNIQUE,
                    )
                    self.assertEqual(
                        artifact_for_plan(
                            build_proof_plan(
                                rule, construction_evidence=evidence
                            )
                        ),
                        artifact_for_plan(
                            build_proof_plan(
                                renamed, construction_evidence=evidence
                            )
                        ),
                    )
                    self.assertIn(
                        renamed_name,
                        instantiate_rocq(
                            renamed, construction_evidence=evidence
                        ),
                    )

    def test_control_transfer_and_send_evidence_mutations_fail_closed(self) -> None:
        control_report = self.control_transfer_construction
        jump_rule = self.control_transfer_rules["JUMP_BACKWARD_NO_JIT"]
        execution_index = next(
            index
            for index, item in enumerate(control_report.execution)
            if item.target == jump_rule.name
        )
        changed_execution = replace(
            control_report.execution[execution_index],
            source_line=(
                control_report.execution[execution_index].source_line + 1
            ),
        )
        with self.assertRaisesRegex(ValueError, "execution evidence changed"):
            control_transfer_construction_evidence(
                jump_rule,
                replace(
                    control_report,
                    execution=tuple(
                        changed_execution if index == execution_index else item
                        for index, item in enumerate(control_report.execution)
                    ),
                ),
            )
        installation_index = next(
            index
            for index, item in enumerate(control_report.installations)
            if item.target == jump_rule.name
        )
        changed_installation = replace(
            control_report.installations[installation_index],
            branch_facts=(
                control_report.installations[
                    installation_index
                ].branch_facts[0],
                replace(
                    control_report.installations[
                        installation_index
                    ].branch_facts[1],
                    branch_taken=True,
                ),
            ),
        )
        with self.assertRaisesRegex(ValueError, "route is unknown"):
            control_transfer_construction_evidence(
                jump_rule,
                replace(
                    control_report,
                    installations=tuple(
                        changed_installation
                        if index == installation_index
                        else item
                        for index, item in enumerate(
                            control_report.installations
                        )
                    ),
                ),
            )

        resume_rule = self.control_transfer_rules["RESUME_CHECK"]
        unary_resume_report = replace(
            control_report,
            installations=tuple(
                item
                for item in control_report.installations
                if item.action.semantic_kind != "resume-maintenance"
                or not item.action.tier2_enabled
            ),
        )
        unary_evidence = control_transfer_construction_evidence(
            resume_rule, unary_resume_report
        )
        self.assertEqual(
            unary_evidence.variant_id, "resume-maintenance-tier1"
        )

        resume_jit_rule = self.control_transfer_rules["RESUME_CHECK_JIT"]
        lone_tier2_report = replace(
            control_report,
            installations=tuple(
                item
                for item in control_report.installations
                if item.action.semantic_kind != "resume-maintenance"
                or item.action.tier2_enabled
            ),
        )
        with self.assertRaisesRegex(ValueError, "route is unknown"):
            control_transfer_construction_evidence(
                resume_jit_rule, lone_tier2_report
            )

        send_report = self.send_construction
        virtual_rule = self.send_rules["SEND_VIRTUAL"]
        virtual_index = next(
            index
            for index, item in enumerate(send_report.installation_paths)
            if item.target == virtual_rule.name
        )
        virtual_path = send_report.installation_paths[virtual_index]
        changed_path = replace(
            virtual_path,
            branch_facts=(virtual_path.branch_facts[1],),
        )
        with self.assertRaisesRegex(ValueError, "branch facts changed"):
            send_construction_evidence(
                virtual_rule,
                replace(
                    send_report,
                    installation_paths=tuple(
                        changed_path if index == virtual_index else item
                        for index, item in enumerate(
                            send_report.installation_paths
                        )
                    ),
                ),
            )
        with self.assertRaisesRegex(
            ValueError, "generic/marker component changed"
        ):
            send_construction_evidence(
                virtual_rule,
                replace(
                    send_report,
                    generic_send=replace(
                        send_report.generic_send,
                        iter_send_is_virtual_else=False,
                    ),
                ),
            )

    def test_control_transfer_and_send_semantic_mutations_fail_closed(self) -> None:
        jump = self.control_transfer_rules["JUMP_BACKWARD_NO_JIT"]
        jump_evidence = self.control_transfer_evidence[jump.name]
        changed_jump = replace(
            jump,
            fast_action=replace(
                jump.fast_action,
                body=jump.fast_action.body.replace(
                    "JUMPBY ( - oparg )", "NO_BACKWARD_TRANSFER ( )"
                ),
            ),
        )
        self.assertEqual(
            match_rule(
                changed_jump, construction_evidence=jump_evidence
            ).status,
            MatchStatus.UNSUPPORTED,
        )

        resume = self.control_transfer_rules["RESUME_CHECK"]
        resume_evidence = self.control_transfer_evidence[resume.name]
        changed_guard = replace(
            resume.guards[1], condition="eval_breaker == version"
        )
        self.assertEqual(
            match_rule(
                replace(
                    resume,
                    guards=(
                        resume.guards[0],
                        changed_guard,
                        resume.guards[2],
                    ),
                ),
                construction_evidence=resume_evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )

        virtual = self.send_rules["SEND_VIRTUAL"]
        virtual_evidence = self.send_evidence[virtual.name]
        changed_effect = replace(
            virtual.runtime_effects[0], classification="internal_only"
        )
        self.assertEqual(
            match_rule(
                replace(virtual, runtime_effects=(changed_effect,)),
                construction_evidence=virtual_evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )
        missing_contract = replace(
            virtual,
            fast_action=replace(
                virtual.fast_action, trusted_contract=""
            ),
        )
        self.assertEqual(
            match_rule(
                missing_contract, construction_evidence=virtual_evidence
            ).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(
            missing_contract, construction_evidence=virtual_evidence
        )
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_get_iter_and_for_iter_use_structural_templates(self) -> None:
        expected = {
            "GET_ITER_SELF": (
                "iterator.get-iter-ordered-marker.v1",
                "self-iterator-null-marker",
                "IterSelf",
            ),
            "GET_ITER_VIRTUAL": (
                "iterator.get-iter-ordered-marker.v1",
                "virtual-iteritem-tagged-zero",
                "IterVirtual",
            ),
            "FOR_ITER_LIST": (
                "iterator.for-iter-tagged-dispatch.v1",
                "tagged-list-direct-step",
                "IterList",
            ),
            "FOR_ITER_TUPLE": (
                "iterator.for-iter-tagged-dispatch.v1",
                "tagged-tuple-direct-step",
                "IterTuple",
            ),
            "FOR_ITER_RANGE": (
                "iterator.for-iter-tagged-dispatch.v1",
                "null-range-direct-step",
                "IterRange",
            ),
            "FOR_ITER_GEN": (
                "iterator.for-iter-tagged-dispatch.v1",
                "null-generator-frame-step",
                "IterGen",
            ),
            "FOR_ITER_VIRTUAL": (
                "iterator.for-iter-tagged-dispatch.v1",
                "tagged-virtual-iteritem-step",
                "IterVirtual",
            ),
        }
        groups = (
            (self.get_iter_rules, self.get_iter_evidence),
            (self.for_iter_rules, self.for_iter_evidence),
        )
        for rules, evidences in groups:
            for name, rule in rules.items():
                with self.subTest(name=name):
                    evidence = evidences[name]
                    result = match_rule(
                        rule, construction_evidence=evidence
                    )
                    template, variant, kind = expected[name]
                    self.assertEqual(result.status, MatchStatus.UNIQUE)
                    self.assertEqual(result.selected_template, template)
                    bindings = dict(result.bindings)
                    self.assertEqual(bindings["iterator_variant"], variant)
                    self.assertEqual(bindings["iterator_kind"], kind)
                    plan = build_proof_plan(
                        rule, construction_evidence=evidence
                    )
                    self.assertIs(
                        plan.claim_kind, ProofClaimKind.REFINEMENT
                    )
                    self.assertEqual(
                        plan.trust_status, TrustStatus.CONTRACTS_USED
                    )
                    self.assert_semantic_contract_bundle(plan)
                    self.assertIsNotNone(artifact_for_plan(plan))
                    self.assert_shadow_parity(
                        instantiate_rocq(
                            rule,
                            installation_report=self.installations,
                            construction_evidence=evidence,
                        ),
                        generate_legacy_rocq(rule, self.installations),
                    )

    def test_get_iter_and_for_iter_are_alpha_invariant(self) -> None:
        groups = (
            (self.get_iter_rules, self.get_iter_evidence),
            (self.for_iter_rules, self.for_iter_evidence),
        )
        for rules, evidences in groups:
            for name, rule in rules.items():
                with self.subTest(name=name):
                    evidence = evidences[name]
                    mapping = {
                        part.name: f"_RENAMED_ITERATOR_{index}"
                        for index, part in enumerate(rule.parts)
                        if isinstance(part, UopPart)
                    }
                    renamed_name = f"RENAMED_{name}"
                    if rule.fast_action.kind == "macro":
                        action_uop = f"macro:{renamed_name}"
                        contract = f"trusted:macro:{renamed_name}"
                    else:
                        action_uop = mapping[rule.fast_action.uop]
                        contract = f"trusted:uop:{action_uop}"
                    renamed = replace(
                        rule,
                        name=renamed_name,
                        opcode=65469,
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
                            replace(item, uop=mapping[item.uop])
                            for item in rule.exits
                        ),
                        runtime_effects=tuple(
                            replace(effect, uop=mapping[effect.uop])
                            for effect in rule.runtime_effects
                        ),
                        fast_action=replace(
                            rule.fast_action,
                            uop=action_uop,
                            trusted_contract=contract,
                        ),
                    )
                    self.assertEqual(
                        normalize_rule(
                            rule, construction_evidence=evidence
                        ).fingerprint(),
                        normalize_rule(
                            renamed, construction_evidence=evidence
                        ).fingerprint(),
                    )
                    self.assertEqual(
                        match_rule(
                            renamed, construction_evidence=evidence
                        ).status,
                        MatchStatus.UNIQUE,
                    )
                    self.assertEqual(
                        artifact_for_plan(
                            build_proof_plan(
                                rule, construction_evidence=evidence
                            )
                        ),
                        artifact_for_plan(
                            build_proof_plan(
                                renamed, construction_evidence=evidence
                            )
                        ),
                    )
                    self.assertIn(
                        renamed_name,
                        instantiate_rocq(
                            renamed, construction_evidence=evidence
                        ),
                    )

    def test_get_iter_and_for_iter_evidence_mutations_fail_closed(self) -> None:
        get_rule = self.get_iter_rules["GET_ITER_VIRTUAL"]
        get_report = self.get_iter_construction
        changed_virtual = replace(
            get_report.generic_helper.virtual_branch,
            body="return iterable ;",
        )
        with self.assertRaisesRegex(
            ValueError, "generic branch/marker evidence changed"
        ):
            get_iter_construction_evidence(
                get_rule,
                replace(
                    get_report,
                    generic_helper=replace(
                        get_report.generic_helper,
                        virtual_branch=changed_virtual,
                    ),
                ),
            )

        for_rule = self.for_iter_rules["FOR_ITER_VIRTUAL"]
        for_report = self.for_iter_construction
        with self.assertRaisesRegex(
            ValueError, "generic/marker protocol evidence changed"
        ):
            for_iter_construction_evidence(
                for_rule,
                replace(
                    for_report,
                    generic_next=replace(
                        for_report.generic_next,
                        outcome_protocol="unreviewed-outcome-protocol",
                    ),
                ),
            )

        evidence = self.for_iter_evidence["FOR_ITER_LIST"]
        self.assertEqual(
            match_rule(
                self.for_iter_rules["FOR_ITER_LIST"],
                construction_evidence=replace(
                    evidence,
                    producer_consumer_protocol="unchecked-marker-origin",
                ),
            ).status,
            MatchStatus.UNSUPPORTED,
        )

    def test_get_iter_and_for_iter_semantic_mutations_fail_closed(self) -> None:
        get_rule = self.get_iter_rules["GET_ITER_SELF"]
        get_evidence = self.get_iter_evidence[get_rule.name]
        changed_guard = replace(
            get_rule.guards[0],
            condition="tp -> tp_iter == PyObject_SelfIter",
        )
        self.assertEqual(
            match_rule(
                replace(get_rule, guards=(changed_guard,)),
                construction_evidence=get_evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )

        tuple_rule = self.for_iter_rules["FOR_ITER_TUPLE"]
        tuple_evidence = self.for_iter_evidence[tuple_rule.name]
        changed_action = replace(
            tuple_rule.fast_action,
            body=tuple_rule.fast_action.body.replace(
                "PyTuple_GET_ITEM", "MUTATED_TUPLE_ITEM"
            ),
        )
        self.assertEqual(
            match_rule(
                replace(tuple_rule, fast_action=changed_action),
                construction_evidence=tuple_evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )

        virtual_rule = self.for_iter_rules["FOR_ITER_VIRTUAL"]
        virtual_evidence = self.for_iter_evidence[virtual_rule.name]
        changed_effect = replace(
            virtual_rule.runtime_effects[0],
            classification="internal_only",
        )
        self.assertEqual(
            match_rule(
                replace(virtual_rule, runtime_effects=(changed_effect,)),
                construction_evidence=virtual_evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )

        missing_contract = replace(
            tuple_rule,
            fast_action=replace(
                tuple_rule.fast_action, trusted_contract=""
            ),
        )
        self.assertEqual(
            match_rule(
                missing_contract, construction_evidence=tuple_evidence
            ).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(
            missing_contract, construction_evidence=tuple_evidence
        )
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_store_subscr_uses_structural_mutation_template_and_shadow(self) -> None:
        expected = {
            "STORE_SUBSCR_LIST_INT": (
                "exact-list-compact-index-mutation",
                "StoreListInt",
            ),
            "STORE_SUBSCR_DICT": (
                "native-dict-store-slot-mutation",
                "StoreDict",
            ),
        }
        for name, rule in self.store_subscr_rules.items():
            with self.subTest(name=name):
                evidence = self.store_subscr_evidence[name]
                result = match_rule(rule, construction_evidence=evidence)
                variant, kind = expected[name]
                self.assertEqual(result.status, MatchStatus.UNIQUE)
                self.assertEqual(
                    result.selected_template,
                    "mutation.store-subscr-direct.v1",
                )
                bindings = dict(result.bindings)
                self.assertEqual(bindings["store_subscr_variant"], variant)
                self.assertEqual(bindings["store_subscr_kind"], kind)
                plan = build_proof_plan(
                    rule, construction_evidence=evidence
                )
                self.assertIs(plan.claim_kind, ProofClaimKind.REFINEMENT)
                self.assertEqual(
                    plan.trust_status, TrustStatus.CONTRACTS_USED
                )
                self.assert_semantic_contract_bundle(plan)
                self.assertIsNotNone(artifact_for_plan(plan))
                self.assert_shadow_parity(
                    instantiate_rocq(
                        rule,
                        installation_report=self.installations,
                        construction_evidence=evidence,
                    ),
                    generate_legacy_rocq(rule, self.installations),
                )

    def test_store_subscr_opcode_and_uops_are_alpha_invariant(self) -> None:
        for name, rule in self.store_subscr_rules.items():
            with self.subTest(name=name):
                evidence = self.store_subscr_evidence[name]
                mapping = {
                    part.name: f"_RENAMED_STORE_SUBSCR_{index}"
                    for index, part in enumerate(rule.parts)
                    if isinstance(part, UopPart)
                }
                renamed_name = f"RENAMED_{name}"
                action_uop = mapping[rule.fast_action.uop]
                renamed = replace(
                    rule,
                    name=renamed_name,
                    opcode=65468,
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
                        replace(item, uop=mapping[item.uop])
                        for item in rule.exits
                    ),
                    runtime_effects=tuple(
                        replace(effect, uop=mapping[effect.uop])
                        for effect in rule.runtime_effects
                    ),
                    fast_action=replace(
                        rule.fast_action,
                        uop=action_uop,
                        trusted_contract=f"trusted:uop:{action_uop}",
                    ),
                )
                self.assertEqual(
                    normalize_rule(
                        rule, construction_evidence=evidence
                    ).fingerprint(),
                    normalize_rule(
                        renamed, construction_evidence=evidence
                    ).fingerprint(),
                )
                self.assertEqual(
                    match_rule(
                        renamed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNIQUE,
                )
                self.assertEqual(
                    artifact_for_plan(
                        build_proof_plan(
                            rule, construction_evidence=evidence
                        )
                    ),
                    artifact_for_plan(
                        build_proof_plan(
                            renamed, construction_evidence=evidence
                        )
                    ),
                )
                self.assertIn(
                    renamed_name,
                    instantiate_rocq(
                        renamed, construction_evidence=evidence
                    ),
                )

    def test_store_subscr_construction_mutations_fail_closed(self) -> None:
        list_rule = self.store_subscr_rules["STORE_SUBSCR_LIST_INT"]
        report = self.store_subscr_construction
        with self.assertRaisesRegex(
            ValueError, "generic STORE_SUBSCR semantic component changed"
        ):
            store_subscr_construction_evidence(
                list_rule,
                replace(
                    report,
                    generic_store=replace(
                        report.generic_store,
                        decref_precedes_error_check=False,
                    ),
                ),
            )

        dict_rule = self.store_subscr_rules["STORE_SUBSCR_DICT"]
        with self.assertRaisesRegex(
            ValueError, "specialized STORE_SUBSCR semantic component changed"
        ):
            dict_path = next(
                path for path in report.installation_paths
                if path.action.semantic_kind
                == "native-dict-store-slot-mutation"
            )
            store_subscr_construction_evidence(
                dict_rule,
                replace(
                    report,
                    installation_paths=tuple(
                        replace(
                            path,
                            action=replace(
                                path.action,
                                execution_protocol="lost-exception-path",
                            ),
                        ) if path is dict_path else path
                        for path in report.installation_paths
                    ),
                ),
            )

        evidence = self.store_subscr_evidence[list_rule.name]
        self.assertEqual(
            match_rule(
                list_rule,
                construction_evidence=replace(
                    evidence,
                    execution_protocol="unchecked-list-write",
                ),
            ).status,
            MatchStatus.UNSUPPORTED,
        )

    def test_store_subscr_semantic_effect_and_contract_fail_closed(self) -> None:
        list_rule = self.store_subscr_rules["STORE_SUBSCR_LIST_INT"]
        list_evidence = self.store_subscr_evidence[list_rule.name]
        changed_guard = replace(
            list_rule.guards[-1],
            condition="index < 0",
        )
        self.assertEqual(
            match_rule(
                replace(
                    list_rule,
                    guards=(*list_rule.guards[:-1], changed_guard),
                ),
                construction_evidence=list_evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )
        changed_action = replace(
            list_rule.fast_action,
            body=list_rule.fast_action.body.replace(
                "FT_ATOMIC_STORE_PTR_RELEASE",
                "MUTATED_NON_ATOMIC_STORE",
            ),
        )
        self.assertEqual(
            match_rule(
                replace(list_rule, fast_action=changed_action),
                construction_evidence=list_evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )

        dict_rule = self.store_subscr_rules["STORE_SUBSCR_DICT"]
        dict_evidence = self.store_subscr_evidence[dict_rule.name]
        changed_effect = replace(
            dict_rule.runtime_effects[0],
            classification="internal_only",
        )
        self.assertEqual(
            match_rule(
                replace(dict_rule, runtime_effects=(changed_effect,)),
                construction_evidence=dict_evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )

        missing_contract = replace(
            dict_rule,
            fast_action=replace(
                dict_rule.fast_action, trusted_contract=""
            ),
        )
        self.assertEqual(
            match_rule(
                missing_contract, construction_evidence=dict_evidence
            ).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(
            missing_contract, construction_evidence=dict_evidence
        )
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_contains_op_uses_common_semantic_atom_adapter(self) -> None:
        for name, rule in self.contains_op_rules.items():
            with self.subTest(name=name):
                evidence = self.contains_op_evidence[name]
                plan = build_proof_plan(
                    rule, construction_evidence=evidence
                )
                self.assertEqual(
                    plan.extraction_adapter_id,
                    "effect-ir.semantic-atoms.v1",
                )
                self.assertIsNotNone(plan.automatic_adapter)
                assert plan.automatic_adapter is not None
                binding = plan.automatic_adapter.semantic_binding_ir
                self.assertEqual(
                    len(binding.extracted_atoms), len(binding.contracts)
                )
                self.assertEqual(
                    len(binding.extracted_atoms), len(binding.bindings)
                )
                self.assertTrue(
                    all(edge.relation == "exact" for edge in binding.bindings)
                )
                self.assertIs(plan.claim_kind, ProofClaimKind.REFINEMENT)
                self.assertEqual(
                    plan.trust_status, TrustStatus.CONTRACTS_USED
                )
                self.assert_semantic_contract_bundle(plan)
                self.assertIsNotNone(artifact_for_plan(plan))
                generated = instantiate_rocq(
                    rule,
                    installation_report=self.installations,
                    construction_evidence=evidence,
                )
                self.assertIn(
                    "Definition extracted_goal_directed_composition :=",
                    generated,
                )

    def test_contains_op_opcode_and_uops_are_alpha_invariant(self) -> None:
        for name, rule in self.contains_op_rules.items():
            with self.subTest(name=name):
                evidence = self.contains_op_evidence[name]
                mapping = {
                    part.name: f"_RENAMED_CONTAINS_OP_{index}"
                    for index, part in enumerate(rule.parts)
                    if isinstance(part, UopPart)
                }
                renamed_name = f"RENAMED_{name}"
                action_uop = mapping[rule.fast_action.uop]
                renamed = replace(
                    rule,
                    name=renamed_name,
                    opcode=65467,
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
                        replace(item, uop=mapping[item.uop])
                        for item in rule.exits
                    ),
                    runtime_effects=tuple(
                        replace(effect, uop=mapping[effect.uop])
                        for effect in rule.runtime_effects
                    ),
                    fast_action=replace(
                        rule.fast_action,
                        uop=action_uop,
                        trusted_contract=f"trusted:uop:{action_uop}",
                    ),
                )
                self.assertEqual(
                    normalize_rule(
                        rule, construction_evidence=evidence
                    ).fingerprint(),
                    normalize_rule(
                        renamed, construction_evidence=evidence
                    ).fingerprint(),
                )
                self.assertEqual(
                    match_rule(
                        renamed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNIQUE,
                )
                self.assertEqual(
                    artifact_for_plan(
                        build_proof_plan(
                            rule, construction_evidence=evidence
                        )
                    ),
                    artifact_for_plan(
                        build_proof_plan(
                            renamed, construction_evidence=evidence
                        )
                    ),
                )
                self.assertIn(
                    renamed_name,
                    instantiate_rocq(
                        renamed, construction_evidence=evidence
                    ),
                )

    def test_contains_op_construction_mutations_fail_closed(self) -> None:
        dict_rule = self.contains_op_rules["CONTAINS_OP_DICT"]
        report = self.contains_op_construction
        with self.assertRaisesRegex(
            ValueError, "generic CONTAINS_OP semantic component changed"
        ):
            contains_op_construction_evidence(
                dict_rule,
                replace(
                    report,
                    generic_step=replace(
                        report.generic_step,
                        boolean_xor_oparg=False,
                    ),
                ),
            )

        set_rule = self.contains_op_rules["CONTAINS_OP_SET"]
        with self.assertRaisesRegex(
            ValueError, "CONTAINS_OP protocol component changed"
        ):
            set_path = next(
                path for path in report.installation_paths
                if path.action.semantic_kind == "set-direct-membership"
            )
            contains_op_construction_evidence(
                set_rule,
                replace(
                    report,
                    installation_paths=tuple(
                        replace(
                            path,
                            protocol=replace(
                                path.protocol,
                                atomic_contract_hash="",
                            ),
                        ) if path is set_path else path
                        for path in report.installation_paths
                    ),
                ),
            )

        evidence = self.contains_op_evidence[dict_rule.name]
        self.assertEqual(
            match_rule(
                dict_rule,
                construction_evidence=replace(
                    evidence,
                    producer_consumer_protocol="unchecked-protocol-dispatch",
                ),
            ).status,
            MatchStatus.UNSUPPORTED,
        )

    def test_contains_op_semantic_effect_and_contract_fail_closed(self) -> None:
        dict_rule = self.contains_op_rules["CONTAINS_OP_DICT"]
        dict_evidence = self.contains_op_evidence[dict_rule.name]
        changed_guard = replace(
            dict_rule.guards[0], predicate="PyAnyDict_Check"
        )
        self.assertEqual(
            match_rule(
                replace(dict_rule, guards=(changed_guard,)),
                construction_evidence=dict_evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )
        changed_action = replace(
            dict_rule.fast_action,
            body=dict_rule.fast_action.body.replace(
                "res ^ oparg", "res"
            ),
        )
        self.assertEqual(
            match_rule(
                replace(dict_rule, fast_action=changed_action),
                construction_evidence=dict_evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )

        set_rule = self.contains_op_rules["CONTAINS_OP_SET"]
        set_evidence = self.contains_op_evidence[set_rule.name]
        changed_effect = replace(
            set_rule.runtime_effects[0], classification="internal_only"
        )
        self.assertEqual(
            match_rule(
                replace(set_rule, runtime_effects=(changed_effect,)),
                construction_evidence=set_evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )

        missing_contract = replace(
            set_rule,
            fast_action=replace(
                set_rule.fast_action, trusted_contract=""
            ),
        )
        self.assertEqual(
            match_rule(
                missing_contract, construction_evidence=set_evidence
            ).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(
            missing_contract, construction_evidence=set_evidence
        )
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_unicode_add_uses_structural_observation_template_and_shadow(self) -> None:
        expected = {
            "BINARY_OP_ADD_UNICODE": (
                "exact-string-concat-value",
                "UnicodeAddPlain",
            ),
            "BINARY_OP_INPLACE_ADD_UNICODE": (
                "exact-string-inplace-store-observation",
                "UnicodeAddInplace",
            ),
        }
        for name, rule in self.unicode_add_rules.items():
            with self.subTest(name=name):
                evidence = self.unicode_add_evidence[name]
                result = match_rule(rule, construction_evidence=evidence)
                variant, kind = expected[name]
                self.assertEqual(result.status, MatchStatus.UNIQUE)
                self.assertEqual(
                    result.selected_template, "binary.unicode-add-exact.v1"
                )
                bindings = dict(result.bindings)
                self.assertEqual(bindings["unicode_add_variant"], variant)
                self.assertEqual(bindings["unicode_add_kind"], kind)
                plan = build_proof_plan(
                    rule, construction_evidence=evidence
                )
                self.assertIs(plan.claim_kind, ProofClaimKind.REFINEMENT)
                self.assertEqual(
                    plan.trust_status, TrustStatus.CONTRACTS_USED
                )
                self.assert_semantic_contract_bundle(plan)
                self.assertIsNotNone(artifact_for_plan(plan))
                self.assert_shadow_parity(
                    instantiate_rocq(
                        rule,
                        installation_report=self.installations,
                        construction_evidence=evidence,
                    ),
                    generate_legacy_rocq(rule, self.installations),
                )

    def test_unicode_add_opcode_and_uops_are_alpha_invariant(self) -> None:
        for name, rule in self.unicode_add_rules.items():
            with self.subTest(name=name):
                evidence = self.unicode_add_evidence[name]
                mapping = {
                    part.name: f"_RENAMED_UNICODE_ADD_{index}"
                    for index, part in enumerate(rule.parts)
                    if isinstance(part, UopPart)
                }
                renamed_name = f"RENAMED_{name}"
                action_uop = mapping[rule.fast_action.uop]
                renamed = replace(
                    rule,
                    name=renamed_name,
                    opcode=65466,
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
                        replace(item, uop=mapping[item.uop])
                        for item in rule.exits
                    ),
                    runtime_effects=tuple(
                        replace(effect, uop=mapping[effect.uop])
                        for effect in rule.runtime_effects
                    ),
                    fast_action=replace(
                        rule.fast_action,
                        uop=action_uop,
                        trusted_contract=f"trusted:uop:{action_uop}",
                    ),
                )
                self.assertEqual(
                    normalize_rule(
                        rule, construction_evidence=evidence
                    ).fingerprint(),
                    normalize_rule(
                        renamed, construction_evidence=evidence
                    ).fingerprint(),
                )
                self.assertEqual(
                    match_rule(
                        renamed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNIQUE,
                )
                self.assertEqual(
                    artifact_for_plan(
                        build_proof_plan(
                            rule, construction_evidence=evidence
                        )
                    ),
                    artifact_for_plan(
                        build_proof_plan(
                            renamed, construction_evidence=evidence
                        )
                    ),
                )
                self.assertIn(
                    renamed_name,
                    instantiate_rocq(
                        renamed, construction_evidence=evidence
                    ),
                )

    def test_unicode_add_construction_mutations_fail_closed(self) -> None:
        plain = self.unicode_add_rules["BINARY_OP_ADD_UNICODE"]
        report = self.unicode_add_construction
        with self.assertRaisesRegex(
            ValueError, "generic protocol evidence changed"
        ):
            unicode_add_construction_evidence(
                plain,
                replace(
                    report,
                    generic_protocol=replace(
                        report.generic_protocol,
                        add_falls_back_to_sq_concat=False,
                    ),
                ),
            )

        inplace = self.unicode_add_rules[
            "BINARY_OP_INPLACE_ADD_UNICODE"
        ]
        with self.assertRaisesRegex(
            ValueError, "helper/slot evidence changed"
        ):
            unicode_add_construction_evidence(
                inplace,
                replace(
                    report,
                    unicode_helpers=replace(
                        report.unicode_helpers,
                        append_may_resize_or_allocate=False,
                    ),
                ),
            )

        evidence = self.unicode_add_evidence[inplace.name]
        self.assertEqual(
            match_rule(
                inplace,
                construction_evidence=replace(
                    evidence,
                    execution_protocol="single-uop-intermediate-observation",
                ),
            ).status,
            MatchStatus.UNSUPPORTED,
        )

    def test_unicode_add_alias_effect_and_contract_fail_closed(self) -> None:
        plain = self.unicode_add_rules["BINARY_OP_ADD_UNICODE"]
        plain_evidence = self.unicode_add_evidence[plain.name]
        changed_action = replace(
            plain.fast_action,
            body=plain.fast_action.body.replace(
                "PyUnicode_Concat", "MUTATED_UNICODE_CONCAT"
            ),
        )
        self.assertEqual(
            match_rule(
                replace(plain, fast_action=changed_action),
                construction_evidence=plain_evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )

        inplace = self.unicode_add_rules[
            "BINARY_OP_INPLACE_ADD_UNICODE"
        ]
        inplace_evidence = self.unicode_add_evidence[inplace.name]
        changed_alias_guard = replace(
            inplace.guards[2],
            condition="PyStackRef_AsPyObjectBorrow ( * target_local ) == left_o",
        )
        self.assertEqual(
            match_rule(
                replace(
                    inplace,
                    guards=inplace.guards[:2] + (changed_alias_guard,),
                ),
                construction_evidence=inplace_evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )
        changed_effect = replace(
            inplace.runtime_effects[0], classification="internal_only"
        )
        self.assertEqual(
            match_rule(
                replace(inplace, runtime_effects=(changed_effect,)),
                construction_evidence=inplace_evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )

        missing_contract = replace(
            inplace,
            fast_action=replace(inplace.fast_action, trusted_contract=""),
        )
        self.assertEqual(
            match_rule(
                missing_contract, construction_evidence=inplace_evidence
            ).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(
            missing_contract, construction_evidence=inplace_evidence
        )
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_binary_extend_uses_structural_descriptor_template_and_shadow(self) -> None:
        rule = self.binary_extend_rule
        evidence = self.binary_extend_evidence
        result = match_rule(rule, construction_evidence=evidence)
        self.assertEqual(result.status, MatchStatus.UNIQUE)
        self.assertEqual(
            result.selected_template,
            "binary.descriptor-table-dispatch.v1",
        )
        bindings = dict(result.bindings)
        self.assertEqual(
            bindings["binary_extend_variant"],
            "approved-static-descriptor-dispatch",
        )
        self.assertEqual(
            bindings["descriptor_table_sha256"],
            self.binary_extend_construction.descriptor_table_sha256,
        )
        plan = build_proof_plan(rule, construction_evidence=evidence)
        self.assertIs(plan.claim_kind, ProofClaimKind.REFINEMENT)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACTS_USED)
        self.assert_semantic_contract_bundle(plan)
        self.assertIsNotNone(artifact_for_plan(plan))
        self.assert_shadow_parity(
            instantiate_rocq(
                rule,
                installation_report=self.installations,
                construction_evidence=evidence,
            ),
            generate_legacy_rocq(rule, self.installations),
        )

    def test_binary_extend_opcode_and_uops_are_alpha_invariant(self) -> None:
        rule = self.binary_extend_rule
        evidence = self.binary_extend_evidence
        mapping = {
            part.name: f"_RENAMED_BINARY_EXTEND_{index}"
            for index, part in enumerate(rule.parts)
            if isinstance(part, UopPart)
        }
        renamed_name = "RENAMED_BINARY_DESCRIPTOR_DISPATCH"
        action_uop = mapping[rule.fast_action.uop]
        renamed = replace(
            rule,
            name=renamed_name,
            opcode=65465,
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
                replace(item, uop=mapping[item.uop])
                for item in rule.exits
            ),
            runtime_effects=tuple(
                replace(effect, uop=mapping[effect.uop])
                for effect in rule.runtime_effects
            ),
            fast_action=replace(
                rule.fast_action,
                uop=action_uop,
                trusted_contract=f"trusted:uop:{action_uop}",
            ),
        )
        self.assertEqual(
            normalize_rule(
                rule, construction_evidence=evidence
            ).fingerprint(),
            normalize_rule(
                renamed, construction_evidence=evidence
            ).fingerprint(),
        )
        self.assertEqual(
            match_rule(
                renamed, construction_evidence=evidence
            ).status,
            MatchStatus.UNIQUE,
        )
        self.assertEqual(
            artifact_for_plan(
                build_proof_plan(rule, construction_evidence=evidence)
            ),
            artifact_for_plan(
                build_proof_plan(renamed, construction_evidence=evidence)
            ),
        )
        self.assertIn(
            renamed_name,
            instantiate_rocq(renamed, construction_evidence=evidence),
        )

    def test_binary_extend_descriptor_and_cache_mutations_fail_closed(self) -> None:
        rule = self.binary_extend_rule
        report = self.binary_extend_construction
        with self.assertRaisesRegex(
            ValueError, "descriptor selection evidence changed"
        ):
            binary_extend_construction_evidence(
                rule,
                replace(
                    report,
                    selection=replace(
                        report.selection, matches_oparg_first=False
                    ),
                ),
            )

        changed_row = replace(
            report.descriptor_rows[0], action="mutated_descriptor_action"
        )
        changed_rows = (changed_row,) + report.descriptor_rows[1:]
        changed_report = replace(
            report,
            descriptor_rows=changed_rows,
            descriptor_table_sha256=descriptor_table_sha256(changed_rows),
        )
        changed_evidence = binary_extend_construction_evidence(
            rule, changed_report
        )
        self.assertEqual(
            match_rule(
                rule, construction_evidence=changed_evidence
            ).status,
            MatchStatus.UNSUPPORTED,
        )

        with self.assertRaisesRegex(
            ValueError, "descriptor table evidence is incomplete"
        ):
            binary_extend_construction_evidence(
                rule,
                replace(report, descriptor_table_sha256="0" * 64),
            )

    def test_binary_extend_guard_effect_and_contract_fail_closed(self) -> None:
        rule = self.binary_extend_rule
        evidence = self.binary_extend_evidence
        changed_guard = replace(rule.guards[0], condition="match")
        self.assertEqual(
            match_rule(
                replace(rule, guards=(changed_guard,)),
                construction_evidence=evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )
        changed_action = replace(
            rule.fast_action,
            body=rule.fast_action.body.replace(
                "d -> result_unique", "mutated_result_unique"
            ),
        )
        self.assertEqual(
            match_rule(
                replace(rule, fast_action=changed_action),
                construction_evidence=evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )
        changed_effect = replace(
            rule.runtime_effects[0], classification="internal_only"
        )
        self.assertEqual(
            match_rule(
                replace(rule, runtime_effects=(changed_effect,)),
                construction_evidence=evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )
        missing_contract = replace(
            rule,
            fast_action=replace(rule.fast_action, trusted_contract=""),
        )
        self.assertEqual(
            match_rule(
                missing_contract, construction_evidence=evidence
            ).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(
            missing_contract, construction_evidence=evidence
        )
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_always_true_uses_structural_version_template_and_shadow(self) -> None:
        rule = self.always_true_rule
        evidence = self.always_true_evidence
        result = match_rule(rule, construction_evidence=evidence)
        self.assertEqual(result.status, MatchStatus.UNIQUE)
        self.assertEqual(
            result.selected_template,
            "truthiness.type-version-always-true.v1",
        )
        bindings = dict(result.bindings)
        self.assertEqual(
            bindings["always_true_variant"],
            "validated-heap-type-always-true",
        )
        plan = build_proof_plan(rule, construction_evidence=evidence)
        self.assertIs(plan.claim_kind, ProofClaimKind.REFINEMENT)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACTS_USED)
        self.assert_semantic_contract_bundle(plan)
        self.assertIsNotNone(artifact_for_plan(plan))
        self.assert_shadow_parity(
            instantiate_rocq(
                rule,
                installation_report=self.installations,
                construction_evidence=evidence,
            ),
            generate_legacy_rocq(rule, self.installations),
        )

    def test_always_true_opcode_and_uops_are_alpha_invariant(self) -> None:
        rule = self.always_true_rule
        evidence = self.always_true_evidence
        mapping = {
            part.name: f"_RENAMED_ALWAYS_TRUE_{index}"
            for index, part in enumerate(rule.parts)
            if isinstance(part, UopPart)
        }
        renamed_name = "RENAMED_VALIDATED_TRUTHINESS"
        renamed = replace(
            rule,
            name=renamed_name,
            opcode=65464,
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
                replace(item, uop=mapping[item.uop])
                for item in rule.exits
            ),
            fast_action=replace(
                rule.fast_action,
                uop=f"macro:{renamed_name}",
                trusted_contract=f"trusted:macro:{renamed_name}",
            ),
        )
        self.assertEqual(
            normalize_rule(
                rule, construction_evidence=evidence
            ).fingerprint(),
            normalize_rule(
                renamed, construction_evidence=evidence
            ).fingerprint(),
        )
        self.assertEqual(
            match_rule(
                renamed, construction_evidence=evidence
            ).status,
            MatchStatus.UNIQUE,
        )
        self.assertEqual(
            artifact_for_plan(
                build_proof_plan(rule, construction_evidence=evidence)
            ),
            artifact_for_plan(
                build_proof_plan(renamed, construction_evidence=evidence)
            ),
        )
        self.assertIn(
            renamed_name,
            instantiate_rocq(renamed, construction_evidence=evidence),
        )

    def test_always_true_construction_mutations_fail_closed(self) -> None:
        rule = self.always_true_rule
        report = self.always_true_construction
        with self.assertRaisesRegex(ValueError, "truth-slot validator changed"):
            always_true_construction_evidence(
                rule,
                replace(
                    report,
                    validator=replace(
                        report.validator,
                        slot_checks=report.validator.slot_checks[:-1],
                    ),
                ),
            )
        with self.assertRaisesRegex(ValueError, "installation/cache protocol changed"):
            always_true_construction_evidence(
                rule,
                replace(
                    report,
                    installation=replace(
                        report.installation, cache_field="mutated_version"
                    ),
                ),
            )
        with self.assertRaisesRegex(ValueError, "invalidation evidence changed"):
            always_true_construction_evidence(
                rule,
                replace(
                    report,
                    invalidation=replace(
                        report.invalidation, version_clear_lines=()
                    ),
                ),
            )

    def test_always_true_semantic_and_contract_mutations_fail_closed(self) -> None:
        rule = self.always_true_rule
        evidence = self.always_true_evidence
        changed_guard = replace(
            rule.guards[0],
            condition="FT_ATOMIC_LOAD_UINT_RELAXED ( tp -> tp_version_tag ) == type_version",
        )
        changed_action = replace(
            rule.fast_action,
            body=rule.fast_action.body.replace(
                "res = PyStackRef_True", "res = PyStackRef_False"
            ),
        )
        changed_cache_part = replace(
            rule.parts[2],
            caches=(replace(rule.parts[2].caches[0], size=1),),
        )
        for changed in (
            replace(rule, guards=(changed_guard,)),
            replace(rule, fast_action=changed_action),
            replace(rule, parts=rule.parts[:2] + (changed_cache_part,) + rule.parts[3:]),
            replace(evidence, stability_protocol="no-invalidation-check"),
        ):
            with self.subTest(changed=changed):
                self.assertEqual(
                    match_rule(
                        changed if hasattr(changed, "fast_action") else rule,
                        construction_evidence=(
                            evidence if hasattr(changed, "fast_action") else changed
                        ),
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )
        missing_contract = replace(
            rule,
            fast_action=replace(rule.fast_action, trusted_contract=""),
        )
        self.assertEqual(
            match_rule(
                missing_contract, construction_evidence=evidence
            ).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(
            missing_contract, construction_evidence=evidence
        )
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_load_super_attr_uses_compiler_context_template_and_shadow(self) -> None:
        expected = {
            "LOAD_SUPER_ATTR_ATTR": (
                "plain-non-dunder-super-lookup",
                "SuperAttrPlain",
                "one-instruction-result+descriptor-events+exception",
            ),
            "LOAD_SUPER_ATTR_METHOD": (
                "method-following-call-super-lookup",
                "SuperAttrMethod",
                "following-call-or-call-kw-result+method-events+exception",
            ),
        }
        for name, rule in self.load_super_attr_rules.items():
            with self.subTest(name=name):
                evidence = self.load_super_attr_evidence[name]
                variant, kind, observation = expected[name]
                result = match_rule(rule, construction_evidence=evidence)
                self.assertEqual(result.status, MatchStatus.UNIQUE)
                self.assertEqual(
                    result.selected_template,
                    "load-super-attr.compiler-certified-context.v1",
                )
                bindings = dict(result.bindings)
                self.assertEqual(bindings["load_super_attr_variant"], variant)
                self.assertEqual(bindings["load_super_attr_kind"], kind)
                self.assertEqual(bindings["observation_boundary"], observation)
                plan = build_proof_plan(rule, construction_evidence=evidence)
                self.assertIs(plan.claim_kind, ProofClaimKind.REFINEMENT)
                self.assertEqual(plan.trust_status, TrustStatus.CONTRACTS_USED)
                self.assert_semantic_contract_bundle(plan)
                self.assertIsNotNone(artifact_for_plan(plan))
                self.assert_shadow_parity(
                    instantiate_rocq(
                        rule,
                        installation_report=self.installations,
                        construction_evidence=evidence,
                    ),
                    generate_legacy_rocq(rule, self.installations),
                )

    def test_load_super_attr_opcode_and_uops_are_alpha_invariant(self) -> None:
        for name, rule in self.load_super_attr_rules.items():
            with self.subTest(name=name):
                evidence = self.load_super_attr_evidence[name]
                mapping = {
                    part.name: f"_RENAMED_SUPER_{index}"
                    for index, part in enumerate(rule.parts)
                    if isinstance(part, UopPart)
                }
                action_uop = mapping[rule.fast_action.uop]
                renamed_name = f"RENAMED_{name}"
                renamed = replace(
                    rule,
                    name=renamed_name,
                    opcode=65460 if name.endswith("ATTR") else 65461,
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
                        replace(item, uop=mapping[item.uop])
                        for item in rule.exits
                    ),
                    runtime_effects=tuple(
                        replace(effect, uop=mapping[effect.uop])
                        for effect in rule.runtime_effects
                    ),
                    fast_action=replace(
                        rule.fast_action,
                        uop=action_uop,
                        trusted_contract=f"trusted:uop:{action_uop}",
                    ),
                )
                self.assertEqual(
                    normalize_rule(
                        rule, construction_evidence=evidence
                    ).fingerprint(),
                    normalize_rule(
                        renamed, construction_evidence=evidence
                    ).fingerprint(),
                )
                self.assertEqual(
                    match_rule(
                        renamed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNIQUE,
                )
                self.assertEqual(
                    artifact_for_plan(
                        build_proof_plan(rule, construction_evidence=evidence)
                    ),
                    artifact_for_plan(
                        build_proof_plan(renamed, construction_evidence=evidence)
                    ),
                )
                self.assertIn(
                    renamed_name,
                    instantiate_rocq(renamed, construction_evidence=evidence),
                )

    def test_load_super_attr_construction_mutations_fail_closed(self) -> None:
        report = self.load_super_attr_construction
        attr = self.load_super_attr_rules["LOAD_SUPER_ATTR_ATTR"]
        with self.assertRaisesRegex(ValueError, "compiler capability changed"):
            load_super_attr_construction_evidence(
                attr,
                replace(
                    report,
                    compiler=replace(
                        report.compiler, excludes_dunder_class=False
                    ),
                ),
            )
        with self.assertRaisesRegex(ValueError, "SourceEffect binding is incomplete"):
            changed_path = replace(
                report.installation_paths[0],
                binding_capability="missing-semantic-installer-binding",
            )
            load_super_attr_construction_evidence(
                attr,
                replace(
                    report,
                    installation_paths=(
                        changed_path,
                        report.installation_paths[1],
                    ),
                ),
            )
        with self.assertRaisesRegex(ValueError, "lookup contract changed"):
            load_super_attr_construction_evidence(
                attr,
                replace(
                    report,
                    super_protocol=replace(
                        report.super_protocol,
                        provider_contract_id="unreviewed-super-lookup",
                    ),
                ),
            )

    def test_load_super_attr_semantic_and_contract_mutations_fail_closed(self) -> None:
        for name, rule in self.load_super_attr_rules.items():
            with self.subTest(name=name):
                evidence = self.load_super_attr_evidence[name]
                changed_guard = replace(
                    rule.guards[0],
                    condition="global_super == ( PyObject * ) & PySuper_Type",
                )
                changed_action = replace(
                    rule.fast_action,
                    body=rule.fast_action.body.replace(
                        "_PySuper_Lookup", "_PySuper_Search"
                    ),
                )
                changed_effect = replace(
                    rule.runtime_effects[0], classification="internal_only"
                )
                for changed_rule in (
                    replace(rule, guards=(changed_guard,) + rule.guards[1:]),
                    replace(rule, fast_action=changed_action),
                    replace(rule, runtime_effects=(changed_effect,)),
                ):
                    self.assertEqual(
                        match_rule(
                            changed_rule, construction_evidence=evidence
                        ).status,
                        MatchStatus.UNSUPPORTED,
                    )
                changed_evidence = replace(
                    evidence, stability_protocol="uncertified-call-context"
                )
                self.assertEqual(
                    match_rule(
                        rule, construction_evidence=changed_evidence
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )
                missing_contract = replace(
                    rule,
                    fast_action=replace(rule.fast_action, trusted_contract=""),
                )
                self.assertEqual(
                    match_rule(
                        missing_contract, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNIQUE,
                )
                plan = build_proof_plan(
                    missing_contract, construction_evidence=evidence
                )
                self.assertEqual(plan.proof_status, ProofStatus.OPEN)
                self.assertEqual(
                    plan.trust_status, TrustStatus.CONTRACT_REQUIRED
                )

    def test_extended_call_opcode_and_uops_are_alpha_invariant(self) -> None:
        for name, rule in self.call_extended_rules.items():
            with self.subTest(name=name):
                evidence = self.call_extended_evidence[name]
                mapping = {
                    part.name: f"_RENAMED_EXTENDED_CALL_{index}"
                    for index, part in enumerate(rule.parts)
                    if isinstance(part, UopPart)
                }
                renamed_name = f"RENAMED_{name}"
                renamed = replace(
                    rule,
                    name=renamed_name,
                    opcode=65490,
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
                        replace(item, uop=mapping[item.uop])
                        for item in rule.exits
                    ),
                    runtime_effects=tuple(
                        replace(effect, uop=mapping[effect.uop])
                        for effect in rule.runtime_effects
                    ),
                    fast_action=(
                        replace(
                            rule.fast_action,
                            uop=f"macro:{renamed_name}",
                            trusted_contract=f"trusted:macro:{renamed_name}",
                        )
                        if rule.fast_action.kind == "macro"
                        else replace(
                            rule.fast_action,
                            uop=mapping[rule.fast_action.uop],
                            trusted_contract=(
                                f"trusted:uop:{mapping[rule.fast_action.uop]}"
                            ),
                        )
                    ),
                )
                self.assertEqual(
                    normalize_rule(
                        rule, construction_evidence=evidence
                    ).fingerprint(),
                    normalize_rule(
                        renamed, construction_evidence=evidence
                    ).fingerprint(),
                )
                result = match_rule(
                    renamed, construction_evidence=evidence
                )
                self.assertEqual(result.status, MatchStatus.UNIQUE)
                generated = instantiate_rocq(
                    renamed, construction_evidence=evidence
                )
                self.assertIn(renamed_name, generated)

    def test_extended_call_guard_effect_and_witness_mutations_fail_closed(
        self,
    ) -> None:
        with self.assertRaisesRegex(
            ValueError, "unsupported semantic CALL_KW capability schema"
        ):
            report = self.call_kw_constructions[
                CALL_KW_PYTHON_FRAME_CAPABILITY
            ]
            call_extended_construction_evidence(
                self.call_extended_rules["CALL_KW_PY"],
                call_kw_report=replace(report, schema_version=1),
            )
        with self.assertRaisesRegex(
            ValueError, "unsupported CALL_FUNCTION_EX construction schema"
        ):
            call_extended_construction_evidence(
                self.call_extended_rules["CALL_EX_PY"],
                call_ex_report=replace(
                    self.call_ex_construction, schema_version=1
                ),
            )
        positive = self.call_extended_rules["CALL_KW_PY"]
        positive_evidence = self.call_extended_evidence[positive.name]
        recursion_index = next(
            index
            for index, guard in enumerate(positive.guards)
            if "py_recursion_remaining" in guard.condition
        )
        missing_guard = replace(
            positive,
            guards=(
                positive.guards[:recursion_index]
                + positive.guards[recursion_index + 1 :]
            ),
            exits=(
                positive.exits[:recursion_index]
                + positive.exits[recursion_index + 1 :]
            ),
        )
        self.assertEqual(
            match_rule(
                missing_guard, construction_evidence=positive_evidence
            ).status,
            MatchStatus.UNSUPPORTED,
        )

        for name in ("CALL_KW_BOUND_METHOD", "CALL_EX_PY"):
            rule = self.call_extended_rules[name]
            evidence = self.call_extended_evidence[name]
            changed = replace(
                evidence, execution_protocol="mutated-frame-transfer"
            )
            with self.subTest(name=name, changed=changed):
                self.assertEqual(
                    match_rule(
                        rule, construction_evidence=changed
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )
            changed_effect = replace(
                rule.runtime_effects[0], classification="allocation_failure"
            )
            self.assertEqual(
                match_rule(
                    replace(
                        rule,
                        runtime_effects=(
                            changed_effect,
                            *rule.runtime_effects[1:],
                        ),
                    ),
                    construction_evidence=evidence,
                ).status,
                MatchStatus.UNSUPPORTED,
            )

    def test_non_python_extended_call_mutations_fail_closed(self) -> None:
        action_fragments = {
            "CALL_KW_NON_PY": "_Py_VectorCall_StackRefSteal",
            "CALL_EX_NON_PY_GENERAL": "PyObject_Call",
        }
        for name, fragment in action_fragments.items():
            rule = self.call_extended_rules[name]
            evidence = self.call_extended_evidence[name]
            with self.subTest(name=name, mutation="construction-protocol"):
                self.assertEqual(
                    match_rule(
                        rule,
                        construction_evidence=replace(
                            evidence,
                            execution_protocol="different direct-call protocol",
                        ),
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )
            with self.subTest(name=name, mutation="guard"):
                changed_guard = replace(
                    rule.guards[0], condition="different callable domain"
                )
                self.assertEqual(
                    match_rule(
                        replace(
                            rule,
                            guards=(changed_guard, *rule.guards[1:]),
                        ),
                        construction_evidence=evidence,
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )
            with self.subTest(name=name, mutation="action"):
                self.assertEqual(
                    match_rule(
                        replace(
                            rule,
                            fast_action=replace(
                                rule.fast_action,
                                body=rule.fast_action.body.replace(
                                    fragment, "changed_call_helper", 1
                                ),
                            ),
                        ),
                        construction_evidence=evidence,
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )
            with self.subTest(name=name, mutation="periodic-effect"):
                self.assertEqual(
                    match_rule(
                        replace(
                            rule,
                            runtime_effects=rule.runtime_effects[:-1],
                        ),
                        construction_evidence=evidence,
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )
            with self.subTest(name=name, mutation="contract"):
                plan = build_proof_plan(
                    rule,
                    construction_evidence=replace(
                        evidence,
                        remaining_contracts=evidence.remaining_contracts[:-1],
                    ),
                )
                self.assertEqual(plan.proof_status, ProofStatus.OPEN)
                self.assertEqual(
                    plan.trust_status, TrustStatus.CONTRACT_REQUIRED
                )

    def test_store_attr_variants_share_template_and_shadow(self) -> None:
        kinds = {
            "STORE_ATTR_SLOT": "ObjectSlot",
            "STORE_ATTR_INSTANCE_VALUE": "ManagedInline",
            "STORE_ATTR_WITH_HINT": "MaterializedDictHint",
        }
        for name, rule in self.store_attr_rules.items():
            with self.subTest(name=name):
                evidence = self.store_attr_evidence[name]
                result = match_rule(rule, construction_evidence=evidence)
                self.assertEqual(result.status, MatchStatus.UNIQUE)
                self.assertEqual(
                    result.selected_template,
                    "store-attr.versioned-mutation.v1",
                )
                self.assertEqual(
                    dict(result.bindings)["store_attr_kind"], kinds[name]
                )
                plan = build_proof_plan(
                    rule, construction_evidence=evidence
                )
                self.assertEqual(plan.trust_status, TrustStatus.CONTRACTS_USED)
                self.assert_source_frontier_contracts(plan, evidence)
                artifact = artifact_for_plan(plan)
                self.assertIsNotNone(artifact)
                assert artifact is not None
                self.assertEqual(
                    artifact.kernel_artifact,
                    "sequential/cpython_store_attr/StoreAttrCRISProof.vo",
                )
                self.assert_shadow_parity(
                    instantiate_rocq(
                        rule,
                        installation_report=self.installations,
                        construction_evidence=evidence,
                    ),
                    generate_legacy_rocq(rule, self.installations),
                )

    def test_store_attr_opcode_and_uops_are_alpha_invariant(self) -> None:
        for name, rule in self.store_attr_rules.items():
            with self.subTest(name=name):
                evidence = self.store_attr_evidence[name]
                mapping = {
                    part.name: f"_RENAMED_STORE_ATTR_{index}"
                    for index, part in enumerate(rule.parts)
                    if isinstance(part, UopPart)
                }
                renamed_name = f"RENAMED_{name}"
                action_uop = mapping[rule.fast_action.uop]
                renamed = replace(
                    rule,
                    name=renamed_name,
                    opcode=65515,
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
                        replace(item, uop=mapping[item.uop])
                        for item in rule.exits
                    ),
                    fast_action=replace(
                        rule.fast_action,
                        uop=action_uop,
                        trusted_contract=f"trusted:uop:{action_uop}",
                    ),
                )
                self.assertEqual(
                    normalize_rule(
                        rule, construction_evidence=evidence
                    ).fingerprint(),
                    normalize_rule(
                        renamed, construction_evidence=evidence
                    ).fingerprint(),
                )
                self.assertEqual(
                    match_rule(
                        renamed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNIQUE,
                )
                generated = instantiate_rocq(
                    renamed, construction_evidence=evidence
                )
                self.assertIn(
                    f'Definition opcode_name : string := "{renamed_name}".',
                    generated,
                )

    def test_store_attr_evidence_mutations_fail_closed(self) -> None:
        rule = self.store_attr_rules["STORE_ATTR_SLOT"]
        evidence = self.store_attr_evidence[rule.name]
        self.assertEqual(match_rule(rule).status, MatchStatus.UNSUPPORTED)
        for changed in (
            replace(evidence, producer_consumer_protocol="unjoined-cache"),
            replace(evidence, stability_protocol="type-version-only"),
            replace(evidence, execution_protocol="slot-without-write-effect"),
            replace(evidence, generic_operation=None),
        ):
            with self.subTest(changed=changed):
                self.assertEqual(
                    match_rule(
                        rule, construction_evidence=changed
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )

        slot = next(
            path for path in self.store_attr_construction.installation_paths
            if path.action.rocq_kind == "ObjectSlot"
        )
        changed_slot = replace(
            slot,
            cache_bindings=(
                replace(slot.cache_bindings[0], offset=99),
                *slot.cache_bindings[1:],
            ),
        )
        with self.assertRaisesRegex(ValueError, "physical cache layout changed"):
            store_attr_construction_evidence(
                rule,
                replace(
                    self.store_attr_construction,
                    installation_paths=tuple(
                        changed_slot if path is slot else path
                        for path in self.store_attr_construction.installation_paths
                    ),
                ),
                self.load_attr_invalidation,
            )

        type_invalidation = self.load_attr_invalidation.type_invalidation
        with self.assertRaisesRegex(ValueError, "type invalidation"):
            store_attr_construction_evidence(
                rule,
                self.store_attr_construction,
                replace(
                    self.load_attr_invalidation,
                    type_invalidation=replace(
                        type_invalidation, recursive_calls=()
                    ),
                ),
            )

    def test_store_attr_guard_action_and_contract_mutations_fail_closed(self) -> None:
        rule = self.store_attr_rules["STORE_ATTR_WITH_HINT"]
        evidence = self.store_attr_evidence[rule.name]
        changed_guard = replace(
            rule.guards[3],
            condition=rule.guards[3].condition.replace("hint >=", "hint <="),
        )
        changed_action = replace(
            rule.fast_action,
            body=rule.fast_action.body.replace(
                "_PyDict_NotifyEvent", "MUTATED_DICT_NOTIFICATION"
            ),
        )
        for changed in (
            replace(
                rule,
                guards=rule.guards[:3] + (changed_guard,) + rule.guards[4:],
            ),
            replace(rule, fast_action=changed_action),
        ):
            with self.subTest(changed=changed):
                self.assertEqual(
                    match_rule(
                        changed, construction_evidence=evidence
                    ).status,
                    MatchStatus.UNSUPPORTED,
                )

        missing_contract = replace(
            rule,
            fast_action=replace(rule.fast_action, trusted_contract=""),
        )
        self.assertEqual(
            match_rule(
                missing_contract, construction_evidence=evidence
            ).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(
            missing_contract, construction_evidence=evidence
        )
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_template_schema_has_no_opcode_or_uop_selector(self) -> None:
        names = {field.name for field in fields(ExtractionAdapterSpec)}
        self.assertNotIn("opcode", names)
        self.assertNotIn("opcode_name", names)
        self.assertNotIn("uop", names)

    def test_opcode_rename_preserves_match_and_generates_rocq(self) -> None:
        rule = self.rules["BINARY_OP_ADD_INT"]
        evidence = self.generic_evidence["BINARY_OP_ADD_INT"]
        renamed = replace(rule, name="A_NEW_SPECIALIZATION", opcode=65535)
        self.assertEqual(
            normalize_rule(rule, evidence).fingerprint(),
            normalize_rule(renamed, evidence).fingerprint(),
        )
        result = match_rule(renamed, evidence)
        self.assertEqual(result.status, MatchStatus.UNIQUE)
        generated = instantiate_rocq(renamed, evidence)
        self.assertIn('Definition opcode_name : string := "A_NEW_SPECIALIZATION".', generated)
        self.assertIn(
            "CompactIntBinaryTemplate.dispatch_matches_generic",
            generated,
        )

    def test_compact_int_generator_instantiates_parameterized_theorem(self) -> None:
        generated = instantiate_rocq(
            self.rules["BINARY_OP_ADD_INT"],
            self.generic_evidence["BINARY_OP_ADD_INT"],
        )
        self.assertIn(
            "Require Import Specialization PureBinaryTemplate.",
            generated,
        )
        self.assertIn(
            "Definition extracted_template_instance :\n"
            "      CompactIntBinaryTemplate.Instance",
            generated,
        )
        self.assertIn(
            "CompactIntBinaryTemplate.guarded_refinement",
            generated,
        )
        self.assertIn(
            "CompactIntBinaryTemplate.proof_obligations",
            generated,
        )
        self.assertIn(
            "CompactIntBinaryTemplate.conditional_contextual_refinement",
            generated,
        )
        self.assertIn(
            "CompactIntBinaryTemplate.dispatch_matches_generic",
            generated,
        )

    def test_all_uop_alpha_renaming_preserves_fingerprint(self) -> None:
        for name, rule in self.rules.items():
            with self.subTest(name=name):
                evidence = self.generic_evidence[name]
                uop_names = [part.name for part in rule.parts if isinstance(part, UopPart)]
                mapping = {old: f"_ALPHA_{index}" for index, old in enumerate(uop_names)}
                action_uop = mapping[rule.fast_action.uop]
                parts = tuple(
                    replace(part, name=mapping[part.name])
                    if isinstance(part, UopPart)
                    else part
                    for part in rule.parts
                )
                guards = tuple(
                    replace(guard, uop=mapping[guard.uop]) for guard in rule.guards
                )
                exits = tuple(
                    replace(item, uop=mapping[item.uop]) for item in rule.exits
                )
                effects = tuple(
                    replace(item, uop=mapping[item.uop]) for item in rule.runtime_effects
                )
                contract = rule.fast_action.trusted_contract
                if contract.startswith("trusted:uop:"):
                    contract = f"trusted:uop:{action_uop}"
                action = replace(
                    rule.fast_action,
                    uop=action_uop,
                    trusted_contract=contract,
                )
                renamed = replace(
                    rule,
                    name="RENAMED_OPCODE",
                    parts=parts,
                    guards=guards,
                    exits=exits,
                    runtime_effects=effects,
                    fast_action=action,
                )
                self.assertEqual(
                    normalize_rule(rule, evidence).fingerprint(),
                    normalize_rule(renamed, evidence).fingerprint(),
                )
                self.assertEqual(
                    match_rule(renamed, evidence).status, MatchStatus.UNIQUE
                )
                instantiate_rocq(renamed, evidence)

    def test_guard_weakening_is_rejected_and_links_formal_witness(self) -> None:
        rule = self.rules["BINARY_OP_ADD_INT"]
        changed_guard = replace(rule.guards[0], predicate="PyLong_Check")
        changed = replace(rule, guards=(changed_guard,) + rule.guards[1:])
        result = match_rule(changed, self.generic_evidence[rule.name])
        self.assertEqual(result.status, MatchStatus.UNSUPPORTED)
        self.assertTrue(any("predicate" in item.reason for item in result.rejections))
        self.assertTrue(result.rejections)

    def test_helper_operation_mismatch_is_rejected(self) -> None:
        rule = self.rules["BINARY_OP_ADD_INT"]
        action = replace(rule.fast_action, helper="_PyCompactLong_Subtract")
        result = match_rule(
            replace(rule, fast_action=action), self.generic_evidence[rule.name]
        )
        self.assertEqual(result.status, MatchStatus.UNSUPPORTED)
        self.assertTrue(any("disagrees" in item.reason for item in result.rejections))

    def test_semantic_operation_mismatch_is_rejected(self) -> None:
        rule = self.rules["BINARY_OP_ADD_INT"]
        action = replace(rule.fast_action, semantic_operation="subtract")
        result = match_rule(
            replace(rule, fast_action=action), self.generic_evidence[rule.name]
        )
        self.assertEqual(result.status, MatchStatus.UNSUPPORTED)
        self.assertTrue(any("disagrees" in item.reason for item in result.rejections))

    def test_generic_operation_evidence_is_required_and_checked(self) -> None:
        rule = self.rules["BINARY_OP_ADD_FLOAT"]
        missing = match_rule(rule)
        self.assertEqual(missing.status, MatchStatus.UNSUPPORTED)
        self.assertTrue(missing.rejections)
        wrong = GenericOperationEvidence(
            operation="subtract",
            switch_cases=("NB_SUBTRACT",),
            provenance=("synthetic mutation",),
        )
        result = match_rule(rule, wrong)
        self.assertEqual(result.status, MatchStatus.UNSUPPORTED)
        self.assertTrue(result.rejections)

    def test_generic_operation_comes_from_installation_switch_cases(self) -> None:
        expected_cases = {
            "add": ("NB_ADD", "NB_INPLACE_ADD"),
            "multiply": ("NB_MULTIPLY", "NB_INPLACE_MULTIPLY"),
            "subtract": ("NB_SUBTRACT", "NB_INPLACE_SUBTRACT"),
        }
        for name, evidence in self.generic_evidence.items():
            with self.subTest(name=name):
                self.assertEqual(
                    evidence.switch_cases, expected_cases[evidence.operation]
                )
                self.assertTrue(
                    all("Python/specialize.c:" in item for item in evidence.provenance)
                )

    def test_missing_contract_is_open_not_failure_region(self) -> None:
        rule = self.rules["BINARY_OP_ADD_FLOAT"]
        action = replace(rule.fast_action, trusted_contract="")
        changed = replace(rule, fast_action=action)
        evidence = self.generic_evidence[rule.name]
        self.assertEqual(match_rule(changed, evidence).status, MatchStatus.UNIQUE)
        plan = build_proof_plan(changed, generic_evidence=evidence)
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)
        with self.assertRaises(CodegenError):
            instantiate_rocq(changed, evidence)

    def test_custom_leaf_adapter_lists_are_not_proof_inputs(self) -> None:
        result = match_rule(
            self.rules["BINARY_OP_ADD_INT"],
            self.generic_evidence["BINARY_OP_ADD_INT"],
            adapters=(object(),),
        )
        self.assertEqual(result.status, MatchStatus.UNSUPPORTED)
        self.assertIsNone(result.selected_template)
        self.assertTrue(
            any("custom leaf adapter lists" in item.reason for item in result.rejections)
        )

    def test_template_instantiation_has_shadow_text_parity(self) -> None:
        for name, rule in self.rules.items():
            with self.subTest(name=name):
                self.assert_shadow_parity(
                    instantiate_rocq(
                        rule, self.generic_evidence[name], self.installations
                    ),
                    generate_legacy_rocq(rule, self.installations),
                )

    def test_unpack_rules_match_and_generate_without_name_dispatch(self) -> None:
        expected = {
            "UNPACK_SEQUENCE_TUPLE": "sequence.unpack-exact-tuple.v1",
            "UNPACK_SEQUENCE_LIST": "sequence.unpack-exact-list.v1",
            "UNPACK_SEQUENCE_TWO_TUPLE": "sequence.unpack-exact-two-tuple.v1",
        }
        for name, rule in self.unpack_rules.items():
            with self.subTest(name=name):
                evidence = self.unpack_evidence[name]
                result = match_rule(rule, unpack_evidence=evidence)
                self.assertEqual(result.status, MatchStatus.UNIQUE)
                self.assertEqual(result.selected_template, expected[name])
                plan = build_proof_plan(rule, unpack_evidence=evidence)
                self.assertEqual(plan.proof_status, ProofStatus.OPEN)
                self.assertEqual(plan.trust_status, TrustStatus.CONTRACTS_USED)
                self.assertIn("Python/specialize.c", " ".join(plan.source_evidence))
                self.assert_shadow_parity(
                    instantiate_rocq(
                        rule,
                        installation_report=self.installations,
                        unpack_evidence=evidence,
                    ),
                    generate_legacy_rocq(rule, self.installations),
                )

    def test_unpack_opcode_uop_and_stack_names_are_alpha_invariant(self) -> None:
        for name, rule in self.unpack_rules.items():
            with self.subTest(name=name):
                evidence = self.unpack_evidence[name]
                uop_names = [
                    part.name for part in rule.parts if isinstance(part, UopPart)
                ]
                mapping = {
                    old: f"_RENAMED_UNPACK_UOP_{index}"
                    for index, old in enumerate(uop_names)
                }
                action_uop = mapping[rule.fast_action.uop]

                def rename_stack(stack):
                    return replace(
                        stack,
                        inputs=tuple(
                            replace(slot, name=f"input_{index}")
                            for index, slot in enumerate(stack.inputs)
                        ),
                        outputs=tuple(
                            replace(slot, name=f"output_{index}")
                            for index, slot in enumerate(stack.outputs)
                        ),
                    )

                parts = tuple(
                    replace(
                        part,
                        name=mapping[part.name],
                        stack=rename_stack(part.stack),
                    )
                    if isinstance(part, UopPart)
                    else part
                    for part in rule.parts
                )
                guards = tuple(
                    replace(
                        guard,
                        uop=mapping[guard.uop],
                        operands=tuple(
                            f"operand_{index}"
                            for index, _ in enumerate(guard.operands)
                        ),
                        condition=guard.condition.replace("seq_o", "renamed_seq"),
                    )
                    for guard in rule.guards
                )
                exits = tuple(
                    replace(
                        item,
                        uop=mapping[item.uop],
                        condition=item.condition.replace("seq_o", "renamed_seq"),
                    )
                    for item in rule.exits
                )
                action = replace(
                    rule.fast_action,
                    uop=action_uop,
                    inputs=tuple(
                        f"input_{index}"
                        for index, _ in enumerate(rule.fast_action.inputs)
                    ),
                    outputs=tuple(
                        f"output_{index}"
                        for index, _ in enumerate(rule.fast_action.outputs)
                    ),
                    body=rule.fast_action.body.replace("seq_o", "renamed_seq"),
                    trusted_contract=f"trusted:uop:{action_uop}",
                )
                renamed = replace(
                    rule,
                    name="NEW_UNPACK_SPECIALIZATION",
                    opcode=65533,
                    parts=parts,
                    guards=guards,
                    exits=exits,
                    fast_action=action,
                )
                self.assertEqual(
                    normalize_rule(rule, unpack_evidence=evidence).fingerprint(),
                    normalize_rule(renamed, unpack_evidence=evidence).fingerprint(),
                )
                self.assertEqual(
                    match_rule(renamed, unpack_evidence=evidence).status,
                    MatchStatus.UNIQUE,
                )
                instantiate_rocq(renamed, unpack_evidence=evidence)

    def test_unpack_weakened_guard_is_rejected_with_formal_witness(self) -> None:
        rule = self.unpack_rules["UNPACK_SEQUENCE_TUPLE"]
        guard = replace(rule.guards[0], predicate="PyTuple_Check")
        changed = replace(rule, guards=(guard,) + rule.guards[1:])
        result = match_rule(
            changed, unpack_evidence=self.unpack_evidence[rule.name]
        )
        self.assertEqual(result.status, MatchStatus.UNSUPPORTED)
        self.assertTrue(result.rejections)

    def test_unpack_arity_and_variable_output_mutations_are_rejected(self) -> None:
        two = self.unpack_rules["UNPACK_SEQUENCE_TWO_TUPLE"]
        arity_guard = replace(
            two.guards[1], condition="PyTuple_GET_SIZE ( seq_o ) != 3"
        )
        changed_arity = replace(
            two, guards=(two.guards[0], arity_guard)
        )
        self.assertEqual(
            match_rule(
                changed_arity, unpack_evidence=self.unpack_evidence[two.name]
            ).status,
            MatchStatus.UNSUPPORTED,
        )

        dynamic = self.unpack_rules["UNPACK_SEQUENCE_TUPLE"]
        action_index = next(
            index
            for index, part in enumerate(dynamic.parts)
            if isinstance(part, UopPart) and part.name == dynamic.fast_action.uop
        )
        part = dynamic.parts[action_index]
        changed_output = replace(part.stack.outputs[0], size="oparg + 1")
        changed_part = replace(
            part,
            stack=replace(part.stack, outputs=(changed_output,)),
        )
        parts = list(dynamic.parts)
        parts[action_index] = changed_part
        changed_stack = replace(dynamic, parts=tuple(parts))
        self.assertEqual(
            match_rule(
                changed_stack,
                unpack_evidence=self.unpack_evidence[dynamic.name],
            ).status,
            MatchStatus.UNSUPPORTED,
        )

    def test_unpack_installation_evidence_is_required_and_bound(self) -> None:
        rule = self.unpack_rules["UNPACK_SEQUENCE_TWO_TUPLE"]
        self.assertEqual(match_rule(rule).status, MatchStatus.UNSUPPORTED)
        wrong = UnpackSequenceEvidence(
            container_kind="exact-tuple",
            arity_mode="fixed",
            fixed_arity=3,
            exact_type_predicate="PyTuple_CheckExact ( seq )",
            arity_gate="PyTuple_GET_SIZE ( seq ) != oparg",
            provenance=("synthetic mutation",),
        )
        self.assertEqual(
            match_rule(rule, unpack_evidence=wrong).status,
            MatchStatus.UNSUPPORTED,
        )

    def test_unpack_missing_contract_is_open_not_failure_region(self) -> None:
        rule = self.unpack_rules["UNPACK_SEQUENCE_LIST"]
        changed = replace(
            rule,
            fast_action=replace(rule.fast_action, trusted_contract=""),
        )
        evidence = self.unpack_evidence[rule.name]
        self.assertEqual(
            match_rule(changed, unpack_evidence=evidence).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(changed, unpack_evidence=evidence)
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_truthiness_rules_match_one_shared_template_and_shadow(self) -> None:
        expected_kinds = {
            "TO_BOOL_BOOL": "KBool",
            "TO_BOOL_INT": "KInt",
            "TO_BOOL_LIST": "KList",
            "TO_BOOL_NONE": "KNone",
            "TO_BOOL_STR": "KString",
        }
        for name, rule in self.truthiness_rules.items():
            with self.subTest(name=name):
                evidence = self.truthiness_evidence[name]
                result = match_rule(rule, truth_evidence=evidence)
                self.assertEqual(result.status, MatchStatus.UNIQUE)
                self.assertEqual(
                    result.selected_template, "truthiness.exact-value.v1"
                )
                self.assertEqual(
                    dict(result.bindings)["truth_kind"], expected_kinds[name]
                )
                plan = build_proof_plan(rule, truth_evidence=evidence)
                self.assertEqual(plan.proof_status, ProofStatus.OPEN)
                self.assertEqual(plan.trust_status, TrustStatus.CONTRACTS_USED)
                generated = instantiate_rocq(
                    rule,
                    installation_report=self.installations,
                    truth_evidence=evidence,
                )
                self.assert_shadow_parity(
                    generated, generate_legacy_rocq(rule, self.installations)
                )

    def test_truthiness_opcode_and_uop_names_are_alpha_invariant(self) -> None:
        for name, rule in self.truthiness_rules.items():
            with self.subTest(name=name):
                evidence = self.truthiness_evidence[name]
                names = [
                    part.name
                    for part in rule.parts
                    if isinstance(part, UopPart)
                ]
                mapping = {
                    old: f"_RENAMED_TRUTH_UOP_{index}"
                    for index, old in enumerate(names)
                }
                action_uop = mapping[rule.fast_action.uop]
                parts = tuple(
                    replace(part, name=mapping[part.name])
                    if isinstance(part, UopPart)
                    else part
                    for part in rule.parts
                )
                guards = tuple(
                    replace(guard, uop=mapping[guard.uop])
                    for guard in rule.guards
                )
                exits = tuple(
                    replace(item, uop=mapping[item.uop])
                    for item in rule.exits
                )
                contract = rule.fast_action.trusted_contract
                if contract.startswith("trusted:uop:"):
                    contract = f"trusted:uop:{action_uop}"
                renamed = replace(
                    rule,
                    name="NEW_EXACT_TRUTHINESS",
                    opcode=65532,
                    parts=parts,
                    guards=guards,
                    exits=exits,
                    fast_action=replace(
                        rule.fast_action,
                        uop=action_uop,
                        trusted_contract=contract,
                    ),
                )
                self.assertEqual(
                    normalize_rule(
                        rule, truth_evidence=evidence
                    ).fingerprint(),
                    normalize_rule(
                        renamed, truth_evidence=evidence
                    ).fingerprint(),
                )
                self.assertEqual(
                    match_rule(
                        renamed, truth_evidence=evidence
                    ).status,
                    MatchStatus.UNIQUE,
                )
                instantiate_rocq(renamed, truth_evidence=evidence)

    def test_truthiness_installation_evidence_is_required_and_checked(self) -> None:
        rule = self.truthiness_rules["TO_BOOL_INT"]
        self.assertEqual(match_rule(rule).status, MatchStatus.UNSUPPORTED)
        evidence = self.truthiness_evidence[rule.name]
        wrong = TruthinessEvidence(
            value_domain="exact-string",
            selector_predicate="PyUnicode_CheckExact",
            installation_locations=evidence.installation_locations,
            provenance=("synthetic selector mutation",),
        )
        result = match_rule(rule, truth_evidence=wrong)
        self.assertEqual(result.status, MatchStatus.UNSUPPORTED)
        self.assertTrue(
            any("truthiness components" in item.reason for item in result.rejections)
        )

    def test_truthiness_guard_and_action_mutations_are_rejected(self) -> None:
        rule = self.truthiness_rules["TO_BOOL_INT"]
        evidence = self.truthiness_evidence[rule.name]
        weak_guard = replace(rule.guards[0], predicate="PyLong_Check")
        self.assertEqual(
            match_rule(
                replace(rule, guards=(weak_guard,)),
                truth_evidence=evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )
        changed_action = replace(
            rule.fast_action,
            body=rule.fast_action.body.replace(
                "_PyLong_IsZero", "_PyLong_IsPositive"
            ),
        )
        self.assertEqual(
            match_rule(
                replace(rule, fast_action=changed_action),
                truth_evidence=evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )

    def test_truthiness_missing_contract_is_open_not_failure_region(self) -> None:
        rule = self.truthiness_rules["TO_BOOL_LIST"]
        evidence = self.truthiness_evidence[rule.name]
        changed = replace(
            rule,
            fast_action=replace(rule.fast_action, trusted_contract=""),
        )
        self.assertEqual(
            match_rule(changed, truth_evidence=evidence).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(changed, truth_evidence=evidence)
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_comparison_rules_match_one_shared_template_and_shadow(self) -> None:
        expected_kinds = {
            "COMPARE_OP_INT": "CInt",
            "COMPARE_OP_FLOAT": "CFloat",
            "COMPARE_OP_STR": "CString",
        }
        for name, rule in self.comparison_rules.items():
            with self.subTest(name=name):
                evidence = self.comparison_evidence[name]
                result = match_rule(rule, comparison_evidence=evidence)
                self.assertEqual(result.status, MatchStatus.UNIQUE)
                self.assertEqual(
                    result.selected_template, "comparison.exact-value.v1"
                )
                self.assertEqual(
                    dict(result.bindings)["comparison_kind"],
                    expected_kinds[name],
                )
                plan = build_proof_plan(rule, comparison_evidence=evidence)
                self.assertEqual(plan.proof_status, ProofStatus.OPEN)
                self.assertEqual(plan.trust_status, TrustStatus.CONTRACTS_USED)
                self.assert_shadow_parity(
                    instantiate_rocq(
                        rule,
                        installation_report=self.installations,
                        comparison_evidence=evidence,
                    ),
                    generate_legacy_rocq(rule, self.installations),
                )

    def test_comparison_opcode_and_uop_names_are_alpha_invariant(self) -> None:
        for name, rule in self.comparison_rules.items():
            with self.subTest(name=name):
                evidence = self.comparison_evidence[name]
                names = [
                    part.name
                    for part in rule.parts
                    if isinstance(part, UopPart)
                ]
                mapping = {
                    old: f"_RENAMED_COMPARE_UOP_{index}"
                    for index, old in enumerate(names)
                }
                action_uop = mapping[rule.fast_action.uop]
                renamed = replace(
                    rule,
                    name="NEW_EXACT_COMPARISON",
                    opcode=65531,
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
                        replace(item, uop=mapping[item.uop])
                        for item in rule.exits
                    ),
                    fast_action=replace(
                        rule.fast_action,
                        uop=action_uop,
                        trusted_contract=f"trusted:uop:{action_uop}",
                    ),
                )
                self.assertEqual(
                    normalize_rule(
                        rule, comparison_evidence=evidence
                    ).fingerprint(),
                    normalize_rule(
                        renamed, comparison_evidence=evidence
                    ).fingerprint(),
                )
                self.assertEqual(
                    match_rule(
                        renamed, comparison_evidence=evidence
                    ).status,
                    MatchStatus.UNIQUE,
                )
                instantiate_rocq(
                    renamed, comparison_evidence=evidence
                )

    def test_comparison_installation_evidence_is_required_and_checked(self) -> None:
        rule = self.comparison_rules["COMPARE_OP_STR"]
        self.assertEqual(match_rule(rule).status, MatchStatus.UNSUPPORTED)
        evidence = self.comparison_evidence[rule.name]
        wrong = ComparisonEvidence(
            value_domain=evidence.value_domain,
            selector_invariant="all-comparisons",
            installation_locations=evidence.installation_locations,
            provenance=("synthetic selector mutation",),
        )
        result = match_rule(rule, comparison_evidence=wrong)
        self.assertEqual(result.status, MatchStatus.UNSUPPORTED)
        self.assertTrue(
            any("comparison-domain" in item.reason for item in result.rejections)
        )

    def test_comparison_guard_and_action_mutations_are_rejected(self) -> None:
        rule = self.comparison_rules["COMPARE_OP_INT"]
        evidence = self.comparison_evidence[rule.name]
        weak_guard = replace(rule.guards[0], predicate="PyLong_Check")
        self.assertEqual(
            match_rule(
                replace(rule, guards=(weak_guard, rule.guards[1])),
                comparison_evidence=evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )
        changed_action = replace(
            rule.fast_action,
            body=rule.fast_action.body.replace(
                "COMPARISON_BIT", "MUTATED_COMPARISON"
            ),
        )
        self.assertEqual(
            match_rule(
                replace(rule, fast_action=changed_action),
                comparison_evidence=evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )

    def test_comparison_missing_contract_is_open_not_failure_region(self) -> None:
        rule = self.comparison_rules["COMPARE_OP_FLOAT"]
        evidence = self.comparison_evidence[rule.name]
        changed = replace(
            rule,
            fast_action=replace(rule.fast_action, trusted_contract=""),
        )
        self.assertEqual(
            match_rule(changed, comparison_evidence=evidence).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(changed, comparison_evidence=evidence)
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)

    def test_direct_subscripts_match_one_shared_template_and_shadow(self) -> None:
        expected = {
            "BINARY_OP_SUBSCR_LIST_INT": "KListInt",
            "BINARY_OP_SUBSCR_TUPLE_INT": "KTupleInt",
            "BINARY_OP_SUBSCR_STR_INT": "KStrInt",
            "BINARY_OP_SUBSCR_USTR_INT": "KUstrInt",
            "BINARY_OP_SUBSCR_DICT": "KDict",
            "BINARY_OP_SUBSCR_LIST_SLICE": "KListSlice",
        }
        for name, rule in self.subscript_rules.items():
            with self.subTest(name=name):
                generic = self.subscript_generic_evidence[name]
                evidence = self.subscript_evidence[name]
                result = match_rule(
                    rule, generic, subscript_evidence=evidence
                )
                self.assertEqual(result.status, MatchStatus.UNIQUE)
                self.assertEqual(
                    result.selected_template, "subscript.direct.v1"
                )
                self.assertEqual(
                    dict(result.bindings)["subscript_kind"], expected[name]
                )
                plan = build_proof_plan(
                    rule,
                    generic_evidence=generic,
                    subscript_evidence=evidence,
                )
                self.assertEqual(plan.proof_status, ProofStatus.OPEN)
                self.assertEqual(plan.trust_status, TrustStatus.CONTRACTS_USED)
                self.assert_shadow_parity(
                    instantiate_rocq(
                        rule,
                        generic_evidence=generic,
                        installation_report=self.installations,
                        subscript_evidence=evidence,
                    ),
                    generate_legacy_rocq(rule, self.installations),
                )

    def test_direct_subscript_opcode_and_uop_names_are_alpha_invariant(self) -> None:
        for name, rule in self.subscript_rules.items():
            with self.subTest(name=name):
                generic = self.subscript_generic_evidence[name]
                evidence = self.subscript_evidence[name]
                uop_names = [
                    part.name
                    for part in rule.parts
                    if isinstance(part, UopPart)
                ]
                mapping = {
                    old: f"_RENAMED_SUBSCRIPT_UOP_{index}"
                    for index, old in enumerate(uop_names)
                }
                action_uop = mapping[rule.fast_action.uop]
                renamed = replace(
                    rule,
                    name="NEW_DIRECT_SUBSCRIPT",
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
                        replace(item, uop=mapping[item.uop])
                        for item in rule.exits
                    ),
                    runtime_effects=tuple(
                        replace(item, uop=mapping[item.uop])
                        for item in rule.runtime_effects
                    ),
                    fast_action=replace(
                        rule.fast_action,
                        uop=action_uop,
                        trusted_contract=f"trusted:uop:{action_uop}",
                    ),
                )
                self.assertEqual(
                    normalize_rule(
                        rule,
                        generic,
                        subscript_evidence=evidence,
                    ).fingerprint(),
                    normalize_rule(
                        renamed,
                        generic,
                        subscript_evidence=evidence,
                    ).fingerprint(),
                )
                self.assertEqual(
                    match_rule(
                        renamed,
                        generic,
                        subscript_evidence=evidence,
                    ).status,
                    MatchStatus.UNIQUE,
                )
                instantiate_rocq(
                    renamed,
                    generic_evidence=generic,
                    subscript_evidence=evidence,
                )

    def test_direct_subscript_evidence_is_required_and_checked(self) -> None:
        rule = self.subscript_rules["BINARY_OP_SUBSCR_STR_INT"]
        generic = self.subscript_generic_evidence[rule.name]
        self.assertEqual(
            match_rule(rule, generic).status, MatchStatus.UNSUPPORTED
        )
        evidence = self.subscript_evidence[rule.name]
        wrong = SubscriptEvidence(
            variant_id="unicode-int",
            installation_locations=evidence.installation_locations,
            provenance=("synthetic compact-ascii branch mutation",),
        )
        self.assertEqual(
            match_rule(
                rule, generic, subscript_evidence=wrong
            ).status,
            MatchStatus.UNSUPPORTED,
        )
        wrong_generic = GenericOperationEvidence(
            operation="add",
            switch_cases=("NB_ADD",),
            provenance=("synthetic generic selector mutation",),
        )
        with self.assertRaisesRegex(
            ValueError, "selector evidence disagrees on generic operation"
        ):
            match_rule(
                rule, wrong_generic, subscript_evidence=evidence
            )

    def test_direct_subscript_guard_action_and_effect_mutations_are_rejected(self) -> None:
        tuple_rule = self.subscript_rules["BINARY_OP_SUBSCR_TUPLE_INT"]
        tuple_generic = self.subscript_generic_evidence[tuple_rule.name]
        tuple_evidence = self.subscript_evidence[tuple_rule.name]
        changed_bound = replace(
            tuple_rule.guards[-1],
            condition="index >= PyList_GET_SIZE ( tuple )",
        )
        self.assertEqual(
            match_rule(
                replace(
                    tuple_rule,
                    guards=tuple_rule.guards[:-1] + (changed_bound,),
                ),
                tuple_generic,
                subscript_evidence=tuple_evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )
        changed_action = replace(
            tuple_rule.fast_action,
            body=tuple_rule.fast_action.body.replace(
                "PyTuple_GET_ITEM", "MUTATED_GET_ITEM"
            ),
        )
        self.assertEqual(
            match_rule(
                replace(tuple_rule, fast_action=changed_action),
                tuple_generic,
                subscript_evidence=tuple_evidence,
            ).status,
            MatchStatus.UNSUPPORTED,
        )

        dict_rule = self.subscript_rules["BINARY_OP_SUBSCR_DICT"]
        self.assertEqual(
            match_rule(
                replace(dict_rule, runtime_effects=()),
                self.subscript_generic_evidence[dict_rule.name],
                subscript_evidence=self.subscript_evidence[dict_rule.name],
            ).status,
            MatchStatus.UNSUPPORTED,
        )

    def test_direct_subscript_missing_contract_is_open_not_failure_region(self) -> None:
        rule = self.subscript_rules["BINARY_OP_SUBSCR_LIST_SLICE"]
        generic = self.subscript_generic_evidence[rule.name]
        evidence = self.subscript_evidence[rule.name]
        changed = replace(
            rule,
            fast_action=replace(rule.fast_action, trusted_contract=""),
        )
        self.assertEqual(
            match_rule(
                changed, generic, subscript_evidence=evidence
            ).status,
            MatchStatus.UNIQUE,
        )
        plan = build_proof_plan(
            changed,
            generic_evidence=generic,
            subscript_evidence=evidence,
        )
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)


if __name__ == "__main__":
    unittest.main()
