from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass

from ..frame_stack_sync import FrameStackSyncError, analyze_frame_stack_sync
from ..ir import FlushPart, SkipPart, SpecializationRule, UopPart
from ..predicate_semantics import PREDICATE_SEMANTIC_CATALOG
from ..guard_condition_semantics import (
    GuardConditionSemanticBinding,
    bind_guard_condition_semantics,
    validate_guard_condition_semantic_binding,
)
from .evidence import (
    ComparisonEvidence,
    GenericOperationEvidence,
    ConstructionEvidence,
    construction_evidence_is_coherent,
    TruthinessEvidence,
    UnpackSequenceEvidence,
    SubscriptEvidence,
)


NSIR_SCHEMA_VERSION = 9


@dataclass(frozen=True)
class NormalizedSlot:
    size: str
    peek: bool
    used: bool


@dataclass(frozen=True)
class NormalizedGuard:
    exit_kind: str
    predicate: str | None
    condition: str | None
    stack_offsets: tuple[int, ...]
    physical_offsets: tuple[str, ...]
    semantic_kind: str
    predicate_semantic_id: str | None = None
    predicate_semantic_sha256: str | None = None
    condition_semantic_id: str | None = None
    condition_semantic_sha256: str | None = None


@dataclass(frozen=True)
class NormalizedPart:
    kind: str
    role: str
    annotations: tuple[str, ...]
    inputs: tuple[NormalizedSlot, ...]
    outputs: tuple[NormalizedSlot, ...]
    cache_widths: tuple[int, ...]
    skip_size: int | None


@dataclass(frozen=True)
class NormalizedExit:
    role: str
    exit_kind: str
    classification: str


@dataclass(frozen=True)
class NormalizedEffect:
    role: str
    primitive: str
    classification: str


@dataclass(frozen=True)
class NormalizedCounterEffect:
    """Source counter access with concrete field/uop spellings erased."""

    role: str
    access_kind: str
    delta: int
    conditional: bool


@dataclass(frozen=True)
class NormalizedActionPrecondition:
    predicate: str | None
    semantic_kind: str
    stack_offsets: tuple[int, ...]
    physical_offsets: tuple[str, ...]
    condition: str | None
    predicate_semantic_id: str | None = None
    predicate_semantic_sha256: str | None = None


@dataclass(frozen=True)
class NormalizedAction:
    kind: str
    semantic_boundary: str
    semantic_operation: str | None
    helper: str | None
    input_arity: int
    output_arity: int
    trusted_contract: str
    semantic_features: tuple[str, ...]
    resource_features: tuple[str, ...]
    preconditions: tuple[NormalizedActionPrecondition, ...]
    output_origins: tuple[str, ...]


@dataclass(frozen=True)
class NormalizedRule:
    schema_version: int
    opcode: str
    opcode_number: int
    source_version: str
    source_commit: str
    source_file: str
    source_line: int
    family: str
    deopt_target: str
    generic_operation: str | None
    selector_operation: str | None
    generic_operation_provenance: tuple[str, ...]
    sequence_container: str | None
    sequence_arity_mode: str | None
    sequence_fixed_arity: int | None
    sequence_evidence_provenance: tuple[str, ...]
    truth_value_domain: str | None
    truth_selector_predicate: str | None
    truth_selector_semantic_id: str | None
    truth_selector_semantic_sha256: str | None
    truth_evidence_provenance: tuple[str, ...]
    comparison_value_domain: str | None
    comparison_selector_invariant: str | None
    comparison_evidence_provenance: tuple[str, ...]
    subscript_variant_id: str | None
    subscript_evidence_provenance: tuple[str, ...]
    construction_kind: str | None
    construction_variant_id: str | None
    construction_installation_invariant: str | None
    construction_producer_consumer_protocol: str | None
    construction_stability_protocol: str | None
    construction_execution_protocol: str | None
    construction_semantic_digest: str | None
    construction_source_effect_semantic_hashes: tuple[str, ...]
    construction_atomic_contract_hashes: tuple[str, ...]
    construction_source_content_hashes: tuple[str, ...]
    construction_interprocedural_binding_hashes: tuple[str, ...]
    construction_transition_kind: str | None
    construction_source_semantic_atoms: tuple[str, ...]
    construction_frontier_contracts: tuple[str, ...]
    construction_source_binding_sha256: str | None
    construction_source_projection_valid: bool
    construction_evidence_provenance: tuple[str, ...]
    construction_failure_witness_theorem: str | None
    construction_failure_state_predicate: str | None
    construction_failure_generic_observation: str | None
    construction_failure_specialized_observation: str | None
    construction_bug_classification: bool | None
    guards: tuple[NormalizedGuard, ...]
    parts: tuple[NormalizedPart, ...]
    exits: tuple[NormalizedExit, ...]
    runtime_effects: tuple[NormalizedEffect, ...]
    counter_effects: tuple[NormalizedCounterEffect, ...]
    action: NormalizedAction

    def semantic_dict(self) -> dict[str, object]:
        """Return only proof-relevant structure, excluding all source names."""

        action = asdict(self.action)
        # A direct-uop contract contains the uop spelling and a helper
        # contract contains the helper spelling.  Both are provenance labels,
        # not semantic selectors; helper/operation identity is represented by
        # dedicated fields and contract availability is checked separately.
        action["trusted_contract"] = (
            "present" if self.action.trusted_contract else "missing"
        )
        return {
            "schema_version": self.schema_version,
            "family": self.family,
            "deopt_target": self.deopt_target,
            "generic_operation": self.generic_operation,
            "selector_operation": self.selector_operation,
            "sequence_container": self.sequence_container,
            "sequence_arity_mode": self.sequence_arity_mode,
            "sequence_fixed_arity": self.sequence_fixed_arity,
            "truth_value_domain": self.truth_value_domain,
            "truth_selector_predicate": self.truth_selector_predicate,
            "truth_selector_semantic_id": self.truth_selector_semantic_id,
            "truth_selector_semantic_sha256": self.truth_selector_semantic_sha256,
            "comparison_value_domain": self.comparison_value_domain,
            "comparison_selector_invariant": self.comparison_selector_invariant,
            "subscript_variant_id": self.subscript_variant_id,
            "construction_kind": self.construction_kind,
            "construction_variant_id": self.construction_variant_id,
            "construction_installation_invariant": self.construction_installation_invariant,
            "construction_producer_consumer_protocol": self.construction_producer_consumer_protocol,
            "construction_stability_protocol": self.construction_stability_protocol,
            "construction_execution_protocol": self.construction_execution_protocol,
            "construction_semantic_digest": self.construction_semantic_digest,
            "construction_source_effect_semantic_hashes": self.construction_source_effect_semantic_hashes,
            "construction_atomic_contract_hashes": self.construction_atomic_contract_hashes,
            "construction_source_content_hashes": self.construction_source_content_hashes,
            "construction_interprocedural_binding_hashes": self.construction_interprocedural_binding_hashes,
            "construction_transition_kind": self.construction_transition_kind,
            "construction_source_semantic_atoms": self.construction_source_semantic_atoms,
            "construction_frontier_contracts": self.construction_frontier_contracts,
            "construction_source_binding_sha256": self.construction_source_binding_sha256,
            "construction_source_projection_valid": self.construction_source_projection_valid,
            "construction_failure_state_predicate": self.construction_failure_state_predicate,
            "construction_failure_generic_observation": self.construction_failure_generic_observation,
            "construction_failure_specialized_observation": self.construction_failure_specialized_observation,
            "construction_bug_classification": self.construction_bug_classification,
            "guards": [
                {
                    **asdict(item),
                    "condition": (
                        item.condition
                        if item.semantic_kind == "compound-expression"
                        else None
                    ),
                }
                for item in self.guards
            ],
            "parts": [asdict(item) for item in self.parts],
            "exits": [asdict(item) for item in self.exits],
            "runtime_effects": [asdict(item) for item in self.runtime_effects],
            "counter_effects": [asdict(item) for item in self.counter_effects],
            "action": action,
        }

    def fingerprint(self) -> str:
        payload = json.dumps(
            self.semantic_dict(), sort_keys=True, separators=(",", ":")
        )
        return "nsir-" + hashlib.sha256(payload.encode()).hexdigest()[:16]


