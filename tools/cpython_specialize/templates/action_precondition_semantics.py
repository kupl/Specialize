"""Common semantic classification for source-extracted fast-action asserts.

The catalog classifies assertion *meaning* and discharge mode.  It never
selects a proof schema or extraction adapter.  Unknown shapes remain
unresolved, which keeps new CPython assertions fail-closed.
"""

from __future__ import annotations

from dataclasses import dataclass
import re

from .normalize import NormalizedActionPrecondition


@dataclass(frozen=True)
class ActionDomainSemantic:
    discharge: str
    semantic_kind: str

    @property
    def effect_relation(self) -> str:
        return f"{self.discharge}:{self.semantic_kind}"


def classify_action_precondition(
    precondition: NormalizedActionPrecondition,
) -> ActionDomainSemantic | None:
    """Classify one assertion using the shared predicate/expression vocabulary."""

    if precondition.semantic_kind == "predicate-semantic-binding-mismatch":
        return None
    if precondition.semantic_kind != "unresolved":
        return ActionDomainSemantic("guard", precondition.semantic_kind)

    condition = " ".join((precondition.condition or "").split())
    lower = condition.lower()

    # Compile-time or instruction-decoding assertions are established by the
    # extracted macro/producer protocol, not by a runtime value guard.
    if "INLINE_CACHE_ENTRIES_" in condition:
        return ActionDomainSemantic("source", "cache-layout-constant")
    if "COMPARISON_NOT_EQUALS + 1 == COMPARISON_EQUALS" in condition:
        return ActionDomainSemantic("source", "comparison-enum-adjacency")
    if condition == "next_instr -> op . code == POP_TOP":
        return ActionDomainSemantic("contract", "producer-selector-invariant")
    if any(
        fragment in condition
        for fragment in (
            "oparg == 1",
            "oparg == 2",
            "oparg & 1",
            "oparg >> 5",
            "oparg & 0xf",
            "opcode != INSTRUMENTED_CALL",
            "next_instr -> op . code == STORE_FAST",
            "version & _PY_EVAL_EVENTS_MASK",
        )
    ):
        return ActionDomainSemantic("contract", "producer-selector-invariant")

    # Post-call/result representation facts belong to the helper semantic
    # contract.  They are not prerequisites supplied by the stack guard.
    if "_PyErr_Occurred" in condition and "^" in condition:
        return ActionDomainSemantic("contract", "result-error-coherence")
    if any(
        fragment in condition
        for fragment in (
            "d -> result_type",
            "d -> result_unique",
            "Py_REFCNT ( res_o )",
            "Py_REFCNT ( left_o )",
            "_PyLong_DigitCount",
            "res_o != NULL",
            "old_value != NULL",
            "eq == 0 || eq == 1",
            "c < 128",
        )
    ):
        return ActionDomainSemantic("contract", "helper-result-representation")

    # Branch-local truthiness assertions are consequences of the semantic
    # action's own zero/empty split.  They are not global stack-guard facts:
    # the reviewed action contract must discharge ownership of singleton
    # false values and non-emptiness of the true string branch.
    if re.fullmatch(
        r"_Py_IsImmortal \( [A-Za-z_][A-Za-z0-9_]* \)", condition
    ):
        return ActionDomainSemantic(
            "contract",
            (
                "truth-branch-singleton-ownership"
                if precondition.stack_offsets
                else "producer-selector-invariant"
            ),
        )
    if condition == "Py_SIZE ( value_o )":
        return ActionDomainSemantic(
            "contract", "truth-branch-nonempty"
        )

    # These are source-installed object-layout/descriptor invariants consumed
    # by a direct cache or protocol action.
    if any(
        fragment in condition
        for fragment in (
            "mp_subscript == _PyDict_Subscript",
            "mp_ass_subscript == _PyDict_StoreSubscript",
            "self != NULL",
            "self_or_null",
            "descr != NULL",
            "Py_TPFLAGS_METHOD_DESCRIPTOR",
            "tp_dictoffset == 0",
            "dict != NULL",
            "dk_kind == DICT_KEYS_UNICODE",
            "DK_IS_UNICODE",
            "dk_nentries",
            "DK_SIZE ( keys )",
            "Py_TPFLAGS_MANAGED_DICT",
            "_PyObject_GetManagedDict",
            "PyDict_CheckExact",
        )
    ):
        return ActionDomainSemantic("contract", "installed-layout-invariant")

    # Cache-backed Python call/frame actions consume source-installed version,
    # callable-kind, and signature facts.  These assertions occur in older
    # tier-1 shapes as inline action assertions rather than separate guards.
    if condition in {
        "type_version != 0",
        "func_version != 0",
        "Py_IS_TYPE ( getattribute , & PyFunction_Type )",
        "code -> co_argcount == 2",
    }:
        return ActionDomainSemantic("contract", "installed-callable-invariant")

    # Do not let a generic non-null or arbitrary C expression fall through:
    # an added assertion must be reviewed and added to this semantic catalog.
    if lower:
        return None
    return None
