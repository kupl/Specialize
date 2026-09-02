"""CompCert evidence for guard-selected indexed-sequence observations.

The fast and generic CPython bodies are intentionally allowed to differ.
This frontend follows only the generic branches reachable under the extracted
exact-container/nonnegative-compact-index guard, then lowers both source paths
to the same small observation:

* select the same indexed result (an object cell or Unicode code point);
* expose the source-selected ownership mode (new reference or immortal
  singleton borrow); and
* expose the generated retained two-input/one-output stack postlude.

The supported profiles are exact-tuple, exact-list, and exact-Unicode integer
subscription. They are recognized from RuleIR and source-table shape rather
than an opcode-name list. Tuple indexing uses the guard-proved nonnegative
digit; list indexing source-binds the shared signed compact conversion and
Python negative-index length adjustment. The Unicode profile independently
binds the two character readers and projects a guard-proved ASCII code point
to the same immortal singleton. Generic slice, subtype, overflow, and
unreachable error branches are not parsed into the quotient.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
import re
import shutil

from .compcert_bridge import (
    GUARD_SELECTED_INDEXED_SEQUENCE_CLIGHT_EVIDENCE_SCHEMA_VERSION,
    GUARD_SELECTED_INDEXED_SEQUENCE_OBSERVATION_MODEL_ID,
    GUARD_SELECTED_INDEXED_SEQUENCE_POSTLUDE_PROFILE,
    CompCertBridgeError,
    CompCertToolchain,
    GuardSelectedIndexedSequenceClightEvidence,
    _ALLOWED_COMPCERT_AXIOMS,
    _configured_list_item_provider_projection,
    _digest,
    _run,
    _sha256_file,
    render_identical_action_certificate,
)
from .generated_tier1_ir import (
    GENERATED_SUCCESS_ONLY_RETAINED_BINARY_POSTLUDE_KIND,
    GeneratedTier1IRError,
    extract_generated_tier1_binary_postlude,
    validate_generated_tier1_binary_postlude,
)
from .generic_path_ir import GenericPathIR, _subscript_effect_index
from .ir import SpecializationRule, UopPart
from .opaque_binary_call_compcert import (
    OPAQUE_BINARY_POINTER_NULL_OBSERVATION,
    _macro_components,
)
from .source_effect_ir import SourceEffectRegion
from .templates.evidence import SubscriptEvidence, subscript_evidence_is_coherent


INDEXED_SEQUENCE_SOURCE_VARIANT = "exact-tuple-nonnegative-compact-index"
INDEXED_SEQUENCE_SOURCE_NORMALIZATION_PROFILE = (
    "cpython.indexed-sequence.exact-tuple.compact-index."
    "cell-new-reference-under-runtime-guard.v1"
)
INDEXED_SEQUENCE_INDEX_PROJECTION = (
    "nonnegative-compact-long-digit-equals-py-ssize-index"
)
INDEXED_SEQUENCE_CELL_PROJECTION = "exact-tuple-ob-item-at-selected-index"
INDEXED_SEQUENCE_OWNERSHIP_PROJECTION = (
    "logical-new-reference-acquisition"
)
INDEXED_SEQUENCE_RESULT_OBSERVATION = "nonnull-pointer-retained"
INDEXED_SEQUENCE_FAST_POSTLUDE_SOURCE_PROTOCOL = (
    "direct-cell-read+stackref-new+retained-inputs+two-pops"
)
INDEXED_SEQUENCE_GENERIC_POSTLUDE_SOURCE_PROTOCOL = (
    "selector+mapping-slot+exact-index-conversion+tuple-item-new-ref+two-pops"
)

INDEXED_LIST_SOURCE_VARIANT = "exact-list-signed-compact-index"
INDEXED_LIST_SOURCE_NORMALIZATION_PROFILE = (
    "cpython.indexed-sequence.exact-list.compact-index.negative-wrap."
    "cell-new-reference-under-runtime-guard.v1"
)
INDEXED_LIST_INDEX_PROJECTION = (
    "signed-compact-long-with-negative-length-wrap-equals-py-ssize-index"
)
INDEXED_LIST_CELL_PROJECTION = "exact-list-ob-item-at-normalized-index"
INDEXED_LIST_FAST_POSTLUDE_SOURCE_PROTOCOL = (
    "signed-index-normalization+direct-cell-read+stackref-new+"
    "retained-inputs+two-pops"
)
INDEXED_LIST_GENERIC_POSTLUDE_SOURCE_PROTOCOL = (
    "selector+mapping-slot+exact-index-conversion+negative-length-wrap+"
    "list-item-new-ref+two-pops"
)

INDEXED_UNICODE_SOURCE_VARIANT = (
    "exact-unicode-nonnegative-compact-ascii-character"
)
INDEXED_UNICODE_SOURCE_NORMALIZATION_PROFILE = (
    "cpython.indexed-sequence.exact-unicode.compact-index."
    "ascii-singleton-under-runtime-guard.v1"
)
INDEXED_UNICODE_INDEX_PROJECTION = (
    "nonnegative-compact-long-digit-equals-py-ssize-index"
)
INDEXED_UNICODE_CELL_PROJECTION = (
    "exact-unicode-codepoint-at-selected-index"
)
INDEXED_UNICODE_OWNERSHIP_PROJECTION = (
    "immortal-ascii-singleton-borrow"
)
INDEXED_UNICODE_FAST_POSTLUDE_SOURCE_PROTOCOL = (
    "nonnegative-index+unicode-read-char+ascii-singleton-borrow+"
    "retained-inputs+two-pops"
)
INDEXED_UNICODE_GENERIC_POSTLUDE_SOURCE_PROTOCOL = (
    "selector+mapping-slot+exact-index-conversion+unicode-getitem+"
    "latin1-ascii-singleton+two-pops"
)

INDEXED_COMPACT_ASCII_SOURCE_VARIANT = (
    "exact-compact-ascii-nonnegative-compact-index"
)
INDEXED_COMPACT_ASCII_SOURCE_NORMALIZATION_PROFILE = (
    "cpython.indexed-sequence.exact-compact-ascii.compact-index."
    "ascii-singleton-under-runtime-guard.v1"
)
INDEXED_COMPACT_ASCII_CELL_PROJECTION = (
    "exact-compact-ascii-one-byte-at-selected-index"
)
INDEXED_COMPACT_ASCII_FAST_POSTLUDE_SOURCE_PROTOCOL = (
    "nonnegative-index+compact-ascii-one-byte-read+"
    "ascii-singleton-borrow+retained-inputs+two-pops"
)


@dataclass(frozen=True)
class _IndexedSequenceProfile:
    source_variant: str
    evidence_variant: str
    container_kind: str
    exact_predicate: str
    type_symbol: str
    mapping_symbol: str
    slot_provider: str
    fast_cell_reader: str
    generic_cell_reader: str
    size_reader: str
    macro_source_file: str
    predicate_source_file: str
    source_normalization_profile: str
    index_projection_kind: str
    cell_projection_kind: str
    fast_postlude_source_protocol: str
    generic_postlude_source_protocol: str
    index_mode: str
    result_route: str
    ownership_projection_kind: str
    result_observation_kind: str
    installation_true_count: int
    runtime_guard_count: int


_TUPLE_INDEXED_PROFILE = _IndexedSequenceProfile(
    source_variant=INDEXED_SEQUENCE_SOURCE_VARIANT,
    evidence_variant="tuple-int",
    container_kind="tuple",
    exact_predicate="PyTuple_CheckExact",
    type_symbol="PyTuple_Type",
    mapping_symbol="tuple_as_mapping",
    slot_provider="tuple_subscript",
    fast_cell_reader="PyTuple_GET_ITEM",
    generic_cell_reader="tuple_item",
    size_reader="PyTuple_GET_SIZE",
    macro_source_file="Include/cpython/tupleobject.h",
    predicate_source_file="Include/tupleobject.h",
    source_normalization_profile=INDEXED_SEQUENCE_SOURCE_NORMALIZATION_PROFILE,
    index_projection_kind=INDEXED_SEQUENCE_INDEX_PROJECTION,
    cell_projection_kind=INDEXED_SEQUENCE_CELL_PROJECTION,
    fast_postlude_source_protocol=(
        INDEXED_SEQUENCE_FAST_POSTLUDE_SOURCE_PROTOCOL
    ),
    generic_postlude_source_protocol=(
        INDEXED_SEQUENCE_GENERIC_POSTLUDE_SOURCE_PROTOCOL
    ),
    index_mode="nonnegative-direct-digit",
    result_route="object-cell-new-reference",
    ownership_projection_kind=INDEXED_SEQUENCE_OWNERSHIP_PROJECTION,
    result_observation_kind=INDEXED_SEQUENCE_RESULT_OBSERVATION,
    installation_true_count=2,
    runtime_guard_count=4,
)


_LIST_INDEXED_PROFILE = _IndexedSequenceProfile(
    source_variant=INDEXED_LIST_SOURCE_VARIANT,
    evidence_variant="list-int",
    container_kind="list",
    exact_predicate="PyList_CheckExact",
    type_symbol="PyList_Type",
    mapping_symbol="list_as_mapping",
    slot_provider="list_subscript",
    fast_cell_reader="PyList_GET_ITEM",
    generic_cell_reader="list_item",
    size_reader="PyList_GET_SIZE",
    macro_source_file="Include/cpython/listobject.h",
    predicate_source_file="Include/listobject.h",
    source_normalization_profile=(
        INDEXED_LIST_SOURCE_NORMALIZATION_PROFILE
    ),
    index_projection_kind=INDEXED_LIST_INDEX_PROJECTION,
    cell_projection_kind=INDEXED_LIST_CELL_PROJECTION,
    fast_postlude_source_protocol=(
        INDEXED_LIST_FAST_POSTLUDE_SOURCE_PROTOCOL
    ),
    generic_postlude_source_protocol=(
        INDEXED_LIST_GENERIC_POSTLUDE_SOURCE_PROTOCOL
    ),
    index_mode="signed-negative-length-wrap",
    result_route="object-cell-new-reference",
    ownership_projection_kind=INDEXED_SEQUENCE_OWNERSHIP_PROJECTION,
    result_observation_kind=INDEXED_SEQUENCE_RESULT_OBSERVATION,
    installation_true_count=2,
    runtime_guard_count=4,
)


_UNICODE_ASCII_INDEXED_PROFILE = _IndexedSequenceProfile(
    source_variant=INDEXED_UNICODE_SOURCE_VARIANT,
    evidence_variant="unicode-int",
    container_kind="unicode",
    exact_predicate="PyUnicode_CheckExact",
    type_symbol="PyUnicode_Type",
    mapping_symbol="unicode_as_mapping",
    slot_provider="unicode_subscript",
    fast_cell_reader="PyUnicode_READ_CHAR",
    generic_cell_reader="unicode_getitem",
    size_reader="PyUnicode_GET_LENGTH",
    macro_source_file="Include/cpython/unicodeobject.h",
    predicate_source_file="Include/unicodeobject.h",
    source_normalization_profile=(
        INDEXED_UNICODE_SOURCE_NORMALIZATION_PROFILE
    ),
    index_projection_kind=INDEXED_UNICODE_INDEX_PROJECTION,
    cell_projection_kind=INDEXED_UNICODE_CELL_PROJECTION,
    fast_postlude_source_protocol=(
        INDEXED_UNICODE_FAST_POSTLUDE_SOURCE_PROTOCOL
    ),
    generic_postlude_source_protocol=(
        INDEXED_UNICODE_GENERIC_POSTLUDE_SOURCE_PROTOCOL
    ),
    index_mode="nonnegative-unicode-ascii",
    result_route="ascii-singleton-borrow",
    ownership_projection_kind=INDEXED_UNICODE_OWNERSHIP_PROJECTION,
    result_observation_kind=INDEXED_SEQUENCE_RESULT_OBSERVATION,
    installation_true_count=2,
    runtime_guard_count=5,
)


_COMPACT_ASCII_INDEXED_PROFILE = _IndexedSequenceProfile(
    source_variant=INDEXED_COMPACT_ASCII_SOURCE_VARIANT,
    evidence_variant="compact-ascii-int",
    container_kind="unicode",
    exact_predicate="PyUnicode_CheckExact",
    type_symbol="PyUnicode_Type",
    mapping_symbol="unicode_as_mapping",
    slot_provider="unicode_subscript",
    fast_cell_reader="PyUnicode_1BYTE_DATA",
    generic_cell_reader="unicode_getitem",
    size_reader="PyUnicode_GET_LENGTH",
    macro_source_file="Include/cpython/unicodeobject.h",
    predicate_source_file="Include/unicodeobject.h",
    source_normalization_profile=(
        INDEXED_COMPACT_ASCII_SOURCE_NORMALIZATION_PROFILE
    ),
    index_projection_kind=INDEXED_UNICODE_INDEX_PROJECTION,
    cell_projection_kind=INDEXED_COMPACT_ASCII_CELL_PROJECTION,
    fast_postlude_source_protocol=(
        INDEXED_COMPACT_ASCII_FAST_POSTLUDE_SOURCE_PROTOCOL
    ),
    generic_postlude_source_protocol=(
        INDEXED_UNICODE_GENERIC_POSTLUDE_SOURCE_PROTOCOL
    ),
    index_mode="nonnegative-compact-ascii",
    result_route="ascii-singleton-borrow",
    ownership_projection_kind=INDEXED_UNICODE_OWNERSHIP_PROJECTION,
    result_observation_kind=INDEXED_SEQUENCE_RESULT_OBSERVATION,
    installation_true_count=3,
    runtime_guard_count=5,
)


_INDEXED_PROFILES = (
    _TUPLE_INDEXED_PROFILE,
    _LIST_INDEXED_PROFILE,
    _UNICODE_ASCII_INDEXED_PROFILE,
    _COMPACT_ASCII_INDEXED_PROFILE,
)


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
            f"indexed-sequence route has no unique {kind} region {name}"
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


def _has_effect(
    region: SourceEffectRegion,
    kind: str,
    subject: str,
    *,
    value_contains: str | None = None,
    arguments: tuple[str, ...] | None = None,
    branch: tuple[str, str] | None = None,
) -> bool:
    return any(
        effect.kind == kind
        and effect.subject == subject
        and (value_contains is None or value_contains in effect.value)
        and (arguments is None or tuple(effect.arguments) == arguments)
        and (
            branch is None
            or branch
            in tuple(zip(
                effect.branch_conditions,
                effect.branch_directions,
                strict=True,
            ))
        )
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
            "indexed-sequence runtime guard source binding changed"
        )
    return bindings


def _indexed_tuple_rule_shape(rule: SpecializationRule) -> bool:
    """Recognize the runtime guard/action shape without installer evidence."""

    predicates = {
        (guard.predicate, guard.stack_offsets)
        for guard in rule.guards
        if guard.predicate is not None
    }
    conditions = tuple(guard.condition for guard in rule.guards)
    body = rule.fast_action.body
    return bool(
        rule.family == "BINARY_OP"
        and rule.deopt.target == "BINARY_OP"
        and rule.fast_action.kind == "uop"
        and rule.fast_action.helper is None
        and rule.fast_action.semantic_operation is None
        and len(rule.fast_action.inputs) == 2
        and len(rule.fast_action.outputs) == 3
        and not rule.runtime_effects
        and len(rule.guards) == 4
        and predicates
        >= {
            ("_PyLong_CheckExactAndCompact", (0,)),
            ("PyTuple_CheckExact", (1,)),
            ("_PyLong_IsNonNegativeCompact", (1, 0)),
        }
        and any(
            "index >= PyTuple_GET_SIZE" in condition
            for condition in conditions
        )
        and all(guard.exit_kind == "EXIT_IF" for guard in rule.guards)
        and "long_value . ob_digit [ 0 ]" in body
        and "PyTuple_GET_ITEM ( tuple , index )" in body
        and "PyStackRef_FromPyObjectNew ( res_o )" in body
        and "INPUTS_DEAD" in body
    )


def _indexed_list_rule_shape(rule: SpecializationRule) -> bool:
    """Recognize signed compact indexing with Python negative-index wrap."""

    predicates = {
        (guard.predicate, guard.stack_offsets)
        for guard in rule.guards
        if guard.predicate is not None
    }
    conditions = tuple(guard.condition for guard in rule.guards)
    body = rule.fast_action.body
    return bool(
        rule.family == "BINARY_OP"
        and rule.deopt.target == "BINARY_OP"
        and rule.fast_action.kind == "uop"
        and rule.fast_action.helper is None
        and rule.fast_action.semantic_operation is None
        and len(rule.fast_action.inputs) == 2
        and len(rule.fast_action.outputs) == 3
        and not rule.runtime_effects
        and len(rule.guards) == 4
        and predicates
        >= {
            ("_PyLong_CheckExactAndCompact", (0,)),
            ("PyList_CheckExact", (1,)),
        }
        and any(
            "index < 0 || index >= PyList_GET_SIZE" in condition
            for condition in conditions
        )
        and all(guard.exit_kind == "EXIT_IF" for guard in rule.guards)
        and "_PyLong_CompactValue ( ( PyLongObject * ) sub )" in body
        and "if ( index < 0 )" in body
        and "index += PyList_GET_SIZE ( list )" in body
        and "PyList_GET_ITEM ( list , index )" in body
        and "PyStackRef_FromPyObjectNew ( res_o )" in body
        and "INPUTS_DEAD" in body
    )


def _indexed_unicode_ascii_rule_shape(rule: SpecializationRule) -> bool:
    """Recognize Unicode indexing whose result guard selects ASCII."""

    predicates = {
        (guard.predicate, guard.stack_offsets)
        for guard in rule.guards
        if guard.predicate is not None
    }
    conditions = tuple(guard.condition for guard in rule.guards)
    body = rule.fast_action.body
    return bool(
        rule.family == "BINARY_OP"
        and rule.deopt.target == "BINARY_OP"
        and rule.fast_action.kind == "uop"
        and rule.fast_action.helper is None
        and rule.fast_action.semantic_operation is None
        and len(rule.fast_action.inputs) == 2
        and len(rule.fast_action.outputs) == 3
        and not rule.runtime_effects
        and len(rule.guards) == 5
        and predicates
        >= {
            ("_PyLong_CheckExactAndCompact", (0,)),
            ("PyUnicode_CheckExact", (1,)),
            ("_PyLong_IsNonNegativeCompact", (1, 0)),
        }
        and not any(
            guard.predicate == "PyUnicode_IS_COMPACT_ASCII"
            for guard in rule.guards
        )
        and "PyUnicode_GET_LENGTH ( str ) <= index" in conditions
        and (
            "Py_ARRAY_LENGTH ( _Py_SINGLETON ( strings ) . ascii ) <= c"
            in conditions
        )
        and all(guard.exit_kind == "EXIT_IF" for guard in rule.guards)
        and "long_value . ob_digit [ 0 ]" in body
        and "PyUnicode_READ_CHAR ( str , index )" in body
        and "_Py_SINGLETON ( strings ) . ascii [ c ]" in body
        and "PyStackRef_FromPyObjectBorrow ( res_o )" in body
        and "INPUTS_DEAD" in body
    )


def _indexed_compact_ascii_rule_shape(rule: SpecializationRule) -> bool:
    """Recognize direct one-byte reads selected by a compact-ASCII guard."""

    predicates = {
        (guard.predicate, guard.stack_offsets)
        for guard in rule.guards
        if guard.predicate is not None
    }
    conditions = tuple(guard.condition for guard in rule.guards)
    body = rule.fast_action.body
    return bool(
        rule.family == "BINARY_OP"
        and rule.deopt.target == "BINARY_OP"
        and rule.fast_action.kind == "uop"
        and rule.fast_action.helper is None
        and rule.fast_action.semantic_operation is None
        and len(rule.fast_action.inputs) == 2
        and len(rule.fast_action.outputs) == 3
        and not rule.runtime_effects
        and len(rule.guards) == 5
        and predicates
        >= {
            ("_PyLong_CheckExactAndCompact", (0,)),
            ("PyUnicode_CheckExact", (1,)),
            ("PyUnicode_IS_COMPACT_ASCII", (1,)),
            ("_PyLong_IsNonNegativeCompact", (1, 0)),
        }
        and "PyUnicode_GET_LENGTH ( str ) <= index" in conditions
        and all(guard.exit_kind == "EXIT_IF" for guard in rule.guards)
        and "long_value . ob_digit [ 0 ]" in body
        and "PyUnicode_1BYTE_DATA ( str ) [ index ]" in body
        and "assert ( c < 128 )" in body
        and "_Py_SINGLETON ( strings ) . ascii [ c ]" in body
        and "PyStackRef_FromPyObjectBorrow ( res_o )" in body
        and "INPUTS_DEAD" in body
    )


def _rule_shape_profile(
    rule: SpecializationRule,
) -> _IndexedSequenceProfile | None:
    for profile, recognizer in (
        (_TUPLE_INDEXED_PROFILE, _indexed_tuple_rule_shape),
        (_LIST_INDEXED_PROFILE, _indexed_list_rule_shape),
        (
            _UNICODE_ASCII_INDEXED_PROFILE,
            _indexed_unicode_ascii_rule_shape,
        ),
        (
            _COMPACT_ASCII_INDEXED_PROFILE,
            _indexed_compact_ascii_rule_shape,
        ),
    ):
        if recognizer(rule):
            return profile
    return None


def _indexed_rule_profile(
    rule: SpecializationRule,
    evidence: SubscriptEvidence | None,
) -> _IndexedSequenceProfile | None:
    if (
        evidence is None
        or not subscript_evidence_is_coherent(rule, evidence)
    ):
        return None
    taken = tuple(
        condition
        for condition, selected in evidence.source_branch_facts
        if selected
    )
    if evidence.generic_operation != "subscript":
        return None
    if not (
        any("PyLong_CheckExact" in condition for condition in taken)
        and any(
            "_PyLong_IsNonNegativeCompact" in condition
            for condition in taken
        )
    ):
        return None
    profile = _rule_shape_profile(rule)
    if profile is not None:
        if (
            evidence.variant_id == profile.evidence_variant
            and len(taken) == profile.installation_true_count
            and any(profile.exact_predicate in condition for condition in taken)
        ):
            return profile
    return None


def supports_guard_selected_indexed_sequence(
    rule: SpecializationRule,
    evidence: SubscriptEvidence | None,
) -> bool:
    """Recognize an indexed-sequence relation from semantic source shape."""

    return _indexed_rule_profile(rule, evidence) is not None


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


def _macro_bindings(
    root: Path,
    *,
    role: str,
    symbol: str,
    source_file: str,
) -> tuple[tuple[str, str, str, int, int, str], ...]:
    lines = (root / source_file).read_text().splitlines()
    matches = tuple(
        (line_number, line)
        for line_number, line in enumerate(lines, start=1)
        if re.search(
            rf"^\s*#\s*define\s+{re.escape(symbol)}\s*\(", line
        )
    )
    if not matches:
        raise CompCertBridgeError(
            f"indexed-sequence route lost macro definition {symbol}"
        )
    return tuple(
        (
            role if len(matches) == 1 else f"{role}-{ordinal}",
            symbol,
            source_file,
            line_number,
            line_number,
            sha256(line.encode()).hexdigest(),
        )
        for ordinal, (line_number, line) in enumerate(matches, start=1)
    )


def _macro_definition_bindings(
    root: Path,
    *,
    role: str,
    symbol: str,
    source_file: str,
) -> tuple[tuple[str, str, str, int, int, str], ...]:
    """Bind complete object-like or continued function-like macros."""

    lines = (root / source_file).read_text().splitlines()
    starts = tuple(
        line_number
        for line_number, line in enumerate(lines, start=1)
        if re.search(
            rf"^\s*#\s*define\s+{re.escape(symbol)}(?:\s|\()",
            line,
        )
    )
    if not starts:
        raise CompCertBridgeError(
            f"indexed-sequence route lost macro definition {symbol}"
        )
    bindings = []
    for ordinal, start in enumerate(starts, start=1):
        end = start
        while lines[end - 1].rstrip().endswith("\\"):
            if end >= len(lines):
                raise CompCertBridgeError(
                    f"unterminated macro definition {symbol}"
                )
            end += 1
        text = "\n".join(lines[start - 1:end])
        bindings.append((
            role if len(starts) == 1 else f"{role}-{ordinal}",
            symbol,
            source_file,
            start,
            end,
            sha256(text.encode()).hexdigest(),
        ))
    return tuple(bindings)


def _source_pattern_binding(
    root: Path,
    *,
    role: str,
    symbol: str,
    source_file: str,
    pattern: str,
) -> tuple[str, str, str, int, int, str]:
    """Content-bind one unique non-function C layout fragment."""

    source = (root / source_file).read_text()
    matches = tuple(re.finditer(pattern, source, re.MULTILINE | re.DOTALL))
    if len(matches) != 1:
        raise CompCertBridgeError(
            f"indexed-sequence route has no unique source layout {symbol}"
        )
    match = matches[0]
    start = source.count("\n", 0, match.start()) + 1
    end = source.count("\n", 0, match.end()) + 1
    return (
        role,
        symbol,
        source_file,
        start,
        end,
        sha256(match.group(0).encode()).hexdigest(),
    )


def _extract_source_bindings(
    *,
    cpython_root: Path,
    rule: SpecializationRule,
    evidence: SubscriptEvidence,
    generic_path: GenericPathIR,
    toolchain: CompCertToolchain,
    output_dir: Path,
) -> tuple[
    _IndexedSequenceProfile,
    SourceEffectRegion,
    tuple[tuple[str, str, str, int, int, str], ...],
    str,
]:
    profile = _indexed_rule_profile(rule, evidence)
    if profile is None:
        raise CompCertBridgeError(
            "rule lacks a guard-selected indexed-sequence shape"
        )
    if (
        not generic_path.resolved
        or generic_path.extraction_kind
        != "guard-directed-source-effect-slice"
        or generic_path.semantic_operation != "subscript"
        or generic_path.value_domain != "subscript-source-slice"
        or generic_path.input_arity != 2
        or generic_path.output_arity != 3
        or generic_path.semantic_frontier
        or generic_path.diagnostics
        != ("relational-c-evidence-required",)
    ):
        raise CompCertBridgeError(
            "indexed-sequence evidence requires a frontier-free deferred "
            "subscript path"
        )

    index = _subscript_effect_index(cpython_root)
    action = _unique_region(index, rule.fast_action.uop, kind="op")
    generic_uop = _unique_region(index, "_BINARY_OP", kind="op")
    wrapper = _unique_region(index, "PyObject_GetItem", kind="function")
    container_type = _unique_region(
        index, profile.type_symbol, kind="initializer"
    )
    container_mapping = _unique_region(
        index, profile.mapping_symbol, kind="initializer"
    )
    container_subscript = _unique_region(
        index, profile.slot_provider, kind="function"
    )
    container_item = _unique_region(
        index, profile.generic_cell_reader, kind="function"
    )
    index_check = _unique_region(index, "_PyIndex_Check", kind="function")
    number_index = _unique_region(index, "_PyNumber_Index", kind="function")
    number_as_ssize = _unique_region(
        index, "PyNumber_AsSsize_t", kind="function"
    )
    long_as_ssize = _unique_region(
        index, "PyLong_AsSsize_t", kind="function"
    )
    long_type = _unique_region(index, "PyLong_Type", kind="initializer")
    long_number = _unique_region(
        index, "long_as_number", kind="initializer"
    )
    compact = _unique_region(index, "_PyLong_IsCompact", kind="function")
    compact_value = _unique_region(
        index, "_PyLong_CompactValue", kind="function"
    )
    nonnegative_compact = _unique_region(
        index, "_PyLong_IsNonNegativeCompact", kind="function"
    )
    new_ref = _unique_region(index, "_Py_NewRef", kind="function")
    stackref_new = _regions(
        index, "_PyStackRef_FromPyObjectNew", kind="function"
    )
    stackref_borrow: tuple[SourceEffectRegion, ...] = ()
    unicode_read_char: SourceEffectRegion | None = None
    unicode_read: SourceEffectRegion | None = None
    unicode_char: SourceEffectRegion | None = None
    latin1_char: SourceEffectRegion | None = None
    if profile.result_route == "ascii-singleton-borrow":
        stackref_borrow = (
            _unique_region(
                index,
                "_PyStackRef_FromPyObjectBorrow",
                kind="function",
            ),
            _unique_region(
                index,
                "PyStackRef_FromPyObjectBorrow",
                kind="function",
            ),
        )
        unicode_read = _unique_region(
            index, "PyUnicode_READ", kind="function"
        )
        unicode_char = _unique_region(
            index, "unicode_char", kind="function"
        )
        latin1_char = _unique_region(
            index, "get_latin1_char", kind="function"
        )
        if profile.fast_cell_reader == "PyUnicode_READ_CHAR":
            unicode_read_char = _unique_region(
                index, "PyUnicode_READ_CHAR", kind="function"
            )

    dispatch_candidates = tuple(
        region
        for region in index.regions
        if region.region_kind == "initializer"
        and any(
            effect.kind == "bind"
            and effect.subject == "NB_SUBSCR"
            and effect.value == "PyObject_GetItem"
            for effect in region.effects
        )
    )
    if len({region.semantic_hash for region in dispatch_candidates}) != 1:
        raise CompCertBridgeError(
            "NB_SUBSCR no longer selects one PyObject_GetItem provider"
        )
    dispatch = sorted(
        dispatch_candidates,
        key=lambda region: (
            region.span.source_file,
            region.span.start_line,
            region.source_hash,
        ),
    )[0]

    container_type_mapping = tuple(
        effect
        for effect in container_type.effects_of("bind")
        if effect.subject == "tp_as_mapping"
        and effect.value == profile.mapping_symbol
    )
    container_slot = tuple(
        effect
        for effect in container_mapping.effects_of("bind")
        if effect.subject == "mp_subscript"
        and effect.value == profile.slot_provider
    )
    long_type_number = tuple(
        effect
        for effect in long_type.effects_of("bind")
        if effect.subject == "tp_as_number"
        and effect.value == "long_as_number"
    )
    long_index_slot = tuple(
        effect
        for effect in long_number.effects_of("bind")
        if effect.subject == "nb_index"
        and effect.value not in {"", "0", "NULL"}
    )
    if not (
        len(container_type_mapping) == len(container_slot)
        == len(long_type_number) == len(long_index_slot) == 1
    ):
        raise CompCertBridgeError(
            "exact container/int source tables no longer select the index route"
        )

    configured_bindings: tuple[
        tuple[str, str, str, int, int, str], ...
    ] = ()
    configured_provider: SourceEffectRegion | None = None
    if profile.index_mode == "nonnegative-direct-digit":
        action_ok = all((
            action.span.source_file == rule.source.file,
            action.span.start_line == rule.fast_action.source_line,
            _has_effect(
                action,
                "write",
                "index",
                value_contains="long_value . ob_digit [ 0 ]",
            ),
            _has_effect(
                action,
                "call",
                profile.fast_cell_reader,
                arguments=(profile.container_kind, "index"),
            ),
            _has_effect(
                action,
                "call",
                "PyStackRef_FromPyObjectNew",
                arguments=("res_o",),
            ),
        ))
        container_route_ok = all((
            _has_effect(
                container_subscript,
                "branch",
                "if",
                value_contains="_PyIndex_Check",
            ),
            _has_effect(
                container_subscript,
                "call",
                "PyNumber_AsSsize_t",
                arguments=("item", "PyExc_IndexError"),
                branch=("_PyIndex_Check ( item )", "true"),
            ),
            _has_effect(
                container_subscript,
                "call",
                profile.generic_cell_reader,
                arguments=("op", "i"),
                branch=("_PyIndex_Check ( item )", "true"),
            ),
            _has_effect(
                container_item,
                "return",
                "Py_NewRef ( a -> ob_item [ i ] )",
                branch=("i < 0 || i >= Py_SIZE ( a )", "false"),
            ),
        ))
    elif profile.index_mode == "signed-negative-length-wrap":
        provider_candidates = _regions(
            index, "list_get_item_ref", kind="function"
        )
        configured_provider, configured_bindings = (
            _configured_list_item_provider_projection(
                cpython_root,
                toolchain=toolchain,
                output_dir=output_dir / "configured-list-provider",
                source_file="Objects/listobject.c",
                provider_symbol="list_get_item_ref",
                candidates=provider_candidates,
            )
        )
        action_ok = all((
            action.span.source_file == rule.source.file,
            action.span.start_line == rule.fast_action.source_line,
            _has_effect(
                action,
                "call",
                "_PyLong_CompactValue",
                arguments=("( PyLongObject * ) sub",),
            ),
            _has_effect(action, "branch", "if", value_contains="index < 0"),
            _has_effect(
                action,
                "write",
                "index",
                value_contains=f"+= {profile.size_reader} ( list )",
                branch=("index < 0", "true"),
            ),
            _has_effect(
                action,
                "call",
                "EXIT_IF",
                arguments=(
                    f"index < 0 || index >= {profile.size_reader} ( list )",
                ),
            ),
            _has_effect(
                action,
                "call",
                profile.fast_cell_reader,
                arguments=("list", "index"),
            ),
            _has_effect(
                action,
                "call",
                "PyStackRef_FromPyObjectNew",
                arguments=("res_o",),
            ),
        ))
        container_route_ok = all((
            _has_effect(
                container_subscript,
                "branch",
                "if",
                value_contains="_PyIndex_Check",
            ),
            _has_effect(
                container_subscript,
                "call",
                "PyNumber_AsSsize_t",
                arguments=("item", "PyExc_IndexError"),
                branch=("_PyIndex_Check ( item )", "true"),
            ),
            _has_effect(
                container_subscript,
                "write",
                "i",
                value_contains=f"+= {profile.size_reader} ( self )",
                branch=("i < 0", "true"),
            ),
            _has_effect(
                container_subscript,
                "call",
                profile.generic_cell_reader,
                arguments=("( PyObject * ) self", "i"),
                branch=("_PyIndex_Check ( item )", "true"),
            ),
            _has_effect(
                container_item,
                "call",
                "list_get_item_ref",
                arguments=("a", "i"),
                branch=(
                    f"! valid_index ( i , {profile.size_reader} ( a ) )",
                    "false",
                ),
            ),
            _has_effect(
                configured_provider,
                "call",
                "Py_NewRef",
                arguments=(f"{profile.fast_cell_reader} ( op , i )",),
                branch=("! valid_index ( i , Py_SIZE ( op ) )", "false"),
            ),
        ))
    elif profile.index_mode in {
        "nonnegative-unicode-ascii",
        "nonnegative-compact-ascii",
    }:
        if any(item is None for item in (
            unicode_read,
            unicode_char,
            latin1_char,
        )):
            raise CompCertBridgeError(
                "indexed Unicode route lost a required inline reader"
            )
        assert unicode_read is not None
        assert unicode_char is not None
        assert latin1_char is not None
        if profile.index_mode == "nonnegative-unicode-ascii":
            if unicode_read_char is None:
                raise CompCertBridgeError(
                    "indexed Unicode route lost PyUnicode_READ_CHAR"
                )
            fast_reader_ok = _has_effect(
                action,
                "call",
                profile.fast_cell_reader,
                arguments=("str", "index"),
            )
            fast_ascii_range_ok = _has_effect(
                action,
                "call",
                "EXIT_IF",
                arguments=(
                    "Py_ARRAY_LENGTH "
                    "( _Py_SINGLETON ( strings ) . ascii ) <= c",
                ),
            )
            fast_reader_source_ok = bool(
                _has_effect(
                    unicode_read_char,
                    "write",
                    "kind",
                    value_contains="PyUnicode_KIND ( unicode )",
                )
                and all(
                    any(
                        effect.kind == "return"
                        and reader in effect.subject
                        for effect in unicode_read_char.effects
                    )
                    for reader in (
                        "PyUnicode_1BYTE_DATA",
                        "PyUnicode_2BYTE_DATA",
                        "PyUnicode_4BYTE_DATA",
                    )
                )
            )
        else:
            fast_reader_ok = bool(
                _has_effect(
                    action,
                    "call",
                    "PyUnicode_1BYTE_DATA",
                    arguments=("str",),
                )
                and _has_effect(
                    action,
                    "write",
                    "c",
                    value_contains="PyUnicode_1BYTE_DATA ( str ) [ index ]",
                )
            )
            fast_ascii_range_ok = _has_effect(
                action,
                "call",
                "assert",
                arguments=("c < 128",),
            )
            fast_reader_source_ok = True
        action_ok = all((
            action.span.source_file == rule.source.file,
            action.span.start_line == rule.fast_action.source_line,
            _has_effect(
                action,
                "call",
                "_PyLong_IsNonNegativeCompact",
                arguments=("( PyLongObject * ) sub",),
            ),
            _has_effect(
                action,
                "write",
                "index",
                value_contains="long_value . ob_digit [ 0 ]",
            ),
            _has_effect(
                action,
                "call",
                "EXIT_IF",
                arguments=(
                    "! _PyLong_IsNonNegativeCompact "
                    "( ( PyLongObject * ) sub )",
                ),
            ),
            _has_effect(
                action,
                "call",
                "EXIT_IF",
                arguments=(
                    f"{profile.size_reader} ( str ) <= index",
                ),
            ),
            fast_reader_ok,
            fast_ascii_range_ok,
            _has_effect(
                action,
                "write",
                "res_o",
                value_contains="_Py_SINGLETON ( strings ) . ascii [ c ]",
            ),
            _has_effect(
                action,
                "call",
                "PyStackRef_FromPyObjectBorrow",
                arguments=("res_o",),
            ),
        ))
        container_route_ok = all((
            _has_effect(
                container_subscript,
                "branch",
                "if",
                value_contains="_PyIndex_Check",
            ),
            _has_effect(
                container_subscript,
                "call",
                "PyNumber_AsSsize_t",
                arguments=("item", "PyExc_IndexError"),
                branch=("_PyIndex_Check ( item )", "true"),
            ),
            _has_effect(
                container_subscript,
                "call",
                profile.generic_cell_reader,
                arguments=("self", "i"),
                branch=("i == - 1 && PyErr_Occurred ( )", "false"),
            ),
            _has_effect(
                container_item,
                "call",
                "PyUnicode_KIND",
                arguments=("self",),
                branch=(
                    "index < 0 || index >= "
                    "PyUnicode_GET_LENGTH ( self )",
                    "false",
                ),
            ),
            _has_effect(
                container_item,
                "call",
                "PyUnicode_DATA",
                arguments=("self",),
                branch=(
                    "index < 0 || index >= "
                    "PyUnicode_GET_LENGTH ( self )",
                    "false",
                ),
            ),
            _has_effect(
                container_item,
                "call",
                "PyUnicode_READ",
                arguments=("kind", "data", "index"),
                branch=(
                    "index < 0 || index >= "
                    "PyUnicode_GET_LENGTH ( self )",
                    "false",
                ),
            ),
            _has_effect(
                container_item,
                "call",
                "unicode_char",
                arguments=("ch",),
                branch=(
                    "index < 0 || index >= "
                    "PyUnicode_GET_LENGTH ( self )",
                    "false",
                ),
            ),
            fast_reader_source_ok,
            all(
                any(
                    effect.kind == "return"
                    and width in effect.subject
                    and "[ index ]" in effect.subject
                    for effect in unicode_read.effects
                )
                for width in ("Py_UCS1", "Py_UCS2", "Py_UCS4")
            ),
            _has_effect(
                unicode_char,
                "call",
                "get_latin1_char",
                arguments=("ch",),
                branch=("ch < 256", "true"),
            ),
            _has_effect(
                latin1_char,
                "call",
                "LATIN1",
                arguments=("ch",),
            ),
            _has_effect(latin1_char, "return", "o"),
        ))
    else:
        raise CompCertBridgeError(
            "indexed-sequence profile has an unknown index normalization"
        )
    wrapper_ok = all((
        _has_effect(
            wrapper,
            "call",
            "m -> mp_subscript",
            arguments=tuple(wrapper.parameters),
            branch=("m && m -> mp_subscript", "true"),
        ),
        _has_effect(
            wrapper,
            "return",
            "item",
            branch=("m && m -> mp_subscript", "true"),
        ),
    ))
    index_route_ok = all((
        _has_effect(
            index_check,
            "return",
            "( tp_as_number != NULL && tp_as_number -> nb_index != NULL )",
        ),
        _has_effect(
            number_index,
            "return",
            "Py_NewRef ( item )",
            branch=("PyLong_Check ( item )", "true"),
        ),
        _has_effect(
            number_as_ssize,
            "call",
            "_PyNumber_Index",
            arguments=("item",),
        ),
        _has_effect(
            number_as_ssize,
            "call",
            "PyLong_AsSsize_t",
            arguments=("value",),
            branch=("value == NULL", "false"),
        ),
        _has_effect(
            long_as_ssize,
            "return",
            "_PyLong_CompactValue ( v )",
            branch=("_PyLong_IsCompact ( v )", "true"),
        ),
        any(
            effect.kind == "return"
            and "long_value . lv_tag" in effect.subject
            for effect in compact.effects
        ),
        any(
            effect.kind == "return"
            and "sign * ( Py_ssize_t ) op -> long_value . ob_digit [ 0 ]"
            in effect.subject
            for effect in compact_value.effects
        ),
        any(
            effect.kind == "return"
            and "IMMORTALITY_BIT_MASK" in effect.subject
            and "NON_SIZE_BITS" in effect.subject
            for effect in nonnegative_compact.effects
        ),
    ))
    if profile.result_route == "object-cell-new-reference":
        ownership_ok = bool(
            _has_effect(new_ref, "call", "Py_INCREF", arguments=("obj",))
            and _has_effect(new_ref, "return", "obj")
            and len(stackref_new) == 2
            and all(
                any(
                    effect.kind == "call"
                    and effect.subject == "_Py_INCREF_MORTAL"
                    for effect in region.effects
                )
                and any(
                    effect.kind == "return" for effect in region.effects
                )
                for region in stackref_new
            )
        )
    elif profile.result_route == "ascii-singleton-borrow":
        ownership_ok = bool(
            len(stackref_borrow) == 2
            and any(
                _has_effect(
                    region,
                    "call",
                    "_Py_stackref_create",
                    arguments=(
                        "obj",
                        "Py_TAG_REFCNT",
                        "filename",
                        "linenumber",
                    ),
                )
                for region in stackref_borrow
            )
            and any(
                any(
                    effect.kind == "return"
                    and "Py_TAG_REFCNT" in effect.subject
                    for effect in region.effects
                )
                for region in stackref_borrow
            )
        )
    else:
        ownership_ok = False
    if not all((
        action_ok,
        wrapper_ok,
        container_route_ok,
        index_route_ok,
        ownership_ok,
    )):
        raise CompCertBridgeError(
            "guard-selected exact-container indexed source route changed"
        )

    region_bindings = (
        _binding("fast-action-entry", rule.fast_action.uop, action),
        _binding("generic-selector-route", dispatch.provenance_name, dispatch),
        _binding("generic-dispatch-uop", "_BINARY_OP", generic_uop),
        _binding("generic-mapping-dispatch", "PyObject_GetItem", wrapper),
        _binding("exact-container-type", profile.type_symbol, container_type),
        _binding(
            "container-mapping-table",
            profile.mapping_symbol,
            container_mapping,
        ),
        _binding(
            "generic-slot-provider",
            profile.slot_provider,
            container_subscript,
        ),
        _binding(
            "generic-cell-reader",
            profile.generic_cell_reader,
            container_item,
        ),
        _binding("exact-int-type", "PyLong_Type", long_type),
        _binding("int-number-table", "long_as_number", long_number),
        _binding("index-predicate", "_PyIndex_Check", index_check),
        _binding("number-index-exact-branch", "_PyNumber_Index", number_index),
        _binding("number-as-ssize", "PyNumber_AsSsize_t", number_as_ssize),
        _binding("long-as-ssize-compact", "PyLong_AsSsize_t", long_as_ssize),
        _binding("compact-predicate", "_PyLong_IsCompact", compact),
        _binding("compact-value", "_PyLong_CompactValue", compact_value),
        _binding(
            "nonnegative-compact-guard",
            "_PyLong_IsNonNegativeCompact",
            nonnegative_compact,
        ),
        _binding("generic-new-reference", "_Py_NewRef", new_ref),
        *tuple(
            _binding(
                f"fast-stackref-new-implementation-{ordinal}",
                "_PyStackRef_FromPyObjectNew",
                region,
            )
            for ordinal, region in enumerate(stackref_new, start=1)
            if profile.result_route == "object-cell-new-reference"
        ),
        *tuple(
            _binding(
                f"fast-stackref-borrow-implementation-{ordinal}",
                region.provenance_name,
                region,
            )
            for ordinal, region in enumerate(stackref_borrow, start=1)
        ),
        *(
            (
                _binding(
                    "fast-unicode-reader-inline",
                    "PyUnicode_READ_CHAR",
                    unicode_read_char,
                ),
            )
            if unicode_read_char is not None
            else ()
        ),
        *(
            (
                _binding(
                    "generic-unicode-reader-inline",
                    "PyUnicode_READ",
                    unicode_read,
                ),
                _binding(
                    "generic-unicode-char-provider",
                    "unicode_char",
                    unicode_char,
                ),
                _binding(
                    "generic-latin1-wrapper",
                    "get_latin1_char",
                    latin1_char,
                ),
            )
            if all(item is not None for item in (
                unicode_read,
                unicode_char,
                latin1_char,
            ))
            else ()
        ),
        *(
            (_binding(
                "configured-generic-cell-provider",
                configured_provider.provenance_name,
                configured_provider,
            ),)
            if configured_provider is not None
            else ()
        ),
        *configured_bindings,
    )
    fast_cell_bindings = (
        _macro_definition_bindings(
            cpython_root,
            role="fast-cell-layout",
            symbol=profile.fast_cell_reader,
            source_file=profile.macro_source_file,
        )
        if profile.result_route == "ascii-singleton-borrow"
        else _macro_bindings(
            cpython_root,
            role="fast-cell-layout",
            symbol=profile.fast_cell_reader,
            source_file=profile.macro_source_file,
        )
    )
    unicode_macro_bindings = (
        (
            *_macro_definition_bindings(
                cpython_root,
                role="unicode-read-layout",
                symbol="PyUnicode_READ",
                source_file="Include/cpython/unicodeobject.h",
            ),
            *_macro_definition_bindings(
                cpython_root,
                role="unicode-kind-layout",
                symbol="PyUnicode_KIND",
                source_file="Include/cpython/unicodeobject.h",
            ),
            *_macro_definition_bindings(
                cpython_root,
                role="unicode-data-layout",
                symbol="PyUnicode_DATA",
                source_file="Include/cpython/unicodeobject.h",
            ),
            *tuple(
                binding
                for width in (1, 2, 4)
                for binding in _macro_definition_bindings(
                    cpython_root,
                    role=f"unicode-{width}byte-data-layout",
                    symbol=f"PyUnicode_{width}BYTE_DATA",
                    source_file="Include/cpython/unicodeobject.h",
                )
            ),
            *_macro_definition_bindings(
                cpython_root,
                role="unicode-length-layout",
                symbol="PyUnicode_GET_LENGTH",
                source_file="Include/cpython/unicodeobject.h",
            ),
            *(
                _macro_definition_bindings(
                    cpython_root,
                    role="compact-ascii-predicate",
                    symbol="PyUnicode_IS_COMPACT_ASCII",
                    source_file="Include/cpython/unicodeobject.h",
                )
                if profile.index_mode == "nonnegative-compact-ascii"
                else ()
            ),
            *_macro_definition_bindings(
                cpython_root,
                role="generic-latin1-alias",
                symbol="LATIN1",
                source_file="Objects/unicodeobject.c",
            ),
            *_macro_definition_bindings(
                cpython_root,
                role="ascii-singleton-selector",
                symbol="_Py_LATIN1_CHR",
                source_file="Include/internal/pycore_global_strings.h",
            ),
            *_macro_definition_bindings(
                cpython_root,
                role="singleton-root",
                symbol="_Py_SINGLETON",
                source_file="Include/internal/pycore_global_objects.h",
            ),
            *_macro_definition_bindings(
                cpython_root,
                role="ascii-array-length",
                symbol="Py_ARRAY_LENGTH",
                source_file="Include/pymacro.h",
            ),
            _source_pattern_binding(
                cpython_root,
                role="ascii-singleton-array-layout",
                symbol="ascii[128]",
                source_file="Include/internal/pycore_global_strings.h",
                pattern=(
                    r"struct\s*\{\s*PyASCIIObject\s+_ascii\s*;\s*"
                    r"uint8_t\s+_data\s*\[\s*2\s*\]\s*;\s*\}\s*"
                    r"ascii\s*\[\s*128\s*\]\s*;"
                ),
            ),
        )
        if profile.result_route == "ascii-singleton-borrow"
        else ()
    )
    macro_bindings = (
        *fast_cell_bindings,
        *_macro_bindings(
            cpython_root,
            role="exact-int-predicate",
            symbol="PyLong_CheckExact",
            source_file="Include/longobject.h",
        ),
        *_macro_bindings(
            cpython_root,
            role="exact-container-predicate",
            symbol=profile.exact_predicate,
            source_file=profile.predicate_source_file,
        ),
        *_macro_bindings(
            cpython_root,
            role="generic-new-reference-macro",
            symbol="Py_NewRef",
            source_file="Include/refcount.h",
        ),
        *(
            _macro_bindings(
                cpython_root,
                role="fast-stackref-new-macro",
                symbol="PyStackRef_FromPyObjectNew",
                source_file="Include/internal/pycore_stackref.h",
            )
            if profile.result_route == "object-cell-new-reference"
            else ()
        ),
        *(
            _macro_definition_bindings(
                cpython_root,
                role="fast-stackref-borrow-macro",
                symbol="PyStackRef_FromPyObjectBorrow",
                source_file="Include/internal/pycore_stackref.h",
            )
            if profile.result_route == "ascii-singleton-borrow"
            else ()
        ),
        *unicode_macro_bindings,
    )
    return (
        profile,
        action,
        (*region_bindings, *macro_bindings),
        dispatch.provenance_name,
    )


def render_indexed_sequence_slice(profile: _IndexedSequenceProfile) -> str:
    """Render the source-normalized indexed-result observation quotient."""

    if profile.result_route == "object-cell-new-reference":
        ownership_declaration = (
            "extern void _CRISObservedNewReference(PyObject *object);\n"
        )
        ownership_observation = "_CRISObservedNewReference"
        storage_name = "items"
        index_name = "index"
    elif profile.result_route == "ascii-singleton-borrow":
        ownership_declaration = (
            "extern void _CRISObservedImmortalBorrow(PyObject *object);\n"
        )
        ownership_observation = "_CRISObservedImmortalBorrow"
        storage_name = "ascii_singletons"
        index_name = "codepoint"
    else:
        raise CompCertBridgeError(
            "indexed-sequence profile has an unknown result route"
        )

    selected = f"""    PyObject *result = {storage_name}[{index_name}];
    {ownership_observation}(result);
    return result;
