"""Opcode-name Rocq dispatch retained only as a migration oracle.

The automatic prover in :mod:`tools.cpython_specialize.templates` must never
import this module. It selects proof templates from normalized source
structure and calls ``generate_template_rocq`` instead. This registry exists
for regression tests and explicitly legacy reports/CLIs while the old
hand-enumerated artifacts remain useful as byte-for-byte oracles.
"""

from __future__ import annotations

from . import rocq_codegen as _codegen
from .installations import InstallationReport
from .ir import SpecializationRule


CodegenError = _codegen.CodegenError


def _backends(
    generator: _codegen.RocqBackend, names: tuple[str, ...]
) -> dict[str, _codegen.RocqBackend]:
    return dict.fromkeys(names, generator)


LEGACY_ROCQ_BACKENDS: dict[str, _codegen.RocqBackend] = {
    "BINARY_OP_EXTEND": _codegen._generate_binary_extend_certificate_wrapper,
    "CALL_ALLOC_AND_ENTER_INIT": _codegen._generate_final_rule,
    **_backends(_codegen._generate_float_binary, (
        "BINARY_OP_ADD_FLOAT", "BINARY_OP_MULTIPLY_FLOAT",
        "BINARY_OP_SUBTRACT_FLOAT",
    )),
    **_backends(_codegen._generate_int_binary, (
        "BINARY_OP_ADD_INT", "BINARY_OP_MULTIPLY_INT",
        "BINARY_OP_SUBTRACT_INT",
    )),
    **_backends(_codegen._generate_unicode_add, (
        "BINARY_OP_ADD_UNICODE", "BINARY_OP_INPLACE_ADD_UNICODE",
    )),
    **_backends(_codegen._generate_binary_subscript, (
        "BINARY_OP_SUBSCR_DICT", "BINARY_OP_SUBSCR_LIST_INT",
        "BINARY_OP_SUBSCR_LIST_SLICE", "BINARY_OP_SUBSCR_STR_INT",
        "BINARY_OP_SUBSCR_TUPLE_INT", "BINARY_OP_SUBSCR_USTR_INT",
    )),
    "BINARY_OP_SUBSCR_GETITEM": _codegen._generate_binary_subscr_getitem,
    **_backends(_codegen._generate_python_call, (
        "CALL_BOUND_METHOD_EXACT_ARGS", "CALL_BOUND_METHOD_GENERAL",
        "CALL_PY_EXACT_ARGS", "CALL_PY_GENERAL",
    )),
    **_backends(_codegen._generate_call_fixed_purpose, (
        "CALL_BUILTIN_O", "CALL_LEN",
    )),
    **_backends(_codegen._generate_call_builtin_fast, (
        "CALL_BUILTIN_FAST", "CALL_BUILTIN_FAST_WITH_KEYWORDS",
    )),
    **_backends(_codegen._generate_call_purpose, (
        "CALL_BUILTIN_CLASS", "CALL_ISINSTANCE", "CALL_LIST_APPEND",
    )),
    "CALL_EX_NON_PY_GENERAL": _codegen._generate_call_ex_non_py,
    **_backends(_codegen._generate_call_method_descriptor, (
        "CALL_METHOD_DESCRIPTOR_FAST",
        "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
        "CALL_METHOD_DESCRIPTOR_NOARGS", "CALL_METHOD_DESCRIPTOR_O",
    )),
    **_backends(_codegen._generate_call_kw, (
        "CALL_KW_NON_PY", "CALL_KW_PY",
    )),
    "CALL_NON_PY_GENERAL": _codegen._generate_call_non_py_general,
    **_backends(_codegen._generate_call_one_arg, (
        "CALL_STR_1", "CALL_TUPLE_1", "CALL_TYPE_1",
    )),
    **_backends(_codegen._generate_compare, (
        "COMPARE_OP_FLOAT", "COMPARE_OP_INT", "COMPARE_OP_STR",
    )),
    **_backends(_codegen._generate_contains_op, (
        "CONTAINS_OP_DICT", "CONTAINS_OP_SET",
    )),
    **_backends(_codegen._generate_get_iter, (
        "GET_ITER_SELF", "GET_ITER_VIRTUAL",
    )),
    **_backends(_codegen._generate_control_flow, (
        "JUMP_BACKWARD_JIT", "JUMP_BACKWARD_NO_JIT",
        "RESUME_CHECK", "RESUME_CHECK_JIT",
    )),
    **_backends(_codegen._generate_for_iter, (
        "FOR_ITER_GEN", "FOR_ITER_LIST", "FOR_ITER_RANGE",
        "FOR_ITER_TUPLE", "FOR_ITER_VIRTUAL",
    )),
    **_backends(_codegen._generate_send, (
        "SEND_ASYNC_GEN", "SEND_GEN", "SEND_VIRTUAL",
    )),
    **_backends(_codegen._generate_load_attr_callable, (
        "LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN", "LOAD_ATTR_PROPERTY",
    )),
    **_backends(_codegen._generate_load_attr_class, (
        "LOAD_ATTR_CLASS", "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK",
    )),
    "UNPACK_SEQUENCE_TUPLE": _codegen._generate_unpack_tuple,
    "UNPACK_SEQUENCE_LIST": _codegen._generate_unpack_list,
    "UNPACK_SEQUENCE_TWO_TUPLE": _codegen._generate_unpack_two_tuple,
    "LOAD_ATTR_INSTANCE_VALUE": _codegen._generate_load_attr_instance_value,
    **_backends(_codegen._generate_load_attr_method, (
        "LOAD_ATTR_METHOD_LAZY_DICT", "LOAD_ATTR_METHOD_NO_DICT",
        "LOAD_ATTR_METHOD_WITH_VALUES", "LOAD_ATTR_NONDESCRIPTOR_NO_DICT",
        "LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES",
    )),
    "LOAD_ATTR_MODULE": _codegen._generate_load_attr_module,
    "LOAD_ATTR_SLOT": _codegen._generate_load_attr_slot,
    "LOAD_ATTR_WITH_HINT": _codegen._generate_load_attr_with_hint,
    **_backends(_codegen._generate_load_global, (
        "LOAD_GLOBAL_BUILTIN", "LOAD_GLOBAL_MODULE",
    )),
    **_backends(_codegen._generate_load_super_attr, (
        "LOAD_SUPER_ATTR_ATTR", "LOAD_SUPER_ATTR_METHOD",
    )),
    "STORE_ATTR_INSTANCE_VALUE": _codegen._generate_store_attr_instance_value,
    "STORE_ATTR_SLOT": _codegen._generate_store_attr_slot,
    "STORE_ATTR_WITH_HINT": _codegen._generate_store_attr_with_hint,
    **_backends(_codegen._generate_store_subscr, (
        "STORE_SUBSCR_DICT", "STORE_SUBSCR_LIST_INT",
    )),
    **_backends(_codegen._generate_to_bool, (
        "TO_BOOL_BOOL", "TO_BOOL_INT", "TO_BOOL_LIST", "TO_BOOL_NONE",
        "TO_BOOL_STR",
    )),
    "TO_BOOL_ALWAYS_TRUE": _codegen._generate_to_bool_always_true,
}