def _slot(slot: object) -> NormalizedSlot:
    return NormalizedSlot(
        size=getattr(slot, "size"),
        peek=getattr(slot, "peek"),
        used=getattr(slot, "used"),
    )


def _uop_role(rule: SpecializationRule, part: UopPart) -> str:
    guard_offsets = {
        guard.uop: guard.stack_offsets for guard in rule.guards
    }
    if part.name == rule.fast_action.uop:
        return "action"
    if part.name in guard_offsets:
        offsets = guard_offsets[part.name]
        return "guard:" + ",".join(str(offset) for offset in offsets)
    if (
        not part.caches
        and set(part.annotations).issubset({"pure"})
        and len(part.stack.inputs) == 1
        and len(part.stack.outputs) == 0
        and part.stack.inputs[0].used
        and not part.stack.inputs[0].peek
    ):
        return "cleanup-pop"
    return "auxiliary"


def _part(rule: SpecializationRule, part: UopPart | SkipPart | FlushPart) -> NormalizedPart:
    if isinstance(part, UopPart):
        role = _uop_role(rule, part)
        return NormalizedPart(
            kind="uop",
            role=role,
            annotations=(
                () if role == "cleanup-pop" else tuple(sorted(part.annotations))
            ),
            inputs=tuple(_slot(slot) for slot in part.stack.inputs),
            outputs=tuple(_slot(slot) for slot in part.stack.outputs),
            cache_widths=tuple(cache.size for cache in part.caches),
            skip_size=None,
        )
    if isinstance(part, SkipPart):
        return NormalizedPart(
            kind="skip",
            role="inline-cache-skip",
            annotations=(),
            inputs=(),
            outputs=(),
            cache_widths=(),
            skip_size=part.size,
        )
    if isinstance(part, FlushPart):
        return NormalizedPart(
            kind="flush",
            role="stack-materialization",
            annotations=(),
            inputs=(),
            outputs=(),
            cache_widths=(),
            skip_size=None,
        )
    raise TypeError(f"unknown specialization part: {type(part).__name__}")


def _semantic_boundary(rule: SpecializationRule) -> str:
    if rule.fast_action.helper is not None:
        return "helper-call"
    if rule.fast_action.kind == "macro":
        return "expanded-macro"
    return "direct-uop"