"""
    return f"""struct _object;
typedef struct _object PyObject;

{ownership_declaration}

PyObject *_CRISFast(PyObject **{storage_name}, unsigned long {index_name}) {{
{selected}}}

PyObject *_CRISGeneric(PyObject **{storage_name}, unsigned long {index_name}) {{
{selected}}}
"""


def build_guard_selected_indexed_sequence_clight_evidence(
    *,
    cpython_root: Path,
    project_root: Path,
    rule: SpecializationRule,
    subscript_evidence: SubscriptEvidence,
    generic_path: GenericPathIR,
    output_dir: Path,
    toolchain: CompCertToolchain,
) -> GuardSelectedIndexedSequenceClightEvidence:
    """Compile and kernel-check one exact indexed-sequence observation."""

    cpython_root = cpython_root.resolve()
    project_root = project_root.resolve()
    output_dir = output_dir.resolve()
    profile, action, source_bindings, dispatch_symbol = (
        _extract_source_bindings(
        cpython_root=cpython_root,
        rule=rule,
        evidence=subscript_evidence,
        generic_path=generic_path,
        toolchain=toolchain,
        output_dir=output_dir,
    ))
    macro_effect, action_part = _macro_components(
        rule, OPAQUE_BINARY_POINTER_NULL_OBSERVATION
    )
    guard_bindings = _guard_bindings(rule)
    try:
        generated_postlude = extract_generated_tier1_binary_postlude(
            cpython_root=cpython_root,
            fast_target=rule.name,
            generic_target=rule.deopt.target,
            fast_action_marker=rule.fast_action.uop,
            generic_action_marker="_" + rule.deopt.target,
            canonical_kind=(
                GENERATED_SUCCESS_ONLY_RETAINED_BINARY_POSTLUDE_KIND
            ),
            canonical_profile=(
                GUARD_SELECTED_INDEXED_SEQUENCE_POSTLUDE_PROFILE
            ),
        )
    except GeneratedTier1IRError as exc:
        raise CompCertBridgeError(
            "generated indexed-sequence Tier-1 postlude changed"
        ) from exc

    slice_text = render_indexed_sequence_slice(profile)
    stem = "GuardSelectedIndexedSequenceClight"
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
            "clightgen did not produce indexed-sequence action AST"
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

    evidence = GuardSelectedIndexedSequenceClightEvidence(
        schema_version=(
            GUARD_SELECTED_INDEXED_SEQUENCE_CLIGHT_EVIDENCE_SCHEMA_VERSION
        ),
        evidence_id="",
        status=(
            "clight-guard-selected-indexed-sequence-observation-kernel-checked"
        ),
        helper=None,
        operation="subscript",
        value_domain="subscript-source-slice",
        source_variant=profile.source_variant,
        fast_entry_symbol=rule.fast_action.uop,
        generic_dispatch_symbol=dispatch_symbol,
        fast_cell_reader=profile.fast_cell_reader,
        generic_cell_reader=profile.generic_cell_reader,
        index_projection_kind=profile.index_projection_kind,
        cell_projection_kind=profile.cell_projection_kind,
        ownership_projection_kind=profile.ownership_projection_kind,
        result_observation_kind=profile.result_observation_kind,
        fast_source_file=action.span.source_file,
        fast_source_line=action.span.start_line,
        fast_source_end_line=action.span.end_line,
        fast_body_sha256=sha256(rule.fast_action.body.encode()).hexdigest(),
        fast_region_source_sha256=action.source_hash,
        source_normalization_profile=profile.source_normalization_profile,
        source_normalization_bindings=source_bindings,
        runtime_guard_source_bindings=guard_bindings,
        installation_source_facts=subscript_evidence.source_branch_facts,
        installation_semantic_sha256=_digest({
            "variant": subscript_evidence.variant_id,
            "facts": subscript_evidence.source_branch_facts,
            "locations": subscript_evidence.installation_locations,
        }),
        fast_macro_source_file=rule.source.file,
        fast_macro_source_line=action_part.source_line,
        fast_macro_body_sha256=action_part.body_sha256,
        macro_effect_semantic_sha256=macro_effect.semantic_sha256,
        macro_effect_source_witness_sha256=(
            macro_effect.source_witness_sha256
        ),
        fast_postlude_source_protocol=(
            profile.fast_postlude_source_protocol
        ),
        generic_postlude_source_protocol=(
            profile.generic_postlude_source_protocol
        ),
        canonical_postlude_profile=(
            GUARD_SELECTED_INDEXED_SEQUENCE_POSTLUDE_PROFILE
        ),
        generated_postlude_ir=generated_postlude,
        generic_path_semantic_sha256=generic_path.semantic_sha256,
        generic_path_binding_sha256=generic_path.binding_sha256,
        observation_model_id=(
            GUARD_SELECTED_INDEXED_SEQUENCE_OBSERVATION_MODEL_ID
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
        rocq_generic_globalenv_theorem=(
            "extracted_generic_globalenv_binding"
        ),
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
    validate_guard_selected_indexed_sequence_clight_evidence(evidence)
    return evidence


def validate_guard_selected_indexed_sequence_clight_evidence(
    evidence: GuardSelectedIndexedSequenceClightEvidence,
) -> None:
    """Fail closed on an incomplete or overstated indexed-sequence receipt."""

    try:
        validate_generated_tier1_binary_postlude(
            evidence.generated_postlude_ir
        )
    except GeneratedTier1IRError as exc:
        raise CompCertBridgeError(
            "invalid generated indexed-sequence Tier-1 postlude receipt"
        ) from exc

    profile = next(
        (
            item
            for item in _INDEXED_PROFILES
            if item.source_variant == evidence.source_variant
        ),
        None,
    )
    if profile is None:
        raise CompCertBridgeError(
            "indexed-sequence receipt has an unknown source profile"
        )

    sha256_pattern = re.compile(r"[0-9a-f]{64}")
    hashes = (
        evidence.fast_body_sha256,
        evidence.fast_region_source_sha256,
        evidence.installation_semantic_sha256,
        evidence.fast_macro_body_sha256,
        evidence.macro_effect_semantic_sha256,
        evidence.macro_effect_source_witness_sha256,
        evidence.generated_postlude_ir.semantic_sha256,
        evidence.generated_postlude_ir.source_witness_sha256,
        evidence.generic_path_semantic_sha256,
        evidence.generic_path_binding_sha256,
        evidence.clightgen_executable_sha256,
        evidence.combined_slice_sha256,
        evidence.clight_ast_sha256,
        evidence.rocq_common_proof_sha256,
        evidence.rocq_certificate_sha256,
    )
    roles = tuple(item[0] for item in evidence.source_normalization_bindings)
    role_symbols = {
        role: symbol
        for role, symbol, _source, _start, _end, _hash
        in evidence.source_normalization_bindings
    }
    required = {
        "fast-action-entry": evidence.fast_entry_symbol,
        "generic-selector-route": evidence.generic_dispatch_symbol,
        "generic-dispatch-uop": "_BINARY_OP",
        "generic-mapping-dispatch": "PyObject_GetItem",
        "exact-container-type": profile.type_symbol,
        "container-mapping-table": profile.mapping_symbol,
        "generic-slot-provider": profile.slot_provider,
        "generic-cell-reader": evidence.generic_cell_reader,
        "exact-int-type": "PyLong_Type",
        "int-number-table": "long_as_number",
        "index-predicate": "_PyIndex_Check",
        "number-index-exact-branch": "_PyNumber_Index",
        "number-as-ssize": "PyNumber_AsSsize_t",
        "long-as-ssize-compact": "PyLong_AsSsize_t",
        "compact-predicate": "_PyLong_IsCompact",
        "compact-value": "_PyLong_CompactValue",
        "nonnegative-compact-guard": "_PyLong_IsNonNegativeCompact",
        "generic-new-reference": "_Py_NewRef",
        "fast-cell-layout": evidence.fast_cell_reader,
        "exact-int-predicate": "PyLong_CheckExact",
        "exact-container-predicate": profile.exact_predicate,
    }
    if profile.index_mode == "signed-negative-length-wrap":
        required["configured-generic-cell-provider"] = "list_get_item_ref"
        required_configured_roles = {
            "configured-build",
            "configured-source-unit",
            "configured-provider-projection",
        }
    else:
        required_configured_roles = set()
    def has_role(role_prefix: str, symbol: str | None = None) -> bool:
        return any(
            (role == role_prefix or role.startswith(role_prefix + "-"))
            and (symbol is None or role_symbols.get(role) == symbol)
            for role in roles
        )

    if profile.result_route == "object-cell-new-reference":
        route_roles_ok = bool(
            has_role("fast-stackref-new-implementation")
            and has_role(
                "fast-stackref-new-macro",
                "PyStackRef_FromPyObjectNew",
            )
            and not has_role("fast-stackref-borrow-implementation")
            and not has_role("fast-stackref-borrow-macro")
        )
    elif profile.result_route == "ascii-singleton-borrow":
        required.update({
            "generic-unicode-reader-inline": "PyUnicode_READ",
            "generic-unicode-char-provider": "unicode_char",
            "generic-latin1-wrapper": "get_latin1_char",
            "ascii-singleton-array-layout": "ascii[128]",
        })
        if profile.index_mode == "nonnegative-unicode-ascii":
            required["fast-unicode-reader-inline"] = "PyUnicode_READ_CHAR"
            fast_reader_role_ok = not has_role("compact-ascii-predicate")
        elif profile.index_mode == "nonnegative-compact-ascii":
            required["compact-ascii-predicate"] = (
                "PyUnicode_IS_COMPACT_ASCII"
            )
            fast_reader_role_ok = not has_role(
                "fast-unicode-reader-inline"
            )
        else:
            fast_reader_role_ok = False
        route_roles_ok = bool(
            fast_reader_role_ok
            and sum(
                role.startswith("fast-stackref-borrow-implementation-")
                for role in roles
            )
            == 2
            and has_role(
                "fast-stackref-borrow-macro",
                "PyStackRef_FromPyObjectBorrow",
            )
            and has_role("fast-cell-layout", profile.fast_cell_reader)
            and has_role("unicode-read-layout", "PyUnicode_READ")
            and has_role("unicode-kind-layout", "PyUnicode_KIND")
            and has_role("unicode-data-layout", "PyUnicode_DATA")
            and has_role(
                "unicode-1byte-data-layout",
                "PyUnicode_1BYTE_DATA",
            )
            and has_role(
                "unicode-2byte-data-layout",
                "PyUnicode_2BYTE_DATA",
            )
            and has_role(
                "unicode-4byte-data-layout",
                "PyUnicode_4BYTE_DATA",
            )
            and has_role(
                "unicode-length-layout",
                "PyUnicode_GET_LENGTH",
            )
            and has_role("generic-latin1-alias", "LATIN1")
            and has_role("ascii-singleton-selector", "_Py_LATIN1_CHR")
            and has_role("singleton-root", "_Py_SINGLETON")
            and has_role("ascii-array-length", "Py_ARRAY_LENGTH")
            and not has_role("fast-stackref-new-implementation")
            and not has_role("fast-stackref-new-macro")
        )
    else:
        route_roles_ok = False
    generated = evidence.generated_postlude_ir
    if (
        evidence.schema_version
        != GUARD_SELECTED_INDEXED_SEQUENCE_CLIGHT_EVIDENCE_SCHEMA_VERSION
        or evidence.status
        != "clight-guard-selected-indexed-sequence-observation-kernel-checked"
        or evidence.helper is not None
        or evidence.operation != "subscript"
        or evidence.value_domain != "subscript-source-slice"
        or evidence.fast_cell_reader != profile.fast_cell_reader
        or evidence.generic_cell_reader != profile.generic_cell_reader
        or evidence.index_projection_kind != profile.index_projection_kind
        or evidence.cell_projection_kind != profile.cell_projection_kind
        or evidence.ownership_projection_kind
        != profile.ownership_projection_kind
        or evidence.result_observation_kind
        != profile.result_observation_kind
        or evidence.source_normalization_profile
        != profile.source_normalization_profile
        or any(role_symbols.get(role) != symbol for role, symbol in required.items())
        or not required_configured_roles <= set(roles)
        or len(set(roles)) != len(roles)
        or not route_roles_ok
        or not any(
            role.startswith("generic-new-reference-macro-")
            and role_symbols[role] == "Py_NewRef"
            for role in roles
        )
        or any(
            not source_file
            or start < 1
            or end < start
            or sha256_pattern.fullmatch(content_hash) is None
            for _role, _symbol, source_file, start, end, content_hash
            in evidence.source_normalization_bindings
        )
        or len(evidence.runtime_guard_source_bindings)
        != profile.runtime_guard_count
        or any(
            not stack_offsets
            or source_file != "Python/bytecodes.c"
            or source_line < 1
            or sha256_pattern.fullmatch(content_hash) is None
            for _uop, stack_offsets, source_file, source_line, content_hash
            in evidence.runtime_guard_source_bindings
        )
        or len(tuple(
            fact for fact in evidence.installation_source_facts if fact[1]
        )) != profile.installation_true_count
        or evidence.fast_postlude_source_protocol
        != profile.fast_postlude_source_protocol
        or evidence.generic_postlude_source_protocol
        != profile.generic_postlude_source_protocol
        or evidence.canonical_postlude_profile
        != GUARD_SELECTED_INDEXED_SEQUENCE_POSTLUDE_PROFILE
        or generated.canonical_kind
        != GENERATED_SUCCESS_ONLY_RETAINED_BINARY_POSTLUDE_KIND
        or generated.canonical_profile != evidence.canonical_postlude_profile
        or generated.fast.error_transfer != "no-action-error-transfer"
        or generated.generic.error_transfer != "interpreter-error-unwind"
        or generated.fast.cleanup_realization != "post-action-consumes-two"
        or generated.generic.cleanup_realization != "post-action-consumes-two"
        or evidence.observation_model_id
        != GUARD_SELECTED_INDEXED_SEQUENCE_OBSERVATION_MODEL_ID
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
        or any(sha256_pattern.fullmatch(item) is None for item in hashes)
        or not set(evidence.rocq_axioms) <= _ALLOWED_COMPCERT_AXIOMS
        or not evidence.contract_derivation_ready
        or evidence.evidence_id != evidence.expected_evidence_id()
    ):
        raise CompCertBridgeError(
            "invalid or overstated guard-selected indexed-sequence receipt"
        )


def validate_guard_selected_indexed_sequence_macro_binding(
    rule: SpecializationRule,
    evidence: GuardSelectedIndexedSequenceClightEvidence,
) -> None:
    """Bind one indexed-sequence receipt to the exact current RuleIR."""

    validate_guard_selected_indexed_sequence_clight_evidence(evidence)
    macro_effect, action_part = _macro_components(
        rule, OPAQUE_BINARY_POINTER_NULL_OBSERVATION
    )
    current_guards = _guard_bindings(rule)
    derived_source_contract = (
        "compcert-guard-selected-indexed-sequence:" + evidence.evidence_id
    )
    original_source_contract = f"trusted:uop:{rule.fast_action.uop}"
    profile = _rule_shape_profile(rule)
    if (
        profile is None
        or profile.source_variant != evidence.source_variant
    ):
        raise CompCertBridgeError(
            "indexed-sequence receipt does not bind the current guard/action"
        )
    if (
        rule.fast_action.uop != evidence.fast_entry_symbol
        or rule.source.file != evidence.fast_macro_source_file
        or rule.fast_action.source_line != evidence.fast_source_line
        or action_part.source_line != evidence.fast_macro_source_line
        or action_part.body_text != rule.fast_action.body
        or sha256(rule.fast_action.body.encode()).hexdigest()
        != evidence.fast_body_sha256
        or action_part.body_sha256 != evidence.fast_macro_body_sha256
        or current_guards != evidence.runtime_guard_source_bindings
        or macro_effect.semantic_sha256
        != evidence.macro_effect_semantic_sha256
        or macro_effect.source_witness_sha256
        != evidence.macro_effect_source_witness_sha256
        or macro_effect.input_extent.key() != (2, 0, 0)
        or macro_effect.output_extent.key() != (1, 0, 0)
        or macro_effect.realization_kind != "retained-action-then-cleanup"
        or evidence.generated_postlude_ir.fast.target != rule.name
        or evidence.generated_postlude_ir.fast.action_marker
        != rule.fast_action.uop
        or evidence.generated_postlude_ir.generic.target != rule.deopt.target
        or evidence.generated_postlude_ir.generic.action_marker
        != "_" + rule.deopt.target
        or rule.fast_action.trusted_contract
        not in {original_source_contract, derived_source_contract}
    ):
        raise CompCertBridgeError(
            "indexed-sequence Clight receipt does not bind the current RuleIR"
        )
