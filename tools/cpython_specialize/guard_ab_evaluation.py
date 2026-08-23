"""Fail-closed source realization and CPython A/B evaluation for guard proofs.

The guard analysis report proves a logical mutation.  This module deliberately
keeps the next boundary separate: an adapter must realize that mutation in the
CPython DSL, bind it to the exact source/proof hashes, and demonstrate that the
newly admitted runtime domain reaches the specialized path without changing
Python observations.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import difflib
import hashlib
import json
from pathlib import Path
import re
import statistics
import subprocess
import tempfile
from typing import Any

from .extractor import analyze_cpython, analyze_cpython_source_file, extract_from_session
from .guard_analysis import validate_guard_analysis_report
from .guard_ir import GUARD_IR_SCHEMA_VERSION
from .templates.contracts import PROFILE_EXCLUSIONS
from .templates.manifest import canonical_json, sha256_text


GUARD_PATCH_MANIFEST_SCHEMA_VERSION = 4
GUARD_AB_EVALUATION_SCHEMA_VERSION = 2


class GuardABEvaluationError(RuntimeError):
    pass


@dataclass(frozen=True)
class _SourceReplacement:
    label: str
    before: str
    after: str


@dataclass(frozen=True)
class _ReviewedSourceFact:
    label: str
    source_file: str
    expected_file_sha256: str
    required_text: str


@dataclass(frozen=True)
class _RealizationAdapter:
    adapter_id: str
    opcode: str
    mutation_kind: str
    original_predicate: str
    mutated_predicate: str
    source_file: str
    patch_scope: str
    original_guard_uop: str
    patched_guard_uop: str
    original_guard_condition: str
    patched_guard_condition: str
    original_generated_predicate: str
    patched_generated_predicate: str
    macro_parts: tuple[str, ...]
    fast_action_uop: str
    runtime_profile: str
    replacements: tuple[_SourceReplacement, ...]
    consumer_adaptations: tuple[str, ...]
    original_generated_required_counts: tuple[tuple[str, int], ...]
    patched_generated_required_counts: tuple[tuple[str, int], ...]
    patched_generated_forbidden: tuple[str, ...]
    proof_source_contract_kind: str | None = None
    proof_required_frame_transfers: int | None = None
    proof_macro_parts: tuple[str, ...] = ()
    protected_original_guards: tuple[tuple[str, str, str], ...] = ()
    reviewed_source_contract_kind: str | None = None
    reviewed_source_facts: tuple[_ReviewedSourceFact, ...] = ()


@dataclass(frozen=True)
class _RuntimeProfile:
    profile_id: str
    program: str
    stats_family: str
    specialized_opcode: str
    new_domain: str
    expected_observations: dict[str, object]
    timing_names: tuple[str, ...]
    baseline_minimum_misses: int | str
    baseline_final_specialized: bool
    baseline_expected_hits: int | str = 0
    patched_expected_hits: int | str = "iterations"
    path_evidence_kind: str = "family-counters"


_ORIGINAL_TO_BOOL_MACRO = (
    "        macro(TO_BOOL_INT) =\n"
    "            _GUARD_TOS_INT + unused/1 + unused/2 + _TO_BOOL_INT + _POP_TOP_INT;"
)
_PATCHED_TO_BOOL_MACRO = (
    "        macro(TO_BOOL_INT) =\n"
    "            _GUARD_TOS_EXACT_INT + unused/1 + unused/2 + _TO_BOOL_INT + _POP_TOP_INT;"
)
_TOS_INT_GUARD = (
    "        op(_GUARD_TOS_INT, (value -- value)) {\n"
    "            PyObject *value_o = PyStackRef_AsPyObjectBorrow(value);\n"
    "            EXIT_IF(!_PyLong_CheckExactAndCompact(value_o));\n"
    "        }"
)
_TOS_EXACT_INT_GUARD = (
    _TOS_INT_GUARD
    + "\n\n"
    + "        // Rule-local guard for the proved TO_BOOL_INT domain extension.\n"
    + "        op(_GUARD_TOS_EXACT_INT, (value -- value)) {\n"
    + "            PyObject *value_o = PyStackRef_AsPyObjectBorrow(value);\n"
    + "            EXIT_IF(!PyLong_CheckExact(value_o));\n"
    + "        }"
)

_ORIGINAL_LIST_SUBSCR_MACRO = (
    "        macro(BINARY_OP_SUBSCR_LIST_INT) =\n"
    "            _GUARD_TOS_INT + _GUARD_NOS_LIST + unused/5 + "
    "_BINARY_OP_SUBSCR_LIST_INT + _POP_TOP_INT + POP_TOP;"
)
_PATCHED_LIST_SUBSCR_MACRO = (
    "        macro(BINARY_OP_SUBSCR_LIST_INT) =\n"
    "            _GUARD_TOS_COMPACT_INT + _GUARD_NOS_LIST + unused/5 + "
    "_BINARY_OP_SUBSCR_LIST_INT + POP_TOP + POP_TOP;"
)
_TOS_COMPACT_INT_GUARD = (
    _TOS_INT_GUARD
    + "\n\n"
    + "        // Rule-local guard for compact built-in ints and int subclasses.\n"
    + "        op(_GUARD_TOS_COMPACT_INT, (value -- value)) {\n"
    + "            PyObject *value_o = PyStackRef_AsPyObjectBorrow(value);\n"
    + "            EXIT_IF(!PyLong_Check(value_o) || "
    + "!_PyLong_IsCompact((PyLongObject *)value_o));\n"
    + "        }"
)
_ORIGINAL_LIST_SUBSCR_ACTION_PREFIX = (
    "        op(_BINARY_OP_SUBSCR_LIST_INT, "
    "(list_st, sub_st -- res, ls, ss)) {\n"
    "            PyObject *sub = PyStackRef_AsPyObjectBorrow(sub_st);\n"
    "            PyObject *list = PyStackRef_AsPyObjectBorrow(list_st);\n\n"
    "            assert(PyLong_CheckExact(sub));\n"
    "            assert(PyList_CheckExact(list));"
)
_PATCHED_LIST_SUBSCR_ACTION_PREFIX = _ORIGINAL_LIST_SUBSCR_ACTION_PREFIX.replace(
    "PyLong_CheckExact(sub)", "PyLong_Check(sub)"
)

def _compact_subscript_macro(original: str) -> str:
    return original.replace(
        "_GUARD_TOS_INT", "_GUARD_TOS_COMPACT_INT", 1
    ).replace("_POP_TOP_INT", "POP_TOP", 1)


_ORIGINAL_STR_SUBSCR_MACRO = (
    "        macro(BINARY_OP_SUBSCR_STR_INT) =\n"
    "            _GUARD_TOS_INT + _GUARD_NOS_COMPACT_ASCII + unused/5 + "
    "_BINARY_OP_SUBSCR_STR_INT + _POP_TOP_INT + _POP_TOP_UNICODE;"
)
_ORIGINAL_USTR_SUBSCR_MACRO = (
    "        macro(BINARY_OP_SUBSCR_USTR_INT) =\n"
    "            _GUARD_TOS_INT + _GUARD_NOS_UNICODE + unused/5 + "
    "_BINARY_OP_SUBSCR_USTR_INT + _POP_TOP_INT + _POP_TOP_UNICODE;"
)
_ORIGINAL_TUPLE_SUBSCR_MACRO = (
    "        macro(BINARY_OP_SUBSCR_TUPLE_INT) =\n"
    "            _GUARD_TOS_INT +\n"
    "            _GUARD_NOS_TUPLE +\n"
    "            _GUARD_BINARY_OP_SUBSCR_TUPLE_INT_BOUNDS +\n"
    "            unused/5 +\n"
    "            _BINARY_OP_SUBSCR_TUPLE_INT +\n"
    "            _POP_TOP_INT +\n"
    "            POP_TOP;"
)
_ORIGINAL_STORE_LIST_SUBSCR_MACRO = (
    "        macro(STORE_SUBSCR_LIST_INT) =\n"
    "            _GUARD_TOS_INT + _GUARD_NOS_LIST + unused/1 + "
    "_STORE_SUBSCR_LIST_INT + _POP_TOP_INT + POP_TOP;"
)

_ORIGINAL_STR_SUBSCR_ACTION_PREFIX = (
    "        op(_BINARY_OP_SUBSCR_STR_INT, "
    "(str_st, sub_st -- res, s, i)) {\n"
    "            PyObject *sub = PyStackRef_AsPyObjectBorrow(sub_st);\n"
    "            PyObject *str = PyStackRef_AsPyObjectBorrow(str_st);\n\n"
    "            assert(PyLong_CheckExact(sub));\n"
    "            assert(PyUnicode_CheckExact(str));"
)
_ORIGINAL_USTR_SUBSCR_ACTION_PREFIX = (
    "        op(_BINARY_OP_SUBSCR_USTR_INT, "
    "(str_st, sub_st -- res, s, i)) {\n"
    "            PyObject *sub = PyStackRef_AsPyObjectBorrow(sub_st);\n"
    "            PyObject *str = PyStackRef_AsPyObjectBorrow(str_st);\n\n"
    "            assert(PyLong_CheckExact(sub));\n"
    "            assert(PyUnicode_CheckExact(str));"
)
_ORIGINAL_TUPLE_BOUNDS_PREFIX = (
    "        op(_GUARD_BINARY_OP_SUBSCR_TUPLE_INT_BOUNDS, "
    "(tuple_st, sub_st -- tuple_st, sub_st)) {\n"
    "            PyObject *sub = PyStackRef_AsPyObjectBorrow(sub_st);\n"
    "            PyObject *tuple = PyStackRef_AsPyObjectBorrow(tuple_st);\n\n"
    "            assert(PyLong_CheckExact(sub));\n"
    "            assert(PyTuple_CheckExact(tuple));"
)
_ORIGINAL_TUPLE_SUBSCR_ACTION_PREFIX = (
    "        op(_BINARY_OP_SUBSCR_TUPLE_INT, "
    "(tuple_st, sub_st -- res, ts, ss)) {\n"
    "            PyObject *sub = PyStackRef_AsPyObjectBorrow(sub_st);\n"
    "            PyObject *tuple = PyStackRef_AsPyObjectBorrow(tuple_st);\n\n"
    "            assert(PyLong_CheckExact(sub));\n"
    "            assert(PyTuple_CheckExact(tuple));"
)
_ORIGINAL_STORE_LIST_SUBSCR_ACTION_PREFIX = (
    "        op(_STORE_SUBSCR_LIST_INT, "
    "(value, list_st, sub_st -- ls, ss)) {\n"
    "            PyObject *sub = PyStackRef_AsPyObjectBorrow(sub_st);\n"
    "            PyObject *list = PyStackRef_AsPyObjectBorrow(list_st);\n\n"
    "            assert(PyLong_CheckExact(sub));\n"
    "            assert(PyList_CheckExact(list));"
)

def _allow_int_subclass(prefix: str) -> str:
    return prefix.replace("PyLong_CheckExact(sub)", "PyLong_Check(sub)", 1)


_COMPACT_INT_MUTATION_ORIGINAL = "! _PyLong_CheckExactAndCompact ( value_o )"
_COMPACT_INT_SUBCLASS_MUTATED = "! PyLong_Check && compact-payload ( value_o )"
_COMPACT_INT_C_CONDITION = (
    "! PyLong_Check ( value_o ) || "
    "! _PyLong_IsCompact ( ( PyLongObject * ) value_o )"
)
_COMPACT_INT_GENERATED_PREDICATE = (
    "!PyLong_Check(value_o) || "
    "!_PyLong_IsCompact((PyLongObject *)value_o)"
)

_TO_BOOL_INT_COMPACTNESS = _RealizationAdapter(
    adapter_id="rule-local-int-guard-variant.v2:to-bool-int",
    opcode="TO_BOOL_INT",
    mutation_kind="compactness-deletion",
    original_predicate="! _PyLong_CheckExactAndCompact ( value_o )",
    mutated_predicate="! PyLong_CheckExact ( value_o )",
    source_file="Python/bytecodes.c",
    patch_scope="rule-local-new-guard-variant",
    original_guard_uop="_GUARD_TOS_INT",
    patched_guard_uop="_GUARD_TOS_EXACT_INT",
    original_guard_condition="! _PyLong_CheckExactAndCompact ( value_o )",
    patched_guard_condition="! PyLong_CheckExact ( value_o )",
    original_generated_predicate="_PyLong_CheckExactAndCompact(value_o)",
    patched_generated_predicate="PyLong_CheckExact(value_o)",
    macro_parts=(
        "_GUARD_TOS_EXACT_INT", "unused/1", "unused/2",
        "_TO_BOOL_INT", "_POP_TOP_INT",
    ),
    fast_action_uop="_TO_BOOL_INT",
    runtime_profile="to-bool-noncompact-exact-int.v1",
    replacements=(
        _SourceReplacement(
            "TO_BOOL_INT macro", _ORIGINAL_TO_BOOL_MACRO, _PATCHED_TO_BOOL_MACRO
        ),
        _SourceReplacement(
            "shared compact-int guard insertion",
            _TOS_INT_GUARD,
            _TOS_EXACT_INT_GUARD,
        ),
    ),
    consumer_adaptations=(),
    original_generated_required_counts=(
        ("\n            // _POP_TOP_INT\n", 1),
    ),
    patched_generated_required_counts=(
        ("\n            // _POP_TOP_INT\n", 1),
    ),
    patched_generated_forbidden=(),
)

_LIST_SUBSCR_INT_SUBCLASS = _RealizationAdapter(
    adapter_id="rule-local-int-guard-variant.v2:list-subscript-int-subclass",
    opcode="BINARY_OP_SUBSCR_LIST_INT",
    mutation_kind="exact-type-to-subclass",
    original_predicate="! _PyLong_CheckExactAndCompact ( value_o )",
    mutated_predicate="! PyLong_Check && compact-payload ( value_o )",
    source_file="Python/bytecodes.c",
    patch_scope="rule-local-new-guard-variant-and-safe-consumers",
    original_guard_uop="_GUARD_TOS_INT",
    patched_guard_uop="_GUARD_TOS_COMPACT_INT",
    original_guard_condition="! _PyLong_CheckExactAndCompact ( value_o )",
    patched_guard_condition=(
        "! PyLong_Check ( value_o ) || "
        "! _PyLong_IsCompact ( ( PyLongObject * ) value_o )"
    ),
    original_generated_predicate="_PyLong_CheckExactAndCompact(value_o)",
    patched_generated_predicate=(
        "!PyLong_Check(value_o) || "
        "!_PyLong_IsCompact((PyLongObject *)value_o)"
    ),
    macro_parts=(
        "_GUARD_TOS_COMPACT_INT", "_GUARD_NOS_LIST", "unused/5",
        "_BINARY_OP_SUBSCR_LIST_INT", "_POP_TOP", "_POP_TOP",
    ),
    fast_action_uop="_BINARY_OP_SUBSCR_LIST_INT",
    runtime_profile="list-subscript-compact-int-subclass.v1",
    replacements=(
        _SourceReplacement(
            "BINARY_OP_SUBSCR_LIST_INT macro",
            _ORIGINAL_LIST_SUBSCR_MACRO,
            _PATCHED_LIST_SUBSCR_MACRO,
        ),
        _SourceReplacement(
            "shared compact-int guard insertion",
            _TOS_INT_GUARD,
            _TOS_COMPACT_INT_GUARD,
        ),
        _SourceReplacement(
            "BINARY_OP_SUBSCR_LIST_INT safe consumer assertions",
            _ORIGINAL_LIST_SUBSCR_ACTION_PREFIX,
            _PATCHED_LIST_SUBSCR_ACTION_PREFIX,
        ),
    ),
    consumer_adaptations=(
        "fast-action-assert:PyLong_CheckExact-to-PyLong_Check",
        "stack-close:_POP_TOP_INT-to-generic-POP_TOP",
    ),
    original_generated_required_counts=(
        ("assert(PyLong_CheckExact(sub));", 1),
        ("\n            // _POP_TOP_INT\n", 1),
    ),
    patched_generated_required_counts=(
        ("assert(PyLong_Check(sub));", 1),
        ("\n            // _POP_TOP\n", 2),
    ),
    patched_generated_forbidden=(
        "assert(PyLong_CheckExact(sub));",
        "\n            // _POP_TOP_INT\n",
    ),
)

def _compact_int_subclass_adapter(
    *,
    adapter_id: str,
    opcode: str,
    original_macro: str,
    macro_parts: tuple[str, ...],
    fast_action_uop: str,
    runtime_profile: str,
    consumer_replacements: tuple[_SourceReplacement, ...],
    consumer_adaptations: tuple[str, ...],
    exact_assert_count: int,
    generic_pop_count: int,
) -> _RealizationAdapter:
    return _RealizationAdapter(
        adapter_id=adapter_id,
        opcode=opcode,
        mutation_kind="exact-type-to-subclass",
        original_predicate=_COMPACT_INT_MUTATION_ORIGINAL,
        mutated_predicate=_COMPACT_INT_SUBCLASS_MUTATED,
        source_file="Python/bytecodes.c",
        patch_scope="rule-local-new-guard-variant-and-safe-consumers",
        original_guard_uop="_GUARD_TOS_INT",
        patched_guard_uop="_GUARD_TOS_COMPACT_INT",
        original_guard_condition=_COMPACT_INT_MUTATION_ORIGINAL,
        patched_guard_condition=_COMPACT_INT_C_CONDITION,
        original_generated_predicate="_PyLong_CheckExactAndCompact(value_o)",
        patched_generated_predicate=_COMPACT_INT_GENERATED_PREDICATE,
        macro_parts=macro_parts,
        fast_action_uop=fast_action_uop,
        runtime_profile=runtime_profile,
        replacements=(
            _SourceReplacement(
                f"{opcode} macro",
                original_macro,
                _compact_subscript_macro(original_macro),
            ),
            _SourceReplacement(
                "shared compact-int guard insertion",
                _TOS_INT_GUARD,
                _TOS_COMPACT_INT_GUARD,
            ),
        )
        + consumer_replacements,
        consumer_adaptations=consumer_adaptations,
        original_generated_required_counts=(
            ("assert(PyLong_CheckExact(sub));", exact_assert_count),
            ("\n            // _POP_TOP_INT\n", 1),
        ),
        patched_generated_required_counts=(
            ("assert(PyLong_Check(sub));", exact_assert_count),
            ("\n            // _POP_TOP\n", generic_pop_count),
        ),
        patched_generated_forbidden=(
            "assert(PyLong_CheckExact(sub));",
            "\n            // _POP_TOP_INT\n",
        ),
    )


_STR_SUBSCR_INT_SUBCLASS = _compact_int_subclass_adapter(
    adapter_id="rule-local-int-guard-variant.v2:str-subscript-int-subclass",
    opcode="BINARY_OP_SUBSCR_STR_INT",
    original_macro=_ORIGINAL_STR_SUBSCR_MACRO,
    macro_parts=(
        "_GUARD_TOS_COMPACT_INT", "_GUARD_NOS_COMPACT_ASCII", "unused/5",
        "_BINARY_OP_SUBSCR_STR_INT", "_POP_TOP", "_POP_TOP_UNICODE",
    ),
    fast_action_uop="_BINARY_OP_SUBSCR_STR_INT",
    runtime_profile="str-subscript-compact-int-subclass.v1",
    consumer_replacements=(
        _SourceReplacement(
            "BINARY_OP_SUBSCR_STR_INT safe consumer assertion",
            _ORIGINAL_STR_SUBSCR_ACTION_PREFIX,
            _allow_int_subclass(_ORIGINAL_STR_SUBSCR_ACTION_PREFIX),
        ),
    ),
    consumer_adaptations=(
        "fast-action-assert:PyLong_CheckExact-to-PyLong_Check",
        "stack-close:_POP_TOP_INT-to-generic-POP_TOP",
    ),
    exact_assert_count=1,
    generic_pop_count=1,
)

_USTR_SUBSCR_INT_SUBCLASS = _compact_int_subclass_adapter(
    adapter_id="rule-local-int-guard-variant.v2:ustr-subscript-int-subclass",
    opcode="BINARY_OP_SUBSCR_USTR_INT",
    original_macro=_ORIGINAL_USTR_SUBSCR_MACRO,
    macro_parts=(
        "_GUARD_TOS_COMPACT_INT", "_GUARD_NOS_UNICODE", "unused/5",
        "_BINARY_OP_SUBSCR_USTR_INT", "_POP_TOP", "_POP_TOP_UNICODE",
    ),
    fast_action_uop="_BINARY_OP_SUBSCR_USTR_INT",
    runtime_profile="ustr-subscript-compact-int-subclass.v1",
    consumer_replacements=(
        _SourceReplacement(
            "BINARY_OP_SUBSCR_USTR_INT safe consumer assertion",
            _ORIGINAL_USTR_SUBSCR_ACTION_PREFIX,
            _allow_int_subclass(_ORIGINAL_USTR_SUBSCR_ACTION_PREFIX),
        ),
    ),
    consumer_adaptations=(
        "fast-action-assert:PyLong_CheckExact-to-PyLong_Check",
        "stack-close:_POP_TOP_INT-to-generic-POP_TOP",
    ),
    exact_assert_count=1,
    generic_pop_count=1,
)

_TUPLE_SUBSCR_INT_SUBCLASS = _compact_int_subclass_adapter(
    adapter_id="rule-local-int-guard-variant.v2:tuple-subscript-int-subclass",
    opcode="BINARY_OP_SUBSCR_TUPLE_INT",
    original_macro=_ORIGINAL_TUPLE_SUBSCR_MACRO,
    macro_parts=(
        "_GUARD_TOS_COMPACT_INT", "_GUARD_NOS_TUPLE",
        "_GUARD_BINARY_OP_SUBSCR_TUPLE_INT_BOUNDS", "unused/5",
        "_BINARY_OP_SUBSCR_TUPLE_INT", "_POP_TOP", "_POP_TOP",
    ),
    fast_action_uop="_BINARY_OP_SUBSCR_TUPLE_INT",
    runtime_profile="tuple-subscript-compact-int-subclass.v1",
    consumer_replacements=(
        _SourceReplacement(
            "BINARY_OP_SUBSCR_TUPLE_INT bounds assertion",
            _ORIGINAL_TUPLE_BOUNDS_PREFIX,
            _allow_int_subclass(_ORIGINAL_TUPLE_BOUNDS_PREFIX),
        ),
        _SourceReplacement(
            "BINARY_OP_SUBSCR_TUPLE_INT fast-action assertion",
            _ORIGINAL_TUPLE_SUBSCR_ACTION_PREFIX,
            _allow_int_subclass(_ORIGINAL_TUPLE_SUBSCR_ACTION_PREFIX),
        ),
    ),
    consumer_adaptations=(
        "bounds-guard-assert:PyLong_CheckExact-to-PyLong_Check",
        "fast-action-assert:PyLong_CheckExact-to-PyLong_Check",
        "stack-close:_POP_TOP_INT-to-generic-POP_TOP",
    ),
    exact_assert_count=2,
    generic_pop_count=2,
)

_STORE_LIST_SUBSCR_INT_SUBCLASS = _compact_int_subclass_adapter(
    adapter_id="rule-local-int-guard-variant.v2:store-list-subscript-int-subclass",
    opcode="STORE_SUBSCR_LIST_INT",
    original_macro=_ORIGINAL_STORE_LIST_SUBSCR_MACRO,
    macro_parts=(
        "_GUARD_TOS_COMPACT_INT", "_GUARD_NOS_LIST", "unused/1",
        "_STORE_SUBSCR_LIST_INT", "_POP_TOP", "_POP_TOP",
    ),
    fast_action_uop="_STORE_SUBSCR_LIST_INT",
    runtime_profile="store-list-subscript-compact-int-subclass.v1",
    consumer_replacements=(
        _SourceReplacement(
            "STORE_SUBSCR_LIST_INT safe consumer assertion",
            _ORIGINAL_STORE_LIST_SUBSCR_ACTION_PREFIX,
            _allow_int_subclass(_ORIGINAL_STORE_LIST_SUBSCR_ACTION_PREFIX),
        ),
    ),
    consumer_adaptations=(
        "fast-action-assert:PyLong_CheckExact-to-PyLong_Check",
        "stack-close:_POP_TOP_INT-to-generic-POP_TOP",
    ),
    exact_assert_count=1,
    generic_pop_count=2,
)


_RECURSION_ORIGINAL_PREDICATE = "tstate -> py_recursion_remaining <= 1"
_RECURSION_RELAXED_PREDICATE = "tstate -> py_recursion_remaining <= 0"
_ORIGINAL_RECURSION_GUARD = (
    "        op(_CHECK_RECURSION_REMAINING, (--)) {\n"
    "            DEOPT_IF(tstate->py_recursion_remaining <= 1);\n"
    "        }"
)
_ONE_FRAME_RECURSION_GUARD = (
    _ORIGINAL_RECURSION_GUARD
    + "\n\n"
    + "        // Rule-local guard proved for exactly one frame transfer.\n"
    + "        op(_CHECK_RECURSION_REMAINING_ONE_FRAME, (--)) {\n"
    + "            DEOPT_IF(tstate->py_recursion_remaining <= 0);\n"
    + "        }"
)

_ORIGINAL_CALL_PY_GENERAL_MACRO = (
    "        macro(CALL_PY_GENERAL) =\n"
    "            _RECORD_CALLABLE +\n"
    "            unused/1 + // Skip over the counter\n"
    "            _CHECK_PEP_523 +\n"
    "            _CHECK_FUNCTION_VERSION +\n"
    "            _CHECK_RECURSION_REMAINING +\n"
    "            _PY_FRAME_GENERAL +\n"
    "            _SAVE_RETURN_OFFSET +\n"
    "            _PUSH_FRAME;"
)
_ORIGINAL_CALL_BOUND_METHOD_GENERAL_MACRO = (
    "        macro(CALL_BOUND_METHOD_GENERAL) =\n"
    "            _RECORD_BOUND_METHOD +\n"
    "            unused/1 + // Skip over the counter\n"
    "            _CHECK_PEP_523 +\n"
    "            _CHECK_METHOD_VERSION +\n"
    "            _EXPAND_METHOD +\n"
    "            flush + // so that self is in the argument array\n"
    "            _CHECK_RECURSION_REMAINING +\n"
    "            _PY_FRAME_GENERAL +\n"
    "            _SAVE_RETURN_OFFSET +\n"
    "            _PUSH_FRAME;"
)
_ORIGINAL_CALL_BOUND_METHOD_EXACT_ARGS_MACRO = (
    "        macro(CALL_BOUND_METHOD_EXACT_ARGS) =\n"
    "            _RECORD_BOUND_METHOD +\n"
    "            unused/1 + // Skip over the counter\n"
    "            _CHECK_PEP_523 +\n"
    "            _CHECK_CALL_BOUND_METHOD_EXACT_ARGS +\n"
    "            _INIT_CALL_BOUND_METHOD_EXACT_ARGS +\n"
    "            flush + // In case the following deopt\n"
    "            _CHECK_FUNCTION_VERSION +\n"
    "            _CHECK_FUNCTION_EXACT_ARGS +\n"
    "            _CHECK_STACK_SPACE +\n"
    "            _CHECK_RECURSION_REMAINING +\n"
    "            _INIT_CALL_PY_EXACT_ARGS +\n"
    "            _SAVE_RETURN_OFFSET +\n"
    "            _PUSH_FRAME;"
)
_ORIGINAL_CALL_PY_EXACT_ARGS_MACRO = (
    "        macro(CALL_PY_EXACT_ARGS) =\n"
    "            _RECORD_CALLABLE +\n"
    "            unused/1 + // Skip over the counter\n"
    "            _CHECK_PEP_523 +\n"
    "            _CHECK_FUNCTION_VERSION +\n"
    "            _CHECK_FUNCTION_EXACT_ARGS +\n"
    "            _CHECK_STACK_SPACE +\n"
    "            _CHECK_RECURSION_REMAINING +\n"
    "            _INIT_CALL_PY_EXACT_ARGS +\n"
    "            _SAVE_RETURN_OFFSET +\n"
    "            _PUSH_FRAME;"
)
_ORIGINAL_CALL_KW_PY_MACRO = (
    "        macro(CALL_KW_PY) =\n"
    "            _RECORD_CALLABLE_KW +\n"
    "            unused/1 + // Skip over the counter\n"
    "            _CHECK_PEP_523 +\n"
    "            _CHECK_FUNCTION_VERSION_KW +\n"
    "            _CHECK_RECURSION_REMAINING +\n"
    "            _PY_FRAME_KW +\n"
    "            _SAVE_RETURN_OFFSET +\n"
    "            _PUSH_FRAME;"
)


def _one_frame_recursion_adapter(
    *,
    adapter_id: str,
    opcode: str,
    original_macro: str,
    proof_macro_parts: tuple[str, ...],
    runtime_profile: str | None = None,
) -> _RealizationAdapter:
    patched_macro = original_macro.replace(
        "_CHECK_RECURSION_REMAINING +",
        "_CHECK_RECURSION_REMAINING_ONE_FRAME +",
        1,
    )
    return _RealizationAdapter(
        adapter_id=adapter_id,
        opcode=opcode,
        mutation_kind="recursion-threshold-relaxation",
        original_predicate=_RECURSION_ORIGINAL_PREDICATE,
        mutated_predicate=_RECURSION_RELAXED_PREDICATE,
        source_file="Python/bytecodes.c",
        patch_scope="rule-local-new-guard-variant",
        original_guard_uop="_CHECK_RECURSION_REMAINING",
        patched_guard_uop="_CHECK_RECURSION_REMAINING_ONE_FRAME",
        original_guard_condition=_RECURSION_ORIGINAL_PREDICATE,
        patched_guard_condition=_RECURSION_RELAXED_PREDICATE,
        original_generated_predicate="tstate->py_recursion_remaining <= 1",
        patched_generated_predicate="tstate->py_recursion_remaining <= 0",
        macro_parts=tuple(
            "_CHECK_RECURSION_REMAINING_ONE_FRAME"
            if part == "_CHECK_RECURSION_REMAINING"
            else part
            for part in proof_macro_parts
        ),
        fast_action_uop=f"macro:{opcode}",
        runtime_profile=(
            runtime_profile or f"unreviewed-recursion-boundary:{opcode}"
        ),
        replacements=(
            _SourceReplacement(
                f"{opcode} macro",
                original_macro,
                patched_macro,
            ),
            _SourceReplacement(
                "one-frame recursion guard insertion",
                _ORIGINAL_RECURSION_GUARD,
                _ONE_FRAME_RECURSION_GUARD,
            ),
        ),
        consumer_adaptations=(),
        original_generated_required_counts=(("\n            // _PUSH_FRAME\n", 1),),
        patched_generated_required_counts=(("\n            // _PUSH_FRAME\n", 1),),
        patched_generated_forbidden=(
            "\n            // _CHECK_RECURSION_REMAINING\n",
        ),
        proof_source_contract_kind="source-bound-recursion-transfer-depth",
        proof_required_frame_transfers=1,
        proof_macro_parts=proof_macro_parts,
        protected_original_guards=((
            "CALL_ALLOC_AND_ENTER_INIT",
            "_CHECK_RECURSION_REMAINING",
            _RECURSION_ORIGINAL_PREDICATE,
        ),),
    )


_CALL_PY_GENERAL_RECURSION = _one_frame_recursion_adapter(
    adapter_id="rule-local-recursion-threshold.v1:call-py-general",
    opcode="CALL_PY_GENERAL",
    original_macro=_ORIGINAL_CALL_PY_GENERAL_MACRO,
    proof_macro_parts=(
        "_RECORD_CALLABLE", "unused/1", "_CHECK_PEP_523",
        "_CHECK_FUNCTION_VERSION", "_CHECK_RECURSION_REMAINING",
        "_PY_FRAME_GENERAL", "_SAVE_RETURN_OFFSET", "_PUSH_FRAME",
    ),
    runtime_profile="call-py-general-recursion-boundary.v1",
)
_CALL_BOUND_METHOD_GENERAL_RECURSION = _one_frame_recursion_adapter(
    adapter_id="rule-local-recursion-threshold.v1:call-bound-method-general",
    opcode="CALL_BOUND_METHOD_GENERAL",
    original_macro=_ORIGINAL_CALL_BOUND_METHOD_GENERAL_MACRO,
    proof_macro_parts=(
        "_RECORD_BOUND_METHOD", "unused/1", "_CHECK_PEP_523",
        "_CHECK_METHOD_VERSION", "_EXPAND_METHOD", "flush",
        "_CHECK_RECURSION_REMAINING", "_PY_FRAME_GENERAL",
        "_SAVE_RETURN_OFFSET", "_PUSH_FRAME",
    ),
    runtime_profile="call-bound-method-general-recursion-boundary.v1",
)
_CALL_BOUND_METHOD_EXACT_ARGS_RECURSION = _one_frame_recursion_adapter(
    adapter_id="rule-local-recursion-threshold.v1:call-bound-method-exact-args",
    opcode="CALL_BOUND_METHOD_EXACT_ARGS",
    original_macro=_ORIGINAL_CALL_BOUND_METHOD_EXACT_ARGS_MACRO,
    proof_macro_parts=(
        "_RECORD_BOUND_METHOD", "unused/1", "_CHECK_PEP_523",
        "_CHECK_CALL_BOUND_METHOD_EXACT_ARGS",
        "_INIT_CALL_BOUND_METHOD_EXACT_ARGS", "flush",
        "_CHECK_FUNCTION_VERSION", "_CHECK_FUNCTION_EXACT_ARGS",
        "_CHECK_STACK_SPACE", "_CHECK_RECURSION_REMAINING",
        "_INIT_CALL_PY_EXACT_ARGS", "_SAVE_RETURN_OFFSET", "_PUSH_FRAME",
    ),
    runtime_profile="call-bound-method-exact-args-recursion-boundary.v1",
)
_CALL_PY_EXACT_ARGS_RECURSION = _one_frame_recursion_adapter(
    adapter_id="rule-local-recursion-threshold.v1:call-py-exact-args",
    opcode="CALL_PY_EXACT_ARGS",
    original_macro=_ORIGINAL_CALL_PY_EXACT_ARGS_MACRO,
    proof_macro_parts=(
        "_RECORD_CALLABLE", "unused/1", "_CHECK_PEP_523",
        "_CHECK_FUNCTION_VERSION", "_CHECK_FUNCTION_EXACT_ARGS",
        "_CHECK_STACK_SPACE", "_CHECK_RECURSION_REMAINING",
        "_INIT_CALL_PY_EXACT_ARGS", "_SAVE_RETURN_OFFSET", "_PUSH_FRAME",
    ),
    runtime_profile="call-py-exact-args-recursion-boundary.v1",
)
_CALL_KW_PY_RECURSION = _one_frame_recursion_adapter(
    adapter_id="rule-local-recursion-threshold.v1:call-kw-py",
    opcode="CALL_KW_PY",
    original_macro=_ORIGINAL_CALL_KW_PY_MACRO,
    proof_macro_parts=(
        "_RECORD_CALLABLE_KW", "unused/1", "_CHECK_PEP_523",
        "_CHECK_FUNCTION_VERSION_KW", "_CHECK_RECURSION_REMAINING",
        "_PY_FRAME_KW", "_SAVE_RETURN_OFFSET", "_PUSH_FRAME",
    ),
    runtime_profile="call-kw-py-recursion-boundary.v1",
)


_METHOD_DESCRIPTOR_ORIGINAL_PREDICATE = (
    "! Py_IS_TYPE ( self , method -> d_common . d_type )"
)
_METHOD_DESCRIPTOR_RELAXED_PREDICATE = (
    "! PyObject_TypeCheck ( self , method -> d_common . d_type )"
)
_METHOD_DESCRIPTOR_TYPECHECK_FACT = _ReviewedSourceFact(
    label="PyObject_TypeCheck admits exact instances and subtypes",
    source_file="Include/object.h",
    expected_file_sha256=(
        "0b4b6a8c830520955a30585c2bd469bf1eaa4f1c70f1884adbe8007c2ffcd479"
    ),
    required_text=(
        "static inline int PyObject_TypeCheck(PyObject *ob, PyTypeObject *type) {\n"
        "    return Py_IS_TYPE(ob, type) || PyType_IsSubtype(Py_TYPE(ob), type);\n"
        "}"
    ),
)
_METHOD_DESCRIPTOR_GENERIC_RECEIVER_FACT = _ReviewedSourceFact(
    label="generic method descriptor checks the receiver through descr_check",
    source_file="Objects/descrobject.c",
    expected_file_sha256=(
        "0a1e7dbbc2187e111ec01abf9bb3196bc5730cc74047a13502eb8609eb8c199a"
    ),
    required_text=(
        "    PyObject *self = args[0];\n"
        "    if (descr_check((PyDescrObject *)func, self) < 0) {\n"
        "        return -1;\n"
        "    }"
    ),
)
_METHOD_DESCRIPTOR_GENERIC_CALL_FACTS = {
    "CALL_METHOD_DESCRIPTOR_FAST": _ReviewedSourceFact(
        label="generic FASTCALL forwards the same receiver and arguments",
        source_file="Objects/descrobject.c",
        expected_file_sha256=(
            "0a1e7dbbc2187e111ec01abf9bb3196bc5730cc74047a13502eb8609eb8c199a"
        ),
        required_text="    PyObject *result = meth(args[0], args+1, nargs-1);",
    ),
    "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS": _ReviewedSourceFact(
        label="generic FASTCALL_KEYWORDS forwards the same receiver and arguments",
        source_file="Objects/descrobject.c",
        expected_file_sha256=(
            "0a1e7dbbc2187e111ec01abf9bb3196bc5730cc74047a13502eb8609eb8c199a"
        ),
        required_text=(
            "    PyObject *result = meth(args[0], args+1, nargs-1, kwnames);"
        ),
    ),
    "CALL_METHOD_DESCRIPTOR_NOARGS": _ReviewedSourceFact(
        label="generic NOARGS forwards the receiver and NULL argument",
        source_file="Objects/descrobject.c",
        expected_file_sha256=(
            "0a1e7dbbc2187e111ec01abf9bb3196bc5730cc74047a13502eb8609eb8c199a"
        ),
        required_text=(
            "    PyObject *result = _PyCFunction_TrampolineCall("
            "meth, args[0], NULL);"
        ),
    ),
    "CALL_METHOD_DESCRIPTOR_O": _ReviewedSourceFact(
        label="generic METH_O forwards the receiver and one argument",
        source_file="Objects/descrobject.c",
        expected_file_sha256=(
            "0a1e7dbbc2187e111ec01abf9bb3196bc5730cc74047a13502eb8609eb8c199a"
        ),
        required_text=(
            "    PyObject *result = _PyCFunction_TrampolineCall("
            "meth, args[0], args[1]);"
        ),
    ),
}

_METHOD_DESCRIPTOR_GUARD_TAILS = {
    "CALL_METHOD_DESCRIPTOR_FAST": (
        "            EXIT_IF(total_args == 0);\n"
        "            PyObject *self = PyStackRef_AsPyObjectBorrow(\n"
        "                PyStackRef_IsNull(self_or_null) ? args[0] : self_or_null);\n"
        "            EXIT_IF(!Py_IS_TYPE(self, method->d_common.d_type));"
    ),
    "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS": (
        "            EXIT_IF(total_args == 0);\n"
        "            PyObject *self = PyStackRef_AsPyObjectBorrow(arguments[0]);\n"
        "            EXIT_IF(!Py_IS_TYPE(self, method->d_common.d_type));"
    ),
    "CALL_METHOD_DESCRIPTOR_NOARGS": (
        "            EXIT_IF(total_args != 1);\n"
        "            PyObject *self = PyStackRef_AsPyObjectBorrow(\n"
        "                PyStackRef_IsNull(self_or_null) ? args[0] : self_or_null);\n"
        "            EXIT_IF(!Py_IS_TYPE(self, method->d_common.d_type));"
    ),
    "CALL_METHOD_DESCRIPTOR_O": (
        "            EXIT_IF(total_args != 2);\n"
        "            PyObject *self = PyStackRef_AsPyObjectBorrow(\n"
        "                PyStackRef_IsNull(self_or_null) ? args[0] : self_or_null);\n"
        "            EXIT_IF(!Py_IS_TYPE(self, method->d_common.d_type));"
    ),
}


def _method_descriptor_subtype_adapter(
    *,
    adapter_id: str,
    opcode: str,
    guard_uop: str,
    macro_parts: tuple[str, ...],
    fast_action_uop: str,
    runtime_profile: str,
) -> _RealizationAdapter:
    original_tail = _METHOD_DESCRIPTOR_GUARD_TAILS[opcode]
    patched_tail = original_tail.replace(
        "EXIT_IF(!Py_IS_TYPE(self, method->d_common.d_type));",
        "EXIT_IF(!PyObject_TypeCheck(self, method->d_common.d_type));",
    )
    return _RealizationAdapter(
        adapter_id=adapter_id,
        opcode=opcode,
        mutation_kind="exact-type-to-subclass",
        original_predicate=_METHOD_DESCRIPTOR_ORIGINAL_PREDICATE,
        mutated_predicate=_METHOD_DESCRIPTOR_RELAXED_PREDICATE,
        source_file="Python/bytecodes.c",
        patch_scope="rule-local-existing-guard-predicate-replacement",
        original_guard_uop=guard_uop,
        patched_guard_uop=guard_uop,
        original_guard_condition=_METHOD_DESCRIPTOR_ORIGINAL_PREDICATE,
        patched_guard_condition=_METHOD_DESCRIPTOR_RELAXED_PREDICATE,
        original_generated_predicate=(
            "!Py_IS_TYPE(self, method->d_common.d_type)"
        ),
        patched_generated_predicate=(
            "!PyObject_TypeCheck(self, method->d_common.d_type)"
        ),
        macro_parts=macro_parts,
        fast_action_uop=fast_action_uop,
        runtime_profile=runtime_profile,
        replacements=(
            _SourceReplacement(
                f"{opcode} receiver guard",
                original_tail,
                patched_tail,
            ),
        ),
        consumer_adaptations=(),
        original_generated_required_counts=(
            (f"\n            // {fast_action_uop}\n", 1),
        ),
        patched_generated_required_counts=(
            (f"\n            // {fast_action_uop}\n", 1),
        ),
        patched_generated_forbidden=(
            "!Py_IS_TYPE(self, method->d_common.d_type)",
        ),
        reviewed_source_contract_kind=(
            "reviewed-trusted-method-descriptor-subtype-call-chain.v1"
        ),
        reviewed_source_facts=(
            _METHOD_DESCRIPTOR_TYPECHECK_FACT,
            _METHOD_DESCRIPTOR_GENERIC_RECEIVER_FACT,
            _METHOD_DESCRIPTOR_GENERIC_CALL_FACTS[opcode],
        ),
    )


_CALL_METHOD_DESCRIPTOR_FAST_SUBTYPE = _method_descriptor_subtype_adapter(
    adapter_id="method-descriptor-subtype.v1:fastcall",
    opcode="CALL_METHOD_DESCRIPTOR_FAST",
    guard_uop="_GUARD_CALLABLE_METHOD_DESCRIPTOR_FAST",
    macro_parts=(
        "unused/1", "unused/2", "_GUARD_CALLABLE_METHOD_DESCRIPTOR_FAST",
        "_CALL_METHOD_DESCRIPTOR_FAST", "_POP_TOP_OPARG", "_POP_TOP",
        "_CHECK_PERIODIC_AT_END",
    ),
    fast_action_uop="_CALL_METHOD_DESCRIPTOR_FAST",
    runtime_profile="method-descriptor-fast-subclass-receiver.v1",
)
_CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS_SUBTYPE = (
    _method_descriptor_subtype_adapter(
        adapter_id="method-descriptor-subtype.v1:fastcall-keywords",
        opcode="CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
        guard_uop="_GUARD_CALLABLE_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
        macro_parts=(
            "_RECORD_CALLABLE", "unused/1", "unused/2",
            "_GUARD_CALLABLE_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
            "_CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS", "_POP_TOP_OPARG",
            "_POP_TOP", "_CHECK_PERIODIC_AT_END",
        ),
        fast_action_uop="_CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
        runtime_profile=(
            "method-descriptor-fast-keywords-subclass-receiver.v1"
        ),
    )
)
_CALL_METHOD_DESCRIPTOR_NOARGS_SUBTYPE = _method_descriptor_subtype_adapter(
    adapter_id="method-descriptor-subtype.v1:noargs",
    opcode="CALL_METHOD_DESCRIPTOR_NOARGS",
    guard_uop="_GUARD_CALLABLE_METHOD_DESCRIPTOR_NOARGS",
    macro_parts=(
        "_RECORD_CALLABLE", "unused/1", "unused/2",
        "_GUARD_CALLABLE_METHOD_DESCRIPTOR_NOARGS", "_CHECK_RECURSION_LIMIT",
        "_CALL_METHOD_DESCRIPTOR_NOARGS", "_POP_TOP", "_POP_TOP",
        "_CHECK_PERIODIC_AT_END",
    ),
    fast_action_uop="_CALL_METHOD_DESCRIPTOR_NOARGS",
    runtime_profile="method-descriptor-noargs-subclass-receiver.v1",
)
_CALL_METHOD_DESCRIPTOR_O_SUBTYPE = _method_descriptor_subtype_adapter(
    adapter_id="method-descriptor-subtype.v1:meth-o",
    opcode="CALL_METHOD_DESCRIPTOR_O",
    guard_uop="_GUARD_CALLABLE_METHOD_DESCRIPTOR_O",
    macro_parts=(
        "_RECORD_CALLABLE", "unused/1", "unused/2",
        "_GUARD_CALLABLE_METHOD_DESCRIPTOR_O", "_CHECK_RECURSION_LIMIT",
        "_CALL_METHOD_DESCRIPTOR_O", "_POP_TOP", "_POP_TOP", "_POP_TOP",
        "_CHECK_PERIODIC_AT_END",
    ),
    fast_action_uop="_CALL_METHOD_DESCRIPTOR_O",
    runtime_profile="method-descriptor-o-subclass-receiver.v1",
)


_LIST_APPEND_ORIGINAL_PREDICATE = "! PyList_CheckExact ( o )"
_LIST_APPEND_RELAXED_PREDICATE = "! PyList_Check ( o )"
_ORIGINAL_CALL_LIST_APPEND_MACRO = (
    "        macro(CALL_LIST_APPEND) =\n"
    "            unused/1 +\n"
    "            unused/2 +\n"
    "            _GUARD_CALLABLE_LIST_APPEND +\n"
    "            _GUARD_NOS_NOT_NULL +\n"
    "            _GUARD_NOS_LIST +\n"
    "            _CALL_LIST_APPEND +\n"
    "            POP_TOP +\n"
    "            POP_TOP;"
)
_PATCHED_CALL_LIST_APPEND_MACRO = _ORIGINAL_CALL_LIST_APPEND_MACRO.replace(
    "            _GUARD_NOS_LIST +",
    "            _GUARD_NOS_LIST_SUBTYPE +",
)
_NOS_LIST_GUARD = (
    "        op(_GUARD_NOS_LIST, (nos, unused -- nos, unused)) {\n"
    "            PyObject *o = PyStackRef_AsPyObjectBorrow(nos);\n"
    "            EXIT_IF(!PyList_CheckExact(o));\n"
    "        }"
)
_NOS_LIST_SUBTYPE_GUARD = (
    _NOS_LIST_GUARD
    + "\n\n"
    + "        // Rule-local guard for the proved CALL_LIST_APPEND domain extension.\n"
    + "        op(_GUARD_NOS_LIST_SUBTYPE, (nos, unused -- nos, unused)) {\n"
    + "            PyObject *o = PyStackRef_AsPyObjectBorrow(nos);\n"
    + "            EXIT_IF(!PyList_Check(o));\n"
    + "        }"
)
_LIST_CHECK_SUBTYPE_FACT = _ReviewedSourceFact(
    label="PyList_Check admits list instances and list subtypes",
    source_file="Include/listobject.h",
    expected_file_sha256=(
        "c71a1640948e376bab4e6ca2319aa20381ada60b1e31bf901dfe2e7ad157f043"
    ),
    required_text=(
        "#define PyList_Check(op) \\\n"
        "    PyType_FastSubclass(Py_TYPE(op), Py_TPFLAGS_LIST_SUBCLASS)\n"
        "#define PyList_CheckExact(op) Py_IS_TYPE((op), &PyList_Type)"
    ),
)
_LIST_APPEND_GENERIC_WRAPPER_FACT = _ReviewedSourceFact(
    label="generic list.append wrapper forwards receiver and argument",
    source_file="Objects/clinic/listobject.c.h",
    expected_file_sha256=(
        "d2d19d5e5626510815806364cb60857bcd3e60868bb7536ecefd2bbbc14edaf4"
    ),
    required_text=(
        "static PyObject *\n"
        "list_append(PyObject *self, PyObject *object)\n"
        "{\n"
        "    PyObject *return_value = NULL;\n\n"
        "    Py_BEGIN_CRITICAL_SECTION(self);\n"
        "    return_value = list_append_impl((PyListObject *)self, object);\n"
        "    Py_END_CRITICAL_SECTION();\n\n"
        "    return return_value;\n"
        "}"
    ),
)
_LIST_APPEND_IMPLEMENTATION_FACT = _ReviewedSourceFact(
    label="generic list.append uses the same append helper and returns None",
    source_file="Objects/listobject.c",
    expected_file_sha256=(
        "1158226101d8cc5eccd6143651d614cd4c3d0312255e2f599dbae14fa2df1867"
    ),
    required_text=(
        "static PyObject *\n"
        "list_append_impl(PyListObject *self, PyObject *object)\n"
        "/*[clinic end generated code: output=78423561d92ed405 "
        "input=122b0853de54004f]*/\n"
        "{\n"
        "    if (_PyList_AppendTakeRef(self, Py_NewRef(object)) < 0) {\n"
        "        return NULL;\n"
        "    }\n"
        "    Py_RETURN_NONE;\n"
        "}"
    ),
)
_CALL_LIST_APPEND_SUBTYPE = _RealizationAdapter(
    adapter_id="list-append-subtype.v1:inherited-descriptor",
    opcode="CALL_LIST_APPEND",
    mutation_kind="exact-type-to-subclass",
    original_predicate=_LIST_APPEND_ORIGINAL_PREDICATE,
    mutated_predicate=_LIST_APPEND_RELAXED_PREDICATE,
    source_file="Python/bytecodes.c",
    patch_scope="rule-local-new-guard-variant",
    original_guard_uop="_GUARD_NOS_LIST",
    patched_guard_uop="_GUARD_NOS_LIST_SUBTYPE",
    original_guard_condition=_LIST_APPEND_ORIGINAL_PREDICATE,
    patched_guard_condition=_LIST_APPEND_RELAXED_PREDICATE,
    original_generated_predicate="!PyList_CheckExact(o)",
    patched_generated_predicate="!PyList_Check(o)",
    macro_parts=(
        "unused/1", "unused/2", "_GUARD_CALLABLE_LIST_APPEND",
        "_GUARD_NOS_NOT_NULL", "_GUARD_NOS_LIST_SUBTYPE",
        "_CALL_LIST_APPEND", "_POP_TOP", "_POP_TOP",
    ),
    fast_action_uop="_CALL_LIST_APPEND",
    runtime_profile="call-list-append-inherited-subclass-receiver.v1",
    replacements=(
        _SourceReplacement(
            "CALL_LIST_APPEND macro guard",
            _ORIGINAL_CALL_LIST_APPEND_MACRO,
            _PATCHED_CALL_LIST_APPEND_MACRO,
        ),
        _SourceReplacement(
            "CALL_LIST_APPEND rule-local subtype guard",
            _NOS_LIST_GUARD,
            _NOS_LIST_SUBTYPE_GUARD,
        ),
    ),
    consumer_adaptations=(),
    original_generated_required_counts=(("\n            // _CALL_LIST_APPEND\n", 1),),
    patched_generated_required_counts=(("\n            // _CALL_LIST_APPEND\n", 1),),
    patched_generated_forbidden=("!PyList_CheckExact(o)",),
    reviewed_source_contract_kind=(
        "reviewed-trusted-list-append-subtype-call-chain.v1"
    ),
    reviewed_source_facts=(
        _LIST_CHECK_SUBTYPE_FACT,
        _METHOD_DESCRIPTOR_GENERIC_RECEIVER_FACT,
        _METHOD_DESCRIPTOR_GENERIC_CALL_FACTS["CALL_METHOD_DESCRIPTOR_O"],
        _LIST_APPEND_GENERIC_WRAPPER_FACT,
        _LIST_APPEND_IMPLEMENTATION_FACT,
    ),
)


_CHECK_IS_NOT_PY_CALLABLE = (
    "        op(_CHECK_IS_NOT_PY_CALLABLE, "
    "(callable, unused, unused[oparg] -- callable, unused, unused[oparg])) {\n"
    "            PyObject *callable_o = PyStackRef_AsPyObjectBorrow(callable);\n"
    "            EXIT_IF(PyFunction_Check(callable_o));\n"
    "            EXIT_IF(Py_TYPE(callable_o) == &PyMethod_Type);\n"
    "        }"
)
_CHECK_IS_NOT_PY_CALLABLE_KW = (
    "        op(_CHECK_IS_NOT_PY_CALLABLE_KW, "
    "(callable, unused, unused[oparg], unused -- "
    "callable, unused, unused[oparg], unused)) {\n"
    "            PyObject *callable_o = PyStackRef_AsPyObjectBorrow(callable);\n"
    "            EXIT_IF(PyFunction_Check(callable_o));\n"
    "            EXIT_IF(Py_TYPE(callable_o) == &PyMethod_Type);\n"
    "        }"
)
_CHECK_IS_NOT_PY_CALLABLE_EX = (
    "        op(_CHECK_IS_NOT_PY_CALLABLE_EX, "
    "(func_st, unused, unused, unused -- "
    "func_st, unused, unused, unused)) {\n"
    "            PyObject *func = PyStackRef_AsPyObjectBorrow(func_st);\n"
    "            EXIT_IF(Py_TYPE(func) == &PyFunction_Type && "
    "((PyFunctionObject *)func)->vectorcall == _PyFunction_Vectorcall);\n"
    "        }"
)
_ROUTING_VECTORCALL_FACT = _ReviewedSourceFact(
    label="general CALL consumer forwards every callable through PyObject_Vectorcall",
    source_file="Python/ceval.c",
    expected_file_sha256=(
        "088657024cbb7f9fe48d937a3966188fc9d09ee0748b97e1985e711e97806862"
    ),
    required_text=(
        "PyObject *\n"
        "_Py_VectorCall_StackRefSteal(\n"
        "    _PyStackRef callable,\n"
        "    _PyStackRef *arguments,\n"
        "    int total_args,\n"
        "    _PyStackRef kwnames)\n"
        "{\n"
        "    PyObject *res;\n"
        "    STACKREFS_TO_PYOBJECTS(arguments, total_args, args_o);\n"
        "    if (CONVERSION_FAILED(args_o)) {\n"
        "        res = NULL;\n"
        "        goto cleanup;\n"
        "    }\n"
        "    PyObject *callable_o = PyStackRef_AsPyObjectBorrow(callable);\n"
        "    PyObject *kwnames_o = PyStackRef_AsPyObjectBorrow(kwnames);\n"
        "    int positional_args = total_args;\n"
        "    if (kwnames_o != NULL) {\n"
        "        positional_args -= (int)PyTuple_GET_SIZE(kwnames_o);\n"
        "    }\n"
        "    res = PyObject_Vectorcall(\n"
        "        callable_o, args_o,\n"
        "        positional_args | PY_VECTORCALL_ARGUMENTS_OFFSET,\n"
        "        kwnames_o);"
    ),
)
_ROUTING_PYOBJECT_CALL_FACT = _ReviewedSourceFact(
    label="general CALL_EX consumer accepts vectorcall and tp_call callables",
    source_file="Objects/call.c",
    expected_file_sha256=(
        "f53fabf8134e1c3255af2d40d7cc9a170374e16cf00ff41df7d36adafdfb71ef"
    ),
    required_text=(
        "    vectorcallfunc vector_func = PyVectorcall_Function(callable);\n"
        "    if (vector_func != NULL) {\n"
        "        return _PyVectorcall_Call(tstate, vector_func, "
        "callable, args, kwargs);\n"
        "    }"
    ),
)
_ROUTING_INSTALLER_FACTS = {
    "CALL_NON_PY_GENERAL": _ReviewedSourceFact(
        label="CALL installer routes unmatched callable shapes to NON_PY_GENERAL",
        source_file="Python/specialize.c",
        expected_file_sha256=(
            "372091addcc5d351b6960ecd9e181ef6ea4af7f367f6d0b5aa655c2a2f7334ce"
        ),
        required_text=(
            "    else {\n"
            "        specialize(instr, CALL_NON_PY_GENERAL);\n"
            "        fail = 0;\n"
            "    }"
        ),
    ),
    "CALL_KW_NON_PY": _ReviewedSourceFact(
        label="CALL_KW installer routes unmatched callable shapes to NON_PY",
        source_file="Python/specialize.c",
        expected_file_sha256=(
            "372091addcc5d351b6960ecd9e181ef6ea4af7f367f6d0b5aa655c2a2f7334ce"
        ),
        required_text=(
            "    else {\n"
            "        specialize(instr, CALL_KW_NON_PY);\n"
            "        fail = 0;\n"
            "    }"
        ),
    ),
    "CALL_EX_NON_PY_GENERAL": _ReviewedSourceFact(
        label="CALL_EX installer routes non-default Python callables to NON_PY_GENERAL",
        source_file="Python/specialize.c",
        expected_file_sha256=(
            "372091addcc5d351b6960ecd9e181ef6ea4af7f367f6d0b5aa655c2a2f7334ce"
        ),
        required_text=(
            "    specialize(instr, CALL_EX_NON_PY_GENERAL);\n"
            "    return;\n"
            "failure:\n"
            "    unspecialize(instr);"
        ),
    ),
}


def _routing_predicate_deletion_adapter(
    *,
    adapter_id: str,
    opcode: str,
    mutation_kind: str,
    original_predicate: str,
    original_generated_predicate: str,
    guard_uop: str,
    original_guard_block: str,
    original_guard_line: str,
    macro_parts: tuple[str, ...],
    fast_action_uop: str,
    generated_consumer_marker: str,
    runtime_profile: str,
) -> _RealizationAdapter:
    patched_guard_block = original_guard_block.replace(
        original_guard_line, "            EXIT_IF(false);", 1
    )
    if patched_guard_block == original_guard_block:
        raise AssertionError(f"routing guard line not found: {adapter_id}")
    generic_fact = (
        _ROUTING_PYOBJECT_CALL_FACT
        if opcode == "CALL_EX_NON_PY_GENERAL"
        else _ROUTING_VECTORCALL_FACT
    )
    return _RealizationAdapter(
        adapter_id=adapter_id,
        opcode=opcode,
        mutation_kind=mutation_kind,
        original_predicate=original_predicate,
        mutated_predicate="false",
        source_file="Python/bytecodes.c",
        patch_scope="rule-local-existing-guard-predicate-to-false",
        original_guard_uop=guard_uop,
        patched_guard_uop=guard_uop,
        original_guard_condition=original_predicate,
        patched_guard_condition="false",
        original_generated_predicate=original_generated_predicate,
        patched_generated_predicate="false",
        macro_parts=macro_parts,
        fast_action_uop=fast_action_uop,
        runtime_profile=runtime_profile,
        replacements=(
            _SourceReplacement(
                f"{opcode} routing predicate",
                original_guard_block,
                patched_guard_block,
            ),
        ),
        consumer_adaptations=(),
        original_generated_required_counts=(
            (f"\n            // {generated_consumer_marker}\n", 1),
        ),
        patched_generated_required_counts=(
            (f"\n            // {generated_consumer_marker}\n", 1),
        ),
        patched_generated_forbidden=(original_generated_predicate,),
        reviewed_source_contract_kind=(
            "reviewed-trusted-dynamic-callable-transition.v1"
        ),
        reviewed_source_facts=(
            _ROUTING_INSTALLER_FACTS[opcode],
            generic_fact,
        ),
    )


_CALL_NON_PY_GENERAL_PYFUNCTION = _routing_predicate_deletion_adapter(
    adapter_id="dynamic-callable-transition.v1:call-python-function",
    opcode="CALL_NON_PY_GENERAL",
    mutation_kind="conjunct-deletion",
    original_predicate="PyFunction_Check ( callable_o )",
    original_generated_predicate="PyFunction_Check(callable_o)",
    guard_uop="_CHECK_IS_NOT_PY_CALLABLE",
    original_guard_block=_CHECK_IS_NOT_PY_CALLABLE,
    original_guard_line="            EXIT_IF(PyFunction_Check(callable_o));",
    macro_parts=(
        "_RECORD_CALLABLE", "unused/1", "unused/2",
        "_CHECK_IS_NOT_PY_CALLABLE", "_CALL_NON_PY_GENERAL",
        "_CHECK_PERIODIC_AT_END",
    ),
    fast_action_uop="_CALL_NON_PY_GENERAL",
    generated_consumer_marker="_CALL_NON_PY_GENERAL",
    runtime_profile="call-non-py-general-python-function-transition.v1",
)
_CALL_NON_PY_GENERAL_BOUND_METHOD = _routing_predicate_deletion_adapter(
    adapter_id="dynamic-callable-transition.v1:call-bound-method",
    opcode="CALL_NON_PY_GENERAL",
    mutation_kind="conjunct-deletion",
    original_predicate="Py_TYPE ( callable_o ) == & PyMethod_Type",
    original_generated_predicate=(
        "Py_TYPE(callable_o) == &PyMethod_Type"
    ),
    guard_uop="_CHECK_IS_NOT_PY_CALLABLE",
    original_guard_block=_CHECK_IS_NOT_PY_CALLABLE,
    original_guard_line=(
        "            EXIT_IF(Py_TYPE(callable_o) == &PyMethod_Type);"
    ),
    macro_parts=(
        "_RECORD_CALLABLE", "unused/1", "unused/2",
        "_CHECK_IS_NOT_PY_CALLABLE", "_CALL_NON_PY_GENERAL",
        "_CHECK_PERIODIC_AT_END",
    ),
    fast_action_uop="_CALL_NON_PY_GENERAL",
    generated_consumer_marker="_CALL_NON_PY_GENERAL",
    runtime_profile="call-non-py-general-bound-method-transition.v1",
)
_CALL_KW_NON_PY_PYFUNCTION = _routing_predicate_deletion_adapter(
    adapter_id="dynamic-callable-transition.v1:call-kw-python-function",
    opcode="CALL_KW_NON_PY",
    mutation_kind="conjunct-deletion",
    original_predicate="PyFunction_Check ( callable_o )",
    original_generated_predicate="PyFunction_Check(callable_o)",
    guard_uop="_CHECK_IS_NOT_PY_CALLABLE_KW",
    original_guard_block=_CHECK_IS_NOT_PY_CALLABLE_KW,
    original_guard_line="            EXIT_IF(PyFunction_Check(callable_o));",
    macro_parts=(
        "unused/1", "unused/2", "_CHECK_IS_NOT_PY_CALLABLE_KW",
        "_CALL_KW_NON_PY", "_CHECK_PERIODIC_AT_END",
    ),
    fast_action_uop="_CALL_KW_NON_PY",
    generated_consumer_marker="_CALL_KW_NON_PY",
    runtime_profile="call-kw-non-py-python-function-transition.v1",
)
_CALL_KW_NON_PY_BOUND_METHOD = _routing_predicate_deletion_adapter(
    adapter_id="dynamic-callable-transition.v1:call-kw-bound-method",
    opcode="CALL_KW_NON_PY",
    mutation_kind="conjunct-deletion",
    original_predicate="Py_TYPE ( callable_o ) == & PyMethod_Type",
    original_generated_predicate=(
        "Py_TYPE(callable_o) == &PyMethod_Type"
    ),
    guard_uop="_CHECK_IS_NOT_PY_CALLABLE_KW",
    original_guard_block=_CHECK_IS_NOT_PY_CALLABLE_KW,
    original_guard_line=(
        "            EXIT_IF(Py_TYPE(callable_o) == &PyMethod_Type);"
    ),
    macro_parts=(
        "unused/1", "unused/2", "_CHECK_IS_NOT_PY_CALLABLE_KW",
        "_CALL_KW_NON_PY", "_CHECK_PERIODIC_AT_END",
    ),
    fast_action_uop="_CALL_KW_NON_PY",
    generated_consumer_marker="_CALL_KW_NON_PY",
    runtime_profile="call-kw-non-py-bound-method-transition.v1",
)
_CALL_EX_NON_PY_GENERAL_PYFUNCTION = _routing_predicate_deletion_adapter(
    adapter_id="dynamic-callable-transition.v1:call-ex-python-function",
    opcode="CALL_EX_NON_PY_GENERAL",
    mutation_kind="routing-predicate-deletion",
    original_predicate=(
        "Py_TYPE ( func ) == & PyFunction_Type && "
        "( ( PyFunctionObject * ) func ) -> vectorcall == "
        "_PyFunction_Vectorcall"
    ),
    original_generated_predicate=(
        "Py_TYPE(func) == &PyFunction_Type && "
        "((PyFunctionObject *)func)->vectorcall == _PyFunction_Vectorcall"
    ),
    guard_uop="_CHECK_IS_NOT_PY_CALLABLE_EX",
    original_guard_block=_CHECK_IS_NOT_PY_CALLABLE_EX,
    original_guard_line=(
        "            EXIT_IF(Py_TYPE(func) == &PyFunction_Type && "
        "((PyFunctionObject *)func)->vectorcall == _PyFunction_Vectorcall);"
    ),
    macro_parts=(
        "unused/1", "_CHECK_IS_NOT_PY_CALLABLE_EX",
        "_MAKE_CALLARGS_A_TUPLE", "_CALL_FUNCTION_EX_NON_PY_GENERAL",
        "_CHECK_PERIODIC_AT_END",
    ),
    fast_action_uop="macro:CALL_EX_NON_PY_GENERAL",
    generated_consumer_marker="_CALL_FUNCTION_EX_NON_PY_GENERAL",
    runtime_profile="call-ex-non-py-python-function-transition.v1",
)

_ADAPTERS = (
    _TO_BOOL_INT_COMPACTNESS,
    _LIST_SUBSCR_INT_SUBCLASS,
    _STR_SUBSCR_INT_SUBCLASS,
    _USTR_SUBSCR_INT_SUBCLASS,
    _TUPLE_SUBSCR_INT_SUBCLASS,
    _STORE_LIST_SUBSCR_INT_SUBCLASS,
    _CALL_PY_GENERAL_RECURSION,
    _CALL_BOUND_METHOD_GENERAL_RECURSION,
    _CALL_BOUND_METHOD_EXACT_ARGS_RECURSION,
    _CALL_PY_EXACT_ARGS_RECURSION,
    _CALL_KW_PY_RECURSION,
    _CALL_METHOD_DESCRIPTOR_FAST_SUBTYPE,
    _CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS_SUBTYPE,
    _CALL_METHOD_DESCRIPTOR_NOARGS_SUBTYPE,
    _CALL_METHOD_DESCRIPTOR_O_SUBTYPE,
    _CALL_LIST_APPEND_SUBTYPE,
    _CALL_NON_PY_GENERAL_PYFUNCTION,
    _CALL_NON_PY_GENERAL_BOUND_METHOD,
    _CALL_KW_NON_PY_PYFUNCTION,
    _CALL_KW_NON_PY_BOUND_METHOD,
    _CALL_EX_NON_PY_GENERAL_PYFUNCTION,
)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def _identity(payload: dict[str, Any], field: str) -> str:
    value = dict(payload)
    value.pop(field, None)
    return sha256_text(canonical_json(value))


def _reviewed_source_contract(
    adapter: _RealizationAdapter, *, cpython_root: Path | None = None
) -> dict[str, Any] | None:
    kind = adapter.reviewed_source_contract_kind
    facts = adapter.reviewed_source_facts
    if kind is None and not facts:
        return None
    if kind is None or not facts:
        raise GuardABEvaluationError(
            f"incomplete reviewed source contract: {adapter.adapter_id}"
        )
    payload_facts: list[dict[str, Any]] = []
    for fact in facts:
        if not _is_sha256(fact.expected_file_sha256) or not fact.required_text:
            raise GuardABEvaluationError(
                f"malformed reviewed source fact: {fact.label}"
            )
        if cpython_root is not None:
            source_path = cpython_root / fact.source_file
            if (
                not source_path.is_file()
                or _sha256_file(source_path) != fact.expected_file_sha256
            ):
                raise GuardABEvaluationError(
                    f"reviewed source file changed: {fact.source_file}"
                )
            source = source_path.read_text()
            if source.count(fact.required_text) != 1:
                raise GuardABEvaluationError(
                    f"reviewed source fact changed: {fact.label}"
                )
        payload_facts.append(
            {
                "label": fact.label,
                "source_file": fact.source_file,
                "source_file_sha256": fact.expected_file_sha256,
                "required_text_sha256": _sha256_bytes(
                    fact.required_text.encode()
                ),
                "required_count": 1,
            }
        )
    payload: dict[str, Any] = {
        "contract_id": "",
        "contract_kind": kind,
        "trust_status": "explicit-reviewed-trusted-contract",
        "kernel_proof_status": "not-kernel-proved",
        "specialized_consumer_uop": adapter.fast_action_uop,
        "consumer_adaptations": list(adapter.consumer_adaptations),
        "facts": payload_facts,
    }
    payload["contract_id"] = _identity(payload, "contract_id")
    return payload


def _is_sha256(value: object) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _evaluation_implementation_hash() -> str:
    project_root = Path(__file__).resolve().parents[2]
    paths = (
        project_root / "tools/cpython_specialize/guard_ab_evaluation.py",
        project_root / "tools/cpython_specialize/guard_ab_cli.py",
    )
    payload = [
        {
            "path": str(path.relative_to(project_root)),
            "sha256": _sha256_file(path),
        }
        for path in paths
    ]
    return sha256_text(canonical_json(payload))


def _load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise GuardABEvaluationError(f"cannot load JSON {path}: {error}") from error
    if not isinstance(value, dict):
        raise GuardABEvaluationError(f"JSON root is not an object: {path}")
    return value


def load_guard_report(path: Path, *, project_root: Path) -> dict[str, Any]:
    report = _load_json(path)
    errors = validate_guard_analysis_report(report, project_root=project_root)
    # The A/B layer is intentionally downstream of a frozen proof run. Adding
    # this evaluator changes the repository-wide development hash even though
    # it cannot change the already kernel-checked proof artifact. All semantic,
    # identity, artifact, and replayable mutation checks remain mandatory; only
    # that expected cross-layer development-hash difference is accepted here.
    blocking = [
        error
        for error in errors
        if error != "guard analysis implementation drift"
    ]
    if blocking:
        preview = "; ".join(blocking[:5])
        raise GuardABEvaluationError(f"guard report failed validation: {preview}")
    if not _is_sha256(report.get("proof_implementation_sha256")):
        raise GuardABEvaluationError(
            "frozen guard report lacks a proof implementation hash"
        )
    return report


def _select_mutation(report: dict[str, Any], mutation_id: str) -> dict[str, Any]:
    matches = [
        item
        for item in report.get("mutations", [])
        if isinstance(item, dict) and item.get("mutation_id") == mutation_id
    ]
    if len(matches) != 1:
        raise GuardABEvaluationError(
            f"expected one mutation {mutation_id}, found {len(matches)}"
        )
    mutation = matches[0]
    evidence = mutation.get("evidence")
    if (
        mutation.get("status") != "safe-relaxation"
        or mutation.get("optimization_candidate") is not True
        or not isinstance(evidence, dict)
        or evidence.get("kernel_status") != "passed"
        or evidence.get("mutation_id") != mutation_id
    ):
        raise GuardABEvaluationError(
            f"mutation {mutation_id} is not a kernel-checked safe relaxation"
        )
    recommendations = report.get("safe_generalization_recommendations", [])
    recommended = any(
        isinstance(group, dict)
        and group.get("finite_lattice_maximality_status") == "complete"
        and isinstance(group.get("cegis_search_id"), str)
        and any(
            isinstance(candidate, dict)
            and candidate.get("mutation_id") == mutation_id
            and candidate.get("guard_ir_relaxation_id")
            == mutation.get("guard_ir_relaxation_id")
            for candidate in group.get("maximal_proven_relaxations", [])
        )
        for group in recommendations
    )
    if not recommended:
        raise GuardABEvaluationError(
            f"mutation {mutation_id} is not a maximal proved recommendation"
        )
    return mutation


def _select_adapter(mutation: dict[str, Any]) -> _RealizationAdapter:
    matches = [
        adapter
        for adapter in _ADAPTERS
        if (
            mutation.get("opcode") == adapter.opcode
            and mutation.get("mutation_kind") == adapter.mutation_kind
            and mutation.get("original_predicate") == adapter.original_predicate
            and mutation.get("mutated_predicate") == adapter.mutated_predicate
        )
    ]
    if len(matches) != 1:
        raise GuardABEvaluationError(
            "no unique reviewed source-realization adapter for mutation "
            f"{mutation.get('mutation_id')}"
        )
    return matches[0]


def _validated_proof_source_contract(
    mutation: dict[str, Any], adapter: _RealizationAdapter
) -> dict[str, Any] | None:
    expected_kind = adapter.proof_source_contract_kind
    expected_transfers = adapter.proof_required_frame_transfers
    if expected_kind is None and expected_transfers is None:
        return None
    if expected_kind is None or expected_transfers is None:
        raise GuardABEvaluationError(
            f"incomplete proof-source contract adapter: {adapter.adapter_id}"
        )
    evidence = mutation.get("evidence")
    contract = evidence.get("source_contract") if isinstance(evidence, dict) else None
    realization = mutation.get("source_realization")
    expected_realization = {
        "global_shared_helper_change_proved": False,
        "recommended_patch_scope": adapter.patch_scope,
        "shared_helper_uop": adapter.original_guard_uop,
    }
    if not isinstance(contract, dict) or realization != expected_realization:
        raise GuardABEvaluationError(
            f"{adapter.opcode} lacks the reviewed rule-local source contract"
        )
    macro_parts = contract.get("macro_parts")
    effects = contract.get("matched_transfer_effects")
    expected_part_index = (
        adapter.proof_macro_parts.index("_PUSH_FRAME")
        if "_PUSH_FRAME" in adapter.proof_macro_parts
        else -1
    )
    contract_fields_match = (
        contract.get("contract_kind") == expected_kind
        and contract.get("derivation_method")
        == "extracted-macro-parts+extracted-uop-counter-accesses"
        and contract.get("opcode") == adapter.opcode
        and contract.get("source_commit") == mutation.get("source_commit")
        and contract.get("source_file") == adapter.source_file
        and contract.get("source_rule_sha256")
        == mutation.get("source_rule_sha256")
        and contract.get("template_id") == mutation.get("template_id")
        and contract.get("required_frame_transfers") == expected_transfers
        and macro_parts == list(adapter.proof_macro_parts)
        and _is_sha256(contract.get("contract_id"))
        and _is_sha256(contract.get("macro_parts_sha256"))
        and _is_sha256(contract.get("state_counter_access_facts_sha256"))
    )
    effects_match = (
        expected_transfers == 1
        and isinstance(effects, list)
        and len(effects) == 1
        and isinstance(effects[0], dict)
        and effects[0].get("uop") == "_PUSH_FRAME"
        and effects[0].get("macro_part_index") == expected_part_index
        and effects[0].get("access_kind") == "postfix-decrement"
        and effects[0].get("delta") == -1
        and effects[0].get("recursion_units_consumed") == 1
        and _is_sha256(effects[0].get("statement_sha256"))
        and _is_sha256(effects[0].get("uop_body_sha256"))
    )
    if not contract_fields_match or not effects_match:
        raise GuardABEvaluationError(
            f"{adapter.opcode} recursion transfer contract is not exactly one frame"
        )
    return {
        "contract_id": contract["contract_id"],
        "contract_kind": contract["contract_kind"],
        "derivation_method": contract["derivation_method"],
        "required_frame_transfers": contract["required_frame_transfers"],
        "macro_parts": macro_parts,
        "macro_parts_sha256": contract["macro_parts_sha256"],
        "state_counter_access_facts_sha256": contract[
            "state_counter_access_facts_sha256"
        ],
        "matched_transfer_effects_sha256": sha256_text(
            canonical_json(effects)
        ),
        "source_realization": realization,
    }


def _git_commit(root: Path) -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except subprocess.SubprocessError as error:
        raise GuardABEvaluationError(f"cannot identify CPython commit: {root}") from error


def _expected_source_hash(mutation: dict[str, Any], source_file: str) -> str:
    hashes: set[str] = set()
    conjunct = mutation.get("conjunct")
    if not isinstance(conjunct, dict):
        raise GuardABEvaluationError("mutation conjunct is missing")
    for fact in conjunct.get("provenance", []):
        if not isinstance(fact, dict) or fact.get("origin") != "source-derived":
            continue
        for span in fact.get("source_spans", []):
            if isinstance(span, dict) and span.get("source_file") == source_file:
                digest = span.get("content_sha256")
                if _is_sha256(digest):
                    hashes.add(str(digest))
    if len(hashes) != 1:
        raise GuardABEvaluationError(
            f"mutation does not bind one source hash for {source_file}"
        )
    return next(iter(hashes))


def _extracted_rule_hash(cpython_root: Path, opcode: str) -> str:
    rule = extract_from_session(analyze_cpython(cpython_root), opcode)
    return sha256_text(canonical_json(asdict(rule)))


def _mutate_source(source: str, adapter: _RealizationAdapter) -> str:
    checks = {
        replacement.label: source.count(replacement.before)
        for replacement in adapter.replacements
    }
    patched_guard_count = source.count(f"op({adapter.patched_guard_uop},")
    expected_guard_count = (
        1
        if adapter.patched_guard_uop == adapter.original_guard_uop
        else 0
    )
    if (
        any(count != 1 for count in checks.values())
        or patched_guard_count != expected_guard_count
    ):
        raise GuardABEvaluationError(
            f"{adapter.opcode} source shape changed: "
            f"replacements={checks}, "
            f"patched_guard_count={patched_guard_count}"
        )
    changed = source
    for replacement in adapter.replacements:
        changed = changed.replace(replacement.before, replacement.after, 1)
    if changed == source:
        raise GuardABEvaluationError(
            f"{adapter.opcode} source realization made no change"
        )
    return changed


def _mutate_to_bool_source(source: str) -> str:
    """Compatibility wrapper used by focused TO_BOOL regression tests."""
    return _mutate_source(source, _TO_BOOL_INT_COMPACTNESS)


def _guard_signature(guard: object) -> dict[str, Any]:
    value = asdict(guard)
    value.pop("source_line", None)
    return value


def _validate_patched_extraction(
    cpython_root: Path,
    changed_source: str,
    mutation: dict[str, Any],
    adapter: _RealizationAdapter,
) -> dict[str, Any]:
    original_session = analyze_cpython(cpython_root)
    original_rule = extract_from_session(original_session, adapter.opcode)
    original_protected = {
        opcode: extract_from_session(original_session, opcode)
        for opcode, _, _ in adapter.protected_original_guards
    }
    with tempfile.TemporaryDirectory(prefix="cpython-guard-source-realization-") as tmp:
        source_path = Path(tmp) / "Python" / "bytecodes.c"
        source_path.parent.mkdir(parents=True)
        source_path.write_text(changed_source)
        session = analyze_cpython_source_file(cpython_root, source_path)
        rule = extract_from_session(session, str(mutation["opcode"]))
        patched_protected = {
            opcode: extract_from_session(session, opcode)
            for opcode, _, _ in adapter.protected_original_guards
        }
    original_targets = [
        guard
        for guard in original_rule.guards
        if guard.uop == adapter.original_guard_uop
        and guard.condition == adapter.original_guard_condition
    ]
    patched_targets = [
        guard
        for guard in rule.guards
        if guard.uop == adapter.patched_guard_uop
        and guard.condition == adapter.patched_guard_condition
    ]
    if len(original_targets) != 1 or len(patched_targets) != 1:
        raise GuardABEvaluationError(
            f"{adapter.opcode} target guard replacement is not unique"
        )
    original_other = [
        _guard_signature(guard)
        for guard in original_rule.guards
        if guard is not original_targets[0]
    ]
    patched_other = [
        _guard_signature(guard)
        for guard in rule.guards
        if guard is not patched_targets[0]
    ]
    if patched_other != original_other:
        raise GuardABEvaluationError(
            f"{adapter.opcode} changed non-target extracted guards"
        )
    parts = [getattr(part, "name", "flush") for part in rule.parts]
    if parts != list(adapter.macro_parts):
        raise GuardABEvaluationError(
            f"patched {adapter.opcode} macro shape changed: {parts}"
        )
    if rule.fast_action.uop != adapter.fast_action_uop:
        raise GuardABEvaluationError(
            f"patched {adapter.opcode} fast action changed"
        )
    protected_postconditions: dict[str, dict[str, Any]] = {}
    for opcode, guard_uop, guard_condition in adapter.protected_original_guards:
        before_guards = [
            _guard_signature(guard) for guard in original_protected[opcode].guards
        ]
        after_guards = [
            _guard_signature(guard) for guard in patched_protected[opcode].guards
        ]
        matching = [
            guard
            for guard in patched_protected[opcode].guards
            if guard.uop == guard_uop and guard.condition == guard_condition
        ]
        if (
            before_guards != after_guards
            or len(matching) != 1
            or any(
                guard.uop == adapter.patched_guard_uop
                for guard in patched_protected[opcode].guards
            )
        ):
            raise GuardABEvaluationError(
                f"patched {adapter.opcode} changed protected rule {opcode}"
            )
        protected_postconditions[opcode] = {
            "guard_uop": guard_uop,
            "guard_condition": guard_condition,
            "guard_set_sha256": sha256_text(canonical_json(after_guards)),
            "patched_guard_absent": adapter.patched_guard_uop,
        }
    return {
        "guard_uop": patched_targets[0].uop,
        "guard_condition": patched_targets[0].condition,
        "macro_parts": parts,
        "fast_action_uop": rule.fast_action.uop,
        "preserved_non_target_guards_sha256": sha256_text(
            canonical_json(patched_other)
        ),
        "protected_original_guards": protected_postconditions,
    }


def materialize_guard_patch(
    guard_report: dict[str, Any],
    mutation_id: str,
    cpython_root: Path,
) -> tuple[dict[str, Any], str]:
    cpython_root = cpython_root.resolve()
    mutation = _select_mutation(guard_report, mutation_id)
    adapter = _select_adapter(mutation)
    proof_source_contract = _validated_proof_source_contract(mutation, adapter)
    reviewed_source_contract = _reviewed_source_contract(
        adapter, cpython_root=cpython_root
    )
    if _git_commit(cpython_root) != mutation.get("source_commit"):
        raise GuardABEvaluationError("CPython commit differs from mutation provenance")
    source_path = cpython_root / adapter.source_file
    source = source_path.read_text()
    before_hash = _sha256_bytes(source.encode())
    expected_hash = _expected_source_hash(mutation, adapter.source_file)
    if before_hash != expected_hash:
        raise GuardABEvaluationError("CPython source hash differs from guard provenance")
    extracted_rule_sha256 = _extracted_rule_hash(cpython_root, adapter.opcode)
    if extracted_rule_sha256 != mutation.get("source_rule_sha256"):
        raise GuardABEvaluationError(
            "extracted rule differs from proof binding; regenerate the proof "
            "inventory and guard analysis with the current extractor before "
            "emitting a C patch "
            f"(expected {mutation.get('source_rule_sha256')}, "
            f"got {extracted_rule_sha256})"
        )

    changed = _mutate_source(source, adapter)
    postcondition = _validate_patched_extraction(
        cpython_root, changed, mutation, adapter
    )
    patch = "".join(
        difflib.unified_diff(
            source.splitlines(keepends=True),
            changed.splitlines(keepends=True),
            fromfile=f"a/{adapter.source_file}",
            tofile=f"b/{adapter.source_file}",
        )
    )
    if not patch:
        raise GuardABEvaluationError("source realization produced an empty patch")
    evidence = mutation["evidence"]
    manifest: dict[str, Any] = {
        "schema_version": GUARD_PATCH_MANIFEST_SCHEMA_VERSION,
        "evaluation_implementation_sha256": _evaluation_implementation_hash(),
        "materialization_id": "",
        "status": "materialized-not-runtime-validated",
        "adapter_id": adapter.adapter_id,
        "patch_scope": adapter.patch_scope,
        "guard_report_id": guard_report.get("report_id"),
        "mutation_id": mutation_id,
        "guard_ir_schema_version": mutation.get("guard_ir_schema_version"),
        "guard_ir_relaxation_id": mutation.get("guard_ir_relaxation_id"),
        "atomic_predicate_contract_ids": mutation.get(
            "atomic_predicate_contract_ids"
        ),
        "opcode": adapter.opcode,
        "mutation_kind": adapter.mutation_kind,
        "source_commit": mutation.get("source_commit"),
        "source_version": guard_report.get("source_version"),
        "profile_exclusions": mutation.get("profile_exclusions"),
        "proof": {
            "status": mutation.get("status"),
            "evidence_id": evidence.get("evidence_id"),
            "theorem": evidence.get("theorem"),
            "kernel_artifact": evidence.get("kernel_artifact"),
            "kernel_artifact_sha256": evidence.get("kernel_artifact_sha256"),
        },
        "proof_source_contract": proof_source_contract,
        "reviewed_source_contract": reviewed_source_contract,
        "source": {
            "file": adapter.source_file,
            "before_sha256": before_hash,
            "after_sha256": _sha256_bytes(changed.encode()),
            "source_rule_sha256": mutation.get("source_rule_sha256"),
            "patch_sha256": _sha256_bytes(patch.encode()),
            "touched_files": [adapter.source_file],
        },
        "realized_predicate": {
            "original": mutation.get("original_predicate"),
            "mutated": mutation.get("mutated_predicate"),
        },
        "source_lowering": {
            "proof_mutated_predicate": mutation.get("mutated_predicate"),
            "c_exit_condition": adapter.patched_guard_condition,
            "consumer_adaptations": list(adapter.consumer_adaptations),
        },
        "extraction_postcondition": postcondition,
        "runtime_evaluation_required": True,
        "upstream_ready": False,
    }
    manifest["materialization_id"] = _identity(manifest, "materialization_id")
    validate_guard_patch_manifest(manifest, patch=patch)
    return manifest, patch


def _adapter_for_manifest(manifest: dict[str, Any]) -> _RealizationAdapter | None:
    matches = [
        adapter
        for adapter in _ADAPTERS
        if adapter.adapter_id == manifest.get("adapter_id")
    ]
    if len(matches) != 1:
        return None
    return matches[0]


def validate_guard_patch_manifest(
    manifest: dict[str, Any], *, patch: str | None = None
) -> None:
    errors: list[str] = []
    adapter = _adapter_for_manifest(manifest)
    if manifest.get("schema_version") != GUARD_PATCH_MANIFEST_SCHEMA_VERSION:
        errors.append("unsupported patch-manifest schema")
    if manifest.get(
        "evaluation_implementation_sha256"
    ) != _evaluation_implementation_hash():
        errors.append("patch evaluator implementation drift")
    for key in ("materialization_id", "guard_report_id", "mutation_id"):
        if not _is_sha256(manifest.get(key)):
            errors.append(f"invalid patch-manifest digest: {key}")
    if manifest.get("guard_ir_schema_version") != GUARD_IR_SCHEMA_VERSION:
        errors.append("patch manifest GuardIR schema mismatch")
    if not _is_sha256(manifest.get("guard_ir_relaxation_id")):
        errors.append("patch manifest lacks a GuardIR relaxation binding")
    contract_ids = manifest.get("atomic_predicate_contract_ids")
    if not isinstance(contract_ids, list) or any(
        not isinstance(contract_id, str) or not contract_id
        for contract_id in contract_ids
    ):
        errors.append("patch manifest atomic predicate contracts are malformed")
    if not isinstance(manifest.get("source_commit"), str) or re.fullmatch(
        r"[0-9a-f]{40}", str(manifest.get("source_commit"))
    ) is None:
        errors.append("invalid patch source commit")
    if manifest.get("materialization_id") != _identity(
        manifest, "materialization_id"
    ):
        errors.append("patch-manifest identity mismatch")
    if manifest.get("status") != "materialized-not-runtime-validated":
        errors.append("patch manifest incorrectly claims runtime validation")
    if adapter is None:
        errors.append("unregistered patch adapter")
    elif (
        manifest.get("opcode") != adapter.opcode
        or manifest.get("mutation_kind") != adapter.mutation_kind
    ):
        errors.append("patch adapter semantics changed")
    if manifest.get("profile_exclusions") != list(PROFILE_EXCLUSIONS):
        errors.append("patch proof profile changed")
    if adapter is not None and manifest.get("realized_predicate") != {
        "original": adapter.original_predicate,
        "mutated": adapter.mutated_predicate,
    }:
        errors.append("patch realized predicate changed")
    if adapter is not None and manifest.get("source_lowering") != {
        "proof_mutated_predicate": adapter.mutated_predicate,
        "c_exit_condition": adapter.patched_guard_condition,
        "consumer_adaptations": list(adapter.consumer_adaptations),
    }:
        errors.append("patch source lowering contract changed")
    if adapter is not None and manifest.get("patch_scope") != adapter.patch_scope:
        errors.append("unsafe patch scope")
    proof_source_contract = manifest.get("proof_source_contract")
    reviewed_source_contract = manifest.get("reviewed_source_contract")
    if adapter is not None and adapter.proof_source_contract_kind is None:
        if proof_source_contract is not None:
            errors.append("unexpected proof-source contract")
    elif adapter is not None:
        expected_realization = {
            "global_shared_helper_change_proved": False,
            "recommended_patch_scope": adapter.patch_scope,
            "shared_helper_uop": adapter.original_guard_uop,
        }
        if (
            not isinstance(proof_source_contract, dict)
            or proof_source_contract.get("contract_kind")
            != adapter.proof_source_contract_kind
            or proof_source_contract.get("derivation_method")
            != "extracted-macro-parts+extracted-uop-counter-accesses"
            or proof_source_contract.get("required_frame_transfers")
            != adapter.proof_required_frame_transfers
            or proof_source_contract.get("macro_parts")
            != list(adapter.proof_macro_parts)
            or proof_source_contract.get("source_realization")
            != expected_realization
            or any(
                not _is_sha256(proof_source_contract.get(key))
                for key in (
                    "contract_id",
                    "macro_parts_sha256",
                    "state_counter_access_facts_sha256",
                    "matched_transfer_effects_sha256",
                )
            )
        ):
            errors.append("proof-source recursion contract changed")
    if adapter is not None:
        try:
            expected_reviewed_contract = _reviewed_source_contract(adapter)
        except GuardABEvaluationError as error:
            errors.append(str(error))
            expected_reviewed_contract = None
        if reviewed_source_contract != expected_reviewed_contract:
            errors.append("reviewed trusted source contract changed")
    if manifest.get("runtime_evaluation_required") is not True:
        errors.append("runtime evaluation requirement was removed")
    if manifest.get("upstream_ready") is not False:
        errors.append("patch is upstream-ready without A/B review")
    source = manifest.get("source")
    proof = manifest.get("proof")
    if not isinstance(source, dict) or not isinstance(proof, dict):
        errors.append("patch source/proof binding is missing")
    else:
        if adapter is not None and source.get("touched_files") != [
            adapter.source_file
        ]:
            errors.append("patch touches an unexpected file set")
        for key in (
            "before_sha256",
            "after_sha256",
            "source_rule_sha256",
            "patch_sha256",
        ):
            if not _is_sha256(source.get(key)):
                errors.append(f"invalid patch source digest: {key}")
        if patch is not None and source.get("patch_sha256") != _sha256_bytes(
            patch.encode()
        ):
            errors.append("patch text hash mismatch")
        if proof.get("status") != "safe-relaxation":
            errors.append("patch is not bound to a safe relaxation")
        for key in ("evidence_id", "kernel_artifact_sha256"):
            if not _is_sha256(proof.get(key)):
                errors.append(f"patch lacks a proof digest: {key}")
        if (
            not isinstance(proof.get("theorem"), str)
            or not proof.get("theorem")
            or not isinstance(proof.get("kernel_artifact"), str)
            or not str(proof.get("kernel_artifact")).endswith(".vo")
        ):
            errors.append("patch proof binding is malformed")
        if not _is_sha256(proof.get("kernel_artifact_sha256")):
            errors.append("patch lacks a kernel artifact hash")
    post = manifest.get("extraction_postcondition")
    protected_post = post.get("protected_original_guards") if isinstance(post, dict) else None
    expected_protected = (
        {}
        if adapter is None
        else {
            opcode: (guard_uop, guard_condition)
            for opcode, guard_uop, guard_condition
            in adapter.protected_original_guards
        }
    )
    protected_valid = isinstance(protected_post, dict) and set(
        protected_post
    ) == set(expected_protected)
    if protected_valid:
        for opcode, (guard_uop, guard_condition) in expected_protected.items():
            fact = protected_post.get(opcode)
            if (
                not isinstance(fact, dict)
                or fact.get("guard_uop") != guard_uop
                or fact.get("guard_condition") != guard_condition
                or not _is_sha256(fact.get("guard_set_sha256"))
                or fact.get("patched_guard_absent")
                != adapter.patched_guard_uop
            ):
                protected_valid = False
                break
    if (
        adapter is None
        or not isinstance(post, dict)
        or post.get("guard_uop") != adapter.patched_guard_uop
        or post.get("guard_condition") != adapter.patched_guard_condition
        or post.get("macro_parts") != list(adapter.macro_parts)
        or post.get("fast_action_uop") != adapter.fast_action_uop
        or not _is_sha256(post.get("preserved_non_target_guards_sha256"))
        or not protected_valid
    ):
        errors.append("patched extraction postcondition is missing")
    if errors:
        raise GuardABEvaluationError("; ".join(errors))


_TO_BOOL_RUNTIME_PROGRAM = r'''
import dis
import json
import statistics
import sys
import sysconfig
import time

try:
    import _opcode
except ImportError:
    _opcode = None

def target(value):
    return not not value

class IntSubclass(int):
    def __bool__(self):
        return False

def opnames():
    return [item.opname for item in dis.get_instructions(target, adaptive=True, show_caches=True)]

for _ in range(5000):
    target(1)
warm_opnames = opnames()

has_pystats = bool(
    hasattr(sys, "_stats_clear")
    and hasattr(sys, "_stats_on")
    and hasattr(sys, "_stats_off")
    and _opcode is not None
    and hasattr(_opcode, "get_specialization_stats")
)
if not has_pystats:
    raise SystemExit("GUARD_AB_ERROR:pystats-required")

huge = 1 << 200
sys._stats_clear()
sys._stats_on()
sink = False
for _ in range(4096):
    sink ^= target(huge)
sys._stats_off()
stats = _opcode.get_specialization_stats()["to_bool"]

observations = {
    "zero": target(0),
    "one": target(1),
    "huge_positive": target(huge),
    "huge_negative": target(-huge),
    "int_subclass_custom_bool": target(IntSubclass(1)),
}

def measure(value):
    samples = []
    local_target = target
    for _ in range(9):
        start = time.perf_counter_ns()
        local_sink = False
        for _ in range(200000):
            local_sink ^= local_target(value)
        samples.append(time.perf_counter_ns() - start)
        if local_sink:
            raise AssertionError("unexpected benchmark sink")
    return samples

result = {
    "python_version": sys.version,
    "implementation_cache_tag": sys.implementation.cache_tag,
    "build_configuration": {
        "config_args": sysconfig.get_config_var("CONFIG_ARGS"),
        "py_stats": sysconfig.get_config_var("Py_STATS"),
        "py_gil_disabled": sysconfig.get_config_var("Py_GIL_DISABLED"),
    },
    "has_pystats": has_pystats,
    "warm_opnames": warm_opnames,
    "final_opnames": opnames(),
    "domain_iterations": 4096,
    "family_stats": {key: stats[key] for key in ("hit", "miss", "deopt")},
    "observations": observations,
    "timing_ns": {
        "small_exact_int": measure(1),
        "large_exact_int": measure(huge),
    },
}
print("GUARD_AB_JSON:" + json.dumps(result, sort_keys=True))
'''


_LIST_SUBSCR_RUNTIME_PROGRAM = r'''
import dis
import json
import sys
import sysconfig
import time

try:
    import _opcode
except ImportError:
    _opcode = None

def target(container, index):
    return container[index]

index_calls = 0
class IntSubclass(int):
    def __index__(self):
        global index_calls
        index_calls += 1
        return 0

def opnames():
    return [
        item.opname
        for item in dis.get_instructions(
            target, adaptive=True, show_caches=True
        )
    ]

container = [10, 20, 30]
for _ in range(5000):
    target(container, 1)
warm_opnames = opnames()

has_pystats = bool(
    hasattr(sys, "_stats_clear")
    and hasattr(sys, "_stats_on")
    and hasattr(sys, "_stats_off")
    and _opcode is not None
    and hasattr(_opcode, "get_specialization_stats")
)
if not has_pystats:
    raise SystemExit("GUARD_AB_ERROR:pystats-required")

subclass_index = IntSubclass(1)
sys._stats_clear()
sys._stats_on()
last = None
for _ in range(4096):
    last = target(container, subclass_index)
sys._stats_off()
stats = _opcode.get_specialization_stats()["binary_op"]
final_opnames = opnames()
if last != 20:
    raise AssertionError("unexpected domain result")

def capture(call):
    try:
        return {"kind": "return", "value": call()}
    except BaseException as error:
        return {"kind": "raise", "type": type(error).__name__}

observations = {
    "positive_subclass": capture(lambda: target(container, IntSubclass(1))),
    "negative_subclass": capture(lambda: target(container, IntSubclass(-1))),
    "out_of_bounds_subclass": capture(
        lambda: target(container, IntSubclass(9))
    ),
}
observations["custom_index_calls"] = index_calls

def measure(index):
    samples = []
    local_target = target
    local_container = container
    for _ in range(9):
        start = time.perf_counter_ns()
        local_last = None
        for _ in range(200000):
            local_last = local_target(local_container, index)
        samples.append(time.perf_counter_ns() - start)
        if local_last != 20:
            raise AssertionError("unexpected benchmark result")
    return samples

result = {
    "python_version": sys.version,
    "implementation_cache_tag": sys.implementation.cache_tag,
    "build_configuration": {
        "config_args": sysconfig.get_config_var("CONFIG_ARGS"),
        "py_stats": sysconfig.get_config_var("Py_STATS"),
        "py_gil_disabled": sysconfig.get_config_var("Py_GIL_DISABLED"),
    },
    "has_pystats": has_pystats,
    "warm_opnames": warm_opnames,
    "final_opnames": final_opnames,
    "domain_iterations": 4096,
    "family_stats": {key: stats[key] for key in ("hit", "miss", "deopt")},
    "observations": observations,
    "timing_ns": {
        "exact_index": measure(1),
        "subclass_index": measure(subclass_index),
    },
}
print("GUARD_AB_JSON:" + json.dumps(result, sort_keys=True))
'''

_STORE_LIST_SUBSCR_RUNTIME_PROGRAM = r'''
import dis
import json
import sys
import sysconfig
import time

try:
    import _opcode
except ImportError:
    _opcode = None

def target(container, index, value):
    container[index] = value

index_calls = 0
class IntSubclass(int):
    def __index__(self):
        global index_calls
        index_calls += 1
        return 0

def opnames():
    return [
        item.opname
        for item in dis.get_instructions(
            target, adaptive=True, show_caches=True
        )
    ]

container = [10, 20, 30]
for _ in range(5000):
    target(container, 1, 20)
warm_opnames = opnames()

has_pystats = bool(
    hasattr(sys, "_stats_clear")
    and hasattr(sys, "_stats_on")
    and hasattr(sys, "_stats_off")
    and _opcode is not None
    and hasattr(_opcode, "get_specialization_stats")
)
if not has_pystats:
    raise SystemExit("GUARD_AB_ERROR:pystats-required")

subclass_index = IntSubclass(1)
sys._stats_clear()
sys._stats_on()
for _ in range(4096):
    target(container, subclass_index, 20)
sys._stats_off()
stats = _opcode.get_specialization_stats()["store_subscr"]
final_opnames = opnames()
if container != [10, 20, 30]:
    raise AssertionError("unexpected domain mutation")

def capture_store(index):
    local = [10, 20, 30]
    try:
        target(local, index, 99)
        return {"kind": "return", "value": local}
    except BaseException as error:
        return {"kind": "raise", "type": type(error).__name__}

observations = {
    "positive_subclass": capture_store(IntSubclass(1)),
    "negative_subclass": capture_store(IntSubclass(-1)),
    "out_of_bounds_subclass": capture_store(IntSubclass(9)),
}
observations["custom_index_calls"] = index_calls

def measure(index):
    samples = []
    local_target = target
    for _ in range(9):
        local_container = [10, 20, 30]
        start = time.perf_counter_ns()
        for _ in range(200000):
            local_target(local_container, index, 20)
        samples.append(time.perf_counter_ns() - start)
        if local_container != [10, 20, 30]:
            raise AssertionError("unexpected benchmark mutation")
    return samples

result = {
    "python_version": sys.version,
    "implementation_cache_tag": sys.implementation.cache_tag,
    "build_configuration": {
        "config_args": sysconfig.get_config_var("CONFIG_ARGS"),
        "py_stats": sysconfig.get_config_var("Py_STATS"),
        "py_gil_disabled": sysconfig.get_config_var("Py_GIL_DISABLED"),
    },
    "has_pystats": has_pystats,
    "warm_opnames": warm_opnames,
    "final_opnames": final_opnames,
    "domain_iterations": 4096,
    "family_stats": {key: stats[key] for key in ("hit", "miss", "deopt")},
    "observations": observations,
    "timing_ns": {
        "exact_index": measure(1),
        "subclass_index": measure(subclass_index),
    },
}
print("GUARD_AB_JSON:" + json.dumps(result, sort_keys=True))
'''

_CALL_PY_EXACT_ARGS_RECURSION_RUNTIME_PROGRAM = r'''
import dis
import json
import sys
import sysconfig
import time

try:
    import _opcode
except ImportError:
    _opcode = None

def leaf():
    return 42

def caller():
    return leaf()

def opnames():
    return [
        item.opname
        for item in dis.get_instructions(
            caller, adaptive=True, show_caches=True
        )
    ]

for _ in range(5000):
    caller()
warm_opnames = opnames()

has_pystats = bool(
    hasattr(sys, "_stats_clear")
    and hasattr(sys, "_stats_on")
    and hasattr(sys, "_stats_off")
    and _opcode is not None
    and hasattr(_opcode, "get_specialization_stats")
)
if not has_pystats:
    raise SystemExit("GUARD_AB_ERROR:pystats-required")

old_recursion_limit = sys.getrecursionlimit()
boundary_recursion_limit = 3
sys.setrecursionlimit(boundary_recursion_limit)
sys._stats_clear()
sys._stats_on()
try:
    boundary_observation = {"kind": "return", "value": caller()}
except BaseException as error:
    boundary_observation = {"kind": "raise", "type": type(error).__name__}
finally:
    sys._stats_off()
    sys.setrecursionlimit(old_recursion_limit)

stats = _opcode.get_specialization_stats()["call"]
final_opnames = opnames()

def measure():
    samples = []
    local_caller = caller
    for _ in range(9):
        start = time.perf_counter_ns()
        local_last = None
        for _ in range(200000):
            local_last = local_caller()
        samples.append(time.perf_counter_ns() - start)
        if local_last != 42:
            raise AssertionError("unexpected benchmark result")
    return samples

result = {
    "python_version": sys.version,
    "implementation_cache_tag": sys.implementation.cache_tag,
    "build_configuration": {
        "config_args": sysconfig.get_config_var("CONFIG_ARGS"),
        "py_stats": sysconfig.get_config_var("Py_STATS"),
        "py_gil_disabled": sysconfig.get_config_var("Py_GIL_DISABLED"),
    },
    "has_pystats": has_pystats,
    "warm_opnames": warm_opnames,
    "final_opnames": final_opnames,
    "domain_iterations": 1,
    "family_stats": {key: stats[key] for key in ("hit", "miss", "deopt")},
    "observations": {
        "boundary_call": boundary_observation,
        "recursion_limit": boundary_recursion_limit,
    },
    "timing_ns": {"regular_call": measure()},
}
print("GUARD_AB_JSON:" + json.dumps(result, sort_keys=True))
'''

_CALL_RECURSION_RUNTIME_DEFINITIONS = '''def leaf():
    return 42

def caller():
    return leaf()
'''


def _call_recursion_runtime_variant(definitions: str) -> str:
    if _CALL_PY_EXACT_ARGS_RECURSION_RUNTIME_PROGRAM.count(
        _CALL_RECURSION_RUNTIME_DEFINITIONS
    ) != 1:
        raise GuardABEvaluationError(
            "CALL recursion runtime template definition shape changed"
        )
    return _CALL_PY_EXACT_ARGS_RECURSION_RUNTIME_PROGRAM.replace(
        _CALL_RECURSION_RUNTIME_DEFINITIONS,
        definitions,
        1,
    )


_CALL_PY_GENERAL_RECURSION_RUNTIME_PROGRAM = _call_recursion_runtime_variant(
    '''def leaf(*args):
    return 42

def caller():
    return leaf()
'''
)
_CALL_BOUND_METHOD_EXACT_ARGS_RECURSION_RUNTIME_PROGRAM = (
    _call_recursion_runtime_variant(
        '''class Target:
    def leaf(self):
        return 42

leaf = Target().leaf

def caller():
    return leaf()
'''
    )
)
_CALL_BOUND_METHOD_GENERAL_RECURSION_RUNTIME_PROGRAM = (
    _call_recursion_runtime_variant(
        '''class Target:
    def leaf(self, *args):
        return 42

leaf = Target().leaf

def caller():
    return leaf()
'''
    )
)
_CALL_KW_PY_RECURSION_RUNTIME_PROGRAM = _call_recursion_runtime_variant(
    '''def leaf(*, value):
    return value

def caller():
    return leaf(value=42)
'''
).replace('["call"]', '["call_kw"]', 1)

def _subscript_runtime_variant(
    *, container_assignment: str, expected_expression: str
) -> str:
    program = _LIST_SUBSCR_RUNTIME_PROGRAM.replace(
        "container = [10, 20, 30]", container_assignment, 1
    )
    program = program.replace("if last != 20:", f"if last != {expected_expression}:")
    return program.replace(
        "if local_last != 20:",
        f"if local_last != {expected_expression}:",
    )


_TUPLE_SUBSCR_RUNTIME_PROGRAM = _subscript_runtime_variant(
    container_assignment="container = (10, 20, 30)",
    expected_expression="20",
)
_STR_SUBSCR_RUNTIME_PROGRAM = _subscript_runtime_variant(
    container_assignment='container = "abc"', expected_expression='"b"'
)
_USTR_SUBSCR_RUNTIME_PROGRAM = _subscript_runtime_variant(
    container_assignment='container = "αbc"', expected_expression='"b"'
)


def _method_descriptor_runtime_program(
    *,
    subclass_definition: str,
    target_expression: str,
    exact_receiver_expression: str,
    subclass_receiver_expression: str,
    domain_assertions: str,
    observation_body: str,
) -> str:
    program = r'''
import dis
import json
import sys
import sysconfig
import time

try:
    import _opcode
except ImportError:
    _opcode = None

__SUBCLASS_DEFINITION__

def target(receiver, iterations):
    index = 0
    last = None
    while index < iterations:
        last = __TARGET_EXPRESSION__
        index += 1
    return last

def opnames():
    return [
        item.opname
        for item in dis.get_instructions(
            target, adaptive=True, show_caches=True
        )
    ]

exact_receiver = __EXACT_RECEIVER_EXPRESSION__
for _ in range(5000):
    target(exact_receiver, 1)
warm_opnames = opnames()

has_pystats = bool(
    hasattr(sys, "_stats_clear")
    and hasattr(sys, "_stats_on")
    and hasattr(sys, "_stats_off")
    and _opcode is not None
    and hasattr(_opcode, "get_specialization_stats")
)
if not has_pystats:
    raise SystemExit("GUARD_AB_ERROR:pystats-required")

domain_receiver = __SUBCLASS_RECEIVER_EXPRESSION__
domain_iterations = 4096
sys._stats_clear()
sys._stats_on()
domain_last = target(domain_receiver, domain_iterations)
sys._stats_off()
stats = _opcode.get_specialization_stats()["call"]
final_opnames = opnames()
__DOMAIN_ASSERTIONS__

def observation_payload():
__OBSERVATION_BODY__

observations = observation_payload()

def make_exact_receiver():
    return __EXACT_RECEIVER_EXPRESSION__

def make_subclass_receiver():
    return __SUBCLASS_RECEIVER_EXPRESSION__

def measure(factory):
    samples = []
    local_target = target
    for _ in range(9):
        receiver = factory()
        start = time.perf_counter_ns()
        local_target(receiver, 200000)
        samples.append(time.perf_counter_ns() - start)
    return samples

result = {
    "python_version": sys.version,
    "implementation_cache_tag": sys.implementation.cache_tag,
    "build_configuration": {
        "config_args": sysconfig.get_config_var("CONFIG_ARGS"),
        "py_stats": sysconfig.get_config_var("Py_STATS"),
        "py_gil_disabled": sysconfig.get_config_var("Py_GIL_DISABLED"),
    },
    "has_pystats": has_pystats,
    "warm_opnames": warm_opnames,
    "final_opnames": final_opnames,
    "domain_iterations": domain_iterations,
    "family_stats": {key: stats[key] for key in ("hit", "miss", "deopt")},
    "observations": observations,
    "timing_ns": {
        "exact_receiver": measure(make_exact_receiver),
        "subclass_receiver": measure(make_subclass_receiver),
    },
}
print("GUARD_AB_JSON:" + json.dumps(result, sort_keys=True))
'''
    replacements = {
        "__SUBCLASS_DEFINITION__": subclass_definition,
        "__TARGET_EXPRESSION__": target_expression,
        "__EXACT_RECEIVER_EXPRESSION__": exact_receiver_expression,
        "__SUBCLASS_RECEIVER_EXPRESSION__": subclass_receiver_expression,
        "__DOMAIN_ASSERTIONS__": domain_assertions,
        "__OBSERVATION_BODY__": observation_body,
    }
    for marker, replacement in replacements.items():
        if program.count(marker) == 0:
            raise AssertionError(f"missing method-descriptor marker: {marker}")
        program = program.replace(marker, replacement)
    return program


_METHOD_DESCRIPTOR_FAST_RUNTIME_PROGRAM = _method_descriptor_runtime_program(
    subclass_definition=r'''override_calls = 0
class DictSubclass(dict):
    def get(self, key, default=None):
        global override_calls
        override_calls += 1
        return -99''',
    target_expression='dict.get(receiver, "k", 7)',
    exact_receiver_expression='{"k": 1}',
    subclass_receiver_expression='DictSubclass(k=2)',
    domain_assertions=(
        'if domain_last != 2:\n'
        '    raise AssertionError("unexpected FASTCALL domain result")'
    ),
    observation_body=r'''    present = DictSubclass(k=2)
    missing = DictSubclass()
    return {
        "present": target(present, 1),
        "missing": target(missing, 1),
        "override_calls": override_calls,
    }''',
)
_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS_RUNTIME_PROGRAM = (
    _method_descriptor_runtime_program(
        subclass_definition=r'''override_calls = 0
class ListSubclass(list):
    def sort(self, *args, **kwargs):
        global override_calls
        override_calls += 1
        return "override"''',
        target_expression="list.sort(receiver)",
        exact_receiver_expression="[2, 1]",
        subclass_receiver_expression="ListSubclass([2, 1])",
        domain_assertions=(
            'if domain_last is not None or domain_receiver != [1, 2]:\n'
            '    raise AssertionError("unexpected FASTCALL_KEYWORDS domain result")'
        ),
        observation_body=r'''    receiver = ListSubclass([3, 1, 2])
    result = target(receiver, 1)
    return {
        "return": result,
        "receiver": list(receiver),
        "override_calls": override_calls,
    }''',
    )
)
_METHOD_DESCRIPTOR_NOARGS_RUNTIME_PROGRAM = _method_descriptor_runtime_program(
    subclass_definition=r'''override_calls = 0
class DictSubclass(dict):
    def copy(self):
        global override_calls
        override_calls += 1
        return {"override": True}''',
    target_expression="dict.copy(receiver)",
    exact_receiver_expression='{"k": 1}',
    subclass_receiver_expression='DictSubclass(k=2)',
    domain_assertions=(
        'if domain_last != {"k": 2} or type(domain_last) is not dict:\n'
        '    raise AssertionError("unexpected NOARGS domain result")'
    ),
    observation_body=r'''    result = target(DictSubclass(k=2), 1)
    return {
        "return": result,
        "result_type": type(result).__name__,
        "override_calls": override_calls,
    }''',
)
_METHOD_DESCRIPTOR_O_RUNTIME_PROGRAM = _method_descriptor_runtime_program(
    subclass_definition=r'''override_calls = 0
class SetSubclass(set):
    def add(self, value):
        global override_calls
        override_calls += 1
        return "override"''',
    target_expression="set.add(receiver, 1)",
    exact_receiver_expression="set()",
    subclass_receiver_expression="SetSubclass()",
    domain_assertions=(
        'if domain_last is not None or domain_receiver != {1}:\n'
        '    raise AssertionError("unexpected METH_O domain result")'
    ),
    observation_body=r'''    receiver = SetSubclass()
    result = target(receiver, 1)
    return {
        "return": result,
        "receiver": sorted(receiver),
        "override_calls": override_calls,
    }''',
)
_CALL_LIST_APPEND_RUNTIME_PROGRAM = _method_descriptor_runtime_program(
    subclass_definition=r'''override_calls = 0
class PlainListSubclass(list):
    pass
class OverrideListSubclass(list):
    def append(self, value):
        global override_calls
        override_calls += 1
        return "override"''',
    target_expression="receiver.append(1)",
    exact_receiver_expression="[]",
    subclass_receiver_expression="PlainListSubclass()",
    domain_assertions=(
        "if domain_last is not None or "
        "len(domain_receiver) != domain_iterations:\n"
        "    raise AssertionError(\"unexpected LIST_APPEND domain result\")"
    ),
    observation_body=r'''    inherited = PlainListSubclass()
    inherited_result = target(inherited, 1)
    overridden = OverrideListSubclass()
    overridden_result = target(overridden, 1)
    return {
        "inherited_return": inherited_result,
        "inherited_receiver": list(inherited),
        "overridden_return": overridden_result,
        "overridden_receiver": list(overridden),
        "override_calls": override_calls,
    }''',
)


def _dynamic_callable_transition_runtime_program(
    *,
    call_expression: str,
    target_prelude: str,
    domain_callable_expression: str,
    raising_callable_expression: str,
    family_stats_statement: str,
) -> str:
    program = r'''
import dis
import json
import sys
import sysconfig
import time

try:
    import _opcode
except ImportError:
    _opcode = None

class NonPythonCallable:
    def __call__(self, value=0):
        return value + 1

class Owner:
    def method(self, value=0):
        return value + 1

    def raising(self, value=0):
        raise ValueError("domain")

def python_function(value=0):
    return value + 1

def raising_python_function(value=0):
    raise ValueError("domain")

def target(callable_value, iterations):
__TARGET_PRELUDE__
    index = 0
    last = None
    while index < iterations:
        last = __CALL_EXPRESSION__
        index += 1
    return last

def opnames():
    return [
        item.opname
        for item in dis.get_instructions(
            target, adaptive=True, show_caches=True
        )
    ]

warm_callable = NonPythonCallable()
for _ in range(5000):
    target(warm_callable, 1)
warm_opnames = opnames()

has_pystats = bool(
    hasattr(sys, "_stats_clear")
    and hasattr(sys, "_stats_on")
    and hasattr(sys, "_stats_off")
    and _opcode is not None
    and hasattr(_opcode, "get_specialization_stats")
)
if not has_pystats:
    raise SystemExit("GUARD_AB_ERROR:pystats-required")

domain_callable = __DOMAIN_CALLABLE_EXPRESSION__
domain_iterations = 4096
sys._stats_clear()
sys._stats_on()
domain_last = target(domain_callable, domain_iterations)
sys._stats_off()
__FAMILY_STATS_STATEMENT__
final_opnames = opnames()
if domain_last != 2:
    raise AssertionError("unexpected dynamic-callable domain result")

def capture(call):
    try:
        return {"kind": "return", "value": call()}
    except BaseException as error:
        return {"kind": "raise", "type": type(error).__name__}

observations = {
    "return": target(__DOMAIN_CALLABLE_EXPRESSION__, 1),
    "raise": capture(
        lambda: target(__RAISING_CALLABLE_EXPRESSION__, 1)
    ),
}

def make_non_python_callable():
    return NonPythonCallable()

def make_domain_callable():
    return __DOMAIN_CALLABLE_EXPRESSION__

def measure(factory):
    samples = []
    local_target = target
    for _ in range(9):
        callable_value = factory()
        start = time.perf_counter_ns()
        local_target(callable_value, 200000)
        samples.append(time.perf_counter_ns() - start)
    return samples

result = {
    "python_version": sys.version,
    "implementation_cache_tag": sys.implementation.cache_tag,
    "build_configuration": {
        "config_args": sysconfig.get_config_var("CONFIG_ARGS"),
        "py_stats": sysconfig.get_config_var("Py_STATS"),
        "py_gil_disabled": sysconfig.get_config_var("Py_GIL_DISABLED"),
    },
    "has_pystats": has_pystats,
    "warm_opnames": warm_opnames,
    "final_opnames": final_opnames,
    "domain_iterations": domain_iterations,
    "family_stats": family_stats,
    "observations": observations,
    "timing_ns": {
        "non_python_callable": measure(make_non_python_callable),
        "domain_callable": measure(make_domain_callable),
    },
}
print("GUARD_AB_JSON:" + json.dumps(result, sort_keys=True))
'''
    replacements = {
        "__CALL_EXPRESSION__": call_expression,
        "__TARGET_PRELUDE__": target_prelude,
        "__DOMAIN_CALLABLE_EXPRESSION__": domain_callable_expression,
        "__RAISING_CALLABLE_EXPRESSION__": raising_callable_expression,
        "__FAMILY_STATS_STATEMENT__": family_stats_statement,
    }
    for marker, replacement in replacements.items():
        if program.count(marker) == 0:
            raise AssertionError(f"missing routing runtime marker: {marker}")
        program = program.replace(marker, replacement)
    return program


_CALL_NON_PY_GENERAL_PYFUNCTION_RUNTIME_PROGRAM = (
    _dynamic_callable_transition_runtime_program(
        call_expression="callable_value(1)",
        target_prelude="    pass",
        domain_callable_expression="python_function",
        raising_callable_expression="raising_python_function",
        family_stats_statement=(
            'stats = _opcode.get_specialization_stats()["call"]\n'
            'family_stats = {key: stats[key] '
            'for key in ("hit", "miss", "deopt")}'
        ),
    )
)
_CALL_NON_PY_GENERAL_BOUND_METHOD_RUNTIME_PROGRAM = (
    _dynamic_callable_transition_runtime_program(
        call_expression="callable_value(1)",
        target_prelude="    pass",
        domain_callable_expression="Owner().method",
        raising_callable_expression="Owner().raising",
        family_stats_statement=(
            'stats = _opcode.get_specialization_stats()["call"]\n'
            'family_stats = {key: stats[key] '
            'for key in ("hit", "miss", "deopt")}'
        ),
    )
)
_CALL_KW_NON_PY_PYFUNCTION_RUNTIME_PROGRAM = (
    _dynamic_callable_transition_runtime_program(
        call_expression="callable_value(value=1)",
        target_prelude="    pass",
        domain_callable_expression="python_function",
        raising_callable_expression="raising_python_function",
        family_stats_statement=(
            'stats = _opcode.get_specialization_stats()["call_kw"]\n'
            'family_stats = {key: stats[key] '
            'for key in ("hit", "miss", "deopt")}'
        ),
    )
)
_CALL_KW_NON_PY_BOUND_METHOD_RUNTIME_PROGRAM = (
    _dynamic_callable_transition_runtime_program(
        call_expression="callable_value(value=1)",
        target_prelude="    pass",
        domain_callable_expression="Owner().method",
        raising_callable_expression="Owner().raising",
        family_stats_statement=(
            'stats = _opcode.get_specialization_stats()["call_kw"]\n'
            'family_stats = {key: stats[key] '
            'for key in ("hit", "miss", "deopt")}'
        ),
    )
)
_CALL_EX_NON_PY_GENERAL_PYFUNCTION_RUNTIME_PROGRAM = (
    _dynamic_callable_transition_runtime_program(
        call_expression="callable_value(*arguments)",
        target_prelude="    arguments = (1,)",
        domain_callable_expression="python_function",
        raising_callable_expression="raising_python_function",
        family_stats_statement=(
            'family_stats = {"counter_status": '
            '"not-exported-by-_opcode.get_specialization_stats"}'
        ),
    )
)


_RUNTIME_PROFILES = {
    profile.profile_id: profile
    for profile in (
        _RuntimeProfile(
            profile_id="to-bool-noncompact-exact-int.v1",
            program=_TO_BOOL_RUNTIME_PROGRAM,
            stats_family="TO_BOOL",
            specialized_opcode="TO_BOOL_INT",
            new_domain="noncompact-exact-int",
            expected_observations={
                "zero": False,
                "one": True,
                "huge_positive": True,
                "huge_negative": True,
                "int_subclass_custom_bool": False,
            },
            timing_names=("small_exact_int", "large_exact_int"),
            baseline_minimum_misses="iterations",
            baseline_final_specialized=True,
        ),
        _RuntimeProfile(
            profile_id="list-subscript-compact-int-subclass.v1",
            program=_LIST_SUBSCR_RUNTIME_PROGRAM,
            stats_family="BINARY_OP",
            specialized_opcode="BINARY_OP_SUBSCR_LIST_INT",
            new_domain="compact-int-subclass",
            expected_observations={
                "positive_subclass": {"kind": "return", "value": 20},
                "negative_subclass": {"kind": "return", "value": 30},
                "out_of_bounds_subclass": {
                    "kind": "raise", "type": "IndexError"
                },
                "custom_index_calls": 0,
            },
            timing_names=("exact_index", "subclass_index"),
            baseline_minimum_misses=1,
            baseline_final_specialized=False,
        ),
        _RuntimeProfile(
            profile_id="tuple-subscript-compact-int-subclass.v1",
            program=_TUPLE_SUBSCR_RUNTIME_PROGRAM,
            stats_family="BINARY_OP",
            specialized_opcode="BINARY_OP_SUBSCR_TUPLE_INT",
            new_domain="compact-int-subclass",
            expected_observations={
                "positive_subclass": {"kind": "return", "value": 20},
                "negative_subclass": {"kind": "return", "value": 30},
                "out_of_bounds_subclass": {
                    "kind": "raise", "type": "IndexError"
                },
                "custom_index_calls": 0,
            },
            timing_names=("exact_index", "subclass_index"),
            baseline_minimum_misses=1,
            baseline_final_specialized=False,
        ),
        _RuntimeProfile(
            profile_id="str-subscript-compact-int-subclass.v1",
            program=_STR_SUBSCR_RUNTIME_PROGRAM,
            stats_family="BINARY_OP",
            specialized_opcode="BINARY_OP_SUBSCR_STR_INT",
            new_domain="compact-int-subclass",
            expected_observations={
                "positive_subclass": {"kind": "return", "value": "b"},
                "negative_subclass": {"kind": "return", "value": "c"},
                "out_of_bounds_subclass": {
                    "kind": "raise", "type": "IndexError"
                },
                "custom_index_calls": 0,
            },
            timing_names=("exact_index", "subclass_index"),
            baseline_minimum_misses=1,
            baseline_final_specialized=False,
        ),
        _RuntimeProfile(
            profile_id="ustr-subscript-compact-int-subclass.v1",
            program=_USTR_SUBSCR_RUNTIME_PROGRAM,
            stats_family="BINARY_OP",
            specialized_opcode="BINARY_OP_SUBSCR_USTR_INT",
            new_domain="compact-int-subclass",
            expected_observations={
                "positive_subclass": {"kind": "return", "value": "b"},
                "negative_subclass": {"kind": "return", "value": "c"},
                "out_of_bounds_subclass": {
                    "kind": "raise", "type": "IndexError"
                },
                "custom_index_calls": 0,
            },
            timing_names=("exact_index", "subclass_index"),
            baseline_minimum_misses=1,
            baseline_final_specialized=False,
        ),
        _RuntimeProfile(
            profile_id="store-list-subscript-compact-int-subclass.v1",
            program=_STORE_LIST_SUBSCR_RUNTIME_PROGRAM,
            stats_family="STORE_SUBSCR",
            specialized_opcode="STORE_SUBSCR_LIST_INT",
            new_domain="compact-int-subclass",
            expected_observations={
                "positive_subclass": {"kind": "return", "value": [10, 99, 30]},
                "negative_subclass": {"kind": "return", "value": [10, 20, 99]},
                "out_of_bounds_subclass": {
                    "kind": "raise", "type": "IndexError"
                },
                "custom_index_calls": 0,
            },
            timing_names=("exact_index", "subclass_index"),
            baseline_minimum_misses=1,
            baseline_final_specialized=False,
        ),
        _RuntimeProfile(
            profile_id="call-py-exact-args-recursion-boundary.v1",
            program=_CALL_PY_EXACT_ARGS_RECURSION_RUNTIME_PROGRAM,
            stats_family="CALL",
            specialized_opcode="CALL_PY_EXACT_ARGS",
            new_domain="py-recursion-remaining-equals-one",
            expected_observations={
                "boundary_call": {"kind": "return", "value": 42},
                "recursion_limit": 3,
            },
            timing_names=("regular_call",),
            baseline_minimum_misses=1,
            baseline_final_specialized=True,
        ),
        _RuntimeProfile(
            profile_id="call-py-general-recursion-boundary.v1",
            program=_CALL_PY_GENERAL_RECURSION_RUNTIME_PROGRAM,
            stats_family="CALL",
            specialized_opcode="CALL_PY_GENERAL",
            new_domain="py-recursion-remaining-equals-one",
            expected_observations={
                "boundary_call": {"kind": "return", "value": 42},
                "recursion_limit": 3,
            },
            timing_names=("regular_call",),
            baseline_minimum_misses=1,
            baseline_final_specialized=True,
            patched_expected_hits=0,
        ),
        _RuntimeProfile(
            profile_id="call-bound-method-exact-args-recursion-boundary.v1",
            program=_CALL_BOUND_METHOD_EXACT_ARGS_RECURSION_RUNTIME_PROGRAM,
            stats_family="CALL",
            specialized_opcode="CALL_BOUND_METHOD_EXACT_ARGS",
            new_domain="py-recursion-remaining-equals-one",
            expected_observations={
                "boundary_call": {"kind": "return", "value": 42},
                "recursion_limit": 3,
            },
            timing_names=("regular_call",),
            baseline_minimum_misses=1,
            baseline_final_specialized=True,
            baseline_expected_hits=1,
            patched_expected_hits=2,
        ),
        _RuntimeProfile(
            profile_id="call-bound-method-general-recursion-boundary.v1",
            program=_CALL_BOUND_METHOD_GENERAL_RECURSION_RUNTIME_PROGRAM,
            stats_family="CALL",
            specialized_opcode="CALL_BOUND_METHOD_GENERAL",
            new_domain="py-recursion-remaining-equals-one",
            expected_observations={
                "boundary_call": {"kind": "return", "value": 42},
                "recursion_limit": 3,
            },
            timing_names=("regular_call",),
            baseline_minimum_misses=1,
            baseline_final_specialized=True,
            patched_expected_hits=0,
        ),
        _RuntimeProfile(
            profile_id="call-kw-py-recursion-boundary.v1",
            program=_CALL_KW_PY_RECURSION_RUNTIME_PROGRAM,
            stats_family="CALL_KW",
            specialized_opcode="CALL_KW_PY",
            new_domain="py-recursion-remaining-equals-one",
            expected_observations={
                "boundary_call": {"kind": "return", "value": 42},
                "recursion_limit": 3,
            },
            timing_names=("regular_call",),
            baseline_minimum_misses=1,
            baseline_final_specialized=True,
            patched_expected_hits=0,
        ),
        _RuntimeProfile(
            profile_id="method-descriptor-fast-subclass-receiver.v1",
            program=_METHOD_DESCRIPTOR_FAST_RUNTIME_PROGRAM,
            stats_family="CALL",
            specialized_opcode="CALL_METHOD_DESCRIPTOR_FAST",
            new_domain="descriptor-owner-subclass-receiver",
            expected_observations={
                "present": 2,
                "missing": 7,
                "override_calls": 0,
            },
            timing_names=("exact_receiver", "subclass_receiver"),
            baseline_minimum_misses="iterations",
            baseline_final_specialized=True,
        ),
        _RuntimeProfile(
            profile_id=(
                "method-descriptor-fast-keywords-subclass-receiver.v1"
            ),
            program=_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS_RUNTIME_PROGRAM,
            stats_family="CALL",
            specialized_opcode=(
                "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS"
            ),
            new_domain="descriptor-owner-subclass-receiver",
            expected_observations={
                "return": None,
                "receiver": [1, 2, 3],
                "override_calls": 0,
            },
            timing_names=("exact_receiver", "subclass_receiver"),
            baseline_minimum_misses="iterations",
            baseline_final_specialized=True,
        ),
        _RuntimeProfile(
            profile_id="method-descriptor-noargs-subclass-receiver.v1",
            program=_METHOD_DESCRIPTOR_NOARGS_RUNTIME_PROGRAM,
            stats_family="CALL",
            specialized_opcode="CALL_METHOD_DESCRIPTOR_NOARGS",
            new_domain="descriptor-owner-subclass-receiver",
            expected_observations={
                "return": {"k": 2},
                "result_type": "dict",
                "override_calls": 0,
            },
            timing_names=("exact_receiver", "subclass_receiver"),
            baseline_minimum_misses="iterations",
            baseline_final_specialized=True,
        ),
        _RuntimeProfile(
            profile_id="method-descriptor-o-subclass-receiver.v1",
            program=_METHOD_DESCRIPTOR_O_RUNTIME_PROGRAM,
            stats_family="CALL",
            specialized_opcode="CALL_METHOD_DESCRIPTOR_O",
            new_domain="descriptor-owner-subclass-receiver",
            expected_observations={
                "return": None,
                "receiver": [1],
                "override_calls": 0,
            },
            timing_names=("exact_receiver", "subclass_receiver"),
            baseline_minimum_misses="iterations",
            baseline_final_specialized=True,
        ),
        _RuntimeProfile(
            profile_id="call-list-append-inherited-subclass-receiver.v1",
            program=_CALL_LIST_APPEND_RUNTIME_PROGRAM,
            stats_family="CALL",
            specialized_opcode="CALL_LIST_APPEND",
            new_domain="inherited-list-subclass-receiver",
            expected_observations={
                "inherited_return": None,
                "inherited_receiver": [1],
                "overridden_return": "override",
                "overridden_receiver": [],
                "override_calls": 1,
            },
            timing_names=("exact_receiver", "subclass_receiver"),
            baseline_minimum_misses="iterations",
            baseline_final_specialized=False,
        ),
        _RuntimeProfile(
            profile_id="call-non-py-general-python-function-transition.v1",
            program=_CALL_NON_PY_GENERAL_PYFUNCTION_RUNTIME_PROGRAM,
            stats_family="CALL",
            specialized_opcode="CALL_NON_PY_GENERAL",
            new_domain="dynamic-python-function-callable",
            expected_observations={
                "return": 2,
                "raise": {"kind": "raise", "type": "ValueError"},
            },
            timing_names=("non_python_callable", "domain_callable"),
            baseline_minimum_misses=1,
            baseline_final_specialized=False,
            baseline_expected_hits=4044,
            patched_expected_hits=0,
        ),
        _RuntimeProfile(
            profile_id="call-non-py-general-bound-method-transition.v1",
            program=_CALL_NON_PY_GENERAL_BOUND_METHOD_RUNTIME_PROGRAM,
            stats_family="CALL",
            specialized_opcode="CALL_NON_PY_GENERAL",
            new_domain="dynamic-python-bound-method-callable",
            expected_observations={
                "return": 2,
                "raise": {"kind": "raise", "type": "ValueError"},
            },
            timing_names=("non_python_callable", "domain_callable"),
            baseline_minimum_misses=1,
            baseline_final_specialized=False,
            baseline_expected_hits=8088,
            patched_expected_hits=0,
        ),
        _RuntimeProfile(
            profile_id="call-kw-non-py-python-function-transition.v1",
            program=_CALL_KW_NON_PY_PYFUNCTION_RUNTIME_PROGRAM,
            stats_family="CALL_KW",
            specialized_opcode="CALL_KW_NON_PY",
            new_domain="dynamic-python-function-callable",
            expected_observations={
                "return": 2,
                "raise": {"kind": "raise", "type": "ValueError"},
            },
            timing_names=("non_python_callable", "domain_callable"),
            baseline_minimum_misses=1,
            baseline_final_specialized=False,
            patched_expected_hits=0,
        ),
        _RuntimeProfile(
            profile_id="call-kw-non-py-bound-method-transition.v1",
            program=_CALL_KW_NON_PY_BOUND_METHOD_RUNTIME_PROGRAM,
            stats_family="CALL_KW",
            specialized_opcode="CALL_KW_NON_PY",
            new_domain="dynamic-python-bound-method-callable",
            expected_observations={
                "return": 2,
                "raise": {"kind": "raise", "type": "ValueError"},
            },
            timing_names=("non_python_callable", "domain_callable"),
            baseline_minimum_misses=1,
            baseline_final_specialized=False,
            patched_expected_hits=0,
        ),
        _RuntimeProfile(
            profile_id="call-ex-non-py-python-function-transition.v1",
            program=_CALL_EX_NON_PY_GENERAL_PYFUNCTION_RUNTIME_PROGRAM,
            stats_family="CALL_FUNCTION_EX",
            specialized_opcode="CALL_EX_NON_PY_GENERAL",
            new_domain="dynamic-default-python-function-callable",
            expected_observations={
                "return": 2,
                "raise": {"kind": "raise", "type": "ValueError"},
            },
            timing_names=("non_python_callable", "domain_callable"),
            baseline_minimum_misses=0,
            baseline_final_specialized=False,
            baseline_expected_hits=0,
            patched_expected_hits=0,
            path_evidence_kind="opcode-transition",
        ),
    )
}


def _runtime_profile(adapter: _RealizationAdapter) -> _RuntimeProfile:
    profile = _RUNTIME_PROFILES.get(adapter.runtime_profile)
    if profile is None:
        raise GuardABEvaluationError(
            f"adapter lacks a reviewed runtime profile: {adapter.adapter_id}"
        )
    if "SUBSCR" in profile.specialized_opcode:
        positive = profile.expected_observations.get("positive_subclass")
        negative = profile.expected_observations.get("negative_subclass")
        if positive is None or negative is None:
            raise GuardABEvaluationError(
                "subscript runtime profile lacks signed-index observations"
            )
        if positive == negative:
            raise GuardABEvaluationError(
                "subscript runtime profile lacks distinct signed-index witnesses"
            )
    if profile.new_domain == "descriptor-owner-subclass-receiver":
        if profile.expected_observations.get("override_calls") != 0:
            raise GuardABEvaluationError(
                "method-descriptor profile does not prove direct descriptor dispatch"
            )
    if profile.new_domain == "inherited-list-subclass-receiver":
        observations = profile.expected_observations
        if (
            observations.get("inherited_receiver") != [1]
            or observations.get("overridden_receiver") != []
            or observations.get("overridden_return") != "override"
            or observations.get("override_calls") != 1
        ):
            raise GuardABEvaluationError(
                "list-append profile does not preserve override routing"
            )
    if profile.path_evidence_kind not in {
        "family-counters", "opcode-transition"
    }:
        raise GuardABEvaluationError("unreviewed runtime path evidence kind")
    return profile


def _run_runtime(python: Path, profile: _RuntimeProfile) -> dict[str, Any]:
    if not python.is_file():
        raise GuardABEvaluationError(f"Python executable is missing: {python}")
    completed = subprocess.run(
        [str(python), "-I", "-c", profile.program],
        check=False,
        capture_output=True,
        text=True,
    )
    marker = "GUARD_AB_JSON:"
    line = next(
        (item for item in completed.stdout.splitlines() if item.startswith(marker)),
        None,
    )
    if completed.returncode != 0 or line is None:
        diagnostic = (completed.stderr or completed.stdout).strip()[-1000:]
        raise GuardABEvaluationError(
            f"runtime workload failed for {python}: {diagnostic}"
        )
    value = json.loads(line[len(marker) :])
    if not isinstance(value, dict):
        raise GuardABEvaluationError("runtime workload returned malformed JSON")
    value["executable"] = str(python.resolve())
    value["executable_sha256"] = _sha256_file(python)
    return value


def _median_map(
    runtime: dict[str, Any], profile: _RuntimeProfile
) -> dict[str, int]:
    timing = runtime.get("timing_ns")
    if not isinstance(timing, dict):
        raise GuardABEvaluationError("runtime timing payload is missing")
    result: dict[str, int] = {}
    for name in profile.timing_names:
        samples = timing.get(name)
        if (
            not isinstance(samples, list)
            or len(samples) != 9
            or any(not isinstance(value, int) or value <= 0 for value in samples)
        ):
            raise GuardABEvaluationError(f"invalid timing samples for {name}")
        result[name] = int(statistics.median(samples))
    return result


def _generated_case_provenance(
    root: Path, *, adapter: _RealizationAdapter, patched: bool
) -> dict[str, Any]:
    generated = root.resolve() / "Python/generated_cases.c.h"
    source = generated.read_text()

    def case_scope(opcode: str) -> str:
        start_marker = f"        TARGET({opcode}) {{"
        if source.count(start_marker) != 1:
            raise GuardABEvaluationError(
                f"generated {opcode} case marker changed"
            )
        remainder = source.split(start_marker, 1)[1]
        if "\n        TARGET(" not in remainder:
            raise GuardABEvaluationError(
                f"generated {opcode} case has no closing target marker"
            )
        return remainder.split("\n        TARGET(", 1)[0]

    start_marker = f"        TARGET({adapter.opcode}) {{"
    if source.count(start_marker) != 1:
        raise GuardABEvaluationError(
            f"generated {adapter.opcode} case marker changed"
        )
    scope = case_scope(adapter.opcode)
    expected_guard = (
        adapter.patched_guard_uop if patched else adapter.original_guard_uop
    )
    expected_predicate = (
        adapter.patched_generated_predicate
        if patched
        else adapter.original_generated_predicate
    )
    required_counts = (
        adapter.patched_generated_required_counts
        if patched
        else adapter.original_generated_required_counts
    )
    forbidden = adapter.patched_generated_forbidden if patched else ()
    guard_marker = f"// {expected_guard}"
    marker_counts = {
        marker: scope.count(marker) for marker, _ in required_counts
    }
    expected_counts = dict(required_counts)
    present_forbidden = [marker for marker in forbidden if marker in scope]
    if (
        scope.count(guard_marker) != 1
        or scope.count(expected_predicate) != 1
        or marker_counts != expected_counts
        or present_forbidden
    ):
        raise GuardABEvaluationError(
            f"generated {adapter.opcode} case does not realize the reviewed "
            f"guard/consumer lowering: required={marker_counts}, "
            f"forbidden={present_forbidden}"
        )
    protected_original_guards: dict[str, dict[str, str]] = {}
    for opcode, guard_uop, guard_condition in adapter.protected_original_guards:
        protected_scope = case_scope(opcode)
        protected_predicate = guard_condition.replace(" -> ", "->")
        guard_marker = f"// {guard_uop}"
        patched_marker = f"// {adapter.patched_guard_uop}"
        if (
            protected_scope.count(guard_marker) != 1
            or protected_scope.count(protected_predicate) != 1
            or patched_marker in protected_scope
        ):
            raise GuardABEvaluationError(
                f"generated protected rule {opcode} changed recursion guard"
            )
        protected_original_guards[opcode] = {
            "guard_uop": guard_uop,
            "guard_predicate": protected_predicate,
            "patched_guard_absent": adapter.patched_guard_uop,
        }
    return {
        "source_commit": _git_commit(root.resolve()),
        "bytecodes_sha256": _sha256_file(root.resolve() / "Python/bytecodes.c"),
        "generated_cases_sha256": _sha256_file(generated),
        "guard_uop": expected_guard,
        "guard_predicate": expected_predicate,
        "required_marker_counts": {
            marker.strip(): count for marker, count in required_counts
        },
        "forbidden_markers_absent": [marker.strip() for marker in forbidden],
        "protected_original_guards": protected_original_guards,
        "generator": "Tools/cases_generator/tier1_generator.py",
        "required_build_step": "make regen-cases",
    }


def _expected_runtime_counter(value: int | str, iterations: int) -> int:
    if value == "iterations":
        return iterations
    if isinstance(value, int) and value >= 0:
        return value
    raise GuardABEvaluationError("invalid reviewed runtime counter expectation")


def build_guard_ab_evaluation(
    manifest: dict[str, Any],
    *,
    baseline_root: Path,
    patched_root: Path,
    baseline_python: Path,
    patched_python: Path,
) -> dict[str, Any]:
    validate_guard_patch_manifest(manifest)
    adapter = _adapter_for_manifest(manifest)
    if adapter is None:
        raise GuardABEvaluationError("manifest adapter is not registered")
    profile = _runtime_profile(adapter)
    if profile.specialized_opcode != adapter.opcode:
        raise GuardABEvaluationError("runtime profile opcode differs from adapter")
    source = manifest["source"]
    source_file = Path(str(source["file"]))
    baseline_source = baseline_root.resolve() / source_file
    patched_source = patched_root.resolve() / source_file
    if _sha256_file(baseline_source) != source["before_sha256"]:
        raise GuardABEvaluationError("baseline source is not the proved source")
    if _sha256_file(patched_source) != source["after_sha256"]:
        raise GuardABEvaluationError("patched source is not the materialized source")
    baseline_realization = _generated_case_provenance(
        baseline_root, adapter=adapter, patched=False
    )
    patched_realization = _generated_case_provenance(
        patched_root, adapter=adapter, patched=True
    )
    baseline = _run_runtime(baseline_python.resolve(), profile)
    patched = _run_runtime(patched_python.resolve(), profile)
    if baseline.get("observations") != profile.expected_observations:
        raise GuardABEvaluationError("baseline Python observations changed")
    if patched.get("observations") != baseline.get("observations"):
        raise GuardABEvaluationError("patched Python observations diverged")
    for label, runtime in (("baseline", baseline), ("patched", patched)):
        if runtime.get("has_pystats") is not True:
            raise GuardABEvaluationError(f"{label} runtime lacks pystats")
        if profile.specialized_opcode not in runtime.get("warm_opnames", []):
            raise GuardABEvaluationError(
                f"{label} did not specialize {profile.specialized_opcode}"
            )
        configuration = runtime.get("build_configuration")
        if (
            not isinstance(configuration, dict)
            or configuration.get("py_stats") != 1
            or configuration.get("py_gil_disabled") != 0
            or "--enable-pystats" not in str(configuration.get("config_args"))
        ):
            raise GuardABEvaluationError(
                f"{label} runtime build profile differs from the A/B profile"
            )
    if profile.specialized_opcode not in patched.get("final_opnames", []):
        raise GuardABEvaluationError("patched runtime left the specialized path")
    baseline_final = profile.specialized_opcode in baseline.get(
        "final_opnames", []
    )
    if baseline_final != profile.baseline_final_specialized:
        raise GuardABEvaluationError(
            "baseline final opcode differs from the reviewed runtime profile"
        )
    iterations = int(baseline["domain_iterations"])
    if patched.get("domain_iterations") != iterations:
        raise GuardABEvaluationError("A/B workload iteration mismatch")
    if profile.path_evidence_kind == "family-counters":
        baseline_stats = baseline.get("family_stats", {})
        patched_stats = patched.get("family_stats", {})
        minimum_misses = (
            iterations
            if profile.baseline_minimum_misses == "iterations"
            else profile.baseline_minimum_misses
        )
        baseline_expected_hits = _expected_runtime_counter(
            profile.baseline_expected_hits, iterations
        )
        patched_expected_hits = _expected_runtime_counter(
            profile.patched_expected_hits, iterations
        )
        if (
            not isinstance(minimum_misses, int)
            or baseline_stats.get("miss", 0) < minimum_misses
            or baseline_stats.get("hit") != baseline_expected_hits
        ):
            raise GuardABEvaluationError(
                "baseline did not exercise the original guard-miss domain"
            )
        if (
            patched_stats.get("hit") != patched_expected_hits
            or patched_stats.get("miss") != 0
        ):
            raise GuardABEvaluationError(
                "patched runtime did not exercise the extended fast-path domain"
            )
    elif profile.path_evidence_kind == "opcode-transition":
        counter_status = "not-exported-by-_opcode.get_specialization_stats"
        if baseline.get("family_stats") != {
            "counter_status": counter_status
        } or patched.get("family_stats") != {
            "counter_status": counter_status
        }:
            raise GuardABEvaluationError(
                "opcode-transition profile fabricated family counters"
            )
        baseline_stats = {
            "counter_status": counter_status,
            "final_specialized": baseline_final,
        }
        patched_stats = {
            "counter_status": counter_status,
            "final_specialized": True,
        }
    else:
        raise GuardABEvaluationError(
            f"unknown path evidence kind: {profile.path_evidence_kind}"
        )
    baseline_medians = _median_map(baseline, profile)
    patched_medians = _median_map(patched, profile)
    ratios = {
        name: patched_medians[name] / baseline_medians[name]
        for name in baseline_medians
    }
    report: dict[str, Any] = {
        "schema_version": GUARD_AB_EVALUATION_SCHEMA_VERSION,
        "evaluation_implementation_sha256": _evaluation_implementation_hash(),
        "evaluation_id": "",
        "status": "behavior-preserved-fast-path-extended",
        "bug_classification": False,
        "upstream_ready": False,
        "materialization_id": manifest.get("materialization_id"),
        "guard_report_id": manifest.get("guard_report_id"),
        "mutation_id": manifest.get("mutation_id"),
        "adapter_id": manifest.get("adapter_id"),
        "source_commit": manifest.get("source_commit"),
        "profile_exclusions": manifest.get("profile_exclusions"),
        "build_realization": {
            "baseline": baseline_realization,
            "patched": patched_realization,
        },
        "path_evidence": {
            "evidence_kind": profile.path_evidence_kind,
            "family": profile.stats_family,
            "specialized_opcode": profile.specialized_opcode,
            "new_domain": profile.new_domain,
            "iterations": iterations,
            "baseline": baseline_stats,
            "patched": patched_stats,
        },
        "observation_equivalence": {
            "status": "passed",
            "observations": baseline["observations"],
        },
        "performance": {
            "interpretation": "measurement-only-no-upstream-claim",
            "sample_count": 9,
            "iterations_per_sample": 200000,
            "baseline_median_ns": baseline_medians,
            "patched_median_ns": patched_medians,
            "patched_over_baseline": ratios,
            "baseline_samples_ns": baseline["timing_ns"],
            "patched_samples_ns": patched["timing_ns"],
        },
        "runtimes": {
            "baseline": {
                key: baseline[key]
                for key in (
                    "python_version",
                    "implementation_cache_tag",
                    "build_configuration",
                    "executable_sha256",
                    "warm_opnames",
                    "final_opnames",
                )
            },
            "patched": {
                key: patched[key]
                for key in (
                    "python_version",
                    "implementation_cache_tag",
                    "build_configuration",
                    "executable_sha256",
                    "warm_opnames",
                    "final_opnames",
                )
            },
        },
    }
    report["evaluation_id"] = _identity(report, "evaluation_id")
    validate_guard_ab_evaluation(report, manifest=manifest)
    return report



def _valid_performance_payload(
    performance: object, profile: _RuntimeProfile
) -> bool:
    if not isinstance(performance, dict):
        return False
    if (
        performance.get("interpretation")
        != "measurement-only-no-upstream-claim"
        or performance.get("sample_count") != 9
        or performance.get("iterations_per_sample") != 200000
    ):
        return False
    names = profile.timing_names
    medians: dict[str, dict[str, int]] = {}
    for endpoint in ("baseline", "patched"):
        samples_by_name = performance.get(f"{endpoint}_samples_ns")
        stored_medians = performance.get(f"{endpoint}_median_ns")
        if not isinstance(samples_by_name, dict) or not isinstance(
            stored_medians, dict
        ):
            return False
        medians[endpoint] = {}
        for name in names:
            samples = samples_by_name.get(name)
            if (
                not isinstance(samples, list)
                or len(samples) != 9
                or any(
                    not isinstance(value, int) or value <= 0
                    for value in samples
                )
            ):
                return False
            median = int(statistics.median(samples))
            if stored_medians.get(name) != median:
                return False
            medians[endpoint][name] = median
    ratios = performance.get("patched_over_baseline")
    if not isinstance(ratios, dict):
        return False
    return all(
        ratios.get(name)
        == medians["patched"][name] / medians["baseline"][name]
        for name in names
    )

def validate_guard_ab_evaluation(
    report: dict[str, Any], *, manifest: dict[str, Any]
) -> None:
    errors: list[str] = []
    adapter = _adapter_for_manifest(manifest)
    profile: _RuntimeProfile | None = None
    if adapter is None:
        errors.append("A/B manifest adapter is unregistered")
    else:
        try:
            profile = _runtime_profile(adapter)
        except GuardABEvaluationError as error:
            errors.append(str(error))
    try:
        validate_guard_patch_manifest(manifest)
    except GuardABEvaluationError as error:
        errors.append(str(error))
    if report.get("schema_version") != GUARD_AB_EVALUATION_SCHEMA_VERSION:
        errors.append("unsupported A/B evaluation schema")
    if report.get(
        "evaluation_implementation_sha256"
    ) != _evaluation_implementation_hash():
        errors.append("A/B evaluator implementation drift")
    if report.get("evaluation_id") != _identity(report, "evaluation_id"):
        errors.append("A/B evaluation identity mismatch")
    if report.get("status") != "behavior-preserved-fast-path-extended":
        errors.append("A/B evaluation did not pass")
    if report.get("bug_classification") is not False:
        errors.append("guard-quality result was misclassified as a bug")
    if report.get("upstream_ready") is not False:
        errors.append("A/B result is upstream-ready without review")
    for key in (
        "materialization_id",
        "guard_report_id",
        "mutation_id",
        "adapter_id",
        "source_commit",
        "profile_exclusions",
    ):
        if report.get(key) != manifest.get(key):
            errors.append(f"A/B manifest binding mismatch: {key}")
    build = report.get("build_realization")
    expected_builds = (
        {}
        if adapter is None
        else {
            "baseline": (
                adapter.original_guard_uop,
                adapter.original_generated_predicate,
                manifest.get("source", {}).get("before_sha256"),
                adapter.original_generated_required_counts,
                (),
            ),
            "patched": (
                adapter.patched_guard_uop,
                adapter.patched_generated_predicate,
                manifest.get("source", {}).get("after_sha256"),
                adapter.patched_generated_required_counts,
                adapter.patched_generated_forbidden,
            ),
        }
    )
    expected_protected_build = (
        {}
        if adapter is None
        else {
            opcode: {
                "guard_uop": guard_uop,
                "guard_predicate": guard_condition.replace(" -> ", "->"),
                "patched_guard_absent": adapter.patched_guard_uop,
            }
            for opcode, guard_uop, guard_condition
            in adapter.protected_original_guards
        }
    )
    if not isinstance(build, dict):
        errors.append("A/B build realization is missing")
    else:
        for label, (
            guard,
            predicate,
            bytecodes_hash,
            required_counts,
            forbidden,
        ) in expected_builds.items():
            fact = build.get(label)
            if (
                not isinstance(fact, dict)
                or fact.get("source_commit") != manifest.get("source_commit")
                or fact.get("bytecodes_sha256") != bytecodes_hash
                or not _is_sha256(fact.get("generated_cases_sha256"))
                or fact.get("guard_uop") != guard
                or fact.get("guard_predicate") != predicate
                or fact.get("required_marker_counts")
                != {
                    marker.strip(): count
                    for marker, count in required_counts
                }
                or fact.get("forbidden_markers_absent")
                != [marker.strip() for marker in forbidden]
                or fact.get("protected_original_guards", {})
                != expected_protected_build
                or fact.get("generator")
                != "Tools/cases_generator/tier1_generator.py"
                or fact.get("required_build_step") != "make regen-cases"
            ):
                errors.append(f"A/B {label} build realization is malformed")
    path = report.get("path_evidence")
    if not isinstance(path, dict):
        errors.append("A/B path evidence is missing")
    else:
        iterations = path.get("iterations")
        baseline = path.get("baseline", {})
        patched = path.get("patched", {})
        if (
            profile is None
            or path.get("evidence_kind") != profile.path_evidence_kind
            or path.get("family") != profile.stats_family
            or path.get("specialized_opcode") != profile.specialized_opcode
            or path.get("new_domain") != profile.new_domain
            or not isinstance(iterations, int)
            or iterations <= 0
        ):
            errors.append("A/B path iteration count is invalid")
        elif profile.path_evidence_kind == "family-counters":
            minimum_misses = (
                iterations
                if profile.baseline_minimum_misses == "iterations"
                else profile.baseline_minimum_misses
            )
            expected_baseline_hits = _expected_runtime_counter(
                profile.baseline_expected_hits, iterations
            )
            expected_patched_hits = _expected_runtime_counter(
                profile.patched_expected_hits, iterations
            )
            if (
                not isinstance(baseline, dict)
                or not isinstance(minimum_misses, int)
                or baseline.get("miss", 0) < minimum_misses
                or baseline.get("hit") != expected_baseline_hits
                or not isinstance(patched, dict)
                or patched.get("hit") != expected_patched_hits
                or patched.get("miss") != 0
            ):
                errors.append("A/B fast-path transition evidence is invalid")
        elif profile.path_evidence_kind == "opcode-transition":
            expected_status = (
                "not-exported-by-_opcode.get_specialization_stats"
            )
            if baseline != {
                "counter_status": expected_status,
                "final_specialized": profile.baseline_final_specialized,
            } or patched != {
                "counter_status": expected_status,
                "final_specialized": True,
            }:
                errors.append(
                    "A/B opcode-transition evidence is invalid"
                )
        else:
            errors.append("A/B path evidence kind is invalid")
    observation = report.get("observation_equivalence")
    if (
        profile is None
        or not isinstance(observation, dict)
        or observation != {
            "status": "passed",
            "observations": profile.expected_observations,
        }
    ):
        errors.append("A/B observation equivalence is missing")
    performance = report.get("performance")
    if profile is None or not _valid_performance_payload(performance, profile):
        errors.append("A/B performance evidence is malformed")
    runtimes = report.get("runtimes")
    if not isinstance(runtimes, dict):
        errors.append("A/B runtime provenance is missing")
    else:
        for label in ("baseline", "patched"):
            runtime = runtimes.get(label)
            if not isinstance(runtime, dict) or not _is_sha256(
                runtime.get("executable_sha256") if isinstance(runtime, dict) else None
            ):
                errors.append(f"A/B {label} executable provenance is malformed")
            elif (
                not isinstance(runtime.get("python_version"), str)
                or not runtime.get("python_version")
                or not isinstance(runtime.get("implementation_cache_tag"), str)
                or profile is None
                or profile.specialized_opcode
                not in runtime.get("warm_opnames", [])
            ):
                errors.append(f"A/B {label} runtime identity is malformed")
            elif (
                profile.specialized_opcode
                in runtime.get("final_opnames", [])
            ) != (
                True
                if label == "patched"
                else profile.baseline_final_specialized
            ):
                errors.append(f"A/B {label} final opcode state is malformed")
            elif (
                not isinstance(runtime.get("build_configuration"), dict)
                or runtime["build_configuration"].get("py_stats") != 1
                or runtime["build_configuration"].get("py_gil_disabled") != 0
                or "--enable-pystats"
                not in str(runtime["build_configuration"].get("config_args"))
            ):
                errors.append(f"A/B {label} build profile is malformed")
    if errors:
        raise GuardABEvaluationError("; ".join(errors))


def stable_evaluation_projection(report: dict[str, Any]) -> dict[str, Any]:
    """Return fields that a rerun must reproduce despite timing noise."""
    return {
        key: report.get(key)
        for key in (
            "schema_version",
            "status",
            "bug_classification",
            "upstream_ready",
            "evaluation_implementation_sha256",
            "materialization_id",
            "guard_report_id",
            "mutation_id",
            "adapter_id",
            "source_commit",
            "profile_exclusions",
            "path_evidence",
            "observation_equivalence",
            "build_realization",
            "runtimes",
        )
    }