def _guard_semantic_kind(
    predicate: str | None,
    condition: str,
    family: str,
    exit_kind: str,
    predicate_semantic_id: str | None = None,
    predicate_semantic_sha256: str | None = None,
    condition_semantic_id: str | None = None,
    condition_semantic_sha256: str | None = None,
) -> str:
    if predicate_semantic_id is not None:
        entry = PREDICATE_SEMANTIC_CATALOG.entry(predicate_semantic_id)
        if (
            predicate != entry.c_predicate
            or predicate_semantic_sha256 != entry.semantic_sha256
        ):
            return "predicate-semantic-binding-mismatch"
        return entry.semantic_kind
    condition_binding = bind_guard_condition_semantics(condition, exit_kind)
    if condition_semantic_id is not None or condition_semantic_sha256 is not None:
        if condition_binding is None:
            return "condition-semantic-binding-mismatch"
        stored = GuardConditionSemanticBinding(
            entry_id=condition_semantic_id or "",
            semantic_sha256=condition_semantic_sha256 or "",
            semantic_kind=condition_binding.semantic_kind,
            source_context="guard",
            member=condition_binding.member,
            successful_relation=condition_binding.successful_relation,
        )
        try:
            validate_guard_condition_semantic_binding(
                condition, exit_kind, stored
            )
        except ValueError:
            return "condition-semantic-binding-mismatch"
        return condition_binding.semantic_kind
    if condition_binding is not None:
        # The extractor owns the source binding.  A condition recognized only
        # after RuleIR construction is stale or was fabricated by a caller.
        return "condition-semantic-binding-missing"
    if "py_recursion_remaining <= 1" in condition:
        # The same source guard protects CALL, SEND, and any other direct
        # Python-frame transfer.  Its meaning is capability-wide rather than
        # owned by the first family that happened to use it.
        return "recursion-budget"
    if family == "LOAD_SUPER_ATTR":
        if "global_super != ( PyObject * ) & PySuper_Type" in condition:
            return "exact-global-super-identity"
        if predicate == "PyType_Check":
            return "class-is-type"
    if family == "GET_ITER":
        if "tp -> tp_iter != PyObject_SelfIter" in condition:
            return "self-iterator-slot"
        if "tp -> _tp_iteritem == NULL" in condition:
            return "virtual-iteritem-slot"
    if family == "FOR_ITER":
        if predicate == "gen_try_set_executing":
            return "generator-execution-claim"
        if predicate == "_PyObject_IsUniquelyReferenced":
            return "unique-range-reference"
        if "PyList_Type" in condition:
            return "exact-list-iterator"
        if "PyTuple_Type" in condition:
            return "exact-tuple-iterator"
        if "PyRangeIter_Type" in condition:
            return "exact-range-iterator"
        if "PyGen_Type" in condition:
            return "exact-generator"
        if "result < 0" in condition:
            return "list-read-retry"
        if "PyStackRef_IsNull" in condition:
            return "non-null-iterator-marker"
    if family == "STORE_SUBSCR":
        if "index < 0 || index >= len" in condition:
            return "list-assignment-index-in-bounds"
        if "mp_ass_subscript != _PyDict_StoreSubscript" in condition:
            return "native-dict-store-slot"
    if family == "CONTAINS_OP":
        if predicate == "PyAnyDict_CheckExact":
            return "exact-dict-family"
        if predicate == "PyAnySet_CheckExact":
            return "exact-set-family"
    if family == "BINARY_OP" and predicate == "PyUnicode_CheckExact":
        return "exact-string"
    if (
        family == "BINARY_OP"
        and "PyStackRef_AsPyObjectBorrow ( * target_local ) != left_o"
        in condition
    ):
        return "target-local-aliases-left"
    if family == "BINARY_OP" and condition == "! match":
        return "descriptor-guard-or-exact-types"
    if family == "BINARY_OP" and condition == "! res":
        return "descriptor-guard"
    if family == "RESUME":
        if "_Py_emscripten_signal_clock == 0" in condition:
            return "emscripten-signal-clock-ready"
        if "eval_breaker != version" in condition:
            return "resume-eval-breaker-version-match"
        if "frame -> tlbc_index !=" in condition:
            return "thread-local-bytecode-index-match"
    if family == "SEND":
        if predicate == "PyAsyncGenASend_CheckExact":
            return "exact-async-generator-asend"
        if predicate == "gen_try_set_executing":
            return "generator-execution-claim"
        if "gi_frame_state >= FRAME_EXECUTING" in condition:
            return "generator-execution-claim"
        if "PyGen_Type" in condition and "PyCoro_Type" in condition:
            return "exact-generator-or-coroutine"
        if "PyStackRef_IsNull" in condition:
            return "non-null-send-marker"
    if family in {"CALL", "CALL_KW", "CALL_FUNCTION_EX"}:
        if (
            family in {"CALL", "CALL_KW"}
            and predicate is None
            and "PyFunction_Check" in condition
            and not condition.lstrip().startswith("!")
        ):
            return "python-function-exclusion"
        if (
            family in {"CALL", "CALL_KW"}
            and predicate is None
            and "== & PyMethod_Type" in condition
        ):
            return "bound-method-exclusion"
        if (
            family == "CALL_FUNCTION_EX"
            and "&&" in condition
            and "& PyFunction_Type" in condition
            and "_PyFunction_Vectorcall" in condition
        ):
            return "default-python-callable-exclusion"
        if predicate == "PyFunction_Check":
            return "exact-python-function"
        if predicate == "PyCFunction_CheckExact":
            return "exact-cfunction"
        if predicate == "Py_IS_TYPE" and "PyMethodDescr_Type" in condition:
            return "exact-method-descriptor"
        if predicate == "Py_IS_TYPE" and (
            "d_common . d_type" in condition
            or " d_type )" in condition
        ):
            return "exact-method-descriptor-receiver"
        if predicate == "PyStackRef_IsNull":
            return "null-self-sentinel"
        if predicate == "PyType_Check":
            return "type-object"
        if "tp -> tp_vectorcall == NULL" in condition:
            return "type-vectorcall-present"
        if condition == (
            "callable_o != interp -> callable_cache . isinstance"
        ):
            return "isinstance-callable-identity"
        if condition == (
            "callable_o != interp -> callable_cache . list_append"
        ):
            return "list-append-callable-identity"
        if "PyCFunction_GET_FLAGS" in condition:
            return "cfunction-flags-match"
        if (
            "d_method -> ml_flags" in condition
            or "meth -> ml_flags" in condition
        ):
            return "method-descriptor-flags-match"
        if "total_args" in condition:
            return "call-total-arity"
        if condition == "_Py_ReachedRecursionLimit ( tstate )":
            return "recursion-limit"
        if "callable_o != ( PyObject * ) & PyType_Type" in condition:
            return "exact-type-callable-identity"
        if "callable_o != ( PyObject * ) & PyUnicode_Type" in condition:
            return "exact-str-callable-identity"
        if "callable_o != ( PyObject * ) & PyTuple_Type" in condition:
            return "exact-tuple-callable-identity"
        if "callable_cache . len" in condition:
            return "len-callable-identity"
        call_conditions = (
            ("& PyMethod_Type", "exact-bound-method"),
            ("func_version != func_version", "function-version-match"),
            ("co_argcount != oparg", "exact-positional-arity"),
        )
        for fragment, kind in call_conditions:
            if fragment in condition:
                return kind
        if "& PyFunction_Type" in condition:
            return "exact-python-function"
        if "vectorcall" in condition and "_PyFunction_Vectorcall" in condition:
            return "default-python-vectorcall"
    if predicate == "Py_TYPE" and "tp_as_mapping" in condition:
        return "mapping-slot-present"
    predicates = {
        "_PyLong_CheckExactAndCompact": "exact-compact-int",
        "PyLong_CheckExact": "exact-int",
        "_PyLong_IsCompact": "compact-int",
        "PyFloat_CheckExact": "exact-float",
        "PyTuple_CheckExact": "exact-tuple",
        "PyList_CheckExact": "exact-list",
        "PyStackRef_BoolCheck": "exact-bool",
        "PyStackRef_IsNone": "none-singleton",
        "PyUnicode_CheckExact": "exact-string",
        "_PyLong_IsNonNegativeCompact": "nonnegative-compact-int",
        "PyUnicode_IS_COMPACT_ASCII": "compact-ascii-string",
        "PySlice_Check": "slice",
        "LOCK_OBJECT": "object-lock",
        "PyType_HasFeature": "heap-type",
        "_PyThreadState_HasStackSpace": "stack-space",
        "PyDict_CheckExact": "exact-dict",
    }
    if predicate in predicates:
        return predicates[predicate]
    if "GET_SIZE" in condition and "!= oparg" in condition:
        return "arity-equals-oparg"
    if "GET_SIZE" in condition and "!= 2" in condition:
        return "arity-equals-2"
    condition_kinds = (
        ("IS_PEP523_HOOKED", "no-pep523-hook"),
        ("tstate -> interp -> eval_frame", "no-pep523-hook"),
        ("getitem_o == NULL", "cached-getitem-present"),
        ("func_version != cached_version", "function-version-match"),
        ("f -> func_version != func_version", "function-version-match"),
        ("res_o == NULL", "list-item-null"),
        ("index < 0 || index >= PyList_GET_SIZE", "list-index-in-bounds"),
        ("index >= PyList_GET_SIZE", "list-index-in-bounds"),
        ("index >= PyTuple_GET_SIZE", "tuple-index-in-bounds"),
        ("PyUnicode_GET_LENGTH", "string-index-in-bounds"),
        ("Py_ARRAY_LENGTH", "ascii-singleton-in-range"),
        ("mp_subscript != _PyDict_Subscript", "native-dict-subscript-slot"),
        ("tp_version_tag ) != type_version", "type-version-match"),
        ("_PyObject_InlineValues", "inline-values-valid"),
        ("ivs -> valid", "inline-values-valid"),
        ("dict != NULL", "lazy-dict-absent"),
        ("dict == NULL", "managed-dict-present"),
        ("hint >=", "dict-hint-in-bounds"),
        ("dk_kind != DICT_KEYS_UNICODE", "unicode-dict-keys"),
        ("me_key ) != name", "dict-hint-name-match"),
        ("tp_getattro != PyModule_Type", "default-module-getattro"),
        ("attr_o == NULL", "cached-attribute-present"),
    )
    for fragment, kind in condition_kinds:
        if fragment in condition:
            if fragment == "res_o == NULL" and family == "LOAD_GLOBAL":
                return "dict-entry-present"
            return kind
    if "dk_version ) != version" in condition and family == "LOAD_GLOBAL":
        return "dict-keys-version-match"
    if "dk_version ) != dict_version" in condition and family == "LOAD_ATTR":
        return "dict-keys-version-match"
    if "dk_version ) != keys_version" in condition and family == "LOAD_ATTR":
        return "dict-keys-version-match"
    return "compound-expression"


