from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
import hashlib
import json
import re
from typing import TYPE_CHECKING

from .cache_construction import CacheConstructionError
from .call_ex_construction import (
    NON_PY_TARGET as CALL_EX_NON_PY_TARGET,
)
from .call_kw_construction import (
    NON_PY_TARGET as CALL_KW_NON_PY_TARGET,
    PY_TARGET as CALL_KW_PY_TARGET,
)
from .call_purpose_construction import (
    BUILTIN_CLASS as CALL_PURPOSE_BUILTIN_CLASS,
    ISINSTANCE as CALL_PURPOSE_ISINSTANCE,
    LIST_APPEND as CALL_PURPOSE_LIST_APPEND,
)
from .installations import (
    InstallationReport,
    InstallationSite,
    predicate_semantic_bindings_for_target,
)
from .ir import SkipPart, SpecializationRule, UopPart
from .predicate_semantics import (
    PREDICATE_SEMANTIC_CATALOG,
    PredicateSemanticBinding,
    PredicateSemanticError,
    rule_predicate_semantic_bindings,
    scan_c_predicate_bindings,
)
from .helper_semantics import (
    HelperSemanticContract,
    HelperSemanticContractError,
    validate_helper_semantic_contract,
)
from .final_rules_construction import _rule as _validate_final_rule
from .frame_stack_sync import FrameStackSyncError, analyze_frame_stack_sync

if TYPE_CHECKING:
    from .generic_path_ir import GenericPathIR
    from .templates.normalize import NormalizedRule
    from .templates.schema import (
        AutomaticAdapterSpec,
        GoalDirectedProof,
        StructuralAutomaticAdapterSpec,
    )
    from .templates.structural_adapter_semantics import (
        StructuralProofBlueprint,
    )


class CodegenError(RuntimeError):
    pass


def _is_structural_cleanup_uop(part: object) -> bool:
    """Recognize a cleanup pop from RuleIR effects, not its source name."""

    return (
        isinstance(part, UopPart)
        and not part.caches
        and set(part.annotations).issubset({"pure"})
        and len(part.stack.inputs) == 1
        and not part.stack.outputs
        and part.stack.inputs[0].used
        and not part.stack.inputs[0].peek
    )


HELPER_SEMANTICS = {
    "_PyCompactLong_Add": "trusted_PyCompactLong_Add",
    "_PyCompactLong_Multiply": "trusted_PyCompactLong_Multiply",
    "_PyCompactLong_Subtract": "trusted_PyCompactLong_Subtract",
    "_PyLong_Add": "trusted_PyLong_Add",
    "_PyLong_Multiply": "trusted_PyLong_Multiply",
    "_PyLong_Subtract": "trusted_PyLong_Subtract",
}


@dataclass(frozen=True)
class IntBinaryBackendSpec:
    generated_module: str
    operation_name: str
    guard_name: str
    precondition_name: str
    generic_name: str
    model_specialized_name: str
    guard_theorem: str
    refinement_theorem: str
    deopt_theorem: str


INT_BINARY_BACKENDS: dict[str, IntBinaryBackendSpec] = {
    "BINARY_OP_ADD_INT": IntBinaryBackendSpec(
        generated_module="BinaryOpAddIntExtracted",
        operation_name="add_int",
        guard_name="guard_add_int",
        precondition_name="fast_path_precondition",
        generic_name="generic_binary_add",
        model_specialized_name="specialized_add_int",
        guard_theorem="add_int_guard_sufficient",
        refinement_theorem="add_int_refinement",
        deopt_theorem="add_int_deopt_preservation",
    ),
    "BINARY_OP_MULTIPLY_INT": IntBinaryBackendSpec(
        generated_module="BinaryOpMultiplyIntExtracted",
        operation_name="multiply_int",
        guard_name="guard_multiply_int",
        precondition_name="multiply_int_fast_path_precondition",
        generic_name="generic_binary_multiply",
        model_specialized_name="specialized_multiply_int",
        guard_theorem="multiply_int_guard_sufficient",
        refinement_theorem="multiply_int_refinement",
        deopt_theorem="multiply_int_deopt_preservation",
    ),
    "BINARY_OP_SUBTRACT_INT": IntBinaryBackendSpec(
        generated_module="BinaryOpSubtractIntExtracted",
        operation_name="subtract_int",
        guard_name="guard_subtract_int",
        precondition_name="subtract_int_fast_path_precondition",
        generic_name="generic_binary_subtract",
        model_specialized_name="specialized_subtract_int",
        guard_theorem="subtract_int_guard_sufficient",
        refinement_theorem="subtract_int_refinement",
        deopt_theorem="subtract_int_deopt_preservation",
    ),
}

INT_BINARY_BACKENDS_BY_OPERATION: dict[str, IntBinaryBackendSpec] = {
    spec.operation_name.removesuffix("_int"): spec
    for spec in INT_BINARY_BACKENDS.values()
}

INT_BINARY_HELPERS_BY_OPERATION = {
    "add": "_PyCompactLong_Add",
    "multiply": "_PyCompactLong_Multiply",
    "subtract": "_PyCompactLong_Subtract",
}

INT_BINARY_ROCQ_OPERATION_BY_OPERATION = {
    "add": "Z.add",
    "multiply": "Z.mul",
    "subtract": "Z.sub",
}

INT_BINARY_HELPER_CONTRACT_BY_OPERATION = {
    "add": "trusted_PyCompactLong_Add_contract",
    "multiply": "trusted_PyCompactLong_Multiply_contract",
    "subtract": "trusted_PyCompactLong_Subtract_contract",
}

INT_BINARY_GENERIC_AGREEMENT_BY_OPERATION = {
    "add": "generic_add_exact_int_agrees",
    "multiply": "generic_multiply_exact_int_agrees",
    "subtract": "generic_subtract_exact_int_agrees",
}

EXACT_INT_BINARY_HELPERS_BY_OPERATION = {
    "add": "_PyLong_Add",
    "multiply": "_PyLong_Multiply",
    "subtract": "_PyLong_Subtract",
}

EXACT_INT_BINARY_BACKENDS_BY_OPERATION: dict[str, IntBinaryBackendSpec] = {
    "add": IntBinaryBackendSpec(
        generated_module="BinaryOpAddIntExtracted",
        operation_name="add_exact_int",
        guard_name="guard_exact_int_binary",
        precondition_name="exact_int_fast_path_precondition",
        generic_name="generic_binary_add",
        model_specialized_name="specialized_add_exact_int",
        guard_theorem="exact_int_guard_sufficient",
        refinement_theorem="add_exact_int_refinement",
        deopt_theorem="exact_int_binary_deopt_preservation",
    ),
    "multiply": IntBinaryBackendSpec(
        generated_module="BinaryOpMultiplyIntExtracted",
        operation_name="multiply_exact_int",
        guard_name="guard_exact_int_binary",
        precondition_name="exact_int_fast_path_precondition",
        generic_name="generic_binary_multiply",
        model_specialized_name="specialized_multiply_exact_int",
        guard_theorem="exact_int_guard_sufficient",
        refinement_theorem="multiply_exact_int_refinement",
        deopt_theorem="exact_int_binary_deopt_preservation",
    ),
    "subtract": IntBinaryBackendSpec(
        generated_module="BinaryOpSubtractIntExtracted",
        operation_name="subtract_exact_int",
        guard_name="guard_exact_int_binary",
        precondition_name="exact_int_fast_path_precondition",
        generic_name="generic_binary_subtract",
        model_specialized_name="specialized_subtract_exact_int",
        guard_theorem="exact_int_guard_sufficient",
        refinement_theorem="subtract_exact_int_refinement",
        deopt_theorem="exact_int_binary_deopt_preservation",
    ),
}


@dataclass(frozen=True)
class FloatBinaryBackendSpec:
    generated_module: str
    operation_name: str
    guard_name: str
    precondition_name: str
    generic_name: str
    model_specialized_name: str
    trusted_action_name: str
    guard_theorem: str
    refinement_theorem: str
    deopt_theorem: str


FLOAT_BINARY_BACKENDS: dict[str, FloatBinaryBackendSpec] = {
    "BINARY_OP_ADD_FLOAT": FloatBinaryBackendSpec(
        generated_module="BinaryOpAddFloatExtracted",
        operation_name="add_float",
        guard_name="guard_add_float",
        precondition_name="add_float_fast_path_precondition",
        generic_name="generic_binary_add",
        model_specialized_name="specialized_add_float",
        trusted_action_name="trusted_BinaryOpAddFloat",
        guard_theorem="add_float_guard_sufficient",
        refinement_theorem="add_float_refinement",
        deopt_theorem="add_float_deopt_preservation",
    ),
    "BINARY_OP_MULTIPLY_FLOAT": FloatBinaryBackendSpec(
        generated_module="BinaryOpMultiplyFloatExtracted",
        operation_name="multiply_float",
        guard_name="guard_multiply_float",
        precondition_name="multiply_float_fast_path_precondition",
        generic_name="generic_binary_multiply",
        model_specialized_name="specialized_multiply_float",
        trusted_action_name="trusted_BinaryOpMultiplyFloat",
        guard_theorem="multiply_float_guard_sufficient",
        refinement_theorem="multiply_float_refinement",
        deopt_theorem="multiply_float_deopt_preservation",
    ),
    "BINARY_OP_SUBTRACT_FLOAT": FloatBinaryBackendSpec(
        generated_module="BinaryOpSubtractFloatExtracted",
        operation_name="subtract_float",
        guard_name="guard_subtract_float",
        precondition_name="subtract_float_fast_path_precondition",
        generic_name="generic_binary_subtract",
        model_specialized_name="specialized_subtract_float",
        trusted_action_name="trusted_BinaryOpSubtractFloat",
        guard_theorem="subtract_float_guard_sufficient",
        refinement_theorem="subtract_float_refinement",
        deopt_theorem="subtract_float_deopt_preservation",
    ),
}

FLOAT_BINARY_BACKENDS_BY_OPERATION: dict[str, FloatBinaryBackendSpec] = {
    spec.operation_name.removesuffix("_float"): spec
    for spec in FLOAT_BINARY_BACKENDS.values()
}


@dataclass(frozen=True)
class CallableAttrBackendSpec:
    generated_module: str
    operation_name: str
    kind_constructor: str
    frame_uop: str
    cached_function_name: str


CALLABLE_ATTR_BACKENDS: dict[str, CallableAttrBackendSpec] = {
    "LOAD_ATTR_PROPERTY": CallableAttrBackendSpec(
        generated_module="LoadAttrPropertyExtracted",
        operation_name="property",
        kind_constructor="KProperty",
        frame_uop="_LOAD_ATTR_PROPERTY_FRAME",
        cached_function_name="fget",
    ),
    "LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN": CallableAttrBackendSpec(
        generated_module="LoadAttrGetAttributeOverriddenExtracted",
        operation_name="getattribute",
        kind_constructor="KGetAttribute",
        frame_uop="_LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN_FRAME",
        cached_function_name="getattribute",
    ),
}


@dataclass(frozen=True)
class CompareBackendSpec:
    generated_module: str
    kind_constructor: str
    predicate: str
    tos_guard: str
    nos_guard: str
    action_uop: str
    pop_uop: str
    body_fragments: tuple[str, ...]


COMPARE_BACKENDS: dict[str, CompareBackendSpec] = {
    "COMPARE_OP_INT": CompareBackendSpec(
        generated_module="CompareOpIntExtracted",
        kind_constructor="CInt",
        predicate="_PyLong_CheckExactAndCompact",
        tos_guard="_GUARD_TOS_INT",
        nos_guard="_GUARD_NOS_INT",
        action_uop="_COMPARE_OP_INT",
        pop_uop="_POP_TOP_INT",
        body_fragments=("_PyLong_CompactValue", "COMPARISON_BIT"),
    ),
    "COMPARE_OP_FLOAT": CompareBackendSpec(
        generated_module="CompareOpFloatExtracted",
        kind_constructor="CFloat",
        predicate="PyFloat_CheckExact",
        tos_guard="_GUARD_TOS_FLOAT",
        nos_guard="_GUARD_NOS_FLOAT",
        action_uop="_COMPARE_OP_FLOAT",
        pop_uop="_POP_TOP_FLOAT",
        body_fragments=("PyFloat_AS_DOUBLE", "COMPARISON_BIT"),
    ),
    "COMPARE_OP_STR": CompareBackendSpec(
        generated_module="CompareOpStrExtracted",
        kind_constructor="CString",
        predicate="PyUnicode_CheckExact",
        tos_guard="_GUARD_TOS_UNICODE",
        nos_guard="_GUARD_NOS_UNICODE",
        action_uop="_COMPARE_OP_STR",
        pop_uop="_POP_TOP_UNICODE",
        body_fragments=("_PyUnicode_Equal", "Py_EQ", "Py_NE"),
    ),
}


# Logical truth kinds route to stable generated modules.  Source stack
# protocols and action shapes are deliberately absent: they are composed from
# typed EffectIR rather than selected from complete backend variants.
TRUTHINESS_MODULE_BY_ROCQ_KIND = {
    "KBool": "ToBoolBoolExtracted",
    "KInt": "ToBoolIntExtracted",
    "KIntExact": "ToBoolIntExtracted",
    "KList": "ToBoolListExtracted",
    "KNone": "ToBoolNoneExtracted",
    "KString": "ToBoolStrExtracted",
}

TRUTHINESS_STACK_PROTOCOL_CONSTRUCTOR = {
    "consuming-replace": "TruthConsumingReplace",
    "retained-input-then-pop": "TruthRetainedInputThenPop",
}


@dataclass(frozen=True)
class SubscriptBackendSpec:
    generated_module: str
    kind_constructor: str
    expected_parts: tuple[str, ...]
    expected_guards: tuple[
        tuple[str, str | None, tuple[int, ...], str], ...
    ]
    action_inputs: tuple[str, ...]
    action_outputs: tuple[str, ...]
    body_fragments: tuple[str, ...]
    models_python_exception: bool = False
    exception_primitive: str | None = None


SUBSCRIPT_BACKENDS: dict[str, SubscriptBackendSpec] = {
    "BINARY_OP_SUBSCR_LIST_INT": SubscriptBackendSpec(
        generated_module="BinaryOpSubscrListIntExtracted",
        kind_constructor="KListInt",
        expected_parts=(
            "_GUARD_TOS_INT",
            "_GUARD_NOS_LIST",
            "unused/5",
            "_BINARY_OP_SUBSCR_LIST_INT",
            "_POP_TOP_INT",
            "_POP_TOP",
        ),
        expected_guards=(
            ("_GUARD_TOS_INT", "_PyLong_CheckExactAndCompact", (0,),
             "! _PyLong_CheckExactAndCompact ( value_o )"),
            ("_GUARD_NOS_LIST", "PyList_CheckExact", (1,),
             "! PyList_CheckExact ( o )"),
            ("_BINARY_OP_SUBSCR_LIST_INT", None, (1, 0),
             "res_o == NULL"),
            ("_BINARY_OP_SUBSCR_LIST_INT", None, (1, 0),
             "index < 0 || index >= PyList_GET_SIZE ( list )"),
        ),
        action_inputs=("list_st", "sub_st"),
        action_outputs=("res", "ls", "ss"),
        body_fragments=(
            "_PyLong_CompactValue",
            "index += PyList_GET_SIZE",
            "PyList_GET_ITEM",
        ),
    ),
    "BINARY_OP_SUBSCR_TUPLE_INT": SubscriptBackendSpec(
        generated_module="BinaryOpSubscrTupleIntExtracted",
        kind_constructor="KTupleInt",
        expected_parts=(
            "_GUARD_TOS_INT",
            "_GUARD_NOS_TUPLE",
            "_GUARD_BINARY_OP_SUBSCR_TUPLE_INT_BOUNDS",
            "unused/5",
            "_BINARY_OP_SUBSCR_TUPLE_INT",
            "_POP_TOP_INT",
            "_POP_TOP",
        ),
        expected_guards=(
            ("_GUARD_TOS_INT", "_PyLong_CheckExactAndCompact", (0,),
             "! _PyLong_CheckExactAndCompact ( value_o )"),
            ("_GUARD_NOS_TUPLE", "PyTuple_CheckExact", (1,),
             "! PyTuple_CheckExact ( o )"),
            ("_GUARD_BINARY_OP_SUBSCR_TUPLE_INT_BOUNDS",
             "_PyLong_IsNonNegativeCompact", (1, 0),
             "! _PyLong_IsNonNegativeCompact ( ( PyLongObject * ) sub )"),
            ("_GUARD_BINARY_OP_SUBSCR_TUPLE_INT_BOUNDS", None, (1, 0),
             "index >= PyTuple_GET_SIZE ( tuple )"),
        ),
        action_inputs=("tuple_st", "sub_st"),
        action_outputs=("res", "ts", "ss"),
        body_fragments=("long_value . ob_digit [ 0 ]", "PyTuple_GET_ITEM"),
    ),
    "BINARY_OP_SUBSCR_STR_INT": SubscriptBackendSpec(
        generated_module="BinaryOpSubscrStrIntExtracted",
        kind_constructor="KStrInt",
        expected_parts=(
            "_GUARD_TOS_INT",
            "_GUARD_NOS_COMPACT_ASCII",
            "unused/5",
            "_BINARY_OP_SUBSCR_STR_INT",
            "_POP_TOP_INT",
            "_POP_TOP_UNICODE",
        ),
        expected_guards=(
            ("_GUARD_TOS_INT", "_PyLong_CheckExactAndCompact", (0,),
             "! _PyLong_CheckExactAndCompact ( value_o )"),
            ("_GUARD_NOS_COMPACT_ASCII", "PyUnicode_CheckExact", (1,),
             "! PyUnicode_CheckExact ( o )"),
            ("_GUARD_NOS_COMPACT_ASCII", "PyUnicode_IS_COMPACT_ASCII", (1,),
             "! PyUnicode_IS_COMPACT_ASCII ( o )"),
            ("_BINARY_OP_SUBSCR_STR_INT", "_PyLong_IsNonNegativeCompact",
             (1, 0),
             "! _PyLong_IsNonNegativeCompact ( ( PyLongObject * ) sub )"),
            ("_BINARY_OP_SUBSCR_STR_INT", None, (1, 0),
             "PyUnicode_GET_LENGTH ( str ) <= index"),
        ),
        action_inputs=("str_st", "sub_st"),
        action_outputs=("res", "s", "i"),
        body_fragments=(
            "PyUnicode_1BYTE_DATA",
            "_Py_SINGLETON ( strings ) . ascii",
        ),
    ),
    "BINARY_OP_SUBSCR_USTR_INT": SubscriptBackendSpec(
        generated_module="BinaryOpSubscrUstrIntExtracted",
        kind_constructor="KUstrInt",
        expected_parts=(
            "_GUARD_TOS_INT",
            "_GUARD_NOS_UNICODE",
            "unused/5",
            "_BINARY_OP_SUBSCR_USTR_INT",
            "_POP_TOP_INT",
            "_POP_TOP_UNICODE",
        ),
        expected_guards=(
            ("_GUARD_TOS_INT", "_PyLong_CheckExactAndCompact", (0,),
             "! _PyLong_CheckExactAndCompact ( value_o )"),
            ("_GUARD_NOS_UNICODE", "PyUnicode_CheckExact", (1,),
             "! PyUnicode_CheckExact ( o )"),
            ("_BINARY_OP_SUBSCR_USTR_INT", "_PyLong_IsNonNegativeCompact",
             (1, 0),
             "! _PyLong_IsNonNegativeCompact ( ( PyLongObject * ) sub )"),
            ("_BINARY_OP_SUBSCR_USTR_INT", None, (1, 0),
             "PyUnicode_GET_LENGTH ( str ) <= index"),
            ("_BINARY_OP_SUBSCR_USTR_INT", None, (1, 0),
             "Py_ARRAY_LENGTH ( _Py_SINGLETON ( strings ) . ascii ) <= c"),
        ),
        action_inputs=("str_st", "sub_st"),
        action_outputs=("res", "s", "i"),
        body_fragments=(
            "PyUnicode_READ_CHAR",
            "Py_ARRAY_LENGTH ( _Py_SINGLETON ( strings ) . ascii )",
        ),
    ),
    "BINARY_OP_SUBSCR_DICT": SubscriptBackendSpec(
        generated_module="BinaryOpSubscrDictExtracted",
        kind_constructor="KDict",
        expected_parts=(
            "_RECORD_NOS_TYPE",
            "_GUARD_NOS_DICT_SUBSCRIPT",
            "unused/5",
            "_BINARY_OP_SUBSCR_DICT",
            "_POP_TOP",
            "_POP_TOP",
        ),
        expected_guards=(
            ("_GUARD_NOS_DICT_SUBSCRIPT", "Py_TYPE", (1,),
             "! Py_TYPE ( o ) -> tp_as_mapping"),
            ("_GUARD_NOS_DICT_SUBSCRIPT", None, (1,),
             "Py_TYPE ( o ) -> tp_as_mapping -> mp_subscript != _PyDict_Subscript"),
        ),
        action_inputs=("dict_st", "sub_st"),
        action_outputs=("res", "ds", "ss"),
        body_fragments=("mp_subscript == _PyDict_Subscript", "_PyDict_Subscript"),
        models_python_exception=True,
    ),
    "BINARY_OP_SUBSCR_LIST_SLICE": SubscriptBackendSpec(
        generated_module="BinaryOpSubscrListSliceExtracted",
        kind_constructor="KListSlice",
        expected_parts=(
            "_GUARD_TOS_SLICE",
            "_GUARD_NOS_LIST",
            "unused/5",
            "_BINARY_OP_SUBSCR_LIST_SLICE",
            "_POP_TOP",
            "_POP_TOP",
        ),
        expected_guards=(
            ("_GUARD_TOS_SLICE", "PySlice_Check", (0,),
             "! PySlice_Check ( o )"),
            ("_GUARD_NOS_LIST", "PyList_CheckExact", (1,),
             "! PyList_CheckExact ( o )"),
        ),
        action_inputs=("list_st", "sub_st"),
        action_outputs=("res", "ls", "ss"),
        body_fragments=("_PyList_SliceSubscript", "ERROR_NO_POP"),
        models_python_exception=True,
    ),
}


CONSUMING_SUBSCRIPT_BACKENDS = (
    SubscriptBackendSpec(
        generated_module="BinaryOpSubscrListIntExtracted",
        kind_constructor="KListNonnegativeInt",
        expected_parts=(
            "_GUARD_TOS_INT",
            "_GUARD_NOS_LIST",
            "unused/5",
            "_BINARY_OP_SUBSCR_LIST_INT",
        ),
        expected_guards=(
            ("_GUARD_TOS_INT", "PyLong_CheckExact", (0,),
             "! PyLong_CheckExact ( value_o )"),
            ("_GUARD_NOS_LIST", "PyList_CheckExact", (1,),
             "! PyList_CheckExact ( o )"),
            ("_BINARY_OP_SUBSCR_LIST_INT", "_PyLong_IsNonNegativeCompact",
             (1, 0), "! _PyLong_IsNonNegativeCompact ( ( PyLongObject * ) sub )"),
            ("_BINARY_OP_SUBSCR_LIST_INT", None, (1, 0), "res_o == NULL"),
            ("_BINARY_OP_SUBSCR_LIST_INT", None, (1, 0),
             "index >= PyList_GET_SIZE ( list )"),
        ),
        action_inputs=("list_st", "sub_st"),
        action_outputs=("res",),
        body_fragments=(
            "_PyLong_IsNonNegativeCompact",
            "long_value . ob_digit [ 0 ]",
            "PyList_GET_ITEM",
            "DECREF_INPUTS",
        ),
    ),
    SubscriptBackendSpec(
        generated_module="BinaryOpSubscrTupleIntExtracted",
        kind_constructor="KTupleInt",
        expected_parts=(
            "_GUARD_TOS_INT",
            "_GUARD_NOS_TUPLE",
            "unused/5",
            "_BINARY_OP_SUBSCR_TUPLE_INT",
        ),
        expected_guards=(
            ("_GUARD_TOS_INT", "PyLong_CheckExact", (0,),
             "! PyLong_CheckExact ( value_o )"),
            ("_GUARD_NOS_TUPLE", "PyTuple_CheckExact", (1,),
             "! PyTuple_CheckExact ( o )"),
            ("_BINARY_OP_SUBSCR_TUPLE_INT", "_PyLong_IsNonNegativeCompact",
             (1, 0), "! _PyLong_IsNonNegativeCompact ( ( PyLongObject * ) sub )"),
            ("_BINARY_OP_SUBSCR_TUPLE_INT", None, (1, 0),
             "index >= PyTuple_GET_SIZE ( tuple )"),
        ),
        action_inputs=("tuple_st", "sub_st"),
        action_outputs=("res",),
        body_fragments=(
            "_PyLong_IsNonNegativeCompact",
            "long_value . ob_digit [ 0 ]",
            "PyTuple_GET_ITEM",
            "DECREF_INPUTS",
        ),
    ),
    SubscriptBackendSpec(
        generated_module="BinaryOpSubscrStrIntExtracted",
        kind_constructor="KUnicodeInt",
        expected_parts=(
            "_GUARD_TOS_INT",
            "_GUARD_NOS_UNICODE",
            "unused/5",
            "_BINARY_OP_SUBSCR_STR_INT",
        ),
        expected_guards=(
            ("_GUARD_TOS_INT", "PyLong_CheckExact", (0,),
             "! PyLong_CheckExact ( value_o )"),
            ("_GUARD_NOS_UNICODE", "PyUnicode_CheckExact", (1,),
             "! PyUnicode_CheckExact ( o )"),
            ("_BINARY_OP_SUBSCR_STR_INT", "_PyLong_IsNonNegativeCompact",
             (1, 0), "! _PyLong_IsNonNegativeCompact ( ( PyLongObject * ) sub )"),
            ("_BINARY_OP_SUBSCR_STR_INT", None, (1, 0),
             "PyUnicode_GET_LENGTH ( str ) <= index"),
            ("_BINARY_OP_SUBSCR_STR_INT", None, (1, 0),
             "Py_ARRAY_LENGTH ( _Py_SINGLETON ( strings ) . ascii ) <= c"),
        ),
        action_inputs=("str_st", "sub_st"),
        action_outputs=("res",),
        body_fragments=(
            "_PyLong_IsNonNegativeCompact",
            "PyUnicode_READ_CHAR",
            "Py_ARRAY_LENGTH ( _Py_SINGLETON ( strings ) . ascii )",
            "PyStackRef_CLOSE",
        ),
    ),
    SubscriptBackendSpec(
        generated_module="BinaryOpSubscrDictExtracted",
        kind_constructor="KExactDict",
        expected_parts=(
            "_GUARD_NOS_DICT",
            "unused/5",
            "_BINARY_OP_SUBSCR_DICT",
        ),
        expected_guards=((
            "_GUARD_NOS_DICT", "PyDict_CheckExact", (1,),
            "! PyDict_CheckExact ( o )",
        ),),
        action_inputs=("dict_st", "sub_st"),
        action_outputs=("res",),
        body_fragments=("PyDict_GetItemRef", "_PyErr_SetKeyError", "DECREF_INPUTS"),
        models_python_exception=True,
        exception_primitive="ERROR_IF",
    ),
    SubscriptBackendSpec(
        generated_module="BinaryOpSubscrListSliceExtracted",
        kind_constructor="KListSlice",
        expected_parts=(
            "_GUARD_TOS_SLICE",
            "_GUARD_NOS_LIST",
            "unused/5",
            "_BINARY_OP_SUBSCR_LIST_SLICE",
        ),
        expected_guards=(
            ("_GUARD_TOS_SLICE", "PySlice_Check", (0,),
             "! PySlice_Check ( o )"),
            ("_GUARD_NOS_LIST", "PyList_CheckExact", (1,),
             "! PyList_CheckExact ( o )"),
        ),
        action_inputs=("list_st", "sub_st"),
        action_outputs=("res",),
        body_fragments=("_PyList_SliceSubscript", "DECREF_INPUTS", "ERROR_IF"),
        models_python_exception=True,
        exception_primitive="ERROR_IF",
    ),
)


SUBSCRIPT_TEMPLATE_BACKENDS = (
    *SUBSCRIPT_BACKENDS.values(),
    *CONSUMING_SUBSCRIPT_BACKENDS,
)


@dataclass(frozen=True)
class InstallationExpectation:
    function: str
    condition_fragments: tuple[str, ...] = ()
    switch_cases: tuple[str, ...] = ()
    resolution: str | None = None
    target_branch_facts: tuple[tuple[str, bool], ...] = ()
    target_switch_cases: tuple[str, ...] = ()


INSTALLATION_EXPECTATIONS: dict[str, InstallationExpectation] = {
    "BINARY_OP_EXTEND": InstallationExpectation(
        "_Py_Specialize_BinaryOp",
        resolution="direct",
        target_branch_facts=((
            "binary_op_extended_specialization ( lhs , rhs , oparg , & descr )",
            True,
        ),),
    ),
    "CALL_ALLOC_AND_ENTER_INIT": InstallationExpectation(
        "specialize_class_call",
        resolution="direct",
        target_branch_facts=(
            ("tp -> tp_new == PyBaseObject_Type . tp_new", True),
            ("init != NULL && _PyType_CacheInitForSpecialization ( ( PyHeapTypeObject * ) tp , init , tp_version )", True),
        ),
    ),
    "BINARY_OP_ADD_INT": InstallationExpectation(
        "_Py_Specialize_BinaryOp",
        ("_PyLong_CheckExactAndCompact ( lhs )", "_PyLong_CheckExactAndCompact ( rhs )"),
        ("NB_ADD", "NB_INPLACE_ADD"),
    ),
    "BINARY_OP_MULTIPLY_INT": InstallationExpectation(
        "_Py_Specialize_BinaryOp",
        ("_PyLong_CheckExactAndCompact ( lhs )", "_PyLong_CheckExactAndCompact ( rhs )"),
        ("NB_MULTIPLY", "NB_INPLACE_MULTIPLY"),
    ),
    "BINARY_OP_SUBTRACT_INT": InstallationExpectation(
        "_Py_Specialize_BinaryOp",
        ("_PyLong_CheckExactAndCompact ( lhs )", "_PyLong_CheckExactAndCompact ( rhs )"),
        ("NB_SUBTRACT", "NB_INPLACE_SUBTRACT"),
    ),
    "BINARY_OP_ADD_FLOAT": InstallationExpectation(
        "_Py_Specialize_BinaryOp",
        ("PyFloat_CheckExact ( lhs )",),
        ("NB_ADD", "NB_INPLACE_ADD"),
    ),
    "BINARY_OP_MULTIPLY_FLOAT": InstallationExpectation(
        "_Py_Specialize_BinaryOp",
        ("PyFloat_CheckExact ( lhs )",),
        ("NB_MULTIPLY", "NB_INPLACE_MULTIPLY"),
    ),
    "BINARY_OP_SUBTRACT_FLOAT": InstallationExpectation(
        "_Py_Specialize_BinaryOp",
        ("PyFloat_CheckExact ( lhs )",),
        ("NB_SUBTRACT", "NB_INPLACE_SUBTRACT"),
    ),
    "BINARY_OP_SUBSCR_LIST_INT": InstallationExpectation(
        "_Py_Specialize_BinaryOp",
        condition_fragments=(
            "_PyLong_IsNonNegativeCompact ( ( PyLongObject * ) rhs )",
            "PyList_CheckExact ( lhs )",
        ),
        switch_cases=("NB_SUBSCR",),
        resolution="direct",
    ),
    "BINARY_OP_SUBSCR_TUPLE_INT": InstallationExpectation(
        "_Py_Specialize_BinaryOp",
        condition_fragments=(
            "_PyLong_IsNonNegativeCompact ( ( PyLongObject * ) rhs )",
            "PyTuple_CheckExact ( lhs )",
        ),
        switch_cases=("NB_SUBSCR",),
        resolution="direct",
    ),
    "BINARY_OP_SUBSCR_STR_INT": InstallationExpectation(
        "_Py_Specialize_BinaryOp",
        condition_fragments=(
            "PyUnicode_CheckExact ( lhs )",
            "_PyLong_IsNonNegativeCompact ( ( PyLongObject * ) rhs )",
            "PyUnicode_IS_COMPACT_ASCII ( lhs )",
        ),
        switch_cases=("NB_SUBSCR",),
        resolution="direct",
    ),
    "BINARY_OP_SUBSCR_USTR_INT": InstallationExpectation(
        "_Py_Specialize_BinaryOp",
        condition_fragments=(
            "PyUnicode_CheckExact ( lhs )",
            "_PyLong_IsNonNegativeCompact ( ( PyLongObject * ) rhs )",
        ),
        switch_cases=("NB_SUBSCR",),
        resolution="direct",
        target_branch_facts=(("PyUnicode_IS_COMPACT_ASCII ( lhs )", False),),
    ),
    "BINARY_OP_SUBSCR_DICT": InstallationExpectation(
        "_Py_Specialize_BinaryOp",
        condition_fragments=("mp_subscript == _PyDict_Subscript",),
        switch_cases=("NB_SUBSCR",),
        resolution="direct",
    ),
    "BINARY_OP_SUBSCR_LIST_SLICE": InstallationExpectation(
        "_Py_Specialize_BinaryOp",
        condition_fragments=("PyList_CheckExact ( lhs ) && PySlice_Check ( rhs )",),
        switch_cases=("NB_SUBSCR",),
        resolution="direct",
    ),
    "BINARY_OP_SUBSCR_GETITEM": InstallationExpectation(
        "_Py_Specialize_BinaryOp",
        condition_fragments=(
            "Py_TYPE ( descriptor ) == & PyFunction_Type",
            "container_type -> tp_flags & Py_TPFLAGS_HEAPTYPE",
            "kind == SIMPLE_FUNCTION",
            "fcode -> co_argcount == 2",
            "_PyType_CacheGetItemForSpecialization",
        ),
        switch_cases=("NB_SUBSCR",),
        resolution="direct",
    ),
    "CALL_PY_EXACT_ARGS": InstallationExpectation(
        "specialize_py_call",
        resolution="dataflow",
        target_branch_facts=(
            ("argcount == nargs + bound_method", True),
            ("bound_method", False),
        ),
    ),
    "CALL_BOUND_METHOD_EXACT_ARGS": InstallationExpectation(
        "specialize_py_call",
        resolution="dataflow",
        target_branch_facts=(
            ("argcount == nargs + bound_method", True),
            ("bound_method", True),
        ),
    ),
    "CALL_PY_GENERAL": InstallationExpectation(
        "specialize_py_call",
        resolution="dataflow",
        target_branch_facts=(
            ("argcount == nargs + bound_method", False),
            ("bound_method", False),
        ),
    ),
    "CALL_BOUND_METHOD_GENERAL": InstallationExpectation(
        "specialize_py_call",
        resolution="dataflow",
        target_branch_facts=(
            ("argcount == nargs + bound_method", False),
            ("bound_method", True),
        ),
    ),
    "CALL_KW_PY": InstallationExpectation(
        "specialize_py_call_kw",
        resolution="direct",
        target_branch_facts=(("bound_method", False),),
    ),
    "CALL_KW_BOUND_METHOD": InstallationExpectation(
        "specialize_py_call_kw",
        resolution="direct",
        target_branch_facts=(("bound_method", True),),
    ),
    "CALL_KW_NON_PY": InstallationExpectation(
        "_Py_Specialize_CallKw",
        resolution="direct",
        target_branch_facts=(
            ("PyFunction_Check ( callable )", False),
            ("PyMethod_Check ( callable )", False),
        ),
    ),
    "CALL_EX_NON_PY_GENERAL": InstallationExpectation(
        "_Py_Specialize_CallFunctionEx",
        resolution="direct",
        target_branch_facts=(),
    ),
    "CALL_BUILTIN_CLASS": InstallationExpectation(
        "specialize_class_call",
        resolution="direct",
        target_branch_facts=(
            ("tp -> tp_flags & Py_TPFLAGS_IMMUTABLETYPE", True),
            ("tp -> tp_vectorcall != NULL", True),
        ),
    ),
    "CALL_ISINSTANCE": InstallationExpectation(
        "specialize_c_call",
        switch_cases=("METH_FASTCALL",),
        resolution="direct",
        target_branch_facts=(
            ("nargs == 2", True),
            (
                "callable == interp -> callable_cache . isinstance && "
                "instr -> op . arg == 2",
                True,
            ),
        ),
    ),
    "CALL_LIST_APPEND": InstallationExpectation(
        "specialize_method_descriptor",
        switch_cases=("METH_O",),
        resolution="direct",
        target_branch_facts=(
            ("( PyObject * ) descr == list_append && oparg == 1", True),
            ("PyList_CheckExact ( self_or_null )", True),
        ),
    ),
    "JUMP_BACKWARD_NO_JIT": InstallationExpectation(
        "_SPECIALIZE_JUMP_BACKWARD",
        resolution="dataflow",
        target_branch_facts=(
            ("this_instr -> op . code == JUMP_BACKWARD", True),
            ("tstate -> interp -> jit", False),
        ),
    ),
    "JUMP_BACKWARD_JIT": InstallationExpectation(
        "_SPECIALIZE_JUMP_BACKWARD",
        resolution="dataflow",
        target_branch_facts=(
            ("this_instr -> op . code == JUMP_BACKWARD", True),
            ("tstate -> interp -> jit", True),
        ),
    ),
    "RESUME_CHECK": InstallationExpectation(
        "_Py_Specialize_Resume",
        resolution="direct",
        target_branch_facts=((
            "tstate -> tracing == 0 && instr -> op . code == RESUME",
            True,
        ),),
    ),
    "RESUME_CHECK_JIT": InstallationExpectation(
        "_Py_Specialize_Resume",
        resolution="direct",
        target_branch_facts=(
            ("tstate -> tracing == 0 && instr -> op . code == RESUME", True),
            ("tstate -> interp -> jit", True),
            (
                "co != NULL && PyCode_Check ( co ) && "
                "( co -> co_flags & ( CO_GENERATOR | CO_COROUTINE | "
                "CO_ASYNC_GENERATOR ) ) == 0",
                True,
            ),
        ),
    ),
    "CALL_BUILTIN_FAST": InstallationExpectation(
        "specialize_c_call",
        switch_cases=("METH_FASTCALL",),
        resolution="direct",
    ),
    "CALL_BUILTIN_FAST_WITH_KEYWORDS": InstallationExpectation(
        "specialize_c_call",
        switch_cases=("METH_FASTCALL | METH_KEYWORDS",),
        resolution="direct",
    ),
    "CALL_BUILTIN_O": InstallationExpectation(
        "specialize_c_call",
        switch_cases=("METH_O",),
        resolution="direct",
    ),
    "CALL_LEN": InstallationExpectation(
        "specialize_c_call",
        switch_cases=("METH_O",),
        resolution="direct",
        target_branch_facts=((
            "callable == interp -> callable_cache . len && "
            "instr -> op . arg == 1",
            True,
        ),),
    ),
    "CALL_METHOD_DESCRIPTOR_FAST": InstallationExpectation(
        "specialize_method_descriptor",
        switch_cases=("METH_FASTCALL",),
        resolution="direct",
    ),
    "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS": InstallationExpectation(
        "specialize_method_descriptor",
        switch_cases=("METH_FASTCALL | METH_KEYWORDS",),
        resolution="direct",
    ),
    "CALL_METHOD_DESCRIPTOR_NOARGS": InstallationExpectation(
        "specialize_method_descriptor",
        switch_cases=("METH_NOARGS",),
        resolution="direct",
    ),
    "CALL_METHOD_DESCRIPTOR_O": InstallationExpectation(
        "specialize_method_descriptor",
        switch_cases=("METH_O",),
        resolution="direct",
    ),
    "CALL_STR_1": InstallationExpectation(
        "specialize_class_call",
        resolution="direct",
        target_branch_facts=(
            ("tp -> tp_flags & Py_TPFLAGS_IMMUTABLETYPE", True),
            ("nargs == 1 && oparg == 1", True),
            ("tp == & PyUnicode_Type", True),
        ),
    ),
    "CALL_TYPE_1": InstallationExpectation(
        "specialize_class_call",
        resolution="direct",
        target_branch_facts=(
            ("tp -> tp_flags & Py_TPFLAGS_IMMUTABLETYPE", True),
            ("nargs == 1 && oparg == 1", True),
            ("tp == & PyUnicode_Type", False),
            ("tp == & PyType_Type", True),
        ),
    ),
    "CALL_TUPLE_1": InstallationExpectation(
        "specialize_class_call",
        resolution="direct",
        target_branch_facts=(
            ("tp -> tp_flags & Py_TPFLAGS_IMMUTABLETYPE", True),
            ("nargs == 1 && oparg == 1", True),
            ("tp == & PyUnicode_Type", False),
            ("tp == & PyType_Type", False),
            ("tp == & PyTuple_Type", True),
        ),
    ),
    "CALL_NON_PY_GENERAL": InstallationExpectation(
        "_Py_Specialize_Call",
        resolution="direct",
        target_branch_facts=(
            ("PyCFunction_CheckExact ( callable )", False),
            ("PyFunction_Check ( callable )", False),
            ("PyType_Check ( callable )", False),
            ("Py_IS_TYPE ( callable , & PyMethodDescr_Type )", False),
            ("PyMethod_Check ( callable )", False),
        ),
    ),
    "UNPACK_SEQUENCE_TUPLE": InstallationExpectation(
        "_Py_Specialize_UnpackSequence",
        ("PyTuple_CheckExact ( seq )",),
    ),
    "UNPACK_SEQUENCE_LIST": InstallationExpectation(
        "_Py_Specialize_UnpackSequence",
        ("PyList_CheckExact ( seq )",),
    ),
    "UNPACK_SEQUENCE_TWO_TUPLE": InstallationExpectation(
        "_Py_Specialize_UnpackSequence",
        ("PyTuple_CheckExact ( seq )",),
        target_branch_facts=(("PyTuple_GET_SIZE ( seq ) == 2", True),),
    ),
    "LOAD_ATTR_INSTANCE_VALUE": InstallationExpectation(
        "specialize_dict_access_inline",
        resolution="dataflow",
    ),
    "LOAD_ATTR_SLOT": InstallationExpectation(
        "do_specialize_instance_load_attr",
        resolution="direct",
    ),
    "STORE_ATTR_SLOT": InstallationExpectation(
        "_Py_Specialize_StoreAttr",
        switch_cases=("OBJECT_SLOT",),
        resolution="direct",
    ),
    "STORE_ATTR_INSTANCE_VALUE": InstallationExpectation(
        "specialize_dict_access_inline",
        resolution="dataflow",
        target_switch_cases=("ABSENT",),
    ),
    "STORE_ATTR_WITH_HINT": InstallationExpectation(
        "specialize_dict_access_hint",
        resolution="dataflow",
        target_switch_cases=("ABSENT",),
    ),
    "LOAD_ATTR_MODULE": InstallationExpectation(
        "specialize_module_load_attr_lock_held",
        resolution="direct",
    ),
    "LOAD_ATTR_CLASS": InstallationExpectation(
        "specialize_class_load_attr",
        resolution="direct",
        target_branch_facts=(("metaclass_check", False),),
    ),
    "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK": InstallationExpectation(
        "specialize_class_load_attr",
        resolution="direct",
        target_branch_facts=(("metaclass_check", True),),
    ),
    "LOAD_ATTR_METHOD_WITH_VALUES": InstallationExpectation(
        "specialize_attr_loadclassattr",
        resolution="direct",
        target_branch_facts=(
            ("Py_TPFLAGS_INLINE_VALUES", True),
            ("is_method", True),
        ),
    ),
    "LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES": InstallationExpectation(
        "specialize_attr_loadclassattr",
        resolution="direct",
        target_branch_facts=(
            ("Py_TPFLAGS_INLINE_VALUES", True),
            ("is_method", False),
        ),
    ),
    "LOAD_ATTR_METHOD_NO_DICT": InstallationExpectation(
        "specialize_attr_loadclassattr",
        resolution="direct",
        target_branch_facts=(
            ("Py_TPFLAGS_INLINE_VALUES", False),
            ("dictoffset == 0", True),
            ("is_method", True),
        ),
    ),
    "LOAD_ATTR_NONDESCRIPTOR_NO_DICT": InstallationExpectation(
        "specialize_attr_loadclassattr",
        resolution="direct",
        target_branch_facts=(
            ("Py_TPFLAGS_INLINE_VALUES", False),
            ("dictoffset == 0", True),
            ("is_method", False),
        ),
    ),
    "LOAD_ATTR_METHOD_LAZY_DICT": InstallationExpectation(
        "specialize_attr_loadclassattr",
        resolution="direct",
        target_branch_facts=(
            ("Py_TPFLAGS_INLINE_VALUES", False),
            ("dictoffset == 0", False),
            ("is_method", True),
        ),
    ),
    "LOAD_ATTR_WITH_HINT": InstallationExpectation(
        "specialize_dict_access_hint",
        resolution="dataflow",
    ),
    "LOAD_ATTR_PROPERTY": InstallationExpectation(
        "do_specialize_instance_load_attr",
        switch_cases=("PROPERTY",),
        resolution="direct",
    ),
    "LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN": InstallationExpectation(
        "do_specialize_instance_load_attr",
        switch_cases=("GETATTRIBUTE_IS_PYTHON_FUNCTION",),
        resolution="direct",
    ),
    "COMPARE_OP_INT": InstallationExpectation(
        "_Py_Specialize_CompareOp",
        resolution="dataflow",
        target_branch_facts=(
            ("PyLong_CheckExact ( lhs )", True),
            ("_PyLong_IsCompact", True),
        ),
    ),
    "COMPARE_OP_FLOAT": InstallationExpectation(
        "_Py_Specialize_CompareOp",
        resolution="dataflow",
        target_branch_facts=(("PyFloat_CheckExact ( lhs )", True),),
    ),
    "COMPARE_OP_STR": InstallationExpectation(
        "_Py_Specialize_CompareOp",
        resolution="dataflow",
        target_branch_facts=(
            ("PyUnicode_CheckExact ( lhs )", True),
            ("cmp != Py_EQ && cmp != Py_NE", False),
        ),
    ),
    "TO_BOOL_BOOL": InstallationExpectation(
        "_Py_Specialize_ToBool",
        resolution="dataflow",
        target_branch_facts=(("PyBool_Check ( value )", True),),
    ),
    "TO_BOOL_INT": InstallationExpectation(
        "_Py_Specialize_ToBool",
        resolution="dataflow",
        target_branch_facts=(("PyLong_CheckExact ( value )", True),),
    ),
    "TO_BOOL_LIST": InstallationExpectation(
        "_Py_Specialize_ToBool",
        resolution="dataflow",
        target_branch_facts=(("PyList_CheckExact ( value )", True),),
    ),
    "TO_BOOL_NONE": InstallationExpectation(
        "_Py_Specialize_ToBool",
        resolution="dataflow",
        target_branch_facts=(("Py_IsNone ( value )", True),),
    ),
    "TO_BOOL_STR": InstallationExpectation(
        "_Py_Specialize_ToBool",
        resolution="dataflow",
        target_branch_facts=(("PyUnicode_CheckExact ( value )", True),),
    ),
    "TO_BOOL_ALWAYS_TRUE": InstallationExpectation(
        "_Py_Specialize_ToBool",
        resolution="dataflow",
        target_branch_facts=(("PyType_HasFeature", True),),
    ),
    "GET_ITER_SELF": InstallationExpectation(
        "_Py_Specialize_GetIter",
        resolution="direct",
        target_branch_facts=(
            ("tp -> tp_iter == PyObject_SelfIter", True),
        ),
    ),
    "GET_ITER_VIRTUAL": InstallationExpectation(
        "_Py_Specialize_GetIter",
        resolution="direct",
        target_branch_facts=(("tp -> _tp_iteritem != NULL", True),),
    ),
    "FOR_ITER_RANGE": InstallationExpectation(
        "_Py_Specialize_ForIter",
        resolution="direct",
        target_branch_facts=(
            ("PyStackRef_IsNull ( null_or_index )", True),
            ("tp == & PyRangeIter_Type", True),
        ),
    ),
    "FOR_ITER_GEN": InstallationExpectation(
        "_Py_Specialize_ForIter",
        resolution="direct",
        target_branch_facts=(
            ("PyStackRef_IsNull ( null_or_index )", True),
            ("tp == & PyRangeIter_Type", False),
            ("tp == & PyGen_Type && oparg <= SHRT_MAX", True),
        ),
    ),
    "FOR_ITER_LIST": InstallationExpectation(
        "_Py_Specialize_ForIter",
        resolution="direct",
        target_branch_facts=(
            ("PyStackRef_IsNull ( null_or_index )", False),
            ("tp -> _tp_iteritem != NULL", True),
            ("tp == & PyList_Type", True),
        ),
    ),
    "FOR_ITER_TUPLE": InstallationExpectation(
        "_Py_Specialize_ForIter",
        resolution="direct",
        target_branch_facts=(
            ("PyStackRef_IsNull ( null_or_index )", False),
            ("tp -> _tp_iteritem != NULL", True),
            ("tp == & PyList_Type", False),
            ("tp == & PyTuple_Type", True),
        ),
    ),
    "FOR_ITER_VIRTUAL": InstallationExpectation(
        "_Py_Specialize_ForIter",
        resolution="direct",
        target_branch_facts=(
            ("PyStackRef_IsNull ( null_or_index )", False),
        ),
    ),
    "SEND_GEN": InstallationExpectation(
        "_Py_Specialize_Send",
        resolution="direct",
        target_branch_facts=(
            ("tp == & PyGen_Type || tp == & PyCoro_Type", True),
        ),
    ),
    "SEND_VIRTUAL": InstallationExpectation(
        "_Py_Specialize_Send",
        resolution="direct",
        target_branch_facts=(("tp -> _tp_iteritem != NULL", True),),
    ),
    "SEND_ASYNC_GEN": InstallationExpectation(
        "_Py_Specialize_Send",
        resolution="direct",
        target_branch_facts=(
            ("tp == & _PyAsyncGenASend_Type", True),
        ),
    ),
    "STORE_SUBSCR_LIST_INT": InstallationExpectation(
        "_Py_Specialize_StoreSubscr",
        resolution="direct",
        target_branch_facts=(
            ("container_type == & PyList_Type", True),
            ("PyLong_CheckExact ( sub )", True),
            (
                "_PyLong_IsNonNegativeCompact ( ( PyLongObject * ) sub ) && "
                "( ( PyLongObject * ) sub ) -> long_value . ob_digit [ 0 ] < "
                "( size_t ) PyList_GET_SIZE ( container )",
                True,
            ),
        ),
    ),
    "STORE_SUBSCR_DICT": InstallationExpectation(
        "_Py_Specialize_StoreSubscr",
        resolution="direct",
        target_branch_facts=((
            "container_type -> tp_as_mapping != NULL && "
            "container_type -> tp_as_mapping -> mp_ass_subscript == "
            "_PyDict_StoreSubscript",
            True,
        ),),
    ),
    "LOAD_GLOBAL_MODULE": InstallationExpectation(
        "specialize_load_global_lock_held",
        resolution="direct",
        target_branch_facts=(("index != DKIX_EMPTY", True),),
    ),
    "LOAD_GLOBAL_BUILTIN": InstallationExpectation(
        "specialize_load_global_lock_held",
        resolution="direct",
    ),
    "CONTAINS_OP_DICT": InstallationExpectation(
        "_Py_Specialize_ContainsOp",
        resolution="direct",
        target_branch_facts=(("PyAnyDict_CheckExact ( value )", True),),
    ),
    "CONTAINS_OP_SET": InstallationExpectation(
        "_Py_Specialize_ContainsOp",
        resolution="direct",
        target_branch_facts=((
            "PySet_CheckExact ( value ) || PyFrozenSet_CheckExact ( value )",
            True,
        ),),
    ),
    "BINARY_OP_ADD_UNICODE": InstallationExpectation(
        "_Py_Specialize_BinaryOp",
        resolution="direct",
        switch_cases=("NB_ADD", "NB_INPLACE_ADD"),
        target_branch_facts=(("PyUnicode_CheckExact ( lhs )", True),),
        target_switch_cases=("NB_ADD", "NB_INPLACE_ADD"),
    ),
    "BINARY_OP_INPLACE_ADD_UNICODE": InstallationExpectation(
        "_Py_Specialize_BinaryOp",
        resolution="direct",
        switch_cases=("NB_ADD", "NB_INPLACE_ADD"),
        target_branch_facts=(
            ("PyUnicode_CheckExact ( lhs )", True),
            (
                "to_store && PyStackRef_AsPyObjectBorrow "
                "( locals [ next . op . arg ] ) == lhs",
                True,
            ),
        ),
        target_switch_cases=("NB_ADD", "NB_INPLACE_ADD"),
    ),
    "LOAD_SUPER_ATTR_ATTR": InstallationExpectation(
        "_Py_Specialize_LoadSuperAttr",
        resolution="dataflow",
        target_branch_facts=(("load_method", False),),
    ),
    "LOAD_SUPER_ATTR_METHOD": InstallationExpectation(
        "_Py_Specialize_LoadSuperAttr",
        resolution="dataflow",
        target_branch_facts=(("load_method", True),),
    ),
}


def _validate_installation(
    rule: SpecializationRule, report: InstallationReport
) -> tuple[InstallationSite, ...]:
    if report.cpython_version != rule.source.cpython_version:
        raise CodegenError(f"{rule.name} installation report changed CPython version")
    if report.commit != rule.source.commit:
        raise CodegenError(f"{rule.name} installation report changed source commit")
    try:
        expectation = INSTALLATION_EXPECTATIONS[rule.name]
    except KeyError as error:
        raise CodegenError(f"missing installation schema for {rule.name}") from error
    # CPython 3.14 installs the full-long consuming integer uops after an
    # exact-type branch, whereas 3.15's compact-long uops are selected by two
    # compactness checks.  Select the installation schema from the extracted
    # helper boundary, not from a version string: an unknown helper still
    # reaches the ordinary fail-closed path below.
    exact_long_cases = {
        "_PyLong_Add": ("NB_ADD", "NB_INPLACE_ADD"),
        "_PyLong_Multiply": ("NB_MULTIPLY", "NB_INPLACE_MULTIPLY"),
        "_PyLong_Subtract": ("NB_SUBTRACT", "NB_INPLACE_SUBTRACT"),
    }
    if rule.fast_action.helper in exact_long_cases:
        cases = exact_long_cases[rule.fast_action.helper]
        expectation = InstallationExpectation(
            "_Py_Specialize_BinaryOp",
            switch_cases=cases,
            resolution="direct",
            target_branch_facts=(("PyLong_CheckExact ( lhs )", True),),
            target_switch_cases=cases,
        )
    candidates = tuple(
        site for site in report.sites if rule.name in site.target_candidates
    )
    matching = tuple(
        site
        for site in candidates
        if site.function == expectation.function
        and (
            expectation.resolution is None
            or site.resolution == expectation.resolution
        )
        and all(
            any(fragment in condition for condition in site.lexical_conditions)
            for fragment in expectation.condition_fragments
        )
        and all(case in site.switch_cases for case in expectation.switch_cases)
        and (
            (
                not expectation.target_branch_facts
                and not expectation.target_switch_cases
            )
            or any(
                provenance.target == rule.name
                and all(
                    case in provenance.switch_cases
                    for case in expectation.target_switch_cases
                )
                and all(
                    any(
                        fragment in fact.condition
                        and fact.branch_taken is branch_taken
                        for fact in provenance.branch_facts
                    )
                    for fragment, branch_taken in expectation.target_branch_facts
                )
                for provenance in site.target_provenance
            )
        )
    )
    if not matching:
        raise CodegenError(f"{rule.name} specialization installation path changed")
    available = predicate_semantic_bindings_for_target(report, rule.name)
    try:
        for binding in available:
            PREDICATE_SEMANTIC_CATALOG.validate_binding(binding)
        required = tuple(
            binding
            for condition in (
                *expectation.condition_fragments,
                *(item[0] for item in expectation.target_branch_facts),
            )
            for binding in scan_c_predicate_bindings(
                condition, source_context="installation"
            )
        )
    except PredicateSemanticError as error:
        raise CodegenError(
            f"{rule.name} installation predicate semantics changed: {error}"
        ) from error
    for required_binding in required:
        if not any(
            binding.entry_id == required_binding.entry_id
            and binding.semantic_sha256 == required_binding.semantic_sha256
            and binding.operands == required_binding.operands
            for binding in available
        ):
            raise CodegenError(
                f"{rule.name} installation lacks catalog binding "
                f"{required_binding.entry_id}:{required_binding.operands}"
            )
    return matching


def _installation_comment(sites: tuple[InstallationSite, ...]) -> str:
    locations = ", ".join(
        f"{site.source_file}:{site.source_line} ({site.function})" for site in sites
    )
    return _installation_locations_comment((locations,))


def _installation_locations_comment(locations: tuple[str, ...]) -> str:
    return (
        "(** The specialization installation path was checked against "
        f"{', '.join(locations)}. *)\n"
    )


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _nat_list(values: tuple[int, ...]) -> str:
    return "[" + "; ".join(str(value) for value in values) + "]"


def _nat_lists(values: tuple[tuple[int, ...], ...]) -> str:
    return "[" + "; ".join(_nat_list(value) for value in values) + "]"


def _string_lists(values: tuple[tuple[str, ...], ...]) -> str:
    return "[" + "; ".join(_string_list(list(value)) for value in values) + "]"


def _proof_binding_metadata(
    rule: SpecializationRule,
    generated: str,
    *,
    fact_provenance_sha256: str | None = None,
    predicate_semantics: tuple[PredicateSemanticBinding, ...] = (),
) -> str:
    """Insert uniform, semantics-neutral source binding facts in a module.

    Individual family generators historically exposed action metadata under
    different names.  These definitions give the independent report validator
    one stable surface without selecting a proof backend by opcode name.
    """

    marker = "\n  Definition source_version"
    insertion = generated.find(marker)
    if insertion < 0:
        # Two legacy refutation-only adapters predate the common source
        # identity surface.  They are outside the positive template pipeline;
        # leave them unchanged until they receive their own typed binding.
        return generated
    source_rule = json.dumps(
        asdict(rule),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    )
    guard_facts = json.dumps(
        [
            (
                guard.uop,
                guard.exit_kind,
                guard.predicate or "",
                guard.condition,
                json.dumps(
                    guard.stack_offsets,
                    separators=(",", ":"),
                    ensure_ascii=True,
                ),
                json.dumps(
                    guard.stack_offset_expressions,
                    separators=(",", ":"),
                    ensure_ascii=True,
                ),
            )
            for guard in rule.guards
        ],
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    )
    action_precondition_facts = json.dumps(
        [
            (
                precondition.predicate or "",
                precondition.condition,
                precondition.semantic_kind,
                json.dumps(
                    precondition.operands,
                    separators=(",", ":"),
                    ensure_ascii=True,
                ),
                json.dumps(
                    precondition.stack_operands,
                    separators=(",", ":"),
                    ensure_ascii=True,
                ),
                json.dumps(
                    precondition.stack_offsets,
                    separators=(",", ":"),
                    ensure_ascii=True,
                ),
                json.dumps(
                    precondition.stack_offset_expressions,
                    separators=(",", ":"),
                    ensure_ascii=True,
                ),
                precondition.source_line,
            )
            for precondition in rule.fast_action.preconditions
        ],
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    )
    macro_parts = json.dumps(
        [getattr(part, "name", "flush") for part in rule.parts],
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    )
    state_counter_access_facts = json.dumps(
        [
            (
                getattr(part, "name", "flush"),
                getattr(part, "body_sha256", ""),
                access.target,
                access.access_kind,
                access.delta,
                access.condition,
                access.source_line,
                access.statement_sha256,
            )
            for part in rule.parts
            for access in getattr(part, "state_counter_accesses", ())
        ],
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    )
    predicate_semantics_payload = json.dumps(
        [asdict(binding) for binding in predicate_semantics],
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    )
    metadata = f'''

  Definition proof_binding_source_rule_sha256 : string :=
    {_rocq_string(hashlib.sha256(source_rule.encode("utf-8")).hexdigest())}.
  Definition proof_binding_fast_action_kind : string :=
    {_rocq_string(rule.fast_action.kind)}.
  Definition proof_binding_fast_action_uop : string :=
    {_rocq_string(rule.fast_action.uop)}.
  Definition proof_binding_fast_action_helper : string :=
    {_rocq_string(rule.fast_action.helper or "")}.
  Definition proof_binding_fast_action_operation : string :=
    {_rocq_string(rule.fast_action.semantic_operation or "")}.
  Definition proof_binding_fast_action_body_sha256 : string :=
    {_rocq_string(hashlib.sha256(rule.fast_action.body.encode("utf-8")).hexdigest())}.
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    {_rocq_string(hashlib.sha256(action_precondition_facts.encode("utf-8")).hexdigest())}.
  Definition proof_binding_guard_facts_sha256 : string :=
    {_rocq_string(hashlib.sha256(guard_facts.encode("utf-8")).hexdigest())}.
  Definition proof_binding_macro_parts_sha256 : string :=
    {_rocq_string(hashlib.sha256(macro_parts.encode("utf-8")).hexdigest())}.
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    {_rocq_string(hashlib.sha256(state_counter_access_facts.encode("utf-8")).hexdigest())}.
  Definition proof_binding_predicate_semantic_ids : list string :=
    {_string_list([binding.entry_id for binding in predicate_semantics])}.
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    {_string_list([binding.semantic_sha256 for binding in predicate_semantics])}.
  Definition proof_binding_predicate_semantic_contexts : list string :=
    {_string_list([binding.source_context for binding in predicate_semantics])}.
  Definition proof_binding_predicate_semantics_sha256 : string :=
    {_rocq_string(hashlib.sha256(predicate_semantics_payload.encode("utf-8")).hexdigest())}.
'''
    if fact_provenance_sha256 is not None:
        if not re.fullmatch(r"[0-9a-f]{64}", fact_provenance_sha256):
            raise CodegenError("invalid fact provenance ledger hash")
        metadata += f'''  Definition proof_binding_fact_provenance_sha256 : string :=
    {_rocq_string(fact_provenance_sha256)}.
'''
    return generated[:insertion] + metadata + generated[insertion:]


_COMPACT_INT_ACTION_PRECONDITIONS = (
    ("PyLong_CheckExact", "exact-int", (1,), ("1",)),
    ("PyLong_CheckExact", "exact-int", (0,), ("0",)),
    ("_PyLong_BothAreCompact", "compact-int-pair", (1, 0), ("1", "0")),
)


def _catalog_rocq_predicate(guard: object) -> str:
    predicate = getattr(guard, "predicate", None)
    operands = tuple(getattr(guard, "predicate_operands", ()))
    try:
        entry = PREDICATE_SEMANTIC_CATALOG.resolve(
            predicate, len(operands), "guard"
        )
    except PredicateSemanticError as error:
        raise CodegenError(str(error)) from error
    if entry is None:
        raise CodegenError(
            f"unresolved predicate semantics: {predicate}/{len(operands)}"
        )
    if (
        getattr(guard, "predicate_semantic_id", None) != entry.entry_id
        or getattr(guard, "predicate_semantic_sha256", None)
        != entry.semantic_sha256
    ):
        raise CodegenError(
            f"predicate catalog binding drift: {predicate}/{len(operands)}"
        )
    return entry.rocq_predicate


def _validate_compact_int_action_preconditions(rule: SpecializationRule) -> None:
    for precondition in rule.fast_action.preconditions:
        try:
            entry = PREDICATE_SEMANTIC_CATALOG.resolve(
                precondition.predicate,
                len(precondition.stack_offsets),
                "fast-action-assert",
            )
        except PredicateSemanticError as error:
            raise CodegenError(str(error)) from error
        if entry is None:
            raise CodegenError(
                f"unresolved compact-int action predicate: {precondition.predicate}"
            )
        if (
            precondition.predicate_semantic_id != entry.entry_id
            or precondition.predicate_semantic_sha256
            != entry.semantic_sha256
        ):
            raise CodegenError("compact-int action predicate catalog drift")
    extracted = tuple(
        (
            precondition.predicate,
            precondition.semantic_kind,
            precondition.stack_offsets,
            precondition.stack_offset_expressions,
        )
        for precondition in rule.fast_action.preconditions
    )
    if extracted != _COMPACT_INT_ACTION_PRECONDITIONS:
        raise CodegenError(
            "compact-int fast-action assertions changed: "
            f"{extracted!r}; expected {_COMPACT_INT_ACTION_PRECONDITIONS!r}"
        )


def _generate_int_binary(
    rule: SpecializationRule,
    automatic_contract: HelperSemanticContract | None = None,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    operation = rule.fast_action.semantic_operation
    if automatic_contract is None:
        if operation not in INT_BINARY_BACKENDS_BY_OPERATION:
            raise CodegenError(
                "unsupported exact-int binary operation: "
                f"{rule.fast_action.semantic_operation}"
            )
        if rule.family != "BINARY_OP":
            raise CodegenError(f"{rule.name} has the wrong family")
        compact_helper = INT_BINARY_HELPERS_BY_OPERATION[operation]
        exact_helper = EXACT_INT_BINARY_HELPERS_BY_OPERATION[operation]
        if rule.fast_action.helper == compact_helper:
            spec = INT_BINARY_BACKENDS_BY_OPERATION[operation]
            expected_helper = compact_helper
            expected_predicate = "_PyLong_CheckExactAndCompact"
            exact_consuming = False
        elif rule.fast_action.helper == exact_helper:
            spec = EXACT_INT_BINARY_BACKENDS_BY_OPERATION[operation]
            expected_helper = exact_helper
            expected_predicate = "PyLong_CheckExact"
            exact_consuming = True
        else:
            raise CodegenError(
                f"helper {rule.fast_action.helper!r} disagrees with operation "
                f"{operation!r}; expected {compact_helper!r} or {exact_helper!r}"
            )
        if rule.fast_action.helper != expected_helper:
            raise CodegenError(
                f"helper {rule.fast_action.helper!r} disagrees with operation "
                f"{operation!r}; expected {expected_helper!r}"
            )
        if rule.fast_action.trusted_contract != f"trusted:{expected_helper}":
            raise CodegenError(
                f"unexpected helper contract: {rule.fast_action.trusted_contract}"
            )
    else:
        if operation != automatic_contract.operation:
            raise CodegenError("automatic adapter operation binding drift")
        if rule.fast_action.helper != automatic_contract.source_helper:
            raise CodegenError("automatic adapter helper binding drift")
        if rule.fast_action.trusted_contract != automatic_contract.source_contract:
            raise CodegenError("automatic adapter trusted-contract binding drift")
        binding = automatic_contract.rocq
        exact_consuming = (
            automatic_contract.stack_protocol == "binary-consuming-action"
        )
        try:
            model_spec = (
                EXACT_INT_BINARY_BACKENDS_BY_OPERATION[operation]
                if exact_consuming
                else INT_BINARY_BACKENDS_BY_OPERATION[operation]
            )
        except KeyError as error:
            raise CodegenError(
                f"missing integer model binding for {operation!r}"
            ) from error
        spec = IntBinaryBackendSpec(
            generated_module=binding.generated_module,
            operation_name=binding.operation_name,
            guard_name=binding.guard_name,
            precondition_name=binding.precondition_name,
            # The generic model name is renderer compatibility data, not part
            # of the fast helper's semantic contract.
            generic_name=model_spec.generic_name,
            model_specialized_name=binding.model_specialized_name,
            guard_theorem="effect-ir-derived-guard",
            refinement_theorem="effect-ir-derived-refinement",
            deopt_theorem="effect-ir-derived-deopt",
        )
        expected_predicate = None
    if sum(
        isinstance(part, UopPart) and part.name == rule.fast_action.uop
        for part in rule.parts
    ) != 1:
        raise CodegenError("fast action uop is not a unique macro part")
    if len(rule.guards) != 2:
        raise CodegenError(f"{rule.name} must have exactly two integer guards")
    for guard in rule.guards:
        if (
            expected_predicate is not None
            and guard.predicate != expected_predicate
        ):
            raise CodegenError(f"unsupported guard predicate: {guard.predicate}")
        if len(guard.stack_offsets) != 1:
            raise CodegenError(f"unsupported multi-operand guard: {guard.uop}")

    if {guard.stack_offsets[0] for guard in rule.guards} != {0, 1}:
        raise CodegenError("exact-int binary must guard exactly TOS and NOS")

    action_part = next(
        (
            part
            for part in rule.parts
            if isinstance(part, UopPart) and part.name == rule.fast_action.uop
        ),
        None,
    )
    if action_part is None:
        raise CodegenError("exact-int binary action part is missing")
    if exact_consuming:
        if (
            len(action_part.stack.inputs) != 2
            or len(action_part.stack.outputs) != 1
            or "PyStackRef_CLOSE_SPECIALIZED" not in rule.fast_action.body
            or "INPUTS_DEAD" not in rule.fast_action.body
        ):
            raise CodegenError("exact-int consuming stack protocol changed")
        effects = tuple(
            effect
            for effect in rule.runtime_effects
            if effect.uop == rule.fast_action.uop
        )
        if (
            len(effects) != 1
            or effects[0].primitive != "ERROR_IF"
            or effects[0].classification != "allocation_failure"
        ):
            raise CodegenError("exact-int consuming failure protocol changed")
        guard_destruct = "as (lhs & rhs & rest & Hstack)."
        action_precondition_block = ""
        semantics_precondition = f"CPythonAddInt.{spec.precondition_name}"
    else:
        _validate_compact_int_action_preconditions(rule)
        if len(action_part.stack.outputs) != 3:
            raise CodegenError("compact-int action output protocol changed")
        guard_destruct = (
            "as (lhs & rhs & rest & Hstack & Hlhs & Hrhs)."
        )
        action_precondition_block = '''
  (** Derived from the three source [assert] statements in the fast action. *)
  Definition extracted_action_precondition (s : State) : Prop :=
    exists lhs rhs rest,
      stack s = VExactInt rhs :: VExactInt lhs :: rest /\\
      is_compact_payload lhs = true /\\
      is_compact_payload rhs = true.

  Theorem extracted_action_precondition_binding :
    forall s,
      extracted_action_precondition s <->
      CompactIntBinaryTemplate.source_action_precondition s.
  Proof. intros s; reflexivity. Qed.

  Theorem extracted_guard_sufficient :
    forall s,
      extracted_guard s = true ->
      extracted_action_precondition s.
  Proof.
    intros [stk pc pending] Hguard.
    destruct stk as [|rhs tail].
    { discriminate. }
    destruct tail as [|lhs rest].
    { discriminate. }
    apply andb_true_iff in Hguard as [Hlhs Hrhs].
    destruct (is_exact_compact_int_true lhs Hlhs) as (a & -> & Ha).
    destruct (is_exact_compact_int_true rhs Hrhs) as (b & -> & Hb).
    exists a, b, rest.
    split; first reflexivity.
    split; assumption.
  Qed.
'''
        semantics_precondition = "extracted_action_precondition"

    guards = sorted(rule.guards, key=lambda guard: guard.stack_offsets[0], reverse=True)
    guard_terms = [
        f"{_catalog_rocq_predicate(guard)} slot{guard.stack_offsets[0]}"
        for guard in guards
    ]
    guard_expression = " && ".join(guard_terms)
    helper = (
        HELPER_SEMANTICS[rule.fast_action.helper]
        if automatic_contract is None
        else automatic_contract.rocq.helper_term
    )
    extracted_specialized = f"extracted_specialized_{spec.operation_name}"
    extracted_refinement = f"extracted_{spec.operation_name}_refinement"
    generic_name = spec.generic_name
    generic_path_block = ""
    if generic_path_ir is not None:
        if exact_consuming:
            raise CodegenError(
                "guard-directed arbitrary-precision integer path is not "
                "implemented"
            )
        if (
            not generic_path_ir.resolved
            or generic_path_ir.value_domain != "exact-compact-int"
            or generic_path_ir.semantic_operation != operation
            or generic_path_ir.input_arity != 2
            or generic_path_ir.output_arity != 1
        ):
            raise CodegenError(
                "guard-directed generic path disagrees with the fast action"
            )
        try:
            generic_path_operation_term = (
                automatic_contract.rocq.operation_term
                if automatic_contract is not None
                else INT_BINARY_ROCQ_OPERATION_BY_OPERATION[operation]
            )
        except KeyError as error:
            raise CodegenError(
                "generic path has no Rocq arithmetic primitive"
            ) from error
        generic_name = "extracted_source_generic"
        generic_path_block = f'''
  (** The positive generic path was extracted from CPython under the runtime
      guard.  Outside that context the actual generic operation remains an
      opaque fallback; its other Python cases are not modeled here. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_source_generic (s : State) : Outcome :=
    if extracted_guard s then
      match stack s with
      | VExactInt rhs :: VExactInt lhs :: rest =>
          finish s rest (VExactInt ({generic_path_operation_term} lhs rhs))
      | _ => {spec.generic_name} s
      end
    else {spec.generic_name} s.

  Theorem extracted_source_generic_path_agreement :
    forall s lhs rhs rest,
      stack s = VExactInt rhs :: VExactInt lhs :: rest ->
      is_compact_payload lhs = true ->
      is_compact_payload rhs = true ->
      extracted_source_generic s =
        finish s rest (VExactInt ({generic_path_operation_term} lhs rhs)).
  Proof.
    intros s lhs rhs rest Hstack Hlhs Hrhs.
    unfold extracted_source_generic, extracted_guard.
    rewrite Hstack. simpl. rewrite Hlhs, Hrhs. reflexivity.
  Qed.

  Theorem extracted_source_generic_deopt_preservation :
    forall s,
      extracted_guard s = false ->
      extracted_source_generic (deopt s) = extracted_source_generic s.
  Proof. intros s _. unfold deopt. reflexivity. Qed.

  Theorem extracted_source_generic_matches_generic :
    forall s, extracted_source_generic s = {spec.generic_name} s.
  Proof.
    intros s.
    unfold extracted_source_generic, extracted_guard, {spec.generic_name}.
    destruct (stack s) as [|rhs [|lhs rest]]; try reflexivity.
    destruct rhs; destruct lhs; simpl;
      repeat destruct (is_compact_payload _); reflexivity.
  Qed.
'''

    if exact_consuming:
        if automatic_contract is None:
            try:
                rocq_operation = INT_BINARY_ROCQ_OPERATION_BY_OPERATION[
                    operation
                ]
                generic_agreement = INT_BINARY_GENERIC_AGREEMENT_BY_OPERATION[
                    operation
                ]
                helper_contract = "fun _ _ => eq_refl"
            except KeyError as error:
                raise CodegenError(
                    f"missing exact-int template metadata: {spec.operation_name}"
                ) from error
        else:
            rocq_operation = automatic_contract.rocq.operation_term
            legacy_generic = automatic_contract.legacy_generic_rocq
            if legacy_generic is None:
                raise CodegenError(
                    "legacy exact-int renderer lacks compatibility-only "
                    "generic agreement"
                )
            generic_agreement = legacy_generic.generic_agreement_theorem
            helper_contract = (
                automatic_contract.rocq.helper_contract_theorem
            )
        template_import = "Specialization PureBinaryTemplate"
        template_instance = f'''
  Definition extracted_template_instance :
      ExactIntBinaryTemplate.Instance :=
    {{| ExactIntBinaryTemplate.operation := {rocq_operation};
       ExactIntBinaryTemplate.generic := {spec.generic_name};
       ExactIntBinaryTemplate.helper := {helper};
       ExactIntBinaryTemplate.extracted_guard := extracted_guard;
       ExactIntBinaryTemplate.extracted_specialized :=
         {extracted_specialized};
       ExactIntBinaryTemplate.guard_binding :=
         extracted_guard_matches_hand_model;
       ExactIntBinaryTemplate.specialized_binding :=
         fun _ => eq_refl;
       ExactIntBinaryTemplate.helper_contract := {helper_contract};
       ExactIntBinaryTemplate.generic_agreement := {generic_agreement}
    |}}.
'''
        refinement_proof = '''intros s Hguard.
    exact (ExactIntBinaryTemplate.guarded_refinement
      extracted_template_instance s Hguard).'''
        obligations_definition = '''Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics :=
    CPythonEffectBridges.expose_selected_stage_obligations
      __CAPABILITY_BRIDGE_GUARD_OBLIGATIONS__
      __CAPABILITY_BRIDGE_FAST_OBLIGATIONS__
      __CAPABILITY_BRIDGE_DEOPT_OBLIGATIONS__
      (ExactIntBinaryTemplate.proof_obligations
        extracted_template_instance).'''
        dispatch_proof = '''intros s.
    exact (ExactIntBinaryTemplate.dispatch_matches_generic
      extracted_template_instance s).'''
        conditional_proof = '''intros s.
    exact (ExactIntBinaryTemplate.conditional_contextual_refinement
      extracted_template_instance s).'''
    else:
        if automatic_contract is None:
            try:
                rocq_operation = INT_BINARY_ROCQ_OPERATION_BY_OPERATION[
                    operation
                ]
                helper_contract = INT_BINARY_HELPER_CONTRACT_BY_OPERATION[
                    operation
                ]
                generic_agreement = INT_BINARY_GENERIC_AGREEMENT_BY_OPERATION[
                    operation
                ]
            except KeyError as error:
                raise CodegenError(
                    f"missing compact-int template metadata: {spec.operation_name}"
                ) from error
        else:
            rocq_operation = automatic_contract.rocq.operation_term
            helper_contract = (
                automatic_contract.rocq.helper_contract_theorem
            )
            legacy_generic = automatic_contract.legacy_generic_rocq
            generic_agreement = (
                ""
                if legacy_generic is None
                else legacy_generic.generic_agreement_theorem
            )
        template_import = "Specialization PureBinaryTemplate"
        if generic_path_ir is not None:
            template_instance = f'''
  Definition extracted_template_instance :
      GuardDirectedCompactIntBinaryTemplate.Instance :=
    {{| GuardDirectedCompactIntBinaryTemplate.operation := {rocq_operation};
       GuardDirectedCompactIntBinaryTemplate.generic := {generic_name};
       GuardDirectedCompactIntBinaryTemplate.helper := {helper};
       GuardDirectedCompactIntBinaryTemplate.extracted_guard := extracted_guard;
       GuardDirectedCompactIntBinaryTemplate.extracted_specialized :=
         {extracted_specialized};
       GuardDirectedCompactIntBinaryTemplate.action_precondition :=
         extracted_action_precondition;
       GuardDirectedCompactIntBinaryTemplate.action_precondition_binding :=
         extracted_action_precondition_binding;
       GuardDirectedCompactIntBinaryTemplate.guard_sufficiency :=
         extracted_guard_sufficient;
       GuardDirectedCompactIntBinaryTemplate.specialized_binding :=
         fun _ => eq_refl;
       GuardDirectedCompactIntBinaryTemplate.helper_contract := {helper_contract};
       GuardDirectedCompactIntBinaryTemplate.generic_path_agreement :=
         extracted_source_generic_path_agreement;
       GuardDirectedCompactIntBinaryTemplate.deopt_generic_preservation :=
         extracted_source_generic_deopt_preservation
    |}}.
'''
            refinement_proof = '''intros s Hguard.
    exact (GuardDirectedCompactIntBinaryTemplate.guarded_refinement
      extracted_template_instance s Hguard).'''
            obligations_definition = '''Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics :=
    CPythonEffectBridges.expose_selected_stage_obligations
      __CAPABILITY_BRIDGE_GUARD_OBLIGATIONS__
      __CAPABILITY_BRIDGE_FAST_OBLIGATIONS__
      __CAPABILITY_BRIDGE_DEOPT_OBLIGATIONS__
      (GuardDirectedCompactIntBinaryTemplate.proof_obligations
        extracted_template_instance).'''
            dispatch_proof = '''intros s.
    transitivity (extracted_source_generic s).
    - exact (GuardDirectedCompactIntBinaryTemplate.dispatch_matches_generic
        extracted_template_instance s).
    - apply extracted_source_generic_matches_generic.'''
            conditional_proof = '''intros s.
    exact (GuardDirectedCompactIntBinaryTemplate.conditional_contextual_refinement
      extracted_template_instance s).'''
        else:
            if not generic_agreement:
                raise CodegenError(
                    "legacy compact-int renderer lacks compatibility-only "
                    "generic agreement"
                )
            template_instance = f'''
  Definition extracted_template_instance :
      CompactIntBinaryTemplate.Instance :=
    {{| CompactIntBinaryTemplate.operation := {rocq_operation};
       CompactIntBinaryTemplate.generic := {spec.generic_name};
       CompactIntBinaryTemplate.helper := {helper};
       CompactIntBinaryTemplate.extracted_guard := extracted_guard;
       CompactIntBinaryTemplate.extracted_specialized :=
         {extracted_specialized};
       CompactIntBinaryTemplate.action_precondition :=
         extracted_action_precondition;
       CompactIntBinaryTemplate.guard_binding :=
         extracted_guard_matches_hand_model;
       CompactIntBinaryTemplate.action_precondition_binding :=
         extracted_action_precondition_binding;
       CompactIntBinaryTemplate.guard_sufficiency :=
         extracted_guard_sufficient;
       CompactIntBinaryTemplate.specialized_binding :=
         fun _ => eq_refl;
       CompactIntBinaryTemplate.helper_contract := {helper_contract};
       CompactIntBinaryTemplate.generic_agreement := {generic_agreement}
    |}}.
'''
            refinement_proof = '''intros s Hguard.
    exact (CompactIntBinaryTemplate.guarded_refinement
      extracted_template_instance s Hguard).'''
            obligations_definition = '''Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics :=
    CPythonEffectBridges.expose_selected_stage_obligations
      __CAPABILITY_BRIDGE_GUARD_OBLIGATIONS__
      __CAPABILITY_BRIDGE_FAST_OBLIGATIONS__
      __CAPABILITY_BRIDGE_DEOPT_OBLIGATIONS__
      (CompactIntBinaryTemplate.proof_obligations
        extracted_template_instance).'''
            dispatch_proof = '''intros s.
    exact (CompactIntBinaryTemplate.dispatch_matches_generic
      extracted_template_instance s).'''
            conditional_proof = '''intros s.
    exact (CompactIntBinaryTemplate.conditional_contextual_refinement
      extracted_template_instance s).'''

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.
From CRIS.cpython_common Require Import {template_import}.

Import ListNotations.
Open Scope string_scope.
Open Scope nat_scope.

Module {spec.generated_module}.
  Import CPythonAddInt.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_predicates : list string :=
    {_string_list([guard.predicate for guard in rule.guards])}.
  Definition guard_predicate_semantic_ids : list string :=
    {_string_list([guard.predicate_semantic_id for guard in rule.guards])}.
  Definition guard_predicate_semantic_sha256s : list string :=
    {_string_list([guard.predicate_semantic_sha256 for guard in rule.guards])}.
  Definition guard_stack_offsets : list nat :=
    [{'; '.join(str(guard.stack_offsets[0]) for guard in rule.guards)}].
  Definition fast_uop : string := {_rocq_string(rule.fast_action.uop)}.
  Definition fast_helper : string := {_rocq_string(rule.fast_action.helper)}.
  Definition semantic_operation : string :=
    {_rocq_string(rule.fast_action.semantic_operation)}.
  Definition action_predicate_semantic_ids : list string :=
    {_string_list([item.predicate_semantic_id for item in rule.fast_action.preconditions])}.
  Definition action_predicate_semantic_sha256s : list string :=
    {_string_list([item.predicate_semantic_sha256 for item in rule.fast_action.preconditions])}.
  Definition required_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.

  Definition extracted_guard (s : State) : bool :=
    match stack s with
    | slot0 :: slot1 :: _ => {guard_expression}
    | _ => false
    end.

  Definition {extracted_specialized} (s : State) : Outcome :=
    if extracted_guard s then
      match stack s with
      | VExactInt rhs :: VExactInt lhs :: rest =>
          finish s rest ({helper} lhs rhs)
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).
{generic_path_block}

  (** Interpreter dispatch after the generated specialized opcode.  A guard
      miss transfers to the generic family member at the deoptimized state;
      successful and exceptional fast-path outcomes are returned directly. *)
  Definition extracted_dispatch (s : State) : Outcome :=
    match {extracted_specialized} s with
    | Deoptimized s' => {generic_name} s'
    | out => out
    end.

  Theorem extracted_guard_matches_hand_model :
    forall s, extracted_guard s = {spec.guard_name} s.
  Proof. reflexivity. Qed.

  Theorem extracted_specialized_matches_hand_model :
    forall s, {extracted_specialized} s = {spec.model_specialized_name} s.
  Proof. reflexivity. Qed.
{action_precondition_block}
{template_instance}

  Theorem {extracted_refinement} :
    forall s,
      extracted_guard s = true ->
      contextual_refinement
        ({extracted_specialized} s)
        ({generic_name} s).
  Proof.
    {refinement_proof}
  Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := CPythonAddInt.State;
       CPythonSpecialization.Outcome := CPythonAddInt.Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         {semantics_precondition};
       CPythonSpecialization.specialized := {extracted_specialized};
       CPythonSpecialization.generic := {generic_name};
       CPythonSpecialization.deopt := CPythonAddInt.deopt;
       CPythonSpecialization.contextual_refinement :=
         CPythonAddInt.contextual_refinement |}}.

  {obligations_definition}

  Theorem extracted_conditional_contextual_refinement :
    forall s,
      contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics s)
        ({generic_name} s).
  Proof.
    {conditional_proof}
  Qed.

  (** This unconditional rule is consumed by the CRIS module proof.  It
      combines fast-path refinement on a guard hit with preservation by the
      extracted deoptimization edge on a guard miss. *)
  Theorem extracted_dispatch_matches_generic :
    forall s, extracted_dispatch s = {spec.generic_name} s.
  Proof.
    {dispatch_proof}
  Qed.
End {spec.generated_module}.

Print Assumptions {spec.generated_module}.{extracted_refinement}.
Print Assumptions
  {spec.generated_module}.extracted_conditional_contextual_refinement.
Print Assumptions {spec.generated_module}.extracted_dispatch_matches_generic.
'''


def _generate_float_binary(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    try:
        operation = rule.fast_action.semantic_operation
        spec = FLOAT_BINARY_BACKENDS_BY_OPERATION[operation]
    except KeyError as error:
        raise CodegenError(
            f"unsupported exact-float binary operation: {rule.fast_action.semantic_operation}"
        ) from error
    if rule.family != "BINARY_OP":
        raise CodegenError(f"{rule.name} has the wrong family")
    if rule.fast_action.kind != "uop":
        raise CodegenError(f"{rule.name} must have a direct fast uop")
    if sum(
        isinstance(part, UopPart) and part.name == rule.fast_action.uop
        for part in rule.parts
    ) != 1:
        raise CodegenError("fast action uop is not a unique macro part")
    consume_helper = "_PyFloat_FromDouble_ConsumeInputs"
    if rule.fast_action.helper is None:
        consuming = False
        expected_contract = f"trusted:uop:{rule.fast_action.uop}"
        expected_effect = ("ERROR_NO_POP", "allocation_failure")
        fast_helper_term = "None"
    elif rule.fast_action.helper == consume_helper:
        consuming = True
        expected_contract = f"trusted:{consume_helper}"
        expected_effect = ("ERROR_IF", "allocation_failure")
        fast_helper_term = f"Some {_rocq_string(consume_helper)}"
    else:
        raise CodegenError(f"unexpected float helper: {rule.fast_action.helper}")
    if rule.fast_action.trusted_contract != expected_contract:
        raise CodegenError(f"unexpected float contract: {rule.fast_action.trusted_contract}")
    fast_runtime_effects = tuple(
        effect
        for effect in rule.runtime_effects
        if effect.uop == rule.fast_action.uop
    )
    if len(fast_runtime_effects) != 1:
        raise CodegenError(f"{rule.name} changed its direct-uop runtime effects")
    runtime_effect = fast_runtime_effects[0]
    if (
        runtime_effect.primitive != expected_effect[0]
        or runtime_effect.classification != expected_effect[1]
    ):
        raise CodegenError(f"{rule.name} changed its allocation-failure path")
    if len(rule.guards) != 2:
        raise CodegenError(f"{rule.name} must have exactly two float guards")
    for guard in rule.guards:
        if guard.predicate != "PyFloat_CheckExact":
            raise CodegenError(f"unsupported float guard predicate: {guard.predicate}")
        if len(guard.stack_offsets) != 1:
            raise CodegenError(f"unsupported multi-operand guard: {guard.uop}")
    if {guard.stack_offsets[0] for guard in rule.guards} != {0, 1}:
        raise CodegenError(f"{rule.name} must guard exactly TOS and NOS")

    action_part = next(
        (
            part
            for part in rule.parts
            if isinstance(part, UopPart) and part.name == rule.fast_action.uop
        ),
        None,
    )
    if action_part is None or len(action_part.stack.inputs) != 2:
        raise CodegenError("exact-float action input protocol changed")
    if consuming:
        if (
            len(action_part.stack.outputs) != 1
            or consume_helper not in rule.fast_action.body
            or "INPUTS_DEAD" not in rule.fast_action.body
        ):
            raise CodegenError("exact-float consuming stack protocol changed")
    elif len(action_part.stack.outputs) != 3:
        raise CodegenError("exact-float direct stack protocol changed")

    guards = sorted(rule.guards, key=lambda guard: guard.stack_offsets[0], reverse=True)
    guard_terms = [
        f"is_exact_float slot{guard.stack_offsets[0]}" for guard in guards
    ]
    guard_expression = " && ".join(guard_terms)
    extracted_specialized = f"extracted_specialized_{spec.operation_name}"
    extracted_refinement = f"extracted_{spec.operation_name}_refinement"
    operation_term = {
        "add": "Z.add",
        "multiply": "Z.mul",
        "subtract": "Z.sub",
    }[operation]
    generic_agreement = {
        "add": "generic_add_float_agrees",
        "multiply": "generic_multiply_float_agrees",
        "subtract": "generic_subtract_float_agrees",
    }[operation]
    generic_name = spec.generic_name
    generic_path_block = ""
    dispatch_proof = '''intros s.
    exact (ExactFloatBinaryTemplate.dispatch_matches_generic
      extracted_template_instance s).'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.value_domain != "exact-float"
            or generic_path_ir.semantic_operation != operation
            or generic_path_ir.input_arity != 2
            or generic_path_ir.output_arity != 1
        ):
            raise CodegenError(
                "guard-directed exact-float path disagrees with the fast action"
            )
        generic_name = "extracted_source_generic"
        generic_agreement = "extracted_source_generic_path_agreement"
        generic_path_block = f'''
  (** Only the generic branch reachable under the exact-float guard is
      materialized.  The generic opcode's unrelated Python cases remain an
      opaque compatibility fallback and are not proof authority. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_source_generic (s : State) : Outcome :=
    if extracted_guard s then
      match stack s with
      | VFloat rhs :: VFloat lhs :: rest =>
          finish s rest (VFloat ({operation_term} lhs rhs))
      | _ => {spec.generic_name} s
      end
    else {spec.generic_name} s.

  Theorem extracted_source_generic_path_agreement :
    generic_float_agrees extracted_source_generic {operation_term}.
  Proof.
    intros s lhs rhs rest Hstack.
    unfold extracted_source_generic, extracted_guard.
    rewrite Hstack. reflexivity.
  Qed.

  Theorem extracted_source_generic_matches_generic :
    forall s, extracted_source_generic s = {spec.generic_name} s.
  Proof.
    intros s.
    unfold extracted_source_generic, extracted_guard, {spec.generic_name}.
    destruct (stack s) as [|rhs [|lhs rest]]; try reflexivity.
    destruct rhs; destruct lhs; reflexivity.
  Qed.
'''
        dispatch_proof = '''intros s.
    transitivity (extracted_source_generic s).
    - exact (ExactFloatBinaryTemplate.dispatch_matches_generic
        extracted_template_instance s).
    - apply extracted_source_generic_matches_generic.'''

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String ZArith.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.
From CRIS.cpython_float_binary Require Import BinaryOpFloat.
From CRIS.cpython_common Require Import Specialization FloatBinaryTemplate.

Import ListNotations.
Open Scope string_scope.
Open Scope nat_scope.

Module {spec.generated_module}.
  Import CPythonAddInt CPythonFloatBinary.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_predicates : list string :=
    {_string_list([guard.predicate for guard in rule.guards])}.
  Definition guard_stack_offsets : list nat :=
    [{'; '.join(str(guard.stack_offsets[0]) for guard in rule.guards)}].
  Definition fast_uop : string := {_rocq_string(rule.fast_action.uop)}.
  Definition fast_helper : option string := {fast_helper_term}.
  Definition semantic_operation : string :=
    {_rocq_string(rule.fast_action.semantic_operation)}.
  Definition required_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.
  Definition excluded_runtime_effects : list string :=
    [{_rocq_string(f'{runtime_effect.classification}:{runtime_effect.primitive}')}].

  Definition extracted_guard (s : State) : bool :=
    match stack s with
    | slot0 :: slot1 :: _ => {guard_expression}
    | _ => false
    end.

{generic_path_block}

  Definition {extracted_specialized} (s : State) : Outcome :=
    if extracted_guard s then
      match stack s with
      | VFloat rhs :: VFloat lhs :: rest =>
          finish s rest ({spec.trusted_action_name} lhs rhs)
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition extracted_dispatch (s : State) : Outcome :=
    match {extracted_specialized} s with
    | Deoptimized s' => {generic_name} s'
    | out => out
    end.

  Theorem extracted_guard_matches_model :
    forall s, extracted_guard s = {spec.guard_name} s.
  Proof. reflexivity. Qed.

  Theorem extracted_specialized_matches_model :
    forall s, {extracted_specialized} s = {spec.model_specialized_name} s.
  Proof. reflexivity. Qed.

  Definition extracted_template_instance :
      ExactFloatBinaryTemplate.Instance :=
    {{| ExactFloatBinaryTemplate.operation := {operation_term};
       ExactFloatBinaryTemplate.generic := {generic_name};
       ExactFloatBinaryTemplate.helper := {spec.trusted_action_name};
       ExactFloatBinaryTemplate.extracted_guard := extracted_guard;
       ExactFloatBinaryTemplate.extracted_specialized :=
         {extracted_specialized};
       ExactFloatBinaryTemplate.guard_binding :=
         extracted_guard_matches_model;
       ExactFloatBinaryTemplate.specialized_binding :=
         fun _ => eq_refl;
       ExactFloatBinaryTemplate.helper_contract :=
         fun _ _ => eq_refl;
       ExactFloatBinaryTemplate.generic_agreement := {generic_agreement}
    |}}.

  Theorem {extracted_refinement} :
    forall s,
      extracted_guard s = true ->
      contextual_refinement
        ({extracted_specialized} s)
        ({generic_name} s).
  Proof.
    intros s Hguard.
    exact (ExactFloatBinaryTemplate.guarded_refinement
      extracted_template_instance s Hguard).
  Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := CPythonAddInt.State;
       CPythonSpecialization.Outcome := CPythonAddInt.Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         CPythonFloatBinary.{spec.precondition_name};
       CPythonSpecialization.specialized := {extracted_specialized};
       CPythonSpecialization.generic := {generic_name};
       CPythonSpecialization.deopt := CPythonAddInt.deopt;
       CPythonSpecialization.contextual_refinement :=
         CPythonAddInt.contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics :=
    CPythonEffectBridges.expose_selected_stage_obligations
      __CAPABILITY_BRIDGE_GUARD_OBLIGATIONS__
      __CAPABILITY_BRIDGE_FAST_OBLIGATIONS__
      __CAPABILITY_BRIDGE_DEOPT_OBLIGATIONS__
      (ExactFloatBinaryTemplate.proof_obligations
        extracted_template_instance).

  Theorem extracted_conditional_contextual_refinement :
    forall s,
      contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics s)
        ({generic_name} s).
  Proof.
    intros s.
    exact (ExactFloatBinaryTemplate.conditional_contextual_refinement
      extracted_template_instance s).
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall s, extracted_dispatch s = {spec.generic_name} s.
  Proof.
    {dispatch_proof}
  Qed.
End {spec.generated_module}.

Print Assumptions {spec.generated_module}.{extracted_refinement}.
Print Assumptions
  {spec.generated_module}.extracted_conditional_contextual_refinement.
Print Assumptions {spec.generated_module}.extracted_dispatch_matches_generic.
'''


def _generate_unpack_tuple(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    if rule.family != "UNPACK_SEQUENCE" or rule.deopt.target != "UNPACK_SEQUENCE":
        raise CodegenError("exact-tuple unpack changed family/deopt target")
    if rule.fast_action.kind != "uop" or rule.fast_action.helper is not None:
        raise CodegenError("exact-tuple unpack must use a direct uop body")
    if rule.fast_action.semantic_operation is not None:
        raise CodegenError("exact-tuple unpack acquired an arithmetic operation")
    if sum(
        isinstance(part, UopPart) and part.name == rule.fast_action.uop
        for part in rule.parts
    ) != 1:
        raise CodegenError("exact-tuple unpack action is not a unique macro part")
    if rule.fast_action.trusted_contract != f"trusted:uop:{rule.fast_action.uop}":
        raise CodegenError("exact-tuple unpack direct-uop contract changed")
    if len(rule.guards) != 2:
        raise CodegenError("UNPACK_SEQUENCE_TUPLE must have type and arity guards")
    type_guard = next(
        (guard for guard in rule.guards if guard.predicate == "PyTuple_CheckExact"),
        None,
    )
    arity_guard = next(
        (guard for guard in rule.guards if "PyTuple_GET_SIZE" in guard.condition),
        None,
    )
    if type_guard is None or arity_guard is None:
        raise CodegenError("UNPACK_SEQUENCE_TUPLE guard shape changed")

    generic_definition = '''  Definition extracted_generic
      (oparg : nat) (s : State) : Outcome := generic_unpack oparg s.'''
    dispatch_definition = '''  Definition extracted_dispatch (oparg : nat) (s : State) : Outcome :=
    dispatch_unpack_tuple oparg s.'''
    refinement_proof = '''intros oparg s Hguard.
    unfold extracted_generic.
    rewrite extracted_guard_matches_hand_model in Hguard.
    rewrite extracted_specialized_matches_hand_model.
    apply unpack_tuple_refinement. exact Hguard.'''
    deopt_proof = '''unfold extracted_generic.
      apply unpack_tuple_deopt_preservation.
      rewrite <- extracted_guard_matches_hand_model.
      exact Hguard.'''
    dispatch_proof = '''intros oparg s. unfold extracted_generic.
    apply dispatch_unpack_tuple_matches_generic.'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation != "unpack"
            or generic_path_ir.value_domain != "unpack-source-slice"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError("guard-directed tuple unpack path disagrees")
        generic_definition = f'''  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic (oparg : nat) (s : State) : Outcome :=
    if extracted_guard oparg s
    then extracted_specialized_unpack oparg s
    else generic_unpack oparg s.'''
        dispatch_definition = '''  Definition extracted_dispatch (oparg : nat) (s : State) : Outcome :=
    CPythonSpecialization.dispatch (extracted_semantics oparg) s.'''
        refinement_proof = '''intros oparg s Hguard.
    unfold contextual_refinement, extracted_generic.
    rewrite Hguard. reflexivity.'''
        deopt_proof = "reflexivity."
        dispatch_proof = '''intros oparg s.
    unfold extracted_dispatch.
    rewrite extracted_framework_dispatch_matches_generic.
    unfold extracted_generic.
    destruct (extracted_guard oparg s) eqn:Hguard.
    - rewrite extracted_specialized_matches_hand_model.
      apply unpack_tuple_refinement.
      rewrite <- extracted_guard_matches_hand_model.
      exact Hguard.
    - reflexivity.'''

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module UnpackSequenceTupleExtracted.
  Import CPythonUnpackTuple.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition fast_uop : string := {_rocq_string(rule.fast_action.uop)}.
  Definition fast_helper : option string := None.
  Definition required_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.

  Definition extracted_guard (oparg : nat) (s : State) : bool :=
    match stack s with
    | VExactTuple items :: _ => Nat.eqb (List.length items) oparg
    | _ => false
    end.

  Definition extracted_specialized_unpack
      (oparg : nat) (s : State) : Outcome :=
    if extracted_guard oparg s then
      match stack s with
      | VExactTuple items :: rest =>
          finish s rest (trusted_unpack_exact_tuple items)
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

{generic_definition}

  Theorem extracted_guard_matches_hand_model :
    forall oparg s,
      extracted_guard oparg s = guard_unpack_tuple oparg s.
  Proof. reflexivity. Qed.

  Theorem extracted_specialized_matches_hand_model :
    forall oparg s,
      extracted_specialized_unpack oparg s =
      specialized_unpack_tuple oparg s.
  Proof. reflexivity. Qed.

  Theorem extracted_unpack_tuple_refinement :
    forall oparg s,
      extracted_guard oparg s = true ->
      contextual_refinement
        (extracted_specialized_unpack oparg s)
        (extracted_generic oparg s).
  Proof.
    {refinement_proof}
  Qed.

  Definition extracted_semantics (oparg : nat)
      : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := CPythonUnpackTuple.State;
       CPythonSpecialization.Outcome := CPythonUnpackTuple.Outcome;
       CPythonSpecialization.guard := extracted_guard oparg;
       CPythonSpecialization.fast_path_precondition :=
         CPythonUnpackTuple.fast_path_precondition oparg;
       CPythonSpecialization.specialized := extracted_specialized_unpack oparg;
       CPythonSpecialization.generic := extracted_generic oparg;
       CPythonSpecialization.deopt := CPythonUnpackTuple.deopt;
       CPythonSpecialization.contextual_refinement :=
         CPythonUnpackTuple.contextual_refinement |}}.

  Definition extracted_proof_obligations (oparg : nat) :
      CPythonSpecialization.ProofObligations (extracted_semantics oparg).
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - intros s Hguard.
      change (extracted_guard oparg s = true) in Hguard.
      change (fast_path_precondition oparg s).
      rewrite extracted_guard_matches_hand_model in Hguard.
      apply unpack_tuple_guard_sufficient. exact Hguard.
    - intros s Hguard.
      change (extracted_guard oparg s = true) in Hguard.
      change (contextual_refinement
        (extracted_specialized_unpack oparg s) (extracted_generic oparg s)).
      apply extracted_unpack_tuple_refinement. exact Hguard.
    - intros s Hguard.
      change (extracted_guard oparg s = false) in Hguard.
      change (contextual_refinement
        (extracted_generic oparg (deopt s)) (extracted_generic oparg s)).
      {deopt_proof}
  Defined.

  Theorem extracted_conditional_contextual_refinement :
    forall oparg s,
      contextual_refinement
        (CPythonSpecialization.dispatch (extracted_semantics oparg) s)
        (extracted_generic oparg s).
  Proof.
    intros oparg.
    apply CPythonSpecialization.conditional_contextual_refinement.
    exact (extracted_proof_obligations oparg).
  Qed.

  Theorem extracted_framework_dispatch_matches_generic :
    forall oparg s,
      CPythonSpecialization.dispatch (extracted_semantics oparg) s =
      extracted_generic oparg s.
  Proof.
    intros oparg s.
    change (CPythonUnpackTuple.contextual_refinement
      (CPythonSpecialization.dispatch (extracted_semantics oparg) s)
      (extracted_generic oparg s)).
    apply extracted_conditional_contextual_refinement.
  Qed.

{dispatch_definition}

  Theorem extracted_dispatch_matches_generic :
    forall oparg s,
      extracted_dispatch oparg s = generic_unpack oparg s.
  Proof.
    {dispatch_proof}
  Qed.
End UnpackSequenceTupleExtracted.

Print Assumptions
  UnpackSequenceTupleExtracted.extracted_unpack_tuple_refinement.
Print Assumptions
  UnpackSequenceTupleExtracted.extracted_conditional_contextual_refinement.
Print Assumptions
  UnpackSequenceTupleExtracted.extracted_dispatch_matches_generic.
'''


def _generate_unpack_list(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    if rule.family != "UNPACK_SEQUENCE" or rule.deopt.target != "UNPACK_SEQUENCE":
        raise CodegenError("UNPACK_SEQUENCE_LIST changed family/deopt target")
    if rule.fast_action.kind != "uop" or rule.fast_action.helper is not None:
        raise CodegenError("UNPACK_SEQUENCE_LIST changed direct fast action")
    if rule.fast_action.semantic_operation is not None:
        raise CodegenError("UNPACK_SEQUENCE_LIST acquired an arithmetic operation")
    if sum(
        isinstance(part, UopPart) and part.name == rule.fast_action.uop
        for part in rule.parts
    ) != 1:
        raise CodegenError("UNPACK_SEQUENCE_LIST action is not a unique macro part")
    if rule.fast_action.trusted_contract != f"trusted:uop:{rule.fast_action.uop}":
        raise CodegenError("UNPACK_SEQUENCE_LIST changed direct-uop contract")
    if len(rule.fast_action.inputs) != 1 or len(rule.fast_action.outputs) != 1:
        raise CodegenError("UNPACK_SEQUENCE_LIST changed stack effect")
    if len(rule.guards) != 3:
        raise CodegenError("UNPACK_SEQUENCE_LIST changed guard count")
    if not any(guard.predicate == "PyList_CheckExact" for guard in rule.guards):
        raise CodegenError("UNPACK_SEQUENCE_LIST lost exact-list guard")
    if not any(guard.predicate == "LOCK_OBJECT" for guard in rule.guards):
        raise CodegenError("UNPACK_SEQUENCE_LIST lost object-lock guard")
    if not any("PyList_GET_SIZE" in guard.condition for guard in rule.guards):
        raise CodegenError("UNPACK_SEQUENCE_LIST lost arity guard")
    for fragment in ("PyList_ITEMS", "UNLOCK_OBJECT", "DECREF_INPUTS"):
        if fragment not in rule.fast_action.body:
            raise CodegenError(f"UNPACK_SEQUENCE_LIST lost fast action {fragment}")
    if tuple(item.classification for item in rule.exits) != (
        "specialization_guard", "specialization_guard", "specialization_guard"
    ):
        raise CodegenError("UNPACK_SEQUENCE_LIST gained unmodeled exit")

    generic_definition = '''  Definition extracted_generic
      (oparg : nat) (s : State) : Outcome := generic_unpack oparg s.'''
    dispatch_definition = '''  Definition extracted_dispatch
      (oparg : nat) (s : State) : Outcome := dispatch_unpack_list oparg s.'''
    refinement_proof = '''intros oparg s Hguard. unfold extracted_generic.
    rewrite extracted_guard_matches_model in Hguard.
    rewrite extracted_specialized_matches_model.
    apply unpack_list_refinement. exact Hguard.'''
    deopt_proof = '''unfold extracted_generic.
      apply unpack_list_deopt_preservation.
      rewrite <- extracted_guard_matches_model. exact Hguard.'''
    dispatch_proof = '''intros oparg s. unfold extracted_dispatch, extracted_generic.
    apply dispatch_unpack_list_matches_generic.'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation != "unpack"
            or generic_path_ir.value_domain != "unpack-source-slice"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError("guard-directed list unpack path disagrees")
        generic_definition = f'''  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic (oparg : nat) (s : State) : Outcome :=
    if extracted_guard oparg s
    then extracted_specialized_unpack oparg s
    else generic_unpack oparg s.'''
        dispatch_definition = '''  Definition extracted_dispatch
      (oparg : nat) (s : State) : Outcome :=
    CPythonSpecialization.dispatch (extracted_semantics oparg) s.'''
        refinement_proof = '''intros oparg s Hguard.
    unfold contextual_refinement, extracted_generic.
    rewrite Hguard. reflexivity.'''
        deopt_proof = "reflexivity."
        dispatch_proof = '''intros oparg s.
    unfold extracted_dispatch.
    rewrite extracted_conditional_contextual_refinement.
    unfold extracted_generic.
    destruct (extracted_guard oparg s) eqn:Hguard.
    - rewrite extracted_specialized_matches_model.
      apply unpack_list_refinement.
      rewrite <- extracted_guard_matches_model.
      exact Hguard.
    - reflexivity.'''

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}). Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.
From CRIS.cpython_unpack_tuple.generated Require Import UnpackInstallationExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module UnpackSequenceListExtracted.
  Import CPythonUnpackTuple UnpackInstallationExtracted.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition expanded_parts : list string :=
    {_string_list([part.name for part in rule.parts])}.
  Definition required_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.

  Definition extracted_guard (oparg : nat) (s : State) : bool :=
    match stack s with
    | VExactList items lock_available :: _ =>
        lock_available && Nat.eqb (List.length items) oparg
    | _ => false
    end.

  Definition extracted_specialized_unpack
      (oparg : nat) (s : State) : Outcome :=
    if extracted_guard oparg s then
      match stack s with
      | VExactList items _ :: rest =>
          finish s rest (trusted_unpack_exact_list items)
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

{generic_definition}

  Theorem extracted_guard_matches_model :
    forall oparg s, extracted_guard oparg s = guard_unpack_list oparg s.
  Proof. reflexivity. Qed.

  Theorem extracted_specialized_matches_model :
    forall oparg s,
      extracted_specialized_unpack oparg s = specialized_unpack_list oparg s.
  Proof. reflexivity. Qed.

  Theorem extracted_refinement :
    forall oparg s,
      extracted_guard oparg s = true ->
      contextual_refinement
        (extracted_specialized_unpack oparg s) (extracted_generic oparg s).
  Proof.
    {refinement_proof}
  Qed.

  Definition extracted_semantics (oparg : nat)
      : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := State;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard oparg;
       CPythonSpecialization.fast_path_precondition :=
         list_fast_path_precondition oparg;
       CPythonSpecialization.specialized := extracted_specialized_unpack oparg;
       CPythonSpecialization.generic := extracted_generic oparg;
       CPythonSpecialization.deopt := deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations (oparg : nat) :
      CPythonSpecialization.ProofObligations (extracted_semantics oparg).
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - intros s Hguard. change (extracted_guard oparg s = true) in Hguard.
      change (list_fast_path_precondition oparg s).
      rewrite extracted_guard_matches_model in Hguard.
      apply unpack_list_guard_sufficient. exact Hguard.
    - intros s Hguard. change (extracted_guard oparg s = true) in Hguard.
      change (contextual_refinement
        (extracted_specialized_unpack oparg s) (extracted_generic oparg s)).
      apply extracted_refinement. exact Hguard.
    - intros s Hguard. change (extracted_guard oparg s = false) in Hguard.
      change (contextual_refinement
        (extracted_generic oparg (deopt s)) (extracted_generic oparg s)).
      {deopt_proof}
  Defined.

{dispatch_definition}

  Theorem extracted_conditional_contextual_refinement :
    forall oparg s,
      contextual_refinement
        (CPythonSpecialization.dispatch (extracted_semantics oparg) s)
        (extracted_generic oparg s).
  Proof.
    intros oparg. apply CPythonSpecialization.conditional_contextual_refinement.
    exact (extracted_proof_obligations oparg).
  Qed.

  Theorem extracted_framework_dispatch_matches_generic :
    forall oparg s,
      extracted_dispatch oparg s = generic_unpack oparg s.
  Proof.
    {dispatch_proof}
  Qed.
End UnpackSequenceListExtracted.

Print Assumptions UnpackSequenceListExtracted.extracted_refinement.
Print Assumptions
  UnpackSequenceListExtracted.extracted_conditional_contextual_refinement.
Print Assumptions
  UnpackSequenceListExtracted.extracted_framework_dispatch_matches_generic.
'''


def _generate_unpack_two_tuple(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    if rule.family != "UNPACK_SEQUENCE" or rule.deopt.target != "UNPACK_SEQUENCE":
        raise CodegenError("UNPACK_SEQUENCE_TWO_TUPLE changed family/deopt target")
    if rule.fast_action.kind != "uop" or rule.fast_action.helper is not None:
        raise CodegenError("UNPACK_SEQUENCE_TWO_TUPLE changed direct fast action")
    if rule.fast_action.semantic_operation is not None:
        raise CodegenError("UNPACK_SEQUENCE_TWO_TUPLE acquired an arithmetic operation")
    if sum(
        isinstance(part, UopPart) and part.name == rule.fast_action.uop
        for part in rule.parts
    ) != 1:
        raise CodegenError("UNPACK_SEQUENCE_TWO_TUPLE action is not a unique macro part")
    if rule.fast_action.trusted_contract != f"trusted:uop:{rule.fast_action.uop}":
        raise CodegenError("UNPACK_SEQUENCE_TWO_TUPLE changed direct-uop contract")
    if len(rule.guards) != 2:
        raise CodegenError("UNPACK_SEQUENCE_TWO_TUPLE changed guard count")
    if not any(guard.predicate == "PyTuple_CheckExact" for guard in rule.guards):
        raise CodegenError("UNPACK_SEQUENCE_TWO_TUPLE lost exact-tuple guard")
    if not any("PyTuple_GET_SIZE" in guard.condition and "!= 2" in guard.condition
               for guard in rule.guards):
        raise CodegenError("UNPACK_SEQUENCE_TWO_TUPLE lost fixed arity guard")
    if len(rule.fast_action.inputs) != 1 or len(rule.fast_action.outputs) != 2:
        raise CodegenError("UNPACK_SEQUENCE_TWO_TUPLE changed stack effect")
    for fragment in ("oparg == 2", "PyTuple_GET_ITEM", "PyStackRef_CLOSE"):
        if fragment not in rule.fast_action.body:
            raise CodegenError(f"UNPACK_SEQUENCE_TWO_TUPLE lost action {fragment}")
    if any(item.classification != "specialization_guard" for item in rule.exits):
        raise CodegenError("UNPACK_SEQUENCE_TWO_TUPLE gained unmodeled exit")

    generic_definition = '''  Definition extracted_generic (s : State) : Outcome :=
    generic_unpack extracted_oparg s.'''
    dispatch_definition = '''  Definition extracted_dispatch (s : State) : Outcome :=
    dispatch_unpack_two_tuple s.'''
    refinement_proof = '''intros s Hguard. unfold extracted_generic.
    rewrite extracted_oparg_is_two.
    apply unpack_two_tuple_refinement. exact Hguard.'''
    deopt_proof = '''unfold extracted_generic. rewrite extracted_oparg_is_two.
      apply unpack_two_tuple_deopt_preservation. exact Hguard.'''
    dispatch_proof = '''intros s. unfold extracted_dispatch, extracted_generic.
    apply dispatch_unpack_two_tuple_matches_generic.'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation != "unpack"
            or generic_path_ir.value_domain != "unpack-source-slice"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError("guard-directed two-tuple unpack path disagrees")
        generic_definition = f'''  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic (s : State) : Outcome :=
    if extracted_guard s
    then extracted_specialized_unpack s
    else generic_unpack extracted_oparg s.'''
        dispatch_definition = '''  Definition extracted_dispatch (s : State) : Outcome :=
    CPythonSpecialization.dispatch extracted_semantics s.'''
        refinement_proof = '''intros s Hguard.
    unfold contextual_refinement, extracted_generic.
    rewrite Hguard. reflexivity.'''
        deopt_proof = "reflexivity."
        dispatch_proof = '''intros s.
    unfold extracted_dispatch.
    rewrite extracted_conditional_contextual_refinement.
    unfold extracted_generic.
    rewrite extracted_oparg_is_two.
    destruct (extracted_guard s) eqn:Hguard.
    - apply unpack_two_tuple_refinement. exact Hguard.
    - reflexivity.'''

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}). Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.
From CRIS.cpython_unpack_tuple.generated Require Import UnpackInstallationExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module UnpackSequenceTwoTupleExtracted.
  Import CPythonUnpackTuple UnpackInstallationExtracted.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition expanded_parts : list string :=
    {_string_list([part.name for part in rule.parts])}.
  Definition required_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.

  Definition extracted_oparg : nat := two_tuple_installed_oparg.
  Definition extracted_guard : State -> bool := guard_unpack_two_tuple.
  Definition extracted_specialized_unpack : State -> Outcome :=
    specialized_unpack_two_tuple.

{generic_definition}

  Theorem extracted_oparg_is_two : extracted_oparg = 2.
  Proof. exact two_tuple_installed_oparg_is_two. Qed.

  Theorem extracted_refinement :
    forall s,
      extracted_guard s = true ->
      contextual_refinement
        (extracted_specialized_unpack s) (extracted_generic s).
  Proof.
    {refinement_proof}
  Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := State;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         two_tuple_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized_unpack;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact unpack_two_tuple_guard_sufficient.
    - exact extracted_refinement.
    - intros s Hguard.
      change (contextual_refinement
                (extracted_generic (deopt s))
                (extracted_generic s)).
      {deopt_proof}
  Defined.

{dispatch_definition}

  Theorem extracted_conditional_contextual_refinement :
    forall s,
      contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics s)
        (extracted_generic s).
  Proof.
    apply CPythonSpecialization.conditional_contextual_refinement.
    exact extracted_proof_obligations.
  Qed.

  Theorem extracted_framework_dispatch_matches_generic :
    forall s,
      extracted_dispatch s = generic_unpack 2 s.
  Proof.
    {dispatch_proof}
  Qed.
End UnpackSequenceTwoTupleExtracted.

Print Assumptions UnpackSequenceTwoTupleExtracted.extracted_oparg_is_two.
Print Assumptions UnpackSequenceTwoTupleExtracted.extracted_refinement.
Print Assumptions
  UnpackSequenceTwoTupleExtracted.extracted_conditional_contextual_refinement.
Print Assumptions
  UnpackSequenceTwoTupleExtracted.extracted_framework_dispatch_matches_generic.
'''


def _load_attr_source_metadata(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR",
    expected_operation: str,
) -> str:
    if (
        not generic_path_ir.resolved
        or generic_path_ir.extraction_kind
        != "guard-directed-source-effect-slice"
        or generic_path_ir.semantic_operation != expected_operation
        or generic_path_ir.value_domain != "load-attr-source-slice"
        or generic_path_ir.input_arity != len(rule.fast_action.inputs)
        or generic_path_ir.output_arity != len(rule.fast_action.outputs)
    ):
        raise CodegenError(
            "guard-directed LOAD_ATTR path disagrees with the extracted action"
        )
    return f'''  (** Only the generic branch reachable under the installed
      context is source-extracted; no whole-opcode generic model is assumed. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.
'''


def _render_load_attr_callable_source(
    rule: SpecializationRule,
    spec: CallableAttrBackendSpec,
    construction_module: str,
    generic_path_ir: "GenericPathIR",
    *,
    property_code_shape: bool,
) -> str:
    module = spec.generated_module
    kind = spec.kind_constructor
    metadata = _load_attr_source_metadata(
        rule,
        generic_path_ir,
        "attribute-lookup-with-observable-python-call",
    )
    if property_code_shape:
        input_type = f"{construction_module}.Input"
        state = f"{construction_module}.installed_state input"
        cache_type = "PropertyCodeShapeCache"
        cache = f"{construction_module}.installed_cache input"
        guard = "guard_property_code_shape (extracted_cache input) (extracted_state input)"
        specialized = (
            "specialized_property_code_shape "
            "(extracted_cache input) (extracted_state input)"
        )
        precondition = (
            "property_code_shape_fast_path_precondition "
            "(extracted_cache input) (extracted_state input)"
        )
        guard_proof = "intros input; apply property_code_shape_guard_sufficient."
    else:
        input_type = f"InstalledInput {kind}"
        state = "installed_state input"
        cache_type = "Cache"
        cache = "installed_cache input"
        guard = "guard_callable (extracted_cache input) (extracted_state input)"
        specialized = (
            f"specialized_callable {kind} "
            "(extracted_cache input) (extracted_state input)"
        )
        precondition = (
            "fast_path_precondition (extracted_cache input) (extracted_state input)"
        )
        guard_proof = "intros input; apply callable_guard_sufficient."
    return f'''(** Generated from the installed callable LOAD_ATTR source
    branch, not a handwritten whole generic opcode. Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.
From CRIS.cpython_load_attr_callable.generated Require Import
  {construction_module}.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadAttrCallable {construction_module}.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition required_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.
  Definition extracted_kind : call_kind := {kind}.
{metadata}
  Definition Input : Type := {input_type}.
  Definition extracted_state (input : Input) : State := {state}.
  Definition extracted_cache (input : Input) : {cache_type} := {cache}.
  Definition extracted_guard (input : Input) : bool := {guard}.
  Definition extracted_specialized (input : Input) : Outcome :=
    {specialized}.
  Definition extracted_generic (input : Input) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_load_attr (extracted_state input).
  Definition extracted_deopt (input : Input) : Input := input.

  Theorem extracted_guard_sufficient :
    forall input, extracted_guard input = true -> {precondition}.
  Proof. {guard_proof} Qed.

  Theorem extracted_{spec.operation_name}_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input) (extracted_generic input).
  Proof.
    intros input Hguard. unfold extracted_generic. rewrite Hguard. reflexivity.
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input)) (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := Input;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition := fun input => {precondition};
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_{spec.operation_name}_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics input)
        (extracted_generic input).
  Proof.
    apply CPythonSpecialization.conditional_contextual_refinement.
    exact extracted_proof_obligations.
  Qed.

  Definition extracted_input_dispatch (input : Input) : Outcome :=
    CPythonSpecialization.dispatch extracted_semantics input.
  Definition extracted_input_generic := extracted_generic.

  Theorem extracted_input_dispatch_matches_generic :
    forall input, extracted_input_dispatch input = extracted_input_generic input.
  Proof. exact extracted_conditional_contextual_refinement. Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input, extracted_input_dispatch input = extracted_input_generic input.
  Proof. exact extracted_conditional_contextual_refinement. Qed.
End {module}.

Print Assumptions {module}.extracted_{spec.operation_name}_refinement.
Print Assumptions {module}.extracted_conditional_contextual_refinement.
Print Assumptions {module}.extracted_dispatch_matches_generic.
Print Assumptions {module}.extracted_input_dispatch_matches_generic.
'''


def _render_load_attr_callable(
    rule: SpecializationRule,
    spec: CallableAttrBackendSpec,
    *,
    name_independent: bool,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    if rule.family != "LOAD_ATTR":
        raise CodegenError(f"{rule.name} has the wrong family")
    if rule.fast_action.helper is not None:
        raise CodegenError(f"{rule.name} unexpectedly acquired a helper")
    if rule.fast_action.semantic_operation is not None:
        raise CodegenError(f"{rule.name} unexpectedly acquired an arithmetic operation")
    if rule.runtime_effects:
        raise CodegenError(f"{rule.name} acquired an unmodeled runtime error effect")

    guard_uops = [guard.uop for guard in rule.guards]
    guard_conditions = [guard.condition for guard in rule.guards]
    cache_entries = [
        (part.name, cache.name, cache.size)
        for part in rule.parts
        if isinstance(part, UopPart)
        for cache in part.caches
    ]
    is_property = spec.kind_constructor == "KProperty"
    current_macro = (
        rule.fast_action.kind == "macro"
        and len(guard_uops) == 4
        and tuple(size for _, _, size in cache_entries) == (2, 2, 4)
        and any("IS_PEP523_HOOKED" in value for value in guard_conditions)
        and any("func_version != func_version" in value for value in guard_conditions)
    )
    property_code_shape_tier1 = (
        is_property
        and rule.fast_action.kind == "macro"
        and len(guard_uops) == 6
        and tuple(size for _, _, size in cache_entries) == (2, 4)
        and any("tstate -> interp -> eval_frame" in value for value in guard_conditions)
        and not any("func_version != func_version" in value for value in guard_conditions)
    )
    getattribute_monolithic_tier1 = (
        not is_property
        and rule.fast_action.kind == "uop"
        and len(guard_uops) == 4
        and len(set(guard_uops)) == 1
        and tuple(size for _, _, size in cache_entries) == (2, 2, 4)
        and any("tstate -> interp -> eval_frame" in value for value in guard_conditions)
        and any("func_version != func_version" in value for value in guard_conditions)
    )
    protocols = tuple(
        name
        for matched, name in (
            (current_macro, "function-version-macro"),
            (property_code_shape_tier1, "property-live-code-shape-tier1"),
            (getattribute_monolithic_tier1, "getattribute-monolithic-tier1"),
        )
        if matched
    )
    if len(protocols) != 1:
        raise CodegenError(f"{rule.name} callable execution protocol changed")
    protocol = protocols[0]

    expected_fragments = {
        "function-version-macro": (
            "tp_version_tag", "IS_PEP523_HOOKED",
            "func_version != func_version", "_PyThreadState_HasStackSpace",
        ),
        "property-live-code-shape-tier1": (
            "tstate -> interp -> eval_frame", "tp_version_tag", "co_flags",
            "co_kwonlyargcount", "co_argcount != 1",
            "_PyThreadState_HasStackSpace",
        ),
        "getattribute-monolithic-tier1": (
            "tstate -> interp -> eval_frame", "tp_version_tag",
            "func_version != func_version", "_PyThreadState_HasStackSpace",
        ),
    }[protocol]
    for fragment in expected_fragments:
        if not any(fragment in condition for condition in guard_conditions):
            raise CodegenError(f"{rule.name} lost execution guard {fragment}")

    if protocol == "function-version-macro":
        if rule.fast_action.uop != f"macro:{rule.name}":
            raise CodegenError(f"unexpected fast action: {rule.fast_action.uop}")
        if rule.fast_action.trusted_contract != f"trusted:macro:{rule.name}":
            raise CodegenError(f"{rule.name} changed its macro contract")
    elif protocol == "property-live-code-shape-tier1":
        if (
            rule.fast_action.uop != f"macro:{rule.name}"
            or rule.fast_action.trusted_contract != f"trusted:macro:{rule.name}"
        ):
            raise CodegenError(f"{rule.name} changed its property macro contract")
    else:
        if (
            not rule.fast_action.uop.startswith("_")
            or rule.fast_action.trusted_contract
            != f"trusted:uop:{rule.fast_action.uop}"
        ):
            raise CodegenError(f"{rule.name} changed its monolithic uop contract")
    if "_PyFrame_PushUnchecked" not in rule.fast_action.body:
        raise CodegenError(f"{rule.name} lost its inlined frame push")
    try:
        analyze_frame_stack_sync(
            rule.fast_action.body,
            scope_to_push_frame=(protocol != "getattribute-monolithic-tier1"),
        )
    except FrameStackSyncError as error:
        raise CodegenError(
            f"{rule.name} lost its stack synchronization"
        ) from error

    module = spec.generated_module
    kind = spec.kind_constructor
    operation = spec.operation_name
    construction_module = {
        "KProperty": "LoadAttrPropertyConstructionExtracted",
        "KGetAttribute": "LoadAttrGetAttributeConstructionExtracted",
    }.get(kind)
    if construction_module is None:
        raise CodegenError(f"{rule.name} has no callable construction module")
    if generic_path_ir is not None:
        return _render_load_attr_callable_source(
            rule,
            spec,
            construction_module,
            generic_path_ir,
            property_code_shape=(
                protocol == "property-live-code-shape-tier1"
            ),
        )
    if protocol == "property-live-code-shape-tier1":
        return _render_load_attr_property_code_shape_tier1(
            rule,
            spec,
            construction_module,
            guard_conditions,
            cache_entries,
        )
    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.
From CRIS.cpython_load_attr_callable.generated Require Import
  {construction_module}.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadAttrCallable {construction_module}.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list(guard_conditions)}.
  Definition cache_names : list string :=
    {_string_list([name for _, name, _ in cache_entries])}.
  Definition cache_sizes : list nat :=
    [{'; '.join(str(size) for _, _, size in cache_entries)}].
  Definition required_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.
  Definition required_construction_contract : string :=
    "descriptor-analysis+type-version+function-version-invalidation".
  Definition extracted_kind : call_kind := {kind}.
  Definition Input : Type := InstalledInput extracted_kind.

  Definition extracted_guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ =>
        Nat.eqb (owner_type_version object) (cached_type_version cache) &&
        (negb (pep523_hooked s) &&
         (Nat.eqb
            (function_version (cached_function cache))
            (cached_func_version cache) &&
          frame_stack_space s))
    | _ => false
    end.

  Definition extracted_specialized_{operation}
      (cache : Cache) (s : State) : Outcome :=
    if extracted_guard cache s then
      match stack s with
      | VOwner object :: rest =>
          trusted_callable_fast extracted_kind cache s rest object
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition extracted_dispatch (cache : Cache) (s : State) : Outcome :=
    match extracted_specialized_{operation} cache s with
    | Deoptimized s' => generic_load_attr s'
    | out => out
    end.

  Theorem extracted_guard_matches_model :
    forall cache s, extracted_guard cache s = guard_callable cache s.
  Proof. reflexivity. Qed.

  Theorem extracted_specialized_matches_model :
    forall cache s,
      extracted_specialized_{operation} cache s =
      specialized_callable extracted_kind cache s.
  Proof. reflexivity. Qed.

  Theorem extracted_guard_sufficient :
    forall cache s,
      extracted_guard cache s = true ->
      fast_path_precondition cache s.
  Proof.
    intros cache s Hguard.
    rewrite extracted_guard_matches_model in Hguard.
    apply callable_guard_sufficient. exact Hguard.
  Qed.

  Theorem extracted_{operation}_refinement :
    forall cache s,
      callable_cache_sound extracted_kind cache s ->
      extracted_guard cache s = true ->
      contextual_refinement
        (extracted_specialized_{operation} cache s)
        (generic_load_attr s).
  Proof.
    intros cache s Hsound Hguard.
    rewrite extracted_guard_matches_model in Hguard.
    rewrite extracted_specialized_matches_model.
    apply callable_refinement; assumption.
  Qed.

  Definition extracted_semantics (cache : Cache)
      : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := State;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard cache;
       CPythonSpecialization.fast_path_precondition :=
         fast_path_precondition cache;
       CPythonSpecialization.specialized :=
         extracted_specialized_{operation} cache;
       CPythonSpecialization.generic := generic_load_attr;
       CPythonSpecialization.deopt := deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations
      (construction : CallableConstruction extracted_kind)
      (Hinvalidation : source_invalidation_contract
        extracted_kind construction)
      : CPythonSpecialization.ProofObligations
          (extracted_semantics (install_callable_cache construction)).
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - intros s Hguard.
      apply extracted_guard_sufficient. exact Hguard.
    - intros s Hguard.
      apply extracted_{operation}_refinement.
      + apply source_installed_cache_sound. exact Hinvalidation.
      + exact Hguard.
    - intros s Hguard.
      change (contextual_refinement
        (generic_load_attr (deopt s)) (generic_load_attr s)).
      apply (callable_deopt_preservation
        (install_callable_cache construction) s).
      rewrite <- extracted_guard_matches_model.
      exact Hguard.
  Defined.

  Lemma extracted_construction_conditional_contextual_refinement :
    forall (construction : CallableConstruction extracted_kind),
      source_invalidation_contract extracted_kind construction ->
      forall s,
        contextual_refinement
          (CPythonSpecialization.dispatch
            (extracted_semantics (install_callable_cache construction)) s)
          (generic_load_attr s).
  Proof.
    intros construction Hinvalidation.
    apply CPythonSpecialization.conditional_contextual_refinement.
    apply extracted_proof_obligations. exact Hinvalidation.
  Qed.

  Theorem extracted_conditional_contextual_refinement :
    forall input : Input,
      contextual_refinement
        (CPythonSpecialization.dispatch
          (extracted_semantics (installed_cache input))
          (installed_state input))
        (generic_load_attr (installed_state input)).
  Proof.
    intros input.
    unfold installed_cache.
    exact (CPythonSpecialization.conditional_contextual_refinement
      (extracted_semantics
        (install_callable_cache (installed_construction input)))
      (extracted_proof_obligations
        (installed_construction input)
        (installed_invalidation_contract input))
      (installed_state input)).
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall (construction : CallableConstruction extracted_kind),
      source_invalidation_contract extracted_kind construction ->
      forall s,
        extracted_dispatch (install_callable_cache construction) s =
        generic_load_attr s.
  Proof.
    intros construction Hinvalidation s.
    change (dispatch extracted_kind (install_callable_cache construction) s =
      generic_load_attr s).
    apply dispatch_matches_generic.
    apply source_installed_cache_sound. exact Hinvalidation.
  Qed.

  Definition extracted_input_dispatch (input : Input) : Outcome :=
    extracted_dispatch (installed_cache input) (installed_state input).

  Definition extracted_input_generic (input : Input) : Outcome :=
    generic_load_attr (installed_state input).

  Theorem extracted_input_dispatch_matches_generic :
    forall input, extracted_input_dispatch input = extracted_input_generic input.
  Proof.
    intros input.
    unfold extracted_input_dispatch, extracted_input_generic.
    change (dispatch extracted_kind (installed_cache input)
      (installed_state input) = generic_load_attr (installed_state input)).
    apply dispatch_matches_generic.
    apply input_installed_cache_sound.
  Qed.
End {module}.

Print Assumptions {module}.extracted_{operation}_refinement.
Print Assumptions {module}.extracted_conditional_contextual_refinement.
Print Assumptions {module}.extracted_dispatch_matches_generic.
Print Assumptions {module}.extracted_input_dispatch_matches_generic.
'''


def _render_load_attr_property_code_shape_tier1(
    rule: SpecializationRule,
    spec: CallableAttrBackendSpec,
    construction_module: str,
    guard_conditions: list[str],
    cache_entries: list[tuple[str, str, int]],
) -> str:
    module = spec.generated_module
    return f'''(** Generated from CPython's callable LOAD_ATTR tier-1 protocol.
    The property route has no physical function-version cache entry; its live
    code flags, keyword-only arity, positional arity, and stack-space checks
    are represented separately by [property_code_flags_valid],
    [property_kwonly_zero], [property_frame_shape], and [frame_stack_space].
    {rule.source.cpython_version} ({rule.source.commit}). Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.
From CRIS.cpython_load_attr_callable.generated Require Import
  {construction_module}.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadAttrCallable {construction_module}.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition source_execution_protocol : string :=
    "property-live-code-shape-tier1".
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list(guard_conditions)}.
  Definition cache_names : list string :=
    {_string_list([name for _, name, _ in cache_entries])}.
  Definition cache_sizes : list nat :=
    [{'; '.join(str(size) for _, _, size in cache_entries)}].
  Definition required_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.
  Definition required_construction_contract : string :=
    "descriptor-analysis+type-version+live-property-code-shape".

  Definition Input : Type := {construction_module}.Input.
  Definition extracted_state (input : Input) : State :=
    {construction_module}.installed_state input.
  Definition extracted_cache (input : Input) : PropertyCodeShapeCache :=
    {construction_module}.installed_cache input.
  Definition extracted_guard (input : Input) : bool :=
    guard_property_code_shape (extracted_cache input) (extracted_state input).
  Definition extracted_specialized (input : Input) : Outcome :=
    specialized_property_code_shape
      (extracted_cache input) (extracted_state input).
  Definition extracted_generic (input : Input) : Outcome :=
    generic_load_attr (extracted_state input).
  Definition extracted_deopt (input : Input) : Input := input.

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      property_code_shape_fast_path_precondition
        (extracted_cache input) (extracted_state input).
  Proof. intros input; apply property_code_shape_guard_sufficient. Qed.

  Theorem extracted_property_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input) (extracted_generic input).
  Proof.
    intros input Hguard. apply property_code_shape_refinement.
    - apply {construction_module}.input_installed_cache_sound.
    - exact Hguard.
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input)) (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := Input;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition := fun input =>
         property_code_shape_fast_path_precondition
           (extracted_cache input) (extracted_state input);
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_property_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics input)
        (extracted_generic input).
  Proof.
    apply CPythonSpecialization.conditional_contextual_refinement.
    exact extracted_proof_obligations.
  Qed.

  Definition extracted_input_dispatch (input : Input) : Outcome :=
    CPythonSpecialization.dispatch extracted_semantics input.
  Definition extracted_input_generic (input : Input) : Outcome :=
    extracted_generic input.

  Theorem extracted_input_dispatch_matches_generic :
    forall input, extracted_input_dispatch input = extracted_input_generic input.
  Proof.
    apply extracted_conditional_contextual_refinement.
  Qed.
End {module}.

Print Assumptions {module}.extracted_guard_sufficient.
Print Assumptions {module}.extracted_property_refinement.
Print Assumptions {module}.extracted_conditional_contextual_refinement.
Print Assumptions {module}.extracted_input_dispatch_matches_generic.
'''


def _callable_attr_spec_from_structure(
    rule: SpecializationRule,
) -> CallableAttrBackendSpec:
    body = rule.fast_action.body
    property_shape = (
        ", 1 , frame )" in body
        and (
            "pushed_frame -> localsplus [ 0 ] = owner" in body
            or "new_frame -> localsplus [ 0 ] = owner" in body
        )
        and "localsplus [ 1 ]" not in body
    )
    getattribute_shape = (
        ", 2 , frame )" in body
        and "GETITEM ( FRAME_CO_NAMES , oparg >> 1 )" in body
        and (
            "pushed_frame -> localsplus [ 0 ] = owner" in body
            or "new_frame -> localsplus [ 0 ] = owner" in body
        )
        and "localsplus [ 1 ]" in body
    )
    matches = tuple(
        spec
        for condition, spec in (
            (property_shape, CALLABLE_ATTR_BACKENDS["LOAD_ATTR_PROPERTY"]),
            (
                getattribute_shape,
                CALLABLE_ATTR_BACKENDS["LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN"],
            ),
        )
        if condition
    )
    if len(matches) != 1:
        raise CodegenError(
            "callable LOAD_ATTR frame structure does not select one Rocq variant"
        )
    return matches[0]


def _generate_load_attr_callable(rule: SpecializationRule) -> str:
    try:
        spec = CALLABLE_ATTR_BACKENDS[rule.name]
    except KeyError as error:
        raise CodegenError(f"unsupported callable LOAD_ATTR: {rule.name}") from error
    return _render_load_attr_callable(rule, spec, name_independent=False)


def _generate_load_attr_callable_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    return _render_load_attr_callable(
        rule,
        _callable_attr_spec_from_structure(rule),
        name_independent=True,
        generic_path_ir=generic_path_ir,
    )


def _generate_compare(rule: SpecializationRule) -> str:
    try:
        spec = COMPARE_BACKENDS[rule.name]
    except KeyError as error:
        raise CodegenError(f"unsupported compare opcode: {rule.name}") from error
    if rule.family != "COMPARE_OP" or rule.deopt.target != "COMPARE_OP":
        raise CodegenError(f"{rule.name} changed compare family/deopt target")
    if rule.fast_action.kind != "uop" or rule.fast_action.uop != spec.action_uop:
        raise CodegenError(f"{rule.name} changed direct compare action")
    if rule.fast_action.helper is not None:
        raise CodegenError(f"{rule.name} unexpectedly gained a helper")
    if tuple(
        (guard.uop, guard.predicate, guard.stack_offsets, guard.exit_kind)
        for guard in rule.guards
    ) != (
        (spec.tos_guard, spec.predicate, (0,), "EXIT_IF"),
        (spec.nos_guard, spec.predicate, (1,), "EXIT_IF"),
    ):
        raise CodegenError(f"{rule.name} changed exact-type guards")
    expected_parts = (
        spec.tos_guard,
        spec.nos_guard,
        "unused/1",
        spec.action_uop,
        spec.pop_uop,
        spec.pop_uop,
    )
    if tuple(part.name for part in rule.parts) != expected_parts:
        raise CodegenError(f"{rule.name} changed expanded compare macro")
    for fragment in spec.body_fragments:
        if fragment not in rule.fast_action.body:
            raise CodegenError(f"{rule.name} lost compare action {fragment}")
    if rule.runtime_effects:
        raise CodegenError(f"{rule.name} gained an unmodeled runtime effect")

    if spec.kind_constructor == "CInt":
        installed_input_type = "State"
        installed_state = "fun s => s"
        certify = "CompareOpInstallationExtracted.certify_int_installation"
        state_preserved = (
            "CompareOpInstallationExtracted.certified_int_state_preserved"
        )
    elif spec.kind_constructor == "CFloat":
        installed_input_type = "State"
        installed_state = "fun s => s"
        certify = "CompareOpInstallationExtracted.certify_float_installation"
        state_preserved = (
            "CompareOpInstallationExtracted.certified_float_state_preserved"
        )
    else:
        installed_input_type = (
            "CompareOpInstallationExtracted.InstalledStringInput"
        )
        installed_state = (
            "CompareOpInstallationExtracted.installed_string_state"
        )
        certify = "CompareOpInstallationExtracted.certify_string_installation"
        state_preserved = (
            "CompareOpInstallationExtracted.certified_string_state_preserved"
        )

    return _render_compare(
        rule,
        spec,
        installed_input_type,
        installed_state,
        certify,
        state_preserved,
    )


def _render_compare(
    rule: SpecializationRule,
    spec: CompareBackendSpec,
    installed_input_type: str,
    installed_state: str,
    certify: str,
    state_preserved: str,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    generic_definition = '''  Definition extracted_generic
      (input : CertifiedInput extracted_kind) : Outcome :=
    generic_compare (input_state extracted_kind input).'''
    refinement_proof = "apply compare_refinement."
    deopt_proof = "apply compare_deopt_preservation."
    installed_statement = '''      extracted_installed_dispatch input =
        generic_compare (extracted_installed_state input).'''
    installed_proof = f'''intros input.
    unfold extracted_installed_dispatch, extracted_installed_state.
    rewrite extracted_dispatch_matches_generic.
    rewrite {state_preserved}.
    reflexivity.'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation != "compare"
            or generic_path_ir.value_domain != "comparison-source-slice"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed comparison path disagrees with the source action"
            )
        generic_definition = f'''  (** The exact-type [tp_richcompare] leaf,
      same-type generic dispatch, and installed action are SourceEffect-bound. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic
      (input : CertifiedInput extracted_kind) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_compare (input_state extracted_kind input).'''
        refinement_proof = '''intros input Hguard.
    unfold contextual_refinement, extracted_generic.
    rewrite Hguard. reflexivity.'''
        deopt_proof = "reflexivity."
        installed_proof = f'''intros input.
    unfold extracted_installed_dispatch, extracted_installed_state.
    rewrite extracted_dispatch_matches_generic.
    unfold extracted_generic.
    destruct (extracted_guard ({certify} input)) eqn:Hguard.
    - pose proof
        (compare_refinement extracted_kind ({certify} input) Hguard) as Hrefinement.
      unfold contextual_refinement in Hrefinement.
      unfold extracted_specialized.
      rewrite Hrefinement.
      rewrite {state_preserved}. reflexivity.
    - rewrite {state_preserved}. reflexivity.'''
    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_compare_op Require Import CompareOp.
From CRIS.cpython_compare_op.generated Require Import
  CompareOpInstallationExtracted.

Import ListNotations.
Open Scope string_scope.

Module {spec.generated_module}.
  Import CPythonCompareOp.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_predicates : list string :=
    {_string_list([guard.predicate or '' for guard in rule.guards])}.
  Definition fast_uop : string := {_rocq_string(rule.fast_action.uop)}.
  Definition required_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.
  Definition extracted_kind : compare_kind := {spec.kind_constructor}.

  Definition extracted_guard (input : CertifiedInput extracted_kind) : bool :=
    guard_compare extracted_kind input.

  Definition extracted_specialized
      (input : CertifiedInput extracted_kind) : Outcome :=
    specialized_compare extracted_kind input.

{generic_definition}

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := CertifiedInput extracted_kind;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         fast_path_precondition extracted_kind;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := @deopt extracted_kind;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_dispatch
      (input : CertifiedInput extracted_kind) : Outcome :=
    CPythonSpecialization.dispatch extracted_semantics input.

  Definition installed_input_type : Type := {installed_input_type}.
  Definition extracted_installed_state
      (input : installed_input_type) : State := ({installed_state}) input.
  Definition extracted_installed_dispatch
      (input : installed_input_type) : Outcome :=
    extracted_dispatch ({certify} input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      fast_path_precondition extracted_kind input.
  Proof. apply compare_guard_sufficient. Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input)
        (extracted_generic input).
  Proof. {refinement_proof} Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (deopt input))
        (extracted_generic input).
  Proof. {deopt_proof} Qed.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    intros input.
    exact (CPythonSpecialization.conditional_contextual_refinement
      extracted_semantics extracted_proof_obligations input).
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      extracted_dispatch input = extracted_generic input.
  Proof. exact extracted_conditional_contextual_refinement. Qed.

  Theorem extracted_installed_dispatch_matches_generic :
    forall input,
{installed_statement}
  Proof.
    {installed_proof}
  Qed.
End {spec.generated_module}.

Print Assumptions {spec.generated_module}.extracted_refinement.
Print Assumptions
  {spec.generated_module}.extracted_conditional_contextual_refinement.
Print Assumptions {spec.generated_module}.extracted_dispatch_matches_generic.
Print Assumptions
  {spec.generated_module}.extracted_installed_dispatch_matches_generic.
'''


def _generate_exact_comparison_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    """Generate an exact COMPARE_OP proof without opcode-name dispatch."""

    if rule.family != "COMPARE_OP" or rule.deopt.target != "COMPARE_OP":
        raise CodegenError("exact comparison changed family/deopt target")
    if len(rule.guards) != 2:
        raise CodegenError("exact comparison must have two guards")
    predicates = {guard.predicate for guard in rule.guards}
    candidates = tuple(
        spec
        for spec in COMPARE_BACKENDS.values()
        if predicates == {spec.predicate}
    )
    if len(candidates) != 1:
        raise CodegenError("comparison guards do not select one exact variant")
    spec = candidates[0]
    if (
        rule.fast_action.kind != "uop"
        or rule.fast_action.helper is not None
        or rule.fast_action.semantic_operation is not None
    ):
        raise CodegenError("exact comparison action changed")
    for index, guard in enumerate(rule.guards):
        if (
            guard.stack_offsets != (index,)
            or guard.stack_offset_expressions != (str(index),)
            or guard.exit_kind != "EXIT_IF"
        ):
            raise CodegenError(f"exact comparison guard {index} changed")
    if sum(
        isinstance(part, UopPart) and part.name == rule.fast_action.uop
        for part in rule.parts
    ) != 1:
        raise CodegenError("comparison fast action is not a unique macro part")
    for fragment in spec.body_fragments:
        if fragment not in rule.fast_action.body:
            raise CodegenError(f"exact comparison lost action feature {fragment}")
    if rule.fast_action.trusted_contract != f"trusted:uop:{rule.fast_action.uop}":
        raise CodegenError("exact comparison direct-uop contract changed")
    if rule.runtime_effects:
        raise CodegenError("exact comparison gained an unmodeled runtime effect")

    if spec.kind_constructor == "CInt":
        installed_input_type = "State"
        installed_state = "fun s => s"
        certify = "CompareOpInstallationExtracted.certify_int_installation"
        state_preserved = (
            "CompareOpInstallationExtracted.certified_int_state_preserved"
        )
    elif spec.kind_constructor == "CFloat":
        installed_input_type = "State"
        installed_state = "fun s => s"
        certify = "CompareOpInstallationExtracted.certify_float_installation"
        state_preserved = (
            "CompareOpInstallationExtracted.certified_float_state_preserved"
        )
    else:
        installed_input_type = (
            "CompareOpInstallationExtracted.InstalledStringInput"
        )
        installed_state = "CompareOpInstallationExtracted.installed_string_state"
        certify = "CompareOpInstallationExtracted.certify_string_installation"
        state_preserved = (
            "CompareOpInstallationExtracted.certified_string_state_preserved"
        )
    return _render_compare(
        rule,
        spec,
        installed_input_type,
        installed_state,
        certify,
        state_preserved,
        generic_path_ir,
    )


def _comparison_spec_from_action_structure(
    rule: SpecializationRule,
) -> CompareBackendSpec:
    matches = tuple(
        spec
        for spec in COMPARE_BACKENDS.values()
        if all(fragment in rule.fast_action.body for fragment in spec.body_fragments)
    )
    if len(matches) != 1:
        raise CodegenError(
            "comparison action structure does not select one exact-value variant"
        )
    return matches[0]


def _generate_consuming_exact_comparison_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    """Generate an action-consuming COMPARE_OP proof without name dispatch."""

    if rule.family != "COMPARE_OP" or rule.deopt.target != "COMPARE_OP":
        raise CodegenError("consuming comparison changed family/deopt target")
    if (
        rule.fast_action.kind != "uop"
        or rule.fast_action.helper is not None
        or rule.fast_action.semantic_operation is not None
        or len(rule.fast_action.inputs) != 2
        or len(rule.fast_action.outputs) != 1
    ):
        raise CodegenError("consuming comparison action protocol changed")
    spec = _comparison_spec_from_action_structure(rule)
    if rule.fast_action.trusted_contract != f"trusted:uop:{rule.fast_action.uop}":
        raise CodegenError("consuming comparison direct-uop contract changed")

    parts = rule.parts
    if not (
        len(parts) == 4
        and isinstance(parts[0], UopPart)
        and isinstance(parts[1], UopPart)
        and isinstance(parts[2], SkipPart)
        and parts[2].size == 1
        and isinstance(parts[3], UopPart)
        and parts[3].name == rule.fast_action.uop
    ):
        raise CodegenError("consuming comparison macro/stack protocol changed")

    exact_predicate = {
        "CInt": "PyLong_CheckExact",
        "CFloat": "PyFloat_CheckExact",
        "CString": "PyUnicode_CheckExact",
    }[spec.kind_constructor]
    expected_guards = [
        (parts[0].name, exact_predicate, (0,), ("0",), "EXIT_IF"),
        (parts[1].name, exact_predicate, (1,), ("1",), "EXIT_IF"),
    ]
    if spec.kind_constructor == "CInt":
        expected_guards.extend(
            (
                (
                    rule.fast_action.uop,
                    "_PyLong_IsCompact",
                    (1, 0),
                    ("1", "0"),
                    "DEOPT_IF",
                ),
                (
                    rule.fast_action.uop,
                    "_PyLong_IsCompact",
                    (1, 0),
                    ("1", "0"),
                    "DEOPT_IF",
                ),
            )
        )
    actual_guards = [
        (
            guard.uop,
            guard.predicate,
            guard.stack_offsets,
            guard.stack_offset_expressions,
            guard.exit_kind,
        )
        for guard in rule.guards
    ]
    if actual_guards != expected_guards:
        raise CodegenError("consuming comparison guard placement changed")
    if rule.runtime_effects:
        raise CodegenError("consuming comparison gained an unmodeled runtime effect")

    if spec.kind_constructor == "CInt":
        installed_input_type = "State"
        installed_state = "fun s => s"
        certify = "CompareOpInstallationExtracted.certify_int_installation"
        state_preserved = (
            "CompareOpInstallationExtracted.certified_int_state_preserved"
        )
    elif spec.kind_constructor == "CFloat":
        installed_input_type = "State"
        installed_state = "fun s => s"
        certify = "CompareOpInstallationExtracted.certify_float_installation"
        state_preserved = (
            "CompareOpInstallationExtracted.certified_float_state_preserved"
        )
    else:
        installed_input_type = (
            "CompareOpInstallationExtracted.InstalledStringInput"
        )
        installed_state = "CompareOpInstallationExtracted.installed_string_state"
        certify = "CompareOpInstallationExtracted.certify_string_installation"
        state_preserved = (
            "CompareOpInstallationExtracted.certified_string_state_preserved"
        )
    return _render_compare(
        rule,
        spec,
        installed_input_type,
        installed_state,
        certify,
        state_preserved,
        generic_path_ir,
    )


def _generate_to_bool(rule: SpecializationRule) -> str:
    # The legacy registry may still route here by opcode, but validation and
    # rendering use the same name-erased component composition as production.
    return _generate_exact_truthiness_template(rule)


def _render_to_bool(
    rule: SpecializationRule,
    *,
    generated_module: str,
    kind_constructor: str,
    stack_protocol_constructor: str,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    generic_definition = '''  Definition extracted_generic (s : State) : Outcome :=
    generic_to_bool s.'''
    refinement_proof = '''intros s Hguard.
    unfold extracted_specialized.
    rewrite specialized_to_bool_with_stack_agrees.
    apply to_bool_refinement. exact Hguard.'''
    deopt_proof = "apply to_bool_deopt_preservation."
    conditional_proof = '''apply CPythonSpecialization.conditional_contextual_refinement.
    exact extracted_proof_obligations.'''
    dispatch_proof = (
        "intros s. unfold extracted_generic. "
        "apply dispatch_with_stack_matches_generic."
    )
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation != "truth-test"
            or generic_path_ir.value_domain != "truthiness-source-slice"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed truth path disagrees with the source action"
            )
        generic_definition = f'''  (** PyObject_IsTrue's selected singleton or
      exact-type slot leaf and the installed action are SourceEffect-bound. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic (s : State) : Outcome :=
    if extracted_guard s
    then extracted_specialized s
    else generic_to_bool s.'''
        refinement_proof = (
            "intros s Hguard. unfold extracted_generic. "
            "rewrite Hguard. reflexivity."
        )
        deopt_proof = "reflexivity."
        conditional_proof = '''intros s.
    unfold CPythonSpecialization.dispatch. cbn.
    unfold extracted_generic, extracted_guard, deopt.
    destruct (guard_to_bool extracted_kind s); reflexivity.'''
        dispatch_proof = '''intros s.
    apply dispatch_with_stack_matches_generic.'''
    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_to_bool Require Import ToBool.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module {generated_module}.
  Import CPythonToBool.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_predicates : list string :=
    {_string_list([guard.predicate or '' for guard in rule.guards])}.
  Definition fast_uop : string := {_rocq_string(rule.fast_action.uop)}.
  Definition required_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.
  Definition extracted_kind : truth_kind := {kind_constructor}.
  Definition extracted_stack_protocol : truth_stack_protocol :=
    {stack_protocol_constructor}.

  Theorem extracted_stack_protocol_sound :
    forall item result rest,
      run_truth_stack_protocol extracted_stack_protocol item result rest =
      VBool result :: rest.
  Proof. apply truth_stack_protocol_replaces_one. Qed.

  Definition extracted_guard (s : State) : bool :=
    guard_to_bool extracted_kind s.

  Definition extracted_specialized (s : State) : Outcome :=
    specialized_to_bool_with_stack extracted_stack_protocol extracted_kind s.

  Definition extracted_dispatch (s : State) : Outcome :=
    dispatch_with_stack extracted_stack_protocol extracted_kind s.

{generic_definition}

  Theorem extracted_guard_sufficient :
    forall s,
      extracted_guard s = true ->
      fast_path_precondition extracted_kind s.
  Proof. apply to_bool_guard_sufficient. Qed.

  Theorem extracted_refinement :
    forall s,
      extracted_guard s = true ->
      contextual_refinement
        (extracted_specialized s)
        (extracted_generic s).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall s,
      extracted_guard s = false ->
      contextual_refinement
        (extracted_generic (deopt s))
        (extracted_generic s).
  Proof. {deopt_proof} Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := CPythonToBool.State;
       CPythonSpecialization.Outcome := CPythonToBool.Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         fast_path_precondition extracted_kind;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Theorem extracted_conditional_contextual_refinement :
    forall s,
      contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics s)
        (extracted_generic s).
  Proof.
    {conditional_proof}
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall s, extracted_dispatch s = generic_to_bool s.
  Proof. {dispatch_proof} Qed.
End {generated_module}.

Print Assumptions {generated_module}.extracted_stack_protocol_sound.
Print Assumptions {generated_module}.extracted_refinement.
Print Assumptions
  {generated_module}.extracted_conditional_contextual_refinement.
Print Assumptions {generated_module}.extracted_dispatch_matches_generic.
'''


def _generate_exact_truthiness_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    """Generate the shared exact-value TO_BOOL proof without name dispatch."""

    # Lazy imports avoid coupling the source parser to the template registry.
    from .templates.families.truthiness import analyze_truthiness_composition
    from .templates.normalize import normalize_rule

    result = analyze_truthiness_composition(
        normalize_rule(rule), require_installation=False
    )
    if not result.ready:
        raise CodegenError(
            "exact-value truthiness components are incompatible: "
            + "; ".join(result.diagnostics)
        )
    composition = result.composition
    assert composition is not None
    try:
        generated_module = TRUTHINESS_MODULE_BY_ROCQ_KIND[
            composition.rocq_kind
        ]
        stack_constructor = TRUTHINESS_STACK_PROTOCOL_CONSTRUCTOR[
            composition.stack.protocol
        ]
    except KeyError as error:
        raise CodegenError(
            "truthiness component has no reviewed Rocq atomic binding"
        ) from error
    return _render_to_bool(
        rule,
        generated_module=generated_module,
        kind_constructor=composition.rocq_kind,
        stack_protocol_constructor=stack_constructor,
        generic_path_ir=generic_path_ir,
    )


def _generate_to_bool_always_true(
    rule: SpecializationRule,
    *,
    structural: bool = False,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    if rule.family != "TO_BOOL" or rule.deopt.target != "TO_BOOL":
        raise CodegenError("TO_BOOL_ALWAYS_TRUE changed family/deopt target")
    expected_parts = (
        "unused/1",
        "_RECORD_TOS_TYPE",
        "_GUARD_TYPE_VERSION",
        "_REPLACE_WITH_TRUE",
        "_POP_TOP",
    )
    fast_part: UopPart
    protocol_variant: str
    if not structural and tuple(part.name for part in rule.parts) != expected_parts:
        raise CodegenError("TO_BOOL_ALWAYS_TRUE changed expanded macro")
    if not structural:
        candidate = rule.parts[3]
        if not isinstance(candidate, UopPart):
            raise CodegenError("TO_BOOL_ALWAYS_TRUE replacement uop changed")
        fast_part = candidate
        protocol_variant = "validated-heap-type-always-true"
    if structural:
        def peek_one(part: object) -> bool:
            return (
                isinstance(part, UopPart)
                and len(part.stack.inputs) == 1
                and len(part.stack.outputs) == 1
                and part.stack.inputs[0].peek
                and part.stack.outputs[0].peek
            )

        if len(rule.parts) == 5:
            skip, record, guard_part, replace_true, cleanup = rule.parts
            if (
                not isinstance(skip, SkipPart)
                or skip.size != 1
                or not isinstance(record, UopPart)
                or tuple(record.annotations) != ("tier2",)
                or not peek_one(record)
                or not peek_one(guard_part)
                or not isinstance(guard_part, UopPart)
                or [cache.size for cache in guard_part.caches] != [2]
                or not isinstance(replace_true, UopPart)
                or len(replace_true.stack.inputs) != 1
                or len(replace_true.stack.outputs) != 2
                or not isinstance(cleanup, UopPart)
                or len(cleanup.stack.inputs) != 1
                or cleanup.stack.outputs
            ):
                raise CodegenError("always-true cache/stack protocol changed")
            fast_part = replace_true
            protocol_variant = "validated-heap-type-always-true"
        elif len(rule.parts) == 3:
            skip, guard_part, replace_true = rule.parts
            if (
                not isinstance(skip, SkipPart)
                or skip.size != 1
                or not peek_one(guard_part)
                or not isinstance(guard_part, UopPart)
                or [cache.size for cache in guard_part.caches] != [2]
                or not isinstance(replace_true, UopPart)
                or len(replace_true.stack.inputs) != 1
                or len(replace_true.stack.outputs) != 1
                or replace_true.stack.inputs[0].peek
                or replace_true.stack.outputs[0].peek
            ):
                raise CodegenError("always-true compact cache/stack protocol changed")
            fast_part = replace_true
            protocol_variant = (
                "validated-heap-type-always-true-compact-consuming"
            )
        else:
            raise CodegenError("always-true expanded macro shape changed")
    if len(rule.guards) != 1:
        raise CodegenError("TO_BOOL_ALWAYS_TRUE changed guard count")
    guard = rule.guards[0]
    if (
        (not structural and guard.uop != "_GUARD_TYPE_VERSION")
        or guard.stack_offsets != (0,)
        or guard.exit_kind != "EXIT_IF"
        or guard.predicate is not None
        or guard.condition
        != "FT_ATOMIC_LOAD_UINT_RELAXED ( tp -> tp_version_tag ) != type_version"
    ):
        raise CodegenError("TO_BOOL_ALWAYS_TRUE changed version guard")
    guard_parts = [part for part in rule.parts if part.name == guard.uop]
    if (
        len(guard_parts) != 1
        or [cache.size for cache in guard_parts[0].caches] != [2]
        or (
            not structural
            and [cache.name for cache in guard_parts[0].caches]
            != ["type_version"]
        )
    ):
        raise CodegenError("TO_BOOL_ALWAYS_TRUE changed cached version operand")
    if rule.fast_action.kind != "macro":
        raise CodegenError("TO_BOOL_ALWAYS_TRUE is no longer a macro action")
    expected_action_arity = {
        "validated-heap-type-always-true": (1, 0),
        "validated-heap-type-always-true-compact-consuming": (1, 1),
    }[protocol_variant]
    if (
        len(rule.fast_action.inputs),
        len(rule.fast_action.outputs),
    ) != expected_action_arity:
        raise CodegenError("TO_BOOL_ALWAYS_TRUE action protocol changed")
    if (
        protocol_variant
        == "validated-heap-type-always-true-compact-consuming"
        and "PyStackRef_CLOSE" not in rule.fast_action.body
    ):
        raise CodegenError("TO_BOOL_ALWAYS_TRUE consuming close changed")
    if "res = PyStackRef_True" not in rule.fast_action.body:
        raise CodegenError("TO_BOOL_ALWAYS_TRUE no longer returns true")
    if rule.fast_action.trusted_contract != f"trusted:{rule.fast_action.uop}":
        raise CodegenError("TO_BOOL_ALWAYS_TRUE macro contract changed")
    if rule.runtime_effects:
        raise CodegenError("TO_BOOL_ALWAYS_TRUE gained an unmodeled runtime effect")

    generic_definition = '''  Definition extracted_generic (input : InstalledInput) : Outcome :=
    generic_to_bool (extracted_state input).'''
    refinement_proof = '''intros input Hguard.
    apply always_true_refinement.
    - apply extracted_cache_sound.
    - exact Hguard.'''
    dispatch_definition = '''  Definition extracted_dispatch (input : InstalledInput) : Outcome :=
    dispatch_always_true (extracted_cache input) (extracted_state input).'''
    conditional_proof = '''intros input.
    apply dispatch_always_true_matches_generic.
    apply extracted_cache_sound.'''
    final_statement = '''    forall input,
      extracted_dispatch input = generic_to_bool (installed_input_state input).'''
    final_proof = '''intros input.
    pose proof (extracted_conditional_contextual_refinement input) as Hrefine.
    unfold contextual_refinement in Hrefine.
    unfold extracted_generic, extracted_state, extracted_certified_input in Hrefine.
    rewrite certified_state_preserved in Hrefine.
    exact Hrefine.'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation
            != "truthiness-with-user-code-effects"
            or generic_path_ir.value_domain
            != "to-bool-always-true-construction"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed always-true path disagrees with the source action"
            )
        generic_definition = f'''  (** The installer-validated no-slot branch
      of PyObject_IsTrue and the version-guarded action are SourceEffect-bound. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic (input : InstalledInput) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_to_bool (extracted_state input).'''
        refinement_proof = '''intros input Hguard.
    unfold contextual_refinement, extracted_generic.
    rewrite Hguard. reflexivity.'''
        dispatch_definition = '''  Definition extracted_dispatch (input : InstalledInput) : Outcome :=
    CPythonSpecialization.dispatch extracted_semantics input.'''
        conditional_proof = '''intros input.
    exact (CPythonSpecialization.conditional_contextual_refinement
      extracted_semantics extracted_proof_obligations input).'''
        final_statement = '''    forall input,
      extracted_dispatch input =
      generic_to_bool (installed_input_state input).'''
        final_proof = '''intros input.
    assert (Hstate :
      extracted_state input = installed_input_state input).
    {
      unfold extracted_state, extracted_certified_input.
      apply certified_state_preserved.
    }
    rewrite <- Hstate.
    rewrite extracted_conditional_contextual_refinement.
    unfold extracted_generic.
    destruct (extracted_guard input) eqn:Hguard.
    - unfold extracted_specialized.
      apply always_true_refinement.
      + apply extracted_cache_sound.
      + exact Hguard.
    - reflexivity.'''

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_to_bool Require Import ToBool.
From CRIS.cpython_to_bool.generated Require Import
  ToBoolAlwaysTrueConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module ToBoolAlwaysTrueExtracted.
  Import CPythonToBool ToBoolAlwaysTrueConstructionExtracted.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list([part.name for part in rule.parts])}.
  Definition guard_uop : string := {_rocq_string(guard.uop)}.
  Definition guard_condition : string := {_rocq_string(guard.condition)}.
  Definition guard_cache_name : string := "type_version".
  Definition guard_cache_size : nat := 2.
  Definition fast_uop : string := {_rocq_string(fast_part.name)}.
  Definition required_contract : string :=
    "type-version truthiness invalidation contract".

  Definition extracted_certified_input
      (input : InstalledInput) : AlwaysTrueCertifiedInput :=
    certify_input input.

  Definition extracted_state (input : InstalledInput) : State :=
    always_true_input_state (extracted_certified_input input).

  Definition extracted_cache (input : InstalledInput) : AlwaysTrueCache :=
    always_true_input_cache (extracted_certified_input input).

  Definition extracted_guard (input : InstalledInput) : bool :=
    guard_always_true (extracted_cache input) (extracted_state input).

  Definition extracted_fast_path_precondition
      (input : InstalledInput) : Prop :=
    always_true_fast_path_precondition
      (extracted_cache input) (extracted_state input).

  Definition extracted_specialized (input : InstalledInput) : Outcome :=
    specialized_always_true (extracted_cache input) (extracted_state input).

{generic_definition}

  Definition extracted_deopt (input : InstalledInput) : InstalledInput := input.

  Theorem extracted_cache_sound :
    forall input,
      always_true_cache_sound (extracted_cache input) (extracted_state input).
  Proof.
    intros input.
    unfold extracted_cache, extracted_state, extracted_certified_input.
    apply always_true_input_cache_sound.
  Qed.

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard.
    unfold extracted_guard, extracted_fast_path_precondition in *.
    apply always_true_guard_sufficient. exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input)
        (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := InstalledInput;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

{dispatch_definition}

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    {conditional_proof}
  Qed.

  Theorem extracted_dispatch_matches_generic :
{final_statement}
  Proof.
    {final_proof}
  Qed.
End ToBoolAlwaysTrueExtracted.

Print Assumptions ToBoolAlwaysTrueExtracted.extracted_refinement.
Print Assumptions
  ToBoolAlwaysTrueExtracted.extracted_conditional_contextual_refinement.
Print Assumptions ToBoolAlwaysTrueExtracted.extracted_dispatch_matches_generic.
'''


def _render_load_attr_instance_value_source(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR",
    excluded_exits: list,
) -> str:
    metadata = _load_attr_source_metadata(
        rule,
        generic_path_ir,
        "attribute-lookup-with-descriptor-user-code",
    )
    return f'''(** Generated from a guard-directed CPython LOAD_ATTR source
    branch; the whole generic opcode is not modeled. Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr Require Import
  LoadAttrInstanceValue LoadAttrCacheInvariant.
From CRIS.cpython_load_attr.generated Require Import
  LoadAttrInstanceValueConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrInstanceValueExtracted.
  Import CPythonLoadAttr CPythonLoadAttrCache
    LoadAttrInstanceValueConstructionExtracted.

  Definition Input : Type := InlineInstalledInput.
  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition excluded_exit_classes : list string :=
    {_string_list([item.classification for item in excluded_exits])}.
  Definition fast_uop : string := {_rocq_string(rule.fast_action.uop)}.
  Definition required_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.
{metadata}
  Definition extracted_state (input : Input) : State :=
    inline_installed_state input.
  Definition extracted_cache (input : Input) : Cache :=
    inline_installed_cache input.

  Definition extracted_guard (input : Input) : bool :=
    match stack (extracted_state input) with
    | VOwner object :: _ =>
        Nat.eqb (owner_type_version object)
          (expected_type_version (extracted_cache input)) &&
        owner_inline_values_valid object &&
        slot_present
          (owner_slot object (cached_offset (extracted_cache input)))
    | _ => false
    end.

  Definition extracted_specialized (input : Input) : Outcome :=
    if extracted_guard input then
      match stack (extracted_state input) with
      | VOwner object :: rest =>
          match trusted_load_instance_value (extracted_cache input) object with
          | Some result => finish (extracted_state input) rest result
          | None => raise_without_pop (extracted_state input) EInternalInvariant
          end
      | _ => raise_without_pop (extracted_state input) EInternalInvariant
      end
    else Deoptimized (deopt (extracted_state input)).

  Definition extracted_generic (input : Input) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_load_attr (extracted_state input).
  Definition extracted_deopt (input : Input) : Input := input.

  Lemma extracted_guard_matches_model :
    forall input,
      extracted_guard input =
      guard_load_attr (extracted_cache input) (extracted_state input).
  Proof. reflexivity. Qed.

  Lemma extracted_specialized_matches_model :
    forall input,
      extracted_specialized input =
      specialized_load_attr (extracted_cache input) (extracted_state input).
  Proof. reflexivity. Qed.

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      fast_path_precondition (extracted_cache input) (extracted_state input).
  Proof.
    intros input Hguard. rewrite extracted_guard_matches_model in Hguard.
    apply load_attr_guard_sufficient. exact Hguard.
  Qed.

  Theorem extracted_load_attr_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input) (extracted_generic input).
  Proof.
    intros input Hguard. unfold extracted_generic. rewrite Hguard. reflexivity.
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input)) (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := Input;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition := fun input =>
         fast_path_precondition (extracted_cache input) (extracted_state input);
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_load_attr_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics input)
        (extracted_generic input).
  Proof.
    apply CPythonSpecialization.conditional_contextual_refinement.
    exact extracted_proof_obligations.
  Qed.

  Definition extracted_dispatch (input : Input) : Outcome :=
    CPythonSpecialization.dispatch extracted_semantics input.
  Definition extracted_input_dispatch := extracted_dispatch.
  Definition extracted_input_generic := extracted_generic.

  Theorem extracted_state_dispatch_refinement :
    forall input,
      contextual_refinement (extracted_dispatch input) (extracted_generic input).
  Proof. exact extracted_conditional_contextual_refinement. Qed.

  Theorem extracted_source_installed_conditional_refinement :
    forall input,
      contextual_refinement (extracted_dispatch input) (extracted_generic input).
  Proof. exact extracted_conditional_contextual_refinement. Qed.

  Theorem extracted_input_dispatch_matches_generic :
    forall input, extracted_input_dispatch input = extracted_input_generic input.
  Proof. exact extracted_conditional_contextual_refinement. Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input, extracted_dispatch input = extracted_generic input.
  Proof. exact extracted_conditional_contextual_refinement. Qed.
End LoadAttrInstanceValueExtracted.

Print Assumptions
  LoadAttrInstanceValueExtracted.extracted_load_attr_refinement.
Print Assumptions
  LoadAttrInstanceValueExtracted.extracted_conditional_contextual_refinement.
Print Assumptions
  LoadAttrInstanceValueExtracted.extracted_state_dispatch_refinement.
Print Assumptions
  LoadAttrInstanceValueExtracted.extracted_source_installed_conditional_refinement.
Print Assumptions
  LoadAttrInstanceValueExtracted.extracted_input_dispatch_matches_generic.
Print Assumptions
  LoadAttrInstanceValueExtracted.extracted_dispatch_matches_generic.
'''


def _render_load_attr_instance_value(
    rule: SpecializationRule,
    *,
    name_independent: bool,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    if rule.family != "LOAD_ATTR":
        raise CodegenError("LOAD_ATTR_INSTANCE_VALUE has the wrong family")
    if not name_independent and rule.fast_action.uop != "_LOAD_ATTR_INSTANCE_VALUE":
        raise CodegenError(f"unexpected fast uop: {rule.fast_action.uop}")
    expected_guard_uops = {
        "_GUARD_TYPE_VERSION",
        "_CHECK_MANAGED_OBJECT_HAS_VALUES",
        "_LOAD_ATTR_INSTANCE_VALUE",
    }
    if (
        not name_independent
        and {guard.uop for guard in rule.guards} != expected_guard_uops
    ):
        raise CodegenError("LOAD_ATTR_INSTANCE_VALUE guard shape changed")
    if not any("tp_version_tag" in guard.condition for guard in rule.guards):
        raise CodegenError("LOAD_ATTR_INSTANCE_VALUE lost its type-version guard")
    if not any("attr_o == NULL" in guard.condition for guard in rule.guards):
        raise CodegenError("LOAD_ATTR_INSTANCE_VALUE lost its slot guard")
    if rule.fast_action.helper is not None:
        raise CodegenError("LOAD_ATTR_INSTANCE_VALUE must use a direct uop contract")
    if rule.fast_action.trusted_contract != f"trusted:uop:{rule.fast_action.uop}":
        raise CodegenError("LOAD_ATTR_INSTANCE_VALUE direct-uop contract changed")

    excluded_exits = [
        exit_condition
        for exit_condition in rule.exits
        if exit_condition.classification != "specialization_guard"
    ]

    if generic_path_ir is not None:
        return _render_load_attr_instance_value_source(
            rule, generic_path_ir, excluded_exits
        )

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr Require Import
  LoadAttrInstanceValue LoadAttrCacheInvariant.
From CRIS.cpython_load_attr.generated Require Import
  LoadAttrInstanceValueConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrInstanceValueExtracted.
  Import CPythonLoadAttr CPythonLoadAttrCache
    LoadAttrInstanceValueConstructionExtracted.

  Definition Input : Type := InlineInstalledInput.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition excluded_exit_classes : list string :=
    {_string_list([item.classification for item in excluded_exits])}.
  Definition fast_uop : string := {_rocq_string(rule.fast_action.uop)}.
  Definition fast_helper : option string := None.
  Definition required_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.
  Definition required_hybrid_invariant : string :=
    "source-classified-installer+mutation-transition+runtime-guard".

  Definition extracted_guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ =>
        Nat.eqb (owner_type_version object) (expected_type_version cache) &&
        owner_inline_values_valid object &&
        slot_present (owner_slot object (cached_offset cache))
    | _ => false
    end.

  Definition extracted_specialized_load_attr
      (cache : Cache) (s : State) : Outcome :=
    if extracted_guard cache s then
      match stack s with
      | VOwner object :: rest =>
          match trusted_load_instance_value cache object with
          | Some result => finish s rest result
          | None => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition extracted_dispatch (cache : Cache) (s : State) : Outcome :=
    match extracted_specialized_load_attr cache s with
    | Deoptimized s' => generic_load_attr s'
    | out => out
    end.

  Theorem extracted_guard_matches_hand_model :
    forall cache s,
      extracted_guard cache s = guard_load_attr cache s.
  Proof. reflexivity. Qed.

  Theorem extracted_specialized_matches_hand_model :
    forall cache s,
      extracted_specialized_load_attr cache s =
      specialized_load_attr cache s.
  Proof. reflexivity. Qed.

  Theorem extracted_load_attr_refinement :
    forall cache s,
      cache_sound cache s ->
      extracted_guard cache s = true ->
      contextual_refinement
        (extracted_specialized_load_attr cache s)
        (generic_load_attr s).
  Proof.
    intros cache s Hsound Hguard.
    rewrite extracted_guard_matches_hand_model in Hguard.
    rewrite extracted_specialized_matches_hand_model.
    apply load_attr_refinement; assumption.
  Qed.

  Definition extracted_semantics (cache : Cache)
      : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := CPythonLoadAttr.State;
       CPythonSpecialization.Outcome := CPythonLoadAttr.Outcome;
       CPythonSpecialization.guard := extracted_guard cache;
       CPythonSpecialization.fast_path_precondition :=
         CPythonLoadAttr.fast_path_precondition cache;
       CPythonSpecialization.specialized :=
         extracted_specialized_load_attr cache;
       CPythonSpecialization.generic := generic_load_attr;
       CPythonSpecialization.deopt := CPythonLoadAttr.deopt;
       CPythonSpecialization.contextual_refinement :=
         CPythonLoadAttr.contextual_refinement |}}.

  Theorem extracted_state_dispatch_refinement :
    forall cache s,
      cache_sound cache s ->
      contextual_refinement
        (CPythonSpecialization.dispatch (extracted_semantics cache) s)
        (generic_load_attr s).
  Proof.
    intros cache s Hsound.
    pose proof (CPythonLoadAttr.dispatch_matches_generic cache s Hsound)
      as Hdispatch.
    unfold CPythonLoadAttr.contextual_refinement.
    unfold CPythonSpecialization.dispatch; simpl.
    rewrite extracted_guard_matches_hand_model.
    destruct (CPythonLoadAttr.guard_load_attr cache s) eqn:Hguard.
    - rewrite extracted_specialized_matches_hand_model.
      unfold CPythonLoadAttr.dispatch in Hdispatch.
      unfold CPythonLoadAttr.specialized_load_attr in Hdispatch.
      rewrite Hguard in Hdispatch.
      unfold CPythonLoadAttr.specialized_load_attr.
      rewrite Hguard.
      destruct (CPythonLoadAttr.stack s) as [|v rest];
        first exact Hdispatch.
      destruct v as [object|result|]; try exact Hdispatch.
      destruct (CPythonLoadAttr.trusted_load_instance_value cache object);
        exact Hdispatch.
    - unfold CPythonLoadAttr.deopt.
      reflexivity.
  Qed.

  Definition extracted_proof_obligations
      (cache : Cache) (Hsound : forall s, cache_sound cache s) :
      CPythonSpecialization.ProofObligations (extracted_semantics cache).
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - intros s Hguard.
      change (extracted_guard cache s = true) in Hguard.
      change (fast_path_precondition cache s).
      rewrite extracted_guard_matches_hand_model in Hguard.
      apply load_attr_guard_sufficient. exact Hguard.
    - intros s Hguard.
      change (extracted_guard cache s = true) in Hguard.
      change (contextual_refinement
        (extracted_specialized_load_attr cache s) (generic_load_attr s)).
      apply extracted_load_attr_refinement.
      + apply Hsound.
      + exact Hguard.
    - intros s Hguard.
      change (extracted_guard cache s = false) in Hguard.
      change (contextual_refinement
        (generic_load_attr (deopt s)) (generic_load_attr s)).
      apply (load_attr_deopt_preservation cache s).
      rewrite <- extracted_guard_matches_hand_model.
      exact Hguard.
  Defined.

  Lemma extracted_installed_cache_conditional_refinement :
    forall construction,
      type_version_layout_contract construction ->
      forall s,
        contextual_refinement
          (CPythonSpecialization.dispatch
            (extracted_semantics (install_inline_cache construction)) s)
          (generic_load_attr s).
  Proof.
    intros construction Hcontract.
    apply CPythonSpecialization.conditional_contextual_refinement.
    apply extracted_proof_obligations.
    apply installed_cache_sound.
    exact Hcontract.
  Qed.

  Lemma extracted_source_installed_conditional_refinement :
    forall input,
      contextual_refinement
        (CPythonSpecialization.dispatch
          (extracted_semantics (inline_installed_cache input))
          (inline_installed_state input))
        (generic_load_attr (inline_installed_state input)).
  Proof.
    intros input.
    apply extracted_state_dispatch_refinement.
    apply inline_installed_cache_sound.
  Qed.

  Definition extracted_input_dispatch (input : Input) : Outcome :=
    CPythonSpecialization.dispatch
      (extracted_semantics (inline_installed_cache input))
      (inline_installed_state input).

  Definition extracted_input_generic (input : Input) : Outcome :=
    generic_load_attr (inline_installed_state input).

  Theorem extracted_input_dispatch_matches_generic :
    forall input, extracted_input_dispatch input = extracted_input_generic input.
  Proof.
    intros input.
    change (contextual_refinement
      (CPythonSpecialization.dispatch
        (extracted_semantics (inline_installed_cache input))
        (inline_installed_state input))
      (generic_load_attr (inline_installed_state input))).
    exact (extracted_source_installed_conditional_refinement input).
  Qed.

  Theorem extracted_installed_cache_dispatch_matches_generic :
    forall construction,
      type_version_layout_contract construction ->
      forall s,
        CPythonSpecialization.dispatch
          (extracted_semantics (install_inline_cache construction)) s =
        generic_load_attr s.
  Proof.
    intros construction Hcontract s.
    change (CPythonLoadAttr.contextual_refinement
      (CPythonSpecialization.dispatch
        (extracted_semantics (install_inline_cache construction)) s)
      (generic_load_attr s)).
    apply extracted_installed_cache_conditional_refinement.
    exact Hcontract.
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall cache s,
      cache_sound cache s ->
      extracted_dispatch cache s = generic_load_attr s.
  Proof.
    intros cache s Hsound.
    change (dispatch cache s = generic_load_attr s).
    apply dispatch_matches_generic. exact Hsound.
  Qed.
End LoadAttrInstanceValueExtracted.

Print Assumptions
  LoadAttrInstanceValueExtracted.extracted_load_attr_refinement.
Print Assumptions
  LoadAttrInstanceValueExtracted.extracted_state_dispatch_refinement.
Print Assumptions
  LoadAttrInstanceValueExtracted.extracted_installed_cache_conditional_refinement.
Print Assumptions
  LoadAttrInstanceValueExtracted.extracted_source_installed_conditional_refinement.
Print Assumptions
  LoadAttrInstanceValueExtracted.extracted_input_dispatch_matches_generic.
Print Assumptions
  LoadAttrInstanceValueExtracted.extracted_dispatch_matches_generic.
'''


def _generate_load_attr_instance_value(rule: SpecializationRule) -> str:
    return _render_load_attr_instance_value(rule, name_independent=False)


def _direct_load_attr_part_shape(rule: SpecializationRule) -> tuple[tuple, ...]:
    """Erase uop spellings while retaining the expanded macro topology."""

    return tuple(
        ("skip", part.size)
        if isinstance(part, SkipPart)
        else (
            "action" if part.name == rule.fast_action.uop else "uop",
            len(part.stack.inputs),
            len(part.stack.outputs),
            tuple((cache.name, cache.size) for cache in part.caches),
        )
        for part in rule.parts
    )


def _render_load_attr_slot(
    rule: SpecializationRule,
    *,
    name_independent: bool,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    if rule.family != "LOAD_ATTR" or rule.deopt.target != "LOAD_ATTR":
        raise CodegenError("LOAD_ATTR_SLOT changed family/deopt target")
    if (
        (not name_independent and rule.fast_action.uop != "_LOAD_ATTR_SLOT")
        or rule.fast_action.helper is not None
    ):
        raise CodegenError("LOAD_ATTR_SLOT changed fast action")
    expected_parts = {
        (
            "unused/1",
            "_RECORD_TOS_TYPE",
            "_GUARD_TYPE_VERSION",
            "_LOAD_ATTR_SLOT",
            "_POP_TOP",
            "unused/5",
            "_PUSH_NULL_CONDITIONAL",
        ),
        (
            "unused/1",
            "_GUARD_TYPE_VERSION",
            "_LOAD_ATTR_SLOT",
            "unused/5",
            "_PUSH_NULL_CONDITIONAL",
        ),
    }
    if name_independent:
        expected_shapes = {
            (
                ("skip", 1),
                ("uop", 1, 1, ()),
                ("uop", 1, 1, (("type_version", 2),)),
                ("action", 1, 2, (("index", 1),)),
                ("uop", 1, 0, ()),
                ("skip", 5),
                ("uop", 0, 1, ()),
            ),
            (
                ("skip", 1),
                ("uop", 1, 1, (("type_version", 2),)),
                ("action", 1, 1, (("index", 1),)),
                ("skip", 5),
                ("uop", 0, 1, ()),
            ),
        }
        if _direct_load_attr_part_shape(rule) not in expected_shapes:
            raise CodegenError("LOAD_ATTR_SLOT changed expanded macro")
    elif tuple(part.name for part in rule.parts) not in expected_parts:
        raise CodegenError("LOAD_ATTR_SLOT changed expanded macro")
    if rule.fast_action.trusted_contract != f"trusted:uop:{rule.fast_action.uop}":
        raise CodegenError("LOAD_ATTR_SLOT direct-uop contract changed")
    guards = tuple(guard.condition for guard in rule.guards)
    for fragment in ("tp_version_tag", "attr_o == NULL"):
        if not any(fragment in guard for guard in guards):
            raise CodegenError(f"LOAD_ATTR_SLOT lost guard {fragment}")
    excluded = tuple(
        item
        for item in rule.exits
        if item.classification != "specialization_guard"
    )
    if len(excluded) != 1 or excluded[0].classification != "free_threaded_retry":
        raise CodegenError("LOAD_ATTR_SLOT free-threaded exclusion changed")
    if "! increfed" not in excluded[0].condition:
        raise CodegenError("LOAD_ATTR_SLOT lost free-threaded retry condition")
    if rule.runtime_effects:
        raise CodegenError("LOAD_ATTR_SLOT gained an unmodeled runtime effect")

    generic_definition = '''  Definition extracted_generic (input : InstalledInput) : Outcome :=
    generic_load_attr (extracted_state input).'''
    refinement_proof = '''intros input Hguard.
    apply guarded_refinement.
    - apply installed_cache_sound.
    - exact Hguard.'''
    dispatch_definition = '''  Definition extracted_dispatch (input : InstalledInput) : Outcome :=
    dispatch (extracted_cache input) (extracted_state input).'''
    dispatch_proof = '''intros input.
    apply dispatch_matches_generic.
    apply installed_cache_sound.'''
    if generic_path_ir is not None:
        metadata = _load_attr_source_metadata(
            rule,
            generic_path_ir,
            "attribute-lookup-with-descriptor-user-code",
        )
        generic_definition = f'''{metadata}
  Definition extracted_generic (input : InstalledInput) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_load_attr (extracted_state input).'''
        refinement_proof = (
            "intros input Hguard. unfold extracted_generic. "
            "rewrite Hguard. reflexivity."
        )
        dispatch_definition = '''  Definition extracted_dispatch (input : InstalledInput) : Outcome :=
    CPythonSpecialization.dispatch extracted_semantics input.'''
        dispatch_proof = "exact extracted_conditional_contextual_refinement."

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr Require Import LoadAttrSlot.
From CRIS.cpython_load_attr.generated Require Import
  LoadAttrSlotConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrSlotExtracted.
  Import CPythonLoadAttrSlot
    LoadAttrSlotConstructionExtracted.

  Definition Input : Type := InstalledInput.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list(list(guards))}.
  Definition fast_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.
  Definition initial_profile_exclusion : string :=
    "Py_GIL_DISABLED incref/retry semantics".

  Definition extracted_state (input : InstalledInput) : State :=
    installed_state input.
  Definition extracted_cache (input : InstalledInput) : Cache :=
    installed_cache input.
  Definition extracted_guard (input : InstalledInput) : bool :=
    guard (extracted_cache input) (extracted_state input).
  Definition extracted_specialized (input : InstalledInput) : Outcome :=
    specialized (extracted_cache input) (extracted_state input).
{generic_definition}
  Definition extracted_deopt (input : InstalledInput) : InstalledInput := input.

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      fast_path_precondition (extracted_cache input) (extracted_state input).
  Proof. intros input; apply guard_sufficient. Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement (extracted_specialized input) (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input)) (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := InstalledInput;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition := fun input =>
         fast_path_precondition (extracted_cache input) (extracted_state input);
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics input)
        (extracted_generic input).
  Proof.
    intros input.
    exact (CPythonSpecialization.conditional_contextual_refinement
      extracted_semantics extracted_proof_obligations input).
  Qed.

{dispatch_definition}

  Theorem extracted_dispatch_matches_generic :
    forall input, extracted_dispatch input = extracted_generic input.
  Proof.
    {dispatch_proof}
  Qed.
End LoadAttrSlotExtracted.

Print Assumptions LoadAttrSlotExtracted.extracted_guard_sufficient.
Print Assumptions LoadAttrSlotExtracted.extracted_refinement.
Print Assumptions LoadAttrSlotExtracted.extracted_deopt_preservation.
Print Assumptions
  LoadAttrSlotExtracted.extracted_conditional_contextual_refinement.
Print Assumptions LoadAttrSlotExtracted.extracted_dispatch_matches_generic.
'''


def _generate_load_attr_slot(rule: SpecializationRule) -> str:
    return _render_load_attr_slot(rule, name_independent=False)


def _render_store_attr_slot(
    rule: SpecializationRule,
    *,
    name_independent: bool,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    if rule.family != "STORE_ATTR" or rule.deopt.target != "STORE_ATTR":
        raise CodegenError("STORE_ATTR_SLOT changed family/deopt target")
    if (
        rule.fast_action.kind != "uop"
        or (not name_independent and rule.fast_action.uop != "_STORE_ATTR_SLOT")
        or rule.fast_action.helper is not None
        or rule.fast_action.trusted_contract
        != f"trusted:uop:{rule.fast_action.uop}"
    ):
        raise CodegenError("STORE_ATTR_SLOT changed fast action")
    expected_parts = (
        "unused/1",
        "_RECORD_TOS_TYPE",
        "_GUARD_TYPE_VERSION",
        "_STORE_ATTR_SLOT",
        "_POP_TOP",
    )
    if (
        not name_independent
        and tuple(part.name for part in rule.parts) != expected_parts
    ):
        raise CodegenError("STORE_ATTR_SLOT changed expanded macro")
    if name_independent:
        skips = tuple(part for part in rule.parts if isinstance(part, SkipPart))
        actions = tuple(
            part
            for part in rule.parts
            if isinstance(part, UopPart) and part.name == rule.fast_action.uop
        )
        if (
            len(skips) != 1
            or skips[0].size != 1
            or len(actions) != 1
            or rule.parts.index(skips[0]) >= rule.parts.index(actions[0])
            or not any(guard.uop != rule.fast_action.uop for guard in rule.guards)
        ):
            raise CodegenError("STORE_ATTR_SLOT structural macro binding changed")
    guards = tuple(guard.condition for guard in rule.guards)
    if len(guards) != 2:
        raise CodegenError("STORE_ATTR_SLOT guard count changed")
    for fragment in ("tp_version_tag", "! LOCK_OBJECT ( owner_o )"):
        if not any(fragment in guard for guard in guards):
            raise CodegenError(f"STORE_ATTR_SLOT lost guard {fragment}")
    if rule.fast_action.inputs != ("value", "owner") or len(
        rule.fast_action.outputs
    ) not in {0, 1}:
        raise CodegenError("STORE_ATTR_SLOT stack action changed")
    for fragment in (
        "char * addr = ( char * ) owner_o + index",
        "FT_ATOMIC_STORE_PTR_RELEASE",
    ):
        if fragment not in rule.fast_action.body:
            raise CodegenError(f"STORE_ATTR_SLOT lost action {fragment}")
    ownership_fragment = (
        "o = owner" if rule.fast_action.outputs else "PyStackRef_CLOSE ( owner )"
    )
    if ownership_fragment not in rule.fast_action.body:
        raise CodegenError("STORE_ATTR_SLOT ownership transition changed")
    if rule.runtime_effects:
        raise CodegenError("STORE_ATTR_SLOT gained an unmodeled runtime effect")

    generic_definition = '''  Definition extracted_generic (input : InstalledInput) : Outcome :=
    generic_store_attr (extracted_state input).'''
    refinement_proof = '''intros input Hguard.
    apply guarded_refinement.
    - apply installed_cache_sound.
    - exact Hguard.'''
    dispatch_definition = '''  Definition extracted_dispatch (input : InstalledInput) : Outcome :=
    dispatch (extracted_cache input) (extracted_state input).'''
    dispatch_proof = '''intros input.
    apply dispatch_matches_generic.
    apply installed_cache_sound.'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation
            != "attribute-store-with-descriptor-and-mutation-effects"
            or generic_path_ir.value_domain
            != "cache-version-store-mutation-routing"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed STORE_ATTR slot path disagrees with the source action"
            )
        generic_definition = f'''  (** Generic assignment, slot-cache context,
      and the selected write action are bound by this SourceEffectIR path. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic (input : InstalledInput) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_store_attr (extracted_state input).

  Theorem extracted_generic_matches_generic :
    forall input,
      extracted_generic input = generic_store_attr (extracted_state input).
  Proof.
    intros input.
    unfold extracted_generic.
    destruct (extracted_guard input) eqn:Hguard.
    - apply guarded_refinement.
      + apply installed_cache_sound.
      + exact Hguard.
    - reflexivity.
  Qed.'''
        refinement_proof = (
            "intros input Hguard. unfold extracted_generic. "
            "rewrite Hguard. reflexivity."
        )
        # The conditional dispatch itself comes from RuleIR.  This avoids
        # reintroducing the handwritten whole-opcode STORE_ATTR model merely
        # to normalize the model's match-on-Deoptimized presentation.
        dispatch_definition = '''  Definition extracted_dispatch
      (input : InstalledInput) : Outcome :=
    CPythonSpecialization.dispatch extracted_semantics input.'''
        dispatch_proof = '''intros input.
    transitivity (extracted_generic input).
    - exact (extracted_conditional_contextual_refinement input).
    - apply extracted_generic_matches_generic.'''

    return f'''(** The specialization installation path was checked against
    Python/specialize.c:_Py_Specialize_StoreAttr/OBJECT_SLOT. *)
(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}). Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_store_attr Require Import StoreAttr.
From CRIS.cpython_store_attr.generated Require Import
  StoreAttrConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module StoreAttrSlotExtracted.
  Import CPythonStoreAttr StoreAttrConstructionExtracted.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list([part.name for part in rule.parts])}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list(list(guards))}.
  Definition fast_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.
  Definition initial_profile_exclusion : string :=
    "reference counting and free-threaded locking effects".

  Definition extracted_state (input : InstalledInput) : State :=
    installed_state input.
  Definition extracted_cache (input : InstalledInput) : Cache :=
    installed_cache input.
  Definition extracted_guard (input : InstalledInput) : bool :=
    guard (extracted_cache input) (extracted_state input).
  Definition extracted_specialized (input : InstalledInput) : Outcome :=
    specialized (extracted_cache input) (extracted_state input).
{generic_definition}
  Definition extracted_deopt (input : InstalledInput) : InstalledInput := input.

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      fast_path_precondition (extracted_cache input) (extracted_state input).
  Proof. intros input; apply guard_sufficient. Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input) (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input)) (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := InstalledInput;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition := fun input =>
         fast_path_precondition (extracted_cache input) (extracted_state input);
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics input)
        (extracted_generic input).
  Proof.
    apply CPythonSpecialization.conditional_contextual_refinement.
    exact extracted_proof_obligations.
  Qed.

{dispatch_definition}

  Theorem extracted_dispatch_matches_generic :
    forall input,
      extracted_dispatch input = generic_store_attr (extracted_state input).
  Proof.
    {dispatch_proof}
  Qed.
End StoreAttrSlotExtracted.

Print Assumptions StoreAttrSlotExtracted.extracted_guard_sufficient.
Print Assumptions StoreAttrSlotExtracted.extracted_refinement.
Print Assumptions StoreAttrSlotExtracted.extracted_deopt_preservation.
Print Assumptions
  StoreAttrSlotExtracted.extracted_conditional_contextual_refinement.
Print Assumptions StoreAttrSlotExtracted.extracted_dispatch_matches_generic.
'''


def _generate_store_attr_slot(rule: SpecializationRule) -> str:
    return _render_store_attr_slot(rule, name_independent=False)


def _generate_store_attr_managed(
    rule: SpecializationRule,
    *,
    generic_path_ir: "GenericPathIR | None" = None,
    target: str,
    generated_module: str,
    input_type: str,
    installed_state: str,
    installed_cache: str,
    installed_cache_sound: str,
    guard_name: str,
    precondition_name: str,
    specialized_name: str,
    guard_sufficient_name: str,
    refinement_name: str,
    deopt_preservation_name: str,
    expected_parts: tuple[str, ...],
    expected_guard_uops: tuple[str, ...],
    guard_fragments: tuple[str, ...],
    expected_stack_offsets: tuple[tuple[int, ...], ...],
    action_fragments: tuple[str, ...],
    modeled_effect: str,
    name_independent: bool,
) -> str:
    if (
        (not name_independent and rule.name != target)
        or rule.family != "STORE_ATTR"
    ):
        raise CodegenError(f"{target} changed opcode/family")
    if rule.deopt.target != "STORE_ATTR":
        raise CodegenError(f"{target} changed deopt target")
    if (
        rule.fast_action.kind != "uop"
        or (not name_independent and rule.fast_action.uop != f"_{target}")
        or rule.fast_action.helper is not None
        or rule.fast_action.trusted_contract
        != f"trusted:uop:{rule.fast_action.uop}"
    ):
        raise CodegenError(f"{target} changed fast action")
    if (
        not name_independent
        and tuple(part.name for part in rule.parts) != expected_parts
    ):
        raise CodegenError(f"{target} changed expanded macro")
    if name_independent:
        skips = tuple(part for part in rule.parts if isinstance(part, SkipPart))
        actions = tuple(
            part
            for part in rule.parts
            if isinstance(part, UopPart) and part.name == rule.fast_action.uop
        )
        cleanup = tuple(
            part
            for part in rule.parts
            if _is_structural_cleanup_uop(part)
            and part.name != rule.fast_action.uop
        )
        if (
            len(skips) != 1
            or skips[0].size != 1
            or len(actions) != 1
            or rule.parts.index(skips[0]) >= rule.parts.index(actions[0])
            or len(cleanup) != (1 if rule.fast_action.outputs else 0)
        ):
            raise CodegenError(f"{target} structural macro binding changed")
    guards = tuple(guard.condition for guard in rule.guards)
    if (
        not name_independent
        and tuple(guard.uop for guard in rule.guards) != expected_guard_uops
    ):
        raise CodegenError(f"{target} changed guard uops")
    for fragment in guard_fragments:
        if not any(fragment in guard for guard in guards):
            raise CodegenError(f"{target} lost guard {fragment}")
    stack_offsets = tuple(guard.stack_offsets for guard in rule.guards)
    allowed_stack_offsets = set(expected_stack_offsets)
    if any(offsets not in allowed_stack_offsets for offsets in stack_offsets):
        raise CodegenError(
            f"{target} guard stack dataflow changed: {stack_offsets}"
        )
    if rule.fast_action.inputs != ("value", "owner"):
        raise CodegenError(f"{target} changed fast inputs")
    if len(rule.fast_action.outputs) not in {0, 1}:
        raise CodegenError(f"{target} changed fast outputs")
    for fragment in action_fragments:
        if fragment not in rule.fast_action.body:
            raise CodegenError(f"{target} lost action {fragment}")
    ownership_fragment = (
        "o = owner" if rule.fast_action.outputs else "PyStackRef_CLOSE ( owner )"
    )
    if ownership_fragment not in rule.fast_action.body:
        raise CodegenError(f"{target} ownership transition changed")
    if rule.runtime_effects:
        raise CodegenError(f"{target} gained an unmodeled runtime effect")

    dispatch_name = {
        "specialized_instance_value": "dispatch_instance_value",
        "specialized_with_hint": "dispatch_with_hint",
    }[specialized_name]
    dispatch_theorem = f"{dispatch_name}_matches_generic"

    generic_definition = f'''  Definition extracted_generic (input : {input_type}) : Outcome :=
    generic_store_attr (extracted_state input).'''
    refinement_proof = f'''intros input Hguard.
    apply {refinement_name}.
    - apply {installed_cache_sound}.
    - exact Hguard.'''
    deopt_proof = f"intros input; apply {deopt_preservation_name}."
    dispatch_proof = f'''intros input.
    apply {dispatch_theorem}.
    apply {installed_cache_sound}.'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation
            != "attribute-store-with-descriptor-and-mutation-effects"
            or generic_path_ir.value_domain
            != "cache-version-store-mutation-routing"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed STORE_ATTR path disagrees with the source action"
            )
        generic_definition = f'''  (** Generic assignment, cache transport,
      invalidation context, and the selected mutation are SourceEffect-bound. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic (input : {input_type}) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_store_attr (extracted_state input).

  Theorem extracted_generic_matches_generic :
    forall input,
      extracted_generic input = generic_store_attr (extracted_state input).
  Proof.
    intros input.
    unfold extracted_generic.
    destruct (extracted_guard input) eqn:Hguard.
    - apply {refinement_name}.
      + apply {installed_cache_sound}.
      + exact Hguard.
    - reflexivity.
  Qed.'''
        refinement_proof = (
            "intros input Hguard. unfold extracted_generic. "
            "rewrite Hguard. reflexivity."
        )
        deopt_proof = "reflexivity."
        dispatch_proof = f'''intros input.
    transitivity (extracted_generic input).
    - unfold extracted_dispatch, {dispatch_name}, extracted_generic,
        extracted_guard, extracted_specialized.
      destruct ({guard_name} (extracted_cache input) (extracted_state input));
        reflexivity.
    - apply extracted_generic_matches_generic.'''

    return f'''(** The specialization installation path and its ABSENT descriptor
    provenance were checked through Python/specialize.c. *)
(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}). Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_store_attr Require Import StoreAttr.
From CRIS.cpython_store_attr.generated Require Import
  StoreAttrConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module {generated_module}.
  Import CPythonStoreAttr StoreAttrConstructionExtracted.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list([part.name for part in rule.parts])}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list(list(guards))}.
  Definition guard_stack_offsets : list (list nat) :=
    {_nat_lists(stack_offsets)}.
  Definition fast_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.
  Definition modeled_observable_effect : string :=
    {_rocq_string(modeled_effect)}.
  Definition initial_profile_exclusion : string :=
    "reference counting and free-threaded locking effects".

  Definition extracted_state (input : {input_type}) : State :=
    {installed_state} input.
  Definition extracted_cache (input : {input_type}) : Cache :=
    {installed_cache} input.
  Definition extracted_guard (input : {input_type}) : bool :=
    {guard_name} (extracted_cache input) (extracted_state input).
  Definition extracted_specialized (input : {input_type}) : Outcome :=
    {specialized_name} (extracted_cache input) (extracted_state input).
{generic_definition}
  Definition extracted_deopt (input : {input_type}) : {input_type} := input.

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      {precondition_name} (extracted_cache input) (extracted_state input).
  Proof. intros input; apply {guard_sufficient_name}. Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input) (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input)) (extracted_generic input).
  Proof. {deopt_proof} Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := {input_type};
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition := fun input =>
         {precondition_name} (extracted_cache input) (extracted_state input);
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics input)
        (extracted_generic input).
  Proof.
    apply CPythonSpecialization.conditional_contextual_refinement.
    exact extracted_proof_obligations.
  Qed.

  Definition extracted_dispatch (input : {input_type}) : Outcome :=
    {dispatch_name} (extracted_cache input) (extracted_state input).

  Theorem extracted_dispatch_matches_generic :
    forall input,
      extracted_dispatch input = generic_store_attr (extracted_state input).
  Proof.
    {dispatch_proof}
  Qed.
End {generated_module}.

Print Assumptions {generated_module}.extracted_guard_sufficient.
Print Assumptions {generated_module}.extracted_refinement.
Print Assumptions {generated_module}.extracted_deopt_preservation.
Print Assumptions
  {generated_module}.extracted_conditional_contextual_refinement.
Print Assumptions {generated_module}.extracted_dispatch_matches_generic.
'''


def _render_store_attr_instance_value(
    rule: SpecializationRule,
    *,
    name_independent: bool,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    return _generate_store_attr_managed(
        rule,
        generic_path_ir=generic_path_ir,
        target="STORE_ATTR_INSTANCE_VALUE",
        generated_module="StoreAttrInstanceValueExtracted",
        input_type="InstanceValueInstalledInput",
        installed_state="instance_value_installed_state",
        installed_cache="instance_value_installed_cache",
        installed_cache_sound="instance_value_installed_cache_sound",
        guard_name="guard_instance_value",
        precondition_name="instance_value_fast_path_precondition",
        specialized_name="specialized_instance_value",
        guard_sufficient_name="instance_value_guard_sufficient",
        refinement_name="instance_value_guarded_refinement",
        deopt_preservation_name="instance_value_deopt_preservation",
        expected_parts=(
            "unused/1",
            "_RECORD_TOS_TYPE",
            "_LOCK_OBJECT",
            "_GUARD_TYPE_VERSION_LOCKED",
            "_GUARD_DORV_NO_DICT",
            "_STORE_ATTR_INSTANCE_VALUE",
            "_POP_TOP",
        ),
        expected_guard_uops=(
            "_LOCK_OBJECT",
            "_GUARD_TYPE_VERSION_LOCKED",
            "_GUARD_DORV_NO_DICT",
        ),
        guard_fragments=(
            "LOCK_OBJECT",
            "tp_version_tag",
            "_PyObject_GetManagedDict",
        ),
        # This certifies that the _LOCK_OBJECT formal named [value] aliases
        # the owner at stack offset zero after macro composition.
        expected_stack_offsets=((0,), (0,), (0,)),
        action_fragments=(
            "_PyObject_GetManagedDict ( owner_o ) == NULL",
            "value_ptr =",
            "FT_ATOMIC_STORE_PTR_RELEASE",
            "old_value == NULL",
            "_PyDictValues_AddToInsertionOrder",
            "UNLOCK_OBJECT ( owner_o )",
        ),
        modeled_effect="inline value write plus insertion-order update",
        name_independent=name_independent,
    )


def _generate_store_attr_instance_value(rule: SpecializationRule) -> str:
    return _render_store_attr_instance_value(rule, name_independent=False)


def _render_store_attr_with_hint(
    rule: SpecializationRule,
    *,
    name_independent: bool,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    return _generate_store_attr_managed(
        rule,
        generic_path_ir=generic_path_ir,
        target="STORE_ATTR_WITH_HINT",
        generated_module="StoreAttrWithHintExtracted",
        input_type="WithHintInstalledInput",
        installed_state="with_hint_installed_state",
        installed_cache="with_hint_installed_cache",
        installed_cache_sound="with_hint_installed_cache_sound",
        guard_name="guard_with_hint",
        precondition_name="with_hint_fast_path_precondition",
        specialized_name="specialized_with_hint",
        guard_sufficient_name="with_hint_guard_sufficient",
        refinement_name="with_hint_guarded_refinement",
        deopt_preservation_name="with_hint_deopt_preservation",
        expected_parts=(
            "unused/1",
            "_RECORD_TOS_TYPE",
            "_GUARD_TYPE_VERSION",
            "_STORE_ATTR_WITH_HINT",
            "_POP_TOP",
        ),
        expected_guard_uops=(
            "_GUARD_TYPE_VERSION",
            "_STORE_ATTR_WITH_HINT",
            "_STORE_ATTR_WITH_HINT",
            "_STORE_ATTR_WITH_HINT",
            "_STORE_ATTR_WITH_HINT",
            "_STORE_ATTR_WITH_HINT",
        ),
        guard_fragments=(
            "tp_version_tag",
            "dict == NULL",
            "LOCK_OBJECT",
            "hint >=",
            "me_key != name",
            "old_value == NULL",
        ),
        expected_stack_offsets=(
            (0,),
            (1, 0),
            (1, 0),
            (1, 0),
            (1, 0),
            (1, 0),
        ),
        action_fragments=(
            "Py_TPFLAGS_MANAGED_DICT",
            "_PyObject_GetManagedDict",
            "PyDict_CheckExact",
            "GETITEM ( FRAME_CO_NAMES , oparg )",
            "_PyDict_NotifyEvent",
            "FT_ATOMIC_STORE_PTR_RELEASE",
            "UNLOCK_OBJECT ( dict )",
        ),
        modeled_effect="existing dict value write plus modified notification",
        name_independent=name_independent,
    )


def _generate_store_attr_with_hint(rule: SpecializationRule) -> str:
    return _render_store_attr_with_hint(rule, name_independent=False)


def _generate_store_attr_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    """Select STORE_ATTR mutation semantics from extracted guard shape."""

    candidates = tuple(
        renderer
        for fragment, renderer in (
            ("char * addr =", _render_store_attr_slot),
            ("_PyDictValues_AddToInsertionOrder", _render_store_attr_instance_value),
            ("_PyDict_NotifyEvent", _render_store_attr_with_hint),
        )
        if fragment in rule.fast_action.body
    )
    if len(candidates) != 1:
        raise CodegenError(
            "STORE_ATTR structure does not select one Rocq variant"
        )
    return candidates[0](
        rule,
        name_independent=True,
        generic_path_ir=generic_path_ir,
    )


def _render_load_attr_with_hint(
    rule: SpecializationRule,
    *,
    name_independent: bool,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    if rule.family != "LOAD_ATTR" or rule.deopt.target != "LOAD_ATTR":
        raise CodegenError("LOAD_ATTR_WITH_HINT changed family/deopt target")
    if (
        (not name_independent and rule.fast_action.uop != "_LOAD_ATTR_WITH_HINT")
        or rule.fast_action.helper is not None
    ):
        raise CodegenError("LOAD_ATTR_WITH_HINT changed fast action")
    expected_tier2_parts = (
        "unused/1",
        "_RECORD_TOS_TYPE",
        "_GUARD_TYPE_VERSION",
        "_LOAD_ATTR_WITH_HINT",
        "_POP_TOP",
        "unused/5",
        "_PUSH_NULL_CONDITIONAL",
    )
    expected_tier1_parts = (
        "unused/1",
        "_GUARD_TYPE_VERSION",
        "_LOAD_ATTR_WITH_HINT",
        "unused/5",
        "_PUSH_NULL_CONDITIONAL",
    )
    part_names = tuple(part.name for part in rule.parts)
    if (
        (
            not name_independent
            and part_names not in {expected_tier2_parts, expected_tier1_parts}
        )
        or (
            name_independent
            and len(part_names)
            not in {len(expected_tier2_parts), len(expected_tier1_parts)}
        )
    ):
        raise CodegenError("LOAD_ATTR_WITH_HINT changed expanded macro")
    if rule.fast_action.trusted_contract != f"trusted:uop:{rule.fast_action.uop}":
        raise CodegenError("LOAD_ATTR_WITH_HINT direct-uop contract changed")
    guards = tuple(guard.condition for guard in rule.guards)
    expected_guard_fragments = (
        "tp_version_tag",
        "dict == NULL",
        "hint >=",
        "dk_kind != DICT_KEYS_UNICODE",
        "me_key ) != name",
        "attr_o == NULL",
    )
    if len(guards) != len(expected_guard_fragments):
        raise CodegenError("LOAD_ATTR_WITH_HINT guard count changed")
    for fragment in expected_guard_fragments:
        if not any(fragment in guard for guard in guards):
            raise CodegenError(f"LOAD_ATTR_WITH_HINT lost guard {fragment}")
    excluded = tuple(
        item
        for item in rule.exits
        if item.classification != "specialization_guard"
    )
    if tuple(item.classification for item in excluded) != (
        "free_threaded_retry",
        "free_threaded_retry",
    ):
        raise CodegenError("LOAD_ATTR_WITH_HINT free-threaded exclusions changed")
    for fragment in ("_Py_IsOwnedByCurrentThread", "! increfed"):
        if not any(fragment in item.condition for item in excluded):
            raise CodegenError(
                f"LOAD_ATTR_WITH_HINT lost free-threaded condition {fragment}"
            )
    if rule.runtime_effects:
        raise CodegenError("LOAD_ATTR_WITH_HINT gained an unmodeled runtime effect")

    generic_definition = '''  Definition extracted_generic (input : HintInstalledInput) : Outcome :=
    generic_load_attr (extracted_state input).'''
    refinement_proof = '''intros input Hguard.
    apply guarded_refinement.
    - apply hint_installed_cache_sound.
    - exact Hguard.'''
    dispatch_definition = '''  Definition extracted_dispatch (input : HintInstalledInput) : Outcome :=
    dispatch (extracted_cache input) (extracted_state input).'''
    dispatch_proof = '''intros input.
    apply dispatch_matches_generic.
    apply hint_installed_cache_sound.'''
    if generic_path_ir is not None:
        metadata = _load_attr_source_metadata(
            rule,
            generic_path_ir,
            "attribute-lookup-with-descriptor-user-code",
        )
        generic_definition = f'''{metadata}
  Definition extracted_generic (input : HintInstalledInput) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_load_attr (extracted_state input).'''
        refinement_proof = (
            "intros input Hguard. unfold extracted_generic. "
            "rewrite Hguard. reflexivity."
        )
        dispatch_definition = '''  Definition extracted_dispatch (input : HintInstalledInput) : Outcome :=
    CPythonSpecialization.dispatch extracted_semantics input.'''
        dispatch_proof = "exact extracted_conditional_contextual_refinement."

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr Require Import LoadAttrWithHint.
From CRIS.cpython_load_attr.generated Require Import
  LoadAttrWithHintConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrWithHintExtracted.
  Import CPythonLoadAttrWithHint
    LoadAttrWithHintConstructionExtracted.

  Definition Input : Type := HintInstalledInput.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list(list(guards))}.
  Definition excluded_exit_conditions : list string :=
    {_string_list([item.condition for item in excluded])}.
  Definition fast_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.
  Definition initial_profile_exclusion : string :=
    "Py_GIL_DISABLED ownership/incref/retry semantics".

  Definition extracted_state (input : HintInstalledInput) : State :=
    hint_installed_state input.
  Definition extracted_cache (input : HintInstalledInput) : Cache :=
    hint_installed_cache input.
  Definition extracted_guard (input : HintInstalledInput) : bool :=
    guard (extracted_cache input) (extracted_state input).
  Definition extracted_specialized (input : HintInstalledInput) : Outcome :=
    specialized (extracted_cache input) (extracted_state input).
{generic_definition}
  Definition extracted_deopt (input : HintInstalledInput) : HintInstalledInput := input.

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      fast_path_precondition (extracted_cache input) (extracted_state input).
  Proof. intros input; apply guard_sufficient. Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement (extracted_specialized input) (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input)) (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := HintInstalledInput;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition := fun input =>
         fast_path_precondition (extracted_cache input) (extracted_state input);
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics input)
        (extracted_generic input).
  Proof.
    apply CPythonSpecialization.conditional_contextual_refinement.
    exact extracted_proof_obligations.
  Qed.

{dispatch_definition}

  Theorem extracted_dispatch_matches_generic :
    forall input, extracted_dispatch input = extracted_generic input.
  Proof.
    {dispatch_proof}
  Qed.
End LoadAttrWithHintExtracted.

Print Assumptions LoadAttrWithHintExtracted.extracted_guard_sufficient.
Print Assumptions LoadAttrWithHintExtracted.extracted_refinement.
Print Assumptions LoadAttrWithHintExtracted.extracted_deopt_preservation.
Print Assumptions
  LoadAttrWithHintExtracted.extracted_conditional_contextual_refinement.
Print Assumptions LoadAttrWithHintExtracted.extracted_dispatch_matches_generic.
'''


def _generate_load_attr_with_hint(rule: SpecializationRule) -> str:
    return _render_load_attr_with_hint(rule, name_independent=False)


def _render_load_attr_module(
    rule: SpecializationRule,
    *,
    name_independent: bool,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    if rule.family != "LOAD_ATTR" or rule.deopt.target != "LOAD_ATTR":
        raise CodegenError("LOAD_ATTR_MODULE changed family/deopt target")
    if (
        (not name_independent and rule.fast_action.uop != "_LOAD_ATTR_MODULE")
        or rule.fast_action.helper is not None
    ):
        raise CodegenError("LOAD_ATTR_MODULE changed fast action")
    expected_parts = {
        (
            "unused/1",
            "_LOAD_ATTR_MODULE",
            "_POP_TOP",
            "unused/5",
            "_PUSH_NULL_CONDITIONAL",
        ),
        (
            "unused/1",
            "_LOAD_ATTR_MODULE",
            "unused/5",
            "_PUSH_NULL_CONDITIONAL",
        ),
    }
    if name_independent:
        expected_shapes = {
            (
                ("skip", 1),
                ("action", 1, 2, (("dict_version", 2), ("index", 1))),
                ("uop", 1, 0, ()),
                ("skip", 5),
                ("uop", 0, 1, ()),
            ),
            (
                ("skip", 1),
                ("action", 1, 1, (("dict_version", 2), ("index", 1))),
                ("skip", 5),
                ("uop", 0, 1, ()),
            ),
        }
        if _direct_load_attr_part_shape(rule) not in expected_shapes:
            raise CodegenError("LOAD_ATTR_MODULE changed expanded macro")
    elif tuple(part.name for part in rule.parts) not in expected_parts:
        raise CodegenError("LOAD_ATTR_MODULE changed expanded macro")
    if rule.fast_action.trusted_contract != f"trusted:uop:{rule.fast_action.uop}":
        raise CodegenError("LOAD_ATTR_MODULE direct-uop contract changed")
    guards = tuple(guard.condition for guard in rule.guards)
    expected_guard_fragments = ("tp_getattro", "dk_version", "attr_o == NULL")
    if len(guards) != len(expected_guard_fragments):
        raise CodegenError("LOAD_ATTR_MODULE guard count changed")
    for fragment in expected_guard_fragments:
        if not any(fragment in guard for guard in guards):
            raise CodegenError(f"LOAD_ATTR_MODULE lost guard {fragment}")
    excluded = tuple(
        item
        for item in rule.exits
        if item.classification != "specialization_guard"
    )
    if len(excluded) != 1 or excluded[0].classification != "free_threaded_retry":
        raise CodegenError("LOAD_ATTR_MODULE free-threaded exclusion changed")
    if "! increfed" not in excluded[0].condition:
        raise CodegenError("LOAD_ATTR_MODULE lost free-threaded retry condition")
    if rule.runtime_effects:
        raise CodegenError("LOAD_ATTR_MODULE gained an unmodeled runtime effect")

    generic_definition = '''  Definition extracted_generic (input : ModuleInstalledInput) : Outcome :=
    generic_load_attr (extracted_state input).'''
    refinement_proof = '''intros input Hguard.
    apply guarded_refinement.
    - apply module_installed_cache_sound.
    - exact Hguard.'''
    dispatch_definition = '''  Definition extracted_dispatch (input : ModuleInstalledInput) : Outcome :=
    dispatch (extracted_cache input) (extracted_state input).'''
    dispatch_proof = '''intros input.
    apply dispatch_matches_generic.
    apply module_installed_cache_sound.'''
    if generic_path_ir is not None:
        metadata = _load_attr_source_metadata(
            rule,
            generic_path_ir,
            "attribute-lookup-with-descriptor-user-code",
        )
        generic_definition = f'''{metadata}
  Definition extracted_generic (input : ModuleInstalledInput) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_load_attr (extracted_state input).'''
        refinement_proof = (
            "intros input Hguard. unfold extracted_generic. "
            "rewrite Hguard. reflexivity."
        )
        dispatch_definition = '''  Definition extracted_dispatch (input : ModuleInstalledInput) : Outcome :=
    CPythonSpecialization.dispatch extracted_semantics input.'''
        dispatch_proof = "exact extracted_conditional_contextual_refinement."

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr Require Import LoadAttrModule.
From CRIS.cpython_load_attr.generated Require Import
  LoadAttrModuleConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrModuleExtracted.
  Import CPythonLoadAttrModule
    LoadAttrModuleConstructionExtracted.

  Definition Input : Type := ModuleInstalledInput.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list(list(guards))}.
  Definition excluded_exit_conditions : list string :=
    {_string_list([item.condition for item in excluded])}.
  Definition fast_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.
  Definition initial_profile_exclusion : string :=
    "Py_GIL_DISABLED conditional-incref/retry semantics".

  Definition extracted_state (input : ModuleInstalledInput) : State :=
    module_installed_state input.
  Definition extracted_cache (input : ModuleInstalledInput) : Cache :=
    module_installed_cache input.
  Definition extracted_guard (input : ModuleInstalledInput) : bool :=
    guard (extracted_cache input) (extracted_state input).
  Definition extracted_specialized (input : ModuleInstalledInput) : Outcome :=
    specialized (extracted_cache input) (extracted_state input).
{generic_definition}
  Definition extracted_deopt (input : ModuleInstalledInput) : ModuleInstalledInput :=
    input.

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      fast_path_precondition (extracted_cache input) (extracted_state input).
  Proof. intros input; apply guard_sufficient. Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement (extracted_specialized input) (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input)) (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := ModuleInstalledInput;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition := fun input =>
         fast_path_precondition (extracted_cache input) (extracted_state input);
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics input)
        (extracted_generic input).
  Proof.
    apply CPythonSpecialization.conditional_contextual_refinement.
    exact extracted_proof_obligations.
  Qed.

{dispatch_definition}

  Theorem extracted_dispatch_matches_generic :
    forall input, extracted_dispatch input = extracted_generic input.
  Proof.
    {dispatch_proof}
  Qed.
End LoadAttrModuleExtracted.

Print Assumptions LoadAttrModuleExtracted.extracted_guard_sufficient.
Print Assumptions LoadAttrModuleExtracted.extracted_refinement.
Print Assumptions LoadAttrModuleExtracted.extracted_deopt_preservation.
Print Assumptions
  LoadAttrModuleExtracted.extracted_conditional_contextual_refinement.
Print Assumptions LoadAttrModuleExtracted.extracted_dispatch_matches_generic.
'''


def _generate_load_attr_module(rule: SpecializationRule) -> str:
    return _render_load_attr_module(rule, name_independent=False)


def _generate_load_attr_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    """Select a logical LOAD_ATTR proof solely from extracted structure."""

    guard_count = len(rule.guards)
    if guard_count == 2:
        renderer = _render_load_attr_slot
    elif guard_count == 6:
        renderer = _render_load_attr_with_hint
    elif guard_count == 3 and any(
        guard.predicate == "FT_ATOMIC_LOAD_UINT8" for guard in rule.guards
    ):
        renderer = _render_load_attr_instance_value
    elif guard_count == 3:
        renderer = _render_load_attr_module
    else:
        raise CodegenError("LOAD_ATTR structure does not select one Rocq variant")
    return renderer(
        rule,
        name_independent=True,
        generic_path_ir=generic_path_ir,
    )


@dataclass(frozen=True)
class LoadAttrMethodBackendSpec:
    generated_module: str
    kind_constructor: str
    expected_parts: tuple[str, ...]
    guard_uops: tuple[str, ...]
    guard_fragments: tuple[str, ...]
    expected_outputs: tuple[str, ...]
    method_descriptor: bool


LOAD_ATTR_METHOD_BACKENDS = {
    "LOAD_ATTR_METHOD_WITH_VALUES": LoadAttrMethodBackendSpec(
        "LoadAttrMethodWithValuesExtracted",
        "MethodWithValues",
        (
            "unused/1",
            "_RECORD_TOS_TYPE",
            "_GUARD_TYPE_VERSION",
            "_GUARD_DORV_VALUES_INST_ATTR_FROM_DICT",
            "_GUARD_KEYS_VERSION",
            "_LOAD_ATTR_METHOD_WITH_VALUES",
        ),
        (
            "_GUARD_TYPE_VERSION",
            "_GUARD_DORV_VALUES_INST_ATTR_FROM_DICT",
            "_GUARD_KEYS_VERSION",
        ),
        ("tp_version_tag", "ivs -> valid", "dk_version"),
        ("attr", "self"),
        True,
    ),
    "LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES": LoadAttrMethodBackendSpec(
        "LoadAttrNondescriptorWithValuesExtracted",
        "NondescriptorWithValues",
        (
            "unused/1",
            "_RECORD_TOS_TYPE",
            "_GUARD_TYPE_VERSION",
            "_GUARD_DORV_VALUES_INST_ATTR_FROM_DICT",
            "_GUARD_KEYS_VERSION",
            "_LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES",
        ),
        (
            "_GUARD_TYPE_VERSION",
            "_GUARD_DORV_VALUES_INST_ATTR_FROM_DICT",
            "_GUARD_KEYS_VERSION",
        ),
        ("tp_version_tag", "ivs -> valid", "dk_version"),
        ("attr",),
        False,
    ),
    "LOAD_ATTR_METHOD_NO_DICT": LoadAttrMethodBackendSpec(
        "LoadAttrMethodNoDictExtracted",
        "MethodNoDict",
        (
            "unused/1",
            "_RECORD_TOS_TYPE",
            "_GUARD_TYPE_VERSION",
            "unused/2",
            "_LOAD_ATTR_METHOD_NO_DICT",
        ),
        ("_GUARD_TYPE_VERSION",),
        ("tp_version_tag",),
        ("attr", "self"),
        True,
    ),
    "LOAD_ATTR_NONDESCRIPTOR_NO_DICT": LoadAttrMethodBackendSpec(
        "LoadAttrNondescriptorNoDictExtracted",
        "NondescriptorNoDict",
        (
            "unused/1",
            "_RECORD_TOS_TYPE",
            "_GUARD_TYPE_VERSION",
            "unused/2",
            "_LOAD_ATTR_NONDESCRIPTOR_NO_DICT",
        ),
        ("_GUARD_TYPE_VERSION",),
        ("tp_version_tag",),
        ("attr",),
        False,
    ),
    "LOAD_ATTR_METHOD_LAZY_DICT": LoadAttrMethodBackendSpec(
        "LoadAttrMethodLazyDictExtracted",
        "MethodLazyDict",
        (
            "unused/1",
            "_RECORD_TOS_TYPE",
            "_GUARD_TYPE_VERSION",
            "_CHECK_ATTR_METHOD_LAZY_DICT",
            "unused/1",
            "_LOAD_ATTR_METHOD_LAZY_DICT",
        ),
        ("_GUARD_TYPE_VERSION", "_CHECK_ATTR_METHOD_LAZY_DICT"),
        ("tp_version_tag", "dict != NULL"),
        ("attr", "self"),
        True,
    ),
}

LOAD_ATTR_METHOD_TYPE_VERSION_ONLY_BACKENDS = (
    LoadAttrMethodBackendSpec(
        "LoadAttrMethodWithValuesExtracted",
        "MethodWithValuesTypeVersionOnly",
        (
            "unused/1",
            "_RECORD_TOS_TYPE",
            "_GUARD_TYPE_VERSION",
            "_CHECK_MANAGED_OBJECT_HAS_VALUES",
            "unused/2",
            "_LOAD_ATTR_METHOD_WITH_VALUES",
        ),
        ("_GUARD_TYPE_VERSION", "_CHECK_MANAGED_OBJECT_HAS_VALUES"),
        ("tp_version_tag", "-> valid"),
        ("attr", "self"),
        True,
    ),
    LoadAttrMethodBackendSpec(
        "LoadAttrNondescriptorWithValuesExtracted",
        "NondescriptorWithValuesTypeVersionOnly",
        (
            "unused/1",
            "_RECORD_TOS_TYPE",
            "_GUARD_TYPE_VERSION",
            "_CHECK_MANAGED_OBJECT_HAS_VALUES",
            "unused/2",
            "_LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES",
        ),
        ("_GUARD_TYPE_VERSION", "_CHECK_MANAGED_OBJECT_HAS_VALUES"),
        ("tp_version_tag", "-> valid"),
        ("attr",),
        False,
    ),
)

LOAD_ATTR_METHOD_STRUCTURAL_BACKENDS = (
    *LOAD_ATTR_METHOD_BACKENDS.values(),
    *LOAD_ATTR_METHOD_TYPE_VERSION_ONLY_BACKENDS,
)


def _render_load_attr_method(
    rule: SpecializationRule,
    spec: LoadAttrMethodBackendSpec,
    *,
    name_independent: bool,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    if rule.family != "LOAD_ATTR" or rule.deopt.target != "LOAD_ATTR":
        raise CodegenError(f"{rule.name} changed family/deopt target")
    if (
        (not name_independent and rule.fast_action.uop != f"_{rule.name}")
        or rule.fast_action.helper is not None
    ):
        raise CodegenError(f"{rule.name} changed fast action")
    if (
        not name_independent
        and tuple(part.name for part in rule.parts) != spec.expected_parts
    ):
        raise CodegenError(f"{rule.name} changed expanded macro")
    if (
        not name_independent
        and tuple(guard.uop for guard in rule.guards) != spec.guard_uops
    ):
        raise CodegenError(f"{rule.name} changed guard uops")
    guards = tuple(guard.condition for guard in rule.guards)
    if len(guards) != len(spec.guard_fragments):
        raise CodegenError(f"{rule.name} changed guard count")
    for fragment, guard in zip(spec.guard_fragments, guards, strict=True):
        if fragment not in guard:
            raise CodegenError(f"{rule.name} lost guard {fragment}")
    if rule.fast_action.inputs != ("owner",):
        raise CodegenError(f"{rule.name} changed fast-path inputs")
    if rule.fast_action.outputs != spec.expected_outputs:
        raise CodegenError(f"{rule.name} changed fast-path outputs")
    if "descr != NULL" not in rule.fast_action.body:
        raise CodegenError(f"{rule.name} lost descriptor non-null assertion")
    has_method_assertion = "Py_TPFLAGS_METHOD_DESCRIPTOR" in rule.fast_action.body
    if has_method_assertion is not spec.method_descriptor:
        raise CodegenError(f"{rule.name} changed descriptor classification assertion")
    excluded = tuple(
        item for item in rule.exits if item.classification != "specialization_guard"
    )
    if excluded:
        raise CodegenError(f"{rule.name} gained an unmodeled runtime exit")
    has_tier2_record = any(
        isinstance(part, UopPart) and "tier2" in part.annotations
        for part in rule.parts
    )
    guard_exits = tuple(guard.exit_kind for guard in rule.guards)
    retained_protocol = (
        has_tier2_record
        and guard_exits == ("EXIT_IF",) * len(rule.guards)
    )
    tier1_deopt_protocol = (
        not has_tier2_record
        and guard_exits
        == ("EXIT_IF",) + ("DEOPT_IF",) * (len(rule.guards) - 1)
    )
    if not (retained_protocol or tier1_deopt_protocol):
        raise CodegenError(
            f"{rule.name} changed tier/guard-exit protocol"
        )
    if rule.runtime_effects:
        raise CodegenError(f"{rule.name} gained an unmodeled runtime effect")

    generic_definition = f'''  Definition extracted_generic (input : Input) : Outcome :=
    generic_load_attr {spec.kind_constructor} (extracted_state input).'''
    refinement_proof = '''intros input Hguard.
    apply guarded_refinement.
    - apply installed_cache_sound.
    - exact Hguard.'''
    dispatch_definition = '''  Definition extracted_dispatch (input : Input) : Outcome :=
    dispatch (extracted_cache input) (extracted_state input).'''
    dispatch_proof = '''intros input.
    apply dispatch_matches_generic.
    apply installed_cache_sound.'''
    if generic_path_ir is not None:
        metadata = _load_attr_source_metadata(
            rule,
            generic_path_ir,
            "attribute-lookup-with-descriptor-routing-effects",
        )
        generic_definition = f'''{metadata}
  Definition extracted_generic (input : Input) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_load_attr {spec.kind_constructor} (extracted_state input).'''
        refinement_proof = (
            "intros input Hguard. unfold extracted_generic. "
            "rewrite Hguard. reflexivity."
        )
        dispatch_definition = '''  Definition extracted_dispatch (input : Input) : Outcome :=
    CPythonSpecialization.dispatch extracted_semantics input.'''
        dispatch_proof = "exact extracted_conditional_contextual_refinement."

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}). Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr Require Import LoadAttrMethod.
From CRIS.cpython_load_attr.generated Require Import
  LoadAttrMethodConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module {spec.generated_module}.
  Import CPythonLoadAttrMethod LoadAttrMethodConstructionExtracted.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list(list(guards))}.
  Definition expanded_parts : list string :=
    {_string_list([part.name for part in rule.parts])}.
  Definition fast_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.
  Definition initial_profile_exclusion : string :=
    "Py_GIL_DISABLED deferred-refcount installation branch".

  Definition Input : Type := InstalledInput {spec.kind_constructor}.
  Definition extracted_state (input : Input) : State := installed_state input.
  Definition extracted_cache (input : Input) : Cache := installed_cache input.
  Definition extracted_guard (input : Input) : bool :=
    guard (extracted_cache input) (extracted_state input).
  Definition extracted_specialized (input : Input) : Outcome :=
    specialized (extracted_cache input) (extracted_state input).
{generic_definition}
  Definition extracted_deopt (input : Input) : Input := input.

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      fast_path_precondition (extracted_cache input) (extracted_state input).
  Proof. intros input; apply guard_sufficient. Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement (extracted_specialized input) (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input)) (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := Input;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition := fun input =>
         fast_path_precondition (extracted_cache input) (extracted_state input);
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics input)
        (extracted_generic input).
  Proof.
    apply CPythonSpecialization.conditional_contextual_refinement.
    exact extracted_proof_obligations.
  Qed.

{dispatch_definition}

  Theorem extracted_dispatch_matches_generic :
    forall input, extracted_dispatch input = extracted_generic input.
  Proof.
    {dispatch_proof}
  Qed.
End {spec.generated_module}.

Print Assumptions {spec.generated_module}.extracted_guard_sufficient.
Print Assumptions {spec.generated_module}.extracted_refinement.
Print Assumptions {spec.generated_module}.extracted_deopt_preservation.
Print Assumptions
  {spec.generated_module}.extracted_conditional_contextual_refinement.
Print Assumptions {spec.generated_module}.extracted_dispatch_matches_generic.
'''


def _generate_load_attr_method(rule: SpecializationRule) -> str:
    parts = tuple(part.name for part in rule.parts)
    candidates = tuple(
        spec
        for spec in LOAD_ATTR_METHOD_STRUCTURAL_BACKENDS
        if spec.expected_parts == parts
        and spec.expected_outputs == rule.fast_action.outputs
    )
    if len(candidates) != 1:
        raise CodegenError(
            f"unsupported LOAD_ATTR method structure: {rule.name}"
        )
    spec = candidates[0]
    return _render_load_attr_method(rule, spec, name_independent=False)


def _generate_load_attr_method_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    """Select method/nondescriptor LOAD_ATTR solely from frame shape."""

    outputs = rule.fast_action.outputs
    method_descriptor = "Py_TPFLAGS_METHOD_DESCRIPTOR" in rule.fast_action.body
    guard_count = len(rule.guards)
    guards = tuple(guard.condition for guard in rule.guards)
    candidates = tuple(
        spec
        for spec in LOAD_ATTR_METHOD_STRUCTURAL_BACKENDS
        if len(spec.guard_fragments) == guard_count
        and spec.expected_outputs == outputs
        and spec.method_descriptor is method_descriptor
        and all(
            fragment in guard
            for fragment, guard in zip(
                spec.guard_fragments, guards, strict=True
            )
        )
    )
    if len(candidates) != 1:
        raise CodegenError(
            "LOAD_ATTR method structure does not select one Rocq variant"
        )
    return _render_load_attr_method(
        rule,
        candidates[0],
        name_independent=True,
        generic_path_ir=generic_path_ir,
    )


@dataclass(frozen=True)
class LoadAttrClassBackendSpec:
    generated_module: str
    kind_constructor: str
    expected_parts: tuple[str, ...]
    guard_uops: tuple[str, ...]
    metaclass_check: bool


LOAD_ATTR_CLASS_BACKENDS = {
    "LOAD_ATTR_CLASS": LoadAttrClassBackendSpec(
        "LoadAttrClassExtracted",
        "ClassImmutableMetaclass",
        (
            "unused/1",
            "_RECORD_TOS",
            "_CHECK_ATTR_CLASS",
            "unused/2",
            "_LOAD_ATTR_CLASS",
            "_PUSH_NULL_CONDITIONAL",
        ),
        ("_CHECK_ATTR_CLASS", "_CHECK_ATTR_CLASS"),
        False,
    ),
    "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK": LoadAttrClassBackendSpec(
        "LoadAttrClassWithMetaclassCheckExtracted",
        "ClassWithMetaclassCheck",
        (
            "unused/1",
            "_RECORD_TOS",
            "_GUARD_TYPE_VERSION",
            "_CHECK_ATTR_CLASS",
            "_LOAD_ATTR_CLASS",
            "_PUSH_NULL_CONDITIONAL",
        ),
        ("_GUARD_TYPE_VERSION", "_CHECK_ATTR_CLASS", "_CHECK_ATTR_CLASS"),
        True,
    ),
}


def _render_load_attr_class(
    rule: SpecializationRule,
    spec: LoadAttrClassBackendSpec,
    *,
    name_independent: bool,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    if rule.family != "LOAD_ATTR" or rule.deopt.target != "LOAD_ATTR":
        raise CodegenError(f"{rule.name} changed family/deopt target")
    if (
        not name_independent
        and tuple(part.name for part in rule.parts) != spec.expected_parts
    ):
        raise CodegenError(f"{rule.name} changed expanded macro")
    if (
        not name_independent
        and tuple(guard.uop for guard in rule.guards) != spec.guard_uops
    ):
        raise CodegenError(f"{rule.name} changed guard uops")
    guards = tuple(guard.condition for guard in rule.guards)
    if not any("PyType_Check" in guard for guard in guards):
        raise CodegenError(f"{rule.name} lost exact class-object check")
    version_guards = [guard for guard in guards if "tp_version_tag" in guard]
    expected_versions = 2 if spec.metaclass_check else 1
    if len(version_guards) != expected_versions:
        raise CodegenError(f"{rule.name} changed version guard count")
    if "descr != NULL" not in rule.fast_action.body:
        raise CodegenError(f"{rule.name} lost descriptor non-null assertion")
    excluded = tuple(
        item for item in rule.exits if item.classification != "specialization_guard"
    )
    if excluded or rule.runtime_effects:
        raise CodegenError(f"{rule.name} gained an unmodeled runtime effect/exit")

    construction_module = (
        "LoadAttrClassMetaclassConstructionExtracted"
        if spec.metaclass_check
        else "LoadAttrClassImmutableConstructionExtracted"
    )

    generic_definition = '''  Definition extracted_generic (input : Input) : Outcome :=
    generic_load_attr (extracted_state input).'''
    refinement_proof = '''intros input Hguard. apply guarded_refinement.
    - apply installed_cache_sound.
    - exact Hguard.'''
    dispatch_definition = '''  Definition extracted_dispatch (input : Input) : Outcome :=
    dispatch (extracted_cache input) (extracted_state input).'''
    dispatch_proof = '''intros input.
    apply dispatch_matches_generic.
    apply installed_cache_sound.'''
    if generic_path_ir is not None:
        metadata = _load_attr_source_metadata(
            rule,
            generic_path_ir,
            "class-attribute-lookup-with-metaclass-effects",
        )
        generic_definition = f'''{metadata}
  Definition extracted_generic (input : Input) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_load_attr (extracted_state input).'''
        refinement_proof = (
            "intros input Hguard. unfold extracted_generic. "
            "rewrite Hguard. reflexivity."
        )
        dispatch_definition = '''  Definition extracted_dispatch (input : Input) : Outcome :=
    CPythonSpecialization.dispatch extracted_semantics input.'''
        dispatch_proof = "exact extracted_conditional_contextual_refinement."

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}). Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr Require Import LoadAttrClass.
From CRIS.cpython_load_attr.generated Require Import
  {construction_module}.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module {spec.generated_module}.
  Import CPythonLoadAttrClass {construction_module}.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list(list(guards))}.
  Definition expanded_parts : list string :=
    {_string_list([part.name for part in rule.parts])}.
  Definition fast_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.

  Definition Input : Type := InstalledInput {spec.kind_constructor}.
  Definition extracted_state (input : Input) : State := installed_state input.
  Definition extracted_cache (input : Input) : Cache := installed_cache input.
  Definition extracted_guard (input : Input) : bool :=
    guard (extracted_cache input) (extracted_state input).
  Definition extracted_specialized (input : Input) : Outcome :=
    specialized (extracted_cache input) (extracted_state input).
{generic_definition}
  Definition extracted_deopt (input : Input) : Input := input.

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      fast_path_precondition (extracted_cache input) (extracted_state input).
  Proof. intros input; apply guard_sufficient. Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement (extracted_specialized input) (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input)) (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := Input;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition := fun input =>
         fast_path_precondition (extracted_cache input) (extracted_state input);
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics input)
        (extracted_generic input).
  Proof.
    apply CPythonSpecialization.conditional_contextual_refinement.
    exact extracted_proof_obligations.
  Qed.

{dispatch_definition}

  Theorem extracted_dispatch_matches_generic :
    forall input, extracted_dispatch input = extracted_generic input.
  Proof.
    {dispatch_proof}
  Qed.
End {spec.generated_module}.

Print Assumptions {spec.generated_module}.extracted_guard_sufficient.
Print Assumptions {spec.generated_module}.extracted_refinement.
Print Assumptions {spec.generated_module}.extracted_deopt_preservation.
Print Assumptions
  {spec.generated_module}.extracted_conditional_contextual_refinement.
Print Assumptions {spec.generated_module}.extracted_dispatch_matches_generic.
'''


def _generate_load_attr_class(rule: SpecializationRule) -> str:
    try:
        spec = LOAD_ATTR_CLASS_BACKENDS[rule.name]
    except KeyError as error:  # pragma: no cover - registry controls callers.
        raise CodegenError(f"unsupported LOAD_ATTR class rule: {rule.name}") from error
    return _render_load_attr_class(rule, spec, name_independent=False)


def _generate_load_attr_class_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    """Select the class/metaclass proof from extracted guard/action shape."""

    candidates = tuple(
        spec
        for spec in LOAD_ATTR_CLASS_BACKENDS.values()
        if len(spec.guard_uops) == len(rule.guards)
        and spec.metaclass_check is (rule.fast_action.kind == "macro")
    )
    if len(candidates) != 1:
        raise CodegenError(
            "LOAD_ATTR class structure does not select one Rocq variant"
        )
    return _render_load_attr_class(
        rule,
        candidates[0],
        name_independent=True,
        generic_path_ir=generic_path_ir,
    )


def _generate_binary_subscript(rule: SpecializationRule) -> str:
    try:
        spec = SUBSCRIPT_BACKENDS[rule.name]
    except KeyError as error:
        raise CodegenError(f"unsupported direct subscript opcode: {rule.name}") from error
    if rule.family != "BINARY_OP":
        raise CodegenError(f"{rule.name} has the wrong family")
    if rule.deopt.target != "BINARY_OP":
        raise CodegenError(f"{rule.name} changed its deoptimization family")
    expected_uop = f"_{rule.name}"
    if rule.fast_action.kind != "uop" or rule.fast_action.uop != expected_uop:
        raise CodegenError(f"{rule.name} must have its direct fast uop")
    if rule.fast_action.helper is not None:
        raise CodegenError(f"{rule.name} unexpectedly acquired a helper annotation")
    if rule.fast_action.semantic_operation is not None:
        raise CodegenError(f"{rule.name} unexpectedly acquired a scalar operation")
    if rule.fast_action.trusted_contract != f"trusted:uop:{expected_uop}":
        raise CodegenError(f"{rule.name} changed its trusted direct-uop contract")

    part_names = tuple(part.name for part in rule.parts)
    if part_names != spec.expected_parts:
        raise CodegenError(f"{rule.name} macro expansion changed")
    if len(rule.guards) != len(spec.expected_guards):
        raise CodegenError(f"{rule.name} guard count changed")
    for guard, (uop, predicate, stack_offsets, condition) in zip(
        rule.guards, spec.expected_guards, strict=True
    ):
        if (
            guard.uop != uop
            or guard.predicate != predicate
            or guard.stack_offsets != stack_offsets
            or guard.condition != condition
        ):
            raise CodegenError(f"{rule.name} guard semantics changed at {guard.uop}")
    if rule.fast_action.inputs != spec.action_inputs:
        raise CodegenError(f"{rule.name} fast-action inputs changed")
    if rule.fast_action.outputs != spec.action_outputs:
        raise CodegenError(f"{rule.name} fast-action outputs changed")
    for fragment in spec.body_fragments:
        if fragment not in rule.fast_action.body:
            raise CodegenError(f"{rule.name} lost fast-action evidence: {fragment}")

    fast_effects = tuple(
        effect for effect in rule.runtime_effects if effect.uop == expected_uop
    )
    if spec.models_python_exception:
        if len(fast_effects) != 1:
            raise CodegenError(f"{rule.name} changed its modeled exception edge")
        effect = fast_effects[0]
        if (
            effect.primitive != (spec.exception_primitive or "ERROR_NO_POP")
            or effect.classification != "python_exception"
        ):
            raise CodegenError(f"{rule.name} changed its Python exception primitive")
    elif fast_effects or rule.runtime_effects:
        raise CodegenError(f"{rule.name} acquired an unmodeled runtime effect")
    if tuple(rule.runtime_effects) != fast_effects:
        raise CodegenError(f"{rule.name} acquired a non-action runtime effect")

    modeled_effects = [
        f"{effect.classification}:{effect.primitive}" for effect in fast_effects
    ]
    return _render_binary_subscript(
        rule, spec, part_names, modeled_effects
    )


def _render_binary_subscript(
    rule: SpecializationRule,
    spec: SubscriptBackendSpec,
    part_names: tuple[str, ...],
    modeled_effects: list[str],
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    generic_definition = (
        "  Definition extracted_generic : State -> Outcome := "
        "generic_binary_subscr."
    )
    refinement_proof = "apply subscript_refinement."
    deopt_proof = "apply subscript_deopt_preservation."
    dispatch_definition = '''  Definition extracted_dispatch (s : State) : Outcome :=
    dispatch extracted_kind s.'''
    dispatch_proof = '''intros s.
    exact (dispatch_matches_generic extracted_kind s).'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation != "subscript"
            or generic_path_ir.value_domain != "subscript-source-slice"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError("guard-directed subscript path disagrees")
        generic_definition = f'''  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic (s : State) : Outcome :=
    if extracted_guard s
    then extracted_specialized s
    else generic_binary_subscr s.'''
        refinement_proof = '''intros s Hguard.
    unfold contextual_refinement, extracted_generic.
    rewrite Hguard. reflexivity.'''
        deopt_proof = "reflexivity."
        dispatch_definition = '''  Definition extracted_dispatch (s : State) : Outcome :=
    CPythonSpecialization.dispatch extracted_semantics s.'''
        dispatch_proof = '''intros s.
    rewrite extracted_conditional_contextual_refinement.
    unfold extracted_generic.
    destruct (extracted_guard s) eqn:Hguard.
    - unfold extracted_specialized.
      apply subscript_refinement. exact Hguard.
    - reflexivity.'''
    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_subscr Require Import Subscript.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module {spec.generated_module}.
  Import CPythonSubscript.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition part_names : list string := {_string_list(list(part_names))}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_predicates : list (option string) :=
    [{'; '.join('None' if guard.predicate is None else f'Some {_rocq_string(guard.predicate)}' for guard in rule.guards)}].
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition guard_stack_offsets : list (list nat) :=
    {_nat_lists(tuple(guard.stack_offsets for guard in rule.guards))}.
  Definition fast_uop : string := {_rocq_string(rule.fast_action.uop)}.
  Definition fast_inputs : list string :=
    {_string_list(list(rule.fast_action.inputs))}.
  Definition fast_outputs : list string :=
    {_string_list(list(rule.fast_action.outputs))}.
  Definition required_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.
  Definition modeled_runtime_effects : list string :=
    {_string_list(modeled_effects)}.

  (** The Python backend accepts this model constructor only after validating
      the complete extracted macro, guard, stack, action, effect, and
      installation schemas above. *)
  Definition extracted_kind : subscript_kind := {spec.kind_constructor}.
  Definition extracted_guard : State -> bool :=
    guard_subscript extracted_kind.
  Definition extracted_specialized : State -> Outcome :=
    specialized_subscript extracted_kind.
{generic_definition}
  Definition extracted_deopt : State -> State := deopt.

  Theorem extracted_guard_sufficient :
    forall s,
      extracted_guard s = true ->
      fast_path_precondition extracted_kind s.
  Proof. apply subscript_guard_sufficient. Qed.

  Theorem extracted_refinement :
    forall s,
      extracted_guard s = true ->
      contextual_refinement (extracted_specialized s) (extracted_generic s).
  Proof. {refinement_proof} Qed.

  Theorem extracted_deopt_preservation :
    forall s,
      extracted_guard s = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt s)) (extracted_generic s).
  Proof. {deopt_proof} Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := State;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         fast_path_precondition extracted_kind;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Theorem extracted_conditional_contextual_refinement :
    forall s,
      contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics s)
        (extracted_generic s).
  Proof.
    apply CPythonSpecialization.conditional_contextual_refinement.
    exact extracted_proof_obligations.
  Qed.

{dispatch_definition}

  Theorem extracted_dispatch_matches_generic :
    forall s, extracted_dispatch s = generic_binary_subscr s.
  Proof.
    {dispatch_proof}
  Qed.
End {spec.generated_module}.

Print Assumptions {spec.generated_module}.extracted_guard_sufficient.
Print Assumptions {spec.generated_module}.extracted_refinement.
Print Assumptions {spec.generated_module}.extracted_deopt_preservation.
Print Assumptions
  {spec.generated_module}.extracted_conditional_contextual_refinement.
Print Assumptions {spec.generated_module}.extracted_dispatch_matches_generic.
'''


def _generate_direct_subscript_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    """Generate a direct NB_SUBSCR proof without opcode-name dispatch."""

    if rule.family != "BINARY_OP" or rule.deopt.target != "BINARY_OP":
        raise CodegenError("direct subscript changed family/deopt target")
    predicate_signature = tuple(guard.predicate for guard in rule.guards)
    candidates = tuple(
        spec
        for spec in SUBSCRIPT_TEMPLATE_BACKENDS
        if predicate_signature
        == tuple(expected[1] for expected in spec.expected_guards)
        and len(rule.fast_action.inputs) == len(spec.action_inputs)
        and len(rule.fast_action.outputs) == len(spec.action_outputs)
    )
    if len(candidates) != 1:
        raise CodegenError("subscript guards do not select one direct variant")
    spec = candidates[0]
    if (
        rule.fast_action.kind != "uop"
        or rule.fast_action.helper is not None
        or rule.fast_action.semantic_operation is not None
    ):
        raise CodegenError("direct subscript action changed")
    if rule.fast_action.trusted_contract != f"trusted:uop:{rule.fast_action.uop}":
        raise CodegenError("direct subscript contract changed")
    if len(rule.guards) != len(spec.expected_guards):
        raise CodegenError("direct subscript guard count changed")
    for guard, expected in zip(rule.guards, spec.expected_guards, strict=True):
        if guard.predicate != expected[1] or guard.stack_offsets != expected[2]:
            raise CodegenError("direct subscript guard shape changed")
    if (
        len(rule.fast_action.inputs) != len(spec.action_inputs)
        or len(rule.fast_action.outputs) != len(spec.action_outputs)
    ):
        raise CodegenError("direct subscript action arity changed")
    if sum(
        isinstance(part, UopPart) and part.name == rule.fast_action.uop
        for part in rule.parts
    ) != 1:
        raise CodegenError("subscript fast action is not a unique macro part")
    for fragment in spec.body_fragments:
        if fragment not in rule.fast_action.body:
            raise CodegenError(f"direct subscript lost action feature {fragment}")
    fast_effects = tuple(
        effect
        for effect in rule.runtime_effects
        if effect.uop == rule.fast_action.uop
    )
    if spec.models_python_exception:
        if tuple(
            (effect.primitive, effect.classification) for effect in fast_effects
        ) != (((spec.exception_primitive or "ERROR_NO_POP"), "python_exception"),):
            raise CodegenError("direct subscript Python exception edge changed")
    elif fast_effects or rule.runtime_effects:
        raise CodegenError("direct subscript gained a runtime effect")
    if tuple(rule.runtime_effects) != fast_effects:
        raise CodegenError("direct subscript gained a non-action runtime effect")
    part_names = tuple(part.name for part in rule.parts)
    modeled_effects = [
        f"{effect.classification}:{effect.primitive}" for effect in fast_effects
    ]
    return _render_binary_subscript(
        rule, spec, part_names, modeled_effects, generic_path_ir
    )


def _render_binary_subscr_getitem(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    if rule.family != "BINARY_OP" or rule.deopt.target != "BINARY_OP":
        raise CodegenError("BINARY_OP_SUBSCR_GETITEM changed family/deopt target")
    retained_parts = (
        "_RECORD_NOS",
        "unused/5",
        "_CHECK_PEP_523",
        "_BINARY_OP_SUBSCR_CHECK_FUNC",
        "_BINARY_OP_SUBSCR_INIT_CALL",
        "_PUSH_FRAME",
    )
    part_names = tuple(part.name for part in rule.parts)
    if part_names == retained_parts:
        first_guard_condition = "IS_PEP523_HOOKED ( tstate )"
        guard_exit_kinds = ("DEOPT_IF", "EXIT_IF", "EXIT_IF", "EXIT_IF", "EXIT_IF")
        action_inputs = ("nos", "tos")
    elif part_names == retained_parts[1:]:
        first_guard_condition = "tstate -> interp -> eval_frame"
        guard_exit_kinds = ("DEOPT_IF",) * 5
        action_inputs = ()
    else:
        raise CodegenError("BINARY_OP_SUBSCR_GETITEM macro expansion changed")
    expected_guards = (
        (
            "_CHECK_PEP_523",
            None,
            (),
            first_guard_condition,
            guard_exit_kinds[0],
        ),
        (
            "_BINARY_OP_SUBSCR_CHECK_FUNC",
            "PyType_HasFeature",
            (1,),
            "! PyType_HasFeature ( tp , Py_TPFLAGS_HEAPTYPE )",
            guard_exit_kinds[1],
        ),
        (
            "_BINARY_OP_SUBSCR_CHECK_FUNC",
            None,
            (1,),
            "getitem_o == NULL",
            guard_exit_kinds[2],
        ),
        (
            "_BINARY_OP_SUBSCR_CHECK_FUNC",
            None,
            (1,),
            "( ( PyFunctionObject * ) getitem_o ) -> func_version != cached_version",
            guard_exit_kinds[3],
        ),
        (
            "_BINARY_OP_SUBSCR_CHECK_FUNC",
            "_PyThreadState_HasStackSpace",
            (1,),
            "! _PyThreadState_HasStackSpace ( tstate , code -> co_framesize )",
            guard_exit_kinds[4],
        ),
    )
    actual_guards = tuple(
        (
            guard.uop,
            guard.predicate,
            guard.stack_offsets,
            guard.condition,
            guard.exit_kind,
        )
        for guard in rule.guards
    )
    if actual_guards != expected_guards:
        raise CodegenError("BINARY_OP_SUBSCR_GETITEM execution guards changed")
    action = rule.fast_action
    if (
        action.kind != "macro"
        or action.uop != f"macro:{rule.name}"
        or action.helper is not None
        or action.semantic_operation is not None
        or action.inputs != action_inputs
        or action.outputs != ()
        or action.trusted_contract
        != f"trusted:macro:{rule.name}"
    ):
        raise CodegenError("BINARY_OP_SUBSCR_GETITEM control-transfer action changed")
    for fragment in (
        "FT_ATOMIC_LOAD_PTR_ACQUIRE ( ht -> _spec_cache . getitem )",
        "FT_ATOMIC_LOAD_UINT32_RELAXED ( ht -> _spec_cache . getitem_version )",
        "assert ( PyFunction_Check ( getitem_o ) )",
        "assert ( code -> co_argcount == 2 )",
        "_PyFrame_PushUnchecked ( tstate , getitem , 2 , frame )",
        "localsplus [ 0 ] = container",
        "localsplus [ 1 ] = sub",
        "frame -> return_offset = INSTRUCTION_SIZE",
        "frame = tstate -> current_frame = temp",
    ):
        if fragment not in action.body:
            raise CodegenError(
                f"BINARY_OP_SUBSCR_GETITEM lost action evidence: {fragment}"
            )
    try:
        analyze_frame_stack_sync(action.body)
    except FrameStackSyncError as error:
        raise CodegenError(
            "BINARY_OP_SUBSCR_GETITEM lost frame-stack synchronization"
        ) from error
    if rule.runtime_effects:
        raise CodegenError("BINARY_OP_SUBSCR_GETITEM gained a runtime effect")

    generic_definition = '''  Definition extracted_generic (input : InstalledInput) : Outcome :=
    generic_binary_subscr_getitem (extracted_state input).'''
    refinement_proof = '''intros input Hguard.
    apply getitem_refinement.
    - apply source_runtime_cache_sound.
    - exact Hguard.'''
    dispatch_definition = '''  Definition extracted_dispatch (input : InstalledInput) : Outcome :=
    dispatch_getitem (extracted_state input).'''
    conditional_proof = '''intros input.
    apply dispatch_getitem_matches_generic.
    apply source_runtime_cache_sound.'''
    final_statement = '''    forall input,
      extracted_dispatch input =
      generic_binary_subscr_getitem (installed_state input).'''
    final_proof = '''intros input.
    exact (extracted_conditional_contextual_refinement input).'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation != "subscript"
            or generic_path_ir.value_domain != "cache-version-frame-entry"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError("guard-directed hybrid getitem path disagrees")
        generic_definition = f'''  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic (input : InstalledInput) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_binary_subscr_getitem (extracted_state input).'''
        refinement_proof = '''intros input Hguard.
    unfold contextual_refinement, extracted_generic.
    rewrite Hguard. reflexivity.'''
        dispatch_definition = '''  Definition extracted_dispatch (input : InstalledInput) : Outcome :=
    CPythonSpecialization.dispatch extracted_semantics input.'''
        conditional_proof = '''intros input.
    exact (CPythonSpecialization.conditional_contextual_refinement
      extracted_semantics extracted_proof_obligations input).'''
        final_statement = '''    forall input,
      extracted_dispatch input =
      generic_binary_subscr_getitem (installed_state input).'''
        final_proof = '''intros input.
    rewrite extracted_conditional_contextual_refinement.
    unfold extracted_generic.
    destruct (extracted_guard input) eqn:Hguard.
    - unfold extracted_specialized.
      apply getitem_refinement.
      + apply source_runtime_cache_sound.
      + exact Hguard.
    - reflexivity.'''

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_subscr Require Import SubscriptGetitem.
From CRIS.cpython_subscr.generated Require Import
  SubscriptGetitemConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module BinaryOpSubscrGetitemExtracted.
  Import CPythonSubscriptGetitem SubscriptGetitemConstructionExtracted.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition part_names : list string := {_string_list(list(part_names))}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_predicates : list (option string) :=
    [{'; '.join('None' if guard.predicate is None else f'Some {_rocq_string(guard.predicate)}' for guard in rule.guards)}].
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition guard_stack_offsets : list (list nat) :=
    {_nat_lists(tuple(guard.stack_offsets for guard in rule.guards))}.
  Definition fast_inputs : list string :=
    {_string_list(list(action.inputs))}.
  Definition fast_outputs : list string :=
    {_string_list(list(action.outputs))}.
  Definition required_frame_contract : string :=
    {_rocq_string(action.trusted_contract)}.
  Definition required_hybrid_contract : string :=
    "per-type-getitem-cache-provenance+type/function-invalidation".

  Definition extracted_state (input : InstalledInput) : State :=
    installed_state input.
  Definition extracted_guard (input : InstalledInput) : bool :=
    guard_getitem (extracted_state input).
  Definition extracted_specialized (input : InstalledInput) : Outcome :=
    specialized_getitem (extracted_state input).
{generic_definition}
  Definition extracted_deopt (input : InstalledInput) : InstalledInput := input.
  Definition extracted_fast_path_precondition (input : InstalledInput) : Prop :=
    fast_path_precondition (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard.
    apply getitem_guard_sufficient.
    exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input)
        (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := InstalledInput;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

{dispatch_definition}

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    {conditional_proof}
  Qed.

  Theorem extracted_dispatch_matches_generic :
{final_statement}
  Proof.
    {final_proof}
  Qed.
End BinaryOpSubscrGetitemExtracted.

Print Assumptions BinaryOpSubscrGetitemExtracted.extracted_guard_sufficient.
Print Assumptions BinaryOpSubscrGetitemExtracted.extracted_refinement.
Print Assumptions BinaryOpSubscrGetitemExtracted.extracted_deopt_preservation.
Print Assumptions
  BinaryOpSubscrGetitemExtracted.extracted_conditional_contextual_refinement.
Print Assumptions
  BinaryOpSubscrGetitemExtracted.extracted_dispatch_matches_generic.
'''


def _generate_binary_subscr_getitem(rule: SpecializationRule) -> str:
    if rule.name != "BINARY_OP_SUBSCR_GETITEM":
        raise CodegenError("wrong opcode for GETITEM backend")
    return _render_binary_subscr_getitem(rule)


def _generate_hybrid_getitem_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    return _render_binary_subscr_getitem(rule, generic_path_ir)


@dataclass(frozen=True)
class ExactCallBackendSpec:
    module_name: str
    guard_name: str
    specialized_name: str
    precondition_name: str
    guard_theorem: str
    refinement_theorem: str
    deopt_theorem: str
    cache_uop: str
    action_inputs: tuple[str, ...]
    parts: tuple[str, ...]
    guards: tuple[
        tuple[str, str, tuple[int, ...], tuple[str, ...]], ...
    ]
    runtime_effects: tuple[tuple[str, str, str | None, str], ...]
    frame_body_fragments: tuple[str, ...]
    extra_body_fragments: tuple[str, ...]


_EXACT_CALL_SHARED_GUARDS = (
    (
        "_CHECK_FUNCTION_VERSION",
        "! PyFunction_Check ( callable_o )",
        (2,),
        ("oparg + 1",),
    ),
    (
        "_CHECK_FUNCTION_VERSION",
        "func -> func_version != func_version",
        (2,),
        ("oparg + 1",),
    ),
    (
        "_CHECK_FUNCTION_EXACT_ARGS",
        "code -> co_argcount != oparg + "
        "( ! PyStackRef_IsNull ( self_or_null ) )",
        (2, 1),
        ("oparg + 1", "oparg"),
    ),
    (
        "_CHECK_STACK_SPACE",
        "! _PyThreadState_HasStackSpace "
        "( tstate , code -> co_framesize )",
        (2,),
        ("oparg + 1",),
    ),
    (
        "_CHECK_RECURSION_REMAINING",
        "tstate -> py_recursion_remaining <= 1",
        (),
        (),
    ),
)


_EXACT_CALL_FRAME_FRAGMENTS = (
    "_PyFrame_PushUnchecked "
    "( tstate , callable , oparg + has_self , frame )",
    "pushed_frame -> localsplus [ 0 ] = self_or_null",
    "first_non_self_local [ i ] = args [ i ]",
)

_GENERAL_CALL_FRAME_FRAGMENTS = (
    "_PyEvalFramePushAndInit ( tstate , callable , locals , args , "
    "total_args , NULL , frame )",
    "if ( temp == NULL ) { ERROR_NO_POP ( ) ; }",
    "code_flags & CO_OPTIMIZED ? NULL",
)

_CALL_SHARED_FRAME_FRAGMENTS = (
    "frame -> return_offset = ( uint16_t ) "
    "( next_instr - this_instr )",
    "frame = tstate -> current_frame = temp",
    "tstate -> py_recursion_remaining --",
    "LOAD_IP ( 0 )",
)


EXACT_CALL_BACKENDS: dict[str, ExactCallBackendSpec] = {
    "CALL_PY_EXACT_ARGS": ExactCallBackendSpec(
        module_name="CallPyExactArgsExtracted",
        guard_name="guard_call_py_exact_args",
        specialized_name="specialized_call_py_exact_args",
        precondition_name="fast_path_precondition",
        guard_theorem="call_py_exact_args_guard_sufficient",
        refinement_theorem="call_py_exact_args_refinement",
        deopt_theorem="call_py_exact_args_deopt_preservation",
        cache_uop="_CHECK_FUNCTION_VERSION",
        action_inputs=("func", "self", "args"),
        parts=(
            "_RECORD_CALLABLE", "unused/1", "_CHECK_PEP_523",
            "_CHECK_FUNCTION_VERSION", "_CHECK_FUNCTION_EXACT_ARGS",
            "_CHECK_STACK_SPACE", "_CHECK_RECURSION_REMAINING",
            "_INIT_CALL_PY_EXACT_ARGS", "_SAVE_RETURN_OFFSET", "_PUSH_FRAME",
        ),
        guards=(("_CHECK_PEP_523", "IS_PEP523_HOOKED ( tstate )", (), ()),)
        + _EXACT_CALL_SHARED_GUARDS,
        runtime_effects=(),
        frame_body_fragments=_EXACT_CALL_FRAME_FRAGMENTS,
        extra_body_fragments=(),
    ),
    "CALL_BOUND_METHOD_EXACT_ARGS": ExactCallBackendSpec(
        module_name="CallBoundMethodExactArgsExtracted",
        guard_name="guard_call_bound_method_exact_args",
        specialized_name="specialized_call_bound_method_exact_args",
        precondition_name="bound_method_fast_path_precondition",
        guard_theorem="call_bound_method_exact_args_guard_sufficient",
        refinement_theorem="call_bound_method_exact_args_refinement",
        deopt_theorem="call_bound_method_exact_args_deopt_preservation",
        cache_uop="_CHECK_FUNCTION_VERSION",
        action_inputs=("callable", "self", "args"),
        parts=(
            "_RECORD_BOUND_METHOD", "unused/1", "_CHECK_PEP_523",
            "_CHECK_CALL_BOUND_METHOD_EXACT_ARGS",
            "_INIT_CALL_BOUND_METHOD_EXACT_ARGS", "flush",
            "_CHECK_FUNCTION_VERSION", "_CHECK_FUNCTION_EXACT_ARGS",
            "_CHECK_STACK_SPACE", "_CHECK_RECURSION_REMAINING",
            "_INIT_CALL_PY_EXACT_ARGS", "_SAVE_RETURN_OFFSET", "_PUSH_FRAME",
        ),
        guards=(
            ("_CHECK_PEP_523", "IS_PEP523_HOOKED ( tstate )", (), ()),
            (
                "_CHECK_CALL_BOUND_METHOD_EXACT_ARGS",
                "! PyStackRef_IsNull ( null )",
                (2, 1),
                ("oparg + 1", "oparg"),
            ),
            (
                "_CHECK_CALL_BOUND_METHOD_EXACT_ARGS",
                "Py_TYPE ( PyStackRef_AsPyObjectBorrow ( callable ) ) "
                "!= & PyMethod_Type",
                (2, 1),
                ("oparg + 1", "oparg"),
            ),
        ) + _EXACT_CALL_SHARED_GUARDS,
        runtime_effects=(),
        frame_body_fragments=_EXACT_CALL_FRAME_FRAGMENTS,
        extra_body_fragments=(
            "( ( PyMethodObject * ) callable_o ) -> im_self",
            "( ( PyMethodObject * ) callable_o ) -> im_func",
            "PyStackRef_CLOSE ( temp )",
        ),
    ),
    "CALL_PY_GENERAL": ExactCallBackendSpec(
        module_name="CallPyGeneralExtracted",
        guard_name="guard_call_py_general",
        specialized_name="specialized_call_py_general",
        precondition_name="py_general_fast_path_precondition",
        guard_theorem="call_py_general_guard_sufficient",
        refinement_theorem="call_py_general_refinement",
        deopt_theorem="call_py_general_deopt_preservation",
        cache_uop="_CHECK_FUNCTION_VERSION",
        action_inputs=("func", "self", "args"),
        parts=(
            "_RECORD_CALLABLE", "unused/1", "_CHECK_PEP_523",
            "_CHECK_FUNCTION_VERSION", "_CHECK_RECURSION_REMAINING",
            "_PY_FRAME_GENERAL", "_SAVE_RETURN_OFFSET", "_PUSH_FRAME",
        ),
        guards=(
            ("_CHECK_PEP_523", "IS_PEP523_HOOKED ( tstate )", (), ()),
            (
                "_CHECK_FUNCTION_VERSION",
                "! PyFunction_Check ( callable_o )",
                (2,),
                ("oparg + 1",),
            ),
            (
                "_CHECK_FUNCTION_VERSION",
                "func -> func_version != func_version",
                (2,),
                ("oparg + 1",),
            ),
            (
                "_CHECK_RECURSION_REMAINING",
                "tstate -> py_recursion_remaining <= 1",
                (),
                (),
            ),
        ),
        runtime_effects=(
            ("_PY_FRAME_GENERAL", "ERROR_NO_POP", None, "python_exception"),
        ),
        frame_body_fragments=_GENERAL_CALL_FRAME_FRAGMENTS,
        extra_body_fragments=(),
    ),
    "CALL_BOUND_METHOD_GENERAL": ExactCallBackendSpec(
        module_name="CallBoundMethodGeneralExtracted",
        guard_name="guard_call_bound_method_general",
        specialized_name="specialized_call_bound_method_general",
        precondition_name="bound_method_general_fast_path_precondition",
        guard_theorem="call_bound_method_general_guard_sufficient",
        refinement_theorem="call_bound_method_general_refinement",
        deopt_theorem="call_bound_method_general_deopt_preservation",
        cache_uop="_CHECK_METHOD_VERSION",
        action_inputs=("callable", "self", "args"),
        parts=(
            "_RECORD_BOUND_METHOD", "unused/1", "_CHECK_PEP_523",
            "_CHECK_METHOD_VERSION", "_EXPAND_METHOD", "flush",
            "_CHECK_RECURSION_REMAINING", "_PY_FRAME_GENERAL",
            "_SAVE_RETURN_OFFSET", "_PUSH_FRAME",
        ),
        guards=(
            ("_CHECK_PEP_523", "IS_PEP523_HOOKED ( tstate )", (), ()),
            (
                "_CHECK_METHOD_VERSION",
                "Py_TYPE ( callable_o ) != & PyMethod_Type",
                (2, 1),
                ("oparg + 1", "oparg"),
            ),
            (
                "_CHECK_METHOD_VERSION",
                "! PyFunction_Check ( func )",
                (2, 1),
                ("oparg + 1", "oparg"),
            ),
            (
                "_CHECK_METHOD_VERSION",
                "( ( PyFunctionObject * ) func ) -> func_version "
                "!= func_version",
                (2, 1),
                ("oparg + 1", "oparg"),
            ),
            (
                "_CHECK_METHOD_VERSION",
                "! PyStackRef_IsNull ( null )",
                (2, 1),
                ("oparg + 1", "oparg"),
            ),
            (
                "_CHECK_RECURSION_REMAINING",
                "tstate -> py_recursion_remaining <= 1",
                (),
                (),
            ),
        ),
        runtime_effects=(
            ("_PY_FRAME_GENERAL", "ERROR_NO_POP", None, "python_exception"),
        ),
        frame_body_fragments=_GENERAL_CALL_FRAME_FRAGMENTS,
        extra_body_fragments=(
            "( ( PyMethodObject * ) callable_o ) -> im_self",
            "( ( PyMethodObject * ) callable_o ) -> im_func",
            "PyStackRef_CLOSE ( temp )",
        ),
    ),
}


def _implicit_stack_call_backend(
    spec: ExactCallBackendSpec,
) -> ExactCallBackendSpec:
    """Describe the pre-record-uop CALL macro boundary used by CPython 3.14."""

    return replace(
        spec,
        action_inputs=(),
        parts=spec.parts[1:],
        guards=(
            (
                spec.guards[0][0],
                "tstate -> interp -> eval_frame",
                spec.guards[0][2],
                spec.guards[0][3],
            ),
            *spec.guards[1:],
        ),
        frame_body_fragments=tuple(
            fragment.replace("pushed_frame", "new_frame")
            for fragment in spec.frame_body_fragments
        ),
    )


IMPLICIT_STACK_EXACT_CALL_BACKENDS = tuple(
    _implicit_stack_call_backend(spec)
    for spec in EXACT_CALL_BACKENDS.values()
)
ALL_EXACT_CALL_BACKENDS = (
    *EXACT_CALL_BACKENDS.values(),
    *IMPLICIT_STACK_EXACT_CALL_BACKENDS,
)


def _render_call_rule_cris_bridge(adapter_module: str) -> str:
    """Generate a rule-local CRIS context instead of a family-wide bundle."""

    proof_module = f"{adapter_module}CRISProof"
    return f'''
From CRIS.common Require Import CRIS.

Module {proof_module}.
  Definition Input : Type :=
    CPythonSpecialization.State {adapter_module}.extracted_semantics.
  Definition Output : Type :=
    CPythonSpecialization.Outcome {adapter_module}.extracted_semantics.
  Definition dispatch_sig :=
    fnsig "CPython.specialization.rule-local.dispatch" (fntyp Input Output).

  Module Generic. Section Generic.
    Context `{{!crisG Γ Σ α β τ _S _I}}.
    Definition scopes : list string := [].
    Definition run (input : Input) : itree crisE Output :=
      Ret ({adapter_module}.extracted_generic input).
    Definition fnsems : fnsemmap :=
      {{[fid dispatch_sig #
        (msk_scp scopes msk_true, (None, cfunU dispatch_sig run))]}}.
    Program Definition smod : SMod.t := {{|
      SMod.scopes := scopes;
      SMod.fnsems := fnsems;
      SMod.initial_st := ∅;
    |}}.
    Solve All Obligations with mod_tac.
    Definition t : Mod.t := SMod.to_mod ∅ smod.
  End Generic. End Generic.

  Module Specialized. Section Specialized.
    Context `{{!crisG Γ Σ α β τ _S _I}}.
    Definition scopes : list string := [].
    Definition run (input : Input) : itree crisE Output :=
      Ret ({adapter_module}.extracted_dispatch input).
    Definition fnsems : fnsemmap :=
      {{[fid dispatch_sig #
        (msk_scp scopes msk_true, (None, cfunU dispatch_sig run))]}}.
    Program Definition smod : SMod.t := {{|
      SMod.scopes := scopes;
      SMod.fnsems := fnsems;
      SMod.initial_st := ∅;
    |}}.
    Solve All Obligations with mod_tac.
    Definition t : Mod.t := SMod.to_mod ∅ smod.
  End Specialized. End Specialized.

  Section Proof.
  Context `{{!crisG Γ Σ α β τ _S _I}}.
  Local Notation GMod := Generic.t.
  Local Notation SMod := Specialized.t.
  Local Definition IstFull :=
    IstProd (IstSB GMod.(Mod.scopes) IstTrue) IstEq.

  Lemma simF :
    ⊢ ISim.sim_fun open GMod SMod IstFull (fid dispatch_sig).
  Proof.
    cStartFunSim.
    unfold Generic.run, Specialized.run.
    destruct Any.downcast; cStepsS; des_ifs.
    cStepsS. cStepsT.
    rewrite {adapter_module}.extracted_conditional_contextual_refinement.
    cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open GMod SMod IstFull.
  Proof.
    cStartModSim.
    try (unfold GMod, Generic.t, SMod.to_mod, Generic.smod,
        Generic.fnsems; mod_tac).
    - iIntros "_". unfold IstFull, IstProd. repeat (iExists ∅). ss.
    - iApply simF.
  Qed.

  Theorem rule_local_ctx_refines : ⊢ ctx_refines SMod GMod.
  Proof. iApply main_adequacy; iApply sim. Qed.
  End Proof.
End {proof_module}.

Print Assumptions {proof_module}.rule_local_ctx_refines.
'''


def _render_python_call(
    rule: SpecializationRule,
    spec: ExactCallBackendSpec,
    *,
    name_independent: bool,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    target = rule.name
    if rule.family != "CALL" or rule.deopt.target != "CALL":
        raise CodegenError(f"{target} family/deopt changed")
    actual_parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    if (
        (not name_independent and actual_parts != spec.parts)
        or (name_independent and len(actual_parts) != len(spec.parts))
    ):
        raise CodegenError(f"{target} expanded macro changed")
    actual_guards = tuple(
        (
            guard.uop,
            guard.condition,
            guard.stack_offsets,
            guard.stack_offset_expressions,
        )
        for guard in rule.guards
    )
    if (
        (not name_independent and actual_guards != spec.guards)
        or (
            name_independent
            and tuple(item[1:] for item in actual_guards)
            != tuple(item[1:] for item in spec.guards)
        )
    ):
        raise CodegenError(f"{target} execution guards changed")
    if any(
        exit_condition.classification != "specialization_guard"
        for exit_condition in rule.exits
    ):
        raise CodegenError(f"{target} exit classification changed")
    actual_runtime_effects = tuple(
        (
            effect.uop,
            effect.primitive,
            effect.condition,
            effect.classification,
        )
        for effect in rule.runtime_effects
    )
    if (
        (not name_independent and actual_runtime_effects != spec.runtime_effects)
        or (
            name_independent
            and tuple(item[1:] for item in actual_runtime_effects)
            != tuple(item[1:] for item in spec.runtime_effects)
        )
    ):
        raise CodegenError(f"{target} runtime effects changed")

    cache_parts = [
        part
        for part in rule.parts
        if isinstance(part, UopPart)
        and (
            (not name_independent and part.name == spec.cache_uop)
            or (
                name_independent
                and tuple((entry.name, entry.size) for entry in part.caches)
                == (("func_version", 2),)
            )
        )
    ]
    if len(cache_parts) != 1 or tuple(
        (entry.name, entry.size) for entry in cache_parts[0].caches
    ) != (("func_version", 2),):
        raise CodegenError(f"{target} function-version cache changed")

    action = rule.fast_action
    if (
        action.kind != "macro"
        or (
            not name_independent
            and action.uop != f"macro:{target}"
        )
        or (
            name_independent
            and not action.uop.startswith("macro:")
        )
        or (
            not name_independent
            and action.inputs != spec.action_inputs
        )
        or (name_independent and len(action.inputs) != len(spec.action_inputs))
        or action.outputs != ()
        or action.trusted_contract
        != f"trusted:macro:{action.uop.removeprefix('macro:')}"
    ):
        raise CodegenError(f"{target} frame action changed")
    for fragment in (
        spec.frame_body_fragments
        + _CALL_SHARED_FRAME_FRAGMENTS
        + spec.extra_body_fragments
    ):
        if fragment not in action.body:
            raise CodegenError(f"{target} lost frame evidence: {fragment}")

    dispatch_name = spec.specialized_name.replace("specialized_", "dispatch_")
    dispatch_theorem = f"{dispatch_name}_matches_generic"

    generic_definition = '''  Definition extracted_generic (input : InstalledInput) : Outcome :=
    generic_call (extracted_state input).'''
    refinement_proof = f'''intros input Hguard.
    apply {spec.refinement_theorem}.
    - apply source_runtime_call_sound.
    - exact Hguard.'''
    conditional_proof = f'''intros input.
    apply {dispatch_theorem}.
    apply source_runtime_call_sound.'''
    dispatch_rhs = "generic_call (installed_state input)"
    dispatch_proof = '''intros input.
    exact (extracted_conditional_contextual_refinement input).'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation
            != "python-call-with-frame-and-exception-effects"
            or generic_path_ir.value_domain
            != "python-function-version-frame-entry"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed Python CALL path disagrees with the source action"
            )
        generic_definition = f'''  (** Generic CALL, function-version
      invalidation, installer/cache joins, and frame action are SourceEffect-bound. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic (input : InstalledInput) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_call (extracted_state input).'''
        refinement_proof = (
            "intros input Hguard. unfold extracted_generic. "
            "rewrite Hguard. reflexivity."
        )
        conditional_proof = f'''intros input.
    unfold extracted_dispatch, {dispatch_name}, extracted_generic,
      extracted_guard, extracted_specialized.
    destruct ({spec.guard_name} (extracted_state input)); reflexivity.'''
        dispatch_proof = f'''intros input.
    rewrite extracted_conditional_contextual_refinement.
    unfold extracted_generic.
    destruct (extracted_guard input) eqn:Hguard.
    - unfold extracted_specialized.
      apply {spec.refinement_theorem}.
      + apply source_runtime_call_sound.
      + exact Hguard.
    - reflexivity.'''

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import CallPyExactArgs.
From CRIS.cpython_call.generated Require Import
  CallPythonFrameConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module {spec.module_name}.
  Import CPythonCallPyExactArgs CallPythonFrameConstructionExtracted.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list(list(actual_parts))}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition guard_logical_slot_offsets : list (list nat) :=
    {_nat_lists(tuple(guard.stack_offsets for guard in rule.guards))}.
  Definition guard_physical_offset_expressions : list (list string) :=
    {_string_lists(tuple(guard.stack_offset_expressions for guard in rule.guards))}.
  Definition cache_name : string := "func_version".
  Definition cache_size : nat := 2.
  Definition required_frame_contract : string :=
    {_rocq_string(action.trusted_contract)}.
  Definition runtime_effects : list string :=
    {_string_list([
        f"{effect.uop}:{effect.primitive}:{effect.classification}"
        for effect in rule.runtime_effects
    ])}.
  Definition required_hybrid_contract : string :=
    "function-version-invalidation+default-vectorcall+frame-equivalence".

  Definition extracted_state (input : InstalledInput) : State :=
    installed_state input.
  Definition extracted_guard (input : InstalledInput) : bool :=
    {spec.guard_name} (extracted_state input).
  Definition extracted_specialized (input : InstalledInput) : Outcome :=
    {spec.specialized_name} (extracted_state input).
{generic_definition}
  Definition extracted_deopt (input : InstalledInput) : InstalledInput := input.
  Definition extracted_fast_path_precondition
      (input : InstalledInput) : Prop :=
    {spec.precondition_name} (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard.
    apply {spec.guard_theorem}.
    exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input)
        (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := InstalledInput;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch (input : InstalledInput) : Outcome :=
    {dispatch_name} (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    {conditional_proof}
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      extracted_dispatch input = {dispatch_rhs}.
  Proof.
    {dispatch_proof}
  Qed.
End {spec.module_name}.

Print Assumptions {spec.module_name}.extracted_guard_sufficient.
Print Assumptions {spec.module_name}.extracted_refinement.
Print Assumptions {spec.module_name}.extracted_deopt_preservation.
Print Assumptions
  {spec.module_name}.extracted_conditional_contextual_refinement.
Print Assumptions {spec.module_name}.extracted_dispatch_matches_generic.
''' + _render_call_rule_cris_bridge(spec.module_name)


def _generate_python_call(rule: SpecializationRule) -> str:
    try:
        spec = EXACT_CALL_BACKENDS[rule.name]
    except KeyError as error:
        raise CodegenError(
            f"unexpected Python-call target: {rule.name}"
        ) from error
    return _render_python_call(rule, spec, name_independent=False)


def _generate_python_call_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    """Select Python function frame semantics from extracted structure."""

    candidates = tuple(
        spec
        for spec in ALL_EXACT_CALL_BACKENDS
        if len(spec.guards) == len(rule.guards)
        and len(spec.parts) == len(rule.parts)
        and (
            bool(spec.extra_body_fragments)
            is ("-> im_self" in rule.fast_action.body)
        )
        and (
            bool(spec.runtime_effects)
            is bool(rule.runtime_effects)
        )
    )
    if len(candidates) != 1:
        raise CodegenError(
            "Python-call structure does not select one Rocq variant"
        )
    return _render_python_call(
        rule,
        candidates[0],
        name_independent=True,
        generic_path_ir=generic_path_ir,
    )


def _generate_call_builtin_fast(
    rule: SpecializationRule,
    *,
    structural: bool = False,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    specs = {
        "CALL_BUILTIN_FAST": (
            "CallBuiltinFastExtracted",
            "BuiltinFast",
            "_GUARD_CALLABLE_BUILTIN_FAST",
            "_CALL_BUILTIN_FAST",
            "METH_FASTCALL",
            "_Py_BuiltinCallFast_StackRef",
        ),
        "CALL_BUILTIN_FAST_WITH_KEYWORDS": (
            "CallBuiltinFastWithKeywordsExtracted",
            "BuiltinFastWithKeywords",
            "_GUARD_CALLABLE_BUILTIN_FAST_WITH_KEYWORDS",
            "_CALL_BUILTIN_FAST_WITH_KEYWORDS",
            "( METH_FASTCALL | METH_KEYWORDS )",
            "_Py_BuiltinCallFastWithKeywords_StackRef",
        ),
    }
    if structural:
        body = rule.fast_action.body
        if "_Py_BuiltinCallFastWithKeywords_StackRef" in body:
            module_name = "CallBuiltinFastWithKeywordsExtracted"
            kind = "BuiltinFastWithKeywords"
            flags = "( METH_FASTCALL | METH_KEYWORDS )"
            helper = "_Py_BuiltinCallFastWithKeywords_StackRef"
            protocol = "retained-stackref-helper"
        elif "_Py_BuiltinCallFast_StackRef" in body:
            module_name = "CallBuiltinFastExtracted"
            kind = "BuiltinFast"
            flags = "METH_FASTCALL"
            helper = "_Py_BuiltinCallFast_StackRef"
            protocol = "retained-stackref-helper"
        elif "_PyCFunctionFastWithKeywords_CAST" in body:
            module_name = "CallBuiltinFastWithKeywordsExtracted"
            kind = "BuiltinFastWithKeywords"
            flags = "( METH_FASTCALL | METH_KEYWORDS )"
            helper = "_PyCFunctionFastWithKeywords_CAST"
            protocol = "consuming-pyobject-array"
        elif "_PyCFunctionFast_CAST ( cfunc )" in body:
            module_name = "CallBuiltinFastExtracted"
            kind = "BuiltinFast"
            flags = "METH_FASTCALL"
            helper = "_PyCFunctionFast_CAST ( cfunc )"
            protocol = "consuming-pyobject-array"
        else:
            raise CodegenError(
                "builtin-fast CALL structure does not select one helper variant"
            )
        if len(rule.guards) != 2:
            raise CodegenError("builtin-fast CALL guard arity changed")
        guard_uop = rule.guards[0].uop
        action_uop = rule.fast_action.uop
    else:
        try:
            (
                module_name,
                kind,
                guard_uop,
                action_uop,
                flags,
                helper,
            ) = specs[rule.name]
        except KeyError as error:
            raise CodegenError(
                "wrong opcode for builtin-fast CALL backend"
            ) from error
        protocol = "retained-stackref-helper"
    target = rule.name
    expected_parts = (
        (
            "_RECORD_CALLABLE",
            "unused/1",
            "unused/2",
            guard_uop,
            action_uop,
            "_POP_TOP_OPARG",
            "_POP_TOP",
            "_CHECK_PERIODIC_AT_END",
        )
        if protocol == "retained-stackref-helper"
        else (
            "unused/1",
            "unused/2",
            action_uop,
            "_CHECK_PERIODIC",
        )
    )
    if (
        rule.family != "CALL"
        or rule.deopt.target != "CALL"
        or (not structural and rule.name not in specs)
    ):
        raise CodegenError(f"{target} identity/family/deopt changed")
    actual_parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    if not structural and actual_parts != expected_parts:
        raise CodegenError(f"{target} expanded macro changed")
    retained_structure_changed = (
        len(actual_parts) != 8
        or actual_parts[3] != guard_uop
        or actual_parts[4] != action_uop
        or any(guard.uop != guard_uop for guard in rule.guards)
        or len(rule.runtime_effects) != 2
        or rule.runtime_effects[0].uop != action_uop
        or rule.runtime_effects[1].uop != actual_parts[7]
    )
    consuming_structure_changed = (
        len(actual_parts) != 4
        or actual_parts[2] != action_uop
        or any(guard.uop != action_uop for guard in rule.guards)
        or len(rule.runtime_effects) != 3
        or any(effect.uop != action_uop for effect in rule.runtime_effects[:2])
        or rule.runtime_effects[2].uop != actual_parts[3]
    )
    if structural and (
        retained_structure_changed
        if protocol == "retained-stackref-helper"
        else consuming_structure_changed
    ):
        raise CodegenError(f"{target} structural macro binding changed")
    guard_offsets = (
        (2,) if protocol == "retained-stackref-helper" else (2, 1, 0)
    )
    guard_physical_offsets = (
        ("oparg + 1",)
        if protocol == "retained-stackref-helper"
        else ("oparg + 1", "oparg", "0")
    )
    expected_guards = (
        (
            guard_uop if protocol == "retained-stackref-helper" else action_uop,
            "! PyCFunction_CheckExact ( callable_o )",
            guard_offsets,
            guard_physical_offsets,
        ),
        (
            guard_uop if protocol == "retained-stackref-helper" else action_uop,
            f"PyCFunction_GET_FLAGS ( callable_o ) != {flags}",
            guard_offsets,
            guard_physical_offsets,
        ),
    )
    actual_guards = tuple(
        (
            guard.uop,
            guard.condition,
            guard.stack_offsets,
            guard.stack_offset_expressions,
        )
        for guard in rule.guards
    )
    structural_guards = tuple(
        (condition, offsets, physical)
        for _, condition, offsets, physical in actual_guards
    )
    expected_structural_guards = tuple(
        (condition, offsets, physical)
        for _, condition, offsets, physical in expected_guards
    )
    if (
        actual_guards != expected_guards
        if not structural
        else structural_guards != expected_structural_guards
    ):
        raise CodegenError(f"{target} execution guards changed")
    if any(
        exit_condition.classification != "specialization_guard"
        for exit_condition in rule.exits
    ):
        raise CodegenError(f"{target} exit classification changed")
    expected_effects = (
        (
            (action_uop, "ERROR_NO_POP", None, "python_exception"),
            (
                "_CHECK_PERIODIC_AT_END",
                "ERROR_IF",
                "err != 0",
                "python_exception",
            ),
        )
        if protocol == "retained-stackref-helper"
        else (
            (action_uop, "ERROR_IF", "true", "python_exception"),
            (action_uop, "ERROR_IF", "res_o == NULL", "python_exception"),
            (
                "_CHECK_PERIODIC",
                "ERROR_IF",
                "err != 0",
                "python_exception",
            ),
        )
    )
    actual_effects = tuple(
        (
            effect.uop,
            effect.primitive,
            effect.condition,
            effect.classification,
        )
        for effect in rule.runtime_effects
    )
    structural_effects = tuple(
        (primitive, condition, classification)
        for _, primitive, condition, classification in actual_effects
    )
    expected_structural_effects = tuple(
        (primitive, condition, classification)
        for _, primitive, condition, classification in expected_effects
    )
    if (
        actual_effects != expected_effects
        if not structural
        else structural_effects != expected_structural_effects
    ):
        raise CodegenError(f"{target} runtime effects changed")
    action = rule.fast_action
    expected_outputs = (
        ("callable", "self_or_null", "args")
        if protocol == "retained-stackref-helper"
        else ("res",)
    )
    if (
        action.kind != "uop"
        or (not structural and action.uop != action_uop)
        or action.inputs != ("callable", "self_or_null", "args")
        or action.outputs != expected_outputs
        or action.trusted_contract != f"trusted:uop:{action_uop}"
    ):
        raise CodegenError(f"{target} direct-call action changed")
    required_fragments = (
        (
            "if ( ! PyStackRef_IsNull ( self_or_null ) )",
            "arguments --",
            "total_args ++",
            helper,
            "if ( res_o == NULL ) { ERROR_NO_POP ( ) ; }",
            "callable = PyStackRef_FromPyObjectSteal ( res_o )",
            "PyStackRef_CLOSE ( temp )",
        )
        if protocol == "retained-stackref-helper"
        else (
            "if ( ! PyStackRef_IsNull ( self_or_null ) )",
            "arguments --",
            "total_args ++",
            helper,
            "STACKREFS_TO_PYOBJECTS ( arguments , total_args , args_o )",
            "STACKREFS_TO_PYOBJECTS_CLEANUP ( args_o )",
            "DECREF_INPUTS ( )",
            "ERROR_IF ( res_o == NULL )",
            "res = PyStackRef_FromPyObjectSteal ( res_o )",
        )
    )
    for fragment in required_fragments:
        if fragment not in action.body:
            raise CodegenError(f"{target} lost action evidence: {fragment}")

    generic_definition = '''  Definition extracted_generic (input : BuiltinInstalledInput) : Outcome :=
    generic_builtin_call (extracted_state input).'''
    refinement_proof = '''intros input Hguard.
    apply builtin_refinement.
    - apply source_builtin_runtime_sound.
    - exact Hguard.'''
    conditional_proof = '''intros input.
    apply dispatch_builtin_matches_generic.
    apply source_builtin_runtime_sound.'''
    dispatch_rhs = "generic_builtin_call (installed_builtin_state input)"
    dispatch_proof = '''intros input.
    exact (extracted_conditional_contextual_refinement input).'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation
            != "exact-cfunction-direct-call-with-periodic-effects"
            or generic_path_ir.value_domain != "exact-cfunction-direct-call"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed builtin CALL path disagrees with the source action"
            )
        generic_definition = f'''  (** Generic call, C-function selector,
      periodic boundary, and direct action are SourceEffect-bound. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic (input : BuiltinInstalledInput) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_builtin_call (extracted_state input).'''
        refinement_proof = (
            "intros input Hguard. unfold extracted_generic. "
            "rewrite Hguard. reflexivity."
        )
        conditional_proof = '''intros input.
    unfold extracted_dispatch, dispatch_builtin, extracted_generic,
      extracted_guard, extracted_specialized.
    destruct (guard_builtin extracted_kind (extracted_state input)); reflexivity.'''
        dispatch_rhs = "extracted_generic input"
        dispatch_proof = "exact extracted_conditional_contextual_refinement."

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallBuiltinFast.
From CRIS.cpython_call.generated Require Import
  CallBuiltinFastConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module {module_name}.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallBuiltinFast CallBuiltinFastConstructionExtracted.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list(list(actual_parts))}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition guard_logical_slot_offsets : list (list nat) :=
    {_nat_lists(tuple(guard.stack_offsets for guard in rule.guards))}.
  Definition guard_physical_offset_expressions : list (list string) :=
    {_string_lists(tuple(guard.stack_offset_expressions for guard in rule.guards))}.
  Definition runtime_effects : list string :=
    {_string_list([
        f"{effect.uop}:{effect.primitive}:{effect.classification}"
        for effect in rule.runtime_effects
    ])}.
  Definition required_direct_call_contract : string :=
    {_rocq_string(action.trusted_contract)}.
  Definition required_hybrid_contract : string :=
    "exact-cfunction-direct-call-equivalence+shared-periodic-outcome".

  Definition extracted_kind : BuiltinKind := {kind}.
  Definition extracted_state (input : BuiltinInstalledInput) : BuiltinState :=
    installed_builtin_state input.
  Definition extracted_guard (input : BuiltinInstalledInput) : bool :=
    guard_builtin extracted_kind (extracted_state input).
  Definition extracted_specialized (input : BuiltinInstalledInput) : Outcome :=
    specialized_builtin extracted_kind (extracted_state input).
{generic_definition}
  Definition extracted_deopt (input : BuiltinInstalledInput) :
      BuiltinInstalledInput := input.
  Definition extracted_fast_path_precondition
      (input : BuiltinInstalledInput) : Prop :=
    builtin_fast_path_precondition extracted_kind (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard.
    apply builtin_guard_sufficient.
    exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input)
        (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := BuiltinInstalledInput;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch (input : BuiltinInstalledInput) : Outcome :=
    dispatch_builtin extracted_kind (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    {conditional_proof}
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      extracted_dispatch input = {dispatch_rhs}.
  Proof.
    {dispatch_proof}
  Qed.
End {module_name}.

Print Assumptions {module_name}.extracted_guard_sufficient.
Print Assumptions {module_name}.extracted_refinement.
Print Assumptions {module_name}.extracted_deopt_preservation.
Print Assumptions
  {module_name}.extracted_conditional_contextual_refinement.
Print Assumptions {module_name}.extracted_dispatch_matches_generic.
''' + _render_call_rule_cris_bridge(module_name)


def _generate_call_builtin_fast_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    return _generate_call_builtin_fast(
        rule,
        structural=True,
        generic_path_ir=generic_path_ir,
    )


def _generate_call_fixed_purpose(
    rule: SpecializationRule,
    *,
    structural: bool = False,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    specs = {
        "CALL_BUILTIN_O": (
            "CallBuiltinOExtracted",
            "CallBuiltinO",
            (
                "_RECORD_CALLABLE", "unused/1", "unused/2",
                "_GUARD_CALLABLE_BUILTIN_O", "_CHECK_RECURSION_LIMIT",
                "_CALL_BUILTIN_O", "_POP_TOP", "_POP_TOP",
                "_CHECK_PERIODIC_AT_END",
            ),
            (
                (
                    "_GUARD_CALLABLE_BUILTIN_O",
                    "! PyCFunction_CheckExact ( callable_o )",
                    (2, 1), ("oparg + 1", "oparg"),
                ),
                (
                    "_GUARD_CALLABLE_BUILTIN_O",
                    "PyCFunction_GET_FLAGS ( callable_o ) != METH_O",
                    (2, 1), ("oparg + 1", "oparg"),
                ),
                (
                    "_GUARD_CALLABLE_BUILTIN_O", "total_args != 1",
                    (2, 1), ("oparg + 1", "oparg"),
                ),
                (
                    "_CHECK_RECURSION_LIMIT",
                    "_Py_ReachedRecursionLimit ( tstate )", (), (),
                ),
            ),
            (
                (
                    "_CALL_BUILTIN_O", "ERROR_NO_POP", None,
                    "python_exception",
                ),
                (
                    "_CHECK_PERIODIC_AT_END", "ERROR_IF", "err != 0",
                    "python_exception",
                ),
            ),
            "_CALL_BUILTIN_O",
            ("callable", "self_or_null", "args"),
            ("res", "c", "s"),
            (
                "PyCFunction_GET_FUNCTION ( callable_o )",
                "_PyCFunction_TrampolineCall",
                "_Py_LeaveRecursiveCallTstate",
            ),
            "source-nonnull-cfunction+METH_O-direct-call-equivalence",
        ),
        "CALL_LEN": (
            "CallLenExtracted",
            "CallLen",
            (
                "unused/1", "unused/2", "_GUARD_NOS_NULL",
                "_GUARD_CALLABLE_LEN", "_CALL_LEN", "_POP_TOP",
                "_POP_TOP",
            ),
            (
                (
                    "_GUARD_NOS_NULL", "! PyStackRef_IsNull ( null )",
                    (1,), ("1",),
                ),
                (
                    "_GUARD_CALLABLE_LEN",
                    "callable_o != interp -> callable_cache . len",
                    (2,), ("2",),
                ),
            ),
            (
                ("_CALL_LEN", "ERROR_NO_POP", None, "python_exception"),
                ("_CALL_LEN", "ERROR_NO_POP", None, "python_exception"),
            ),
            "_CALL_LEN",
            ("callable", "null", "arg"),
            ("res", "a", "c"),
            ("PyObject_Length ( arg_o )", "PyLong_FromSsize_t ( len_i )"),
            "source-installed-arity+len-direct-call-equivalence",
        ),
    }
    if structural:
        candidates = tuple(
            spec
            for spec in specs.values()
            if all(fragment in rule.fast_action.body for fragment in spec[8])
        )
        if len(candidates) != 1:
            raise CodegenError(
                "fixed-purpose CALL structure does not select one action variant"
            )
        (
            module_name, kind, expected_parts, expected_guards,
            expected_effects, _, action_inputs, action_outputs,
            action_fragments, hybrid_contract,
        ) = candidates[0]
        action_uop = rule.fast_action.uop
    else:
        try:
            (
                module_name, kind, expected_parts, expected_guards,
                expected_effects, action_uop, action_inputs, action_outputs,
                action_fragments, hybrid_contract,
            ) = specs[rule.name]
        except KeyError as error:
            raise CodegenError(
                "wrong opcode for fixed-purpose CALL backend"
            ) from error
    target = rule.name
    if (
        rule.family != "CALL"
        or rule.deopt.target != "CALL"
        or (not structural and rule.name not in specs)
    ):
        raise CodegenError(f"{target} identity/family/deopt changed")
    actual_parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    if not structural and actual_parts != expected_parts:
        raise CodegenError(f"{target} expanded macro changed")
    if structural:
        consuming = rule.fast_action.outputs == ("res",)
        if kind == "CallBuiltinO":
            structural_parts_ok = (
                action_uop in actual_parts
                and len(rule.runtime_effects) == 2
                and (
                    consuming
                    and len(actual_parts) == 4
                    and actual_parts[:2] == ("unused/1", "unused/2")
                    and actual_parts[2] == action_uop
                    and all(guard.uop == action_uop for guard in rule.guards)
                    and rule.runtime_effects[0].uop == action_uop
                    and rule.runtime_effects[1].uop == actual_parts[-1]
                    or not consuming
                    and len(actual_parts) == 9
                    and actual_parts[1:3] == ("unused/1", "unused/2")
                    and all(guard.uop == actual_parts[3] for guard in rule.guards[:3])
                    and rule.guards[3].uop == actual_parts[4]
                    and action_uop == actual_parts[5]
                    and rule.runtime_effects[0].uop == action_uop
                    and rule.runtime_effects[1].uop == actual_parts[8]
                )
            )
        else:
            structural_parts_ok = (
                len(actual_parts) in {5, 7}
                and actual_parts[:2] == ("unused/1", "unused/2")
                and rule.guards[0].uop == actual_parts[2]
                and rule.guards[1].uop == actual_parts[3]
                and action_uop == actual_parts[4]
                and len(rule.runtime_effects) == 2
                and all(effect.uop == action_uop for effect in rule.runtime_effects)
                and ((consuming and len(actual_parts) == 5)
                     or (not consuming and len(actual_parts) == 7))
            )
        if not structural_parts_ok:
            raise CodegenError(f"{target} structural macro binding changed")
    actual_guards = tuple(
        (
            guard.uop, guard.condition, guard.stack_offsets,
            guard.stack_offset_expressions,
        )
        for guard in rule.guards
    )
    structural_guards = tuple(
        (condition, offsets, physical)
        for _, condition, offsets, physical in actual_guards
    )
    expected_structural_guards = tuple(
        (condition, offsets, physical)
        for _, condition, offsets, physical in expected_guards
    )
    if structural and rule.fast_action.outputs == ("res",) and kind == "CallBuiltinO":
        expected_structural_guards = tuple(
            (condition, (2, 1, 0), ("oparg + 1", "oparg", "0"))
            for condition in (
                "total_args != 1",
                "! PyCFunction_CheckExact ( callable_o )",
                "PyCFunction_GET_FLAGS ( callable_o ) != METH_O",
                "_Py_ReachedRecursionLimit ( tstate )",
            )
        )
    if (
        actual_guards != expected_guards
        if not structural
        else sorted(structural_guards) != sorted(expected_structural_guards)
    ):
        raise CodegenError(f"{target} execution guards changed")
    if any(
        exit_condition.classification != "specialization_guard"
        for exit_condition in rule.exits
    ):
        raise CodegenError(f"{target} exit classification changed")
    actual_effects = tuple(
        (
            effect.uop, effect.primitive, effect.condition,
            effect.classification,
        )
        for effect in rule.runtime_effects
    )
    structural_effects = tuple(
        (primitive, condition, classification)
        for _, primitive, condition, classification in actual_effects
    )
    expected_structural_effects = tuple(
        (primitive, condition, classification)
        for _, primitive, condition, classification in expected_effects
    )
    if structural and rule.fast_action.outputs == ("res",) and kind == "CallBuiltinO":
        expected_structural_effects = (
            ("ERROR_IF", "res_o == NULL", "python_exception"),
            ("ERROR_IF", "err != 0", "python_exception"),
        )
    if (
        actual_effects != expected_effects
        if not structural
        else structural_effects != expected_structural_effects
    ):
        raise CodegenError(f"{target} runtime effects changed")
    action = rule.fast_action
    if (
        action.kind != "uop"
        or (not structural and action.uop != action_uop)
        or action.inputs != action_inputs
        or action.outputs not in {action_outputs, ("res",)}
        or action.trusted_contract != f"trusted:uop:{action_uop}"
    ):
        raise CodegenError(f"{target} direct action changed")
    for fragment in action_fragments:
        if fragment not in action.body:
            raise CodegenError(f"{target} lost action evidence: {fragment}")

    generic_definition = '''  Definition extracted_generic (input : ExtractedInput) : Outcome :=
    generic_fixed_call (extracted_state input).'''
    refinement_proof = '''intros input Hguard.
    apply fixed_refinement.
    - apply source_fixed_precondition_sound.
    - apply source_fixed_runtime_sound.
    - exact Hguard.'''
    conditional_proof = '''intros input.
    apply dispatch_fixed_matches_generic.
    - apply source_fixed_precondition_sound.
    - apply source_fixed_runtime_sound.'''
    dispatch_rhs = "generic_fixed_call (installed_fixed_state input)"
    dispatch_proof = '''intros input.
    exact (extracted_conditional_contextual_refinement input).'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation
            != "fixed-purpose-native-one-arg-call"
            or generic_path_ir.value_domain != "fixed-purpose-native-call"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed fixed-purpose CALL path disagrees with the source action"
            )
        generic_definition = f'''  (** Generic call routing, selected native
      action, and observable effects are SourceEffect-bound. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic (input : ExtractedInput) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_fixed_call (extracted_state input).'''
        refinement_proof = (
            "intros input Hguard. unfold extracted_generic. "
            "rewrite Hguard. reflexivity."
        )
        conditional_proof = '''intros input.
    unfold extracted_dispatch, dispatch_fixed, extracted_generic,
      extracted_guard, extracted_specialized.
    destruct (guard_fixed_purpose extracted_kind (extracted_state input));
      reflexivity.'''
        dispatch_rhs = "extracted_generic input"
        dispatch_proof = "exact extracted_conditional_contextual_refinement."

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallFixedPurpose.
From CRIS.cpython_call.generated Require Import
  CallFixedPurposeOneArgConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module {module_name}.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallFixedPurpose CallFixedPurposeOneArgConstructionExtracted.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list(list(actual_parts))}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition guard_logical_slot_offsets : list (list nat) :=
    {_nat_lists(tuple(guard.stack_offsets for guard in rule.guards))}.
  Definition guard_physical_offset_expressions : list (list string) :=
    {_string_lists(tuple(guard.stack_offset_expressions for guard in rule.guards))}.
  Definition runtime_effects : list string :=
    {_string_list([
        f"{effect.uop}:{effect.primitive}:{effect.classification}"
        for effect in rule.runtime_effects
    ])}.
  Definition required_direct_call_contract : string :=
    {_rocq_string(action.trusted_contract)}.
  Definition required_hybrid_contract : string :=
    {_rocq_string(hybrid_contract)}.

  Definition extracted_kind : FixedPurposeKind := {kind}.
  Definition ExtractedInput : Type :=
    FixedPurposeInstalledInput extracted_kind.
  Definition extracted_state (input : ExtractedInput) : FixedPurposeState :=
    installed_fixed_state input.
  Definition extracted_guard (input : ExtractedInput) : bool :=
    guard_fixed_purpose extracted_kind (extracted_state input).
  Definition extracted_specialized (input : ExtractedInput) : Outcome :=
    specialized_fixed_call extracted_kind (extracted_state input).
{generic_definition}
  Definition extracted_deopt (input : ExtractedInput) : ExtractedInput := input.
  Definition extracted_fast_path_precondition
      (input : ExtractedInput) : Prop :=
    fixed_fast_path_precondition extracted_kind (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard.
    apply fixed_guard_sufficient.
    - apply source_fixed_precondition_sound.
    - exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input)
        (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := ExtractedInput;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch (input : ExtractedInput) : Outcome :=
    dispatch_fixed extracted_kind (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    {conditional_proof}
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      extracted_dispatch input = {dispatch_rhs}.
  Proof.
    {dispatch_proof}
  Qed.
End {module_name}.

Print Assumptions {module_name}.extracted_guard_sufficient.
Print Assumptions {module_name}.extracted_refinement.
Print Assumptions {module_name}.extracted_deopt_preservation.
Print Assumptions
  {module_name}.extracted_conditional_contextual_refinement.
Print Assumptions {module_name}.extracted_dispatch_matches_generic.
''' + _render_call_rule_cris_bridge(module_name)


def _generate_call_one_arg(
    rule: SpecializationRule,
    *,
    structural: bool = False,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    specs = {
        "CALL_TYPE_1": (
            "CallTypeOneExtracted",
            "CallTypeOne",
            "_GUARD_CALLABLE_TYPE_1",
            "_CALL_TYPE_1",
            "callable_o != ( PyObject * ) & PyType_Type",
            (
                "unused/1", "unused/2", "_GUARD_NOS_NULL",
                "_GUARD_CALLABLE_TYPE_1", "_CALL_TYPE_1", "_POP_TOP",
            ),
            (),
            ("Py_TYPE ( arg_o )",),
        ),
        "CALL_STR_1": (
            "CallStrOneExtracted",
            "CallStrOne",
            "_GUARD_CALLABLE_STR_1",
            "_CALL_STR_1",
            "callable_o != ( PyObject * ) & PyUnicode_Type",
            (
                "unused/1", "unused/2", "_GUARD_NOS_NULL",
                "_GUARD_CALLABLE_STR_1", "_CALL_STR_1", "_POP_TOP",
                "_CHECK_PERIODIC_AT_END",
            ),
            (
                ("_CALL_STR_1", "ERROR_NO_POP", None, "python_exception"),
                (
                    "_CHECK_PERIODIC_AT_END", "ERROR_IF", "err != 0",
                    "python_exception",
                ),
            ),
            ("PyObject_Str ( arg_o )", "PyStackRef_FromPyObjectSteal"),
        ),
        "CALL_TUPLE_1": (
            "CallTupleOneExtracted",
            "CallTupleOne",
            "_GUARD_CALLABLE_TUPLE_1",
            "_CALL_TUPLE_1",
            "callable_o != ( PyObject * ) & PyTuple_Type",
            (
                "unused/1", "unused/2", "_GUARD_NOS_NULL",
                "_GUARD_CALLABLE_TUPLE_1", "_CALL_TUPLE_1", "_POP_TOP",
                "_CHECK_PERIODIC_AT_END",
            ),
            (
                (
                    "_CALL_TUPLE_1", "ERROR_NO_POP", None,
                    "python_exception",
                ),
                (
                    "_CHECK_PERIODIC_AT_END", "ERROR_IF", "err != 0",
                    "python_exception",
                ),
            ),
            ("PySequence_Tuple ( arg_o )", "PyStackRef_FromPyObjectSteal"),
        ),
    }
    if structural:
        candidates = tuple(
            spec
            for spec in specs.values()
            if all(fragment in rule.fast_action.body for fragment in spec[7])
        )
        if len(candidates) != 1:
            raise CodegenError(
                "one-argument CALL structure does not select one action variant"
            )
        (
            module_name,
            kind,
            _,
            _,
            callable_condition,
            expected_parts,
            expected_effects,
            action_fragments,
        ) = candidates[0]
        if len(rule.guards) != 2:
            raise CodegenError("one-argument CALL guard arity changed")
        callable_guard_uop = rule.guards[1].uop
        action_uop = rule.fast_action.uop
    else:
        try:
            (
                module_name,
                kind,
                callable_guard_uop,
                action_uop,
                callable_condition,
                expected_parts,
                expected_effects,
                action_fragments,
            ) = specs[rule.name]
        except KeyError as error:
            raise CodegenError(
                "wrong opcode for one-argument CALL backend"
            ) from error
    target = rule.name
    if (
        rule.family != "CALL"
        or rule.deopt.target != "CALL"
        or (not structural and rule.name not in specs)
    ):
        raise CodegenError(f"{target} identity/family/deopt changed")
    actual_parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    if not structural and actual_parts != expected_parts:
        raise CodegenError(f"{target} expanded macro changed")
    consuming = rule.fast_action.outputs == ("res",)
    if structural and (
        len(actual_parts) != len(expected_parts) - (1 if consuming else 0)
        or rule.guards[0].uop != actual_parts[2]
        or callable_guard_uop != actual_parts[3]
        or action_uop != actual_parts[4]
        or (
            bool(expected_effects)
            and (
                len(rule.runtime_effects) != 2
                or rule.runtime_effects[0].uop != action_uop
                or rule.runtime_effects[1].uop != actual_parts[-1]
            )
        )
        or (not expected_effects and rule.runtime_effects)
    ):
        raise CodegenError(f"{target} structural macro binding changed")
    expected_guards = (
        (
            "_GUARD_NOS_NULL",
            "! PyStackRef_IsNull ( null )",
            (1,),
            ("1",),
        ),
        (callable_guard_uop, callable_condition, (2,), ("2",)),
    )
    actual_guards = tuple(
        (
            guard.uop,
            guard.condition,
            guard.stack_offsets,
            guard.stack_offset_expressions,
        )
        for guard in rule.guards
    )
    structural_guards = tuple(
        (condition, offsets, physical)
        for _, condition, offsets, physical in actual_guards
    )
    expected_structural_guards = tuple(
        (condition, offsets, physical)
        for _, condition, offsets, physical in expected_guards
    )
    if (
        actual_guards != expected_guards
        if not structural
        else structural_guards != expected_structural_guards
    ):
        raise CodegenError(f"{target} execution guards changed")
    if any(
        exit_condition.classification != "specialization_guard"
        for exit_condition in rule.exits
    ):
        raise CodegenError(f"{target} exit classification changed")
    actual_effects = tuple(
        (
            effect.uop,
            effect.primitive,
            effect.condition,
            effect.classification,
        )
        for effect in rule.runtime_effects
    )
    structural_effects = tuple(
        (primitive, condition, classification)
        for _, primitive, condition, classification in actual_effects
    )
    expected_structural_effects = tuple(
        (primitive, condition, classification)
        for _, primitive, condition, classification in expected_effects
    )
    if structural and consuming and expected_effects:
        expected_structural_effects = (
            ("ERROR_IF", "res_o == NULL", "python_exception"),
            ("ERROR_IF", "err != 0", "python_exception"),
        )
    if (
        actual_effects != expected_effects
        if not structural
        else structural_effects != expected_structural_effects
    ):
        raise CodegenError(f"{target} runtime effects changed")
    action = rule.fast_action
    if (
        action.kind != "uop"
        or (not structural and action.uop != action_uop)
        or action.inputs != ("callable", "null", "arg")
        or action.outputs not in {("res", "a"), ("res",)}
        or action.trusted_contract != f"trusted:uop:{action_uop}"
    ):
        raise CodegenError(f"{target} direct action changed")
    for fragment in ("assert ( oparg == 1 )",) + action_fragments:
        if fragment not in action.body:
            raise CodegenError(f"{target} lost action evidence: {fragment}")

    generic_definition = '''  Definition extracted_generic (input : ExtractedInput) : Outcome :=
    generic_one_arg_call (extracted_state input).'''
    refinement_proof = '''intros input Hguard.
    apply one_arg_refinement.
    - apply source_one_arg_runtime_sound.
    - exact Hguard.'''
    conditional_proof = '''intros input.
    apply dispatch_one_arg_matches_generic.
    apply source_one_arg_runtime_sound.'''
    dispatch_rhs = "generic_one_arg_call (installed_one_arg_state input)"
    dispatch_proof = '''intros input.
    exact (extracted_conditional_contextual_refinement input).'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation
            != "exact-builtin-class-one-arg-direct-call"
            or generic_path_ir.value_domain != "exact-builtin-class-one-arg"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed one-argument CALL path disagrees with the source action"
            )
        generic_definition = f'''  (** Generic callable routing, selected
      builtin-class action, and observable effects are SourceEffect-bound. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic (input : ExtractedInput) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_one_arg_call (extracted_state input).'''
        refinement_proof = (
            "intros input Hguard. unfold extracted_generic. "
            "rewrite Hguard. reflexivity."
        )
        conditional_proof = '''intros input.
    unfold extracted_dispatch, dispatch_one_arg, extracted_generic,
      extracted_guard, extracted_specialized.
    destruct (guard_one_arg extracted_kind (extracted_state input));
      reflexivity.'''
        dispatch_rhs = "extracted_generic input"
        dispatch_proof = "exact extracted_conditional_contextual_refinement."

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallOneArg.
From CRIS.cpython_call.generated Require Import
  CallOneArgBuiltinClassConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module {module_name}.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral CPythonCallOneArg
    CallOneArgBuiltinClassConstructionExtracted.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list(list(actual_parts))}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition guard_logical_slot_offsets : list (list nat) :=
    {_nat_lists(tuple(guard.stack_offsets for guard in rule.guards))}.
  Definition guard_physical_offset_expressions : list (list string) :=
    {_string_lists(tuple(guard.stack_offset_expressions for guard in rule.guards))}.
  Definition runtime_effects : list string :=
    {_string_list([
        f"{effect.uop}:{effect.primitive}:{effect.classification}"
        for effect in rule.runtime_effects
    ])}.
  Definition required_direct_call_contract : string :=
    {_rocq_string(action.trusted_contract)}.
  Definition required_hybrid_contract : string :=
    "source-installed-arity+one-arg-direct-call-equivalence".

  Definition extracted_kind : OneArgKind := {kind}.
  Definition ExtractedInput : Type := OneArgInstalledInput extracted_kind.
  Definition extracted_state (input : ExtractedInput) : OneArgState :=
    installed_one_arg_state input.
  Definition extracted_guard (input : ExtractedInput) : bool :=
    guard_one_arg extracted_kind (extracted_state input).
  Definition extracted_specialized (input : ExtractedInput) : Outcome :=
    specialized_one_arg extracted_kind (extracted_state input).
{generic_definition}
  Definition extracted_deopt (input : ExtractedInput) : ExtractedInput := input.
  Definition extracted_fast_path_precondition
      (input : ExtractedInput) : Prop :=
    one_arg_fast_path_precondition extracted_kind (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard.
    apply one_arg_guard_sufficient.
    - apply source_one_arg_arity_sound.
    - exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input)
        (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := ExtractedInput;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch (input : ExtractedInput) : Outcome :=
    dispatch_one_arg extracted_kind (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    {conditional_proof}
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      extracted_dispatch input = {dispatch_rhs}.
  Proof.
    {dispatch_proof}
  Qed.
End {module_name}.

Print Assumptions {module_name}.extracted_guard_sufficient.
Print Assumptions {module_name}.extracted_refinement.
Print Assumptions {module_name}.extracted_deopt_preservation.
Print Assumptions
  {module_name}.extracted_conditional_contextual_refinement.
Print Assumptions {module_name}.extracted_dispatch_matches_generic.
''' + _render_call_rule_cris_bridge(module_name)


def _generate_call_one_arg_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    return _generate_call_one_arg(
        rule,
        structural=True,
        generic_path_ir=generic_path_ir,
    )


def _generate_call_fixed_purpose_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    return _generate_call_fixed_purpose(
        rule,
        structural=True,
        generic_path_ir=generic_path_ir,
    )


def _generate_call_method_descriptor(
    rule: SpecializationRule,
    *,
    structural: bool = False,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    specs = {
        "CALL_METHOD_DESCRIPTOR_FAST": (
            "CallMethodDescriptorFastExtracted",
            "MethodDescriptorFast",
            "_GUARD_CALLABLE_METHOD_DESCRIPTOR_FAST",
            "_CALL_METHOD_DESCRIPTOR_FAST",
            "METH_FASTCALL",
            "total_args == 0",
            False,
            (
                "unused/1", "unused/2",
                "_GUARD_CALLABLE_METHOD_DESCRIPTOR_FAST",
                "_CALL_METHOD_DESCRIPTOR_FAST", "_POP_TOP_OPARG",
                "_POP_TOP", "_CHECK_PERIODIC_AT_END",
            ),
            ("callable", "self_or_null", "args"),
            ("_PyCallMethodDescriptorFast_StackRef",),
        ),
        "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS": (
            "CallMethodDescriptorFastWithKeywordsExtracted",
            "MethodDescriptorFastWithKeywords",
            "_GUARD_CALLABLE_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
            "_CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
            "( METH_FASTCALL | METH_KEYWORDS )",
            "total_args == 0",
            False,
            (
                "_RECORD_CALLABLE", "unused/1", "unused/2",
                "_GUARD_CALLABLE_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
                "_CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
                "_POP_TOP_OPARG", "_POP_TOP", "_CHECK_PERIODIC_AT_END",
            ),
            ("callable", "self_or_null", "args"),
            ("_PyCallMethodDescriptorFastWithKeywords_StackRef",),
        ),
        "CALL_METHOD_DESCRIPTOR_NOARGS": (
            "CallMethodDescriptorNoArgsExtracted",
            "MethodDescriptorNoArgs",
            "_GUARD_CALLABLE_METHOD_DESCRIPTOR_NOARGS",
            "_CALL_METHOD_DESCRIPTOR_NOARGS",
            "METH_NOARGS",
            "total_args != 1",
            True,
            (
                "_RECORD_CALLABLE", "unused/1", "unused/2",
                "_GUARD_CALLABLE_METHOD_DESCRIPTOR_NOARGS",
                "_CHECK_RECURSION_LIMIT", "_CALL_METHOD_DESCRIPTOR_NOARGS",
                "_POP_TOP", "_POP_TOP", "_CHECK_PERIODIC_AT_END",
            ),
            ("res", "c", "s"),
            (
                "_PyCFunction_TrampolineCall ( cfunc , self , NULL )",
                "_Py_LeaveRecursiveCallTstate",
            ),
        ),
        "CALL_METHOD_DESCRIPTOR_O": (
            "CallMethodDescriptorOExtracted",
            "MethodDescriptorO",
            "_GUARD_CALLABLE_METHOD_DESCRIPTOR_O",
            "_CALL_METHOD_DESCRIPTOR_O",
            "METH_O",
            "total_args != 2",
            True,
            (
                "_RECORD_CALLABLE", "unused/1", "unused/2",
                "_GUARD_CALLABLE_METHOD_DESCRIPTOR_O",
                "_CHECK_RECURSION_LIMIT", "_CALL_METHOD_DESCRIPTOR_O",
                "_POP_TOP", "_POP_TOP", "_POP_TOP",
                "_CHECK_PERIODIC_AT_END",
            ),
            ("res", "c", "s", "a"),
            (
                "_PyCFunction_TrampolineCall ( cfunc , self , arg )",
                "_Py_LeaveRecursiveCallTstate",
            ),
        ),
    }
    consuming_specs = {
        "CALL_METHOD_DESCRIPTOR_FAST": (
            "CallMethodDescriptorFastExtracted",
            "MethodDescriptorFast",
            "_CALL_METHOD_DESCRIPTOR_FAST",
            "_CALL_METHOD_DESCRIPTOR_FAST",
            "METH_FASTCALL",
            "total_args == 0",
            False,
            (
                "unused/1", "unused/2", "_CALL_METHOD_DESCRIPTOR_FAST",
                "_CHECK_PERIODIC",
            ),
            ("res",),
            (
                "_PyCFunctionFast_CAST ( meth -> ml_meth )",
                "STACKREFS_TO_PYOBJECTS (",
                "STACKREFS_TO_PYOBJECTS_CLEANUP (",
                "DECREF_INPUTS ( )",
            ),
        ),
        "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS": (
            "CallMethodDescriptorFastWithKeywordsExtracted",
            "MethodDescriptorFastWithKeywords",
            "_CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
            "_CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
            "( METH_FASTCALL | METH_KEYWORDS )",
            "total_args == 0",
            False,
            (
                "unused/1", "unused/2",
                "_CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
                "_CHECK_PERIODIC",
            ),
            ("res",),
            (
                "_PyCFunctionFastWithKeywords_CAST ( meth -> ml_meth )",
                "STACKREFS_TO_PYOBJECTS (",
                "STACKREFS_TO_PYOBJECTS_CLEANUP (",
                "DECREF_INPUTS ( )",
            ),
        ),
        "CALL_METHOD_DESCRIPTOR_NOARGS": (
            "CallMethodDescriptorNoArgsExtracted",
            "MethodDescriptorNoArgs",
            "_CALL_METHOD_DESCRIPTOR_NOARGS",
            "_CALL_METHOD_DESCRIPTOR_NOARGS",
            "METH_NOARGS",
            "total_args != 1",
            True,
            (
                "unused/1", "unused/2", "_CALL_METHOD_DESCRIPTOR_NOARGS",
                "_CHECK_PERIODIC",
            ),
            ("res",),
            (
                "assert ( oparg == 0 || oparg == 1 )",
                "_PyCFunction_TrampolineCall ( cfunc , self , NULL )",
                "_Py_LeaveRecursiveCallTstate ( tstate )",
                "PyStackRef_CLOSE ( self_stackref )",
            ),
        ),
        "CALL_METHOD_DESCRIPTOR_O": (
            "CallMethodDescriptorOExtracted",
            "MethodDescriptorO",
            "_CALL_METHOD_DESCRIPTOR_O",
            "_CALL_METHOD_DESCRIPTOR_O",
            "METH_O",
            "total_args != 2",
            True,
            (
                "unused/1", "unused/2", "_CALL_METHOD_DESCRIPTOR_O",
                "_CHECK_PERIODIC",
            ),
            ("res",),
            (
                "_PyCFunction_TrampolineCall ( cfunc , "
                "PyStackRef_AsPyObjectBorrow ( self_stackref )",
                "_Py_LeaveRecursiveCallTstate ( tstate )",
                "DECREF_INPUTS ( )",
            ),
        ),
    }
    if structural:
        body = rule.fast_action.body
        candidates = tuple(
            spec
            for spec in (*specs.values(), *consuming_specs.values())
            if rule.fast_action.outputs == spec[8]
            and all(fragment in body for fragment in spec[9])
        )
        if len(candidates) != 1:
            raise CodegenError(
                "method-descriptor CALL structure does not select one helper variant"
            )
        (
            module_name,
            kind,
            _,
            _,
            flags,
            arity_condition,
            recursion_guard,
            expected_parts,
            expected_outputs,
            specific_fragments,
        ) = candidates[0]
        if len(rule.guards) != (5 if recursion_guard else 4):
            raise CodegenError("method-descriptor CALL guard arity changed")
        guard_uop = rule.guards[0].uop
        action_uop = rule.fast_action.uop
    else:
        try:
            (
                module_name,
                kind,
                guard_uop,
                action_uop,
                flags,
                arity_condition,
                recursion_guard,
                expected_parts,
                expected_outputs,
                specific_fragments,
            ) = (
                consuming_specs
                if rule.fast_action.outputs == ("res",)
                else specs
            )[rule.name]
        except KeyError as error:
            raise CodegenError(
                "wrong opcode for method-descriptor CALL backend"
            ) from error
    target = rule.name
    if (
        rule.family != "CALL"
        or rule.deopt.target != "CALL"
        or (
            not structural
            and rule.name not in {*specs, *consuming_specs}
        )
    ):
        raise CodegenError(f"{target} identity/family/deopt changed")
    actual_parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    if not structural and actual_parts != expected_parts:
        raise CodegenError(f"{target} expanded macro changed")
    consuming = expected_outputs == ("res",) and len(expected_parts) == 4
    if consuming:
        structural_binding_changed = (
            len(actual_parts) != 4
            or actual_parts[:2] != ("unused/1", "unused/2")
            or actual_parts[2] != action_uop
            or any(guard.uop != action_uop for guard in rule.guards)
            or len(rule.runtime_effects) not in {2, 3}
            or any(
                effect.uop != action_uop
                for effect in rule.runtime_effects[:-1]
            )
            or rule.runtime_effects[-1].uop != actual_parts[-1]
        )
    else:
        guard_index = 2 if kind == "MethodDescriptorFast" else 3
        action_index = guard_index + (2 if recursion_guard else 1)
        structural_binding_changed = (
            len(actual_parts) != len(expected_parts)
            or actual_parts[guard_index] != guard_uop
            or actual_parts[action_index] != action_uop
            or any(guard.uop != guard_uop for guard in rule.guards[:4])
            or (
                recursion_guard
                and rule.guards[4].uop != actual_parts[guard_index + 1]
            )
            or len(rule.runtime_effects) != 2
            or rule.runtime_effects[0].uop != action_uop
            or rule.runtime_effects[1].uop != actual_parts[-1]
        )
    if structural and structural_binding_changed:
        raise CodegenError(f"{target} structural macro binding changed")
    descriptor_offsets = ("oparg + 1", "oparg", "0")
    if consuming:
        consuming_conditions = {
            "MethodDescriptorFast": (
                "total_args == 0",
                "! Py_IS_TYPE ( method , & PyMethodDescr_Type )",
                "meth -> ml_flags != METH_FASTCALL",
                "! Py_IS_TYPE ( self , method -> d_common . d_type )",
            ),
            "MethodDescriptorFastWithKeywords": (
                "total_args == 0",
                "! Py_IS_TYPE ( method , & PyMethodDescr_Type )",
                "meth -> ml_flags != ( METH_FASTCALL | METH_KEYWORDS )",
                "! Py_IS_TYPE ( self , d_type )",
            ),
            "MethodDescriptorNoArgs": (
                "total_args != 1",
                "! Py_IS_TYPE ( method , & PyMethodDescr_Type )",
                "! Py_IS_TYPE ( self , method -> d_common . d_type )",
                "meth -> ml_flags != METH_NOARGS",
                "_Py_ReachedRecursionLimit ( tstate )",
            ),
            "MethodDescriptorO": (
                "total_args != 2",
                "! Py_IS_TYPE ( method , & PyMethodDescr_Type )",
                "meth -> ml_flags != METH_O",
                "_Py_ReachedRecursionLimit ( tstate )",
                "! Py_IS_TYPE ( PyStackRef_AsPyObjectBorrow "
                "( self_stackref ) , method -> d_common . d_type )",
            ),
        }
        expected_guards = tuple(
            (guard_uop, condition, (2, 1, 0), descriptor_offsets)
            for condition in consuming_conditions[kind]
        )
    else:
        expected_guards = (
            (
                guard_uop,
                "! Py_IS_TYPE ( method , & PyMethodDescr_Type )",
                (2, 1, 0),
                descriptor_offsets,
            ),
            (
                guard_uop,
                f"method -> d_method -> ml_flags != {flags}",
                (2, 1, 0),
                descriptor_offsets,
            ),
            (guard_uop, arity_condition, (2, 1, 0), descriptor_offsets),
            (
                guard_uop,
                "! Py_IS_TYPE ( self , method -> d_common . d_type )",
                (2, 1, 0),
                descriptor_offsets,
            ),
        ) + (
            ((
                "_CHECK_RECURSION_LIMIT",
                "_Py_ReachedRecursionLimit ( tstate )",
                (),
                (),
            ),)
            if recursion_guard else ()
        )
    actual_guards = tuple(
        (
            guard.uop,
            guard.condition,
            guard.stack_offsets,
            guard.stack_offset_expressions,
        )
        for guard in rule.guards
    )
    structural_guards = tuple(
        (condition, offsets, physical)
        for _, condition, offsets, physical in actual_guards
    )
    expected_structural_guards = tuple(
        (condition, offsets, physical)
        for _, condition, offsets, physical in expected_guards
    )
    if (
        actual_guards != expected_guards
        if not structural
        else structural_guards != expected_structural_guards
    ):
        raise CodegenError(f"{target} execution guards changed")
    if any(
        exit_condition.classification != "specialization_guard"
        for exit_condition in rule.exits
    ):
        raise CodegenError(f"{target} exit classification changed")
    if consuming:
        action_effects = (
            (
                (action_uop, "ERROR_IF", "true", "python_exception"),
                (
                    action_uop,
                    "ERROR_IF",
                    "res_o == NULL",
                    "python_exception",
                ),
            )
            if kind in {
                "MethodDescriptorFast",
                "MethodDescriptorFastWithKeywords",
            }
            else (
                (
                    action_uop,
                    "ERROR_IF",
                    "res_o == NULL",
                    "python_exception",
                ),
            )
        )
        expected_effects = action_effects + ((
            "_CHECK_PERIODIC",
            "ERROR_IF",
            "err != 0",
            "python_exception",
        ),)
    else:
        expected_effects = (
            (action_uop, "ERROR_NO_POP", None, "python_exception"),
            (
                "_CHECK_PERIODIC_AT_END", "ERROR_IF", "err != 0",
                "python_exception",
            ),
        )
    actual_effects = tuple(
        (
            effect.uop,
            effect.primitive,
            effect.condition,
            effect.classification,
        )
        for effect in rule.runtime_effects
    )
    structural_effects = tuple(
        (primitive, condition, classification)
        for _, primitive, condition, classification in actual_effects
    )
    expected_structural_effects = tuple(
        (primitive, condition, classification)
        for _, primitive, condition, classification in expected_effects
    )
    if (
        actual_effects != expected_effects
        if not structural
        else structural_effects != expected_structural_effects
    ):
        raise CodegenError(f"{target} runtime effects changed")
    action = rule.fast_action
    if (
        action.kind != "uop"
        or (not structural and action.uop != action_uop)
        or action.inputs != ("callable", "self_or_null", "args")
        or action.outputs != expected_outputs
        or action.trusted_contract != f"trusted:uop:{action_uop}"
    ):
        raise CodegenError(f"{target} direct-call action changed")
    common_fragments = (
        (
            "PyMethodDescrObject * method",
            "ERROR_IF ( res_o == NULL )",
        )
        if consuming
        else (
            "PyMethodDescrObject * method",
            "PyObject * self",
            "if ( res_o == NULL ) { ERROR_NO_POP ( ) ; }",
        )
    )
    for fragment in common_fragments + specific_fragments:
        if fragment not in action.body:
            raise CodegenError(f"{target} lost action evidence: {fragment}")

    generic_definition = '''  Definition extracted_generic
      (input : MethodDescriptorInstalledInput) : Outcome :=
    generic_method_descriptor_call (extracted_state input).'''
    refinement_proof = '''intros input Hguard.
    apply method_descriptor_refinement.
    - apply source_method_descriptor_runtime_sound.
    - exact Hguard.'''
    conditional_proof = '''intros input.
    apply dispatch_method_descriptor_matches_generic.
    apply source_method_descriptor_runtime_sound.'''
    dispatch_rhs = (
        "generic_method_descriptor_call\n"
        "          (installed_method_descriptor_state input)"
    )
    dispatch_proof = '''intros input.
    exact (extracted_conditional_contextual_refinement input).'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation
            != "exact-method-descriptor-direct-call-with-periodic-effects"
            or generic_path_ir.value_domain
            != "exact-method-descriptor-direct-call"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed method-descriptor CALL path disagrees with the source action"
            )
        generic_definition = f'''  (** Generic call, descriptor selector,
      receiver/recursion context, and direct action are SourceEffect-bound. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic
      (input : MethodDescriptorInstalledInput) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_method_descriptor_call (extracted_state input).'''
        refinement_proof = (
            "intros input Hguard. unfold extracted_generic. "
            "rewrite Hguard. reflexivity."
        )
        conditional_proof = '''intros input.
    unfold extracted_dispatch, dispatch_method_descriptor,
      extracted_generic, extracted_guard, extracted_specialized.
    destruct (descriptor_guard extracted_kind (extracted_state input));
      reflexivity.'''
        dispatch_rhs = "extracted_generic input"
        dispatch_proof = "exact extracted_conditional_contextual_refinement."

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallMethodDescriptor.
From CRIS.cpython_call.generated Require Import
  CallMethodDescriptorConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module {module_name}.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallMethodDescriptor CallMethodDescriptorConstructionExtracted.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list(list(actual_parts))}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition guard_logical_slot_offsets : list (list nat) :=
    {_nat_lists(tuple(guard.stack_offsets for guard in rule.guards))}.
  Definition guard_physical_offset_expressions : list (list string) :=
    {_string_lists(tuple(guard.stack_offset_expressions for guard in rule.guards))}.
  Definition runtime_effects : list string :=
    {_string_list([
        f"{effect.uop}:{effect.primitive}:{effect.classification}"
        for effect in rule.runtime_effects
    ])}.
  Definition required_direct_call_contract : string :=
    {_rocq_string(action.trusted_contract)}.
  Definition required_hybrid_contract : string :=
    "exact-method-descriptor-direct-call-equivalence+shared-periodic-outcome".

  Definition extracted_kind : MethodDescriptorKind := {kind}.
  Definition extracted_state
      (input : MethodDescriptorInstalledInput) : MethodDescriptorState :=
    installed_method_descriptor_state input.
  Definition extracted_guard
      (input : MethodDescriptorInstalledInput) : bool :=
    descriptor_guard extracted_kind (extracted_state input).
  Definition extracted_specialized
      (input : MethodDescriptorInstalledInput) : Outcome :=
    specialized_method_descriptor extracted_kind (extracted_state input).
{generic_definition}
  Definition extracted_deopt (input : MethodDescriptorInstalledInput) :
      MethodDescriptorInstalledInput := input.
  Definition extracted_fast_path_precondition
      (input : MethodDescriptorInstalledInput) : Prop :=
    descriptor_fast_path_precondition extracted_kind (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard.
    apply method_descriptor_guard_sufficient.
    exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input)
        (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := MethodDescriptorInstalledInput;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch
      (input : MethodDescriptorInstalledInput) : Outcome :=
    dispatch_method_descriptor extracted_kind (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    {conditional_proof}
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      extracted_dispatch input = {dispatch_rhs}.
  Proof.
    {dispatch_proof}
  Qed.
End {module_name}.

Print Assumptions {module_name}.extracted_guard_sufficient.
Print Assumptions {module_name}.extracted_refinement.
Print Assumptions {module_name}.extracted_deopt_preservation.
Print Assumptions
  {module_name}.extracted_conditional_contextual_refinement.
Print Assumptions {module_name}.extracted_dispatch_matches_generic.
''' + _render_call_rule_cris_bridge(module_name)


def _generate_call_method_descriptor_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    return _generate_call_method_descriptor(
        rule,
        structural=True,
        generic_path_ir=generic_path_ir,
    )


def _generate_call_non_py_general(
    rule: SpecializationRule,
    *,
    structural: bool = False,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    target = "CALL_NON_PY_GENERAL"
    if (
        (not structural and rule.name != target)
        or rule.family != "CALL"
        or rule.deopt.target != "CALL"
    ):
        raise CodegenError(f"{target} identity/family/deopt changed")
    action = rule.fast_action
    retained = "_Py_VectorCall_StackRefSteal" in action.body
    consuming = (
        "PyObject_Vectorcall (" in action.body
        and "STACKREFS_TO_PYOBJECTS (" in action.body
        and "STACKREFS_TO_PYOBJECTS_CLEANUP (" in action.body
        and "DECREF_INPUTS ( )" in action.body
    )
    if retained == consuming:
        raise CodegenError(f"{target} vectorcall ownership protocol changed")
    expected_parts = (
        (
            "unused/1",
            "unused/2",
            "_CHECK_IS_NOT_PY_CALLABLE",
            "_CALL_NON_PY_GENERAL",
            "_CHECK_PERIODIC",
        )
        if consuming
        else (
            "_RECORD_CALLABLE",
            "unused/1",
            "unused/2",
            "_CHECK_IS_NOT_PY_CALLABLE",
            "_CALL_NON_PY_GENERAL",
            "_CHECK_PERIODIC_AT_END",
        )
    )
    actual_parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    if structural:
        from .templates.families.call_non_python import (
            CONSUMING_EXPECTED_PARTS,
            EXPECTED_PARTS,
        )
        from .templates.normalize import normalize_rule

        expected_normalized_parts = (
            CONSUMING_EXPECTED_PARTS if consuming else EXPECTED_PARTS
        )
        if normalize_rule(rule).parts != expected_normalized_parts:
            raise CodegenError(f"{target} structural macro protocol changed")
    elif actual_parts != expected_parts:
        raise CodegenError(f"{target} expanded macro changed")
    expected_guards = (
        (
            "_CHECK_IS_NOT_PY_CALLABLE",
            "PyFunction_Check ( callable_o )",
            (2,),
            ("oparg + 1",),
        ),
        (
            "_CHECK_IS_NOT_PY_CALLABLE",
            "Py_TYPE ( callable_o ) == & PyMethod_Type",
            (2,),
            ("oparg + 1",),
        ),
    )
    actual_guards = tuple(
        (
            guard.uop,
            guard.condition,
            guard.stack_offsets,
            guard.stack_offset_expressions,
        )
        for guard in rule.guards
    )
    structural_guards = tuple(
        (condition, offsets, physical)
        for _, condition, offsets, physical in actual_guards
    )
    expected_structural_guards = tuple(
        (condition, offsets, physical)
        for _, condition, offsets, physical in expected_guards
    )
    if (
        actual_guards != expected_guards
        if not structural
        else structural_guards != expected_structural_guards
    ):
        raise CodegenError(f"{target} execution guards changed")
    if any(
        exit_condition.classification != "specialization_guard"
        for exit_condition in rule.exits
    ):
        raise CodegenError(f"{target} exit classification changed")
    expected_effects = (
        (
            (
                "_CALL_NON_PY_GENERAL",
                "ERROR_IF",
                "true",
                "python_exception",
            ),
            (
                "_CALL_NON_PY_GENERAL",
                "ERROR_IF",
                "res_o == NULL",
                "python_exception",
            ),
            (
                "_CHECK_PERIODIC",
                "ERROR_IF",
                "err != 0",
                "python_exception",
            ),
        )
        if consuming
        else (
            (
                "_CALL_NON_PY_GENERAL",
                "ERROR_IF",
                "res_o == NULL",
                "python_exception",
            ),
            (
                "_CHECK_PERIODIC_AT_END",
                "ERROR_IF",
                "err != 0",
                "python_exception",
            ),
        )
    )
    actual_effects = tuple(
        (
            effect.uop,
            effect.primitive,
            effect.condition,
            effect.classification,
        )
        for effect in rule.runtime_effects
    )
    structural_effects = tuple(
        (primitive, condition, classification)
        for _, primitive, condition, classification in actual_effects
    )
    expected_structural_effects = tuple(
        (primitive, condition, classification)
        for _, primitive, condition, classification in expected_effects
    )
    if (
        actual_effects != expected_effects
        if not structural
        else structural_effects != expected_structural_effects
    ):
        raise CodegenError(f"{target} runtime effects changed")
    if (
        action.kind != "uop"
        or (not structural and action.uop != "_CALL_NON_PY_GENERAL")
        or action.inputs != ("callable", "self_or_null", "args")
        or action.outputs != ("res",)
        or action.trusted_contract != f"trusted:uop:{action.uop}"
    ):
        raise CodegenError(f"{target} vectorcall action changed")
    action_fragments = (
        (
            "assert ( opcode != INSTRUMENTED_CALL )",
            "PyStackRef_AsPyObjectBorrow ( callable )",
            "if ( ! PyStackRef_IsNull ( self_or_null ) )",
            "arguments --",
            "total_args ++",
            "STACKREFS_TO_PYOBJECTS ( arguments , total_args , args_o )",
            "CONVERSION_FAILED ( args_o )",
            "PyObject_Vectorcall",
            "PY_VECTORCALL_ARGUMENTS_OFFSET",
            "STACKREFS_TO_PYOBJECTS_CLEANUP ( args_o )",
            "DECREF_INPUTS ( )",
            "ERROR_IF ( res_o == NULL )",
            "PyStackRef_FromPyObjectSteal ( res_o )",
        )
        if consuming
        else (
            "assert ( opcode != INSTRUMENTED_CALL )",
            "if ( ! PyStackRef_IsNull ( self_or_null ) )",
            "arguments --",
            "total_args ++",
            "_Py_VectorCall_StackRefSteal",
            "PyStackRef_NULL",
            "ERROR_IF ( res_o == NULL )",
            "PyStackRef_FromPyObjectSteal ( res_o )",
        )
    )
    for fragment in action_fragments:
        if fragment not in action.body:
            raise CodegenError(f"{target} lost action evidence: {fragment}")

    generic_definition = '''  Definition extracted_generic (input : NonPyInstalledInput) : Outcome :=
    generic_non_py_call (extracted_state input).'''
    refinement_proof = '''intros input Hguard.
    apply call_non_py_general_refinement.
    - apply source_non_py_runtime_sound.
    - exact Hguard.'''
    conditional_proof = '''intros input.
    apply dispatch_call_non_py_general_matches_generic.
    apply source_non_py_runtime_sound.'''
    dispatch_rhs = "generic_non_py_call (installed_non_py_state input)"
    dispatch_proof = '''intros input.
    exact (extracted_conditional_contextual_refinement input).'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation
            != "non-python-call-with-vectorcall-and-periodic-effects"
            or generic_path_ir.value_domain != "non-python-general-vectorcall"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed non-Python CALL path disagrees with the source action"
            )
        generic_definition = f'''  (** Generic vectorcall, fallback routes,
      periodic effects, and the selected action are SourceEffect-bound. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic (input : NonPyInstalledInput) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_non_py_call (extracted_state input).'''
        refinement_proof = (
            "intros input Hguard. unfold extracted_generic. "
            "rewrite Hguard. reflexivity."
        )
        conditional_proof = '''intros input.
    unfold extracted_dispatch, dispatch_call_non_py_general,
      extracted_generic, extracted_guard, extracted_specialized.
    destruct (guard_call_non_py_general (extracted_state input)); reflexivity.'''
        dispatch_rhs = "extracted_generic input"
        dispatch_proof = "exact extracted_conditional_contextual_refinement."

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import CallPyExactArgs CallNonPyGeneral.
From CRIS.cpython_call.generated Require Import
  CallNonPythonGeneralConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module CallNonPyGeneralExtracted.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CallNonPythonGeneralConstructionExtracted.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list(list(actual_parts))}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition guard_logical_slot_offsets : list (list nat) :=
    {_nat_lists(tuple(guard.stack_offsets for guard in rule.guards))}.
  Definition guard_physical_offset_expressions : list (list string) :=
    {_string_lists(tuple(guard.stack_offset_expressions for guard in rule.guards))}.
  Definition runtime_effects : list string :=
    {_string_list([
        f"{effect.uop}:{effect.primitive}:{effect.classification}"
        for effect in rule.runtime_effects
    ])}.
  Definition required_vectorcall_contract : string :=
    {_rocq_string(action.trusted_contract)}.
  Definition required_hybrid_contract : string :=
    "non-instrumented-vectorcall-equivalence+shared-periodic-outcome".

  Definition extracted_state (input : NonPyInstalledInput) : NonPyState :=
    installed_non_py_state input.
  Definition extracted_guard (input : NonPyInstalledInput) : bool :=
    guard_call_non_py_general (extracted_state input).
  Definition extracted_specialized (input : NonPyInstalledInput) : Outcome :=
    specialized_call_non_py_general (extracted_state input).
{generic_definition}
  Definition extracted_deopt (input : NonPyInstalledInput) :
      NonPyInstalledInput := input.
  Definition extracted_fast_path_precondition
      (input : NonPyInstalledInput) : Prop :=
    non_py_fast_path_precondition (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard.
    apply call_non_py_general_guard_sufficient.
    exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input)
        (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := NonPyInstalledInput;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch (input : NonPyInstalledInput) : Outcome :=
    dispatch_call_non_py_general (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    {conditional_proof}
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      extracted_dispatch input = {dispatch_rhs}.
  Proof.
    {dispatch_proof}
  Qed.
End CallNonPyGeneralExtracted.

Print Assumptions CallNonPyGeneralExtracted.extracted_guard_sufficient.
Print Assumptions CallNonPyGeneralExtracted.extracted_refinement.
Print Assumptions CallNonPyGeneralExtracted.extracted_deopt_preservation.
Print Assumptions
  CallNonPyGeneralExtracted.extracted_conditional_contextual_refinement.
Print Assumptions CallNonPyGeneralExtracted.extracted_dispatch_matches_generic.
''' + _render_call_rule_cris_bridge("CallNonPyGeneralExtracted")


def _generate_call_non_py_general_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    return _generate_call_non_py_general(
        rule,
        structural=True,
        generic_path_ir=generic_path_ir,
    )


def _generate_get_iter(
    rule: SpecializationRule,
    *,
    structural: bool = False,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    specs = {
        "GET_ITER_SELF": (
            "GetIterSelfExtracted",
            "IterSelf",
            (
                "_RECORD_TOS_TYPE",
                "unused/1",
                "_GUARD_ITERATOR",
                "_PUSH_NULL",
            ),
            "_GUARD_ITERATOR",
            "tp -> tp_iter != PyObject_SelfIter",
            "res",
            "PyStackRef_NULL",
        ),
        "GET_ITER_VIRTUAL": (
            "GetIterVirtualExtracted",
            "IterVirtual",
            (
                "_RECORD_TOS_TYPE",
                "unused/1",
                "_GUARD_ITER_VIRTUAL",
                "_PUSH_TAGGED_ZERO",
            ),
            "_GUARD_ITER_VIRTUAL",
            "tp -> _tp_iteritem == NULL",
            "zero",
            "PyStackRef_TagInt ( 0 )",
        ),
    }
    if structural:
        candidates = tuple(
            spec for spec in specs.values()
            if spec[6] in rule.fast_action.body
        )
        if len(candidates) != 1:
            raise CodegenError(
                "GET_ITER structure does not select one marker variant"
            )
        (
            module_name, kind, expected_parts, guard_uop, guard_condition,
            output, action_fragment,
        ) = candidates[0]
    else:
        try:
            (
                module_name,
                kind,
                expected_parts,
                guard_uop,
                guard_condition,
                output,
                action_fragment,
            ) = specs[rule.name]
        except KeyError as error:
            raise CodegenError(f"unsupported GET_ITER backend: {rule.name}") from error

    if rule.family != "GET_ITER" or rule.deopt.target != "GET_ITER":
        raise CodegenError(f"{rule.name} family/deopt changed")
    actual_parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    if not structural and actual_parts != expected_parts:
        raise CodegenError(f"{rule.name} expanded macro changed")
    if structural and (
        len(actual_parts) != 4
        or len(rule.guards) != 1
        or rule.guards[0].uop != actual_parts[2]
    ):
        raise CodegenError(f"{rule.name} structural macro binding changed")
    actual_guards = tuple(
        (
            guard.uop,
            guard.condition,
            guard.stack_offsets,
            guard.stack_offset_expressions,
        )
        for guard in rule.guards
    )
    expected_guard = ((guard_uop, guard_condition, (0,), ("0",)),)
    structural_guards = tuple(item[1:] for item in actual_guards)
    expected_structural_guards = tuple(item[1:] for item in expected_guard)
    if (
        actual_guards != expected_guard
        if not structural
        else structural_guards != expected_structural_guards
    ):
        raise CodegenError(f"{rule.name} execution guards changed")
    if tuple(
        (exit_condition.exit_kind, exit_condition.classification)
        for exit_condition in rule.exits
    ) != (("EXIT_IF", "specialization_guard"),):
        raise CodegenError(f"{rule.name} exit classification changed")
    if rule.runtime_effects:
        raise CodegenError(f"{rule.name} unexpectedly gained runtime effects")
    action = rule.fast_action
    expected_contract = (
        f"trusted:macro:{action.uop.removeprefix('macro:')}"
    )
    if (
        action.kind != "macro"
        or (not structural and action.uop != f"macro:{rule.name}")
        or (
            action.inputs != ("tos",)
            if not structural else len(action.inputs) != 1
        )
        or (
            action.outputs != (output,)
            if not structural else len(action.outputs) != 1
        )
        or action.trusted_contract != expected_contract
        or action_fragment not in action.body
    ):
        raise CodegenError(f"{rule.name} fast action changed")

    generic_definition = '''  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    generic_get_iter (extracted_state input).'''
    refinement_proof = '''intros input Hguard.
    apply source_generic_branch_order_sound.
    exact Hguard.'''
    conditional_proof = '''intros input.
    apply dispatch_get_iter_matches_generic.
    apply source_installation_sound.'''
    dispatch_rhs = "generic_get_iter (extracted_state input)"
    dispatch_proof = '''intros input.
    change (contextual_refinement
      (CPythonSpecialization.dispatch extracted_semantics input)
      (extracted_generic input)).
    exact (CPythonSpecialization.conditional_contextual_refinement
      extracted_semantics extracted_proof_obligations input).'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation != "ordered-get-iter-dispatch"
            or generic_path_ir.value_domain
            != "ordered-get-iter-construction"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed GET_ITER path disagrees with the source action"
            )
        generic_definition = f'''  (** Generic branch order/marker, installer,
      and selected action are SourceEffect-bound. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_get_iter (extracted_state input).

  Theorem extracted_generic_matches_generic :
    forall input,
      extracted_generic input = generic_get_iter (extracted_state input).
  Proof.
    intros input.
    unfold extracted_generic.
    destruct (extracted_guard input) eqn:Hguard.
    - apply source_generic_branch_order_sound. exact Hguard.
    - reflexivity.
  Qed.'''
        refinement_proof = (
            "intros input Hguard. unfold extracted_generic. "
            "rewrite Hguard. reflexivity."
        )
        conditional_proof = '''intros input.
    unfold extracted_dispatch, dispatch_get_iter, extracted_generic,
      extracted_guard, extracted_specialized.
    destruct (guard_get_iter extracted_kind (extracted_state input));
      reflexivity.'''
        dispatch_rhs = "generic_get_iter (extracted_state input)"
        dispatch_proof = '''intros input.
    transitivity (extracted_generic input).
    - change (contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics input)
        (extracted_generic input)).
      exact (CPythonSpecialization.conditional_contextual_refinement
        extracted_semantics extracted_proof_obligations input).
    - apply extracted_generic_matches_generic.'''

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}). Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_get_iter Require Import GetIter.
From CRIS.cpython_get_iter.generated Require Import
  GetIterConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module {module_name}.
  Import CPythonGetIter GetIterConstructionExtracted.

  Definition source_version : string :=
    {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list(list(actual_parts))}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition guard_logical_slot_offsets : list (list nat) :=
    {_nat_lists(tuple(guard.stack_offsets for guard in rule.guards))}.
  Definition guard_physical_offset_expressions : list (list string) :=
    {_string_lists(tuple(guard.stack_offset_expressions for guard in rule.guards))}.
  Definition required_contract : string :=
    {_rocq_string(action.trusted_contract)}.

  Definition extracted_kind : GetIterKind := {kind}.
  Definition extracted_state
      (input : InstalledInput extracted_kind) : State :=
    installed_state extracted_kind input.
  Definition extracted_guard
      (input : InstalledInput extracted_kind) : bool :=
    guard_get_iter extracted_kind (extracted_state input).
  Definition extracted_specialized
      (input : InstalledInput extracted_kind) : Outcome :=
    specialized_get_iter extracted_kind (extracted_state input).
{generic_definition}
  Definition extracted_deopt
      (input : InstalledInput extracted_kind) : InstalledInput extracted_kind :=
    input.
  Definition extracted_fast_path_precondition
      (input : InstalledInput extracted_kind) : Prop :=
    fast_path_precondition extracted_kind (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard.
    apply get_iter_guard_sufficient.
    - apply source_installation_sound.
    - exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input)
        (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := InstalledInput extracted_kind;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch
      (input : InstalledInput extracted_kind) : Outcome :=
    dispatch_get_iter extracted_kind (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    {conditional_proof}
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      CPythonSpecialization.dispatch extracted_semantics input = {dispatch_rhs}.
  Proof.
    {dispatch_proof}
  Qed.
End {module_name}.

Print Assumptions {module_name}.extracted_guard_sufficient.
Print Assumptions {module_name}.extracted_refinement.
Print Assumptions {module_name}.extracted_deopt_preservation.
Print Assumptions
  {module_name}.extracted_conditional_contextual_refinement.
Print Assumptions {module_name}.extracted_dispatch_matches_generic.
'''


def _generate_for_iter(
    rule: SpecializationRule, *, structural: bool = False,
    normalized_rule: "NormalizedRule | None" = None,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    specs = {
        "FOR_ITER_LIST": {
            "module": "ForIterListExtracted",
            "kind": "IterList",
            "parts": (
                "unused/1", "_ITER_CHECK_LIST", "_ITER_JUMP_LIST",
                "_ITER_NEXT_LIST",
            ),
            "guards": (
                (
                    "_ITER_CHECK_LIST",
                    "Py_TYPE ( iter_o ) != & PyList_Type",
                    (1, 0), ("1", "0"),
                ),
                ("_ITER_NEXT_LIST", "result < 0", (1, 0), ("1", "0")),
            ),
            "exits": (
                (
                    "_ITER_CHECK_LIST", "EXIT_IF",
                    "Py_TYPE ( iter_o ) != & PyList_Type",
                    "specialization_guard",
                ),
                (
                    "_ITER_CHECK_LIST", "EXIT_IF",
                    "! _Py_IsOwnedByCurrentThread ( iter_o ) && ! _PyObject_GC_IS_SHARED ( iter_o )",
                    "free_threaded_retry",
                ),
                (
                    "_ITER_NEXT_LIST", "DEOPT_IF", "result < 0",
                    "specialization_guard",
                ),
            ),
            "effects": (),
            "action": ("macro", "macro:FOR_ITER_LIST"),
            "inputs": ("iter", "null_or_index"),
            "outputs": ("iter", "null_or_index", "next"),
            "fragment": "PyList_GET_ITEM",
        },
        "FOR_ITER_TUPLE": {
            "module": "ForIterTupleExtracted",
            "kind": "IterTuple",
            "parts": (
                "unused/1", "_ITER_CHECK_TUPLE", "_ITER_JUMP_TUPLE",
                "_ITER_NEXT_TUPLE",
            ),
            "guards": (
                (
                    "_ITER_CHECK_TUPLE",
                    "Py_TYPE ( iter_o ) != & PyTuple_Type",
                    (1, 0), ("1", "0"),
                ),
            ),
            "exits": (
                (
                    "_ITER_CHECK_TUPLE", "EXIT_IF",
                    "Py_TYPE ( iter_o ) != & PyTuple_Type",
                    "specialization_guard",
                ),
            ),
            "effects": (),
            "action": ("macro", "macro:FOR_ITER_TUPLE"),
            "inputs": ("iter", "null_or_index"),
            "outputs": ("iter", "null_or_index", "next"),
            "fragment": "PyTuple_GET_ITEM",
        },
        "FOR_ITER_RANGE": {
            "module": "ForIterRangeExtracted",
            "kind": "IterRange",
            "parts": (
                "unused/1", "_ITER_CHECK_RANGE", "_ITER_JUMP_RANGE",
                "_ITER_NEXT_RANGE",
            ),
            "guards": (
                (
                    "_ITER_CHECK_RANGE",
                    "Py_TYPE ( r ) != & PyRangeIter_Type",
                    (1,), ("1",),
                ),
                (
                    "_ITER_CHECK_RANGE",
                    "! _PyObject_IsUniquelyReferenced ( ( PyObject * ) r )",
                    (1,), ("1",),
                ),
            ),
            "exits": (
                (
                    "_ITER_CHECK_RANGE", "EXIT_IF",
                    "Py_TYPE ( r ) != & PyRangeIter_Type",
                    "specialization_guard",
                ),
                (
                    "_ITER_CHECK_RANGE", "EXIT_IF",
                    "! _PyObject_IsUniquelyReferenced ( ( PyObject * ) r )",
                    "specialization_guard",
                ),
            ),
            "effects": (
                (
                    "_ITER_NEXT_RANGE", "ERROR_IF", "res == NULL",
                    "python_exception",
                ),
            ),
            "action": ("macro", "macro:FOR_ITER_RANGE"),
            "inputs": ("iter", "null_or_index"),
            "outputs": ("iter", "null_or_index", "next"),
            "fragment": "PyLong_FromLong",
        },
        "FOR_ITER_GEN": {
            "module": "ForIterGenExtracted",
            "kind": "IterGen",
            "parts": (
                "_RECORD_NOS_GEN_FUNC", "unused/1", "_CHECK_PEP_523",
                "_FOR_ITER_GEN_FRAME", "_PUSH_FRAME",
            ),
            "guards": (
                ("_CHECK_PEP_523", "IS_PEP523_HOOKED ( tstate )", (), ()),
                (
                    "_FOR_ITER_GEN_FRAME",
                    "Py_TYPE ( gen ) != & PyGen_Type",
                    (1,), ("1",),
                ),
                (
                    "_FOR_ITER_GEN_FRAME",
                    "! gen_try_set_executing ( ( PyGenObject * ) gen )",
                    (1,), ("1",),
                ),
            ),
            "exits": (
                (
                    "_CHECK_PEP_523", "DEOPT_IF",
                    "IS_PEP523_HOOKED ( tstate )", "specialization_guard",
                ),
                (
                    "_FOR_ITER_GEN_FRAME", "EXIT_IF",
                    "Py_TYPE ( gen ) != & PyGen_Type",
                    "specialization_guard",
                ),
                (
                    "_FOR_ITER_GEN_FRAME", "EXIT_IF",
                    "! gen_try_set_executing ( ( PyGenObject * ) gen )",
                    "specialization_guard",
                ),
            ),
            "effects": (),
            "action": ("macro", "macro:FOR_ITER_GEN"),
            "inputs": ("nos", "tos"),
            "outputs": (),
            "fragment": "gen -> gi_iframe",
        },
        "FOR_ITER_VIRTUAL": {
            "module": "ForIterVirtualExtracted",
            "kind": "IterVirtual",
            "parts": ("unused/1", "_GUARD_TOS_NOT_NULL", "_FOR_ITER_VIRTUAL"),
            "guards": (
                (
                    "_GUARD_TOS_NOT_NULL",
                    "PyStackRef_IsNull ( null_or_index )",
                    (0,), ("0",),
                ),
            ),
            "exits": (
                (
                    "_GUARD_TOS_NOT_NULL", "EXIT_IF",
                    "PyStackRef_IsNull ( null_or_index )",
                    "specialization_guard",
                ),
            ),
            "effects": (
                (
                    "_FOR_ITER_VIRTUAL", "ERROR_NO_POP", None,
                    "python_exception",
                ),
            ),
            "action": ("uop", "_FOR_ITER_VIRTUAL"),
            "inputs": ("iter", "null_or_index"),
            "outputs": ("iter", "null_or_index", "next"),
            "fragment": "_tp_iteritem ( iter_o , index )",
        },
    }
    if structural:
        from .templates.typed_renderer_bindings import typed_renderer_bindings

        if normalized_rule is None:
            raise CodegenError(
                "structural backend requires the matched normalized rule"
            )
        normalized = normalized_rule
        try:
            bindings = dict(typed_renderer_bindings(
                "iterator.for-iter-tagged-dispatch.v1", normalized
            ))
        except ValueError as error:
            raise CodegenError(str(error)) from error
        kind = bindings.get("iterator_kind")
        candidates = tuple(
            candidate for candidate in specs.values()
            if candidate["kind"] == kind
        )
        if len(candidates) != 1:
            raise CodegenError(
                "FOR_ITER semantic variant has no unique Rocq backend"
            )
        spec = candidates[0]
    else:
        try:
            spec = specs[rule.name]
        except KeyError as error:
            raise CodegenError(f"unsupported FOR_ITER backend: {rule.name}") from error

    if rule.family != "FOR_ITER" or rule.deopt.target != "FOR_ITER":
        raise CodegenError(f"{rule.name} family/deopt changed")
    parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    if not structural and parts != spec["parts"]:
        raise CodegenError(f"{rule.name} expanded macro changed")
    guards = tuple(
        (
            guard.uop, guard.condition, guard.stack_offsets,
            guard.stack_offset_expressions,
        )
        for guard in rule.guards
    )
    structural_guards = tuple(item[1:] for item in guards)
    expected_structural_guards = tuple(item[1:] for item in spec["guards"])
    if not structural and guards != spec["guards"]:
        raise CodegenError(f"{rule.name} execution guards changed")
    exits = tuple(
        (
            exit_condition.uop, exit_condition.exit_kind,
            exit_condition.condition, exit_condition.classification,
        )
        for exit_condition in rule.exits
    )
    structural_exits = tuple(item[1:] for item in exits)
    expected_structural_exits = tuple(item[1:] for item in spec["exits"])
    if not structural and exits != spec["exits"]:
        raise CodegenError(f"{rule.name} exits changed")
    effects = tuple(
        (effect.uop, effect.primitive, effect.condition, effect.classification)
        for effect in rule.runtime_effects
    )
    structural_effects = tuple(item[1:] for item in effects)
    expected_structural_effects = tuple(item[1:] for item in spec["effects"])
    if not structural and effects != spec["effects"]:
        raise CodegenError(f"{rule.name} runtime effects changed")
    action = rule.fast_action
    expected_contract = (
        f"trusted:macro:{action.uop.removeprefix('macro:')}"
        if action.kind == "macro"
        else f"trusted:uop:{action.uop}"
    )
    if structural:
        if action.trusted_contract != expected_contract:
            raise CodegenError(f"{rule.name} action contract changed")
    elif (
        (action.kind, action.uop) != spec["action"]
        or action.inputs != spec["inputs"]
        or action.outputs != spec["outputs"]
        or action.trusted_contract != expected_contract
        or spec["fragment"] not in action.body
    ):
        raise CodegenError(f"{rule.name} fast action changed")

    module_name = spec["module"]
    kind = spec["kind"]
    generic_definition = '''  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    generic_for_iter (extracted_state input).'''
    refinement_proof = '''intros input Hguard.
    apply source_generic_step_sound.
    exact Hguard.'''
    conditional_proof = '''intros input.
    apply dispatch_for_iter_matches_generic.
    apply source_installation_sound.'''
    dispatch_rhs = "generic_for_iter (extracted_state input)"
    dispatch_proof = '''intros input.
    change (contextual_refinement
      (CPythonSpecialization.dispatch extracted_semantics input)
      (extracted_generic input)).
    exact (CPythonSpecialization.conditional_contextual_refinement
      extracted_semantics extracted_proof_obligations input).'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation
            not in {
                "tagged-marker-iteration-dispatch",
                "iterator-object-tp-iternext-dispatch",
            }
            or generic_path_ir.value_domain
            != "ordered-for-iter-construction"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed FOR_ITER path disagrees with the source action"
            )
        generic_definition = f'''  (** The SourceEffectIR certificate binds
      the generic iterator protocol, marker producer, installer route, and
      selected fast action in one content-addressed relational slice. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_for_iter (extracted_state input).

  Theorem extracted_generic_matches_generic :
    forall input,
      extracted_generic input = generic_for_iter (extracted_state input).
  Proof.
    intros input.
    unfold extracted_generic.
    destruct (extracted_guard input) eqn:Hguard.
    - apply source_generic_step_sound. exact Hguard.
    - reflexivity.
  Qed.'''
        refinement_proof = '''intros input Hguard.
    unfold extracted_generic. rewrite Hguard. reflexivity.'''
        conditional_proof = '''intros input.
    unfold extracted_dispatch, dispatch_for_iter, extracted_generic,
      extracted_guard, extracted_specialized.
    destruct (guard_for_iter extracted_kind (extracted_state input));
      reflexivity.'''
        dispatch_rhs = "generic_for_iter (extracted_state input)"
        dispatch_proof = '''intros input.
    transitivity (extracted_generic input).
    - change (contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics input)
        (extracted_generic input)).
      exact (CPythonSpecialization.conditional_contextual_refinement
        extracted_semantics extracted_proof_obligations input).
    - apply extracted_generic_matches_generic.'''
    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}). Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_for_iter Require Import ForIter.
From CRIS.cpython_for_iter.generated Require Import
  ForIterConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module {module_name}.
  Import CPythonForIter ForIterConstructionExtracted.

  Definition source_version : string :=
    {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list(list(parts))}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition guard_logical_slot_offsets : list (list nat) :=
    {_nat_lists(tuple(guard.stack_offsets for guard in rule.guards))}.
  Definition guard_physical_offset_expressions : list (list string) :=
    {_string_lists(tuple(guard.stack_offset_expressions for guard in rule.guards))}.
  Definition runtime_effects : list string :=
    {_string_list([f"{effect.uop}:{effect.primitive}:{effect.classification}" for effect in rule.runtime_effects])}.
  Definition required_contract : string :=
    {_rocq_string(action.trusted_contract)}.

  Definition extracted_kind : ForIterKind := {kind}.
  Definition extracted_state
      (input : InstalledInput extracted_kind) : State :=
    installed_state extracted_kind input.
  Definition extracted_guard
      (input : InstalledInput extracted_kind) : bool :=
    guard_for_iter extracted_kind (extracted_state input).
  Definition extracted_specialized
      (input : InstalledInput extracted_kind) : Outcome :=
    specialized_for_iter extracted_kind (extracted_state input).
{generic_definition}
  Definition extracted_deopt
      (input : InstalledInput extracted_kind) : InstalledInput extracted_kind :=
    input.
  Definition extracted_fast_path_precondition
      (input : InstalledInput extracted_kind) : Prop :=
    fast_path_precondition extracted_kind (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard.
    apply for_iter_guard_sufficient.
    - apply source_installation_sound.
    - exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input)
        (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := InstalledInput extracted_kind;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch
      (input : InstalledInput extracted_kind) : Outcome :=
    dispatch_for_iter extracted_kind (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    {conditional_proof}
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      CPythonSpecialization.dispatch extracted_semantics input = {dispatch_rhs}.
  Proof.
    {dispatch_proof}
  Qed.
End {module_name}.

Print Assumptions {module_name}.extracted_guard_sufficient.
Print Assumptions {module_name}.extracted_refinement.
Print Assumptions {module_name}.extracted_deopt_preservation.
Print Assumptions
  {module_name}.extracted_conditional_contextual_refinement.
Print Assumptions {module_name}.extracted_dispatch_matches_generic.
'''


def _generate_send(
    rule: SpecializationRule,
    *,
    structural: bool = False,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    specs = {
        "SEND_GEN": {
            "module": "SendGenExtracted",
            "kind": "SendGen",
            "parts": (
                "unused/1", "_RECORD_3OS_GEN_FUNC", "_CHECK_PEP_523",
                "_SEND_GEN_FRAME", "_PUSH_FRAME",
            ),
            "guards": (
                ("_CHECK_PEP_523", "IS_PEP523_HOOKED ( tstate )", (), ()),
                (
                    "_SEND_GEN_FRAME",
                    "Py_TYPE ( gen ) != & PyGen_Type && Py_TYPE ( gen ) != & PyCoro_Type",
                    (2, 0), ("2", "0"),
                ),
                (
                    "_SEND_GEN_FRAME",
                    "! gen_try_set_executing ( ( PyGenObject * ) gen )",
                    (2, 0), ("2", "0"),
                ),
            ),
            "exits": (
                (
                    "_CHECK_PEP_523", "DEOPT_IF",
                    "IS_PEP523_HOOKED ( tstate )", "specialization_guard",
                ),
                (
                    "_SEND_GEN_FRAME", "EXIT_IF",
                    "Py_TYPE ( gen ) != & PyGen_Type && Py_TYPE ( gen ) != & PyCoro_Type",
                    "specialization_guard",
                ),
                (
                    "_SEND_GEN_FRAME", "EXIT_IF",
                    "! gen_try_set_executing ( ( PyGenObject * ) gen )",
                    "specialization_guard",
                ),
            ),
            "effects": (),
            "action": ("macro", "macro:SEND_GEN"),
            "inputs": ("gen", "nos", "tos"),
            "outputs": (),
            "fragment": "gen -> gi_iframe",
        },
        "SEND_VIRTUAL": {
            "module": "SendVirtualExtracted",
            "kind": "SendVirtual",
            "parts": (
                "unused/1", "_GUARD_TOS_IS_NONE", "_GUARD_NOS_NOT_NULL",
                "_SEND_VIRTUAL",
            ),
            "guards": (
                (
                    "_GUARD_TOS_IS_NONE", "! PyStackRef_IsNone ( val )",
                    (0,), ("0",),
                ),
                (
                    "_GUARD_NOS_NOT_NULL", "PyStackRef_IsNull ( nos )",
                    (1,), ("1",),
                ),
            ),
            "exits": (
                (
                    "_GUARD_TOS_IS_NONE", "EXIT_IF",
                    "! PyStackRef_IsNone ( val )", "specialization_guard",
                ),
                (
                    "_GUARD_NOS_NOT_NULL", "EXIT_IF",
                    "PyStackRef_IsNull ( nos )", "specialization_guard",
                ),
            ),
            "effects": (
                ("_SEND_VIRTUAL", "ERROR_NO_POP", None, "python_exception"),
            ),
            "action": ("uop", "_SEND_VIRTUAL"),
            "inputs": ("iter", "null_or_index", "none"),
            "outputs": ("iter", "null_or_index", "next"),
            "fragment": "_tp_iteritem ( iter_o , index )",
        },
        "SEND_ASYNC_GEN": {
            "module": "SendAsyncGenExtracted",
            "kind": "SendAsyncGen",
            "parts": (
                "unused/1", "_GUARD_3OS_ASYNC_GEN_ASEND",
                "_SEND_ASYNC_GEN",
            ),
            "guards": (
                (
                    "_GUARD_3OS_ASYNC_GEN_ASEND",
                    "! PyAsyncGenASend_CheckExact ( iter_o )",
                    (2,), ("2",),
                ),
            ),
            "exits": (
                (
                    "_GUARD_3OS_ASYNC_GEN_ASEND", "EXIT_IF",
                    "! PyAsyncGenASend_CheckExact ( iter_o )",
                    "specialization_guard",
                ),
            ),
            "effects": (
                ("_SEND_ASYNC_GEN", "ERROR_NO_POP", None, "python_exception"),
            ),
            "action": ("uop", "_SEND_ASYNC_GEN"),
            "inputs": ("iter", "null_in", "v"),
            "outputs": ("asend", "null_out", "retval"),
            "fragment": "_PyAsyncGenASend_Send ( iter_o , val , & retval_o )",
        },
    }
    parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    action = rule.fast_action
    if structural:
        from .templates.families.send import (
            SEND_ASYNC,
            SEND_GEN,
            SEND_VIRTUAL,
            _PARTS as SEND_PARTS,
        )
        from .templates.normalize import normalize_rule

        normalized = normalize_rule(rule)
        variants = (SEND_GEN, SEND_VIRTUAL, SEND_ASYNC)
        matches = tuple(
            variant
            for variant in variants
            if normalized.action.semantic_features == variant.action_features
            and normalized.action.kind == variant.action_kind
        )
        if len(matches) != 1:
            raise CodegenError("SEND structure does not select one proof variant")
        variant = matches[0]
        canonical = {
            SEND_GEN.variant_id: "SEND_GEN",
            SEND_VIRTUAL.variant_id: "SEND_VIRTUAL",
            SEND_ASYNC.variant_id: "SEND_ASYNC_GEN",
        }[variant.variant_id]
        spec = specs[canonical]
        expected_contract = (
            f"trusted:macro:{action.uop.removeprefix('macro:')}"
            if action.kind == "macro"
            else f"trusted:uop:{action.uop}"
        )
        if rule.family != "SEND" or rule.deopt.target != "SEND":
            raise CodegenError("SEND family/deopt changed")
        roles = tuple(part.role for part in normalized.parts)
        generator_parts_ok = (
            roles.count("inline-cache-skip") == 1
            and sum(role.startswith("guard:") for role in roles) == 2
            and roles.count("cleanup-pop") == 1
            and roles.count("auxiliary") <= 1
            and all(
                role in {"inline-cache-skip", "cleanup-pop", "auxiliary"}
                or role.startswith("guard:")
                for role in roles
            )
        )
        generator_offsets_ok = (
            len(normalized.guards) == 3
            and not normalized.guards[0].stack_offsets
            and not normalized.guards[0].physical_offsets
            and all(
                guard.stack_offsets in {(1, 0), (2, 0)}
                and guard.physical_offsets in {("1", "0"), ("2", "0")}
                for guard in normalized.guards[1:]
            )
        )
        common_binding_changed = (
            tuple(g.semantic_kind for g in normalized.guards)
            != variant.guard_semantic_kinds
            or any(
                g.exit_kind not in {"EXIT_IF", "DEOPT_IF"}
                for g in normalized.guards
            )
            or len(normalized.exits) != len(normalized.guards)
            or any(
                item.exit_kind not in {"EXIT_IF", "DEOPT_IF"}
                or item.classification != "specialization_guard"
                for item in normalized.exits
            )
            or tuple(
                (item.role, item.primitive, item.classification)
                for item in normalized.runtime_effects
            ) != variant.runtime_effects
            or normalized.action.input_arity not in (
                {0, variant.action_input_arity}
                if variant is SEND_GEN else {variant.action_input_arity}
            )
            or normalized.action.output_arity != variant.action_output_arity
            or action.trusted_contract != expected_contract
        )
        variant_binding_changed = (
            (not generator_parts_ok or not generator_offsets_ok)
            if variant is SEND_GEN
            else (
                normalized.parts != SEND_PARTS[variant.variant_id]
                or tuple(g.predicate for g in normalized.guards)
                != variant.guard_predicates
                or tuple(g.condition for g in normalized.guards)
                != variant.guard_conditions
                or tuple(g.stack_offsets for g in normalized.guards)
                != variant.guard_offsets
                or tuple(g.physical_offsets for g in normalized.guards)
                != variant.guard_physical_offsets
            )
        )
        if common_binding_changed or variant_binding_changed:
            raise CodegenError("SEND structural proof binding changed")
    else:
        try:
            spec = specs[rule.name]
        except KeyError as error:
            raise CodegenError(f"unsupported SEND backend: {rule.name}") from error
        if rule.family != "SEND" or rule.deopt.target != "SEND":
            raise CodegenError(f"{rule.name} family/deopt changed")
        if parts != spec["parts"]:
            raise CodegenError(f"{rule.name} expanded macro changed")
        guards = tuple(
            (
                guard.uop, guard.condition, guard.stack_offsets,
                guard.stack_offset_expressions,
            )
            for guard in rule.guards
        )
        if guards != spec["guards"]:
            raise CodegenError(f"{rule.name} execution guards changed")
        exits = tuple(
            (
                exit_condition.uop, exit_condition.exit_kind,
                exit_condition.condition, exit_condition.classification,
            )
            for exit_condition in rule.exits
        )
        if exits != spec["exits"]:
            raise CodegenError(f"{rule.name} exits changed")
        effects = tuple(
            (effect.uop, effect.primitive, effect.condition, effect.classification)
            for effect in rule.runtime_effects
        )
        if effects != spec["effects"]:
            raise CodegenError(f"{rule.name} runtime effects changed")
        expected_contract = (
            f"trusted:macro:{rule.name}"
            if action.kind == "macro"
            else f"trusted:uop:{action.uop}"
        )
        if (
            (action.kind, action.uop) != spec["action"]
            or action.inputs != spec["inputs"]
            or action.outputs != spec["outputs"]
            or action.trusted_contract != expected_contract
            or spec["fragment"] not in action.body
        ):
            raise CodegenError(f"{rule.name} fast action changed")

    module_name = spec["module"]
    kind = spec["kind"]
    generic_definition = '''  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    generic_send (extracted_state input).'''
    refinement_proof = '''intros input Hguard.
    apply source_generic_step_sound.
    exact Hguard.'''
    conditional_proof = '''intros input.
    apply dispatch_send_matches_generic.
    apply source_installation_sound.'''
    dispatch_rhs = "generic_send (extracted_state input)"
    dispatch_proof = '''intros input.
    change (contextual_refinement
      (CPythonSpecialization.dispatch extracted_semantics input)
      (extracted_generic input)).
    exact (CPythonSpecialization.conditional_contextual_refinement
      extracted_semantics extracted_proof_obligations input).'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation != "ordered-send-dispatch"
            or generic_path_ir.value_domain != "ordered-send-construction"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed SEND path disagrees with the source action"
            )
        generic_definition = f'''  (** The SourceEffectIR certificate binds
      the generic SEND dispatch, marker producer, installer route, and
      selected fast action by source content. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_send (extracted_state input).

  Theorem extracted_generic_matches_generic :
    forall input,
      extracted_generic input = generic_send (extracted_state input).
  Proof.
    intros input.
    unfold extracted_generic.
    destruct (extracted_guard input) eqn:Hguard.
    - apply source_generic_step_sound. exact Hguard.
    - reflexivity.
  Qed.'''
        refinement_proof = '''intros input Hguard.
    unfold extracted_generic. rewrite Hguard. reflexivity.'''
        conditional_proof = '''intros input.
    unfold extracted_dispatch, dispatch_send, extracted_generic,
      extracted_guard, extracted_specialized.
    destruct (guard_send extracted_kind (extracted_state input));
      reflexivity.'''
        dispatch_rhs = "generic_send (extracted_state input)"
        dispatch_proof = '''intros input.
    transitivity (extracted_generic input).
    - change (contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics input)
        (extracted_generic input)).
      exact (CPythonSpecialization.conditional_contextual_refinement
        extracted_semantics extracted_proof_obligations input).
    - apply extracted_generic_matches_generic.'''
    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}). Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_send Require Import Send.
From CRIS.cpython_send.generated Require Import SendConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module {module_name}.
  Import CPythonSend SendConstructionExtracted.

  Definition source_version : string :=
    {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list(list(parts))}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition guard_logical_slot_offsets : list (list nat) :=
    {_nat_lists(tuple(guard.stack_offsets for guard in rule.guards))}.
  Definition guard_physical_offset_expressions : list (list string) :=
    {_string_lists(tuple(guard.stack_offset_expressions for guard in rule.guards))}.
  Definition runtime_effects : list string :=
    {_string_list([f"{effect.uop}:{effect.primitive}:{effect.classification}" for effect in rule.runtime_effects])}.
  Definition required_contract : string :=
    {_rocq_string(action.trusted_contract)}.

  Definition extracted_kind : SendKind := {kind}.
  Definition extracted_state
      (input : InstalledInput extracted_kind) : State :=
    installed_state extracted_kind input.
  Definition extracted_guard
      (input : InstalledInput extracted_kind) : bool :=
    guard_send extracted_kind (extracted_state input).
  Definition extracted_specialized
      (input : InstalledInput extracted_kind) : Outcome :=
    specialized_send extracted_kind (extracted_state input).
{generic_definition}
  Definition extracted_deopt
      (input : InstalledInput extracted_kind) : InstalledInput extracted_kind :=
    input.
  Definition extracted_fast_path_precondition
      (input : InstalledInput extracted_kind) : Prop :=
    fast_path_precondition extracted_kind (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard.
    apply send_guard_sufficient.
    - apply source_installation_sound.
    - exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input)
        (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := InstalledInput extracted_kind;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch
      (input : InstalledInput extracted_kind) : Outcome :=
    dispatch_send extracted_kind (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    {conditional_proof}
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      CPythonSpecialization.dispatch extracted_semantics input = {dispatch_rhs}.
  Proof.
    {dispatch_proof}
  Qed.
End {module_name}.

Print Assumptions {module_name}.extracted_guard_sufficient.
Print Assumptions {module_name}.extracted_refinement.
Print Assumptions {module_name}.extracted_deopt_preservation.
Print Assumptions {module_name}.extracted_conditional_contextual_refinement.
Print Assumptions {module_name}.extracted_dispatch_matches_generic.
'''


def _generate_load_super_attr(
    rule: SpecializationRule, *, structural: bool = False,
    normalized_rule: "NormalizedRule | None" = None,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    specs = {
        "LOAD_SUPER_ATTR_ATTR": {
            "module": "LoadSuperAttrAttrExtracted",
            "kind": "SuperAttrPlain",
            "parts": ("unused/1", "_LOAD_SUPER_ATTR_ATTR"),
            "guard_uop": "_LOAD_SUPER_ATTR_ATTR",
            "action_uop": "_LOAD_SUPER_ATTR_ATTR",
            "effect": (
                "_LOAD_SUPER_ATTR_ATTR",
                "ERROR_IF",
                "attr == NULL",
                "python_exception",
            ),
            "outputs": ("attr_st",),
            "body_fragments": (
                "_PySuper_Lookup",
                "name , NULL",
                "DECREF_INPUTS",
                "ERROR_IF",
            ),
        },
        "LOAD_SUPER_ATTR_METHOD": {
            "module": "LoadSuperAttrMethodExtracted",
            "kind": "SuperAttrMethod",
            "parts": (
                "_RECORD_NOS",
                "unused/1",
                "_GUARD_LOAD_SUPER_ATTR_METHOD",
                "_LOAD_SUPER_ATTR_METHOD",
            ),
            "guard_uop": "_GUARD_LOAD_SUPER_ATTR_METHOD",
            "action_uop": "_LOAD_SUPER_ATTR_METHOD",
            "effect": (
                "_LOAD_SUPER_ATTR_METHOD",
                "ERROR_NO_POP",
                None,
                "python_exception",
            ),
            "outputs": ("attr", "self_or_null"),
            "body_fragments": (
                "_PySuper_Lookup",
                "method_found_ptr",
                "PyObject_GenericGetAttr",
                "self_or_null = self_st",
                "self_or_null = PyStackRef_NULL",
                "ERROR_NO_POP",
            ),
        },
    }
    if structural:
        from .templates.typed_renderer_bindings import typed_renderer_bindings

        if normalized_rule is None:
            raise CodegenError(
                "structural backend requires the matched normalized rule"
            )
        normalized = normalized_rule
        try:
            bindings = dict(typed_renderer_bindings(
                "load-super-attr.compiler-certified-context.v1", normalized
            ))
        except ValueError as error:
            raise CodegenError(str(error)) from error
        kind = bindings.get("load_super_attr_kind")
        candidates = tuple(
            candidate for candidate in specs.values()
            if candidate["kind"] == kind
        )
        if len(candidates) != 1:
            raise CodegenError(
                "LOAD_SUPER_ATTR semantic variant has no unique Rocq backend"
            )
        spec = candidates[0]
    else:
        try:
            spec = specs[rule.name]
        except KeyError as error:
            raise CodegenError(
                f"unsupported LOAD_SUPER_ATTR backend: {rule.name}"
            ) from error
    if rule.family != "LOAD_SUPER_ATTR" or rule.deopt.target != "LOAD_SUPER_ATTR":
        raise CodegenError(f"{rule.name} family/deopt changed")
    parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    if not structural and parts != spec["parts"]:
        raise CodegenError(f"{rule.name} expanded macro changed: {parts}")
    if structural:
        if spec["kind"] == "SuperAttrPlain":
            valid_parts = (
                len(rule.parts) == 2
                and isinstance(rule.parts[0], SkipPart)
                and rule.parts[0].size == 1
                and isinstance(rule.parts[1], UopPart)
                and rule.parts[1].name == rule.fast_action.uop
            )
        else:
            valid_parts = (
                (
                    len(rule.parts) == 2
                    and isinstance(rule.parts[0], SkipPart)
                    and rule.parts[0].size == 1
                    and isinstance(rule.parts[1], UopPart)
                    and rule.parts[1].name == rule.fast_action.uop
                )
                or (
                    len(rule.parts) == 4
                    and isinstance(rule.parts[0], UopPart)
                    and tuple(rule.parts[0].annotations) == ("tier2",)
                    and isinstance(rule.parts[1], SkipPart)
                    and rule.parts[1].size == 1
                    and isinstance(rule.parts[2], UopPart)
                    and isinstance(rule.parts[3], UopPart)
                    and rule.parts[3].name == rule.fast_action.uop
                )
            )
        if not valid_parts:
            raise CodegenError("LOAD_SUPER_ATTR structural part protocol changed")

    expected_guards = (
        (
            spec["guard_uop"],
            "global_super != ( PyObject * ) & PySuper_Type",
            (2, 1, 0) if spec["kind"] == "SuperAttrPlain" else (2, 1),
            ("2", "1", "0") if spec["kind"] == "SuperAttrPlain" else ("2", "1"),
        ),
        (
            spec["guard_uop"],
            "! PyType_Check ( class )",
            (2, 1, 0) if spec["kind"] == "SuperAttrPlain" else (2, 1),
            ("2", "1", "0") if spec["kind"] == "SuperAttrPlain" else ("2", "1"),
        ),
    )
    guards = tuple(
        (
            guard.uop,
            guard.condition,
            guard.stack_offsets,
            guard.stack_offset_expressions,
        )
        for guard in rule.guards
    )
    if structural:
        structural_guards = tuple(
            (
                guard.condition,
                guard.stack_offsets,
                guard.stack_offset_expressions,
            )
            for guard in rule.guards
        )
        guards_match = (
            tuple(condition for condition, _, _ in structural_guards)
            == tuple(condition for _, condition, _, _ in expected_guards)
            and all(
                offsets in {(2, 1), (2, 1, 0)}
                and expressions in {("2", "1"), ("2", "1", "0")}
                for _, offsets, expressions in structural_guards
            )
            and len({guard.uop for guard in rule.guards}) == 1
            and (
                spec["kind"] != "SuperAttrPlain"
                or rule.guards[0].uop == rule.fast_action.uop
            )
        )
    else:
        guards_match = guards == expected_guards
    if not guards_match:
        raise CodegenError(f"{rule.name} execution guards changed: {guards}")
    exits = tuple(
        (
            exit_condition.uop,
            exit_condition.exit_kind,
            exit_condition.condition,
            exit_condition.classification,
        )
        for exit_condition in rule.exits
    )
    expected_exits = tuple(
        (
            rule.guards[index].uop if structural else uop,
            rule.exits[index].exit_kind if structural else "EXIT_IF",
            condition,
            "specialization_guard",
        )
        for index, (uop, condition, _offsets, _expressions)
        in enumerate(expected_guards)
    )
    if exits != expected_exits:
        raise CodegenError(f"{rule.name} exits changed")
    effects = tuple(
        (effect.uop, effect.primitive, effect.condition, effect.classification)
        for effect in rule.runtime_effects
    )
    expected_effect = (
        rule.fast_action.uop if structural else spec["effect"][0],
        *spec["effect"][1:],
    )
    if effects != (expected_effect,):
        raise CodegenError(f"{rule.name} runtime effects changed: {effects}")

    action = rule.fast_action
    if (
        action.kind != "uop"
        or (not structural and action.uop != spec["action_uop"])
        or len(action.inputs) != 3
        or len(action.outputs) != len(spec["outputs"])
        or action.trusted_contract != f"trusted:uop:{action.uop}"
    ):
        raise CodegenError(f"{rule.name} fast action changed")
    if not structural:
        for fragment in spec["body_fragments"]:
            if fragment not in action.body:
                raise CodegenError(
                    f"{rule.name} fast body changed: {fragment}"
                )

    module_name = spec["module"]
    kind = spec["kind"]
    if kind == "SuperAttrPlain":
        observation_statement = """extracted_dispatch input =
      extracted_generic input"""
    else:
        observation_statement = """observe_method (extracted_dispatch input) =
      observe_method (extracted_generic input)"""
    generic_definition = '''  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    generic_load_super_attr extracted_kind (extracted_state input).'''
    refinement_proof = '''intros input Hguard.
    apply source_generic_context_sound. exact Hguard.'''
    conditional_proof = '''intros input.
    apply dispatch_matches_generic.
    apply source_installation_sound.'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation
            != "super-attribute-lookup-with-descriptor-and-call-effects"
            or generic_path_ir.value_domain
            != "load-super-attr-construction"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed LOAD_SUPER_ATTR path disagrees with the source action"
            )
        generic_definition = f'''  (** Compiler context, generic lookup,
      installer selection, and the direct super action are bound by this
      SourceEffectIR path. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_load_super_attr extracted_kind (extracted_state input).'''
        refinement_proof = '''intros input Hguard.
    unfold extracted_generic. rewrite Hguard. reflexivity.'''
        conditional_proof = '''intros input.
    unfold extracted_dispatch, CPythonLoadSuperAttr.dispatch,
      extracted_generic, extracted_guard, extracted_specialized.
    destruct (guard_super_attr extracted_kind (extracted_state input));
      reflexivity.'''
    return f'''(** Generated from [{rule.name}] in CPython
    {rule.source.cpython_version} ({rule.source.commit}). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_load_super_attr Require Import LoadSuperAttr.
From CRIS.cpython_load_super_attr.generated Require Import
  LoadSuperAttrConstructionExtracted.

Import ListNotations.
Open Scope string_scope.

Module {module_name}.
  Import CPythonLoadSuperAttr LoadSuperAttrConstructionExtracted.

  Definition source_version : string :=
    {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list(list(parts if structural else spec["parts"]))}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition runtime_effects : list string :=
    {_string_list([f"{effect.uop}:{effect.primitive}:{effect.classification}" for effect in rule.runtime_effects])}.
  Definition required_contract : string :=
    {_rocq_string(action.trusted_contract)}.

  Definition extracted_kind : SuperAttrKind := {kind}.
  Definition extracted_state
      (input : InstalledInput extracted_kind) : State :=
    installed_state extracted_kind input.
  Definition extracted_guard
      (input : InstalledInput extracted_kind) : bool :=
    guard_super_attr extracted_kind (extracted_state input).
  Definition extracted_specialized
      (input : InstalledInput extracted_kind) : Outcome :=
    specialized_super_attr extracted_kind (extracted_state input).
{generic_definition}
  Definition extracted_deopt
      (input : InstalledInput extracted_kind) : InstalledInput extracted_kind :=
    input.
  Definition extracted_fast_path_precondition
      (input : InstalledInput extracted_kind) : Prop :=
    fast_path_precondition extracted_kind (extracted_state input).
  Definition extracted_contextual_refinement : Outcome -> Outcome -> Prop :=
    contextual_refinement extracted_kind.

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard.
    apply super_attr_guard_sufficient. exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      extracted_contextual_refinement
        (extracted_specialized input) (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      extracted_contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := InstalledInput extracted_kind;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement :=
         extracted_contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch
      (input : InstalledInput extracted_kind) : Outcome :=
    dispatch extracted_kind (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      extracted_contextual_refinement
        (extracted_dispatch input) (extracted_generic input).
  Proof.
    {conditional_proof}
  Qed.

  Theorem extracted_dispatch_observation_matches_generic :
    forall input,
      {observation_statement}.
  Proof.
    intros input.
    pose proof
      (extracted_conditional_contextual_refinement input) as Hrefinement.
    exact Hrefinement.
  Qed.
End {module_name}.

Print Assumptions {module_name}.extracted_guard_sufficient.
Print Assumptions {module_name}.extracted_refinement.
Print Assumptions {module_name}.extracted_deopt_preservation.
Print Assumptions
  {module_name}.extracted_conditional_contextual_refinement.
Print Assumptions
  {module_name}.extracted_dispatch_observation_matches_generic.
'''


def _generate_unicode_add(
    rule: SpecializationRule,
    *,
    structural: bool = False,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    specs = {
        "BINARY_OP_ADD_UNICODE": {
            "module": "BinaryOpAddUnicodeExtracted",
            "kind": "UnicodeAddPlain",
            "fast_uop": "_BINARY_OP_ADD_UNICODE",
            "helper": "PyUnicode_Concat",
            "parts": (
                "_GUARD_TOS_UNICODE",
                "_GUARD_NOS_UNICODE",
                "unused/5",
                "_BINARY_OP_ADD_UNICODE",
                "_POP_TOP_UNICODE",
                "_POP_TOP_UNICODE",
            ),
            "third_guard": None,
            "effect": (
                "_BINARY_OP_ADD_UNICODE",
                "ERROR_NO_POP",
                None,
                "python_exception",
            ),
            "outputs": ("res", "l", "r"),
            "body_fragments": (
                "PyUnicode_Concat",
                "ERROR_NO_POP",
                "INPUTS_DEAD",
            ),
        },
        "BINARY_OP_INPLACE_ADD_UNICODE": {
            "module": "BinaryOpInplaceAddUnicodeExtracted",
            "kind": "UnicodeAddInplace",
            "fast_uop": "_BINARY_OP_INPLACE_ADD_UNICODE",
            "helper": "PyUnicode_Append",
            "parts": (
                "_GUARD_TOS_UNICODE",
                "_GUARD_NOS_UNICODE",
                "unused/5",
                "_BINARY_OP_INPLACE_ADD_UNICODE",
            ),
            "third_guard": (
                "_BINARY_OP_INPLACE_ADD_UNICODE",
                "PyStackRef_AsPyObjectBorrow ( * target_local ) != left_o",
                (1, 0),
                ("1", "0"),
            ),
            "effect": (
                "_BINARY_OP_INPLACE_ADD_UNICODE",
                "ERROR_IF",
                "temp == NULL",
                "python_exception",
            ),
            "outputs": ("res",),
            "body_fragments": (
                "next_instr -> op . code == STORE_FAST",
                "PyStackRef_CLOSE_SPECIALIZED",
                "PyUnicode_Append",
                "* target_local = PyStackRef_NULL",
                "ERROR_IF",
            ),
        },
    }
    action = rule.fast_action
    if structural:
        from .templates.families.unicode_add import (
            UNICODE_ADD_INPLACE,
            UNICODE_ADD_INPLACE_CONSUMING,
            UNICODE_ADD_PLAIN,
            UNICODE_ADD_PLAIN_CONSUMING,
            _INPLACE_PARTS,
            _INPLACE_CONSUMING_PARTS,
            _PLAIN_PARTS,
            _PLAIN_CONSUMING_PARTS,
        )
        from .templates.normalize import normalize_rule

        normalized = normalize_rule(rule)
        variants = (
            UNICODE_ADD_PLAIN,
            UNICODE_ADD_INPLACE,
            UNICODE_ADD_PLAIN_CONSUMING,
            UNICODE_ADD_INPLACE_CONSUMING,
        )
        matches = tuple(
            variant
            for variant in variants
            if normalized.action.semantic_features == variant.action_features
            and normalized.action.output_arity == variant.action_output_arity
        )
        if len(matches) != 1:
            raise CodegenError(
                "unicode-add structure does not select one proof variant"
            )
        variant = matches[0]
        canonical = {
            UNICODE_ADD_PLAIN.variant_id: "BINARY_OP_ADD_UNICODE",
            UNICODE_ADD_INPLACE.variant_id: "BINARY_OP_INPLACE_ADD_UNICODE",
            UNICODE_ADD_PLAIN_CONSUMING.variant_id: "BINARY_OP_ADD_UNICODE",
            UNICODE_ADD_INPLACE_CONSUMING.variant_id:
                "BINARY_OP_INPLACE_ADD_UNICODE",
        }[variant.variant_id]
        spec = dict(specs[canonical])
        expected_parts = {
            UNICODE_ADD_PLAIN.variant_id: _PLAIN_PARTS,
            UNICODE_ADD_INPLACE.variant_id: _INPLACE_PARTS,
            UNICODE_ADD_PLAIN_CONSUMING.variant_id: _PLAIN_CONSUMING_PARTS,
            UNICODE_ADD_INPLACE_CONSUMING.variant_id: _INPLACE_CONSUMING_PARTS,
        }[variant.variant_id]
        if (
            rule.family != "BINARY_OP"
            or rule.deopt.target != "BINARY_OP"
            or normalized.parts != expected_parts
            or tuple(g.predicate for g in normalized.guards)
            != variant.guard_predicates
            or tuple(g.condition for g in normalized.guards)
            != variant.guard_conditions
            or tuple(g.semantic_kind for g in normalized.guards)
            != variant.guard_semantic_kinds
            or tuple(g.exit_kind for g in normalized.guards)
            != variant.guard_exit_kinds
            or tuple(g.stack_offsets for g in normalized.guards)
            != variant.guard_offsets
            or tuple(g.physical_offsets for g in normalized.guards)
            != variant.guard_physical_offsets
            or tuple(
                (item.role, item.exit_kind, item.classification)
                for item in normalized.exits
            ) != variant.exit_protocol
            or tuple(
                (item.role, item.primitive, item.classification)
                for item in normalized.runtime_effects
            ) != variant.runtime_effects
            or normalized.action.kind != "uop"
            or normalized.action.semantic_boundary != "direct-uop"
            or normalized.action.input_arity != variant.action_input_arity
            or action.trusted_contract != f"trusted:uop:{action.uop}"
        ):
            raise CodegenError("unicode-add structural proof binding changed")
        spec["parts"] = tuple(
            getattr(part, "name", "flush") for part in rule.parts
        )
    else:
        try:
            spec = specs[rule.name]
        except KeyError as error:
            raise CodegenError(
                f"unsupported unicode-add backend: {rule.name}"
            ) from error
        if rule.family != "BINARY_OP" or rule.deopt.target != "BINARY_OP":
            raise CodegenError(f"{rule.name} family/deopt changed")
        parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
        if parts != spec["parts"]:
            raise CodegenError(f"{rule.name} expanded macro changed")

        expected_guards = [
            (
                "_GUARD_TOS_UNICODE",
                "! PyUnicode_CheckExact ( value_o )",
                (0,),
                ("0",),
            ),
            (
                "_GUARD_NOS_UNICODE",
                "! PyUnicode_CheckExact ( o )",
                (1,),
                ("1",),
            ),
        ]
        if spec["third_guard"] is not None:
            expected_guards.append(spec["third_guard"])
        guards = [
            (
                guard.uop,
                guard.condition,
                guard.stack_offsets,
                guard.stack_offset_expressions,
            )
            for guard in rule.guards
        ]
        if guards != expected_guards:
            raise CodegenError(f"{rule.name} execution guards changed")

        exits = tuple(
            (
                exit_condition.uop,
                exit_condition.exit_kind,
                exit_condition.condition,
                exit_condition.classification,
            )
            for exit_condition in rule.exits
        )
        expected_exits = tuple(
            (uop, "EXIT_IF", condition, "specialization_guard")
            for uop, condition, _offsets, _expressions in expected_guards
        )
        if exits != expected_exits:
            raise CodegenError(f"{rule.name} exits changed")
        effects = tuple(
            (effect.uop, effect.primitive, effect.condition, effect.classification)
            for effect in rule.runtime_effects
        )
        if effects != (spec["effect"],):
            raise CodegenError(f"{rule.name} runtime effects changed")

        if (
            (action.kind, action.uop) != ("uop", spec["fast_uop"])
            or action.inputs != ("left", "right")
            or action.outputs != spec["outputs"]
            or action.trusted_contract != f"trusted:uop:{spec['fast_uop']}"
        ):
            raise CodegenError(f"{rule.name} fast action changed")
        for fragment in spec["body_fragments"]:
            if fragment not in action.body:
                raise CodegenError(f"{rule.name} fast body changed: {fragment}")

    module_name = spec["module"]
    kind = spec["kind"]
    generic_definition = '''  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    generic_binary_add extracted_kind (extracted_state input).'''
    refinement_proof = (
        "intros input Hguard. apply source_generic_step_sound. exact Hguard."
    )
    conditional_proof = '''intros input.
    apply dispatch_unicode_add_matches_generic.
    exact (installed_precondition extracted_kind input).'''
    dispatch_rhs = (
        "generic_binary_add extracted_kind (extracted_state input)"
    )
    dispatch_proof = '''intros input.
    exact (CPythonSpecialization.conditional_contextual_refinement
      extracted_semantics extracted_proof_obligations input).'''
    if generic_path_ir is not None:
        expected_operation = (
            "unicode-add-value-observation"
            if kind == "UnicodeAddPlain"
            else "unicode-inplace-add-store-observation"
        )
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation != expected_operation
            or generic_path_ir.value_domain != "unicode-add-construction"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed Unicode-add path disagrees with the "
                "source action"
            )
        generic_definition = f'''  (** The generic number/sequence slot path,
      Unicode action, and installer route are SourceEffect-bound. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_binary_add extracted_kind (extracted_state input).'''
        refinement_proof = (
            "intros input Hguard. unfold extracted_generic. "
            "rewrite Hguard. reflexivity."
        )
        conditional_proof = '''intros input.
    unfold extracted_dispatch, dispatch_unicode_add, extracted_generic,
      extracted_guard, extracted_specialized.
    destruct (runtime_guard extracted_kind (extracted_state input));
      reflexivity.'''
        dispatch_rhs = (
            "generic_binary_add extracted_kind (extracted_state input)"
        )
        dispatch_proof = '''intros input.
    change ((if extracted_guard input
      then extracted_specialized input
      else extracted_generic (extracted_deopt input)) =
      generic_binary_add extracted_kind (extracted_state input)).
    destruct (extracted_guard input) eqn:Hguard.
    - unfold extracted_specialized.
      apply unicode_add_refinement.
      + exact (installed_precondition extracted_kind input).
      + exact Hguard.
    - unfold extracted_deopt, extracted_generic.
      rewrite Hguard. reflexivity.'''
    return f'''(** Generated from [{rule.name}] in CPython
    {rule.source.cpython_version} ({rule.source.commit}). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_unicode_add Require Import UnicodeAdd.
From CRIS.cpython_unicode_add.generated Require Import
  UnicodeAddConstructionExtracted.

Import ListNotations.
Open Scope string_scope.

Module {module_name}.
  Import CPythonUnicodeAdd UnicodeAddConstructionExtracted.

  Definition source_version : string :=
    {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list(list(spec["parts"]))}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition runtime_effects : list string :=
    {_string_list([f"{effect.uop}:{effect.primitive}:{effect.classification}" for effect in rule.runtime_effects])}.
  Definition required_contract : string :=
    {_rocq_string(action.trusted_contract)}.

  Definition extracted_kind : UnicodeAddKind := {kind}.
  Definition extracted_state
      (input : InstalledInput extracted_kind) : State :=
    installed_state extracted_kind input.
  Definition extracted_guard
      (input : InstalledInput extracted_kind) : bool :=
    runtime_guard extracted_kind (extracted_state input).
  Definition extracted_specialized
      (input : InstalledInput extracted_kind) : Outcome :=
    specialized_unicode_add extracted_kind (extracted_state input).
{generic_definition}
  Definition extracted_deopt
      (input : InstalledInput extracted_kind) : InstalledInput extracted_kind :=
    input.
  Definition extracted_fast_path_precondition
      (input : InstalledInput extracted_kind) : Prop :=
    fast_path_precondition extracted_kind (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard. apply unicode_add_guard_sufficient.
    - exact (installed_precondition extracted_kind input).
    - exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input)
        (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := InstalledInput extracted_kind;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch
      (input : InstalledInput extracted_kind) : Outcome :=
    dispatch_unicode_add extracted_kind (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    {conditional_proof}
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      CPythonSpecialization.dispatch extracted_semantics input =
        {dispatch_rhs}.
  Proof.
    {dispatch_proof}
  Qed.
End {module_name}.

Print Assumptions {module_name}.extracted_guard_sufficient.
Print Assumptions {module_name}.extracted_refinement.
Print Assumptions {module_name}.extracted_deopt_preservation.
Print Assumptions {module_name}.extracted_conditional_contextual_refinement.
Print Assumptions {module_name}.extracted_dispatch_matches_generic.
'''


def _generate_contains_op(
    rule: SpecializationRule, *, structural: bool = False,
    normalized_rule: "NormalizedRule | None" = None,
) -> str:
    specs = {
        "CONTAINS_OP_DICT": {
            "module": "ContainsOpDictExtracted",
            "kind": "ContainsDict",
            "guard_uop": "_GUARD_TOS_ANY_DICT",
            "guard": "! PyAnyDict_CheckExact ( o )",
            "fast_uop": "_CONTAINS_OP_DICT",
            "helper": "PyDict_Contains",
            "parts": (
                "_GUARD_TOS_ANY_DICT",
                "unused/1",
                "_CONTAINS_OP_DICT",
                "_POP_TOP",
                "_POP_TOP",
            ),
        },
        "CONTAINS_OP_SET": {
            "module": "ContainsOpSetExtracted",
            "kind": "ContainsSet",
            "guard_uop": "_GUARD_TOS_ANY_SET",
            "guard": "! PyAnySet_CheckExact ( o )",
            "fast_uop": "_CONTAINS_OP_SET",
            "helper": "_PySet_Contains",
            "parts": (
                "_GUARD_TOS_ANY_SET",
                "unused/1",
                "_CONTAINS_OP_SET",
                "_POP_TOP",
                "_POP_TOP",
            ),
        },
    }
    if structural:
        from .templates.typed_renderer_bindings import typed_renderer_bindings

        if normalized_rule is None:
            raise CodegenError(
                "structural backend requires the matched normalized rule"
            )
        normalized = normalized_rule
        try:
            bindings = dict(typed_renderer_bindings(
                "membership.exact-container-direct.v1", normalized
            ))
        except ValueError as error:
            raise CodegenError(str(error)) from error
        kind = bindings.get("contains_op_kind")
        candidates = tuple(
            candidate for candidate in specs.values()
            if candidate["kind"] == kind
        )
        if len(candidates) != 1:
            raise CodegenError(
                "CONTAINS_OP semantic variant has no unique Rocq backend"
            )
        spec = candidates[0]
    else:
        try:
            spec = specs[rule.name]
        except KeyError as error:
            raise CodegenError(
                f"unsupported CONTAINS_OP backend: {rule.name}"
            ) from error
    if rule.family != "CONTAINS_OP" or rule.deopt.target != "CONTAINS_OP":
        raise CodegenError(f"{rule.name} family/deopt changed")
    parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    if not structural and parts != spec["parts"]:
        raise CodegenError(f"{rule.name} expanded macro changed")
    guards = tuple(
        (
            guard.uop,
            guard.condition,
            guard.stack_offsets,
            guard.stack_offset_expressions,
        )
        for guard in rule.guards
    )
    expected_guards = ((spec["guard_uop"], spec["guard"], (0,), ("0",)),)
    structural_guards = tuple(
        (condition, offsets, physical)
        for _, condition, offsets, physical in guards
    )
    expected_guard_fragments = (
        ("PyDict_CheckExact", "PyAnyDict_CheckExact")
        if spec["kind"] == "ContainsDict"
        else ("PyAnySet_CheckExact", "PySet_CheckExact")
    )
    if not structural and guards != expected_guards:
        raise CodegenError(f"{rule.name} execution guards changed")
    exits = tuple(
        (
            exit_condition.uop,
            exit_condition.exit_kind,
            exit_condition.condition,
            exit_condition.classification,
        )
        for exit_condition in rule.exits
    )
    expected_exits = ((
        spec["guard_uop"],
        "EXIT_IF",
        spec["guard"],
        "specialization_guard",
    ),)
    structural_exits = tuple(
        (exit_kind, condition, classification)
        for _, exit_kind, condition, classification in exits
    )
    if not structural and exits != expected_exits:
        raise CodegenError(f"{rule.name} exits changed")
    effects = tuple(
        (effect.uop, effect.primitive, effect.condition, effect.classification)
        for effect in rule.runtime_effects
    )
    expected_effects = ((
        spec["fast_uop"], "ERROR_NO_POP", None, "python_exception"
    ),)
    structural_effects = tuple(
        (primitive, condition, classification)
        for _, primitive, condition, classification in effects
    )
    if not structural and effects != expected_effects:
        raise CodegenError(f"{rule.name} runtime effects changed")
    action = rule.fast_action
    expected_contract = f"trusted:uop:{action.uop}"
    if structural:
        if action.trusted_contract != expected_contract:
            raise CodegenError(f"{rule.name} action contract changed")
    else:
        if (
            action.kind != "uop"
            or action.uop != spec["fast_uop"]
            or action.inputs != ("left", "right")
            or action.outputs not in {("b", "l", "r"), ("res",)}
            or action.trusted_contract != expected_contract
        ):
            raise CodegenError(f"{rule.name} fast action changed")
        cleanup_fragment = (
            "DECREF_INPUTS" if len(action.outputs) == 1 else "INPUTS_DEAD"
        )
        for fragment in (
            spec["helper"], "res ^ oparg", cleanup_fragment
        ):
            if fragment not in action.body:
                raise CodegenError(
                    f"{rule.name} fast body changed: {fragment}"
                )

    module_name = spec["module"]
    kind = spec["kind"]
    return f'''(** Generated from [{rule.name}] in CPython
    {rule.source.cpython_version} ({rule.source.commit}). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_contains_op Require Import ContainsOp.
From CRIS.cpython_contains_op.generated Require Import
  ContainsOpConstructionExtracted.

Import ListNotations.
Open Scope string_scope.

Module {module_name}.
  Import CPythonContainsOp ContainsOpConstructionExtracted.

  Definition source_version : string :=
    {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list(list(parts))}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition runtime_effects : list string :=
    {_string_list([f"{effect.uop}:{effect.primitive}:{effect.classification}" for effect in rule.runtime_effects])}.
  Definition required_contract : string :=
    {_rocq_string(action.trusted_contract)}.

  Definition extracted_kind : ContainsKind := {kind}.
  Definition extracted_state
      (input : InstalledInput extracted_kind) : State :=
    installed_state extracted_kind input.
  Definition extracted_guard
      (input : InstalledInput extracted_kind) : bool :=
    guard_contains extracted_kind (extracted_state input).
  Definition extracted_specialized
      (input : InstalledInput extracted_kind) : Outcome :=
    specialized_contains extracted_kind (extracted_state input).
  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    generic_contains (extracted_state input).
  Definition extracted_deopt
      (input : InstalledInput extracted_kind) : InstalledInput extracted_kind :=
    input.
  Definition extracted_fast_path_precondition
      (input : InstalledInput extracted_kind) : Prop :=
    fast_path_precondition extracted_kind (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard. apply contains_guard_sufficient. exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input)
        (extracted_generic input).
  Proof.
    intros input Hguard. apply source_generic_step_sound. exact Hguard.
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := InstalledInput extracted_kind;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch
      (input : InstalledInput extracted_kind) : Outcome :=
    dispatch_contains extracted_kind (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    intros input.
    apply dispatch_contains_matches_generic.
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      extracted_dispatch input = generic_contains (extracted_state input).
  Proof.
    intros input. exact (extracted_conditional_contextual_refinement input).
  Qed.
End {module_name}.

Print Assumptions {module_name}.extracted_guard_sufficient.
Print Assumptions {module_name}.extracted_refinement.
Print Assumptions {module_name}.extracted_deopt_preservation.
Print Assumptions
  {module_name}.extracted_conditional_contextual_refinement.
Print Assumptions {module_name}.extracted_dispatch_matches_generic.
'''


def _load_global_specs() -> dict[str, dict[str, object]]:
    specs = {
        "LOAD_GLOBAL_MODULE": {
            "module": "LoadGlobalModuleExtracted",
            "kind": "LoadModule",
            "parts": (
                "unused/1",
                "_NOP",
                "_LOAD_GLOBAL_MODULE",
                "_PUSH_NULL_CONDITIONAL",
            ),
            "guards": (
                (
                    "_LOAD_GLOBAL_MODULE",
                    "! PyDict_CheckExact ( dict )",
                    (),
                    (),
                ),
                (
                    "_LOAD_GLOBAL_MODULE",
                    "FT_ATOMIC_LOAD_UINT32_RELAXED ( keys -> dk_version ) != version",
                    (),
                    (),
                ),
                ("_LOAD_GLOBAL_MODULE", "res_o == NULL", (), ()),
            ),
            "exits": (
                (
                    "_LOAD_GLOBAL_MODULE",
                    "DEOPT_IF",
                    "! PyDict_CheckExact ( dict )",
                    "specialization_guard",
                ),
                (
                    "_LOAD_GLOBAL_MODULE",
                    "DEOPT_IF",
                    "FT_ATOMIC_LOAD_UINT32_RELAXED ( keys -> dk_version ) != version",
                    "specialization_guard",
                ),
                (
                    "_LOAD_GLOBAL_MODULE",
                    "DEOPT_IF",
                    "res_o == NULL",
                    "specialization_guard",
                ),
                (
                    "_LOAD_GLOBAL_MODULE",
                    "DEOPT_IF",
                    "! increfed",
                    "free_threaded_retry",
                ),
            ),
            "action": ("uop", "_LOAD_GLOBAL_MODULE"),
            "inputs": (),
            "outputs": ("res",),
            "fragments": (
                "GLOBALS ( )",
                "DK_UNICODE_ENTRIES",
                "entries [ index ] . me_value",
                "PyStackRef_FromPyObjectNew",
            ),
        },
        "LOAD_GLOBAL_BUILTIN": {
            "module": "LoadGlobalBuiltinExtracted",
            "kind": "LoadBuiltin",
            "parts": (
                "unused/1",
                "_GUARD_GLOBALS_VERSION",
                "_LOAD_GLOBAL_BUILTINS",
                "_PUSH_NULL_CONDITIONAL",
            ),
            "guards": (
                (
                    "_GUARD_GLOBALS_VERSION",
                    "! PyDict_CheckExact ( dict )",
                    (),
                    (),
                ),
                (
                    "_GUARD_GLOBALS_VERSION",
                    "FT_ATOMIC_LOAD_UINT32_RELAXED ( keys -> dk_version ) != version",
                    (),
                    (),
                ),
                (
                    "_LOAD_GLOBAL_BUILTINS",
                    "! PyDict_CheckExact ( dict )",
                    (),
                    (),
                ),
                (
                    "_LOAD_GLOBAL_BUILTINS",
                    "FT_ATOMIC_LOAD_UINT32_RELAXED ( keys -> dk_version ) != version",
                    (),
                    (),
                ),
                ("_LOAD_GLOBAL_BUILTINS", "res_o == NULL", (), ()),
            ),
            "exits": (
                (
                    "_GUARD_GLOBALS_VERSION",
                    "DEOPT_IF",
                    "! PyDict_CheckExact ( dict )",
                    "specialization_guard",
                ),
                (
                    "_GUARD_GLOBALS_VERSION",
                    "DEOPT_IF",
                    "FT_ATOMIC_LOAD_UINT32_RELAXED ( keys -> dk_version ) != version",
                    "specialization_guard",
                ),
                (
                    "_LOAD_GLOBAL_BUILTINS",
                    "DEOPT_IF",
                    "! PyDict_CheckExact ( dict )",
                    "specialization_guard",
                ),
                (
                    "_LOAD_GLOBAL_BUILTINS",
                    "DEOPT_IF",
                    "FT_ATOMIC_LOAD_UINT32_RELAXED ( keys -> dk_version ) != version",
                    "specialization_guard",
                ),
                (
                    "_LOAD_GLOBAL_BUILTINS",
                    "DEOPT_IF",
                    "res_o == NULL",
                    "specialization_guard",
                ),
                (
                    "_LOAD_GLOBAL_BUILTINS",
                    "DEOPT_IF",
                    "! increfed",
                    "free_threaded_retry",
                ),
            ),
            "action": ("macro", "macro:LOAD_GLOBAL_BUILTIN"),
            "inputs": (),
            "outputs": ("null",),
            "fragments": (
                "GLOBALS ( )",
                "BUILTINS ( )",
                "DK_UNICODE_ENTRIES",
                "entries [ index ] . me_value",
                "oparg & 1",
            ),
        },
    }
    return specs


def _render_load_global(
    rule: SpecializationRule,
    spec: dict[str, object],
    *,
    name_independent: bool,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    if rule.family != "LOAD_GLOBAL" or rule.deopt.target != "LOAD_GLOBAL":
        raise CodegenError(f"{rule.name} family/deopt changed")
    parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    if (
        (not name_independent and parts != spec["parts"])
        or (name_independent and len(parts) != len(spec["parts"]))
    ):
        raise CodegenError(f"{rule.name} expanded macro changed")
    guards = tuple(
        (
            guard.uop,
            guard.condition,
            guard.stack_offsets,
            guard.stack_offset_expressions,
        )
        for guard in rule.guards
    )
    guards_match = (
        tuple((item[1], item[2], item[3]) for item in guards)
        == tuple((item[1], item[2], item[3]) for item in spec["guards"])
        if name_independent
        else guards == spec["guards"]
    )
    if not guards_match:
        raise CodegenError(f"{rule.name} execution guards changed")
    exits = tuple(
        (
            exit_condition.uop,
            exit_condition.exit_kind,
            exit_condition.condition,
            exit_condition.classification,
        )
        for exit_condition in rule.exits
    )
    exits_match = (
        tuple((item[1], item[2], item[3]) for item in exits)
        == tuple((item[1], item[2], item[3]) for item in spec["exits"])
        if name_independent
        else exits == spec["exits"]
    )
    if not exits_match:
        raise CodegenError(f"{rule.name} exits changed")
    if rule.runtime_effects:
        raise CodegenError(f"{rule.name} runtime effects changed")
    action = rule.fast_action
    if (
        action.kind != spec["action"][0]
        or (not name_independent and action.uop != spec["action"][1])
        or action.inputs != spec["inputs"]
        or action.outputs != spec["outputs"]
        or action.trusted_contract != f"trusted:{action.kind}:{action.uop.removeprefix('macro:') if action.kind == 'macro' else action.uop}"
    ):
        raise CodegenError(f"{rule.name} fast action changed")
    for fragment in spec["fragments"]:
        if fragment not in action.body:
            raise CodegenError(f"{rule.name} fast body changed: {fragment}")

    module_name = spec["module"]
    kind = spec["kind"]
    generic_definition = '''  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    generic_load_global (extracted_state input).'''
    refinement_proof = '''intros input Hguard.
    apply source_generic_step_sound. exact Hguard.'''
    conditional_proof = '''intros input.
    apply dispatch_load_global_matches_generic.
    apply source_installation_sound.'''
    dispatch_rhs = "generic_load_global (extracted_state input)"
    dispatch_lhs = (
        "CPythonSpecialization.dispatch extracted_semantics input"
    )
    dispatch_proof = '''intros input.
    exact (CPythonSpecialization.conditional_contextual_refinement
      extracted_semantics extracted_proof_obligations input).'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation != "ordered-global-lookup"
            or generic_path_ir.value_domain
            != "cache-version-ordered-lookup"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed LOAD_GLOBAL path disagrees with the source action"
            )
        generic_definition = f'''  (** SourceEffectIR independently binds the
      generic lookup, installer/cache relation, and selected fast action. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_load_global (extracted_state input).'''
        refinement_proof = '''intros input Hguard.
    unfold extracted_generic. rewrite Hguard. reflexivity.'''
        conditional_proof = '''intros input.
    unfold extracted_dispatch, dispatch_load_global, extracted_generic,
      extracted_guard, extracted_specialized.
    destruct (guard_load_global extracted_kind
      (extracted_cache input) (extracted_state input)); reflexivity.'''
        dispatch_proof = '''intros input.
    change ((if extracted_guard input
      then extracted_specialized input
      else extracted_generic (extracted_deopt input)) =
      generic_load_global (extracted_state input)).
    destruct (extracted_guard input) eqn:Hguard.
    - unfold extracted_specialized.
      apply load_global_refinement.
      + apply source_installation_sound.
      + exact Hguard.
    - unfold extracted_deopt, extracted_generic.
      rewrite Hguard. reflexivity.'''
    return f'''(** Generated from [{rule.name}] in CPython
    {rule.source.cpython_version} ({rule.source.commit}). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_load_global Require Import LoadGlobal.
From CRIS.cpython_load_global.generated Require Import
  LoadGlobalConstructionExtracted.

Import ListNotations.
Open Scope string_scope.

Module {module_name}.
  Import CPythonLoadGlobal LoadGlobalConstructionExtracted.

  Definition source_version : string :=
    {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list(list(parts))}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition runtime_exit_classes : list string :=
    {_string_list([exit_condition.classification for exit_condition in rule.exits])}.
  Definition required_contract : string :=
    {_rocq_string(action.trusted_contract)}.

  Definition extracted_kind : LoadGlobalKind := {kind}.
  Definition extracted_cache
      (input : InstalledInput extracted_kind) : Cache :=
    installed_cache extracted_kind input.
  Definition extracted_state
      (input : InstalledInput extracted_kind) : State :=
    installed_state extracted_kind input.
  Definition extracted_guard
      (input : InstalledInput extracted_kind) : bool :=
    guard_load_global extracted_kind
      (extracted_cache input) (extracted_state input).
  Definition extracted_specialized
      (input : InstalledInput extracted_kind) : Outcome :=
    specialized_load_global extracted_kind
      (extracted_cache input) (extracted_state input).
{generic_definition}
  Definition extracted_deopt
      (input : InstalledInput extracted_kind) : InstalledInput extracted_kind :=
    input.
  Definition extracted_fast_path_precondition
      (input : InstalledInput extracted_kind) : Prop :=
    fast_path_precondition extracted_kind
      (extracted_cache input) (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard. apply load_global_guard_sufficient. exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input)
        (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := InstalledInput extracted_kind;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch
      (input : InstalledInput extracted_kind) : Outcome :=
    dispatch_load_global extracted_kind
      (extracted_cache input) (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    {conditional_proof}
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input, {dispatch_lhs} = {dispatch_rhs}.
  Proof.
    {dispatch_proof}
  Qed.
End {module_name}.

Print Assumptions {module_name}.extracted_guard_sufficient.
Print Assumptions {module_name}.extracted_refinement.
Print Assumptions {module_name}.extracted_deopt_preservation.
Print Assumptions
  {module_name}.extracted_conditional_contextual_refinement.
Print Assumptions {module_name}.extracted_dispatch_matches_generic.
'''


def _generate_load_global(rule: SpecializationRule) -> str:
    try:
        spec = _load_global_specs()[rule.name]
    except KeyError as error:
        raise CodegenError(
            f"unsupported LOAD_GLOBAL backend: {rule.name}"
        ) from error
    return _render_load_global(rule, spec, name_independent=False)


def _generate_load_global_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    candidates = tuple(
        spec
        for spec in _load_global_specs().values()
        if rule.fast_action.kind == spec["action"][0]
        and len(rule.guards) == len(spec["guards"])
        and len(rule.exits) == len(spec["exits"])
    )
    if len(candidates) != 1:
        raise CodegenError("LOAD_GLOBAL structure does not select one Rocq variant")
    return _render_load_global(
        rule,
        candidates[0],
        name_independent=True,
        generic_path_ir=generic_path_ir,
    )


def _generate_store_subscr(
    rule: SpecializationRule,
    *,
    structural: bool = False,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    specs = {
        "STORE_SUBSCR_LIST_INT": {
            "module": "StoreSubscrListIntExtracted",
            "kind": "StoreListInt",
            "parts": (
                "_GUARD_TOS_INT",
                "_GUARD_NOS_LIST",
                "unused/1",
                "_STORE_SUBSCR_LIST_INT",
                "_POP_TOP_INT",
                "_POP_TOP",
            ),
            "guards": (
                (
                    "_GUARD_TOS_INT",
                    "! _PyLong_CheckExactAndCompact ( value_o )",
                    (0,),
                    ("0",),
                ),
                (
                    "_GUARD_NOS_LIST",
                    "! PyList_CheckExact ( o )",
                    (1,),
                    ("1",),
                ),
                (
                    "_STORE_SUBSCR_LIST_INT",
                    "! LOCK_OBJECT ( list )",
                    (2, 1, 0),
                    ("2", "1", "0"),
                ),
                (
                    "_STORE_SUBSCR_LIST_INT",
                    "index < 0 || index >= len",
                    (2, 1, 0),
                    ("2", "1", "0"),
                ),
            ),
            "exits": (
                (
                    "_GUARD_TOS_INT",
                    "EXIT_IF",
                    "! _PyLong_CheckExactAndCompact ( value_o )",
                    "specialization_guard",
                ),
                (
                    "_GUARD_NOS_LIST",
                    "EXIT_IF",
                    "! PyList_CheckExact ( o )",
                    "specialization_guard",
                ),
                (
                    "_STORE_SUBSCR_LIST_INT",
                    "DEOPT_IF",
                    "! LOCK_OBJECT ( list )",
                    "specialization_guard",
                ),
                (
                    "_STORE_SUBSCR_LIST_INT",
                    "DEOPT_IF",
                    "index < 0 || index >= len",
                    "specialization_guard",
                ),
            ),
            "effects": (),
            "action": ("uop", "_STORE_SUBSCR_LIST_INT"),
            "inputs": ("value", "list_st", "sub_st"),
            "outputs": ("ls", "ss"),
            "fragments": (
                "_PyLong_CompactValue",
                "LOCK_OBJECT",
                "FT_ATOMIC_STORE_PTR_RELEASE",
                "Py_DECREF ( old_value )",
            ),
        },
        "STORE_SUBSCR_DICT": {
            "module": "StoreSubscrDictExtracted",
            "kind": "StoreDict",
            "parts": (
                "_RECORD_NOS_TYPE",
                "_GUARD_NOS_DICT_STORE_SUBSCRIPT",
                "unused/1",
                "_STORE_SUBSCR_DICT",
                "_POP_TOP",
            ),
            "guards": (
                (
                    "_GUARD_NOS_DICT_STORE_SUBSCRIPT",
                    "! Py_TYPE ( o ) -> tp_as_mapping",
                    (1,),
                    ("1",),
                ),
                (
                    "_GUARD_NOS_DICT_STORE_SUBSCRIPT",
                    "Py_TYPE ( o ) -> tp_as_mapping -> mp_ass_subscript != _PyDict_StoreSubscript",
                    (1,),
                    ("1",),
                ),
            ),
            "exits": (
                (
                    "_GUARD_NOS_DICT_STORE_SUBSCRIPT",
                    "DEOPT_IF",
                    "! Py_TYPE ( o ) -> tp_as_mapping",
                    "specialization_guard",
                ),
                (
                    "_GUARD_NOS_DICT_STORE_SUBSCRIPT",
                    "DEOPT_IF",
                    "Py_TYPE ( o ) -> tp_as_mapping -> mp_ass_subscript != _PyDict_StoreSubscript",
                    "specialization_guard",
                ),
            ),
            "effects": (
                ("_STORE_SUBSCR_DICT", "ERROR_IF", "1", "python_exception"),
            ),
            "action": ("uop", "_STORE_SUBSCR_DICT"),
            "inputs": ("value", "dict_st", "sub"),
            "outputs": ("st",),
            "fragments": (
                "_PyDict_StoreSubscript",
                "_PyDict_SetItem_Take2",
                "ERROR_IF ( 1 )",
            ),
        },
    }
    if structural:
        candidates = tuple(
            spec
            for spec in specs.values()
            if (
                spec["kind"] == "StoreListInt"
                and "FT_ATOMIC_STORE_PTR_RELEASE" in rule.fast_action.body
            )
            or (
                spec["kind"] == "StoreDict"
                and "_PyDict_SetItem_Take2" in rule.fast_action.body
            )
        )
        if len(candidates) != 1:
            raise CodegenError(
                "STORE_SUBSCR structure does not select one Rocq variant"
            )
        spec = candidates[0]
    else:
        try:
            spec = specs[rule.name]
        except KeyError as error:
            raise CodegenError(
                f"unsupported STORE_SUBSCR backend: {rule.name}"
            ) from error
    if rule.family != "STORE_SUBSCR" or rule.deopt.target != "STORE_SUBSCR":
        raise CodegenError(f"{rule.name} family/deopt changed")
    parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    if not structural and parts != spec["parts"]:
        raise CodegenError(f"{rule.name} expanded macro changed")
    if structural:
        skips = tuple(part for part in rule.parts if isinstance(part, SkipPart))
        actions = tuple(
            part
            for part in rule.parts
            if isinstance(part, UopPart) and part.name == rule.fast_action.uop
        )
        cleanup = tuple(
            part
            for part in rule.parts
            if _is_structural_cleanup_uop(part)
            and part.name != rule.fast_action.uop
        )
        structural_parts_ok = (
            len(skips) == 1
            and skips[0].size == 1
            and len(actions) == 1
            and rule.parts.index(skips[0]) < rule.parts.index(actions[0])
            and len(cleanup) == len(rule.fast_action.outputs)
            and all(
                guard.uop == rule.fast_action.uop
                or any(
                    isinstance(part, UopPart) and part.name == guard.uop
                    for part in rule.parts
                )
                for guard in rule.guards
            )
        )
        if not structural_parts_ok:
            raise CodegenError(f"{rule.name} structural macro binding changed")
    guards = tuple(
        (
            guard.uop,
            guard.condition,
            guard.stack_offsets,
            guard.stack_offset_expressions,
        )
        for guard in rule.guards
    )
    structural_guards = tuple(
        (condition, offsets, physical)
        for _, condition, offsets, physical in guards
    )
    if not structural:
        if guards != spec["guards"]:
            raise CodegenError(f"{rule.name} execution guards changed")
    else:
        predicates = tuple(guard.predicate for guard in rule.guards)
        conditions = tuple(guard.condition for guard in rule.guards)
        offsets_ok = all(
            guard.stack_offset_expressions
            == tuple(str(offset) for offset in guard.stack_offsets)
            for guard in rule.guards
        )
        if spec["kind"] == "StoreListInt":
            index_route = (
                any(predicate == "_PyLong_CheckExactAndCompact" for predicate in predicates)
                or (
                    any(predicate == "PyLong_CheckExact" for predicate in predicates)
                    and any(
                        predicate == "_PyLong_IsNonNegativeCompact"
                        for predicate in predicates
                    )
                )
            )
            guards_ok = (
                index_route
                and any(predicate == "PyList_CheckExact" for predicate in predicates)
                and any(predicate == "LOCK_OBJECT" for predicate in predicates)
                and any(
                    condition is not None
                    and "index" in condition
                    and ("len" in condition or "PyList_GET_SIZE" in condition)
                    for condition in conditions
                )
                and all(
                    guard.stack_offsets in {(0,), (1,), (2, 1, 0)}
                    for guard in rule.guards
                )
            )
        else:
            guards_ok = (
                tuple(predicates) == ("PyDict_CheckExact",)
                or (
                    any(predicate == "Py_TYPE" for predicate in predicates)
                    and any(
                        condition is not None
                        and "mp_ass_subscript" in condition
                        for condition in conditions
                    )
                )
            ) and all(guard.stack_offsets == (1,) for guard in rule.guards)
        if not offsets_ok or not guards_ok:
            raise CodegenError(f"{rule.name} execution guards changed")
    exits = tuple(
        (
            exit_condition.uop,
            exit_condition.exit_kind,
            exit_condition.condition,
            exit_condition.classification,
        )
        for exit_condition in rule.exits
    )
    structural_exits = tuple(
        (exit_kind, condition, classification)
        for _, exit_kind, condition, classification in exits
    )
    if not structural:
        if exits != spec["exits"]:
            raise CodegenError(f"{rule.name} exits changed")
    elif (
        len(exits) != len(rule.guards)
        or any(
            exit_kind not in {"EXIT_IF", "DEOPT_IF"}
            or classification != "specialization_guard"
            for _, exit_kind, _, classification in exits
        )
    ):
        raise CodegenError(f"{rule.name} exits changed")
    effects = tuple(
        (effect.uop, effect.primitive, effect.condition, effect.classification)
        for effect in rule.runtime_effects
    )
    structural_effects = tuple(
        (primitive, condition, classification)
        for _, primitive, condition, classification in effects
    )
    if not structural:
        if effects != spec["effects"]:
            raise CodegenError(f"{rule.name} runtime effects changed")
    else:
        effects_ok = (
            not structural_effects
            if spec["kind"] == "StoreListInt"
            else len(structural_effects) == 1
            and structural_effects[0][0] == "ERROR_IF"
            and structural_effects[0][2] == "python_exception"
        )
        if not effects_ok:
            raise CodegenError(f"{rule.name} runtime effects changed")
    action = rule.fast_action
    if not structural:
        action_ok = (
            action.kind == spec["action"][0]
            and action.uop == spec["action"][1]
            and action.inputs == spec["inputs"]
            and action.outputs == spec["outputs"]
            and action.trusted_contract == f"trusted:uop:{action.uop}"
            and all(fragment in action.body for fragment in spec["fragments"])
        )
    elif spec["kind"] == "StoreListInt":
        selector_read = (
            "_PyLong_CompactValue" in action.body
            or "long_value . ob_digit" in action.body
        )
        ownership = (
            len(action.outputs) == 2
            or (
                not action.outputs
                and "PyStackRef_CLOSE ( list_st )" in action.body
            )
        )
        action_ok = (
            action.kind == "uop"
            and action.inputs == ("value", "list_st", "sub_st")
            and selector_read
            and ownership
            and action.trusted_contract == f"trusted:uop:{action.uop}"
            and all(
                fragment in action.body
                for fragment in (
                    "LOCK_OBJECT", "PyList_GET_ITEM",
                    "FT_ATOMIC_STORE_PTR_RELEASE", "Py_DECREF ( old_value )",
                )
            )
        )
    else:
        ownership = (
            len(action.outputs) == 1
            or (
                not action.outputs
                and "PyStackRef_CLOSE ( dict_st )" in action.body
            )
        )
        action_ok = (
            action.kind == "uop"
            and action.inputs == ("value", "dict_st", "sub")
            and ownership
            and action.trusted_contract == f"trusted:uop:{action.uop}"
            and "_PyDict_SetItem_Take2" in action.body
            and "ERROR_IF" in action.body
        )
    if not action_ok:
        raise CodegenError(f"{rule.name} fast action changed")

    module_name = spec["module"]
    kind = spec["kind"]
    generic_definition = '''  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    generic_store_subscr (extracted_state input).'''
    refinement_proof = '''intros input Hguard.
    apply source_generic_step_sound.
    exact Hguard.'''
    conditional_proof = '''intros input.
    apply dispatch_store_subscr_matches_generic.
    apply source_installation_sound.'''
    dispatch_rhs = "generic_store_subscr (extracted_state input)"
    dispatch_proof = '''intros input.
    change (contextual_refinement
      (CPythonSpecialization.dispatch extracted_semantics input)
      (extracted_generic input)).
    exact (CPythonSpecialization.conditional_contextual_refinement
      extracted_semantics extracted_proof_obligations input).'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation
            != "alias-visible-item-assignment"
            or generic_path_ir.value_domain != "store-subscr-construction"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed STORE_SUBSCR path disagrees with the source action"
            )
        generic_definition = f'''  (** Generic item assignment, installer
      routing, and the selected mutation action are independently bound by
      the SourceEffectIR certificate below. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_store_subscr (extracted_state input).

  Theorem extracted_generic_matches_generic :
    forall input,
      extracted_generic input = generic_store_subscr (extracted_state input).
  Proof.
    intros input.
    unfold extracted_generic.
    destruct (extracted_guard input) eqn:Hguard.
    - apply source_generic_step_sound. exact Hguard.
    - reflexivity.
  Qed.'''
        refinement_proof = '''intros input Hguard.
    unfold extracted_generic. rewrite Hguard. reflexivity.'''
        conditional_proof = '''intros input.
    unfold extracted_dispatch, dispatch_store_subscr, extracted_generic,
      extracted_guard, extracted_specialized.
    destruct (guard_store_subscr extracted_kind (extracted_state input));
      reflexivity.'''
        dispatch_rhs = "generic_store_subscr (extracted_state input)"
        dispatch_proof = '''intros input.
    transitivity (extracted_generic input).
    - change (contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics input)
        (extracted_generic input)).
      exact (CPythonSpecialization.conditional_contextual_refinement
        extracted_semantics extracted_proof_obligations input).
    - apply extracted_generic_matches_generic.'''
    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}). Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_store_subscr Require Import StoreSubscr.
From CRIS.cpython_store_subscr.generated Require Import
  StoreSubscrConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module {module_name}.
  Import CPythonStoreSubscr StoreSubscrConstructionExtracted.

  Definition source_version : string :=
    {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list(list(parts))}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition guard_logical_slot_offsets : list (list nat) :=
    {_nat_lists(tuple(guard.stack_offsets for guard in rule.guards))}.
  Definition guard_physical_offset_expressions : list (list string) :=
    {_string_lists(tuple(guard.stack_offset_expressions for guard in rule.guards))}.
  Definition runtime_effects : list string :=
    {_string_list([f"{effect.uop}:{effect.primitive}:{effect.classification}" for effect in rule.runtime_effects])}.
  Definition required_contract : string :=
    {_rocq_string(action.trusted_contract)}.

  Definition extracted_kind : StoreSubscrKind := {kind}.
  Definition extracted_state
      (input : InstalledInput extracted_kind) : State :=
    installed_state extracted_kind input.
  Definition extracted_guard
      (input : InstalledInput extracted_kind) : bool :=
    guard_store_subscr extracted_kind (extracted_state input).
  Definition extracted_specialized
      (input : InstalledInput extracted_kind) : Outcome :=
    specialized_store_subscr extracted_kind (extracted_state input).
{generic_definition}
  Definition extracted_deopt
      (input : InstalledInput extracted_kind) : InstalledInput extracted_kind :=
    input.
  Definition extracted_fast_path_precondition
      (input : InstalledInput extracted_kind) : Prop :=
    fast_path_precondition extracted_kind (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard.
    apply store_subscr_guard_sufficient.
    - apply source_installation_sound.
    - exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input)
        (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := InstalledInput extracted_kind;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch
      (input : InstalledInput extracted_kind) : Outcome :=
    dispatch_store_subscr extracted_kind (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    {conditional_proof}
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      CPythonSpecialization.dispatch extracted_semantics input = {dispatch_rhs}.
  Proof.
    {dispatch_proof}
  Qed.
End {module_name}.

Print Assumptions {module_name}.extracted_guard_sufficient.
Print Assumptions {module_name}.extracted_refinement.
Print Assumptions {module_name}.extracted_deopt_preservation.
Print Assumptions
  {module_name}.extracted_conditional_contextual_refinement.
Print Assumptions {module_name}.extracted_dispatch_matches_generic.
'''


def _generate_call_ex_non_py(rule: SpecializationRule) -> str:
    if rule.name != CALL_EX_NON_PY_TARGET:
        raise CodegenError(f"CALL_EX refinement backend unavailable: {rule.name}")
    return _render_call_ex_non_py(rule)


def _render_call_ex_non_py(
    rule: SpecializationRule,
    *,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:

    generic_definition = '''  Definition extracted_generic (input : Input) : ExOutcome :=
    generic_call_ex (extracted_state input).'''
    refinement_proof = '''intros input Hguard. apply source_call_ex_non_py_refinement.
    exact Hguard.'''
    deopt_proof = '''intros input Hguard.
    apply source_call_ex_non_py_deopt_preservation. exact Hguard.'''
    conditional_proof = '''intros input.
    apply dispatch_call_ex_non_py_matches_generic.
    apply non_py_installed_external_contract.'''
    dispatch_rhs = "generic_call_ex (extracted_state input)"
    dispatch_proof = (
        "intros input. exact (extracted_conditional_contextual_refinement input)."
    )
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation
            != "non-python-extended-call-with-tuple-and-periodic-effects"
            or generic_path_ir.value_domain != "non-python-extended-direct-call"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed non-Python CALL_FUNCTION_EX path disagrees with the source action"
            )
        generic_definition = f'''  (** Generic tuple normalization/call,
      selected action, route, and periodic effects are SourceEffect-bound. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic (input : Input) : ExOutcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_call_ex (extracted_state input).

  Theorem extracted_generic_matches_generic :
    forall input,
      extracted_generic input = generic_call_ex (extracted_state input).
  Proof.
    intros input.
    unfold extracted_generic.
    destruct (extracted_guard input) eqn:Hguard.
    - unfold extracted_specialized, extracted_guard in *.
      apply source_call_ex_non_py_refinement. exact Hguard.
    - reflexivity.
  Qed.'''
        refinement_proof = (
            "intros input Hguard. unfold extracted_generic. "
            "rewrite Hguard. reflexivity."
        )
        deopt_proof = "reflexivity."
        conditional_proof = '''intros input.
    unfold extracted_dispatch, dispatch_call_ex_non_py, extracted_generic,
      extracted_guard, extracted_specialized.
    destruct (guard_call_ex_non_py (extracted_state input)); reflexivity.'''
        dispatch_rhs = "generic_call_ex (extracted_state input)"
        dispatch_proof = '''intros input.
    transitivity (extracted_generic input).
    - change (contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics input)
        (extracted_generic input)).
      exact (CPythonSpecialization.conditional_contextual_refinement
        extracted_semantics extracted_proof_obligations input).
    - apply extracted_generic_matches_generic.'''

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import CallEx.
From CRIS.cpython_call.generated Require Import CallExConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module CallExNonPyGeneralExtracted.
  Import CPythonCallEx CallExConstructionExtracted.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list([getattr(part, "name", "flush") for part in rule.parts])}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition guard_logical_slot_offsets : list (list nat) :=
    {_nat_lists(tuple(guard.stack_offsets for guard in rule.guards))}.
  Definition guard_physical_offset_expressions : list (list string) :=
    {_string_lists(tuple(guard.stack_offset_expressions for guard in rule.guards))}.
  Definition runtime_effects : list string :=
    {_string_list([
        f"{effect.uop}:{effect.primitive}:{effect.classification}"
        for effect in rule.runtime_effects
    ])}.
  Definition required_fast_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.
  Definition required_hybrid_contract : string :=
    "tuple-conversion-argument-preservation+direct-PyObject_Call-equivalence+shared-periodic-outcome".

  Definition Input : Type := NonPyInstalledInput.
  Definition extracted_state (input : Input) : ExState :=
    non_py_installed_state input.
  Definition extracted_guard (input : Input) : bool :=
    guard_call_ex_non_py (extracted_state input).
  Definition extracted_specialized (input : Input) : ExOutcome :=
    specialized_call_ex_non_py (extracted_state input).
{generic_definition}
  Definition extracted_deopt (input : Input) : Input := input.
  Definition extracted_fast_path_precondition (input : Input) : Prop :=
    ex_non_py_fast_path_precondition (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard. apply call_ex_non_py_guard_sufficient.
    exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input) (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof.
    {deopt_proof}
  Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := Input;
       CPythonSpecialization.Outcome := ExOutcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch (input : Input) : ExOutcome :=
    dispatch_call_ex_non_py (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input) (extracted_generic input).
  Proof.
    {conditional_proof}
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      CPythonSpecialization.dispatch extracted_semantics input = {dispatch_rhs}.
  Proof. {dispatch_proof} Qed.
End CallExNonPyGeneralExtracted.

Print Assumptions CallExNonPyGeneralExtracted.extracted_guard_sufficient.
Print Assumptions CallExNonPyGeneralExtracted.extracted_refinement.
Print Assumptions CallExNonPyGeneralExtracted.extracted_deopt_preservation.
Print Assumptions
  CallExNonPyGeneralExtracted.extracted_conditional_contextual_refinement.
'''


def _generate_final_rule(
    rule: SpecializationRule,
    *,
    structural: bool = False,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    if structural:
        from .final_rules_construction import RuleEvidence
        from .templates.normalize import normalize_rule

        normalized = normalize_rule(rule)
        if rule.family == "BINARY_OP":
            from .templates.families.binary_extend import (
                DESCRIPTOR_DISPATCH,
                GUARD_ONLY_CONSUMING_DESCRIPTOR_DISPATCH,
                _CONSUMING_PARTS as BINARY_EXTEND_CONSUMING_PARTS,
                _PARTS as BINARY_EXTEND_PARTS,
            )

            variants = (
                DESCRIPTOR_DISPATCH,
                GUARD_ONLY_CONSUMING_DESCRIPTOR_DISPATCH,
            )
            matches = tuple(
                candidate
                for candidate in variants
                if normalized.action.input_arity
                == candidate.action_input_arity
                and normalized.action.output_arity
                == candidate.action_output_arity
                and normalized.action.semantic_features
                == candidate.action_features
            )
            if len(matches) != 1:
                raise CodegenError(
                    "binary descriptor structure does not select one variant"
                )
            variant = matches[0]
            expected_parts = (
                BINARY_EXTEND_PARTS
                if variant.variant_id == DESCRIPTOR_DISPATCH.variant_id
                else BINARY_EXTEND_CONSUMING_PARTS
            )
            if (
                rule.deopt.target != "BINARY_OP"
                or normalized.parts != expected_parts
                or tuple(g.condition for g in normalized.guards)
                != variant.guard_conditions
                or tuple(g.semantic_kind for g in normalized.guards)
                != variant.guard_semantic_kinds
                or tuple(g.exit_kind for g in normalized.guards)
                != variant.guard_exit_kinds
                or tuple(g.stack_offsets for g in normalized.guards)
                != variant.guard_offsets
                or tuple(g.physical_offsets for g in normalized.guards)
                != variant.guard_physical_offsets
                or tuple(
                    (item.role, item.exit_kind, item.classification)
                    for item in normalized.exits
                ) != variant.exit_protocol
                or tuple(
                    (item.role, item.primitive, item.classification)
                    for item in normalized.runtime_effects
                ) != variant.runtime_effects
                or normalized.action.kind != "uop"
                or normalized.action.semantic_boundary != "direct-uop"
                or normalized.action.input_arity != variant.action_input_arity
                or normalized.action.output_arity != variant.action_output_arity
                or normalized.action.semantic_features != variant.action_features
                or rule.fast_action.trusted_contract
                != f"trusted:uop:{rule.fast_action.uop}"
            ):
                raise CodegenError(
                    "binary descriptor structural proof binding changed"
                )
            module = "BinaryOpExtendExtracted"
            model_import = (
                "From CRIS.cpython_binary_extend Require Import BinaryOpExtend."
            )
            construction_import = (
                "From CRIS.cpython_binary_extend.generated Require Import "
                "BinaryOpExtendConstructionExtracted."
            )
            imports = "CPythonBinaryOpExtend BinaryOpExtendConstructionExtracted"
            outcome = "Outcome"
            input_type = "InstalledInput"
            state_proj = "installed_state"
            guard = "guard_extend"
            specialized = "specialized_extend"
            generic = "generic_binary_op"
            precondition = "fast_path_precondition"
            refinement = "contextual_refinement"
            source_guard = "source_guard_sufficient"
            source_refine = "source_refinement"
            source_deopt = "source_deopt_preservation"
        elif rule.family == "CALL":
            from .templates.families.call_alloc_init import (
                CACHED_INIT_FRAME,
                CACHED_INIT_FRAME_CONSUMING,
                _CONSUMING_PARTS as CALL_ALLOC_INIT_CONSUMING_PARTS,
                _PARTS as CALL_ALLOC_INIT_PARTS,
            )

            variants = (CACHED_INIT_FRAME, CACHED_INIT_FRAME_CONSUMING)
            matches = tuple(
                candidate
                for candidate in variants
                if normalized.action.input_arity
                == candidate.action_input_arity
                and normalized.action.output_arity
                == candidate.action_output_arity
            )
            if len(matches) != 1:
                raise CodegenError(
                    "alloc-init structure does not select one variant"
                )
            variant = matches[0]
            expected_parts = (
                CALL_ALLOC_INIT_CONSUMING_PARTS
                if variant.variant_id
                == CACHED_INIT_FRAME_CONSUMING.variant_id
                else CALL_ALLOC_INIT_PARTS
            )
            expected_contract = (
                "trusted:macro:"
                + rule.fast_action.uop.removeprefix("macro:")
            )
            if (
                rule.deopt.target != "CALL"
                or normalized.parts != expected_parts
                or tuple(g.predicate for g in normalized.guards)
                != variant.guard_predicates
                or tuple(g.condition for g in normalized.guards)
                != variant.guard_conditions
                or tuple(g.semantic_kind for g in normalized.guards)
                != variant.guard_semantic_kinds
                or tuple(g.exit_kind for g in normalized.guards)
                != variant.guard_exit_kinds
                or tuple(g.stack_offsets for g in normalized.guards)
                != variant.guard_offsets
                or tuple(g.physical_offsets for g in normalized.guards)
                != variant.guard_physical_offsets
                or tuple(
                    (item.role, item.exit_kind, item.classification)
                    for item in normalized.exits
                ) != variant.exit_protocol
                or tuple(
                    (item.role, item.primitive, item.classification)
                    for item in normalized.runtime_effects
                ) != variant.runtime_effects
                or normalized.action.kind != "macro"
                or normalized.action.semantic_boundary != "expanded-macro"
                or normalized.action.input_arity != variant.action_input_arity
                or normalized.action.output_arity != variant.action_output_arity
                or normalized.action.semantic_features != variant.action_features
                or rule.fast_action.trusted_contract != expected_contract
            ):
                raise CodegenError(
                    "alloc-init structural proof binding changed"
                )
            module = "CallAllocAndEnterInitExtracted"
            model_import = "From CRIS.cpython_call Require Import CallAllocInit."
            construction_import = (
                "From CRIS.cpython_call.generated Require Import "
                "CallAllocInitConstructionExtracted."
            )
            imports = "CPythonCallAllocInit CallAllocInitConstructionExtracted"
            outcome = "Outcome"
            input_type = "InstalledInput"
            state_proj = "installed_state"
            guard = "guard_alloc_init"
            specialized = "specialized_call"
            generic = "generic_call"
            precondition = "fast_path_precondition"
            refinement = "contextual_refinement"
            source_guard = "source_guard_sufficient"
            source_refine = "source_refinement"
            source_deopt = "source_deopt_preservation"
            if variant.variant_id == CACHED_INIT_FRAME_CONSUMING.variant_id:
                guard = "guard_alloc_init_consuming"
                specialized = "specialized_call_consuming"
                precondition = "fast_path_precondition_consuming"
        else:
            raise CodegenError("unsupported structural final-rule family")
        evidence = RuleEvidence(
            target=rule.name,
            source_file=rule.source.file,
            source_line=rule.source.line,
            opcode=rule.opcode,
            family=rule.family,
            deopt_target=rule.deopt.target,
            macro_parts=tuple(
                getattr(part, "name", "flush") for part in rule.parts
            ),
            guards=tuple(guard.condition for guard in rule.guards),
            effects=tuple(
                f"{effect.uop}:{effect.primitive}:{effect.classification}"
                for effect in rule.runtime_effects
            ),
            trusted_contract=rule.fast_action.trusted_contract,
        )
    elif rule.name == "BINARY_OP_EXTEND":
        try:
            evidence = _validate_final_rule(
                rule,
                ("unused/1", "_GUARD_BINARY_OP_EXTEND", "unused/-4",
                 "_BINARY_OP_EXTEND", "_POP_TOP", "_POP_TOP"),
                ("! match",),
                ("_BINARY_OP_EXTEND:ERROR_NO_POP:python_exception",),
            )
        except CacheConstructionError as error:
            raise CodegenError(str(error)) from error
        module = "BinaryOpExtendExtracted"
        model_import = "From CRIS.cpython_binary_extend Require Import BinaryOpExtend."
        construction_import = ("From CRIS.cpython_binary_extend.generated Require Import "
                               "BinaryOpExtendConstructionExtracted.")
        imports = "CPythonBinaryOpExtend BinaryOpExtendConstructionExtracted"
        outcome = "Outcome"
        input_type = "InstalledInput"
        state_proj = "installed_state"
        guard = "guard_extend"
        specialized = "specialized_extend"
        generic = "generic_binary_op"
        precondition = "fast_path_precondition"
        refinement = "contextual_refinement"
        source_guard = "source_guard_sufficient"
        source_refine = "source_refinement"
        source_deopt = "source_deopt_preservation"
    elif rule.name == "CALL_ALLOC_AND_ENTER_INIT":
        try:
            evidence = _validate_final_rule(
                rule,
                ("_RECORD_CALLABLE", "unused/1", "_CHECK_PEP_523", "_CHECK_OBJECT",
                 "_CHECK_RECURSION_REMAINING", "_ALLOCATE_OBJECT",
                 "_CREATE_INIT_FRAME", "_PUSH_FRAME"),
                ("IS_PEP523_HOOKED ( tstate )", "! PyStackRef_IsNull ( self_or_null )",
                 "! PyType_Check ( callable_o )",
                 "FT_ATOMIC_LOAD_UINT32_RELAXED ( tp -> tp_version_tag ) != type_version",
                 "tstate -> py_recursion_remaining <= 1",
                 "! _PyThreadState_HasStackSpace ( tstate , code -> co_framesize + _Py_InitCleanup . co_framesize )"),
                ("_ALLOCATE_OBJECT:ERROR_NO_POP:python_exception",
                 "_CREATE_INIT_FRAME:ERROR_NO_POP:python_exception"),
            )
        except CacheConstructionError as error:
            raise CodegenError(str(error)) from error
        module = "CallAllocAndEnterInitExtracted"
        model_import = "From CRIS.cpython_call Require Import CallAllocInit."
        construction_import = ("From CRIS.cpython_call.generated Require Import "
                               "CallAllocInitConstructionExtracted.")
        imports = "CPythonCallAllocInit CallAllocInitConstructionExtracted"
        outcome = "Outcome"
        input_type = "InstalledInput"
        state_proj = "installed_state"
        guard = "guard_alloc_init"
        specialized = "specialized_call"
        generic = "generic_call"
        precondition = "fast_path_precondition"
        refinement = "contextual_refinement"
        source_guard = "source_guard_sufficient"
        source_refine = "source_refinement"
        source_deopt = "source_deopt_preservation"
    else:
        raise CodegenError(f"final-rule backend unavailable: {rule.name}")

    if module == "CallAllocAndEnterInitExtracted":
        dispatch_name = (
            "dispatch_alloc_init_consuming"
            if guard == "guard_alloc_init_consuming"
            else "dispatch_alloc_init"
        )
        dispatch_expression = f"{dispatch_name} (extracted_state input)"
        dispatch_proof = (
            f"apply {dispatch_name}_matches_generic.\n"
            "    apply installed_init_cache_contract."
        )
    elif module == "BinaryOpExtendExtracted":
        dispatch_name = "dispatch_extend"
        dispatch_expression = "dispatch_extend (extracted_state input)"
        dispatch_proof = (
            "apply dispatch_extend_matches_generic.\n"
            "    apply installed_action_contract."
        )
    else:
        dispatch_expression = (
            "CPythonSpecialization.dispatch extracted_semantics input"
        )
        dispatch_proof = (
            "exact (CPythonSpecialization.conditional_contextual_refinement\n"
            "      extracted_semantics extracted_proof_obligations input)."
        )

    generic_definition = f'''  Definition extracted_generic (input : Input) :=
    {generic} (extracted_state input).'''
    guard_proof = f"apply {source_guard}."
    refinement_proof = f"apply {source_refine}."
    deopt_proof = f"apply {source_deopt}."
    conditional_proof = dispatch_proof
    if generic_path_ir is not None:
        expected_path = (
            (
                "class-call-with-init-frame-and-cleanup-effects",
                "call-alloc-init-construction",
            )
            if module == "CallAllocAndEnterInitExtracted"
            else (
                "descriptor-dispatched-binary-operation",
                "binary-extend-construction",
            )
        )
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation != expected_path[0]
            or generic_path_ir.value_domain != expected_path[1]
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed final-rule path disagrees with the source action"
            )
        generic_definition = f'''  (** The guarded generic transition and its
      action/context relation are SourceEffect-bound. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic (input : Input) :=
    if extracted_guard input
    then extracted_specialized input
    else {generic} (extracted_state input).'''
        refinement_proof = (
            "intros input Hguard. unfold extracted_generic. "
            "rewrite Hguard. reflexivity."
        )
        deopt_proof = "reflexivity."
        conditional_proof = (
            f"unfold extracted_dispatch, {dispatch_name}, extracted_generic, "
            "extracted_guard, extracted_specialized.\n"
            f"    destruct ({guard} (extracted_state input)); reflexivity."
        )

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}). Do not edit. *)
From Stdlib Require Import List String.
{model_import}
{construction_import}
From CRIS.cpython_common Require Import Specialization.
Import ListNotations. Open Scope string_scope.
Module {module}.
  Import {imports}.
  Definition source_version : string :=
    {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list(list(evidence.macro_parts))}.
  Definition guard_conditions : list string :=
    {_string_list(list(evidence.guards))}.
  Definition runtime_effects : list string :=
    {_string_list(list(evidence.effects))}.
  Definition required_fast_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.

  Definition Input := {input_type}.
  Definition extracted_state (input : Input) := {state_proj} input.
  Definition extracted_guard (input : Input) := {guard} (extracted_state input).
  Definition extracted_specialized (input : Input) :=
    {specialized} (extracted_state input).
{generic_definition}
  Definition extracted_deopt (input : Input) := input.
  Definition extracted_fast_path_precondition (input : Input) :=
    {precondition} (extracted_state input).

  Theorem extracted_guard_sufficient : forall input,
    extracted_guard input = true -> extracted_fast_path_precondition input.
  Proof. {guard_proof} Qed.
  Theorem extracted_refinement : forall input, extracted_guard input = true ->
    {refinement} (extracted_specialized input) (extracted_generic input).
  Proof. {refinement_proof} Qed.
  Theorem extracted_deopt_preservation : forall input,
    extracted_guard input = false ->
    {refinement} (extracted_generic (extracted_deopt input)) (extracted_generic input).
  Proof. {deopt_proof} Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := Input;
       CPythonSpecialization.Outcome := {outcome};
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition := extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := {refinement} |}}.
  Definition extracted_proof_obligations :
    CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.
  Definition extracted_dispatch (input : Input) : {outcome} :=
    {dispatch_expression}.
  Theorem extracted_conditional_contextual_refinement : forall input,
    {refinement} (extracted_dispatch input) (extracted_generic input).
  Proof.
    intros input. {conditional_proof}
  Qed.
  Theorem extracted_dispatch_matches_generic : forall input,
    extracted_dispatch input = extracted_generic input.
  Proof.
    intros input. exact (extracted_conditional_contextual_refinement input).
  Qed.
End {module}.
Print Assumptions {module}.extracted_conditional_contextual_refinement.
Print Assumptions {module}.extracted_dispatch_matches_generic.
'''


def _render_call_kw(
    rule: SpecializationRule,
    *,
    is_python: bool,
    is_bound: bool = False,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    module_name = (
        "CallKwBoundMethodExtracted"
        if is_bound
        else ("CallKwPyExtracted" if is_python else "CallKwNonPyExtracted")
    )
    construction_module = (
        "CallKwBoundMethodConstructionExtracted"
        if is_bound
        else (
            "CallKwPythonFrameConstructionExtracted"
            if is_python
            else "CallKwNonPythonConstructionExtracted"
        )
    )
    input_type = (
        "BoundPyInstalledInput"
        if is_bound
        else ("PyInstalledInput" if is_python else "NonPyInstalledInput")
    )
    state_projection = (
        "bound_py_installed_state"
        if is_bound
        else ("py_installed_state" if is_python else "non_py_installed_state")
    )
    guard = (
        "guard_call_kw_bound_method_guarded"
        if is_bound
        else ("guard_call_kw_py" if is_python else "guard_call_kw_non_py")
    )
    specialized = (
        "specialized_call_kw_bound_method"
        if is_bound
        else (
            "specialized_call_kw_py"
            if is_python
            else "specialized_call_kw_non_py"
        )
    )
    precondition = (
        "kw_bound_method_guarded_fast_path_precondition"
        if is_bound
        else (
            "kw_py_fast_path_precondition"
            if is_python
            else "kw_non_py_fast_path_precondition"
        )
    )
    guard_theorem = (
        "call_kw_bound_method_guarded_guard_sufficient"
        if is_bound
        else (
            "call_kw_py_guard_sufficient"
            if is_python
            else "call_kw_non_py_guard_sufficient"
        )
    )
    source_refinement = (
        "source_call_kw_bound_method_refinement"
        if is_bound
        else (
            "source_call_kw_py_refinement"
            if is_python
            else "source_call_kw_non_py_refinement"
        )
    )
    deopt_theorem = (
        "call_kw_bound_method_guarded_deopt_preservation"
        if is_bound
        else (
            "call_kw_py_deopt_preservation"
            if is_python
            else "call_kw_non_py_deopt_preservation"
        )
    )
    hybrid_contract = (
        "function-version-invalidation+default-vectorcall+keyword-frame-equivalence"
        if is_python
        else "non-instrumented-keyword-vectorcall-equivalence+shared-periodic-outcome"
    )
    if is_bound:
        family_dispatch = "dispatch_call_kw_bound_method_guarded"
        family_dispatch_theorem = (
            "dispatch_call_kw_bound_method_guarded_matches_generic"
        )
        family_contract = "bound_py_installed_cache_sound"
    elif is_python:
        family_dispatch = "dispatch_call_kw_py"
        family_dispatch_theorem = "dispatch_call_kw_py_matches_generic"
        family_contract = "py_installed_cache_sound"
    else:
        family_dispatch = "dispatch_call_kw_non_py"
        family_dispatch_theorem = "dispatch_call_kw_non_py_matches_generic"
        family_contract = "non_py_installed_vectorcall_contract"

    generic_definition = f'''  Definition extracted_generic (input : {input_type}) : KwOutcome :=
    generic_call_kw (extracted_state input).'''
    refinement_proof = (
        f"intros input Hguard. apply {source_refinement}. exact Hguard."
    )
    deopt_proof = (
        f"intros input Hguard. apply {deopt_theorem}. exact Hguard."
    )
    conditional_proof = f'''intros input.
    apply {family_dispatch_theorem}.
    apply {family_contract}.'''
    dispatch_rhs = f"generic_call_kw ({state_projection} input)"
    dispatch_proof = (
        "intros input. exact (extracted_conditional_contextual_refinement input)."
    )
    if generic_path_ir is not None:
        expected_operation = (
            "python-keyword-call-with-frame-and-exception-effects"
            if is_python
            else "non-python-keyword-call-with-vectorcall-and-periodic-effects"
        )
        expected_domain = (
            "python-keyword-frame-entry"
            if is_python else "non-python-keyword-vectorcall"
        )
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation != expected_operation
            or generic_path_ir.value_domain != expected_domain
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed keyword CALL path disagrees with the source action"
            )
        generic_definition = f'''  (** Keyword-call action, installer, frame/cache
      context, and observable effects are SourceEffect-bound. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic (input : {input_type}) : KwOutcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_call_kw (extracted_state input).'''
        refinement_proof = (
            "intros input Hguard. unfold extracted_generic. "
            "rewrite Hguard. reflexivity."
        )
        deopt_proof = "reflexivity."
        conditional_proof = f'''intros input.
    unfold extracted_dispatch, {family_dispatch}, extracted_generic,
      extracted_guard, extracted_specialized.
    destruct ({guard} (extracted_state input)); reflexivity.'''
        dispatch_rhs = "extracted_generic input"
        dispatch_proof = "exact extracted_conditional_contextual_refinement."
    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import CallKw.
From CRIS.cpython_call.generated Require Import {construction_module}.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module {module_name}.
  Import CPythonCallKw {construction_module}.

  Definition Input := {input_type}.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list([getattr(part, "name", "flush") for part in rule.parts])}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition guard_logical_slot_offsets : list (list nat) :=
    {_nat_lists(tuple(guard.stack_offsets for guard in rule.guards))}.
  Definition guard_physical_offset_expressions : list (list string) :=
    {_string_lists(tuple(guard.stack_offset_expressions for guard in rule.guards))}.
  Definition runtime_effects : list string :=
    {_string_list([
        f"{effect.uop}:{effect.primitive}:{effect.classification}"
        for effect in rule.runtime_effects
    ])}.
  Definition required_fast_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.
  Definition required_hybrid_contract : string :=
    {_rocq_string(hybrid_contract)}.

  Definition extracted_state (input : {input_type}) : KwState :=
    {state_projection} input.
  Definition extracted_guard (input : {input_type}) : bool :=
    {guard} (extracted_state input).
  Definition extracted_specialized (input : {input_type}) : KwOutcome :=
    {specialized} (extracted_state input).
{generic_definition}
  Definition extracted_deopt (input : {input_type}) : {input_type} := input.
  Definition extracted_fast_path_precondition
      (input : {input_type}) : Prop :=
    {precondition} (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard. apply {guard_theorem}. exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input) (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof.
    {deopt_proof}
  Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := {input_type};
       CPythonSpecialization.Outcome := KwOutcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch (input : {input_type}) : KwOutcome :=
    {family_dispatch} (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input) (extracted_generic input).
  Proof.
    {conditional_proof}
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      extracted_dispatch input = {dispatch_rhs}.
  Proof. {dispatch_proof} Qed.
End {module_name}.

Print Assumptions {module_name}.extracted_guard_sufficient.
Print Assumptions {module_name}.extracted_refinement.
Print Assumptions {module_name}.extracted_deopt_preservation.
Print Assumptions
  {module_name}.extracted_conditional_contextual_refinement.
Print Assumptions {module_name}.extracted_dispatch_matches_generic.
'''


def _generate_call_kw(rule: SpecializationRule) -> str:
    if rule.name not in {CALL_KW_PY_TARGET, CALL_KW_NON_PY_TARGET}:
        raise CodegenError(f"CALL_KW refinement backend unavailable: {rule.name}")
    return _render_call_kw(rule, is_python=rule.name == CALL_KW_PY_TARGET)


def _generate_call_kw_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    """Render the guarded Python-keyword frame variant from structure."""

    if rule.family != "CALL_KW" or rule.deopt.target != "CALL_KW":
        raise CodegenError("keyword-call template family/deopt changed")
    bound = "-> im_self" in rule.fast_action.body
    recorded_inputs = ("func", "self", "args", "kwnames")
    if not rule.guards:
        raise CodegenError("keyword-call macro stack boundary changed")
    if (
        rule.fast_action.inputs == recorded_inputs
        and rule.guards[0].condition == "IS_PEP523_HOOKED ( tstate )"
    ):
        implicit_stack = False
    elif (
        rule.fast_action.inputs == ()
        and rule.guards[0].condition == "tstate -> interp -> eval_frame"
    ):
        implicit_stack = True
    else:
        raise CodegenError("keyword-call macro stack boundary changed")
    expected_shape = (
        (
            9 if implicit_stack else 10,
            6,
            (None, None, "PyFunction_Check", None, "PyStackRef_IsNull", None),
        )
        if bound
        else (
            7 if implicit_stack else 8,
            4,
            (None, "PyFunction_Check", None, None),
        )
    )
    if (
        len(rule.parts) != expected_shape[0]
        or len(rule.guards) != expected_shape[1]
        or tuple(guard.predicate for guard in rule.guards)
        != expected_shape[2]
        or not any(
            "py_recursion_remaining <= 1" in guard.condition
            for guard in rule.guards
        )
        or "_PyEvalFramePushAndInit" not in rule.fast_action.body
        or "PyTuple_GET_SIZE ( kwnames_o )" not in rule.fast_action.body
        or len(rule.runtime_effects) != 1
        or rule.runtime_effects[0].primitive != "ERROR_IF"
        or rule.runtime_effects[0].classification != "python_exception"
    ):
        raise CodegenError("keyword-call template structure changed")
    return _render_call_kw(
        rule,
        is_python=True,
        is_bound=bound,
        generic_path_ir=generic_path_ir,
    )


def _generate_call_kw_non_py_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    """Render raw keyword vectorcall from its extracted structure."""

    body = rule.fast_action.body
    retained = "_Py_VectorCall_StackRefSteal" in body
    consuming = (
        "PyObject_Vectorcall (" in body
        and "STACKREFS_TO_PYOBJECTS (" in body
        and "STACKREFS_TO_PYOBJECTS_CLEANUP (" in body
        and "DECREF_INPUTS ( )" in body
        and "PyStackRef_CLOSE ( kwnames )" in body
    )
    expected_effects = (
        (
            ("ERROR_IF", "true", "python_exception"),
            ("ERROR_IF", "res_o == NULL", "python_exception"),
            ("ERROR_IF", "err != 0", "python_exception"),
        )
        if consuming
        else (
            ("ERROR_IF", "res_o == NULL", "python_exception"),
            ("ERROR_IF", "err != 0", "python_exception"),
        )
    )
    if (
        rule.family != "CALL_KW"
        or rule.deopt.target != "CALL_KW"
        or rule.fast_action.kind != "uop"
        or retained == consuming
        or len(rule.parts) != 5
        or len(rule.guards) != 2
        or "PyFunction_Check" not in rule.guards[0].condition
        or "& PyMethod_Type" not in rule.guards[1].condition
        or len(rule.fast_action.outputs) != 1
        or tuple(
            (effect.primitive, effect.condition, effect.classification)
            for effect in rule.runtime_effects
        ) != expected_effects
    ):
        raise CodegenError("non-Python keyword vectorcall structure changed")
    required_fragments = (
        (
            "STACKREFS_TO_PYOBJECTS (",
            "CONVERSION_FAILED ( args_o )",
            "PyObject_Vectorcall",
            "PyTuple_GET_SIZE ( kwnames_o )",
            "PY_VECTORCALL_ARGUMENTS_OFFSET",
            "PyStackRef_CLOSE ( kwnames )",
            "STACKREFS_TO_PYOBJECTS_CLEANUP ( args_o )",
            "DECREF_INPUTS ( )",
        )
        if consuming
        else ("_Py_VectorCall_StackRefSteal",)
    )
    if any(fragment not in body for fragment in required_fragments):
        raise CodegenError("non-Python keyword vectorcall evidence changed")
    return _render_call_kw(
        rule,
        is_python=False,
        generic_path_ir=generic_path_ir,
    )


def _generate_call_ex_non_py_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    """Render direct non-Python CALL_FUNCTION_EX from structure."""

    if (
        rule.family != "CALL_FUNCTION_EX"
        or rule.deopt.target != "CALL_FUNCTION_EX"
        or rule.fast_action.kind != "macro"
        or not rule.guards
        or not rule.runtime_effects
        or any(
            effect.classification != "python_exception"
            for effect in rule.runtime_effects
        )
    ):
        raise CodegenError("non-Python extended-call structure changed")
    return _render_call_ex_non_py(
        rule,
        generic_path_ir=generic_path_ir,
    )


def _generate_call_ex_py_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    """Render guarded Python CALL_FUNCTION_EX from source structure."""

    if (
        rule.family != "CALL_FUNCTION_EX"
        or rule.deopt.target != "CALL_FUNCTION_EX"
        or rule.fast_action.kind != "macro"
        or not any(
            "recursion_remaining" in guard.condition.replace(" ", "")
            for guard in rule.guards
        )
    ):
        raise CodegenError("guarded Python extended-call structure changed")

    generic_definition = '''  Definition extracted_generic (input : Input) : ExOutcome :=
    generic_call_ex (extracted_state input).'''
    refinement_proof = '''intros input Hguard.
    apply source_call_ex_py_refinement. exact Hguard.'''
    deopt_proof = '''intros input Hguard.
    apply call_ex_py_guarded_deopt_preservation. exact Hguard.'''
    conditional_proof = '''intros input.
    apply dispatch_call_ex_py_guarded_matches_generic.
    apply py_installed_frame_contract.'''
    dispatch_rhs = "generic_call_ex (extracted_state input)"
    dispatch_proof = (
        "intros input. exact (extracted_conditional_contextual_refinement input)."
    )
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation
            != "python-extended-call-with-frame-and-exception-effects"
            or generic_path_ir.value_domain != "python-extended-frame-entry"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed Python CALL_FUNCTION_EX path disagrees "
                "with the source action"
            )
        generic_definition = f'''  (** Extended-call normalization, frame
      entry, installer routing, and observable effects are SourceEffect-bound. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic (input : Input) : ExOutcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_call_ex (extracted_state input).'''
        refinement_proof = (
            "intros input Hguard. unfold extracted_generic. "
            "rewrite Hguard. reflexivity."
        )
        deopt_proof = "reflexivity."
        conditional_proof = '''intros input.
    unfold extracted_dispatch, dispatch_call_ex_py_guarded,
      extracted_generic, extracted_guard, extracted_specialized.
    destruct (guard_call_ex_py_guarded (extracted_state input)); reflexivity.'''
        dispatch_rhs = "extracted_generic input"
        dispatch_proof = "exact extracted_conditional_contextual_refinement."

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import CallEx.
From CRIS.cpython_call.generated Require Import CallExConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module CallExPyExtracted.
  Import CPythonCallEx CallExConstructionExtracted.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list([getattr(part, "name", "flush") for part in rule.parts])}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition guard_logical_slot_offsets : list (list nat) :=
    {_nat_lists(tuple(guard.stack_offsets for guard in rule.guards))}.
  Definition guard_physical_offset_expressions : list (list string) :=
    {_string_lists(tuple(guard.stack_offset_expressions for guard in rule.guards))}.
  Definition runtime_effects : list string :=
    {_string_list([
        f"{effect.uop}:{effect.primitive}:{effect.classification}"
        for effect in rule.runtime_effects
    ])}.
  Definition required_fast_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.

  Definition Input : Type := PyInstalledInput.
  Definition extracted_state (input : Input) : ExState :=
    py_installed_state input.
  Definition extracted_guard (input : Input) : bool :=
    guard_call_ex_py_guarded (extracted_state input).
  Definition extracted_specialized (input : Input) : ExOutcome :=
    specialized_call_ex_py (extracted_state input).
{generic_definition}
  Definition extracted_deopt (input : Input) : Input := input.
  Definition extracted_fast_path_precondition (input : Input) : Prop :=
    ex_py_guarded_fast_path_precondition (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard.
    apply call_ex_py_guarded_guard_sufficient. exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input) (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof.
    {deopt_proof}
  Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := Input;
       CPythonSpecialization.Outcome := ExOutcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch (input : Input) : ExOutcome :=
    dispatch_call_ex_py_guarded (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input) (extracted_generic input).
  Proof.
    {conditional_proof}
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      extracted_dispatch input = {dispatch_rhs}.
  Proof.
    {dispatch_proof}
  Qed.
End CallExPyExtracted.

Print Assumptions CallExPyExtracted.extracted_guard_sufficient.
Print Assumptions CallExPyExtracted.extracted_refinement.
Print Assumptions CallExPyExtracted.extracted_deopt_preservation.
Print Assumptions
  CallExPyExtracted.extracted_conditional_contextual_refinement.
Print Assumptions CallExPyExtracted.extracted_dispatch_matches_generic.
'''


def _generate_missing_recursion_witness_template(
    rule: SpecializationRule,
) -> str:
    """Generate a source-linked refutation adapter without opcode dispatch."""

    has_recursion_guard = any(
        "py_recursion_remaining <= 1" in guard.condition
        for guard in rule.guards
    )
    if has_recursion_guard or "py_recursion_remaining --" not in rule.fast_action.body:
        raise CodegenError(
            "missing-recursion witness requires unchecked frame accounting"
        )
    if rule.family == "CALL_KW":
        recorded_inputs = ("func", "self", "args", "kwnames")
        recorded_stack_boundary = (
            rule.fast_action.inputs == recorded_inputs
            and len(rule.parts) == 9
            and bool(rule.guards)
            and rule.guards[0].condition == "IS_PEP523_HOOKED ( tstate )"
        )
        implicit_stack_boundary = (
            rule.fast_action.inputs == ()
            and len(rule.parts) == 8
            and bool(rule.guards)
            and rule.guards[0].condition == "tstate -> interp -> eval_frame"
        )
        if (
            rule.deopt.target != "CALL_KW"
            or recorded_stack_boundary == implicit_stack_boundary
            or len(rule.guards) != 5
            or not any("& PyMethod_Type" in guard.condition for guard in rule.guards)
            or not any(guard.predicate == "PyFunction_Check" for guard in rule.guards)
            or "-> im_self" not in rule.fast_action.body
            or "PyTuple_GET_SIZE ( kwnames_o )" not in rule.fast_action.body
        ):
            raise CodegenError("bound keyword-call witness structure changed")
        module_name = "CallKwBoundMethodFailureExtracted"
        construction_module = "CallKwBoundMethodConstructionExtracted"
        call_module = "CallKw"
        import_module = "CPythonCallKw"
        source_theorem = "source_call_kw_bound_method_refinement_refuted"
        state_predicate = (
            "exact bound method with a Python function, PEP 523 disabled, "
            "well-formed keyword-call stack, and py_recursion_remaining = 0"
        )
        generic_observation = "RecursionError at generic inline-frame entry"
        specialized_observation = "frame entry through unchecked _PUSH_FRAME"
        theorem_statement = '''
    guard_call_kw_bound_method bound_method_recursion_counterexample = true /\\
    ~ contextual_refinement
        (specialized_call_kw_bound_method bound_method_recursion_counterexample)
        (generic_call_kw bound_method_recursion_counterexample)'''
    elif rule.family == "CALL_FUNCTION_EX":
        if (
            rule.deopt.target != "CALL_FUNCTION_EX"
            or len(rule.guards) != 3
            or sum("& PyFunction_Type" in guard.condition for guard in rule.guards) != 1
            or sum("_PyFunction_Vectorcall" in guard.condition for guard in rule.guards) != 1
            or "PySequence_Tuple" not in rule.fast_action.body
            or "_PyEvalFramePushAndInit_Ex" not in rule.fast_action.body
        ):
            raise CodegenError("CALL_FUNCTION_EX witness structure changed")
        module_name = "CallExPyFailureExtracted"
        construction_module = "CallExConstructionExtracted"
        call_module = "CallEx"
        import_module = "CPythonCallEx"
        source_theorem = "source_call_ex_py_refinement_failure_region"
        state_predicate = (
            "exact built-in Python function with default vectorcall, PEP 523 "
            "disabled, well-formed CALL_FUNCTION_EX stack, and "
            "py_recursion_remaining = 0"
        )
        generic_observation = "RecursionError at start_frame"
        specialized_observation = "frame result through unchecked _PUSH_FRAME"
        theorem_statement = '''
    ex_source_precondition ex_recursion_counterexample /\\
    ex_frame_contract ex_recursion_counterexample /\\
    guard_call_ex_py ex_recursion_counterexample = true /\\
    ~ contextual_refinement
        (specialized_call_ex_py ex_recursion_counterexample)
        (generic_call_ex ex_recursion_counterexample)'''
    else:
        raise CodegenError("missing-recursion witness bound to another family")

    return f'''(** Generated source-linked failure-region adapter from
    {rule.source.cpython_version} ({rule.source.commit}).  This theorem does
    not classify the CPython implementation as a bug.  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import {call_module}.
From CRIS.cpython_call.generated Require Import {construction_module}.

Import ListNotations.
Open Scope string_scope.

Module {module_name}.
  Import {import_module} {construction_module}.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list([getattr(part, "name", "flush") for part in rule.parts])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition witness_state_predicate : string :=
    {_rocq_string(state_predicate)}.
  Definition generic_observation : string :=
    {_rocq_string(generic_observation)}.
  Definition specialized_observation : string :=
    {_rocq_string(specialized_observation)}.
  Definition bug_classification : bool := false.

  Theorem extracted_failure_region :{theorem_statement}.
  Proof. exact {source_theorem}. Qed.
End {module_name}.

Print Assumptions {module_name}.extracted_failure_region.
'''


def _generate_control_flow(
    rule: SpecializationRule, *, structural: bool = False,
    normalized_rule: "NormalizedRule | None" = None,
    generic_path_ir: "GenericPathIR | None" = None,
    renderer_terminal_id: str | None = None,
) -> str:
    specs = {
        "JumpBackwardNoJit": (
            "JumpBackwardNoJitExtracted",
            "JumpBackwardNoJit",
        ),
        "JumpBackwardJit": (
            "JumpBackwardJitExtracted",
            "JumpBackwardJit",
        ),
        "ResumeCheck": (
            "ResumeCheckExtracted",
            "ResumeCheck",
        ),
        "ResumeCheckJit": (
            "ResumeCheckJitExtracted",
            "ResumeCheckJit",
        ),
    }
    if structural:
        from .templates.typed_renderer_bindings import typed_renderer_bindings

        if normalized_rule is None:
            raise CodegenError(
                "structural backend requires the matched normalized rule"
            )
        if renderer_terminal_id is None:
            raise CodegenError(
                "structural control renderer lacks its typed terminal"
            )
        normalized = normalized_rule
        try:
            bindings = dict(typed_renderer_bindings(
                renderer_terminal_id, normalized
            ))
        except ValueError as error:
            raise CodegenError(str(error)) from error
        kind = bindings.get("control_transfer_kind")
        try:
            module_name, kind = specs[kind]
        except KeyError as error:
            raise CodegenError(
                "control-transfer semantic kind has no Rocq backend"
            ) from error
        expected_contract = (
            f"trusted:macro:{rule.fast_action.uop.removeprefix('macro:')}"
            if rule.fast_action.kind == "macro"
            else f"trusted:uop:{rule.fast_action.uop}"
        )
        if rule.fast_action.trusted_contract != expected_contract:
            raise CodegenError("control-transfer action contract changed")
        macro_parts = tuple(
            getattr(part, "name", "flush") for part in rule.parts
        )
    else:
        from .templates.normalize import normalize_rule

        normalized = normalize_rule(rule)
        if rule.family != rule.deopt.target:
            raise CodegenError("control-flow family/deopt target changed")
        features = frozenset(normalized.action.semantic_features)
        runtime_protocol = tuple(
            (effect.role, effect.primitive, effect.classification)
            for effect in normalized.runtime_effects
        )
        guard_protocol = tuple(
            (guard.semantic_kind, guard.exit_kind)
            for guard in normalized.guards
        )
        tier2 = any(
            feature.startswith("control-jit-")
            for feature in features
        )
        if rule.family == "JUMP_BACKWARD":
            if guard_protocol:
                raise CodegenError("control-transfer execution guards changed")
            if runtime_protocol != (
                ("auxiliary", "ERROR_IF", "python_exception"),
            ):
                raise CodegenError("control-transfer runtime effects changed")
            if not {
                "control-periodic-check", "control-backward-jump"
            } <= features:
                raise CodegenError("control-transfer action/effects changed")
            semantic_kind = (
                "JumpBackwardJit" if tier2 else "JumpBackwardNoJit"
            )
        elif rule.family == "RESUME":
            if guard_protocol != (
                ("emscripten-signal-clock-ready", "DEOPT_IF"),
                ("resume-eval-breaker-version-match", "DEOPT_IF"),
                ("thread-local-bytecode-index-match", "DEOPT_IF"),
            ):
                raise CodegenError("control-transfer execution guards changed")
            if runtime_protocol:
                raise CodegenError("control-transfer runtime effects changed")
            if not {
                "control-resume-eval-breaker",
                "control-resume-tlbc-index",
            } <= features:
                raise CodegenError("control-transfer action/effects changed")
            semantic_kind = "ResumeCheckJit" if tier2 else "ResumeCheck"
        else:
            raise CodegenError(
                f"control-flow refinement backend unavailable: {rule.family}"
            )
        module_name, kind = specs[semantic_kind]
        expected_contract = (
            f"trusted:macro:{rule.fast_action.uop.removeprefix('macro:')}"
            if rule.fast_action.kind == "macro"
            else f"trusted:uop:{rule.fast_action.uop}"
        )
        if rule.fast_action.trusted_contract != expected_contract:
            raise CodegenError("control-transfer action contract changed")
        macro_parts = tuple(
            getattr(part, "name", "flush") for part in rule.parts
        )

    generic_definition = f'''  Definition extracted_generic (input : Input) : Outcome :=
    generic_control {kind} (extracted_state input).'''
    refinement_proof = (
        "intros input Hguard. apply source_control_refinement. exact Hguard."
    )
    conditional_proof = '''intros input.
    apply dispatch_control_matches_generic.
    apply source_installation_sound.'''
    dispatch_rhs = f"generic_control {kind} (extracted_state input)"
    dispatch_proof = '''intros input.
    exact (CPythonSpecialization.conditional_contextual_refinement
      extracted_semantics extracted_proof_obligations input).'''
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation
            not in {
                "backward-control-transfer",
                "resume-maintenance-check",
            }
            or generic_path_ir.value_domain
            != "control-transfer-construction"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed control-flow path disagrees with the source action"
            )
        generic_definition = f'''  (** The source-derived relational slice
      covers the generic control component and the selected tier action. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic (input : Input) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_control {kind} (extracted_state input).'''
        refinement_proof = (
            "intros input Hguard. unfold extracted_generic. "
            "rewrite Hguard. reflexivity."
        )
        conditional_proof = f'''intros input.
    unfold extracted_dispatch, dispatch_control, extracted_generic,
      extracted_guard, extracted_specialized.
    destruct (guard_control {kind} (extracted_state input)); reflexivity.'''
        dispatch_proof = '''intros input.
    transitivity (extracted_generic input).
    - exact (CPythonSpecialization.conditional_contextual_refinement
        extracted_semantics extracted_proof_obligations input).
    - unfold extracted_generic.
      destruct (extracted_guard input) eqn:Hguard.
      + unfold extracted_specialized.
        apply control_refinement.
        * apply source_installation_sound.
        * exact Hguard.
      + reflexivity.'''

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_control_flow Require Import ControlFlow.
From CRIS.cpython_control_flow.generated Require Import ControlFlowConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module {module_name}.
  Import CPythonControlFlow ControlFlowConstructionExtracted.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list(list(macro_parts))}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition runtime_effects : list string :=
    {_string_list([
        f"{effect.uop}:{effect.primitive}:{effect.classification}"
        for effect in rule.runtime_effects
    ])}.
  Definition required_fast_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.
  Definition required_hybrid_contract : string :=
    "tier-2/JIT transitions observationally equal generic control flow".

  Definition Input : Type := InstalledInput {kind}.
  Definition extracted_state (input : Input) : State :=
    installed_state {kind} input.
  Definition extracted_jit (input : Input) : JitOracle :=
    installed_jit_contract {kind} input.
  Definition extracted_guard (input : Input) : bool :=
    guard_control {kind} (extracted_state input).
  Definition extracted_specialized (input : Input) : Outcome :=
    specialized_control {kind} (extracted_jit input) (extracted_state input).
{generic_definition}
  Definition extracted_deopt (input : Input) : Input := input.
  Definition extracted_fast_path_precondition (input : Input) : Prop :=
    fast_path_precondition {kind} (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard.
    apply control_guard_sufficient.
    - apply source_installation_sound.
    - exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input) (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := Input;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch (input : Input) : Outcome :=
    dispatch_control {kind} (extracted_jit input) (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input) (extracted_generic input).
  Proof.
    {conditional_proof}
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      CPythonSpecialization.dispatch extracted_semantics input = {dispatch_rhs}.
  Proof. {dispatch_proof} Qed.
End {module_name}.

Print Assumptions {module_name}.extracted_guard_sufficient.
Print Assumptions {module_name}.extracted_refinement.
Print Assumptions {module_name}.extracted_deopt_preservation.
Print Assumptions
  {module_name}.extracted_conditional_contextual_refinement.
Print Assumptions {module_name}.extracted_dispatch_matches_generic.
'''


def _generate_call_purpose(
    rule: SpecializationRule,
    *,
    structural: bool = False,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    specs = {
        CALL_PURPOSE_BUILTIN_CLASS: (
            "CallBuiltinClassExtracted",
            "CallBuiltinClass",
            "direct-builtin-class/vectorcall completion and periodic equivalence",
        ),
        CALL_PURPOSE_ISINSTANCE: (
            "CallIsInstanceExtracted",
            "CallIsInstance",
            "PyObject_IsInstance/vectorcall completion equivalence plus periodic quiescence",
        ),
        CALL_PURPOSE_LIST_APPEND: (
            "CallListAppendExtracted",
            "CallListAppend",
            "list-append heap/exception equivalence plus periodic quiescence",
        ),
    }
    if structural:
        from .templates.families.call_fixed_purpose import (
            PURPOSE_BUILTIN_CLASS,
            PURPOSE_BUILTIN_CLASS_CONSUMING,
            PURPOSE_ISINSTANCE,
            PURPOSE_ISINSTANCE_CONSUMING,
            PURPOSE_LIST_APPEND,
            PURPOSE_LIST_APPEND_CONSUMING,
            _PARTS as CALL_PURPOSE_PARTS,
        )
        from .templates.normalize import normalize_rule

        normalized = normalize_rule(rule)
        variants = (
            PURPOSE_BUILTIN_CLASS,
            PURPOSE_ISINSTANCE,
            PURPOSE_LIST_APPEND,
            PURPOSE_BUILTIN_CLASS_CONSUMING,
            PURPOSE_ISINSTANCE_CONSUMING,
            PURPOSE_LIST_APPEND_CONSUMING,
        )
        matches = tuple(
            variant
            for variant in variants
            if normalized.action.input_arity == variant.action_input_arity
            and normalized.action.output_arity == variant.action_output_arity
            and normalized.action.semantic_features == variant.action_features
        )
        if len(matches) != 1:
            raise CodegenError(
                "fixed-purpose observable structure does not select one variant"
            )
        variant = matches[0]
        variant_specs = {
            PURPOSE_BUILTIN_CLASS.variant_id: specs[CALL_PURPOSE_BUILTIN_CLASS],
            PURPOSE_ISINSTANCE.variant_id: specs[CALL_PURPOSE_ISINSTANCE],
            PURPOSE_LIST_APPEND.variant_id: specs[CALL_PURPOSE_LIST_APPEND],
            PURPOSE_BUILTIN_CLASS_CONSUMING.variant_id:
                specs[CALL_PURPOSE_BUILTIN_CLASS],
            PURPOSE_ISINSTANCE_CONSUMING.variant_id:
                specs[CALL_PURPOSE_ISINSTANCE],
            PURPOSE_LIST_APPEND_CONSUMING.variant_id:
                specs[CALL_PURPOSE_LIST_APPEND],
        }
        module_name, kind, hybrid_contract = variant_specs[variant.variant_id]
        expected_contract = f"trusted:uop:{rule.fast_action.uop}"
        if (
            rule.family != "CALL"
            or rule.deopt.target != "CALL"
            or normalized.parts != CALL_PURPOSE_PARTS[variant.variant_id]
            or tuple(g.predicate for g in normalized.guards)
            != variant.guard_predicates
            or tuple(g.condition for g in normalized.guards)
            != variant.guard_conditions
            or tuple(g.semantic_kind for g in normalized.guards)
            != variant.guard_semantic_kinds
            or tuple(g.exit_kind for g in normalized.guards)
            != variant.guard_exit_kinds
            or tuple(g.stack_offsets for g in normalized.guards)
            != variant.guard_offsets
            or tuple(g.physical_offsets for g in normalized.guards)
            != variant.guard_physical_offsets
            or tuple(
                (item.role, item.exit_kind, item.classification)
                for item in normalized.exits
            ) != variant.exit_protocol
            or tuple(
                (item.role, item.primitive, item.classification)
                for item in normalized.runtime_effects
            ) != variant.runtime_effects
            or normalized.action.kind != "uop"
            or normalized.action.semantic_boundary != "direct-uop"
            or rule.fast_action.trusted_contract != expected_contract
        ):
            raise CodegenError(
                "fixed-purpose observable structural proof binding changed"
            )
        macro_parts = tuple(
            getattr(part, "name", "flush") for part in rule.parts
        )
    else:
        try:
            module_name, kind, hybrid_contract = specs[rule.name]
        except KeyError as error:
            raise CodegenError(
                f"call-purpose refinement backend unavailable: {rule.name}"
            ) from error
        macro_parts = tuple(
            getattr(part, "name", "flush") for part in rule.parts
        )

    generic_definition = f'''  Definition extracted_generic (input : Input) : PurposeOutcome :=
    generic_purpose_call {kind} (extracted_state input).'''
    refinement_proof = (
        "intros input Hguard. apply source_purpose_refinement. exact Hguard."
    )
    conditional_proof = f'''intros input.
    apply dispatch_purpose_matches_generic.
    - apply source_precondition_sound.
    - apply source_contract_explicit.'''
    dispatch_rhs = f"generic_purpose_call {kind} (extracted_state input)"
    dispatch_proof = (
        "intros input. exact (extracted_conditional_contextual_refinement input)."
    )
    if generic_path_ir is not None:
        if (
            not generic_path_ir.resolved
            or generic_path_ir.extraction_kind
            != "guard-directed-source-effect-slice"
            or generic_path_ir.semantic_operation
            != "fixed-purpose-call-with-heap-and-periodic-effects"
            or generic_path_ir.value_domain != "fixed-purpose-observable-call"
            or generic_path_ir.input_arity != len(rule.fast_action.inputs)
            or generic_path_ir.output_arity != len(rule.fast_action.outputs)
        ):
            raise CodegenError(
                "guard-directed observable CALL path disagrees with the source action"
            )
        generic_definition = f'''  (** Generic CALL observation, installer
      context, selected action, heap, and periodic effects are SourceEffect-bound. *)
  Definition generic_path_semantic_sha256 : string :=
    {_rocq_string(generic_path_ir.semantic_sha256)}.
  Definition generic_path_binding_sha256 : string :=
    {_rocq_string(generic_path_ir.binding_sha256)}.
  Definition generic_path_source_content_sha256 : string :=
    {_rocq_string(generic_path_ir.source_content_hash)}.

  Definition extracted_generic (input : Input) : PurposeOutcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_purpose_call {kind} (extracted_state input).'''
        refinement_proof = (
            "intros input Hguard. unfold extracted_generic. "
            "rewrite Hguard. reflexivity."
        )
        conditional_proof = f'''intros input.
    unfold extracted_dispatch, dispatch_purpose, extracted_generic,
      extracted_guard, extracted_specialized.
    destruct (guard_purpose {kind} (extracted_state input)); reflexivity.'''
        dispatch_rhs = "extracted_generic input"
        dispatch_proof = "exact extracted_conditional_contextual_refinement."

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import CallPurpose.
From CRIS.cpython_call.generated Require Import CallPurposeConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module {module_name}.
  Import CPythonCallPurpose CallPurposeConstructionExtracted.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition macro_parts : list string :=
    {_string_list(list(macro_parts))}.
  Definition guard_uops : list string :=
    {_string_list([guard.uop for guard in rule.guards])}.
  Definition guard_conditions : list string :=
    {_string_list([guard.condition for guard in rule.guards])}.
  Definition guard_physical_offset_expressions : list (list string) :=
    {_string_lists(tuple(guard.stack_offset_expressions for guard in rule.guards))}.
  Definition runtime_effects : list string :=
    {_string_list([
        f"{effect.uop}:{effect.primitive}:{effect.classification}"
        for effect in rule.runtime_effects
    ])}.
  Definition required_fast_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.
  Definition required_hybrid_contract : string :=
    {_rocq_string(hybrid_contract)}.

  Definition Input : Type := InstalledInput {kind}.
  Definition extracted_state (input : Input) : PurposeState :=
    installed_state {kind} input.
  Definition extracted_guard (input : Input) : bool :=
    guard_purpose {kind} (extracted_state input).
  Definition extracted_specialized (input : Input) : PurposeOutcome :=
    specialized_purpose_call {kind} (extracted_state input).
{generic_definition}
  Definition extracted_deopt (input : Input) : Input := input.
  Definition extracted_fast_path_precondition (input : Input) : Prop :=
    purpose_fast_path_precondition {kind} (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard. apply purpose_guard_sufficient.
    - apply source_precondition_sound.
    - exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input) (extracted_generic input).
  Proof.
    {refinement_proof}
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := Input;
       CPythonSpecialization.Outcome := PurposeOutcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch (input : Input) : PurposeOutcome :=
    dispatch_purpose {kind} (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input) (extracted_generic input).
  Proof.
    {conditional_proof}
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      extracted_dispatch input = {dispatch_rhs}.
  Proof. {dispatch_proof} Qed.
End {module_name}.

Print Assumptions {module_name}.extracted_guard_sufficient.
Print Assumptions {module_name}.extracted_refinement.
Print Assumptions {module_name}.extracted_deopt_preservation.
Print Assumptions
  {module_name}.extracted_conditional_contextual_refinement.
Print Assumptions {module_name}.extracted_dispatch_matches_generic.
'''


RocqBackend = Callable[..., str]

def _generate_control_backward_template(
    rule: SpecializationRule,
    normalized_rule: "NormalizedRule",
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    return _generate_control_flow(
        rule,
        structural=True,
        normalized_rule=normalized_rule,
        generic_path_ir=generic_path_ir,
        renderer_terminal_id="control-flow.backward-transfer.v1",
    )


def _generate_control_resume_template(
    rule: SpecializationRule,
    normalized_rule: "NormalizedRule",
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    return _generate_control_flow(
        rule,
        structural=True,
        normalized_rule=normalized_rule,
        generic_path_ir=generic_path_ir,
        renderer_terminal_id="control-flow.resume-maintenance.v1",
    )


def _generate_send_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    return _generate_send(
        rule,
        structural=True,
        generic_path_ir=generic_path_ir,
    )


def _generate_get_iter_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    return _generate_get_iter(
        rule,
        structural=True,
        generic_path_ir=generic_path_ir,
    )


def _generate_for_iter_template(
    rule: SpecializationRule,
    normalized_rule: "NormalizedRule",
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    return _generate_for_iter(
        rule,
        structural=True,
        normalized_rule=normalized_rule,
        generic_path_ir=generic_path_ir,
    )


def _generate_store_subscr_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    return _generate_store_subscr(
        rule,
        structural=True,
        generic_path_ir=generic_path_ir,
    )


def _generate_contains_op_template(
    rule: SpecializationRule,
    normalized_rule: "NormalizedRule",
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    from .contains_op_rule_rocq_codegen import (
        ContainsOpRuleCodegenError,
        generate_contains_op_rule_rocq,
    )

    try:
        return generate_contains_op_rule_rocq(
            rule,
            normalized_rule,
            generic_path_ir=generic_path_ir,
        )
    except ContainsOpRuleCodegenError as error:
        raise CodegenError(str(error)) from error


def _generate_unicode_add_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    return _generate_unicode_add(
        rule,
        structural=True,
        generic_path_ir=generic_path_ir,
    )


def _generate_binary_extend_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    return _generate_final_rule(
        rule,
        structural=True,
        generic_path_ir=generic_path_ir,
    )


def _generate_call_alloc_init_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    return _generate_final_rule(
        rule,
        structural=True,
        generic_path_ir=generic_path_ir,
    )


def _generate_call_purpose_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    return _generate_call_purpose(
        rule,
        structural=True,
        generic_path_ir=generic_path_ir,
    )


def _generate_to_bool_always_true_template(
    rule: SpecializationRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    return _generate_to_bool_always_true(
        rule,
        structural=True,
        generic_path_ir=generic_path_ir,
    )


def _generate_load_super_attr_template(
    rule: SpecializationRule,
    normalized_rule: "NormalizedRule",
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    return _generate_load_super_attr(
        rule,
        structural=True,
        normalized_rule=normalized_rule,
        generic_path_ir=generic_path_ir,
    )


def _generate_load_const_template(rule: SpecializationRule) -> str:
    if rule.family != "LOAD_CONST" or rule.deopt.target != "LOAD_CONST":
        raise CodegenError("LOAD_CONST backend received another family")
    if rule.guards or rule.exits or rule.runtime_effects:
        raise CodegenError("LOAD_CONST direct action acquired a guard/exit/effect")
    if len(rule.parts) != 1 or not isinstance(rule.parts[0], UopPart):
        raise CodegenError("LOAD_CONST is no longer one direct uop")
    part = rule.parts[0]
    if (
        part.name != rule.fast_action.uop
        or part.annotations
        or part.caches
        or part.stack.inputs
        or len(part.stack.outputs) != 1
    ):
        raise CodegenError("LOAD_CONST direct-uop stack/cache protocol changed")
    if (
        rule.fast_action.kind != "uop"
        or rule.fast_action.helper is not None
        or rule.fast_action.semantic_operation is not None
        or rule.fast_action.inputs
        or len(rule.fast_action.outputs) != 1
        or rule.fast_action.trusted_contract
        != f"trusted:uop:{rule.fast_action.uop}"
    ):
        raise CodegenError("LOAD_CONST action/contract boundary changed")

    body = rule.fast_action.body
    common = "GETITEM ( FRAME_CO_CONSTS , oparg )" in body
    mortal = (
        common
        and "PyStackRef_FromPyObjectNewMortal ( obj )" in body
        and "PyStackRef_FromPyObjectImmortal ( obj )" not in body
        and "assert ( _Py_IsImmortal ( obj ) )" not in body
    )
    immortal = (
        common
        and "PyStackRef_FromPyObjectImmortal ( obj )" in body
        and "assert ( _Py_IsImmortal ( obj ) )" in body
        and "PyStackRef_FromPyObjectNewMortal ( obj )" not in body
    )
    if mortal == immortal:
        raise CodegenError("LOAD_CONST constructor variant is unknown/ambiguous")
    if immortal:
        module = "LoadConstImmortalExtracted"
        guard = "guard_immortal"
        precondition = "immortal_precondition"
        specialized = "specialized_immortal"
        guard_theorem = "immortal_guard_sufficient"
        refinement_theorem = "immortal_refinement"
        dispatch_theorem = "dispatch_immortal_matches_generic"
        variant = "immortal-stackref"
    else:
        module = "LoadConstMortalExtracted"
        guard = "guard_mortal"
        precondition = "mortal_precondition"
        specialized = "specialized_mortal"
        guard_theorem = "mortal_guard_sufficient"
        refinement_theorem = "mortal_refinement"
        dispatch_theorem = "dispatch_mortal_matches_generic"
        variant = "mortal-stackref"

    return f'''(** Generated by [tools.cpython_specialize] from
    {rule.source.cpython_version} ({rule.source.commit}).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_const Require Import LoadConst.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadConst.

  Definition source_version : string := {_rocq_string(rule.source.cpython_version)}.
  Definition source_commit : string := {_rocq_string(rule.source.commit)}.
  Definition source_file : string := {_rocq_string(rule.source.file)}.
  Definition source_line : nat := {rule.source.line}.
  Definition opcode_name : string := {_rocq_string(rule.name)}.
  Definition opcode_number : nat := {rule.opcode}.
  Definition family_name : string := {_rocq_string(rule.family)}.
  Definition deopt_target : string := {_rocq_string(rule.deopt.target)}.
  Definition guard_conditions : list string := [].
  Definition fast_uop : string := {_rocq_string(rule.fast_action.uop)}.
  Definition required_contract : string :=
    {_rocq_string(rule.fast_action.trusted_contract)}.
  Definition installation_variant : string := {_rocq_string(variant)}.
  Definition installation_guard_kind : string :=
    "producer-side-immortality-selection".

  Definition extracted_guard : State -> bool := {guard}.
  Definition extracted_specialized : State -> Outcome := {specialized}.

  Definition extracted_dispatch (s : State) : Outcome :=
    match extracted_specialized s with
    | Deoptimized s' => generic_load_const s'
    | out => out
    end.

  Theorem extracted_guard_sufficient :
    forall s,
      extracted_guard s = true -> {precondition} s.
  Proof. exact {guard_theorem}. Qed.

  Theorem extracted_guarded_refinement :
    forall s,
      extracted_guard s = true ->
      contextual_refinement
        (extracted_specialized s) (generic_load_const s).
  Proof. exact {refinement_theorem}. Qed.

  Theorem extracted_deopt_preservation :
    forall s,
      extracted_guard s = false ->
      contextual_refinement
        (generic_load_const (deopt s)) (generic_load_const s).
  Proof. intros s _. apply deopt_preservation. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {{| CPythonSpecialization.State := State;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition := {precondition};
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := generic_load_const;
       CPythonSpecialization.deopt := deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_guarded_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Theorem extracted_conditional_contextual_refinement :
    forall s,
      contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics s)
        (generic_load_const s).
  Proof.
    apply CPythonSpecialization.conditional_contextual_refinement.
    exact extracted_proof_obligations.
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall s, extracted_dispatch s = generic_load_const s.
  Proof.
    intros s.
    unfold extracted_dispatch, extracted_specialized.
    apply {dispatch_theorem}.
  Qed.
End {module}.

Print Assumptions {module}.extracted_guarded_refinement.
Print Assumptions {module}.extracted_conditional_contextual_refinement.
Print Assumptions {module}.extracted_dispatch_matches_generic.
'''


# These functions render concrete, source-bound semantic evidence.  They are
# extraction adapters, not proof schemas: the proof schema is selected before
# this table is consulted and is passed separately as ``proof_goal`` below.
EXTRACTION_ADAPTER_RENDERERS: dict[str, RocqBackend] = {
    "pure-binary-int": _generate_int_binary,
    "pure-binary-float": _generate_float_binary,
    "pure-binary-exact-int-consuming": _generate_int_binary,
    "pure-binary-float-consuming": _generate_float_binary,
    "unpack-exact-tuple": _generate_unpack_tuple,
    "unpack-exact-list": _generate_unpack_list,
    "unpack-exact-two-tuple": _generate_unpack_two_tuple,
    "truthiness-exact-value": _generate_exact_truthiness_template,
    "truthiness-type-version-always-true": _generate_to_bool_always_true_template,
    "load-super-attr-compiler-context": _generate_load_super_attr_template,
    "comparison-exact-value": _generate_exact_comparison_template,
    "comparison-exact-value-consuming": (
        _generate_consuming_exact_comparison_template
    ),
    "subscript-direct": _generate_direct_subscript_template,
    "subscript-hybrid-getitem": _generate_hybrid_getitem_template,
    "load-global-ordered-cache": _generate_load_global_template,
    "load-attr-versioned-cache": _generate_load_attr_template,
    "load-attr-callable-frame": _generate_load_attr_callable_template,
    "load-attr-method-descriptor-cache": _generate_load_attr_method_template,
    "load-attr-class-descriptor-cache": _generate_load_attr_class_template,
    "store-attr-versioned-mutation": _generate_store_attr_template,
    "call-python-function-frame": _generate_python_call_template,
    "call-keyword-python-frame": _generate_call_kw_template,
    "call-missing-recursion-witness": _generate_missing_recursion_witness_template,
    "call-keyword-non-python-vectorcall": _generate_call_kw_non_py_template,
    "call-extended-python-frame": _generate_call_ex_py_template,
    "call-extended-non-python-direct": _generate_call_ex_non_py_template,
    "call-non-python-general-vectorcall": _generate_call_non_py_general_template,
    "call-exact-cfunction-fastcall": _generate_call_builtin_fast_template,
    "call-exact-method-descriptor": _generate_call_method_descriptor_template,
    "call-exact-builtin-class-one-arg": _generate_call_one_arg_template,
    "call-fixed-purpose-native-one-arg": _generate_call_fixed_purpose_template,
    "call-fixed-purpose-observable": _generate_call_purpose_template,
    "call-alloc-init-frame-entry": _generate_call_alloc_init_template,
    "control-backward-transfer": _generate_control_backward_template,
    "control-resume-check": _generate_control_resume_template,
    "send-ordered-dispatch": _generate_send_template,
    "iterator-get-iter-ordered-marker": _generate_get_iter_template,
    "iterator-for-iter-tagged-dispatch": _generate_for_iter_template,
    "store-subscr-direct-mutation": _generate_store_subscr_template,
    "contains-op-exact-container": _generate_contains_op_template,
    "unicode-add-exact": _generate_unicode_add_template,
    "binary-extend-descriptor-dispatch": _generate_binary_extend_template,
    "load-const-producer-selected-stackref": _generate_load_const_template,
}


NSIR_AWARE_EXTRACTION_ADAPTERS = frozenset({
    "contains-op-exact-container",
    "control-backward-transfer",
    "control-resume-check",
    "iterator-for-iter-tagged-dispatch",
    "load-super-attr-compiler-context",
})


_BRIDGE_REQUIRED_LIST_NAMES = {
    "guard-sufficiency": "proof_binding_required_guard_obligations",
    "fast-generic-agreement": "proof_binding_required_fast_obligations",
    "effect-free-deopt": "proof_binding_required_deopt_obligations",
}
_BRIDGE_REQUIRED_LIST_TYPES = {
    "guard-sufficiency": "CPythonEffectBridges.GuardStage",
    "fast-generic-agreement": "CPythonEffectBridges.FastStage",
    "effect-free-deopt": "CPythonEffectBridges.DeoptStage",
}
_BRIDGE_LIST_PLACEHOLDERS = {
    "guard-sufficiency": "__CAPABILITY_BRIDGE_GUARD_OBLIGATIONS__",
    "fast-generic-agreement": "__CAPABILITY_BRIDGE_FAST_OBLIGATIONS__",
    "effect-free-deopt": "__CAPABILITY_BRIDGE_DEOPT_OBLIGATIONS__",
}


def _canonical_capability_bridge_plan(
    proof_goal: "GoalDirectedProof",
) -> object:
    from .templates.proof_bridges import (
        CapabilityBridgeError,
        synthesize_capability_bridge_plan,
        validate_capability_bridge_plan,
    )

    try:
        plan = synthesize_capability_bridge_plan(proof_goal)
    except CapabilityBridgeError as error:
        raise CodegenError(f"cannot synthesize capability bridge: {error}") from error
    errors = validate_capability_bridge_plan(proof_goal, plan)
    if errors:
        raise CodegenError(
            "invalid capability bridge plan: " + "; ".join(errors)
        )
    return plan


def _capability_bridge_required_lists(
    proof_goal: "GoalDirectedProof",
) -> tuple[object, dict[str, tuple[str, ...]], dict[str, str]]:
    from .templates.proof_bridges import (
        bridge_component_kinds,
        rocq_obligation_list,
    )

    plan = _canonical_capability_bridge_plan(proof_goal)
    kinds = {
        target: bridge_component_kinds(plan, target)  # type: ignore[arg-type]
        for target in _BRIDGE_REQUIRED_LIST_NAMES
    }
    rendered = {
        target: rocq_obligation_list(items)
        for target, items in kinds.items()
    }
    return plan, kinds, rendered


def _capability_bridge_prelude(
    proof_goal: "GoalDirectedProof",
) -> str:
    """Emit the EffectIR-selected lower-obligation lists as Rocq values."""

    _plan, _kinds, rendered = _capability_bridge_required_lists(proof_goal)
    lines = ["(** Kernel-visible lower obligations selected from EffectIR. *)"]
    for target in _BRIDGE_REQUIRED_LIST_NAMES:
        lines.extend(
            (
                f"Definition {_BRIDGE_REQUIRED_LIST_NAMES[target]} :",
                "    list (CPythonEffectBridges.LowerObligationKind",
                f"      {_BRIDGE_REQUIRED_LIST_TYPES[target]}) :=",
                f"  {rendered[target]}.",
            )
        )
    return "\n".join(lines) + "\n"


def _bind_kernel_visible_capability_bridge(
    source: str,
    proof_goal: "GoalDirectedProof",
) -> str:
    """Index the generated bridge by the exact selected lower obligations."""

    from .templates.schema import ProofClaimKind

    if proof_goal.claim_kind is not ProofClaimKind.REFINEMENT:
        return source
    if any(name in source for name in _BRIDGE_REQUIRED_LIST_NAMES.values()):
        raise CodegenError("generated source already defines bridge obligation lists")

    module_marker = "\nModule "
    insertion = source.find(module_marker)
    if insertion < 0:
        raise CodegenError("positive generated source lacks a Rocq module")
    source = (
        source[: insertion + 1]
        + _capability_bridge_prelude(proof_goal)
        + source[insertion + 1 :]
    )

    legacy_apply = "apply CPythonEffectBridges.assemble_stage_obligations."
    selected_apply = (
        "apply (CPythonEffectBridges.assemble_selected_stage_obligations\n"
        "      proof_binding_required_guard_obligations\n"
        "      proof_binding_required_fast_obligations\n"
        "      proof_binding_required_deopt_obligations)."
    )
    legacy_count = source.count(legacy_apply)
    source = source.replace(legacy_apply, selected_apply)

    placeholder_count = 0
    for target, placeholder in _BRIDGE_LIST_PLACEHOLDERS.items():
        count = source.count(placeholder)
        placeholder_count += count
        source = source.replace(placeholder, _BRIDGE_REQUIRED_LIST_NAMES[target])

    # A direct assembly has one legacy call.  A renderer that reuses an
    # existing kernel-checked ProofObligations value has all three placeholders.
    if not (
        (legacy_count == 1 and placeholder_count == 0)
        or (legacy_count == 0 and placeholder_count == 3)
    ):
        raise CodegenError(
            "positive renderer lacks a unique typed capability-bridge route"
        )
    if "CPythonEffectBridges.assemble_stage_obligations" in source:
        raise CodegenError("legacy untyped capability bridge remains in source")
    if "__CAPABILITY_BRIDGE_" in source:
        raise CodegenError("unresolved typed capability-bridge placeholder")
    return source


def _capability_bridge_metadata(proof_goal: "GoalDirectedProof") -> str:
    """Render the name-erased intermediate bridge identity into the certificate.

    The exact lower-obligation roles are also emitted as indexed Rocq lists by
    ``_bind_kernel_visible_capability_bridge``.  These hashes bind those
    kernel-visible lists back to the canonical EffectIR-derived bridge DAG.
    """

    from .templates.schema import ProofClaimKind

    if proof_goal.claim_kind is not ProofClaimKind.REFINEMENT:
        return ""
    plan = _canonical_capability_bridge_plan(proof_goal)
    lines = [
        "(** Capability-parameterized intermediate proof bridges. *)",
        f"(** capability-bridge-plan-sha256: {plan.semantic_sha256} *)",
        "Definition proof_binding_capability_bridge_plan_sha256 : string :=",
        f'  "{plan.semantic_sha256}".',
        "Definition proof_binding_capability_bridge_sha256s : list string :=",
        "  ["
        + "; ".join(f'"{bridge.semantic_sha256}"' for bridge in plan.bridges)
        + "].",
    ]
    for bridge in plan.bridges:
        components = ",".join(bridge.component_kinds) or "direct"
        lines.append(
            "(** capability-bridge: "
            f"{bridge.target_obligation} <- {components}; "
            f"schema={bridge.bridge_schema_id}; "
            f"sha256={bridge.semantic_sha256} *)"
        )
    lines.extend(
        (
            "Definition extracted_capability_bridge_composition :=",
            f"  @{plan.composition_theorem}.",
        )
    )
    return "\n".join(lines) + "\n"


def generate_template_rocq(
    rule: SpecializationRule,
    extraction_adapter: str,
    installation_report: InstallationReport | None = None,
    installation_provenance: tuple[str, ...] | None = None,
    fact_provenance_sha256: str | None = None,
    normalized_rule: "NormalizedRule | None" = None,
    *,
    proof_goal: "GoalDirectedProof",
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    """Render evidence for an already synthesized goal-directed proof.

    ``extraction_adapter`` may select family-specific parsing/pretty-printing
    code, but it cannot choose the proof theorem.  ``proof_goal`` was derived
    from normalized effects without this registry and fixes that theorem.
    """

    from .templates.proof_synthesis import (
        CONDITIONAL_DISPATCH_SCHEMA,
        CONDITIONAL_DISPATCH_THEOREM,
        OBSERVATION_REFUTATION_SCHEMA,
        OBSERVATION_REFUTATION_THEOREM,
        validate_goal,
    )
    from .templates.schema import GoalSynthesisStatus, ProofClaimKind

    goal_errors = validate_goal(proof_goal)
    if proof_goal.status is not GoalSynthesisStatus.READY or goal_errors:
        raise CodegenError(
            "cannot render a rejected/open proof goal: "
            + "; ".join((*proof_goal.diagnostics, *goal_errors))
        )
    expected = {
        ProofClaimKind.REFINEMENT: (
            CONDITIONAL_DISPATCH_SCHEMA,
            CONDITIONAL_DISPATCH_THEOREM,
        ),
        ProofClaimKind.REFINEMENT_REFUTATION: (
            OBSERVATION_REFUTATION_SCHEMA,
            OBSERVATION_REFUTATION_THEOREM,
        ),
    }.get(proof_goal.claim_kind)
    if expected != (proof_goal.proof_schema_id, proof_goal.composition_theorem):
        raise CodegenError("proof goal selects an unknown composition theorem")

    try:
        backend = EXTRACTION_ADAPTER_RENDERERS[extraction_adapter]
    except KeyError as error:
        raise CodegenError(
            f"unsupported extraction adapter: {extraction_adapter}"
        ) from error
    predicate_semantics = list(rule_predicate_semantic_bindings(rule))
    if installation_report is not None:
        predicate_semantics.extend(
            predicate_semantic_bindings_for_target(
                installation_report, rule.name
            )
        )
    if generic_path_ir is not None:
        if extraction_adapter not in {
            "pure-binary-float",
            "pure-binary-float-consuming",
            "load-global-ordered-cache",
            "load-attr-versioned-cache",
            "load-attr-callable-frame",
            "load-attr-method-descriptor-cache",
            "load-attr-class-descriptor-cache",
            "store-subscr-direct-mutation",
            "contains-op-exact-container",
            "call-python-function-frame",
            "call-non-python-general-vectorcall",
            "call-exact-cfunction-fastcall",
            "call-exact-method-descriptor",
            "call-exact-builtin-class-one-arg",
            "call-fixed-purpose-native-one-arg",
            "call-fixed-purpose-observable",
            "call-alloc-init-frame-entry",
            "binary-extend-descriptor-dispatch",
            "call-keyword-python-frame",
            "call-keyword-non-python-vectorcall",
            "call-extended-python-frame",
            "call-extended-non-python-direct",
            "control-backward-transfer",
            "control-resume-check",
            "comparison-exact-value",
            "comparison-exact-value-consuming",
            "iterator-for-iter-tagged-dispatch",
            "iterator-get-iter-ordered-marker",
            "load-super-attr-compiler-context",
            "send-ordered-dispatch",
            "store-attr-versioned-mutation",
            "subscript-direct",
            "subscript-hybrid-getitem",
            "truthiness-exact-value",
            "truthiness-type-version-always-true",
            "unpack-exact-list",
            "unpack-exact-tuple",
            "unpack-exact-two-tuple",
            "unicode-add-exact",
        }:
            raise CodegenError(
                "selected extraction adapter cannot consume a "
                "guard-directed generic path"
            )
        if extraction_adapter in NSIR_AWARE_EXTRACTION_ADAPTERS:
            if normalized_rule is None:
                raise CodegenError(
                    "NSIR-aware generic-path adapter lacks normalized rule"
                )
            rendered = backend(
                rule,
                normalized_rule,
                generic_path_ir=generic_path_ir,
            )
        else:
            rendered = backend(rule, generic_path_ir=generic_path_ir)
    elif extraction_adapter in NSIR_AWARE_EXTRACTION_ADAPTERS:
        if normalized_rule is None:
            raise CodegenError(
                "NSIR-aware extraction adapter lacks matched normalized rule"
            )
        rendered = backend(rule, normalized_rule)
    else:
        rendered = backend(rule)
    rendered = _bind_kernel_visible_capability_bridge(rendered, proof_goal)
    generated = _proof_binding_metadata(
        rule,
        rendered,
        fact_provenance_sha256=fact_provenance_sha256,
        predicate_semantics=tuple(dict.fromkeys(predicate_semantics)),
    )
    if proof_goal.claim_kind is ProofClaimKind.REFINEMENT:
        composition_import = (
            "From CRIS.cpython_common Require Import Specialization.\n"
        )
    else:
        composition_import = (
            "From CRIS.cpython_common Require Import Refutation.\n"
        )
    generated = (
        composition_import
        + generated
        + "\n"
        + _capability_bridge_metadata(proof_goal)
        + "\n(** Goal-directed proof binding.  The hash is computed after "
        "erasing opcode, family, uop, helper, and provenance names. *)\n"
        + f"(** proof-schema: {proof_goal.proof_schema_id} *)\n"
        + f"(** proof-goal-sha256: {proof_goal.semantic_sha256} *)\n"
        + "Definition extracted_goal_directed_composition :=\n"
        + f"  {proof_goal.composition_theorem}.\n"
    )
    if installation_provenance is not None:
        if not installation_provenance:
            raise CodegenError("empty structural installation provenance")
        return _installation_locations_comment(installation_provenance) + generated
    if installation_report is None:
        return generated
    sites = _validate_installation(rule, installation_report)
    return _installation_comment(sites) + generated


def generate_automatic_adapter_rocq(
    rule: SpecializationRule,
    adapter: "AutomaticAdapterSpec",
    helper_contract: HelperSemanticContract,
    installation_report: InstallationReport | None = None,
    installation_provenance: tuple[str, ...] | None = None,
    fact_provenance_sha256: str | None = None,
    *,
    proof_goal: "GoalDirectedProof",
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    """Render a leaf-free adapter synthesized from typed Effect IR."""

    from .templates.adapter_synthesis import PURE_BINARY_ADAPTER_SCHEMA_ID
    from .templates.proof_synthesis import (
        CONDITIONAL_DISPATCH_SCHEMA,
        CONDITIONAL_DISPATCH_THEOREM,
        validate_goal,
    )
    from .templates.schema import GoalSynthesisStatus, ProofClaimKind

    errors = validate_goal(proof_goal)
    if proof_goal.status is not GoalSynthesisStatus.READY or errors:
        raise CodegenError(
            "cannot render a rejected/open proof goal: "
            + "; ".join((*proof_goal.diagnostics, *errors))
        )
    if (
        proof_goal.claim_kind is not ProofClaimKind.REFINEMENT
        or proof_goal.proof_schema_id != CONDITIONAL_DISPATCH_SCHEMA
        or proof_goal.composition_theorem != CONDITIONAL_DISPATCH_THEOREM
    ):
        raise CodegenError("automatic pure-binary adapter requires refinement goal")
    if adapter.adapter_schema_id != PURE_BINARY_ADAPTER_SCHEMA_ID:
        raise CodegenError("unsupported automatic adapter schema")
    try:
        validate_helper_semantic_contract(helper_contract)
    except HelperSemanticContractError as error:
        raise CodegenError(
            f"invalid automatic helper contract: {error}"
        ) from error
    if (
        adapter.helper_semantic_id != helper_contract.semantic_id
        or adapter.helper_semantic_sha256 != helper_contract.semantic_sha256
        or adapter.helper_binding_sha256 != helper_contract.binding_sha256
        or adapter.soundness_template_id
        != helper_contract.rocq.soundness_template_id
        or adapter.effect_ir.semantic_contract_id
        != helper_contract.semantic_id
        or adapter.effect_ir.semantic_contract_sha256
        != helper_contract.semantic_sha256
        or adapter.effect_ir.semantic_sha256 == ""
        or not adapter.semantic_binding_ir.semantic_sha256
        or adapter.semantic_binding_ir.proof_effect_ir_sha256
        != adapter.effect_ir.proof_effect_ir_sha256
    ):
        raise CodegenError("automatic adapter/helper contract identity drift")

    predicate_semantics = list(rule_predicate_semantic_bindings(rule))
    if installation_report is not None:
        predicate_semantics.extend(
            predicate_semantic_bindings_for_target(
                installation_report, rule.name
            )
        )
    rendered = _generate_int_binary(
        rule,
        helper_contract,
        generic_path_ir=generic_path_ir,
    )
    rendered = _bind_kernel_visible_capability_bridge(rendered, proof_goal)
    generated = _proof_binding_metadata(
        rule,
        rendered,
        fact_provenance_sha256=fact_provenance_sha256,
        predicate_semantics=tuple(dict.fromkeys(predicate_semantics)),
    )
    generated = (
        "From CRIS.cpython_common Require Import Specialization.\n"
        + generated
        + "\n"
        + _capability_bridge_metadata(proof_goal)
        + "\n(** Goal-directed proof binding.  The hash is computed after "
        "erasing opcode, family, uop, helper, and provenance names. *)\n"
        + "(** Automatically synthesized extraction adapter. *)\n"
        + f"(** automatic-adapter-schema: {adapter.adapter_schema_id} *)\n"
        + f"(** automatic-adapter-sha256: {adapter.semantic_sha256} *)\n"
        + (
            "(** adapter-effect-ir-sha256: "
            f"{adapter.effect_ir.semantic_sha256} *)\n"
        )
        + (
            "(** semantic-binding-ir-sha256: "
            f"{adapter.semantic_binding_ir.semantic_sha256} *)\n"
        )
        + f"(** helper-semantic-id: {adapter.helper_semantic_id} *)\n"
        + (
            "(** helper-semantic-sha256: "
            f"{adapter.helper_semantic_sha256} *)\n"
        )
        + f"(** proof-schema: {proof_goal.proof_schema_id} *)\n"
        + f"(** proof-goal-sha256: {proof_goal.semantic_sha256} *)\n"
        + "Definition extracted_goal_directed_composition :=\n"
        + f"  {proof_goal.composition_theorem}.\n"
    )
    if installation_provenance is not None:
        if not installation_provenance:
            raise CodegenError("empty structural installation provenance")
        return _installation_locations_comment(installation_provenance) + generated
    if installation_report is None:
        return generated
    sites = _validate_installation(rule, installation_report)
    return _installation_comment(sites) + generated


def generate_direct_automatic_adapter_rocq(
    rule: SpecializationRule,
    adapter: "DirectAutomaticAdapterSpec",
    contract: "DirectAdapterContract",
    installation_report: InstallationReport | None = None,
    installation_provenance: tuple[str, ...] | None = None,
    fact_provenance_sha256: str | None = None,
    *,
    proof_goal: "GoalDirectedProof",
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    """Render a direct adapter selected by exact semantic-atom coverage."""

    from .templates.direct_adapter_semantics import (
        DirectAdapterContractError,
        validate_direct_adapter_contract,
    )
    from .templates.direct_adapter_synthesis import (
        DIRECT_ADAPTER_SCHEMA_ID,
        DIRECT_AUTOMATIC_ADAPTER_SCHEMA_VERSION,
    )

    try:
        validate_direct_adapter_contract(contract)
    except DirectAdapterContractError as error:
        raise CodegenError(f"invalid direct adapter contract: {error}") from error
    if (
        adapter.schema_version != DIRECT_AUTOMATIC_ADAPTER_SCHEMA_VERSION
        or adapter.adapter_schema_id != DIRECT_ADAPTER_SCHEMA_ID
    ):
        raise CodegenError("unsupported direct automatic adapter schema")
    if (
        adapter.semantic_contract_id != contract.semantic_id
        or adapter.semantic_contract_sha256 != contract.semantic_sha256
        or adapter.binding_sha256 != contract.binding_sha256
        or adapter.soundness_adapter_id != contract.soundness_adapter_id
        or adapter.rocq_backend != contract.rocq_backend
        or adapter.effect_ir.semantic_contract_id != contract.semantic_id
        or adapter.effect_ir.semantic_contract_sha256 != contract.semantic_sha256
        or not adapter.effect_ir.semantic_sha256
        or not adapter.semantic_binding_ir.semantic_sha256
        or adapter.semantic_binding_ir.proof_effect_ir_sha256
        != adapter.effect_ir.proof_effect_ir_sha256
    ):
        raise CodegenError("direct adapter/contract identity drift")

    generated = generate_template_rocq(
        rule,
        contract.rocq_backend,
        installation_report,
        installation_provenance=installation_provenance,
        fact_provenance_sha256=fact_provenance_sha256,
        proof_goal=proof_goal,
        generic_path_ir=generic_path_ir,
    )
    marker = "(** proof-schema:"
    metadata = (
        "(** Automatically synthesized atomic extraction adapter. *)\n"
        f"(** automatic-adapter-schema: {adapter.adapter_schema_id} *)\n"
        f"(** automatic-adapter-sha256: {adapter.semantic_sha256} *)\n"
        f"(** adapter-effect-ir-sha256: {adapter.effect_ir.semantic_sha256} *)\n"
        f"(** semantic-binding-ir-sha256: {adapter.semantic_binding_ir.semantic_sha256} *)\n"
        f"(** semantic-contract-id: {adapter.semantic_contract_id} *)\n"
        f"(** semantic-contract-sha256: {adapter.semantic_contract_sha256} *)\n"
    )
    if generated.count(marker) != 1:
        raise CodegenError("goal-directed proof marker is missing/ambiguous")
    return generated.replace(marker, metadata + marker, 1)


def generate_structural_automatic_adapter_rocq(
    rule: SpecializationRule,
    adapter: "StructuralAutomaticAdapterSpec",
    blueprint: "StructuralProofBlueprint",
    installation_report: InstallationReport | None = None,
    installation_provenance: tuple[str, ...] | None = None,
    fact_provenance_sha256: str | None = None,
    normalized_rule: "NormalizedRule | None" = None,
    *,
    proof_goal: "GoalDirectedProof",
    generic_path_ir: "GenericPathIR | None" = None,
) -> str:
    """Render a source-assembled stateful proof blueprint."""

    from .templates.structural_adapter_semantics import (
        DEFAULT_STRUCTURAL_RENDERER_CAPABILITIES,
        StructuralAdapterContractError,
        validate_structural_proof_blueprint,
    )
    from .templates.structural_adapter_synthesis import (
        STRUCTURAL_AUTOMATIC_ADAPTER_SCHEMA_VERSION,
        STRUCTURAL_ADAPTER_SCHEMA_ID,
    )
    from .templates.typed_layout_grammar import parse_typed_layout

    try:
        capabilities = tuple(
            capability
            for capability in DEFAULT_STRUCTURAL_RENDERER_CAPABILITIES
            if capability.capability_id == blueprint.renderer_capability_id
        )
        if len(capabilities) != 1:
            raise StructuralAdapterContractError(
                "structural blueprint renderer capability is unavailable"
            )
        validate_structural_proof_blueprint(blueprint, capabilities[0])
        if normalized_rule is None:
            raise StructuralAdapterContractError(
                "structural renderer lacks normalized layout evidence"
            )
        layout = parse_typed_layout(normalized_rule)
        if (
            layout.status != "ready"
            or layout.layout is None
            or layout.layout.semantic_sha256
            != blueprint.layout_semantic_sha256
        ):
            raise StructuralAdapterContractError(
                "structural blueprint typed layout binding drift"
            )
    except StructuralAdapterContractError as error:
        raise CodegenError(
            f"invalid structural proof blueprint: {error}"
        ) from error
    if (
        adapter.schema_version
        != STRUCTURAL_AUTOMATIC_ADAPTER_SCHEMA_VERSION
        or adapter.adapter_schema_id != STRUCTURAL_ADAPTER_SCHEMA_ID
    ):
        raise CodegenError("unsupported structural automatic adapter schema")
    if (
        adapter.semantic_contract_id != blueprint.semantic_id
        or adapter.semantic_contract_sha256 != blueprint.semantic_sha256
        or adapter.binding_sha256 != blueprint.binding_sha256
        or adapter.soundness_template_id != blueprint.soundness_template_id
        or adapter.rocq_backend != blueprint.rocq_backend
        or adapter.effect_ir.semantic_contract_id != blueprint.semantic_id
        or adapter.effect_ir.semantic_contract_sha256
        != blueprint.semantic_sha256
        or not adapter.effect_ir.semantic_sha256
        or not adapter.semantic_binding_ir.semantic_sha256
        or adapter.semantic_binding_ir.proof_effect_ir_sha256
        != adapter.effect_ir.proof_effect_ir_sha256
    ):
        raise CodegenError("structural adapter/contract identity drift")

    generated = generate_template_rocq(
        rule,
        blueprint.rocq_backend,
        installation_report,
        installation_provenance=installation_provenance,
        fact_provenance_sha256=fact_provenance_sha256,
        normalized_rule=normalized_rule,
        proof_goal=proof_goal,
        generic_path_ir=generic_path_ir,
    )
    marker = "(** proof-schema:"
    metadata = (
        "(** Automatically synthesized stateful extraction adapter. *)\n"
        f"(** automatic-adapter-schema: {adapter.adapter_schema_id} *)\n"
        f"(** automatic-adapter-sha256: {adapter.semantic_sha256} *)\n"
        f"(** adapter-effect-ir-sha256: {adapter.effect_ir.semantic_sha256} *)\n"
        f"(** semantic-binding-ir-sha256: {adapter.semantic_binding_ir.semantic_sha256} *)\n"
        f"(** typed-layout-ir-sha256: {blueprint.layout_semantic_sha256} *)\n"
        f"(** semantic-contract-id: {adapter.semantic_contract_id} *)\n"
        "(** semantic-contract-sha256: "
        f"{adapter.semantic_contract_sha256} *)\n"
    )
    if generated.count(marker) != 1:
        raise CodegenError("goal-directed proof marker is missing/ambiguous")
    return generated.replace(marker, metadata + marker, 1)