def registered_legacy_backends() -> tuple[str, ...]:
    return tuple(sorted(LEGACY_ROCQ_BACKENDS))


def has_legacy_rocq_backend(opcode_name: str) -> bool:
    return opcode_name in LEGACY_ROCQ_BACKENDS


def generate_legacy_rocq(
    rule: SpecializationRule,
    installation_report: InstallationReport | None = None,
) -> str:
    """Generate with the historical opcode-name registry."""

    try:
        backend = LEGACY_ROCQ_BACKENDS[rule.name]
    except KeyError as error:
        raise CodegenError(f"unsupported legacy Rocq backend: {rule.name}") from error
    if rule.name in _codegen.INT_BINARY_BACKENDS:
        expected = _codegen.INT_BINARY_BACKENDS[
            rule.name
        ].operation_name.removesuffix("_int")
        if rule.fast_action.semantic_operation != expected:
            raise CodegenError(
                f"unexpected semantic operation: {rule.fast_action.semantic_operation}"
            )
    if rule.name in _codegen.FLOAT_BINARY_BACKENDS:
        expected = _codegen.FLOAT_BINARY_BACKENDS[
            rule.name
        ].operation_name.removesuffix("_float")
        if rule.fast_action.semantic_operation != expected:
            raise CodegenError(
                f"unexpected semantic operation: {rule.fast_action.semantic_operation}"
            )
    predicate_semantics = list(
        _codegen.rule_predicate_semantic_bindings(rule)
    )
    if installation_report is not None:
        predicate_semantics.extend(
            _codegen.predicate_semantic_bindings_for_target(
                installation_report, rule.name
            )
        )
    generated = _codegen._proof_binding_metadata(
        rule,
        backend(rule),
        predicate_semantics=tuple(dict.fromkeys(predicate_semantics)),
    )
    if installation_report is None:
        return generated
    sites = _codegen._validate_installation(rule, installation_report)
    return _codegen._installation_comment(sites) + generated