def _action_precondition_semantic_kind(precondition: object) -> str:
    entry_id = getattr(precondition, "predicate_semantic_id", None)
    if entry_id is None:
        return getattr(precondition, "semantic_kind")
    entry = PREDICATE_SEMANTIC_CATALOG.entry(entry_id)
    if (
        getattr(precondition, "predicate", None) != entry.c_predicate
        or getattr(precondition, "predicate_semantic_sha256", None)
        != entry.semantic_sha256
    ):
        return "predicate-semantic-binding-mismatch"
    return entry.semantic_kind


def _action_output_origins(rule: SpecializationRule) -> tuple[str, ...]:
    """Erase local names while preserving output dataflow from stack inputs."""

    body = rule.fast_action.body
    origins: list[str] = []
    for output in rule.fast_action.outputs:
        origin = "fresh-result"
        for index, input_name in enumerate(rule.fast_action.inputs):
            if output == input_name or f"{output} = {input_name} ;" in body:
                origin = f"input:{index}"
                break
        origins.append(origin)
    return tuple(origins)


def _action_resource_features(rule: SpecializationRule) -> tuple[str, ...]:
    """Extract ownership transitions independently from logical semantics."""

    body = rule.fast_action.body
    vocabulary = (
        ("close-input", "PyStackRef_CLOSE"),
        ("decref-inputs", "DECREF_INPUTS"),
        ("dead-input", "DEAD ("),
    )
    return tuple(name for name, fragment in vocabulary if fragment in body)


