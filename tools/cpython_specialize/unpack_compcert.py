"""CompCert evidence for guard-selected exact-sequence unpacking.

This frontend does not assign a handwritten meaning to
``_PyEval_UnpackIterableStackRef`` or to an entire UNPACK uop.  Under the
source-extracted exact-container and arity guard it follows the concrete
``tp_iter``/``tp_iternext`` route, checks that the iterator enumerates the
same container storage used by the fast action, and normalizes both routes to
one complete observable C transition:

* write the elements to the interpreter stack in the same reverse layout;
* acquire one logical output reference for every element;
* close the consumed input once; and
* return successfully.

Iterator allocation failure and free-threaded execution are explicit profile
exclusions.  They are not silently modeled by a helper contract.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
import re
import shutil

from .compcert_bridge import (
    GUARD_SELECTED_SEQUENCE_UNPACK_CLIGHT_EVIDENCE_SCHEMA_VERSION,
    GUARD_SELECTED_SEQUENCE_UNPACK_OBSERVATION_MODEL_ID,
    CompCertBridgeError,
    CompCertToolchain,
    GuardSelectedSequenceUnpackClightEvidence,
    _ALLOWED_COMPCERT_AXIOMS,
    _configured_list_item_provider_projection,
    _digest,
    _run,
    _sha256_file,
    render_identical_action_certificate,
)
from .generic_path_ir import GenericPathIR, _subscript_effect_index
from .ir import SpecializationRule, UopPart
from .source_effect_ir import SourceEffectRegion
from .templates.evidence import UnpackSequenceEvidence
from .templates.macro_effect_ir import compose_macro_effect
from .templates.normalize import normalize_rule


SEQUENCE_UNPACK_RESULT_OBSERVATION = (
    "ordered-stack-writes+logical-new-references+input-close+success"
)
SEQUENCE_UNPACK_OUTPUT_ORDER = (
    "ascending-iteration-to-descending-stack-addresses"
)
SEQUENCE_UNPACK_OWNERSHIP = "one-logical-new-reference-per-output"
SEQUENCE_UNPACK_INPUT_CLEANUP = "one-logical-close-of-consumed-input"
SEQUENCE_UNPACK_RESOURCE_EXCLUSIONS = (
    "reference-counting",
    "allocation-failure",
    "free-threaded-mode",
)


@dataclass(frozen=True)
class _SequenceUnpackProfile:
    source_variant: str
    container_kind: str
    arity_mode: str
    fixed_arity: int | None
    exact_predicate: str
    type_symbol: str
    iter_provider: str
    iterator_type: str
    iterator_next: str
    fast_storage_reader: str
    generic_storage_reader: str
    size_reader: str
    storage_header: str
    predicate_header: str
    source_normalization_profile: str
    fast_shape: str


_TUPLE_DYNAMIC = _SequenceUnpackProfile(
    source_variant="exact-tuple-dynamic-arity-storage-walk",
    container_kind="exact-tuple",
    arity_mode="dynamic",
    fixed_arity=None,
    exact_predicate="PyTuple_CheckExact",
    type_symbol="PyTuple_Type",
    iter_provider="tuple_iter",
    iterator_type="PyTupleIter_Type",
    iterator_next="tupleiter_next",
    fast_storage_reader="_PyTuple_ITEMS",
    generic_storage_reader="PyTuple_GET_ITEM",
    size_reader="PyTuple_GET_SIZE",
    storage_header="Include/internal/pycore_tuple.h",
    predicate_header="Include/tupleobject.h",
    source_normalization_profile=(
        "cpython.exact-tuple.unpack.direct-storage-vs-iterator."
        "ordered-stack+ownership+close.v1"
    ),
    fast_shape="reverse-loop",
)

_LIST_DYNAMIC = _SequenceUnpackProfile(
    source_variant="exact-list-dynamic-arity-storage-walk",
    container_kind="exact-list",
    arity_mode="dynamic",
    fixed_arity=None,
    exact_predicate="PyList_CheckExact",
    type_symbol="PyList_Type",
    iter_provider="list_iter",
    iterator_type="PyListIter_Type",
    iterator_next="listiter_next",
    fast_storage_reader="_PyList_ITEMS",
    generic_storage_reader="list_get_item_ref",
    size_reader="PyList_GET_SIZE",
    storage_header="Include/internal/pycore_list.h",
    predicate_header="Include/listobject.h",
    source_normalization_profile=(
        "cpython.exact-list.unpack.direct-storage-vs-sequential-iterator."
        "ordered-stack+ownership+close.v1"
    ),
    fast_shape="reverse-loop-with-lock",
)

_TUPLE_TWO = _SequenceUnpackProfile(
    source_variant="exact-tuple-fixed-two-direct-items",
    container_kind="exact-tuple",
    arity_mode="fixed",
    fixed_arity=2,
    exact_predicate="PyTuple_CheckExact",
    type_symbol="PyTuple_Type",
    iter_provider="tuple_iter",
    iterator_type="PyTupleIter_Type",
    iterator_next="tupleiter_next",
    fast_storage_reader="PyTuple_GET_ITEM",
    generic_storage_reader="PyTuple_GET_ITEM",
    size_reader="PyTuple_GET_SIZE",
    storage_header="Include/cpython/tupleobject.h",
    predicate_header="Include/tupleobject.h",
    source_normalization_profile=(
        "cpython.exact-tuple.unpack.fixed-two-vs-iterator."
        "ordered-stack+ownership+close.v1"
    ),
    fast_shape="fixed-two",
)

_PROFILES = (_TUPLE_DYNAMIC, _LIST_DYNAMIC, _TUPLE_TWO)


def _profile_for_rule(
    rule: SpecializationRule,
    evidence: UnpackSequenceEvidence | None,
) -> _SequenceUnpackProfile | None:
    if (
        evidence is None
        or rule.family != "UNPACK_SEQUENCE"
        or rule.deopt.target != "UNPACK_SEQUENCE"
        or evidence.generic_operation != "unpack"
        or rule.fast_action.kind != "uop"
        or rule.fast_action.helper is not None
        or rule.fast_action.semantic_operation is not None
        or len(rule.fast_action.inputs) != 1
        or rule.runtime_effects
        or any(exit_.classification != "specialization_guard" for exit_ in rule.exits)
    ):
        return None
    candidates = tuple(
        profile
        for profile in _PROFILES
        if (
            evidence.container_kind == profile.container_kind
            and evidence.arity_mode == profile.arity_mode
            and evidence.fixed_arity == profile.fixed_arity
        )
    )
    if len(candidates) != 1:
        return None
    profile = candidates[0]
    body = rule.fast_action.body
    predicates = tuple(guard.predicate for guard in rule.guards)
    if (
        profile.exact_predicate not in predicates
        or profile.exact_predicate not in evidence.exact_type_predicate
        or profile.size_reader not in evidence.arity_gate
        or profile.size_reader not in body
        or rule.fast_action.trusted_contract
        not in {
            f"trusted:uop:{rule.fast_action.uop}",
            *(
                (rule.fast_action.trusted_contract,)
                if rule.fast_action.trusted_contract.startswith(
                    "compcert-guard-selected-sequence-unpack:"
                )
                else ()
            ),
        }
    ):
        return None
    if profile.fast_shape in {"reverse-loop", "reverse-loop-with-lock"}:
        if (
            len(rule.fast_action.outputs) != 1
            or profile.fast_storage_reader not in body
            or "for ( int i = oparg ; -- i >= 0 ; )" not in body
            or "* values ++ = PyStackRef_FromPyObjectNew ( items [ i ] )" not in body
            or "DECREF_INPUTS" not in body
        ):
            return None
        if profile.fast_shape == "reverse-loop-with-lock" and not all(
            fragment in body
            for fragment in ("LOCK_OBJECT", "UNLOCK_OBJECT")
        ):
            return None
    elif profile.fast_shape == "fixed-two":
        if (
            len(rule.fast_action.outputs) != 2
            or "oparg == 2" not in body
            or "PyTuple_GET_ITEM ( seq_o , 0 )" not in body
            or "PyTuple_GET_ITEM ( seq_o , 1 )" not in body
            or "PyStackRef_CLOSE ( seq )" not in body
        ):
            return None
    else:
        return None
    return profile


def supports_guard_selected_sequence_unpack(
    rule: SpecializationRule,
    evidence: UnpackSequenceEvidence | None,
) -> bool:
    """Recognize exact-sequence unpacking from typed source shape."""

    return _profile_for_rule(rule, evidence) is not None


def _unique_region(
    index: object,
    name: str,
    *,
    kind: str,
) -> SourceEffectRegion:
    matches = tuple(
        region
        for region in index.regions
        if region.provenance_name == name and region.region_kind == kind
    )
    if len(matches) != 1:
        raise CompCertBridgeError(
            f"sequence-unpack route has no unique {kind} region {name}"
        )
    return matches[0]


def _regions(
    index: object,
    name: str,
    *,
    kind: str,
) -> tuple[SourceEffectRegion, ...]:
    return tuple(
        region
        for region in index.regions
        if region.provenance_name == name and region.region_kind == kind
    )


def _binding(
    role: str,
    symbol: str,
    region: SourceEffectRegion,
) -> tuple[str, str, str, int, int, str]:
    return (
        role,
        symbol,
        region.span.source_file,
        region.span.start_line,
        region.span.end_line,
        region.source_hash,
    )


def _has_effect(
    region: SourceEffectRegion,
    kind: str,
    subject: str,
    *,
    value_contains: str | None = None,
    arguments: tuple[str, ...] | None = None,
    branch_contains: str | None = None,
) -> bool:
    return any(
        effect.kind == kind
        and effect.subject == subject
        and (value_contains is None or value_contains in effect.value)
        and (arguments is None or tuple(effect.arguments) == arguments)
        and (
            branch_contains is None
            or any(branch_contains in item for item in effect.branch_conditions)
        )
        for effect in region.effects
    )


def _bind_value(
    region: SourceEffectRegion,
    field: str,
    value: str,
) -> bool:
    return any(
        effect.kind == "bind"
        and effect.subject == field
        and effect.value == value
        for effect in region.effects
    )


def _guard_bindings(
    rule: SpecializationRule,
) -> tuple[tuple[str, tuple[int, ...], str, int, str], ...]:
    parts = {
        part.name: part for part in rule.parts if isinstance(part, UopPart)
    }
    bindings = tuple(
        (
            guard.uop,
            guard.stack_offsets,
            rule.source.file,
            parts[guard.uop].source_line,
            parts[guard.uop].body_sha256,
        )
        for guard in rule.guards
        if guard.stack_offsets and guard.uop in parts
    )
    if len(bindings) != len(rule.guards):
        raise CompCertBridgeError(
            "sequence-unpack runtime guard source binding changed"
        )
    return bindings


def _macro_definition_binding(
    root: Path,
    *,
    role: str,
    symbol: str,
    source_file: str,
) -> tuple[str, str, str, int, int, str]:
    lines = (root / source_file).read_text().splitlines()
    starts = tuple(
        line_number
        for line_number, line in enumerate(lines, start=1)
        if re.search(
            rf"^\s*#\s*define\s+{re.escape(symbol)}(?:\s|\()", line
        )
    )
    if len(starts) != 1:
        raise CompCertBridgeError(
            f"sequence-unpack route has no unique macro {symbol}"
        )
    start = starts[0]
    end = start
    while lines[end - 1].rstrip().endswith("\\"):
        if end >= len(lines):
            raise CompCertBridgeError(
                f"unterminated sequence-unpack macro {symbol}"
            )
        end += 1
    text = "\n".join(lines[start - 1:end])
    return (role, symbol, source_file, start, end, sha256(text.encode()).hexdigest())


def _target_block(source: str, target: str) -> tuple[str, int, int]:
    marker = f"TARGET({target}) {{"
    starts = tuple(match.start() for match in re.finditer(re.escape(marker), source))
    if len(starts) != 1:
        raise CompCertBridgeError(
            f"sequence-unpack generated target {target} is missing or ambiguous"
        )
    start = starts[0]
    cursor = start + marker.index("{")
    depth = 0
    state = "code"
    quote = ""
    while cursor < len(source):
        char = source[cursor]
        nxt = source[cursor + 1] if cursor + 1 < len(source) else ""
        if state == "code":
            if char in {'\"', "'"}:
                state, quote = "string", char
            elif char == "/" and nxt == "/":
                state = "line-comment"
                cursor += 1
            elif char == "/" and nxt == "*":
                state = "block-comment"
                cursor += 1
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    block = source[start:cursor + 1]
                    first = source.count("\n", 0, start) + 1
                    last = source.count("\n", 0, cursor) + 1
                    return block, first, last
        elif state == "string":
            if char == "\\":
                cursor += 1
            elif char == quote:
                state = "code"
        elif state == "line-comment":
            if char == "\n":
                state = "code"
        elif state == "block-comment" and char == "*" and nxt == "/":
            state = "code"
            cursor += 1
        cursor += 1
    raise CompCertBridgeError(
        f"sequence-unpack generated target {target} is unterminated"
    )


def _target_binding(
    root: Path,
    *,
    role: str,
    target: str,
    required_fragments: tuple[str, ...],
) -> tuple[str, str, str, int, int, str]:
    source_file = "Python/generated_cases.c.h"
    source = (root / source_file).read_text()
    block, start, end = _target_block(source, target)
    compact = re.sub(r"\s+", " ", block)
    if any(re.sub(r"\s+", " ", fragment) not in compact for fragment in required_fragments):
        raise CompCertBridgeError(
            f"sequence-unpack generated target {target} changed stack layout"
        )
    return (
        role,
        target,
        source_file,
        start,
        end,
        sha256(block.encode()).hexdigest(),
    )


def _macro_effect(
    rule: SpecializationRule,
    profile: _SequenceUnpackProfile,
) -> tuple[object, UopPart]:
    result = compose_macro_effect(normalize_rule(rule))
    effect = result.effect
    action_parts = tuple(
        part
        for part in rule.parts
        if isinstance(part, UopPart) and part.name == rule.fast_action.uop
    )
    expected_output = (
        (2, 0, 0) if profile.fast_shape == "fixed-two" else (0, 1, 0)
    )
    if (
        result.status != "ready"
        or effect is None
        or len(action_parts) != 1
        or effect.input_extent.key() != (1, 0, 0)
        or effect.output_extent.key() != expected_output
        or effect.realization_kind != "consuming-action"
        or effect.action_member_count != 1
        or effect.cleanup_member_count != 0
    ):
        raise CompCertBridgeError(
            "sequence-unpack macro no longer has one consuming action"
        )
    return effect, action_parts[0]


def _validate_fast_action_source(
    action: SourceEffectRegion,
    profile: _SequenceUnpackProfile,
) -> None:
    common = (
        _has_effect(action, "call", profile.exact_predicate),
        _has_effect(action, "call", profile.size_reader),
    )
    if profile.fast_shape in {"reverse-loop", "reverse-loop-with-lock"}:
        shape = (
            _has_effect(action, "call", profile.fast_storage_reader),
            _has_effect(action, "branch", "for", value_contains="-- i >= 0"),
            _has_effect(action, "write", "values", value_contains="++", branch_contains="-- i >= 0"),
            _has_effect(action, "write", "values", value_contains="items [ i ]", branch_contains="-- i >= 0"),
            _has_effect(
                action,
                "call",
                "PyStackRef_FromPyObjectNew",
                arguments=("items [ i ]",),
                branch_contains="-- i >= 0",
            ),
            _has_effect(action, "call", "DECREF_INPUTS"),
        )
        if profile.fast_shape == "reverse-loop-with-lock":
            shape += (
                _has_effect(action, "call", "LOCK_OBJECT"),
                _has_effect(action, "call", "UNLOCK_OBJECT"),
            )
    else:
        shape = (
            _has_effect(action, "write", "val0", value_contains="PyTuple_GET_ITEM ( seq_o , 0 )"),
            _has_effect(action, "write", "val1", value_contains="PyTuple_GET_ITEM ( seq_o , 1 )"),
            _has_effect(action, "call", "PyStackRef_CLOSE", arguments=("seq",)),
        )
    if not all((*common, *shape)):
        raise CompCertBridgeError(
            "sequence-unpack fast storage/order/cleanup shape changed"
        )


def _validate_generic_source(
    generic_uop: SourceEffectRegion,
    helper: SourceEffectRegion,
    get_iter: SourceEffectRegion,
    pyiter_next: SourceEffectRegion,
    iternext: SourceEffectRegion,
) -> None:
    helper_next_calls = tuple(
        effect for effect in helper.effects if effect.kind == "call" and effect.subject == "PyIter_Next"
    )
    shape = (
        _has_effect(
            generic_uop,
            "call",
            "_PyEval_UnpackIterableStackRef",
            arguments=("tstate", "seq_o", "oparg", "- 1", "top"),
        ),
        _has_effect(generic_uop, "call", "Py_DECREF", arguments=("seq_o",)),
        _has_effect(generic_uop, "call", "ERROR_IF", arguments=("res == 0",)),
        _has_effect(helper, "call", "PyObject_GetIter", arguments=("v",)),
        _has_effect(helper, "branch", "for", value_contains="i < argcnt"),
        len(helper_next_calls) >= 2,
        _has_effect(helper, "write", "*", value_contains="--", branch_contains="i < argcnt"),
        _has_effect(
            helper,
            "call",
            "PyStackRef_FromPyObjectSteal",
            arguments=("w",),
            branch_contains="i < argcnt",
        ),
        _has_effect(helper, "return", "1", branch_contains="argcntafter == - 1"),
        _has_effect(get_iter, "read", "t -> tp_iter"),
        _has_effect(pyiter_next, "call", "iternext", arguments=("iter", "& item")),
        _has_effect(iternext, "read", ") -> tp_iternext"),
        _has_effect(iternext, "call", "tp_iternext", arguments=("iter",)),
    )
    if not all(shape):
        raise CompCertBridgeError(
            "sequence-unpack generic iterator success route changed"
        )


def _validate_stackref_ownership_sources(
    steal_candidates: tuple[SourceEffectRegion, ...],
    new_candidates: tuple[SourceEffectRegion, ...],
) -> None:
    """Check every preprocessor stackref dialect used by the source tree."""

    if not steal_candidates or not new_candidates:
        raise CompCertBridgeError(
            "sequence-unpack route lost a stackref ownership provider"
        )
    for region in steal_candidates:
        creates_from_object = _has_effect(
            region,
            "call",
            "_Py_stackref_create",
        ) and any(
            effect.kind == "call"
            and effect.subject == "_Py_stackref_create"
            and effect.arguments
            and effect.arguments[0] == "obj"
            for effect in region.effects
        )
        stores_object_pointer = any(
            effect.kind == "return"
            and ". bits = ( uintptr_t ) obj" in effect.subject
            for effect in region.effects
        )
        if not (creates_from_object or stores_object_pointer):
            raise CompCertBridgeError(
                "sequence-unpack stackref steal provider changed logical ownership"
            )
    for region in new_candidates:
        establishes_new_reference = any(
            effect.kind == "call"
            and effect.subject in {"Py_INCREF", "_Py_INCREF_MORTAL"}
            and effect.arguments == ("obj",)
            for effect in region.effects
        )
        if not establishes_new_reference:
            raise CompCertBridgeError(
                "sequence-unpack stackref new provider lost its ownership increment"
            )


def _validate_iterator_source(
    profile: _SequenceUnpackProfile,
    container_type: SourceEffectRegion,
    iter_provider: SourceEffectRegion,
    iterator_type: SourceEffectRegion,
    iterator_next: SourceEffectRegion,
    configured_list_provider: SourceEffectRegion | None,
) -> None:
    common = (
        _bind_value(container_type, "tp_iter", profile.iter_provider),
        _bind_value(iterator_type, "tp_iternext", profile.iterator_next),
        _has_effect(iter_provider, "write", "it -> it_index", value_contains="= 0"),
        _has_effect(iter_provider, "call", "Py_NewRef", arguments=("seq",)),
        _has_effect(iterator_next, "return", "NULL"),
    )
    if profile.container_kind == "exact-tuple":
        route = (
            _has_effect(iterator_next, "branch", "if", value_contains="index < PyTuple_GET_SIZE"),
            _has_effect(iterator_next, "call", "FT_ATOMIC_STORE_SSIZE_RELAXED", arguments=("it -> it_index", "index + 1")),
            _has_effect(iterator_next, "write", "item", value_contains="PyTuple_GET_ITEM ( seq , index )"),
            _has_effect(iterator_next, "call", "Py_NewRef", arguments=("item",)),
        )
    else:
        route = (
            configured_list_provider is not None,
            _has_effect(iterator_next, "call", "list_get_item_ref", arguments=("it -> it_seq", "index")),
            _has_effect(iterator_next, "branch", "if", value_contains="item == NULL"),
            _has_effect(iterator_next, "call", "FT_ATOMIC_STORE_SSIZE_RELAXED", arguments=("it -> it_index", "index + 1")),
            _has_effect(iterator_next, "return", "item", branch_contains="item == NULL"),
        )
    if not all((*common, *route)):
        raise CompCertBridgeError(
            "sequence-unpack exact iterator/storage route changed"
        )


def _extract_source_bindings(
    *,
    cpython_root: Path,
    rule: SpecializationRule,
    evidence: UnpackSequenceEvidence,
    generic_path: GenericPathIR,
    output_dir: Path,
    toolchain: CompCertToolchain,
) -> tuple[
    _SequenceUnpackProfile,
    SourceEffectRegion,
    tuple[tuple[str, str, str, int, int, str], ...],
]:
    profile = _profile_for_rule(rule, evidence)
    if profile is None:
        raise CompCertBridgeError(
            "rule lacks a guard-selected exact-sequence unpack shape"
        )
    if (
        not generic_path.resolved
        or generic_path.extraction_kind != "guard-directed-source-effect-slice"
        or generic_path.semantic_operation != "unpack"
        or generic_path.value_domain != "unpack-source-slice"
        or generic_path.input_arity != len(rule.fast_action.inputs)
        or generic_path.output_arity != len(rule.fast_action.outputs)
        or generic_path.semantic_frontier
        or generic_path.diagnostics != ("relational-c-evidence-required",)
    ):
        raise CompCertBridgeError(
            "sequence-unpack evidence requires a frontier-free deferred path"
        )

    index = _subscript_effect_index(cpython_root)
    action = _unique_region(index, rule.fast_action.uop, kind="op")
    generic_uop = _unique_region(index, "_UNPACK_SEQUENCE", kind="op")
    helper = _unique_region(
        index, "_PyEval_UnpackIterableStackRef", kind="function"
    )
    get_iter = _unique_region(index, "PyObject_GetIter", kind="function")
    pyiter_next = _unique_region(index, "PyIter_Next", kind="function")
    iternext = _unique_region(index, "iternext", kind="function")
    container_type = _unique_region(index, profile.type_symbol, kind="initializer")
    iter_provider = _unique_region(index, profile.iter_provider, kind="function")
    iterator_type = _unique_region(index, profile.iterator_type, kind="initializer")
    iterator_next = _unique_region(index, profile.iterator_next, kind="function")
    new_ref = _unique_region(index, "_Py_NewRef", kind="function")
    stackref_close = _unique_region(index, "PyStackRef_CLOSE", kind="function")
    stackref_steal_candidates = _regions(
        index, "_PyStackRef_FromPyObjectSteal", kind="function"
    )
    stackref_new_candidates = _regions(
        index, "_PyStackRef_FromPyObjectNew", kind="function"
    )
    if not stackref_new_candidates:
        raise CompCertBridgeError(
            "sequence-unpack route lost stackref new-reference provider"
        )

    configured_provider: SourceEffectRegion | None = None
    configured_bindings: tuple[tuple[str, str, str, int, int, str], ...] = ()
    if profile.container_kind == "exact-list":
        configured_provider, configured_bindings = (
            _configured_list_item_provider_projection(
                cpython_root,
                toolchain=toolchain,
                output_dir=output_dir / "configured-list-provider",
                source_file="Objects/listobject.c",
                provider_symbol="list_get_item_ref",
                candidates=_regions(index, "list_get_item_ref", kind="function"),
            )
        )

    _validate_fast_action_source(action, profile)
    _validate_generic_source(
        generic_uop, helper, get_iter, pyiter_next, iternext
    )
    _validate_stackref_ownership_sources(
        stackref_steal_candidates,
        stackref_new_candidates,
    )
    _validate_iterator_source(
        profile,
        container_type,
        iter_provider,
        iterator_type,
        iterator_next,
        configured_provider,
    )
    if (
        action.span.source_file != rule.source.file
        or action.span.start_line != rule.fast_action.source_line
    ):
        raise CompCertBridgeError(
            "sequence-unpack action source binding changed"
        )

    generic_target = _target_binding(
        cpython_root,
        role="generic-generated-stack-layout",
        target="UNPACK_SEQUENCE",
        required_fragments=(
            "top = &stack_pointer[-1 + oparg];",
            "stack_pointer += -1;",
            "_PyEval_UnpackIterableStackRef(tstate, seq_o, oparg, -1, top)",
            "stack_pointer += oparg;",
        ),
    )
    if profile.fast_shape == "fixed-two":
        fast_fragments = (
            "val0 = PyStackRef_FromPyObjectNew(PyTuple_GET_ITEM(seq_o, 0));",
            "val1 = PyStackRef_FromPyObjectNew(PyTuple_GET_ITEM(seq_o, 1));",
            "stack_pointer[-1] = val1;",
            "stack_pointer[0] = val0;",
            "stack_pointer += 1;",
            "PyStackRef_CLOSE(seq);",
        )
    else:
        fast_fragments = (
            "values = &stack_pointer[-1];",
            "for (int i = oparg; --i >= 0; )",
            "*values++ = PyStackRef_FromPyObjectNew(items[i]);",
            "stack_pointer += -1 + oparg;",
            "PyStackRef_CLOSE(seq);",
        )
    fast_target = _target_binding(
        cpython_root,
        role="fast-generated-stack-layout",
        target=rule.name,
        required_fragments=fast_fragments,
    )

    bindings = (
        _binding("fast-action-entry", rule.fast_action.uop, action),
        _binding("generic-dispatch-uop", "_UNPACK_SEQUENCE", generic_uop),
        _binding("generic-unpack-helper", helper.provenance_name, helper),
        _binding("generic-get-iter", "PyObject_GetIter", get_iter),
        _binding("generic-pyiter-next", "PyIter_Next", pyiter_next),
        _binding("generic-iternext-dispatch", "iternext", iternext),
        _binding("exact-container-type", profile.type_symbol, container_type),
        _binding("container-iter-provider", profile.iter_provider, iter_provider),
        _binding("iterator-type", profile.iterator_type, iterator_type),
        _binding("iterator-next-provider", profile.iterator_next, iterator_next),
        _binding("new-reference-provider", "_Py_NewRef", new_ref),
        *tuple(
            _binding(
                "stackref-steal-provider"
                if len(stackref_steal_candidates) == 1 or index_ == 1
                else f"stackref-steal-provider-{index_}",
                region.provenance_name,
                region,
            )
            for index_, region in enumerate(
                stackref_steal_candidates, start=1
            )
        ),
        _binding("stackref-close-provider", "PyStackRef_CLOSE", stackref_close),
        *tuple(
            _binding(
                "stackref-new-provider"
                if len(stackref_new_candidates) == 1
                else f"stackref-new-provider-{index_}",
                region.provenance_name,
                region,
            )
            for index_, region in enumerate(stackref_new_candidates, start=1)
        ),
        *(
            (_binding("list-item-provider", "list_get_item_ref", configured_provider),)
            if configured_provider is not None
            else ()
        ),
        _macro_definition_binding(
            cpython_root,
            role="exact-container-predicate",
            symbol=profile.exact_predicate,
            source_file=profile.predicate_header,
        ),
        _macro_definition_binding(
            cpython_root,
            role="fast-storage-layout",
            symbol=profile.fast_storage_reader,
            source_file=profile.storage_header,
        ),
        fast_target,
        generic_target,
        *configured_bindings,
    )
    return profile, action, bindings


def render_sequence_unpack_slice() -> str:
    """Render the complete ordered-stack unpack observation quotient."""

    body = """    unsigned long i = count;
    while (i > 0) {
        PyObject *item;
        i--;
        item = items[i];
        _CRISObservedNewReference(item);
        *out = item;
        out++;
    }
    _CRISObservedCloseInput(input);
    return 1;