def _action_features(rule: SpecializationRule) -> tuple[str, ...]:
    body = rule.fast_action.body
    try:
        analyze_frame_stack_sync(
            body,
            scope_to_push_frame=("/* _PUSH_FRAME */" in body),
        )
        has_reviewed_frame_stack_sync = True
    except FrameStackSyncError:
        has_reviewed_frame_stack_sync = False
    vocabulary = (
        ("assert-oparg-two", "oparg == 2"),
        ("tuple-size", "PyTuple_GET_SIZE"),
        ("list-size", "PyList_GET_SIZE"),
        ("truth-bool-check", "PyStackRef_BoolCheck"),
        ("truth-long-is-zero", "_PyLong_IsZero"),
        ("truth-none-check", "PyStackRef_IsNone"),
        ("truth-unicode-empty", "_Py_STR ( empty )"),
        ("bool-false-constant", "PyStackRef_False"),
        ("bool-true-constant", "PyStackRef_True"),
        ("compact-long-value", "_PyLong_CompactValue"),
        ("float-value", "PyFloat_AS_DOUBLE"),
        ("comparison-bit", "COMPARISON_BIT"),
        ("comparison-unicode-equal", "_PyUnicode_Equal"),
        ("comparison-selector-eq-ne", "oparg >> 5"),
        ("compact-long-digit-zero", "long_value . ob_digit [ 0 ]"),
        ("negative-index-normalization", "index += PyList_GET_SIZE"),
        ("list-get-item", "PyList_GET_ITEM"),
        ("unicode-one-byte-data", "PyUnicode_1BYTE_DATA"),
        ("unicode-read-char", "PyUnicode_READ_CHAR"),
        ("ascii-singleton-table", "_Py_SINGLETON ( strings ) . ascii"),
        ("native-dict-subscript", "_PyDict_Subscript"),
        ("dict-get-item-ref", "PyDict_GetItemRef"),
        ("dict-key-error", "_PyErr_SetKeyError"),
        ("list-slice-helper", "_PyList_SliceSubscript"),
        (
            "getitem-cache-pointer-load",
            "FT_ATOMIC_LOAD_PTR_ACQUIRE ( ht -> _spec_cache . getitem )",
        ),
        (
            "getitem-cache-version-load",
            "FT_ATOMIC_LOAD_UINT32_RELAXED ( ht -> _spec_cache . getitem_version )",
        ),
        (
            "getitem-function-assert",
            "assert ( PyFunction_Check ( getitem_o ) )",
        ),
        (
            "getitem-arity-two-assert",
            "assert ( code -> co_argcount == 2 )",
        ),
        (
            "python-frame-push-two",
            "_PyFrame_PushUnchecked ( tstate , getitem , 2 , frame )",
        ),
        (
            "frame-arg-container",
            "localsplus [ 0 ] = container",
        ),
        (
            "frame-arg-subscript",
            "localsplus [ 1 ] = sub",
        ),
        (
            "frame-return-offset",
            "frame -> return_offset = INSTRUCTION_SIZE",
        ),
        ("frame-sync-stack", "SYNC_SP ( )"),
        (
            "frame-switch-current",
            "frame = tstate -> current_frame = temp",
        ),
        (
            "call-frame-return-offset",
            "frame -> return_offset = ( uint16_t ) ( next_instr - this_instr )",
        ),
        ("call-recursion-decrement", "tstate -> py_recursion_remaining --"),
        ("call-load-ip-zero", "LOAD_IP ( 0 )"),
        ("call-push-unchecked", "_PyFrame_PushUnchecked"),
        (
            "call-exact-argument-transfer",
            "first_non_self_local [ i ] = args [ i ]",
        ),
        ("call-general-frame-init", "_PyEvalFramePushAndInit"),
        (
            "call-builtin-fast-helper",
            "_Py_BuiltinCallFast_StackRef",
        ),
        (
            "call-builtin-fast-keywords-helper",
            "_Py_BuiltinCallFastWithKeywords_StackRef",
        ),
        (
            "call-builtin-fast-direct-cast",
            "_PyCFunctionFast_CAST ( cfunc )",
        ),
        (
            "call-builtin-fast-keywords-direct-cast",
            "_PyCFunctionFastWithKeywords_CAST",
        ),
        (
            "call-stackrefs-to-pyobjects",
            "STACKREFS_TO_PYOBJECTS (",
        ),
        (
            "call-stackrefs-to-pyobjects-cleanup",
            "STACKREFS_TO_PYOBJECTS_CLEANUP (",
        ),
        (
            "call-builtin-class-helper",
            "_Py_CallBuiltinClass_StackRef",
        ),
        ("call-isinstance-helper", "PyObject_IsInstance"),
        ("call-list-append-helper", "_PyList_AppendTakeRef"),
        ("call-alloc-generic-object", "PyType_GenericAlloc ( tp , 0 )"),
        (
            "call-init-cache-acquire",
            "FT_ATOMIC_LOAD_PTR_ACQUIRE ( cls -> _spec_cache . init )",
        ),
        ("call-init-cleanup-shim", "_Py_InitCleanup"),
        (
            "call-method-descriptor-fast-helper",
            "_PyCallMethodDescriptorFast_StackRef",
        ),
        (
            "call-method-descriptor-fast-keywords-helper",
            "_PyCallMethodDescriptorFastWithKeywords_StackRef",
        ),
        (
            "call-method-descriptor-fast-direct-cast",
            "_PyCFunctionFast_CAST ( meth -> ml_meth )",
        ),
        (
            "call-method-descriptor-fast-keywords-direct-cast",
            "_PyCFunctionFastWithKeywords_CAST ( meth -> ml_meth )",
        ),
        (
            "call-method-descriptor-noargs-trampoline",
            "_PyCFunction_TrampolineCall ( cfunc , self , NULL )",
        ),
        (
            "call-method-descriptor-one-arg-trampoline",
            "_PyCFunction_TrampolineCall ( cfunc , self , arg )",
        ),
        (
            "call-method-descriptor-one-arg-stackref-trampoline",
            "_PyCFunction_TrampolineCall ( cfunc , PyStackRef_AsPyObjectBorrow",
        ),
        (
            "call-method-descriptor-leave-recursion",
            "_Py_LeaveRecursiveCallTstate",
        ),
        ("call-oparg-one-assert", "assert ( oparg == 1 )"),
        ("call-one-arg-type-result", "Py_TYPE ( arg_o )"),
        ("call-one-arg-str-helper", "PyObject_Str ( arg_o )"),
        ("call-one-arg-tuple-helper", "PySequence_Tuple ( arg_o )"),
        (
            "call-builtin-o-function-load",
            "PyCFunction_GET_FUNCTION ( callable_o )",
        ),
        (
            "call-builtin-o-trampoline",
            "_PyCFunction_TrampolineCall ( cfunc , PyCFunction_GET_SELF",
        ),
        ("call-len-helper", "PyObject_Length ( arg_o )"),
        ("call-len-exact-int-box", "PyLong_FromSsize_t ( len_i )"),
        ("control-periodic-check", "check_periodics ( tstate )"),
        ("control-backward-jump", "JUMPBY ( - oparg )"),
        ("control-resume-eval-breaker", "eval_breaker != version"),
        ("control-resume-tlbc-index", "frame -> tlbc_index !="),
        ("control-jit-backoff", "backoff_counter_triggers ( counter )"),
        ("control-jit-tracing-exclusion", "! IS_JIT_TRACING ( )"),
        ("control-jit-initialize", "_PyJit_TryInitializeTracing"),
        ("control-jit-enter", "ENTER_TRACING ( )"),
        ("control-jit-counter-update", "ADVANCE_ADAPTIVE_COUNTER"),
        ("send-generator-frame", "gen -> gi_iframe"),
        ("send-generator-exc-state", "gen -> gi_exc_state"),
        ("send-return-offset", "frame -> return_offset"),
        ("send-recursion-decrement", "py_recursion_remaining --"),
        ("send-virtual-iteritem", "_tp_iteritem ( iter_o , index )"),
        ("send-tagged-index-update", "PyStackRef_TagInt ( index )"),
        ("send-async-helper", "_PyAsyncGenASend_Send"),
        ("send-async-marker-forward", "null_out = null_in"),
        ("send-oparg-branch", "JUMPBY ( oparg )"),
        ("call-general-binding-error", "ERROR_NO_POP ( )"),
        ("call-bound-method-self", "-> im_self"),
        ("call-bound-method-function", "-> im_func"),
        ("call-keyword-count", "PyTuple_GET_SIZE ( kwnames_o )"),
        ("call-keyword-close-names", "PyStackRef_CLOSE ( kwnames )"),
        ("call-ex-argument-tuple-normalization", "PySequence_Tuple"),
        ("call-ex-frame-init", "_PyEvalFramePushAndInit_Ex"),
        ("call-ex-exact-tuple", "assert ( PyTuple_CheckExact ( callargs ) )"),
        ("call-ex-default-vectorcall", "vectorcall == _PyFunction_Vectorcall"),
        ("call-raw-keyword-vectorcall", "_Py_VectorCall_StackRefSteal"),
        (
            "call-consuming-pyobject-vectorcall",
            "PyObject_Vectorcall (",
        ),
        ("call-direct-pyobject-call", "PyObject_Call"),
        ("call-periodic-check", "check_periodics"),
        ("call-exact-dict-kwargs", "PyDict_CheckExact ( kwargs )"),
        ("tuple-items", "_PyTuple_ITEMS"),
        ("list-items", "_PyList_ITEMS"),
        ("tuple-get-item", "PyTuple_GET_ITEM"),
        ("object-lock", "LOCK_OBJECT"),
        ("object-unlock", "UNLOCK_OBJECT"),
        ("store-attr-owner-result", "o = owner"),
        ("store-attr-atomic-pointer-write", "FT_ATOMIC_STORE_PTR_RELEASE"),
        ("store-attr-slot-address", "char * addr = ( char * ) owner_o + index"),
        (
            "store-attr-managed-dict-absent",
            "_PyObject_GetManagedDict ( owner_o ) == NULL",
        ),
        (
            "store-attr-inline-insertion-order",
            "_PyDictValues_AddToInsertionOrder",
        ),
        ("store-attr-dict-notification", "_PyDict_NotifyEvent"),
        ("store-attr-exact-dict", "PyDict_CheckExact"),
        ("store-attr-frame-name", "GETITEM ( FRAME_CO_NAMES , oparg )"),
        ("load-const-frame-lookup", "GETITEM ( FRAME_CO_CONSTS , oparg )"),
        (
            "load-const-immortality-assert",
            "assert ( _Py_IsImmortal ( obj ) )",
        ),
        (
            "load-const-mortal-stackref",
            "PyStackRef_FromPyObjectNewMortal ( obj )",
        ),
        (
            "load-const-immortal-stackref",
            "PyStackRef_FromPyObjectImmortal ( obj )",
        ),
        ("new-stackrefs", "PyStackRef_FromPyObjectNew"),
        (
            "consume-inputs-helper",
            "_PyFloat_FromDouble_ConsumeInputs",
        ),
        ("iterator-null-marker", "PyStackRef_NULL"),
        ("iterator-tagged-zero-marker", "PyStackRef_TagInt ( 0 )"),
        ("iterator-tagged-index-assert", "assert ( PyStackRef_IsTaggedInt"),
        (
            "iterator-tagged-index-update",
            "PyStackRef_IncrementTaggedIntNoOverflow",
        ),
        ("iterator-tagged-index-set", "PyStackRef_TagInt ( index )"),
        ("iterator-exhaustion-transfer", "JUMPBY ( oparg + 1 )"),
        ("iterator-list-nolock-read", "_PyList_GetItemRefNoLock"),
        ("iterator-range-state-update", "r -> start = value + r -> step"),
        ("iterator-range-box-int", "PyLong_FromLong ( value )"),
        ("iterator-generator-frame", "gen -> gi_iframe"),
        ("iterator-generator-exc-state", "gen -> gi_exc_state"),
        ("iterator-return-offset", "frame -> return_offset"),
        ("iterator-recursion-decrement", "py_recursion_remaining --"),
        ("iterator-virtual-iteritem", "_tp_iteritem ( iter_o , index )"),
        ("reverse-oparg-loop", "for ( int i = oparg ; -- i >= 0 ; )"),
        ("decref-inputs", "DECREF_INPUTS"),
        ("close-input", "PyStackRef_CLOSE"),
        (
            "store-subscr-list-index-normalization",
            "if ( index < 0 ) { index += len ; }",
        ),
        (
            "store-subscr-list-atomic-replacement",
            "FT_ATOMIC_STORE_PTR_RELEASE ( _PyList_ITEMS",
        ),
        ("store-subscr-inputs-dead", "INPUTS_DEAD ( )"),
        ("store-subscr-list-old-value-release", "Py_DECREF ( old_value )"),
        (
            "store-subscr-dict-slot-assert",
            "mp_ass_subscript == _PyDict_StoreSubscript",
        ),
        ("store-subscr-dict-take2", "_PyDict_SetItem_Take2"),
        ("store-subscr-dict-error-preserved", "if ( err )"),
        ("contains-result-xor-oparg", "res ^ oparg"),
        ("contains-inputs-dead", "INPUTS_DEAD ( )"),
        ("contains-dict-direct-membership", "PyDict_Contains"),
        ("contains-set-direct-membership", "_PySet_Contains"),
        ("unicode-add-exact-left-assert", "PyUnicode_CheckExact ( left_o )"),
        (
            "unicode-add-exact-right-assert",
            "PyUnicode_CheckExact ( right_o )",
        ),
        (
            "unicode-add-exact-right-assert",
            "PyUnicode_CheckExact ( PyStackRef_AsPyObjectBorrow ( right ) )",
        ),
        ("unicode-add-concat-helper", "PyUnicode_Concat"),
        ("unicode-add-inputs-dead", "INPUTS_DEAD ( )"),
        ("unicode-add-next-store-fast", "next_instr -> op . code == STORE_FAST"),
        ("unicode-add-target-local", "_PyStackRef * target_local = & GETLOCAL"),
        (
            "unicode-add-target-alias-guard",
            "PyStackRef_AsPyObjectBorrow ( * target_local ) != left_o",
        ),
        ("unicode-add-close-left-before-append", "PyStackRef_CLOSE_SPECIALIZED"),
        ("unicode-add-append-helper", "PyUnicode_Append"),
        ("unicode-add-clear-target-local", "* target_local = PyStackRef_NULL"),
        ("binary-extend-descriptor-action", "d -> action ( left_o , right_o )"),
        (
            "binary-extend-result-type-assert",
            "d -> result_type == NULL || Py_TYPE ( res_o ) == d -> result_type",
        ),
        (
            "binary-extend-result-unique-assert",
            "! d -> result_unique || Py_REFCNT ( res_o ) == 1",
        ),
        ("binary-extend-left-dead", "DEAD ( left )"),
        ("binary-extend-right-dead", "DEAD ( right )"),
        ("super-direct-lookup", "_PySuper_Lookup"),
        ("super-null-method-argument", "name , NULL"),
        (
            "super-conditional-method-found",
            "PyObject_GenericGetAttr ? method_found_ptr : NULL",
        ),
        ("super-method-self-shape", "self_or_null = self_st"),
        ("super-method-null-shape", "self_or_null = PyStackRef_NULL"),
        ("load-global-globals-scope", "GLOBALS ( )"),
        ("load-global-builtins-scope", "BUILTINS ( )"),
        (
            "load-global-dict-keys-acquire",
            "FT_ATOMIC_LOAD_PTR_ACQUIRE ( dict -> ma_keys )",
        ),
        (
            "load-global-dict-version-read",
            "FT_ATOMIC_LOAD_UINT32_RELAXED ( keys -> dk_version )",
        ),
        ("load-global-unicode-entries", "DK_UNICODE_ENTRIES ( keys )"),
        ("load-global-indexed-value", "entries [ index ] . me_value"),
        ("load-global-index-bound", "index < DK_SIZE ( keys )"),
        ("load-global-push-null", "if ( oparg & 1 )"),
        ("load-attr-owner-borrow", "PyStackRef_AsPyObjectBorrow ( owner )"),
        ("load-attr-inline-byte-offset", ") + offset )"),
        ("load-attr-slot-byte-offset", "owner_o + index"),
        ("load-attr-managed-dict", "_PyObject_GetManagedDict ( owner_o )"),
        ("load-attr-dict-keys", "dict -> ma_keys"),
        ("load-attr-frame-name", "GETITEM ( FRAME_CO_NAMES , oparg >> 1 )"),
        ("load-attr-unicode-entry", "DK_UNICODE_ENTRIES"),
        ("load-attr-module-default-getattro", "PyModule_Type . tp_getattro"),
        ("load-attr-module-dict", "PyModuleObject * ) owner_o ) -> md_dict"),
        ("load-attr-keys-version", "keys -> dk_version"),
        ("load-attr-return-owner", "o = owner"),
        (
            "load-attr-non-method-oparg",
            "assert ( ( oparg & 1 ) == 0 )",
        ),
        (
            "load-attr-callable-exact-python-function",
            "& PyFunction_Type",
        ),
        ("load-attr-callable-function-version", "f -> func_version"),
        ("load-attr-callable-code", "f -> func_code"),
        ("load-attr-callable-frame-push", "_PyFrame_PushUnchecked"),
        ("load-attr-callable-one-positional", ", 1 , frame )"),
        ("load-attr-callable-two-positional", ", 2 , frame )"),
        (
            "load-attr-callable-owner-argument",
            "pushed_frame -> localsplus [ 0 ] = owner",
        ),
        (
            "load-attr-callable-name-argument",
            "pushed_frame -> localsplus [ 1 ] = PyStackRef_FromPyObjectNew ( name )",
        ),
        ("load-attr-callable-save-return-offset", "frame -> return_offset"),
        (
            "load-attr-callable-recursion-accounting",
            "py_recursion_remaining --",
        ),
        ("load-attr-descriptor-present", "assert ( descr != NULL )"),
        (
            "load-attr-method-descriptor",
            "Py_TPFLAGS_METHOD_DESCRIPTOR",
        ),
        ("load-attr-method-oparg", "assert ( oparg & 1 )"),
        ("load-attr-zero-dict-offset", "tp_dictoffset == 0"),
        (
            "load-attr-cached-descriptor-result",
            "attr = PyStackRef_FromPyObjectNew ( descr )",
        ),
        ("load-attr-return-self", "self = owner"),
    )
    return tuple(
        name
        for name, fragment in vocabulary
        if (
            has_reviewed_frame_stack_sync
            if name == "frame-sync-stack"
            else fragment in body
        )
        and (not name.startswith("getitem-") or rule.family == "BINARY_OP")
        and (not name.startswith("load-global-") or rule.family == "LOAD_GLOBAL")
        and (not name.startswith("load-attr-") or rule.family == "LOAD_ATTR")
        and (not name.startswith("load-const-") or rule.family == "LOAD_CONST")
        and (not name.startswith("store-attr-") or rule.family == "STORE_ATTR")
        and (
            not name.startswith("control-")
            or rule.family in {"JUMP_BACKWARD", "RESUME"}
        )
        and (not name.startswith("send-") or rule.family == "SEND")
        and (
            not name.startswith("iterator-")
            or rule.family in {"GET_ITER", "FOR_ITER"}
        )
        and (
            not name.startswith("store-subscr-")
            or rule.family == "STORE_SUBSCR"
        )
        and (
            not name.startswith("contains-")
            or rule.family == "CONTAINS_OP"
        )
        and (
            not name.startswith("unicode-add-")
            or (
                rule.family == "BINARY_OP"
                and (
                    "PyUnicode_Concat" in body
                    or "PyUnicode_Append" in body
                )
            )
        )
        and (
            name != "unicode-add-close-left-before-append"
            or "PyUnicode_Append" in body
        )
        and (
            not name.startswith("binary-extend-")
            or (
                rule.family == "BINARY_OP"
                and "d -> action ( left_o , right_o )" in body
            )
        )
        and (
            not name.startswith("super-")
            or rule.family == "LOAD_SUPER_ATTR"
        )
        and (
            not name.startswith("call-")
            or rule.family in {"CALL", "CALL_KW", "CALL_FUNCTION_EX"}
        )
        and (
            name
            not in {
                "call-builtin-fast-direct-cast",
                "call-builtin-fast-keywords-direct-cast",
            }
            or any(
                guard.predicate == "PyCFunction_CheckExact"
                for guard in rule.guards
            )
        )
        and (
            name
            not in {
                "call-stackrefs-to-pyobjects",
                "call-stackrefs-to-pyobjects-cleanup",
            }
            or any(
                guard.predicate == "PyCFunction_CheckExact"
                or (
                    guard.predicate == "Py_IS_TYPE"
                    and "PyMethodDescr_Type" in guard.condition
                )
                for guard in rule.guards
            )
            or (
                "PyObject_Vectorcall (" in body
                and any(
                    "PyFunction_Check" in guard.condition
                    for guard in rule.guards
                )
                and any(
                    "PyMethod_Type" in guard.condition
                    for guard in rule.guards
                )
            )
        )
    )