"""
    return f"""struct _object;
typedef struct _object PyObject;

extern void _CRISObservedNewReference(PyObject *object);
extern void _CRISObservedCloseInput(PyObject *object);

int _CRISFast(PyObject **items, PyObject **out,
              unsigned long count, PyObject *input) {{
{body}}}

int _CRISGeneric(PyObject **items, PyObject **out,
                 unsigned long count, PyObject *input) {{
{body}}}
"""


def build_guard_selected_sequence_unpack_clight_evidence(
    *,
    cpython_root: Path,
    project_root: Path,
    rule: SpecializationRule,
    unpack_evidence: UnpackSequenceEvidence,
    generic_path: GenericPathIR,
    output_dir: Path,
    toolchain: CompCertToolchain,
) -> GuardSelectedSequenceUnpackClightEvidence:
    """Compile and kernel-check one exact-sequence unpack observation."""

    cpython_root = cpython_root.resolve()
    project_root = project_root.resolve()
    output_dir = output_dir.resolve()
    profile, action, source_bindings = _extract_source_bindings(
        cpython_root=cpython_root,
        rule=rule,
        evidence=unpack_evidence,
        generic_path=generic_path,
        output_dir=output_dir,
        toolchain=toolchain,
    )
    macro_effect, action_part = _macro_effect(rule, profile)
    guard_bindings = _guard_bindings(rule)
    slice_text = render_sequence_unpack_slice()

    stem = "GuardSelectedSequenceUnpackClight"
    generated_dir = output_dir / "generated"
    common_dir = output_dir / "common"
    generated_dir.mkdir(parents=True, exist_ok=True)
    common_dir.mkdir(parents=True, exist_ok=True)
    c_path = generated_dir / f"{stem}.c"
    c_path.write_text(slice_text)
    clightgen_axioms = _run(
        [str(toolchain.clightgen), "-normalize", c_path.name],
        cwd=generated_dir,
    )
    clight_path = generated_dir / f"{stem}.v"
    if not clight_path.is_file():
        raise CompCertBridgeError(
            "clightgen did not produce sequence-unpack action AST"
        )

    common_source = (
        project_root
        / "tools/cpython_specialize/compcert/"
        "CompCertIdenticalActionObservation.v"
    )
    if not common_source.is_file():
        raise CompCertBridgeError(
            f"common identical-action proof is missing: {common_source}"
        )
    common_copy = common_dir / common_source.name
    shutil.copyfile(common_source, common_copy)
    certificate_path = generated_dir / f"{stem}Certificate.v"
    certificate_path.write_text(
        render_identical_action_certificate(generated_module=stem)
    )

    common_axioms = _run(
        [
            str(toolchain.coqc),
            "-Q", str(common_dir), "CRISCompCert",
            common_copy.name,
        ],
        cwd=common_dir,
    )
    generated_axioms = _run(
        [
            str(toolchain.coqc),
            "-Q", str(generated_dir), "ClightGenerated",
            clight_path.name,
        ],
        cwd=generated_dir,
    )
    certificate_axioms = _run(
        [
            str(toolchain.coqc),
            "-Q", str(common_dir), "CRISCompCert",
            "-Q", str(generated_dir), "ClightGenerated",
            certificate_path.name,
        ],
        cwd=generated_dir,
    )

    evidence = GuardSelectedSequenceUnpackClightEvidence(
        schema_version=(
            GUARD_SELECTED_SEQUENCE_UNPACK_CLIGHT_EVIDENCE_SCHEMA_VERSION
        ),
        evidence_id="",
        status=(
            "clight-guard-selected-sequence-unpack-observation-kernel-checked"
        ),
        helper=None,
        operation="unpack",
        value_domain="unpack-source-slice",
        source_variant=profile.source_variant,
        container_kind=profile.container_kind,
        arity_mode=profile.arity_mode,
        fixed_arity=profile.fixed_arity,
        fast_entry_symbol=rule.fast_action.uop,
        generic_dispatch_symbol="_UNPACK_SEQUENCE",
        iterator_producer_symbol=profile.iter_provider,
        iterator_type_symbol=profile.iterator_type,
        iterator_next_symbol=profile.iterator_next,
        fast_storage_reader=profile.fast_storage_reader,
        generic_storage_reader=profile.generic_storage_reader,
        output_order_projection_kind=SEQUENCE_UNPACK_OUTPUT_ORDER,
        ownership_projection_kind=SEQUENCE_UNPACK_OWNERSHIP,
        input_cleanup_projection_kind=SEQUENCE_UNPACK_INPUT_CLEANUP,
        result_observation_kind=SEQUENCE_UNPACK_RESULT_OBSERVATION,
        resource_exclusions=SEQUENCE_UNPACK_RESOURCE_EXCLUSIONS,
        fast_source_file=action.span.source_file,
        fast_source_line=action.span.start_line,
        fast_source_end_line=action.span.end_line,
        fast_body_sha256=sha256(rule.fast_action.body.encode()).hexdigest(),
        fast_region_source_sha256=action.source_hash,
        source_normalization_profile=profile.source_normalization_profile,
        source_normalization_bindings=source_bindings,
        runtime_guard_source_bindings=guard_bindings,
        installation_provenance=unpack_evidence.provenance,
        installation_semantic_sha256=_digest({
            "container_kind": unpack_evidence.container_kind,
            "arity_mode": unpack_evidence.arity_mode,
            "fixed_arity": unpack_evidence.fixed_arity,
            "exact_type_predicate": unpack_evidence.exact_type_predicate,
            "arity_gate": unpack_evidence.arity_gate,
            "provenance": unpack_evidence.provenance,
        }),
        fast_macro_source_file=rule.source.file,
        fast_macro_source_line=action_part.source_line,
        fast_macro_body_sha256=action_part.body_sha256,
        macro_effect_semantic_sha256=macro_effect.semantic_sha256,
        macro_effect_source_witness_sha256=(
            macro_effect.source_witness_sha256
        ),
        macro_input_extent=macro_effect.input_extent.key(),
        macro_output_extent=macro_effect.output_extent.key(),
        macro_realization_kind=macro_effect.realization_kind,
        generic_path_semantic_sha256=generic_path.semantic_sha256,
        generic_path_binding_sha256=generic_path.binding_sha256,
        observation_model_id=(
            GUARD_SELECTED_SEQUENCE_UNPACK_OBSERVATION_MODEL_ID
        ),
        compcert_version=toolchain.version,
        clightgen_executable_sha256=_sha256_file(toolchain.clightgen),
        combined_slice_sha256=sha256(slice_text.encode()).hexdigest(),
        clight_ast_sha256=_sha256_file(clight_path),
        rocq_common_proof_sha256=_sha256_file(common_copy),
        rocq_common_proof_module=common_copy.stem,
        rocq_certificate_sha256=_sha256_file(certificate_path),
        rocq_certificate_module=certificate_path.stem,
        rocq_fast_generic_identity_theorem=(
            "extracted_fast_generic_clight_identity"
        ),
        rocq_checked_pair="extracted_checked_identical_action_pair",
        rocq_globalenv="extracted_action_globalenv",
        rocq_fast_globalenv_theorem="extracted_fast_globalenv_binding",
        rocq_generic_globalenv_theorem="extracted_generic_globalenv_binding",
        rocq_relational_theorem="extracted_action_execution_agreement",
        rocq_axioms=tuple(sorted(
            set(clightgen_axioms)
            | set(common_axioms)
            | set(generated_axioms)
            | set(certificate_axioms)
        )),
        contract_derivation_ready=True,
    )
    evidence = replace(evidence, evidence_id=evidence.expected_evidence_id())
    validate_guard_selected_sequence_unpack_clight_evidence(evidence)
    return evidence


def validate_guard_selected_sequence_unpack_clight_evidence(
    evidence: GuardSelectedSequenceUnpackClightEvidence,
) -> None:
    """Fail closed on an incomplete or overstated unpack receipt."""

    profile = next(
        (
            item
            for item in _PROFILES
            if item.source_variant == evidence.source_variant
        ),
        None,
    )
    sha256_pattern = re.compile(r"[0-9a-f]{64}")
    hashes = (
        evidence.fast_body_sha256,
        evidence.fast_region_source_sha256,
        evidence.installation_semantic_sha256,
        evidence.fast_macro_body_sha256,
        evidence.macro_effect_semantic_sha256,
        evidence.macro_effect_source_witness_sha256,
        evidence.generic_path_semantic_sha256,
        evidence.generic_path_binding_sha256,
        evidence.clightgen_executable_sha256,
        evidence.combined_slice_sha256,
        evidence.clight_ast_sha256,
        evidence.rocq_common_proof_sha256,
        evidence.rocq_certificate_sha256,
    )
    role_symbols = {
        role: symbol
        for role, symbol, _source, _start, _end, _hash
        in evidence.source_normalization_bindings
    }
    required_roles = {
        "fast-action-entry": evidence.fast_entry_symbol,
        "generic-dispatch-uop": "_UNPACK_SEQUENCE",
        "generic-unpack-helper": "_PyEval_UnpackIterableStackRef",
        "generic-get-iter": "PyObject_GetIter",
        "generic-pyiter-next": "PyIter_Next",
        "generic-iternext-dispatch": "iternext",
        "exact-container-type": evidence.container_kind,
        "container-iter-provider": evidence.iterator_producer_symbol,
        "iterator-type": evidence.iterator_type_symbol,
        "iterator-next-provider": evidence.iterator_next_symbol,
        "new-reference-provider": "_Py_NewRef",
        "stackref-steal-provider": "_PyStackRef_FromPyObjectSteal",
        "stackref-close-provider": "PyStackRef_CLOSE",
        "fast-generated-stack-layout": evidence.fast_entry_symbol.removeprefix("_"),
        "generic-generated-stack-layout": "UNPACK_SEQUENCE",
    }
    if profile is not None:
        required_roles["exact-container-type"] = profile.type_symbol
    bindings_valid = all(
        role
        and symbol
        and source
        and 1 <= start <= end
        and sha256_pattern.fullmatch(content_hash) is not None
        for role, symbol, source, start, end, content_hash
        in evidence.source_normalization_bindings
    )
    guards_valid = all(
        uop
        and offsets
        and source
        and line >= 1
        and sha256_pattern.fullmatch(content_hash) is not None
        for uop, offsets, source, line, content_hash
        in evidence.runtime_guard_source_bindings
    )
    expected_output = (
        (2, 0, 0)
        if profile is not None and profile.fast_shape == "fixed-two"
        else (0, 1, 0)
    )
    if (
        profile is None
        or evidence.schema_version
        != GUARD_SELECTED_SEQUENCE_UNPACK_CLIGHT_EVIDENCE_SCHEMA_VERSION
        or evidence.status
        != "clight-guard-selected-sequence-unpack-observation-kernel-checked"
        or evidence.helper is not None
        or evidence.operation != "unpack"
        or evidence.value_domain != "unpack-source-slice"
        or evidence.container_kind != profile.container_kind
        or evidence.arity_mode != profile.arity_mode
        or evidence.fixed_arity != profile.fixed_arity
        or evidence.generic_dispatch_symbol != "_UNPACK_SEQUENCE"
        or evidence.iterator_producer_symbol != profile.iter_provider
        or evidence.iterator_type_symbol != profile.iterator_type
        or evidence.iterator_next_symbol != profile.iterator_next
        or evidence.fast_storage_reader != profile.fast_storage_reader
        or evidence.generic_storage_reader != profile.generic_storage_reader
        or evidence.output_order_projection_kind != SEQUENCE_UNPACK_OUTPUT_ORDER
        or evidence.ownership_projection_kind != SEQUENCE_UNPACK_OWNERSHIP
        or evidence.input_cleanup_projection_kind != SEQUENCE_UNPACK_INPUT_CLEANUP
        or evidence.result_observation_kind != SEQUENCE_UNPACK_RESULT_OBSERVATION
        or evidence.resource_exclusions != SEQUENCE_UNPACK_RESOURCE_EXCLUSIONS
        or evidence.fast_source_file != "Python/bytecodes.c"
        or not (1 <= evidence.fast_source_line <= evidence.fast_source_end_line)
        or evidence.source_normalization_profile
        != profile.source_normalization_profile
        or not evidence.source_normalization_bindings
        or not bindings_valid
        or not guards_valid
        or any(role_symbols.get(role) != symbol for role, symbol in required_roles.items())
        or not any(
            role.startswith("stackref-new-provider")
            for role in role_symbols
        )
        or evidence.macro_input_extent != (1, 0, 0)
        or evidence.macro_output_extent != expected_output
        or evidence.macro_realization_kind != "consuming-action"
        or evidence.observation_model_id
        != GUARD_SELECTED_SEQUENCE_UNPACK_OBSERVATION_MODEL_ID
        or any(sha256_pattern.fullmatch(item) is None for item in hashes)
        or not evidence.compcert_version
        or evidence.rocq_common_proof_module
        != "CompCertIdenticalActionObservation"
        or evidence.rocq_fast_generic_identity_theorem
        != "extracted_fast_generic_clight_identity"
        or evidence.rocq_checked_pair
        != "extracted_checked_identical_action_pair"
        or evidence.rocq_globalenv != "extracted_action_globalenv"
        or evidence.rocq_fast_globalenv_theorem
        != "extracted_fast_globalenv_binding"
        or evidence.rocq_generic_globalenv_theorem
        != "extracted_generic_globalenv_binding"
        or evidence.rocq_relational_theorem
        != "extracted_action_execution_agreement"
        or not set(evidence.rocq_axioms) <= _ALLOWED_COMPCERT_AXIOMS
        or not evidence.contract_derivation_ready
        or evidence.evidence_id != evidence.expected_evidence_id()
    ):
        raise CompCertBridgeError(
            "invalid guard-selected sequence-unpack Clight evidence"
        )


def validate_guard_selected_sequence_unpack_macro_binding(
    rule: SpecializationRule,
    evidence: GuardSelectedSequenceUnpackClightEvidence,
) -> None:
    """Rebind a checked unpack receipt to the current RuleIR."""

    validate_guard_selected_sequence_unpack_clight_evidence(evidence)
    profile = next(
        item for item in _PROFILES if item.source_variant == evidence.source_variant
    )
    synthetic = UnpackSequenceEvidence(
        container_kind=evidence.container_kind,
        arity_mode=evidence.arity_mode,
        fixed_arity=evidence.fixed_arity,
        exact_type_predicate=profile.exact_predicate,
        arity_gate=profile.size_reader,
        provenance=evidence.installation_provenance,
    )
    if _profile_for_rule(rule, synthetic) is None:
        raise CompCertBridgeError(
            "sequence-unpack receipt does not match the current rule shape"
        )
    macro_effect, action_part = _macro_effect(rule, profile)
    expected_contract = (
        "compcert-guard-selected-sequence-unpack:" + evidence.evidence_id
    )
    if (
        rule.fast_action.trusted_contract
        not in {f"trusted:uop:{rule.fast_action.uop}", expected_contract}
        or rule.fast_action.uop != evidence.fast_entry_symbol
        or rule.source.file != evidence.fast_source_file
        or rule.fast_action.source_line != evidence.fast_source_line
        or sha256(rule.fast_action.body.encode()).hexdigest()
        != evidence.fast_body_sha256
        or action_part.source_line != evidence.fast_macro_source_line
        or action_part.body_sha256 != evidence.fast_macro_body_sha256
        or macro_effect.semantic_sha256
        != evidence.macro_effect_semantic_sha256
        or macro_effect.source_witness_sha256
        != evidence.macro_effect_source_witness_sha256
        or macro_effect.input_extent.key() != evidence.macro_input_extent
        or macro_effect.output_extent.key() != evidence.macro_output_extent
        or macro_effect.realization_kind != evidence.macro_realization_kind
        or _guard_bindings(rule) != evidence.runtime_guard_source_bindings
    ):
        raise CompCertBridgeError(
            "sequence-unpack Clight receipt does not bind the current RuleIR"
        )