def normalize_rule(
    rule: SpecializationRule,
    generic_evidence: GenericOperationEvidence | None = None,
    unpack_evidence: UnpackSequenceEvidence | None = None,
    truth_evidence: TruthinessEvidence | None = None,
    comparison_evidence: ComparisonEvidence | None = None,
    subscript_evidence: SubscriptEvidence | None = None,
    construction_evidence: ConstructionEvidence | None = None,
) -> NormalizedRule:
    guard_uops = {guard.uop for guard in rule.guards}
    selector_operation_evidence = tuple(
        (operation, provenance)
        for operation, provenance in (
            (None if generic_evidence is None else generic_evidence.operation,
             () if generic_evidence is None else generic_evidence.provenance),
            (None if unpack_evidence is None else unpack_evidence.generic_operation,
             () if unpack_evidence is None else unpack_evidence.provenance),
            (None if truth_evidence is None else truth_evidence.generic_operation,
             () if truth_evidence is None else truth_evidence.provenance),
            (None if comparison_evidence is None else comparison_evidence.generic_operation,
             () if comparison_evidence is None else comparison_evidence.provenance),
            (None if subscript_evidence is None else subscript_evidence.generic_operation,
             () if subscript_evidence is None else subscript_evidence.provenance),
        )
        if operation is not None
    )
    selector_operations = {
        operation for operation, _ in selector_operation_evidence
    }
    if len(selector_operations) > 1:
        raise ValueError(
            "selector evidence disagrees on generic operation: "
            f"{sorted(selector_operations)}"
        )
    selector_operation = next(iter(selector_operations), None)
    construction_operation = (
        None
        if construction_evidence is None
        else construction_evidence.generic_operation
    )
    generic_operation = construction_operation or selector_operation
    layered_selector_operation = (
        selector_operation
        if construction_operation is not None
        and selector_operation is not None
        and selector_operation != construction_operation
        else None
    )
    generic_operation_provenance = tuple(
        item
        for _, provenance in (
            (
                construction_operation,
                ()
                if construction_evidence is None
                else construction_evidence.provenance,
            ),
            *selector_operation_evidence,
        )
        if _ is not None
        for item in provenance
    )

    guard_directed_source = (
        None
        if construction_evidence is None
        else construction_evidence.guard_directed_source
    )
    construction_source_binding_sha256 = (
        None
        if guard_directed_source is None
        else hashlib.sha256(
            json.dumps(
                {
                    "transition_kind": guard_directed_source.transition_kind,
                    "semantic_atoms": sorted(
                        guard_directed_source.semantic_atoms
                    ),
                    "frontier_contracts": list(
                        guard_directed_source.frontier_contracts
                    ),
                    "source_effect_semantic_hashes": sorted(
                        construction_evidence.source_effect_semantic_hashes
                    ),
                    "atomic_contract_hashes": sorted(
                        construction_evidence.atomic_contract_hashes
                    ),
                    "source_content_hashes": sorted(
                        construction_evidence.source_content_hashes
                    ),
                    "interprocedural_binding_hashes": sorted(
                        construction_evidence.interprocedural_binding_hashes
                    ),
                },
                sort_keys=True,
                separators=(",", ":"),
            ).encode()
        ).hexdigest()
    )


    def role_for_uop(uop: str) -> str:
        if uop == rule.fast_action.uop:
            return "action"
        if uop in guard_uops:
            return "guard"
        return "auxiliary"

    return NormalizedRule(
        schema_version=NSIR_SCHEMA_VERSION,
        opcode=rule.name,
        opcode_number=rule.opcode,
        source_version=rule.source.cpython_version,
        source_commit=rule.source.commit,
        source_file=rule.source.file,
        source_line=rule.source.line,
        family=rule.family,
        deopt_target=rule.deopt.target,
        generic_operation=generic_operation,
        selector_operation=layered_selector_operation,
        generic_operation_provenance=generic_operation_provenance,
        sequence_container=(
            None if unpack_evidence is None else unpack_evidence.container_kind
        ),
        sequence_arity_mode=(
            None if unpack_evidence is None else unpack_evidence.arity_mode
        ),
        sequence_fixed_arity=(
            None if unpack_evidence is None else unpack_evidence.fixed_arity
        ),
        sequence_evidence_provenance=(
            () if unpack_evidence is None else unpack_evidence.provenance
        ),
        truth_value_domain=(
            None if truth_evidence is None else truth_evidence.value_domain
        ),
        truth_selector_predicate=(
            None if truth_evidence is None else truth_evidence.selector_predicate
        ),
        truth_selector_semantic_id=(
            None
            if truth_evidence is None
            else truth_evidence.selector_semantic_id
        ),
        truth_selector_semantic_sha256=(
            None
            if truth_evidence is None
            else truth_evidence.selector_semantic_sha256
        ),
        truth_evidence_provenance=(
            () if truth_evidence is None else truth_evidence.provenance
        ),
        comparison_value_domain=(
            None
            if comparison_evidence is None
            else comparison_evidence.value_domain
        ),
        comparison_selector_invariant=(
            None
            if comparison_evidence is None
            else comparison_evidence.selector_invariant
        ),
        comparison_evidence_provenance=(
            ()
            if comparison_evidence is None
            else comparison_evidence.provenance
        ),
        subscript_variant_id=(
            None if subscript_evidence is None else subscript_evidence.variant_id
        ),
        subscript_evidence_provenance=(
            () if subscript_evidence is None else subscript_evidence.provenance
        ),
        construction_kind=(
            None
            if construction_evidence is None
            else construction_evidence.evidence_kind
        ),
        construction_variant_id=(
            None
            if construction_evidence is None
            else construction_evidence.variant_id
        ),
        construction_installation_invariant=(
            None
            if construction_evidence is None
            else construction_evidence.installation_invariant
        ),
        construction_producer_consumer_protocol=(
            None
            if construction_evidence is None
            else construction_evidence.producer_consumer_protocol
        ),
        construction_stability_protocol=(
            None
            if construction_evidence is None
            else construction_evidence.stability_protocol
        ),
        construction_execution_protocol=(
            None
            if construction_evidence is None
            else construction_evidence.execution_protocol
        ),
        construction_semantic_digest=(
            None
            if construction_evidence is None
            else construction_evidence.semantic_digest
        ),
        construction_source_effect_semantic_hashes=(
            ()
            if construction_evidence is None
            else construction_evidence.source_effect_semantic_hashes
        ),
        construction_atomic_contract_hashes=(
            ()
            if construction_evidence is None
            else construction_evidence.atomic_contract_hashes
        ),
        construction_source_content_hashes=(
            ()
            if construction_evidence is None
            else construction_evidence.source_content_hashes
        ),
        construction_interprocedural_binding_hashes=(
            ()
            if construction_evidence is None
            else construction_evidence.interprocedural_binding_hashes
        ),
        construction_transition_kind=(
            None
            if guard_directed_source is None
            else guard_directed_source.transition_kind
        ),
        construction_source_semantic_atoms=(
            ()
            if guard_directed_source is None
            else tuple(sorted(guard_directed_source.semantic_atoms))
        ),
        construction_frontier_contracts=(
            ()
            if guard_directed_source is None
            else guard_directed_source.frontier_contracts
        ),
        construction_source_binding_sha256=(
            construction_source_binding_sha256
        ),
        construction_source_projection_valid=(
            True
            if construction_evidence is None
            else construction_evidence_is_coherent(
                construction_evidence, rule
            )
        ),
        construction_evidence_provenance=(
            ()
            if construction_evidence is None
            else construction_evidence.provenance
        ),
        construction_failure_witness_theorem=(
            None if construction_evidence is None
            else construction_evidence.failure_witness_theorem
        ),
        construction_failure_state_predicate=(
            None if construction_evidence is None
            else construction_evidence.failure_state_predicate
        ),
        construction_failure_generic_observation=(
            None if construction_evidence is None
            else construction_evidence.failure_generic_observation
        ),
        construction_failure_specialized_observation=(
            None if construction_evidence is None
            else construction_evidence.failure_specialized_observation
        ),
        construction_bug_classification=(
            None if construction_evidence is None
            else construction_evidence.bug_classification
        ),
        guards=tuple(
            NormalizedGuard(
                exit_kind=guard.exit_kind,
                predicate=guard.predicate,
                condition=None if guard.predicate is not None else guard.condition,
                stack_offsets=guard.stack_offsets,
                physical_offsets=guard.stack_offset_expressions,
                semantic_kind=_guard_semantic_kind(
                    guard.predicate,
                    guard.condition,
                    rule.family,
                    guard.exit_kind,
                    guard.predicate_semantic_id,
                    guard.predicate_semantic_sha256,
                    guard.condition_semantic_id,
                    guard.condition_semantic_sha256,
                ),
                predicate_semantic_id=guard.predicate_semantic_id,
                predicate_semantic_sha256=(
                    guard.predicate_semantic_sha256
                ),
                condition_semantic_id=guard.condition_semantic_id,
                condition_semantic_sha256=(
                    guard.condition_semantic_sha256
                ),
            )
            for guard in rule.guards
        ),
        parts=tuple(_part(rule, part) for part in rule.parts),
        exits=tuple(
            NormalizedExit(
                role=role_for_uop(item.uop),
                exit_kind=item.exit_kind,
                classification=item.classification,
            )
            for item in rule.exits
        ),
        runtime_effects=tuple(
            NormalizedEffect(
                role=role_for_uop(item.uop),
                primitive=item.primitive,
                classification=item.classification,
            )
            for item in rule.runtime_effects
        ),
        counter_effects=tuple(
            NormalizedCounterEffect(
                role=role_for_uop(getattr(part, "name", "")),
                access_kind=access.access_kind,
                delta=access.delta,
                conditional=bool(access.condition),
            )
            for part in rule.parts
            for access in getattr(part, "state_counter_accesses", ())
        ),
        action=NormalizedAction(
            kind=rule.fast_action.kind,
            semantic_boundary=_semantic_boundary(rule),
            semantic_operation=rule.fast_action.semantic_operation,
            helper=rule.fast_action.helper,
            input_arity=len(rule.fast_action.inputs),
            output_arity=len(rule.fast_action.outputs),
            trusted_contract=rule.fast_action.trusted_contract,
            semantic_features=_action_features(rule),
            resource_features=_action_resource_features(rule),
            preconditions=tuple(
                NormalizedActionPrecondition(
                    predicate=precondition.predicate,
                    semantic_kind=_action_precondition_semantic_kind(
                        precondition
                    ),
                    stack_offsets=precondition.stack_offsets,
                    physical_offsets=(
                        precondition.stack_offset_expressions
                    ),
                    condition=(
                        precondition.condition
                        if _action_precondition_semantic_kind(precondition)
                        in {
                            "unresolved",
                            "predicate-semantic-binding-mismatch",
                        }
                        else None
                    ),
                    predicate_semantic_id=(
                        precondition.predicate_semantic_id
                    ),
                    predicate_semantic_sha256=(
                        precondition.predicate_semantic_sha256
                    ),
                )
                for precondition in rule.fast_action.preconditions
            ),
            output_origins=_action_output_origins(rule),
        ),
    )
