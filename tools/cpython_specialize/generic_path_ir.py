from __future__ import annotations

"""Guard-directed extraction of the relevant CPython generic path.

The generic interpreter operation may implement many Python cases.  A
specialization proof needs only the cases reachable when its installation and
runtime assumptions hold.  This module records that restricted source path;
it does not ask a reviewer to write the whole generic opcode semantics.

Concrete C names are retained as content-addressed provenance.  Proof
identity is computed from assumption/transition kinds and the final C
primitive.  Unknown or ambiguous edges fail closed and are reported as a
semantic frontier instead of being silently approximated.
"""

from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
from pathlib import Path
import re
from types import SimpleNamespace
from typing import Any, Iterable, Mapping, Sequence

from .extractor import analyze_cpython_source_file
from .ir import SpecializationRule
from .predicate_semantics import PREDICATE_SEMANTIC_CATALOG
from .source_effect_ir import (
    SourceEffect,
    SourceCallGraphEdge,
    SourceEffectError,
    SourceEffectIndex,
    SourceEffectRegion,
    SourceSpan,
)


GENERIC_PATH_IR_SCHEMA_VERSION = 1


class GenericPathExtractionError(ValueError):
    pass


def _digest(value: object) -> str:
    return sha256(
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        ).encode()
    ).hexdigest()


@dataclass(frozen=True)
class ContentAddressedSourceSpan:
    source_file: str
    start_line: int
    end_line: int
    content_sha256: str


@dataclass(frozen=True)
class SpecializationAssumption:
    kind: str
    relation: str
    operand_bindings: tuple[str, ...]
    origin: str
    semantic_sha256: str = ""

    def with_identity(self) -> "SpecializationAssumption":
        payload = {
            "kind": self.kind,
            "relation": self.relation,
            "operand_shape": tuple(
                "stack-slot" if item.startswith("stack:") else "selector"
                for item in self.operand_bindings
            ),
            "origin": self.origin,
        }
        return replace(self, semantic_sha256=_digest(payload))


@dataclass(frozen=True)
class SpecializationContext:
    assumptions: tuple[SpecializationAssumption, ...]
    selector_count: int
    runtime_guard_count: int
    semantic_sha256: str


@dataclass(frozen=True)
class GenericPathStep:
    kind: str
    transition: str
    branch_outcomes: tuple[str, ...]
    input_roles: tuple[str, ...]
    output_roles: tuple[str, ...]
    source_symbol: str
    source_span: ContentAddressedSourceSpan
    semantic_sha256: str = ""

    def with_identity(self) -> "GenericPathStep":
        payload = {
            "kind": self.kind,
            "transition": self.transition,
            "branch_outcomes": self.branch_outcomes,
            "input_roles": self.input_roles,
            "output_roles": self.output_roles,
        }
        return replace(self, semantic_sha256=_digest(payload))


@dataclass(frozen=True)
class SemanticFrontierItem:
    primitive_kind: str
    contract_id: str
    resolution: str
    source_symbol: str
    source_span: ContentAddressedSourceSpan
    semantic_sha256: str = ""

    def with_identity(self) -> "SemanticFrontierItem":
        payload = {
            "primitive_kind": self.primitive_kind,
            "contract_id": self.contract_id,
            "resolution": self.resolution,
        }
        return replace(self, semantic_sha256=_digest(payload))


@dataclass(frozen=True)
class GenericPathIR:
    schema_version: int
    extraction_kind: str
    context: SpecializationContext
    semantic_operation: str
    value_domain: str
    input_arity: int
    output_arity: int
    steps: tuple[GenericPathStep, ...]
    semantic_frontier: tuple[SemanticFrontierItem, ...]
    source_effect_semantic_hash: str
    source_content_hash: str
    semantic_sha256: str
    binding_sha256: str
    diagnostics: tuple[str, ...] = ()

    @property
    def resolved(self) -> bool:
        return all(
            item.resolution == "reviewed-primitive-contract"
            for item in self.semantic_frontier
        )

    @property
    def provenance(self) -> tuple[str, ...]:
        return tuple(
            f"{step.source_span.source_file}:"
            f"{step.source_span.start_line}-{step.source_span.end_line}:"
            f"generic-path:{step.kind}:{step.semantic_sha256}:"
            f"path={self.semantic_sha256}:binding={self.binding_sha256}"
            for step in self.steps
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class PredicateTypeBoundary:
    """Minimal reviewed bridge from a predicate meaning to a C exact type.

    This is an atomic representation boundary, not an opcode model.  Once a
    guard is bound to one of these predicate semantics, the type and protocol
    initializer edges themselves are discovered from CPython source.
    """

    semantic_kinds: tuple[str, ...]
    exact_type_object: str
    value_domain: str
    payload_codec_contract: str
    result_codec_contract: str


_PREDICATE_TYPE_BOUNDARIES = (
    PredicateTypeBoundary(
        ("exact-compact-int",),
        "PyLong_Type",
        "exact-compact-int",
        "cpython.long.payload-codec.v1",
        "cpython.long.result-boxing.v1",
    ),
    PredicateTypeBoundary(
        ("exact-int",),
        "PyLong_Type",
        "exact-int",
        "cpython.long.payload-codec.v1",
        "cpython.long.result-boxing.v1",
    ),
    PredicateTypeBoundary(
        ("exact-float",),
        "PyFloat_Type",
        "exact-float",
        "cpython.float.payload-codec.v1",
        "cpython.float.result-boxing.v1",
    ),
)


_C_OPERATOR_SEMANTICS = {
    "+": "add",
    "-": "subtract",
    "*": "multiply",
}


# These labels identify fields of CPython's public ``PyNumberMethods`` C ABI.
# They are used only to keep the selected generic dispatch route distinct; for
# exact (not necessarily compact) integers they do *not* assign a mathematical
# meaning to the implementation leaf.  The proof authority for that case is
# the shared C leaf reached by both paths.
_NUMBER_SLOT_OPERATION = {
    "nb_add": "add",
    "nb_subtract": "subtract",
    "nb_multiply": "multiply",
}


_RELEVANT_SOURCE_FILES = (
    "Include/pytypedefs.h",
    "Include/cpython/object.h",
    "Python/bytecodes.c",
    "Python/ceval.c",
    "Objects/abstract.c",
    "Objects/longobject.c",
    "Objects/floatobject.c",
)


_INDEX_CACHE: dict[tuple[str, tuple[tuple[str, str], ...]], SourceEffectIndex] = {}


_TRUTH_SOURCE_FILES = (
    "Include/pytypedefs.h",
    "Include/object.h",
    "Include/cpython/object.h",
    "Python/bytecodes.c",
    "Python/specialize.c",
    "Objects/object.c",
    "Objects/typeobject.c",
    "Objects/boolobject.c",
    "Objects/longobject.c",
    "Objects/listobject.c",
    "Objects/unicodeobject.c",
)


_TRUTH_INDEX_CACHE: dict[
    tuple[str, tuple[tuple[str, str], ...]], SourceEffectIndex
] = {}


_COMPARE_SOURCE_FILES = (
    "Include/pytypedefs.h",
    "Include/object.h",
    "Include/cpython/object.h",
    "Python/bytecodes.c",
    "Python/specialize.c",
    "Objects/object.c",
    "Objects/longobject.c",
    "Objects/floatobject.c",
    "Objects/unicodeobject.c",
)


_COMPARE_INDEX_CACHE: dict[
    tuple[str, tuple[tuple[str, str], ...]], SourceEffectIndex
] = {}


_UNPACK_SOURCE_FILES = (
    "Python/bytecodes.c",
    "Python/specialize.c",
    "Python/ceval.c",
)


_UNPACK_INDEX_CACHE: dict[
    tuple[str, tuple[tuple[str, str], ...]], SourceEffectIndex
] = {}


_SUBSCRIPT_SOURCE_FILES = (
    "Include/pytypedefs.h",
    "Include/object.h",
    "Include/longobject.h",
    "Include/tupleobject.h",
    "Include/refcount.h",
    "Include/cpython/object.h",
    "Include/cpython/longintrepr.h",
    "Include/cpython/tupleobject.h",
    "Include/cpython/unicodeobject.h",
    "Include/sliceobject.h",
    "Include/internal/pycore_abstract.h",
    "Include/internal/pycore_global_objects.h",
    "Include/internal/pycore_global_strings.h",
    "Include/internal/pycore_long.h",
    "Include/internal/pycore_stackref.h",
    "Python/bytecodes.c",
    "Python/specialize.c",
    "Python/ceval.c",
    "Objects/abstract.c",
    "Objects/typeobject.c",
    "Objects/dictobject.c",
    "Objects/listobject.c",
    "Objects/longobject.c",
    "Objects/sliceobject.c",
    "Objects/tupleobject.c",
    "Objects/unicodeobject.c",
)


_SUBSCRIPT_INDEX_CACHE: dict[
    tuple[str, tuple[tuple[str, str], ...]], SourceEffectIndex
] = {}


_LOAD_ATTR_SOURCE_FILES = (
    "Include/pytypedefs.h",
    "Include/object.h",
    "Include/cpython/object.h",
    "Include/internal/pycore_ceval.h",
    "Python/bytecodes.c",
    "Python/specialize.c",
    "Python/ceval.c",
    "Objects/object.c",
    "Objects/typeobject.c",
    "Objects/moduleobject.c",
    "Objects/dictobject.c",
)


_LOAD_ATTR_INDEX_CACHE: dict[
    tuple[str, tuple[tuple[str, str], ...]], SourceEffectIndex
] = {}


_LOAD_GLOBAL_SOURCE_FILES = (
    "Python/bytecodes.c",
    "Python/specialize.c",
    "Python/ceval.c",
    "Objects/dictobject.c",
)


_LOAD_GLOBAL_INDEX_CACHE: dict[
    tuple[str, tuple[tuple[str, str], ...]], SourceEffectIndex
] = {}


_STORE_ATTR_SOURCE_FILES = (
    "Include/pytypedefs.h",
    "Include/object.h",
    "Include/cpython/object.h",
    "Include/descrobject.h",
    "Include/internal/pycore_object.h",
    "Python/bytecodes.c",
    "Python/specialize.c",
    "Python/structmember.c",
    "Objects/object.c",
    "Objects/descrobject.c",
    "Objects/dictobject.c",
)


_STORE_ATTR_INDEX_CACHE: dict[
    tuple[str, tuple[tuple[str, str], ...]], SourceEffectIndex
] = {}


@dataclass(frozen=True)
class TruthPathBoundary:
    value_domain: str
    exact_type_object: str | None
    slot_chain: tuple[str, ...]
    final_slot: str | None


_TRUTH_PATH_BOUNDARIES = {
    boundary.value_domain: boundary
    for boundary in (
        TruthPathBoundary("exact-bool", None, (), None),
        TruthPathBoundary("none-singleton", None, (), None),
        TruthPathBoundary(
            "exact-int", "PyLong_Type", ("nb_bool",), "nb_bool"
        ),
        TruthPathBoundary(
            "exact-list",
            "PyList_Type",
            ("nb_bool", "mp_length"),
            "mp_length",
        ),
        TruthPathBoundary(
            "exact-string",
            "PyUnicode_Type",
            ("nb_bool", "mp_length"),
            "mp_length",
        ),
    )
}


@dataclass(frozen=True)
class ComparisonPathBoundary:
    value_domain: str
    exact_type_object: str
    provider_kind: str


_COMPARISON_PATH_BOUNDARIES = {
    boundary.value_domain: boundary
    for boundary in (
        ComparisonPathBoundary(
            "exact-compact-int", "PyLong_Type", "compact-int"
        ),
        ComparisonPathBoundary("exact-float", "PyFloat_Type", "float"),
        ComparisonPathBoundary(
            "exact-string", "PyUnicode_Type", "unicode-eq-ne"
        ),
    )
}


def supports_guard_directed_generic_path(rule: SpecializationRule) -> bool:
    """Whether a production provider must handle this rule fail-closed."""

    if rule.family != "BINARY_OP" or len(rule.guards) != 2:
        return False
    semantic_kinds = []
    for guard in rule.guards:
        if guard.predicate_semantic_id is None:
            return False
        try:
            semantic_kinds.append(
                PREDICATE_SEMANTIC_CATALOG.entry(
                    guard.predicate_semantic_id
                ).semantic_kind
            )
        except ValueError:
            return False
    # These domains have end-to-end Rocq renderers that consume GenericPathIR
    # as proof authority.  Arbitrary-precision integers remain fail-closed at
    # their multi-function arithmetic frontier until that frontier has a
    # reviewed primitive contract.
    return bool(semantic_kinds) and frozenset(semantic_kinds) in {
        frozenset({"exact-compact-int"}),
        frozenset({"exact-float"}),
    }


def _read_source(
    root: Path,
    relative: str,
    overrides: Mapping[str, Path],
) -> str:
    path = overrides.get(relative, root / relative)
    if not path.is_file():
        raise GenericPathExtractionError(
            f"generic path source file is missing: {relative}"
        )
    return path.read_text(errors="surrogateescape")


def _source_fingerprint(
    root: Path,
    files: Sequence[str],
    overrides: Mapping[str, Path],
) -> tuple[tuple[str, str], ...]:
    return tuple(
        (relative, sha256(_read_source(root, relative, overrides).encode()).hexdigest())
        for relative in files
    )


def _effect_index(
    root: Path,
    *,
    source_overrides: Mapping[str, Path] | None = None,
) -> SourceEffectIndex:
    overrides = {
        relative: path.resolve()
        for relative, path in (source_overrides or {}).items()
    }
    files = tuple(
        relative
        for relative in _RELEVANT_SOURCE_FILES
        if relative in overrides or (root / relative).is_file()
    )
    fingerprint = _source_fingerprint(root, files, overrides)
    key = (str(root.resolve()), fingerprint)
    if not overrides and key in _INDEX_CACHE:
        return _INDEX_CACHE[key]
    session = analyze_cpython_source_file(root, root / "Python/bytecodes.c")
    index = SourceEffectIndex.build(
        root,
        session.analyzer.lexer,
        files,
        source_overrides=overrides,
    )
    if not overrides:
        _INDEX_CACHE[key] = index
    return index


def _content_span(
    root: Path,
    span: SourceSpan,
    overrides: Mapping[str, Path],
) -> ContentAddressedSourceSpan:
    lines = _read_source(root, span.source_file, overrides).splitlines()
    if (
        span.start_line < 1
        or span.end_line < span.start_line
        or span.end_line > len(lines)
    ):
        raise GenericPathExtractionError(
            f"invalid generic source span: {span.source_file}:"
            f"{span.start_line}-{span.end_line}"
        )
    text = "\n".join(lines[span.start_line - 1 : span.end_line])
    return ContentAddressedSourceSpan(
        source_file=span.source_file,
        start_line=span.start_line,
        end_line=span.end_line,
        content_sha256=sha256(text.encode()).hexdigest(),
    )


def _line_span(
    root: Path,
    relative: str,
    start: int,
    end: int,
    overrides: Mapping[str, Path],
) -> ContentAddressedSourceSpan:
    return _content_span(root, SourceSpan(relative, start, end), overrides)


def _unique_region(
    index: SourceEffectIndex,
    name: str,
    *,
    kinds: Iterable[str] = (),
    source_file: str | None = None,
) -> SourceEffectRegion:
    allowed = frozenset(kinds)
    candidates = tuple(
        region
        for region in index.regions
        if region.provenance_name == name
        and (not allowed or region.region_kind in allowed)
        and (source_file is None or region.span.source_file == source_file)
    )
    if len(candidates) != 1:
        raise GenericPathExtractionError(
            f"expected one source region for {name}, got {len(candidates)}"
        )
    return candidates[0]


def _unique_effect(
    region: SourceEffectRegion,
    *,
    kind: str,
    subject: str | None = None,
    value: str | None = None,
) -> SourceEffect:
    candidates = tuple(
        effect
        for effect in region.effects
        if effect.kind == kind
        and (subject is None or effect.subject == subject)
        and (value is None or effect.value == value)
    )
    if len(candidates) != 1:
        description = f"{kind}/{subject or '*'}/{value or '*'}"
        raise GenericPathExtractionError(
            f"expected one {description} in {region.provenance_name}, "
            f"got {len(candidates)}"
        )
    return candidates[0]


def _region_text(
    root: Path,
    region: SourceEffectRegion,
    overrides: Mapping[str, Path],
) -> str:
    lines = _read_source(root, region.span.source_file, overrides).splitlines()
    return "\n".join(lines[region.span.start_line - 1 : region.span.end_line])


def _matching_source_brace(text: str, opening: int) -> int:
    """Return the matching brace while ignoring comments and literals."""

    if opening < 0 or opening >= len(text) or text[opening] != "{":
        raise GenericPathExtractionError("guarded source block has no opening brace")
    depth = 0
    index = opening
    quoted: str | None = None
    escaped = False
    while index < len(text):
        character = text[index]
        following = text[index + 1] if index + 1 < len(text) else ""
        if quoted is not None:
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == quoted:
                quoted = None
            index += 1
            continue
        if character in {'"', "'"}:
            quoted = character
            index += 1
            continue
        if character == "/" and following == "/":
            newline = text.find("\n", index + 2)
            index = len(text) if newline < 0 else newline + 1
            continue
        if character == "/" and following == "*":
            closing = text.find("*/", index + 2)
            if closing < 0:
                raise GenericPathExtractionError(
                    "unterminated comment in guarded source block"
                )
            index = closing + 2
            continue
        if character == "{":
            depth += 1
        elif character == "}":
            depth -= 1
            if depth == 0:
                return index
        index += 1
    raise GenericPathExtractionError("unterminated guarded source block")


def _compact_long_guarded_block(
    root: Path,
    leaf: SourceEffectRegion,
    overrides: Mapping[str, Path],
) -> tuple[str, ContentAddressedSourceSpan]:
    """Select only the true branch implied by the compact-pair guard."""

    text = _region_text(root, leaf, overrides)
    guard = re.search(
        r"if\s*\(\s*_PyLong_BothAreCompact\s*\([^)]*\)\s*\)\s*\{",
        text,
    )
    if guard is None:
        raise GenericPathExtractionError(
            "exact-compact context does not select one compact long branch"
        )
    opening = text.find("{", guard.start())
    closing = _matching_source_brace(text, opening)
    start_line = leaf.span.start_line + text.count("\n", 0, guard.start())
    end_line = leaf.span.start_line + text.count("\n", 0, closing)
    selected = text[guard.start() : closing + 1]
    span = _line_span(
        root,
        leaf.span.source_file,
        start_line,
        end_line,
        overrides,
    )
    # The line-addressed receipt may include indentation before the guard and
    # trailing text after the closing brace.  Re-read and require that it has
    # exactly one structurally selected compact block; downstream extraction
    # binds the precise branch body as well.
    selected_lines = _read_source(
        root, leaf.span.source_file, overrides
    ).splitlines()[start_line - 1 : end_line]
    selected_line_text = "\n".join(selected_lines)
    if selected.strip() not in selected_line_text:
        raise GenericPathExtractionError(
            "guarded compact branch line receipt is inconsistent"
        )
    return selected, span


def _located_regex(
    root: Path,
    relative: str,
    pattern: str,
    overrides: Mapping[str, Path],
    *,
    flags: int = 0,
) -> tuple[re.Match[str], ContentAddressedSourceSpan]:
    text = _read_source(root, relative, overrides)
    matches = tuple(re.finditer(pattern, text, flags))
    if len(matches) != 1:
        raise GenericPathExtractionError(
            f"expected one source pattern in {relative}, got {len(matches)}: "
            f"{pattern}"
        )
    match = matches[0]
    start = text.count("\n", 0, match.start()) + 1
    end = text.count("\n", 0, match.end()) + 1
    return match, _line_span(root, relative, start, end, overrides)


def _step(
    *,
    kind: str,
    transition: str,
    source_symbol: str,
    source_span: ContentAddressedSourceSpan,
    branch_outcomes: Iterable[str] = (),
    input_roles: Iterable[str] = (),
    output_roles: Iterable[str] = (),
) -> GenericPathStep:
    return GenericPathStep(
        kind=kind,
        transition=transition,
        branch_outcomes=tuple(branch_outcomes),
        input_roles=tuple(input_roles),
        output_roles=tuple(output_roles),
        source_symbol=source_symbol,
        source_span=source_span,
    ).with_identity()


def _frontier(
    *,
    primitive_kind: str,
    contract_id: str,
    source_symbol: str,
    source_span: ContentAddressedSourceSpan,
) -> SemanticFrontierItem:
    return SemanticFrontierItem(
        primitive_kind=primitive_kind,
        contract_id=contract_id,
        resolution="reviewed-primitive-contract",
        source_symbol=source_symbol,
        source_span=source_span,
    ).with_identity()


def _context(
    rule: SpecializationRule,
    selectors: tuple[str, ...],
) -> tuple[SpecializationContext, PredicateTypeBoundary]:
    assumptions: list[SpecializationAssumption] = []
    guard_kinds: list[str] = []
    for guard in rule.guards:
        if guard.predicate_semantic_id is None:
            raise GenericPathExtractionError(
                f"generic path guard lacks semantic binding: {guard.uop}"
            )
        entry = PREDICATE_SEMANTIC_CATALOG.entry(
            guard.predicate_semantic_id
        )
        guard_kinds.append(entry.semantic_kind)
        assumptions.append(SpecializationAssumption(
            kind="runtime-value-domain",
            relation=entry.semantic_kind,
            operand_bindings=tuple(
                f"stack:{offset}" for offset in guard.stack_offsets
            ),
            origin="runtime-guard",
        ).with_identity())
    for _selector in selectors:
        assumptions.append(SpecializationAssumption(
            kind="generic-selector",
            relation="selected-case",
            operand_bindings=("selector:case",),
            origin="installation-dataflow",
        ).with_identity())
    boundaries = tuple(
        boundary
        for boundary in _PREDICATE_TYPE_BOUNDARIES
        if guard_kinds
        and set(guard_kinds) <= set(boundary.semantic_kinds)
    )
    if len(boundaries) != 1:
        raise GenericPathExtractionError(
            "runtime guards do not determine one reviewed exact-type "
            f"boundary: {tuple(guard_kinds)}"
        )
    if len(rule.guards) != 2:
        raise GenericPathExtractionError(
            "binary generic path requires two runtime operand guards"
        )
    assumptions_tuple = tuple(assumptions)
    context_hash = _digest({
        "assumptions": sorted(item.semantic_sha256 for item in assumptions_tuple),
        "selector_count": len(selectors),
        "runtime_guard_count": len(rule.guards),
    })
    return (
        SpecializationContext(
            assumptions=assumptions_tuple,
            selector_count=len(selectors),
            runtime_guard_count=len(rule.guards),
            semantic_sha256=context_hash,
        ),
        boundaries[0],
    )


def _construction_context(
    rule: SpecializationRule,
    evidence: Any,
) -> SpecializationContext:
    """Build a family-neutral context from runtime and installer evidence."""

    assumptions: list[SpecializationAssumption] = []
    for guard in rule.guards:
        relation = None
        if guard.predicate_semantic_id is not None:
            try:
                relation = PREDICATE_SEMANTIC_CATALOG.entry(
                    guard.predicate_semantic_id
                ).semantic_kind
            except ValueError as error:
                raise GenericPathExtractionError(
                    "construction generic path has an unknown guard semantic"
                ) from error
        if relation is None:
            # Compound guards do not always have a predicate catalog entry.
            # Bind their extracted condition by content rather than exposing
            # concrete C spelling as a semantic selector.
            relation = "source-condition:" + _digest({
                "condition": guard.condition,
                "exit": guard.exit_kind,
            })
        assumptions.append(SpecializationAssumption(
            kind="runtime-guard",
            relation=relation,
            operand_bindings=tuple(
                f"stack:{offset}" for offset in guard.stack_offsets
            ),
            origin="runtime-guard",
        ).with_identity())
    assumptions.extend((
        SpecializationAssumption(
            kind="installation-context",
            relation=evidence.installation_invariant,
            operand_bindings=("selector:installed-variant",),
            origin="installation-dataflow",
        ).with_identity(),
        SpecializationAssumption(
            kind="stability-context",
            relation=evidence.stability_protocol,
            operand_bindings=("selector:runtime-stability",),
            origin="installation-dataflow",
        ).with_identity(),
    ))
    assumption_tuple = tuple(assumptions)
    return SpecializationContext(
        assumptions=assumption_tuple,
        selector_count=2,
        runtime_guard_count=len(rule.guards),
        semantic_sha256=_digest({
            "assumptions": sorted(
                item.semantic_sha256 for item in assumption_tuple
            ),
            "selector_count": 2,
            "runtime_guard_count": len(rule.guards),
        }),
    )


def extract_construction_guard_directed_generic_path(
    rule: SpecializationRule,
    cpython_root: Path,
    evidence: Any,
    *,
    source_overrides: Mapping[str, Path] | None = None,
) -> GenericPathIR:
    """Promote typed SourceEffect construction evidence to GenericPathIR.

    Construction analyzers already slice three independent source regions:
    the generic component, the installed fast component, and the
    installer/stability relation joining them.  This function packages those
    slices as the positive generic meaning.  It never accepts provenance-only
    evidence or a handwritten whole-opcode model.
    """

    source = getattr(evidence, "guard_directed_source", None)
    if source is None:
        raise GenericPathExtractionError(
            "construction evidence has no guard-directed source slices"
        )
    generic_bindings = tuple(source.generic_bindings)
    context_bindings = tuple(source.context_bindings)
    relational_bindings = tuple(source.relational_bindings)
    if not relational_bindings and (
        not generic_bindings or not context_bindings
    ):
        raise GenericPathExtractionError(
            "construction generic path lacks generic/context bindings"
        )
    relational_evidence_required = bool(
        getattr(source, "relational_evidence_required", False)
    )
    if not source.semantic_atoms or (
        not source.frontier_contracts and not relational_evidence_required
    ):
        raise GenericPathExtractionError(
            "construction generic path lacks semantic atoms/frontier contracts"
        )
    all_bindings = (
        *generic_bindings,
        *context_bindings,
        *relational_bindings,
    )
    if len(set(all_bindings)) != len(all_bindings):
        raise GenericPathExtractionError(
            "construction generic/context source slices overlap"
        )
    root = cpython_root.resolve()
    overrides = {
        relative: path.resolve()
        for relative, path in (source_overrides or {}).items()
    }
    steps: list[GenericPathStep] = []
    content_hashes: list[str] = []
    for role, bindings in (
        ("generic-transition", generic_bindings),
        ("specialization-context", context_bindings),
        ("generic-specialized-relation", relational_bindings),
    ):
        for binding in bindings:
            evidence_spans = (
                binding.selected_source_spans
                if binding.selected_source_spans
                else binding.source_spans
            )
            if not evidence_spans:
                raise GenericPathExtractionError(
                    f"source binding {binding.capability} has no spans"
                )
            for span in evidence_spans:
                addressed = _content_span(root, span, overrides)
                content_hashes.append(addressed.content_sha256)
                steps.append(_step(
                    kind=role,
                    transition=(
                        source.transition_kind
                        if role == "generic-transition"
                        else (
                            "source-effect-context-restriction"
                            if role == "specialization-context"
                            else source.transition_kind
                        )
                    ),
                    source_symbol=binding.capability,
                    source_span=addressed,
                    branch_outcomes=("selected-by-context",),
                    input_roles=(
                        "generic-state" if role == "generic-transition"
                        else (
                            "installation-and-runtime-facts"
                            if role == "specialization-context"
                            else "generic-state+installation+fast-action"
                        ),
                    ),
                    output_roles=(
                        "guarded-observation" if role == "generic-transition"
                        else (
                            "restricted-generic-region"
                            if role == "specialization-context"
                            else "guarded-observation-equivalence"
                        ),
                    ),
                ))
    first_span = steps[0].source_span
    frontier_symbol = (
        generic_bindings[0].capability
        if generic_bindings
        else relational_bindings[0].capability
    )
    frontier = tuple(
        _frontier(
            primitive_kind="source-effect-semantic-boundary",
            contract_id=contract,
            source_symbol=frontier_symbol,
            source_span=first_span,
        )
        for contract in source.frontier_contracts
    )
    context = _construction_context(rule, evidence)
    operation = evidence.generic_operation
    if not operation:
        raise GenericPathExtractionError(
            "construction generic path lacks a transition classification"
        )
    step_tuple = tuple(steps)
    semantic_sha256 = _digest({
        "schema_version": GENERIC_PATH_IR_SCHEMA_VERSION,
        "extraction_kind": "guard-directed-source-effect-slice",
        "context": context.semantic_sha256,
        "transition_kind": source.transition_kind,
        "semantic_atoms": tuple(sorted(source.semantic_atoms)),
        "relational_evidence_required": relational_evidence_required,
        "semantic_operation": operation,
        "value_domain": evidence.evidence_kind,
        "input_arity": len(rule.fast_action.inputs),
        "output_arity": len(rule.fast_action.outputs),
        "steps": tuple(step.semantic_sha256 for step in step_tuple),
        "frontier": tuple(item.semantic_sha256 for item in frontier),
    })
    source_effect_semantic_hash = _digest({
        "generic": tuple(
            binding.source_effect_semantic_hash
            for binding in generic_bindings
        ),
        "context": tuple(
            binding.source_effect_semantic_hash
            for binding in context_bindings
        ),
        "relational": tuple(
            binding.source_effect_semantic_hash
            for binding in relational_bindings
        ),
        "atomic": tuple(
            binding.atomic_contract_hash for binding in all_bindings
        ),
        "interprocedural": tuple(
            binding.interprocedural_binding_hash
            for binding in all_bindings
        ),
    })
    source_content_hash = _digest(tuple(sorted(content_hashes)))
    binding_sha256 = _digest({
        "semantic": semantic_sha256,
        "source-effect": source_effect_semantic_hash,
        "source-content": source_content_hash,
        "capabilities": tuple(
            binding.capability for binding in all_bindings
        ),
    })
    return GenericPathIR(
        schema_version=GENERIC_PATH_IR_SCHEMA_VERSION,
        extraction_kind="guard-directed-source-effect-slice",
        context=context,
        semantic_operation=operation,
        value_domain=evidence.evidence_kind,
        input_arity=len(rule.fast_action.inputs),
        output_arity=len(rule.fast_action.outputs),
        steps=step_tuple,
        semantic_frontier=frontier,
        source_effect_semantic_hash=source_effect_semantic_hash,
        source_content_hash=source_content_hash,
        semantic_sha256=semantic_sha256,
        binding_sha256=binding_sha256,
        diagnostics=(
            ("relational-c-evidence-required",)
            if relational_evidence_required
            else ()
        ),
    )


def extract_contains_guard_directed_generic_path(
    rule: SpecializationRule,
    cpython_root: Path,
    evidence: Any,
    *,
    defer_action_agreement_to_c: bool = False,
    source_overrides: Mapping[str, Path] | None = None,
) -> GenericPathIR:
    """Promote only the guard-selected membership protocol route.

    The ordinary construction path retains the reviewed direct-membership
    helper contract.  When the caller supplies relational C evidence, that
    contract is unnecessary: fast and generic are routed to one opaque leaf,
    so its hash/equality/unhashable implementation is never interpreted.
    Context/profile frontiers remain explicit.
    """

    if (
        rule.family != "CONTAINS_OP"
        or rule.deopt.target != "CONTAINS_OP"
        or evidence.evidence_kind != "contains-op-construction"
        or evidence.guard_directed_source is None
    ):
        raise GenericPathExtractionError(
            "membership generic path lacks construction evidence"
        )
    if not defer_action_agreement_to_c:
        return extract_construction_guard_directed_generic_path(
            rule,
            cpython_root,
            evidence,
            source_overrides=source_overrides,
        )

    helper_frontier_marker = (
        "reviewed dict/set membership helper contracts"
    )
    retained_frontier = tuple(
        statement
        for statement in evidence.remaining_contracts
        if helper_frontier_marker not in statement
    )
    if (
        evidence.variant_id == "exact-set-family-direct-membership"
        and len(retained_frontier) != 1
    ) or (
        evidence.variant_id == "exact-dict-family-direct-membership"
        and retained_frontier != evidence.remaining_contracts
    ):
        raise GenericPathExtractionError(
            "membership helper frontier projection changed"
        )
    source = replace(
        evidence.guard_directed_source,
        frontier_contracts=retained_frontier,
        relational_evidence_required=True,
    )
    promoted = replace(
        evidence,
        remaining_contracts=retained_frontier,
        guard_directed_source=source,
    )
    return extract_construction_guard_directed_generic_path(
        rule,
        cpython_root,
        promoted,
        source_overrides=source_overrides,
    )


def extract_store_subscr_guard_directed_generic_path(
    rule: SpecializationRule,
    cpython_root: Path,
    evidence: Any,
    *,
    defer_action_agreement_to_c: bool = False,
    source_overrides: Mapping[str, Path] | None = None,
) -> GenericPathIR:
    """Promote only the item-store path selected by the runtime guard.

    Ordinary construction evidence retains a reviewed whole-transition
    statement relating generic item assignment to dictionary mutation.  A
    relational C receipt makes precisely that statement redundant.  A source
    profile either routes both sides to one opaque leaf or normalizes distinct
    exact-list bodies to the same indexed-cell store.  Ownership/finalizer and
    profile-exclusion frontiers remain explicit and are never discharged.
    """

    if (
        rule.family != "STORE_SUBSCR"
        or rule.deopt.target != "STORE_SUBSCR"
        or evidence.evidence_kind != "store-subscr-construction"
        or evidence.variant_id not in {
            "native-dict-store-slot-mutation",
            "exact-list-compact-index-mutation",
        }
        or evidence.guard_directed_source is None
    ):
        raise GenericPathExtractionError(
            "STORE_SUBSCR generic path lacks a supported construction profile"
        )
    if not defer_action_agreement_to_c:
        return extract_construction_guard_directed_generic_path(
            rule,
            cpython_root,
            evidence,
            source_overrides=source_overrides,
        )

    whole_transition_marker = {
        "native-dict-store-slot-mutation": (
            "for the selected native dictionary assignment slot, the "
            "owned-input dictionary mutation has the same mutation and "
            "Python-exception outcomes as generic item assignment"
        ),
        "exact-list-compact-index-mutation": (
            "for an exact list and an in-bounds exact compact integer, the "
            "direct atomic slot replacement has the same alias-visible "
            "result as generic item assignment"
        ),
    }[evidence.variant_id]
    whole_matches = tuple(
        statement
        for statement in evidence.remaining_contracts
        if statement == whole_transition_marker
    )
    retained_frontier = tuple(
        statement
        for statement in evidence.remaining_contracts
        if statement != whole_transition_marker
    )
    if (
        whole_matches != (whole_transition_marker,)
        or len(evidence.remaining_contracts) != 3
        or len(retained_frontier) != 2
    ):
        raise GenericPathExtractionError(
            "STORE_SUBSCR whole-transition frontier projection changed"
        )
    source = replace(
        evidence.guard_directed_source,
        frontier_contracts=retained_frontier,
        relational_evidence_required=True,
    )
    promoted = replace(
        evidence,
        remaining_contracts=retained_frontier,
        guard_directed_source=source,
    )
    return extract_construction_guard_directed_generic_path(
        rule,
        cpython_root,
        promoted,
        source_overrides=source_overrides,
    )


def _truth_effect_index(root: Path) -> SourceEffectIndex:
    files = tuple(
        relative
        for relative in _TRUTH_SOURCE_FILES
        if (root / relative).is_file()
    )
    fingerprint = _source_fingerprint(root, files, {})
    key = (str(root.resolve()), fingerprint)
    cached = _TRUTH_INDEX_CACHE.get(key)
    if cached is not None:
        return cached
    session = analyze_cpython_source_file(root, root / "Python/bytecodes.c")
    index = SourceEffectIndex.build(
        root,
        session.analyzer.lexer,
        files,
    )
    if len(_TRUTH_INDEX_CACHE) >= 4:
        _TRUTH_INDEX_CACHE.pop(next(iter(_TRUTH_INDEX_CACHE)))
    _TRUTH_INDEX_CACHE[key] = index
    return index


def _binding_edge(
    owner: SourceEffectRegion,
    effect: SourceEffect,
    target: SourceEffectRegion,
) -> SourceCallGraphEdge:
    return SourceCallGraphEdge(
        caller_semantic_hash=owner.semantic_hash,
        callee_semantic_hash=target.semantic_hash,
        call_order=next(
            index
            for index, candidate in enumerate(owner.effects)
            if candidate is effect
        ),
        argument_bindings=effect.semantic_arguments,
        source_file=owner.span.source_file,
        source_line=effect.source_line,
    )


def _internal_call_edges(
    index: SourceEffectIndex,
    regions: Iterable[SourceEffectRegion],
) -> tuple[SourceCallGraphEdge, ...]:
    """Retain every source-local call edge inside a selected source slice.

    Provider-specific edges are sometimes synthesized for table/slot bindings,
    but ordinary calls such as ``_TO_BOOL -> PyObject_IsTrue`` must also enter
    the interprocedural binding hash.  Keeping this rule here prevents each
    family extractor from maintaining a hand-written call-edge list.
    """

    region_hashes = {region.semantic_hash for region in regions}
    return tuple(
        edge
        for edge in index.call_graph_edges
        if edge.caller_semantic_hash in region_hashes
        and edge.callee_semantic_hash in region_hashes
    )


def _truth_slot_provider(
    index: SourceEffectIndex,
    boundary: TruthPathBoundary,
) -> tuple[
    tuple[SourceEffectRegion, ...],
    tuple[tuple[SourceEffectRegion, SourceEffect], ...],
    tuple[SourceCallGraphEdge, ...],
]:
    if boundary.exact_type_object is None or boundary.final_slot is None:
        return (), (), ()
    type_region = _unique_region(
        index,
        boundary.exact_type_object,
        kinds=("initializer",),
    )
    candidates: list[
        tuple[
            SourceEffect,
            SourceEffectRegion,
            SourceEffect,
            SourceEffectRegion,
        ]
    ] = []
    for type_binding in type_region.effects_of("bind"):
        table_regions = tuple(
            region
            for region in index.regions
            if region.region_kind == "initializer"
            and region.provenance_name == type_binding.value
        )
        for table_region in table_regions:
            slot_bindings = tuple(
                effect
                for effect in table_region.effects_of("bind")
                if effect.subject == boundary.final_slot
                and effect.value not in {"", "0", "NULL"}
            )
            for slot_binding in slot_bindings:
                leaf_regions = tuple(
                    region
                    for region in index.regions
                    if region.region_kind == "function"
                    and region.provenance_name == slot_binding.value
                )
                for leaf_region in leaf_regions:
                    candidates.append((
                        type_binding,
                        table_region,
                        slot_binding,
                        leaf_region,
                    ))
    semantic_classes = {
        (
            table.semantic_hash,
            leaf.semantic_hash,
            slot.semantic_subject,
            slot.semantic_value,
        )
        for _, table, slot, leaf in candidates
    }
    if len(semantic_classes) != 1 or not candidates:
        raise GenericPathExtractionError(
            "exact truth type does not select one source slot provider: "
            f"{boundary.value_domain}"
        )
    type_binding, table, slot_binding, leaf = sorted(
        candidates,
        key=lambda item: (
            item[1].span.source_file,
            item[1].span.start_line,
            item[3].span.source_file,
            item[3].span.start_line,
        ),
    )[0]
    return (
        (type_region, table, leaf),
        (
            (type_region, type_binding),
            (table, slot_binding),
            *((leaf, effect) for effect in leaf.effects),
        ),
        (
            _binding_edge(type_region, type_binding, table),
            _binding_edge(table, slot_binding, leaf),
        ),
    )


def _branch_condition(effect: SourceEffect) -> str:
    if effect.kind != "branch":
        return ""
    if effect.value:
        return effect.value.strip()
    return effect.subject.removeprefix("if ").strip()


def _truth_generic_effects(
    region: SourceEffectRegion,
    boundary: TruthPathBoundary,
) -> tuple[SourceEffect, ...]:
    direct_conditions = (
        "v == Py_True",
        "v == Py_False",
        "v == Py_None",
    )
    direct_count = {
        "exact-bool": 2,
        "none-singleton": 3,
    }.get(boundary.value_domain)
    if direct_count is not None:
        allowed = set(direct_conditions[:direct_count])
        selected = tuple(
            effect
            for effect in region.effects
            if (
                effect.kind == "branch"
                and _branch_condition(effect) in allowed
            )
            or (
                effect.kind == "return"
                and effect.branch_conditions
                and set(effect.branch_conditions).issubset(allowed)
                and any(
                    direction == "true"
                    for direction in effect.branch_directions
                )
            )
        )
        if len({
            _branch_condition(effect)
            for effect in selected
            if effect.kind == "branch"
        }) != direct_count:
            raise GenericPathExtractionError(
                "direct truth singleton branch structure changed"
            )
        return selected

    slot_branches: list[SourceEffect] = []
    for slot in boundary.slot_chain:
        matches = tuple(
            effect
            for effect in region.effects_of("branch")
            if f"-> {slot}" in _branch_condition(effect)
        )
        if len(matches) != 1:
            raise GenericPathExtractionError(
                f"generic truth slot branch {slot} is missing or ambiguous"
            )
        slot_branches.append(matches[0])
    final_condition = _branch_condition(slot_branches[-1])
    direct_set = set(direct_conditions)
    direct_effects = tuple(
        effect
        for effect in region.effects
        if (
            effect.kind == "branch"
            and _branch_condition(effect) in direct_set
        )
        or (
            effect.kind == "return"
            and effect.branch_conditions
            and set(effect.branch_conditions).issubset(direct_set)
            and any(
                direction == "true"
                for direction in effect.branch_directions
            )
        )
    )
    selected_branch_conditions = {
        _branch_condition(effect) for effect in slot_branches
    }
    final_slot_effects = tuple(
        effect
        for effect in region.effects
        if any(
            condition == final_condition and direction == "true"
            for condition, direction in zip(
                effect.branch_conditions,
                effect.branch_directions,
                strict=True,
            )
        )
    )
    returns = region.effects_of("return")
    if not returns:
        raise GenericPathExtractionError("generic truth helper lost its return")
    final_line = max(effect.source_line for effect in returns)
    final_effects = tuple(
        effect for effect in region.effects if effect.source_line == final_line
    )
    selected = tuple(dict.fromkeys((
        *direct_effects,
        *slot_branches,
        *final_slot_effects,
        *final_effects,
    )))
    if not selected_branch_conditions.issubset({
        _branch_condition(effect)
        for effect in selected
        if effect.kind == "branch"
    }):
        raise GenericPathExtractionError(
            "generic truth source slice lost a required slot branch"
        )
    expected_unknown = {
        effect.subject
        for effect in final_slot_effects
        if effect.kind in {"call", "compose"}
        and effect.atomic_contract_id is None
        and effect.semantic_subject != "source-local-call"
    }
    if len(expected_unknown) != 1 or boundary.final_slot not in next(
        iter(expected_unknown)
    ):
        raise GenericPathExtractionError(
            "generic truth final slot frontier changed: "
            + repr(sorted(expected_unknown))
        )
    return selected


def extract_truthiness_guard_directed_generic_path(
    rule: SpecializationRule,
    cpython_root: Path,
    evidence: Any,
    *,
    defer_action_agreement_to_c: bool = False,
) -> GenericPathIR:
    """Extract only the generic truth branch reachable under an exact guard.

    The exact type/singleton comes from installer evidence.  Source table
    bindings then select ``nb_bool`` or ``mp_length`` and its implementation
    leaf; unrelated user-defined truth slots never enter the slice.
    """

    boundary = _TRUTH_PATH_BOUNDARIES.get(evidence.value_domain)
    if boundary is None or rule.family != "TO_BOOL":
        raise GenericPathExtractionError(
            "truthiness source path has no exact-value boundary"
        )
    root = cpython_root.resolve()
    try:
        index = _truth_effect_index(root)
        generic_uop = _unique_region(index, "_TO_BOOL", kinds=("op",))
        truth_helper = _unique_region(
            index, "PyObject_IsTrue", kinds=("function",)
        )
        truth_effects = _truth_generic_effects(truth_helper, boundary)
        provider_regions, provider_effects, provider_edges = (
            _truth_slot_provider(index, boundary)
        )
        generic_regions = tuple(dict.fromkeys((
            generic_uop,
            truth_helper,
            *provider_regions,
        )))
        selected_generic = (
            *((generic_uop, effect) for effect in generic_uop.effects),
            *((truth_helper, effect) for effect in truth_effects),
            *provider_effects,
        )
        selected_unknown = {
            effect.subject
            for _, effect in selected_generic
            if effect.kind in {"call", "compose"}
            and effect.atomic_contract_id is None
            and effect.semantic_subject != "source-local-call"
        }
        if boundary.final_slot is None:
            if selected_unknown:
                raise GenericPathExtractionError(
                    "direct truth path contains an unreviewed call: "
                    + repr(sorted(selected_unknown))
                )
        elif (
            len(selected_unknown) != 1
            or boundary.final_slot not in next(iter(selected_unknown))
        ):
            raise GenericPathExtractionError(
                "truth slot path contains an unexpected frontier: "
                + repr(sorted(selected_unknown))
            )
        generic_binding = index.bind_regions(
            "truthiness-generic-selected-branch",
            generic_regions,
            selected_effects=selected_generic,
            call_edges=tuple(dict.fromkeys((
                *_internal_call_edges(index, generic_regions),
                *provider_edges,
            ))),
            reject_unknown_calls=boundary.final_slot is None,
        )

        _action, action_regions, action_edges = index.action_graph(
            rule.name, max_call_depth=2
        )
        action_binding = index.bind_regions(
            "truthiness-specialized-action",
            action_regions,
            selected_effects=tuple(
                (region, effect)
                for region in action_regions
                for effect in region.effects
            ),
            call_edges=action_edges,
            reject_unknown_calls=True,
        )
        installer = index.installing(rule.name)
        install_effects = tuple(
            effect
            for effect in installer.effects_of("install")
            if effect.value == rule.name
        )
        if len(install_effects) != 1:
            raise GenericPathExtractionError(
                "truthiness installation route is missing or ambiguous"
            )
        route_binding = index.bind_regions(
            "truthiness-installation-route",
            (installer,),
            selected_effects=((installer, install_effects[0]),),
            reject_unknown_calls=True,
        )
    except SourceEffectError as error:
        raise GenericPathExtractionError(str(error)) from error

    selected_atomic = tuple(sorted({
        effect.atomic_contract_id
        for _, effect in selected_generic
        if effect.atomic_contract_id is not None
    } | {
        "exact-value-truth-slot-resolution",
        *(
            ()
            if defer_action_agreement_to_c
            else ("exact-value-truth-action-agreement",)
        ),
    }))
    source = SimpleNamespace(
        transition_kind="guarded-exact-value-truth-transition",
        semantic_atoms=selected_atomic,
        generic_bindings=(generic_binding,),
        context_bindings=(action_binding, route_binding),
        relational_bindings=(),
        frontier_contracts=(
            ()
            if defer_action_agreement_to_c
            else (
                "the selected exact-value truth leaf and direct specialized "
                "primitive share the reviewed payload/result representation",
            )
        ),
        relational_evidence_required=defer_action_agreement_to_c,
    )
    promoted_evidence = SimpleNamespace(
        guard_directed_source=source,
        installation_invariant=(
            "installer-selected-exact-truth-domain:" + evidence.value_domain
        ),
        stability_protocol="static-exact-type-and-singleton-layout",
        generic_operation=evidence.generic_operation,
        evidence_kind="truthiness-source-slice",
    )
    return extract_construction_guard_directed_generic_path(
        rule,
        root,
        promoted_evidence,
    )


def extract_always_true_guard_directed_generic_path(
    rule: SpecializationRule,
    cpython_root: Path,
    evidence: Any,
) -> GenericPathIR:
    """Extract the validated no-truth-slot path for ALWAYS_TRUE.

    The installer callback establishes that ``nb_bool``, ``mp_length``, and
    ``sq_length`` are absent.  The runtime version guard preserves that fact,
    so the selected ``PyObject_IsTrue`` path is its final ``return 1`` branch.
    Only this reachable branch is bound; user-code truth-slot calls are not.
    """

    if (
        rule.family != "TO_BOOL"
        or evidence.evidence_kind != "to-bool-always-true-construction"
    ):
        raise GenericPathExtractionError(
            "always-true source path lacks construction evidence"
        )
    root = cpython_root.resolve()
    try:
        index = _truth_effect_index(root)
        generic_uop = _unique_region(index, "_TO_BOOL", kinds=("op",))
        truth_helper = _unique_region(
            index, "PyObject_IsTrue", kinds=("function",)
        )
        conditions = (
            "v == Py_True",
            "v == Py_False",
            "v == Py_None",
            (
                "Py_TYPE ( v ) -> tp_as_number != NULL && "
                "Py_TYPE ( v ) -> tp_as_number -> nb_bool != NULL"
            ),
            (
                "Py_TYPE ( v ) -> tp_as_mapping != NULL && "
                "Py_TYPE ( v ) -> tp_as_mapping -> mp_length != NULL"
            ),
            (
                "Py_TYPE ( v ) -> tp_as_sequence != NULL && "
                "Py_TYPE ( v ) -> tp_as_sequence -> sq_length != NULL"
            ),
        )
        selected_branches: list[SourceEffect] = []
        for condition in conditions:
            matches = tuple(
                effect
                for effect in truth_helper.effects_of("branch")
                if _branch_condition(effect) == condition
            )
            if len(matches) != 1:
                raise GenericPathExtractionError(
                    "always-true generic truth branch changed: " + condition
                )
            selected_branches.append(matches[0])
        final_returns = tuple(
            effect
            for effect in truth_helper.effects_of("return")
            if effect.subject == "1"
            and effect.branch_conditions == conditions
            and effect.branch_directions == ("false",) * len(conditions)
        )
        if len(final_returns) != 1:
            raise GenericPathExtractionError(
                "always-true generic default result changed"
            )
        generic_regions = (generic_uop, truth_helper)
        selected_generic = (
            *((generic_uop, effect) for effect in generic_uop.effects),
            *((truth_helper, effect) for effect in selected_branches),
            (truth_helper, final_returns[0]),
        )
        generic_binding = index.bind_regions(
            "truthiness-generic-validated-default-true",
            generic_regions,
            selected_effects=selected_generic,
            call_edges=_internal_call_edges(index, generic_regions),
            reject_unknown_calls=True,
        )

        _action, action_regions, action_edges = index.action_graph(
            rule.name, max_call_depth=2
        )
        selected_action = tuple(
            (region, effect)
            for region in action_regions
            for effect in region.effects
        )
        action_binding = index.bind_regions(
            "truthiness-always-true-specialized-action",
            action_regions,
            selected_effects=selected_action,
            call_edges=action_edges,
            reject_unknown_calls=True,
        )

        validator = _unique_region(
            index, "check_type_always_true", kinds=("function",)
        )
        validator_binding = index.bind_regions(
            "truthiness-no-slot-validator",
            (validator,),
            selected_effects=tuple(
                (validator, effect) for effect in validator.effects
            ),
            reject_unknown_calls=True,
        )

        type_validate = _unique_region(
            index, "_PyType_Validate", kinds=("function",)
        )
        type_validate_binding = index.bind_regions(
            "truthiness-versioned-validator-result",
            (type_validate,),
            selected_effects=tuple(
                (type_validate, effect) for effect in type_validate.effects
            ),
            reject_unknown_calls=False,
        )

        installer = index.installing(rule.name)
        install_effects = tuple(
            effect
            for effect in installer.effects
            if effect.kind == "install" and effect.value == rule.name
        )
        heap_branches = tuple(
            effect
            for effect in installer.effects_of("branch")
            if "Py_TPFLAGS_HEAPTYPE" in _branch_condition(effect)
        )
        validation_calls = tuple(
            effect
            for effect in installer.effects_of("call")
            if effect.subject in {"_PyType_Validate", "write_u32"}
        )
        if (
            len(install_effects) != 1
            or len(heap_branches) != 1
            or {effect.subject for effect in validation_calls}
            != {"_PyType_Validate", "write_u32"}
        ):
            raise GenericPathExtractionError(
                "always-true validation/cache/install route changed"
            )
        install_selected = (
            (installer, heap_branches[0]),
            *((installer, effect) for effect in validation_calls),
            (installer, install_effects[0]),
        )
        install_binding = index.bind_regions(
            "truthiness-validated-version-install-route",
            (installer,),
            selected_effects=install_selected,
            reject_unknown_calls=False,
        )
    except SourceEffectError as error:
        raise GenericPathExtractionError(str(error)) from error

    selected_pairs = (
        *selected_generic,
        *selected_action,
        *((validator, effect) for effect in validator.effects),
        *((type_validate, effect) for effect in type_validate.effects),
        *install_selected,
    )
    selected_atomic = tuple(sorted({
        effect.atomic_contract_id
        for _, effect in selected_pairs
        if effect.atomic_contract_id is not None
    } | {
        "validated-no-truth-slot-default-result",
        "type-version-stability-relation",
    }))
    source = SimpleNamespace(
        transition_kind="guarded-validated-no-truth-slot-transition",
        semantic_atoms=selected_atomic,
        generic_bindings=(generic_binding,),
        context_bindings=(
            action_binding,
            validator_binding,
            type_validate_binding,
            install_binding,
        ),
        relational_bindings=(),
        frontier_contracts=evidence.remaining_contracts,
    )
    promoted_evidence = SimpleNamespace(
        guard_directed_source=source,
        installation_invariant=evidence.installation_invariant,
        stability_protocol=evidence.stability_protocol,
        generic_operation=evidence.generic_operation,
        evidence_kind=evidence.evidence_kind,
    )
    return extract_construction_guard_directed_generic_path(
        rule, root, promoted_evidence
    )


def _comparison_effect_index(root: Path) -> SourceEffectIndex:
    files = tuple(
        relative
        for relative in _COMPARE_SOURCE_FILES
        if (root / relative).is_file()
    )
    fingerprint = _source_fingerprint(root, files, {})
    key = (str(root.resolve()), fingerprint)
    cached = _COMPARE_INDEX_CACHE.get(key)
    if cached is not None:
        return cached
    session = analyze_cpython_source_file(root, root / "Python/bytecodes.c")
    index = SourceEffectIndex.build(
        root,
        session.analyzer.lexer,
        files,
    )
    if len(_COMPARE_INDEX_CACHE) >= 4:
        _COMPARE_INDEX_CACHE.pop(next(iter(_COMPARE_INDEX_CACHE)))
    _COMPARE_INDEX_CACHE[key] = index
    return index


def _comparison_type_provider(
    index: SourceEffectIndex,
    boundary: ComparisonPathBoundary,
) -> tuple[
    SourceEffectRegion,
    SourceEffect,
    SourceEffectRegion,
    tuple[SourceEffectRegion, ...],
    tuple[tuple[SourceEffectRegion, SourceEffect], ...],
    tuple[SourceCallGraphEdge, ...],
]:
    type_region = _unique_region(
        index,
        boundary.exact_type_object,
        kinds=("initializer",),
    )
    slot_bindings = tuple(
        effect
        for effect in type_region.effects_of("bind")
        if effect.subject == "tp_richcompare"
        and effect.value not in {"", "0", "NULL"}
    )
    if len(slot_bindings) != 1:
        raise GenericPathExtractionError(
            "exact comparison type lost its tp_richcompare binding"
        )
    slot_binding = slot_bindings[0]
    leaf = _unique_region(
        index,
        slot_binding.value,
        kinds=("function",),
    )
    regions: tuple[SourceEffectRegion, ...]
    selected: tuple[tuple[SourceEffectRegion, SourceEffect], ...]
    edges: tuple[SourceCallGraphEdge, ...]
    if boundary.provider_kind == "compact-int":
        compact_leaf = _unique_region(
            index, "long_compare", kinds=("function",)
        )
        compact_branches = tuple(
            effect
            for effect in compact_leaf.effects_of("branch")
            if "_PyLong_BothAreCompact" in _branch_condition(effect)
        )
        if len(compact_branches) != 1:
            raise GenericPathExtractionError(
                "long rich-compare compact branch changed"
            )
        condition = _branch_condition(compact_branches[0])
        compact_effects = tuple(
            effect
            for effect in compact_leaf.effects
            if effect is compact_branches[0]
            or (
                not effect.branch_conditions
                and effect.source_line == compact_branches[0].source_line
            )
            or any(
                branch == condition and direction == "true"
                for branch, direction in zip(
                    effect.branch_conditions,
                    effect.branch_directions,
                    strict=True,
                )
            )
        )
        regions = (type_region, leaf, compact_leaf)
        selected = (
            (type_region, slot_binding),
            *((leaf, effect) for effect in leaf.effects),
            *((compact_leaf, effect) for effect in compact_effects),
        )
        local_calls = tuple(
            effect
            for effect in leaf.effects_of("call")
            if effect.subject == compact_leaf.provenance_name
        )
        if len(local_calls) != 1:
            raise GenericPathExtractionError(
                "long rich-compare wrapper lost its compact comparison leaf"
            )
        edges = (
            _binding_edge(type_region, slot_binding, leaf),
            _binding_edge(leaf, local_calls[0], compact_leaf),
        )
    elif boundary.provider_kind == "float":
        exact_branches = tuple(
            effect
            for effect in leaf.effects_of("branch")
            if _branch_condition(effect) == "PyFloat_Check ( w )"
        )
        final_switches = tuple(
            effect
            for effect in leaf.effects_of("branch")
            if effect.subject == "switch"
            and effect.value == "op"
            and not effect.branch_conditions
        )
        if len(exact_branches) != 1 or len(final_switches) != 1:
            raise GenericPathExtractionError(
                "exact-float rich-compare branch structure changed"
            )
        exact_branch = exact_branches[0]
        exact_condition = _branch_condition(exact_branch)
        final_switch = final_switches[0]
        leaf_effects = tuple(
            effect
            for effect in leaf.effects
            if effect.source_line <= exact_branch.source_line
            or any(
                branch == exact_condition and direction == "true"
                for branch, direction in zip(
                    effect.branch_conditions,
                    effect.branch_directions,
                    strict=True,
                )
            )
            or effect.source_line >= final_switch.source_line
        )
        regions = (type_region, leaf)
        selected = (
            (type_region, slot_binding),
            *((leaf, effect) for effect in leaf_effects),
        )
        edges = (_binding_edge(type_region, slot_binding, leaf),)
    else:
        eq_ne_branches = tuple(
            effect
            for effect in leaf.effects_of("branch")
            if _branch_condition(effect) == "op == Py_EQ || op == Py_NE"
        )
        if len(eq_ne_branches) != 1:
            raise GenericPathExtractionError(
                "Unicode rich-compare eq/ne branch changed"
            )
        eq_ne_condition = _branch_condition(eq_ne_branches[0])
        leaf_effects = tuple(
            effect
            for effect in leaf.effects
            if not any(
                branch == eq_ne_condition and direction == "false"
                for branch, direction in zip(
                    effect.branch_conditions,
                    effect.branch_directions,
                    strict=True,
                )
            )
        )
        regions = (type_region, leaf)
        selected = (
            (type_region, slot_binding),
            *((leaf, effect) for effect in leaf_effects),
        )
        edges = (_binding_edge(type_region, slot_binding, leaf),)
    return type_region, slot_binding, leaf, regions, selected, edges


def _selected_do_richcompare_effects(
    region: SourceEffectRegion,
) -> tuple[SourceEffect, ...]:
    reverse_branches = tuple(
        effect
        for effect in region.effects_of("branch")
        if "PyType_IsSubtype" in _branch_condition(effect)
    )
    left_branches = tuple(
        effect
        for effect in region.effects_of("branch")
        if "Py_TYPE ( v ) -> tp_richcompare" in _branch_condition(effect)
        and "checked_reverse_op" not in _branch_condition(effect)
    )
    if len(reverse_branches) != 1 or len(left_branches) != 1:
        raise GenericPathExtractionError(
            "generic rich-compare same-exact-type dispatch changed"
        )
    left = left_branches[0]
    left_condition = _branch_condition(left)
    result_branches = tuple(
        effect
        for effect in region.effects_of("branch")
        if _branch_condition(effect) == "res != Py_NotImplemented"
        and any(
            condition == left_condition and direction == "true"
            for condition, direction in zip(
                effect.branch_conditions,
                effect.branch_directions,
                strict=True,
            )
        )
    )
    if len(result_branches) != 1:
        raise GenericPathExtractionError(
            "generic rich-compare selected slot result branch changed"
        )
    result = result_branches[0]
    result_condition = _branch_condition(result)
    selected = tuple(
        effect
        for effect in region.effects
        if effect is reverse_branches[0]
        or effect is left
        or (
            left.source_line <= effect.source_line <= result.source_line
            and not effect.branch_conditions
        )
        or any(
            condition == left_condition
            and direction == "true"
            and not (
                result_condition in effect.branch_conditions
                and effect.branch_directions[
                    effect.branch_conditions.index(result_condition)
                ] == "false"
            )
            for condition, direction in zip(
                effect.branch_conditions,
                effect.branch_directions,
                strict=True,
            )
        )
    )
    if not any(
        effect.kind == "return"
        and result_condition in effect.branch_conditions
        for effect in selected
    ):
        raise GenericPathExtractionError(
            "generic rich-compare slice lost its selected-slot return"
        )
    return selected


def extract_comparison_guard_directed_generic_path(
    rule: SpecializationRule,
    cpython_root: Path,
    evidence: Any,
    *,
    defer_action_agreement_to_c: bool = False,
) -> GenericPathIR:
    """Extract the same-exact-type ``tp_richcompare`` path fixed by guards."""

    boundary = _COMPARISON_PATH_BOUNDARIES.get(evidence.value_domain)
    if boundary is None or rule.family != "COMPARE_OP":
        raise GenericPathExtractionError(
            "comparison source path has no exact-value boundary"
        )
    root = cpython_root.resolve()
    try:
        index = _comparison_effect_index(root)
        generic_uop = _unique_region(index, "_COMPARE_OP", kinds=("op",))
        wrapper = _unique_region(
            index, "PyObject_RichCompare", kinds=("function",)
        )
        dispatcher = _unique_region(
            index, "do_richcompare", kinds=("function",)
        )
        dispatcher_effects = _selected_do_richcompare_effects(dispatcher)
        (
            _type_region,
            _slot_binding,
            _leaf,
            provider_regions,
            provider_effects,
            provider_edges,
        ) = _comparison_type_provider(index, boundary)
        truth_helper = _unique_region(
            index, "PyObject_IsTrue", kinds=("function",)
        )
        bool_effects = _truth_generic_effects(
            truth_helper,
            _TRUTH_PATH_BOUNDARIES["exact-bool"],
        )
        generic_regions = tuple(dict.fromkeys((
            generic_uop,
            wrapper,
            dispatcher,
            truth_helper,
            *provider_regions,
        )))
        selected_generic = (
            *((generic_uop, effect) for effect in generic_uop.effects),
            *((wrapper, effect) for effect in wrapper.effects),
            *((dispatcher, effect) for effect in dispatcher_effects),
            *((truth_helper, effect) for effect in bool_effects),
            *provider_effects,
        )
        generic_binding = index.bind_regions(
            "comparison-generic-same-exact-type-slot",
            generic_regions,
            selected_effects=selected_generic,
            call_edges=tuple(dict.fromkeys((
                *_internal_call_edges(index, generic_regions),
                *provider_edges,
            ))),
            reject_unknown_calls=True,
        )
        _action, action_regions, action_edges = index.action_graph(
            rule.name, max_call_depth=2
        )
        action_binding = index.bind_regions(
            "comparison-specialized-action",
            action_regions,
            selected_effects=tuple(
                (region, effect)
                for region in action_regions
                for effect in region.effects
            ),
            call_edges=action_edges,
            reject_unknown_calls=True,
        )
        installer = index.installing(rule.name)
        install_effects = tuple(
            effect
            for effect in installer.effects_of("install")
            if effect.value == rule.name
        )
        if len(install_effects) != 1:
            raise GenericPathExtractionError(
                "comparison installation route is missing or ambiguous"
            )
        route_binding = index.bind_regions(
            "comparison-installation-route",
            (installer,),
            selected_effects=((installer, install_effects[0]),),
            reject_unknown_calls=True,
        )
    except SourceEffectError as error:
        raise GenericPathExtractionError(str(error)) from error

    selected_atomic = tuple(sorted({
        effect.atomic_contract_id
        for _, effect in selected_generic
        if effect.atomic_contract_id is not None
    } | {
        "same-exact-type-richcompare-slot-resolution",
        *(
            ()
            if defer_action_agreement_to_c
            else ("exact-comparison-action-agreement",)
        ),
    }))
    resource_precondition = (
        "the PyObject_RichCompare C-stack recursion check succeeds on the "
        "guard-selected generic route"
    )
    source = SimpleNamespace(
        transition_kind="guarded-same-exact-type-richcompare",
        semantic_atoms=selected_atomic,
        generic_bindings=(generic_binding,),
        context_bindings=(action_binding, route_binding),
        relational_bindings=(),
        relational_evidence_required=defer_action_agreement_to_c,
        frontier_contracts=(
            resource_precondition,
            *(
                ()
                if defer_action_agreement_to_c
                else (
                    "the selected exact-type rich-compare leaf and direct "
                    "comparison primitive share the reviewed payload/result "
                    "representation",
                )
            ),
        ),
    )
    promoted_evidence = SimpleNamespace(
        guard_directed_source=source,
        installation_invariant=(
            "installer-selected-comparison-domain:" + evidence.value_domain
        ),
        stability_protocol="static-exact-type-richcompare-slot",
        generic_operation=evidence.generic_operation,
        evidence_kind="comparison-source-slice",
    )
    return extract_construction_guard_directed_generic_path(
        rule,
        root,
        promoted_evidence,
    )


def _unpack_effect_index(root: Path) -> SourceEffectIndex:
    files = tuple(
        relative
        for relative in _UNPACK_SOURCE_FILES
        if (root / relative).is_file()
    )
    fingerprint = _source_fingerprint(root, files, {})
    key = (str(root.resolve()), fingerprint)
    cached = _UNPACK_INDEX_CACHE.get(key)
    if cached is not None:
        return cached
    session = analyze_cpython_source_file(root, root / "Python/bytecodes.c")
    index = SourceEffectIndex.build(root, session.analyzer.lexer, files)
    if len(_UNPACK_INDEX_CACHE) >= 4:
        _UNPACK_INDEX_CACHE.pop(next(iter(_UNPACK_INDEX_CACHE)))
    _UNPACK_INDEX_CACHE[key] = index
    return index


def _selected_simple_unpack_effects(
    region: SourceEffectRegion,
) -> tuple[SourceEffect, ...]:
    """Select argcnt iterations followed by successful exhaustion."""

    loop_branches = tuple(
        effect
        for effect in region.effects_of("branch")
        if effect.subject == "for" and "i < argcnt" in effect.value
    )
    simple_branches = tuple(
        effect
        for effect in region.effects_of("branch")
        if _branch_condition(effect) == "argcntafter == - 1"
        and not any("i < argcnt" in item for item in effect.branch_conditions)
    )
    success_returns = tuple(
        effect
        for effect in region.effects_of("return")
        if effect.subject == "1"
        and any(
            condition == "argcntafter == - 1" and direction == "true"
            for condition, direction in zip(
                effect.branch_conditions,
                effect.branch_directions,
                strict=True,
            )
        )
    )
    if (
        len(loop_branches) != 1
        or len(simple_branches) != 1
        or len(success_returns) != 1
    ):
        raise GenericPathExtractionError(
            "generic simple-unpack success path changed"
        )
    loop = loop_branches[0]
    simple = simple_branches[0]
    success = success_returns[0]
    selected: list[SourceEffect] = []
    for effect in region.effects:
        paths = dict(zip(
            effect.branch_conditions,
            effect.branch_directions,
            strict=True,
        ))
        if effect.ordinal <= loop.ordinal:
            # This retains setup, iterator construction, and the null check,
            # but no body from the null/error branch.
            if paths.get("it == NULL") != "true":
                selected.append(effect)
            continue
        if loop.ordinal < effect.ordinal < simple.ordinal:
            if paths.get("; i < argcnt ; i ++") == "true" and (
                "w == NULL" not in paths or paths["w == NULL"] == "false"
            ):
                selected.append(effect)
            continue
        if simple.ordinal <= effect.ordinal <= success.ordinal:
            if paths.get("argcntafter == - 1") in {None, "true"} and (
                "w == NULL" not in paths or paths["w == NULL"] == "true"
            ) and (
                "_PyErr_Occurred ( tstate )" not in paths
                or paths["_PyErr_Occurred ( tstate )"] == "false"
            ):
                selected.append(effect)
    required_calls = {"PyObject_GetIter", "PyIter_Next"}
    if not required_calls.issubset({
        effect.subject for effect in selected if effect.kind == "call"
    }) or success not in selected:
        raise GenericPathExtractionError(
            "generic simple-unpack slice lost iterator success effects"
        )
    return tuple(dict.fromkeys(selected))


def extract_unpack_guard_directed_generic_path(
    rule: SpecializationRule,
    cpython_root: Path,
    evidence: Any,
    *,
    defer_action_agreement_to_c: bool = False,
) -> GenericPathIR:
    """Extract generic iterator unpacking under exact container/arity facts."""

    if rule.family != "UNPACK_SEQUENCE" or evidence.generic_operation != "unpack":
        raise GenericPathExtractionError(
            "unpack source path lacks exact-container evidence"
        )
    root = cpython_root.resolve()
    try:
        index = _unpack_effect_index(root)
        generic_uop = _unique_region(index, "_UNPACK_SEQUENCE", kinds=("op",))
        helper = _unique_region(
            index,
            "_PyEval_UnpackIterableStackRef",
            kinds=("function",),
        )
        helper_effects = _selected_simple_unpack_effects(helper)
        generic_regions = (generic_uop, helper)
        selected_generic = (
            *((generic_uop, effect) for effect in generic_uop.effects),
            *((helper, effect) for effect in helper_effects),
        )
        generic_binding = index.bind_regions(
            "unpack-generic-exact-container-success",
            generic_regions,
            selected_effects=selected_generic,
            call_edges=_internal_call_edges(index, generic_regions),
            reject_unknown_calls=True,
        )
        _action, action_regions, action_edges = index.action_graph(
            rule.name, max_call_depth=2
        )
        selected_action = tuple(
            (region, effect)
            for region in action_regions
            for effect in region.effects
        )
        action_binding = index.bind_regions(
            "unpack-specialized-exact-container-action",
            action_regions,
            selected_effects=selected_action,
            call_edges=action_edges,
            reject_unknown_calls=True,
        )
        installer = index.installing(rule.name)
        installs = tuple(
            effect
            for effect in installer.effects_of("install")
            if effect.value == rule.name
        )
        if len(installs) != 1:
            raise GenericPathExtractionError(
                "unpack exact-container installation route changed"
            )
        route_binding = index.bind_regions(
            "unpack-exact-container-install-route",
            (installer,),
            selected_effects=((installer, installs[0]),),
            reject_unknown_calls=True,
        )
    except SourceEffectError as error:
        raise GenericPathExtractionError(str(error)) from error

    selected_pairs = (*selected_generic, *selected_action)
    atoms = tuple(sorted({
        effect.atomic_contract_id
        for _, effect in selected_pairs
        if effect.atomic_contract_id is not None
    } | {
        "exact-container-iterator-enumeration",
        *(
            ()
            if defer_action_agreement_to_c
            else ("unpack-fast-storage-read-agreement",)
        ),
    }))
    source = SimpleNamespace(
        transition_kind="guarded-exact-container-unpack",
        semantic_atoms=atoms,
        generic_bindings=(generic_binding,),
        context_bindings=(action_binding, route_binding),
        relational_bindings=(),
        relational_evidence_required=defer_action_agreement_to_c,
        frontier_contracts=(
            ()
            if defer_action_agreement_to_c
            else (
                "the exact built-in tuple/list iterator enumerates the same "
                "storage elements in order and reports exhaustion after the "
                "installer-certified arity",
            )
        ),
    )
    promoted_evidence = SimpleNamespace(
        guard_directed_source=source,
        installation_invariant=(
            "installer-selected-"
            + evidence.container_kind
            + "-"
            + evidence.arity_mode
            + "-arity"
        ),
        stability_protocol="exact-built-in-container-layout",
        generic_operation=evidence.generic_operation,
        evidence_kind="unpack-source-slice",
    )
    return extract_construction_guard_directed_generic_path(
        rule, root, promoted_evidence
    )


def _subscript_effect_index(root: Path) -> SourceEffectIndex:
    files = tuple(
        relative
        for relative in _SUBSCRIPT_SOURCE_FILES
        if (root / relative).is_file()
    )
    fingerprint = _source_fingerprint(root, files, {})
    key = (str(root.resolve()), fingerprint)
    cached = _SUBSCRIPT_INDEX_CACHE.get(key)
    if cached is not None:
        return cached
    session = analyze_cpython_source_file(root, root / "Python/bytecodes.c")
    index = SourceEffectIndex.build(root, session.analyzer.lexer, files)
    if len(_SUBSCRIPT_INDEX_CACHE) >= 4:
        _SUBSCRIPT_INDEX_CACHE.pop(next(iter(_SUBSCRIPT_INDEX_CACHE)))
    _SUBSCRIPT_INDEX_CACHE[key] = index
    return index


_SUBSCRIPT_BOUNDARIES = {
    "native-dict": ("PyDict_Type", "dict", "_PyDict_Subscript"),
    "exact-dict-consuming": ("PyDict_Type", "dict", "_PyDict_Subscript"),
    "list-int": ("PyList_Type", "index", "list_subscript"),
    "list-nonnegative-int-consuming": (
        "PyList_Type", "index", "list_subscript"
    ),
    "list-slice": ("PyList_Type", "slice", "list_subscript"),
    "list-slice-consuming": ("PyList_Type", "slice", "list_subscript"),
    "tuple-int": ("PyTuple_Type", "index", "tuple_subscript"),
    "tuple-int-consuming": ("PyTuple_Type", "index", "tuple_subscript"),
    "compact-ascii-int": (
        "PyUnicode_Type", "index", "unicode_subscript"
    ),
    "unicode-int": ("PyUnicode_Type", "index", "unicode_subscript"),
    "unicode-int-consuming": (
        "PyUnicode_Type", "index", "unicode_subscript"
    ),
}


# CPython 3.14 keeps the exact-dict mapping implementation file-local as
# [dict_subscript]; newer revisions export the same slot implementation as
# [_PyDict_Subscript].  This is a source dialect boundary, not an opcode
# choice: the selected provider still has to be the unique [mp_subscript]
# entry of [PyDict_Type], and its body remains in the SourceEffectIR slice.
_SUBSCRIPT_LEAF_DIALECTS = {
    "_PyDict_Subscript": frozenset({"_PyDict_Subscript", "dict_subscript"}),
}


def _subscript_leaf_effects(
    leaf: SourceEffectRegion,
    mode: str,
) -> tuple[SourceEffect, ...]:
    if mode == "dict":
        return leaf.effects
    index_conditions = {
        "_PyIndex_Check ( item )",
        "_PyIndex_Check ( key )",
    }
    if mode == "index":
        selected = tuple(
            effect
            for effect in leaf.effects
            if not effect.branch_conditions
            or any(
                condition in index_conditions and direction == "true"
                for condition, direction in zip(
                    effect.branch_conditions,
                    effect.branch_directions,
                    strict=True,
                )
            )
            and not any(
                (
                    condition == "i == - 1 && PyErr_Occurred ( )"
                    and direction == "true"
                )
                or (condition == "i < 0" and direction == "true")
                for condition, direction in zip(
                    effect.branch_conditions,
                    effect.branch_directions,
                    strict=True,
                )
            )
        )
        if not any(
            effect.kind == "return"
            and any(token in effect.subject for token in (
                "list_item", "tuple_item", "unicode_getitem"
            ))
            for effect in selected
        ):
            raise GenericPathExtractionError(
                "exact-index subscript leaf lost its item result"
            )
        return selected
    selected = tuple(
        effect
        for effect in leaf.effects
        if (
            effect.kind == "branch"
            and _branch_condition(effect) in {
                "_PyIndex_Check ( item )",
                "PySlice_Check ( item )",
            }
        )
        or any(
            condition == "PySlice_Check ( item )" and direction == "true"
            for condition, direction in zip(
                effect.branch_conditions,
                effect.branch_directions,
                strict=True,
            )
        )
    )
    if not any(
        effect.kind == "return" and "slice" in effect.subject.lower()
        for effect in selected
    ):
        raise GenericPathExtractionError(
            "exact-slice subscript leaf lost its slice result"
        )
    return selected


def extract_subscript_guard_directed_generic_path(
    rule: SpecializationRule,
    cpython_root: Path,
    evidence: Any,
    *,
    defer_action_agreement_to_c: bool = False,
) -> GenericPathIR:
    """Follow NB_SUBSCR through ``PyObject_GetItem`` to one exact slot.

    When ``defer_action_agreement_to_c`` is true, the selected slot provider
    is retained only as a routing symbol.  Its implementation body is
    deliberately excluded from this preliminary generic slice: a later
    CompCert frontend either proves same-leaf routing or independently lowers
    the distinct fast/generic bodies to a shared guard-selected observation.
    Unreachable generic branches stay outside both forms of evidence.
    """

    boundary = _SUBSCRIPT_BOUNDARIES.get(evidence.variant_id)
    if boundary is None or rule.family != "BINARY_OP":
        raise GenericPathExtractionError(
            "subscript source path lacks an exact-container boundary"
        )
    type_name, mode, expected_leaf = boundary
    root = cpython_root.resolve()
    try:
        index = _subscript_effect_index(root)
        generic_uop = _unique_region(index, "_BINARY_OP", kinds=("op",))
        wrapper = _unique_region(index, "PyObject_GetItem", kinds=("function",))
        dispatch_candidates = tuple(
            region
            for region in index.regions
            if region.region_kind == "initializer"
            and any(
                effect.kind == "bind" and effect.subject == "NB_SUBSCR"
                for effect in region.effects
            )
        )
        if len({region.semantic_hash for region in dispatch_candidates}) != 1:
            raise GenericPathExtractionError(
                "NB_SUBSCR generic dispatch table is missing or ambiguous"
            )
        dispatch = sorted(
            dispatch_candidates,
            key=lambda item: (
                item.span.source_file,
                item.span.start_line,
                item.source_hash,
            ),
        )[0]
        selectors = tuple(
            effect
            for effect in dispatch.effects_of("bind")
            if effect.subject == "NB_SUBSCR"
            and effect.value == "PyObject_GetItem"
        )
        if len(selectors) != 1:
            raise GenericPathExtractionError("NB_SUBSCR provider changed")

        type_region = None
        table = None
        leaf = None
        table_links = ()
        slot_links = ()
        leaf_effects = ()
        if not defer_action_agreement_to_c:
            type_region = _unique_region(
                index, type_name, kinds=("initializer",)
            )
            table_links = tuple(
                effect
                for effect in type_region.effects_of("bind")
                if effect.subject == "tp_as_mapping"
            )
            if len(table_links) != 1:
                raise GenericPathExtractionError(
                    "exact subscript type lost tp_as_mapping"
                )
            table = _unique_region(
                index, table_links[0].value, kinds=("initializer",)
            )
            slot_links = tuple(
                effect
                for effect in table.effects_of("bind")
                if effect.subject == "mp_subscript"
            )
            accepted_leaves = _SUBSCRIPT_LEAF_DIALECTS.get(
                expected_leaf, frozenset({expected_leaf})
            )
            if (
                len(slot_links) != 1
                or slot_links[0].value not in accepted_leaves
            ):
                raise GenericPathExtractionError(
                    "exact subscript mapping slot provider changed"
                )
            leaf = _unique_region(
                index, slot_links[0].value, kinds=("function",)
            )
            leaf_effects = _subscript_leaf_effects(leaf, mode)

        mapping_branches = tuple(
            effect
            for effect in wrapper.effects_of("branch")
            if _branch_condition(effect) == "m && m -> mp_subscript"
        )
        null_branches = tuple(
            effect
            for effect in wrapper.effects_of("branch")
            if _branch_condition(effect) == "o == NULL || key == NULL"
        )
        if len(mapping_branches) != 1 or len(null_branches) != 1:
            raise GenericPathExtractionError(
                "PyObject_GetItem mapping dispatch changed"
            )
        mapping_condition = _branch_condition(mapping_branches[0])
        wrapper_effects = tuple(
            effect
            for effect in wrapper.effects
            if effect is null_branches[0]
            or effect is mapping_branches[0]
            or (
                effect.branch_conditions
                and effect.branch_directions[0] == "false"
                and (
                    mapping_condition not in effect.branch_conditions
                    or effect.branch_directions[
                        effect.branch_conditions.index(mapping_condition)
                    ] == "true"
                )
            )
        )
        generic_regions = (
            generic_uop,
            dispatch,
            wrapper,
            *(
                (type_region, table, leaf)
                if not defer_action_agreement_to_c
                else ()
            ),
        )
        selected_generic = (
            *((generic_uop, effect) for effect in generic_uop.effects),
            (dispatch, selectors[0]),
            *((wrapper, effect) for effect in wrapper_effects),
            *(
                (
                    (type_region, table_links[0]),
                    (table, slot_links[0]),
                    *((leaf, effect) for effect in leaf_effects),
                )
                if not defer_action_agreement_to_c
                else ()
            ),
        )
        generic_binding = index.bind_regions(
            "subscript-generic-exact-mapping-slot",
            generic_regions,
            selected_effects=selected_generic,
            call_edges=tuple(dict.fromkeys((
                *_internal_call_edges(index, generic_regions),
                _binding_edge(dispatch, selectors[0], wrapper),
                *(
                    (
                        _binding_edge(type_region, table_links[0], table),
                        _binding_edge(table, slot_links[0], leaf),
                    )
                    if not defer_action_agreement_to_c
                    else ()
                ),
            ))),
            reject_unknown_calls=False,
        )
        _action, action_regions, action_edges = index.action_graph(
            rule.name, max_call_depth=2
        )
        selected_action = tuple(
            (region, effect)
            for region in action_regions
            for effect in region.effects
        )
        action_binding = index.bind_regions(
            "subscript-specialized-exact-container-action",
            action_regions,
            selected_effects=selected_action,
            call_edges=action_edges,
            reject_unknown_calls=True,
        )
        installer = index.installing(rule.name)
        installs = tuple(
            effect
            for effect in installer.effects_of("install")
            if effect.value == rule.name
        )
        if len(installs) != 1:
            raise GenericPathExtractionError(
                "exact subscript installation route changed"
            )
        route_binding = index.bind_regions(
            "subscript-exact-container-install-route",
            (installer,),
            selected_effects=((installer, installs[0]),),
            reject_unknown_calls=True,
        )
    except SourceEffectError as error:
        raise GenericPathExtractionError(str(error)) from error

    atoms = tuple(sorted({
        effect.atomic_contract_id
        for _, effect in (*selected_generic, *selected_action)
        if effect.atomic_contract_id is not None
    } | {
        "exact-mapping-slot-resolution",
        *(
            ()
            if defer_action_agreement_to_c
            else ("subscript-fast-slot-agreement",)
        ),
    }))
    source = SimpleNamespace(
        transition_kind="guarded-exact-container-subscript",
        semantic_atoms=atoms,
        generic_bindings=(generic_binding,),
        context_bindings=(action_binding, route_binding),
        relational_bindings=(),
        relational_evidence_required=defer_action_agreement_to_c,
        frontier_contracts=(
            ()
            if defer_action_agreement_to_c
            else (
                "the selected exact-container mp_subscript leaf and the "
                "direct fast primitive agree on value, exception, and "
                "ownership results",
            )
        ),
    )
    promoted_evidence = SimpleNamespace(
        guard_directed_source=source,
        installation_invariant=(
            "installer-selected-subscript-variant:" + evidence.variant_id
        ),
        stability_protocol="static-exact-built-in-mapping-slot",
        generic_operation=evidence.generic_operation,
        evidence_kind="subscript-source-slice",
    )
    return extract_construction_guard_directed_generic_path(
        rule, root, promoted_evidence
    )


def extract_hybrid_getitem_guard_directed_generic_path(
    rule: SpecializationRule,
    cpython_root: Path,
    evidence: Any,
) -> GenericPathIR:
    """Extract cached Python ``__getitem__`` dispatch and direct frame entry."""

    if (
        rule.family != "BINARY_OP"
        or evidence.evidence_kind != "cache-version-frame-entry"
    ):
        raise GenericPathExtractionError(
            "hybrid getitem source path lacks cache construction evidence"
        )
    root = cpython_root.resolve()
    try:
        index = _subscript_effect_index(root)
        generic_uop = _unique_region(index, "_BINARY_OP", kinds=("op",))
        wrapper = _unique_region(index, "PyObject_GetItem", kinds=("function",))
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
            raise GenericPathExtractionError(
                "hybrid NB_SUBSCR dispatch table changed"
            )
        dispatch = sorted(
            dispatch_candidates,
            key=lambda item: (
                item.span.source_file,
                item.span.start_line,
                item.source_hash,
            ),
        )[0]
        selectors = tuple(
            effect
            for effect in dispatch.effects_of("bind")
            if effect.subject == "NB_SUBSCR"
            and effect.value == "PyObject_GetItem"
        )
        mapping_branches = tuple(
            effect
            for effect in wrapper.effects_of("branch")
            if _branch_condition(effect) == "m && m -> mp_subscript"
        )
        null_branches = tuple(
            effect
            for effect in wrapper.effects_of("branch")
            if _branch_condition(effect) == "o == NULL || key == NULL"
        )
        if (
            len(selectors) != 1
            or len(mapping_branches) != 1
            or len(null_branches) != 1
        ):
            raise GenericPathExtractionError(
                "hybrid PyObject_GetItem mapping branch changed"
            )
        mapping_condition = _branch_condition(mapping_branches[0])
        wrapper_effects = tuple(
            effect
            for effect in wrapper.effects
            if effect is null_branches[0]
            or effect is mapping_branches[0]
            or (
                effect.branch_conditions
                and effect.branch_directions[0] == "false"
                and (
                    mapping_condition not in effect.branch_conditions
                    or effect.branch_directions[
                        effect.branch_conditions.index(mapping_condition)
                    ] == "true"
                )
            )
        )
        generic_regions = (generic_uop, dispatch, wrapper)
        selected_generic = (
            *((generic_uop, effect) for effect in generic_uop.effects),
            (dispatch, selectors[0]),
            *((wrapper, effect) for effect in wrapper_effects),
        )
        generic_binding = index.bind_regions(
            "subscript-generic-cached-python-getitem-slot",
            generic_regions,
            selected_effects=selected_generic,
            call_edges=tuple(dict.fromkeys((
                *_internal_call_edges(index, generic_regions),
                _binding_edge(dispatch, selectors[0], wrapper),
            ))),
            reject_unknown_calls=False,
        )

        _action, action_regions, action_edges = index.action_graph(
            rule.name, max_call_depth=2
        )
        selected_action = tuple(
            (region, effect)
            for region in action_regions
            for effect in region.effects
        )
        action_binding = index.bind_regions(
            "subscript-cached-python-getitem-frame-action",
            action_regions,
            selected_effects=selected_action,
            call_edges=action_edges,
            reject_unknown_calls=True,
        )

        constructor = _unique_region(
            index,
            "_PyType_CacheGetItemForSpecialization",
            kinds=("function",),
        )
        constructor_binding = index.bind_regions(
            "subscript-getitem-cache-constructor",
            (constructor,),
            selected_effects=tuple(
                (constructor, effect) for effect in constructor.effects
            ),
            reject_unknown_calls=True,
        )
        installer = index.installing(rule.name)
        installs = tuple(
            effect
            for effect in installer.effects_of("install")
            if effect.value == rule.name
        )
        if len(installs) != 1:
            raise GenericPathExtractionError(
                "hybrid getitem installation route changed"
            )
        route_binding = index.bind_regions(
            "subscript-getitem-install-route",
            (installer,),
            selected_effects=((installer, installs[0]),),
            reject_unknown_calls=True,
        )
    except SourceEffectError as error:
        raise GenericPathExtractionError(str(error)) from error

    selected_pairs = (
        *selected_generic,
        *selected_action,
        *((constructor, effect) for effect in constructor.effects),
    )
    atoms = tuple(sorted({
        effect.atomic_contract_id
        for _, effect in selected_pairs
        if effect.atomic_contract_id is not None
    } | {
        "python-getitem-slot-resolution",
        "cached-python-function-frame-call-agreement",
    }))
    source = SimpleNamespace(
        transition_kind="guarded-cached-python-getitem-frame-entry",
        semantic_atoms=atoms,
        generic_bindings=(generic_binding,),
        context_bindings=(
            action_binding,
            constructor_binding,
            route_binding,
        ),
        relational_bindings=(),
        frontier_contracts=evidence.remaining_contracts,
    )
    promoted_evidence = SimpleNamespace(
        guard_directed_source=source,
        installation_invariant=evidence.installation_invariant,
        stability_protocol=evidence.stability_protocol,
        generic_operation="subscript",
        evidence_kind=evidence.evidence_kind,
    )
    return extract_construction_guard_directed_generic_path(
        rule, root, promoted_evidence
    )


def _load_attr_effect_index(
    root: Path,
    source_overrides: Mapping[str, Path] | None = None,
) -> SourceEffectIndex:
    overrides = {
        relative: path.resolve()
        for relative, path in (source_overrides or {}).items()
    }
    files = tuple(
        relative
        for relative in _LOAD_ATTR_SOURCE_FILES
        if relative in overrides or (root / relative).is_file()
    )
    fingerprint = _source_fingerprint(root, files, overrides)
    key = (str(root.resolve()), fingerprint)
    cached = None if overrides else _LOAD_ATTR_INDEX_CACHE.get(key)
    if cached is not None:
        return cached
    bytecodes_source = overrides.get(
        "Python/bytecodes.c", root / "Python/bytecodes.c"
    )
    session = analyze_cpython_source_file(root, bytecodes_source)
    index = SourceEffectIndex.build(
        root,
        session.analyzer.lexer,
        files,
        source_overrides=overrides,
    )
    if not overrides:
        if len(_LOAD_ATTR_INDEX_CACHE) >= 4:
            _LOAD_ATTR_INDEX_CACHE.pop(next(iter(_LOAD_ATTR_INDEX_CACHE)))
        _LOAD_ATTR_INDEX_CACHE[key] = index
    return index


def _load_attr_source_profile(rule: SpecializationRule, evidence: Any) -> str:
    """Classify an attribute transition from effects, not opcode spelling.

    The construction evidence selects one broad semantic protocol.  The final
    path is then determined from the extracted action body/stack effect.  This
    deliberately avoids a 13-member opcode-to-proof whitelist.
    """

    body = rule.fast_action.body
    kind = evidence.evidence_kind
    if kind == "cache-version-attribute-lookup":
        matches = tuple(
            profile
            for condition, profile in (
                ("value_ptr" in body, "inline-instance-value"),
                ("PyModuleObject" in body, "module-dict-value"),
                (
                    "DK_UNICODE_ENTRIES" in body
                    and "PyModuleObject" not in body,
                    "materialized-dict-value",
                ),
                ("PyObject * * addr" in body, "data-descriptor-slot"),
            )
            if condition
        )
    elif kind == "cache-version-callable-attribute-frame":
        matches = tuple(
            profile
            for condition, profile in (
                (
                    "_PyFrame_PushUnchecked" in body
                    and "localsplus [ 1 ]" not in body,
                    "python-property-descriptor-call",
                ),
                (
                    "_PyFrame_PushUnchecked" in body
                    and "localsplus [ 1 ]" in body,
                    "python-getattribute-call",
                ),
            )
            if condition
        )
    elif kind == "cache-version-method-descriptor-routing":
        if "descr" not in body:
            matches = ()
        elif "self = owner" in body:
            matches = ("method-descriptor",)
        elif "PyStackRef_CLOSE ( owner )" in body:
            matches = ("nondata-descriptor",)
        else:
            matches = ()
    elif kind == "cache-version-class-descriptor-routing":
        matches = (
            ("class-dict-descriptor",)
            if any("PyType_Check" in guard.condition for guard in rule.guards)
            or "PyType_Check" in body
            or "DECREF_INPUTS" in body
            else ()
        )
    else:
        matches = ()
    if len(matches) != 1:
        raise GenericPathExtractionError(
            "LOAD_ATTR effects do not select one generic source profile: "
            f"{kind}:{matches}"
        )
    return matches[0]


def _required_effects(
    region: SourceEffectRegion,
    purpose: str,
    *predicates: Any,
) -> tuple[SourceEffect, ...]:
    selected: list[SourceEffect] = []
    for predicate in predicates:
        matches = tuple(effect for effect in region.effects if predicate(effect))
        if not matches:
            raise GenericPathExtractionError(
                f"LOAD_ATTR {purpose} source effect changed in "
                f"{region.provenance_name}"
            )
        selected.extend(matches)
    return tuple(dict.fromkeys(selected))


def _exact_selected_effect_spans(
    regions: tuple[SourceEffectRegion, ...],
    selected_effects: tuple[tuple[SourceEffectRegion, SourceEffect], ...],
) -> tuple[SourceSpan, ...]:
    """Return the exact source lines on which an effect slice depends.

    ``SourceEffectIndex.bind_regions`` closes a selection over local
    def-use edges.  Reproduce that small closure here so the binding can hash
    only the selected statements instead of every line in the enclosing C
    functions.  The parsed effect payload still binds multi-line arguments;
    these spans make the independent source-content receipt insensitive to
    mutations in generic branches that the specialization guard excludes.
    """

    ordered_regions = tuple(dict.fromkeys(regions))
    selected_indices: dict[SourceEffectRegion, set[int]] = {
        region: set() for region in ordered_regions
    }
    for region, effect in selected_effects:
        selected_indices.setdefault(region, set()).add(
            next(
                index
                for index, candidate in enumerate(region.effects)
                if candidate is effect
            )
        )
    changed = True
    while changed:
        changed = False
        for region, indices in selected_indices.items():
            for edge in region.dataflow_edges:
                if (
                    edge.use_order in indices
                    and edge.definition_order >= 0
                    and edge.definition_order not in indices
                ):
                    indices.add(edge.definition_order)
                    changed = True
    return tuple(dict.fromkeys(
        SourceSpan(
            region.span.source_file,
            region.effects[index].source_line,
            region.effects[index].source_line,
        )
        for region in ordered_regions
        for index in sorted(selected_indices.get(region, ()))
    ))


def _load_global_effect_index(
    root: Path,
    source_overrides: Mapping[str, Path] | None = None,
) -> SourceEffectIndex:
    """Build the bounded source index for selected global-name lookup."""

    overrides = {
        relative: path.resolve()
        for relative, path in (source_overrides or {}).items()
    }
    files = tuple(
        relative
        for relative in _LOAD_GLOBAL_SOURCE_FILES
        if relative in overrides or (root / relative).is_file()
    )
    fingerprint = _source_fingerprint(root, files, overrides)
    key = (str(root.resolve()), fingerprint)
    cached = None if overrides else _LOAD_GLOBAL_INDEX_CACHE.get(key)
    if cached is not None:
        return cached
    bytecodes_source = overrides.get(
        "Python/bytecodes.c", root / "Python/bytecodes.c"
    )
    session = analyze_cpython_source_file(root, bytecodes_source)
    index = SourceEffectIndex.build(
        root,
        session.analyzer.lexer,
        files,
        source_overrides=overrides,
    )
    if not overrides:
        if len(_LOAD_GLOBAL_INDEX_CACHE) >= 4:
            _LOAD_GLOBAL_INDEX_CACHE.pop(
                next(iter(_LOAD_GLOBAL_INDEX_CACHE))
            )
        _LOAD_GLOBAL_INDEX_CACHE[key] = index
    return index


def _load_global_source_profile(
    rule: SpecializationRule,
    evidence: Any,
) -> str:
    """Select globals-hit or builtins-fallback from typed source effects."""

    if (
        rule.family != "LOAD_GLOBAL"
        or rule.deopt.target != "LOAD_GLOBAL"
        or evidence.evidence_kind != "cache-version-ordered-lookup"
        or evidence.generic_operation != "ordered-global-lookup"
    ):
        raise GenericPathExtractionError(
            "LOAD_GLOBAL generic path lacks ordered-cache construction"
        )
    body = rule.fast_action.body
    candidates = tuple(
        profile
        for condition, profile in (
            (
                evidence.variant_id == "globals-hit"
                and "GLOBALS ( )" in body
                and "DK_UNICODE_ENTRIES" in body
                and "FT_ATOMIC_LOAD_PTR_CONSUME" in body
                and "BUILTINS ( )" not in body,
                "globals-hit",
            ),
            (
                evidence.variant_id == "builtins-fallback"
                and "GLOBALS ( )" in body
                and "BUILTINS ( )" in body
                and "DK_UNICODE_ENTRIES" in body
                and "FT_ATOMIC_LOAD_PTR_CONSUME" in body,
                "builtins-fallback",
            ),
        )
        if condition
    )
    if len(candidates) != 1:
        raise GenericPathExtractionError(
            "LOAD_GLOBAL effects do not select one lookup profile: "
            f"{evidence.variant_id}:{candidates}"
        )
    return candidates[0]


def _load_global_required_effects(
    region: SourceEffectRegion,
    purpose: str,
    *predicates: Any,
) -> tuple[SourceEffect, ...]:
    selected: list[SourceEffect] = []
    for predicate in predicates:
        matches = tuple(effect for effect in region.effects if predicate(effect))
        if not matches:
            raise GenericPathExtractionError(
                f"LOAD_GLOBAL {purpose} source effect changed in "
                f"{region.provenance_name}"
            )
        selected.extend(matches)
    return tuple(dict.fromkeys(selected))


def extract_load_global_guard_directed_generic_path(
    rule: SpecializationRule,
    cpython_root: Path,
    evidence: Any,
    *,
    source_overrides: Mapping[str, Path] | None = None,
) -> GenericPathIR:
    """Extract only the global lookup branch reachable under the guard.

    ``_LOAD_GLOBAL`` can execute arbitrary mapping lookups, NameError paths,
    lazy imports, and two namespace searches.  Installation plus the runtime
    version/non-null guards restrict a specialized execution to either one
    globals hit or one globals-miss/builtins-hit route.  This extractor binds
    exactly those source statements and removes the old handwritten
    ``generic ordered lookup`` frontier.  Watched-version stability and the
    cache-name/index relation remain explicit representation frontiers.
    """

    profile = _load_global_source_profile(rule, evidence)
    if len(evidence.remaining_contracts) != 3:
        raise GenericPathExtractionError(
            "LOAD_GLOBAL construction frontier changed"
        )
    generic_contracts = tuple(
        contract
        for contract in evidence.remaining_contracts
        if "generic global-lookup boundary" in contract
    )
    retained_frontier = tuple(
        contract
        for contract in evidence.remaining_contracts
        if contract not in generic_contracts
    )
    if len(generic_contracts) != 1 or len(retained_frontier) != 2:
        raise GenericPathExtractionError(
            "LOAD_GLOBAL generic semantic frontier is missing or ambiguous"
        )

    root = cpython_root.resolve()
    overrides = {
        relative: path.resolve()
        for relative, path in (source_overrides or {}).items()
    }
    try:
        index = _load_global_effect_index(root, overrides)
        generic_uop = _unique_region(index, "_LOAD_GLOBAL", kinds=("op",))
        eval_helper = _unique_region(
            index, "_PyEval_LoadGlobalStackRef", kinds=("function",)
        )
        dict_helper = _unique_region(
            index, "_PyDict_LoadGlobalStackRef", kinds=("function",)
        )
        generic_regions = (generic_uop, eval_helper, dict_helper)

        uop_effects = _load_global_required_effects(
            generic_uop,
            "bytecode entry/success check",
            lambda effect: effect.kind == "write"
            and effect.subject == "name",
            lambda effect: effect.kind == "call"
            and effect.subject == "_PyEval_LoadGlobalStackRef",
            lambda effect: effect.kind == "call"
            and effect.subject == "ERROR_IF",
            lambda effect: effect.kind == "call"
            and effect.subject == "PyStackRef_IsNull",
        )
        eval_effects = _load_global_required_effects(
            eval_helper,
            "exact-dict lookup route",
            lambda effect: effect.kind == "branch"
            and "PyAnyDict_CheckExact ( globals )" in _branch_condition(effect)
            and "PyAnyDict_CheckExact ( builtins )" in _branch_condition(effect),
            lambda effect: effect.kind == "call"
            and effect.subject == "_PyDict_LoadGlobalStackRef",
        )
        eval_outcome_effects = _load_global_required_effects(
            eval_helper,
            "successful nonlazy outcome checks",
            lambda effect: effect.kind == "branch"
            and "PyStackRef_IsNull ( * writeto )" in _branch_condition(effect),
            lambda effect: effect.kind == "write"
            and effect.subject == "res_o"
            and "PyStackRef_AsPyObjectBorrow" in effect.value,
            lambda effect: effect.kind == "branch"
            and "PyLazyImport_CheckExact" in _branch_condition(effect),
        )
        common_dict_effects = _load_global_required_effects(
            dict_helper,
            "hash/globals lookup route",
            lambda effect: effect.kind == "write"
            and effect.subject == "hash"
            and "_PyObject_HashDictKey" in effect.value,
            lambda effect: effect.kind == "branch"
            and _branch_condition(effect).replace(" ", "") == "hash==-1",
            lambda effect: effect.kind == "write"
            and effect.subject == "ix"
            and "_Py_dict_lookup_threadsafe_stackref ( globals" in effect.value,
            lambda effect: effect.kind == "branch"
            and _branch_condition(effect).replace(" ", "") == "ix==DKIX_ERROR",
            lambda effect: effect.kind == "branch"
            and "ix != DKIX_EMPTY" in _branch_condition(effect)
            and "PyStackRef_IsNull" in _branch_condition(effect),
        )
        if profile == "globals-hit":
            profile_dict_effects = _load_global_required_effects(
                dict_helper,
                "globals-hit return",
                lambda effect: effect.kind == "return"
                and any(
                    "ix != DKIX_EMPTY" in condition
                    and direction == "true"
                    for condition, direction in zip(
                        effect.branch_conditions,
                        effect.branch_directions,
                        strict=True,
                    )
                ),
            )
        else:
            profile_dict_effects = _load_global_required_effects(
                dict_helper,
                "builtins-fallback lookup",
                lambda effect: effect.kind == "write"
                and effect.subject == "ix"
                and "_Py_dict_lookup_threadsafe_stackref ( builtins"
                in effect.value,
                lambda effect: effect.kind == "call"
                and effect.subject == "assert"
                and any(
                    "ix != DKIX_EMPTY" in condition
                    and direction == "false"
                    for condition, direction in zip(
                        effect.branch_conditions,
                        effect.branch_directions,
                        strict=True,
                    )
                ),
            )
        selected_generic = tuple(dict.fromkeys((
            *((generic_uop, effect) for effect in uop_effects),
            *((eval_helper, effect) for effect in eval_effects),
            *((dict_helper, effect) for effect in common_dict_effects),
            *((dict_helper, effect) for effect in profile_dict_effects),
        )))
        selected_source_spans = tuple(dict.fromkeys((
            *_exact_selected_effect_spans(
                generic_regions, selected_generic
            ),
            *(
                SourceSpan(
                    eval_helper.span.source_file,
                    effect.source_line,
                    effect.source_line,
                )
                for effect in eval_outcome_effects
            ),
        )))
        exact_dict_condition = _branch_condition(eval_effects[0])
        null_outcome_condition = next(
            _branch_condition(effect)
            for effect in eval_outcome_effects
            if effect.kind == "branch"
            and "PyStackRef_IsNull" in _branch_condition(effect)
        )
        lazy_outcome_condition = next(
            _branch_condition(effect)
            for effect in eval_outcome_effects
            if effect.kind == "branch"
            and "PyLazyImport_CheckExact" in _branch_condition(effect)
        )
        generic_binding = index.bind_regions(
            "load-global-guard-selected-generic-branch",
            generic_regions,
            selected_effects=selected_generic,
            selected_source_spans=selected_source_spans,
            # Whole-region call-edge hashes include complementary branches
            # in ``_PyEval_LoadGlobalStackRef``.  Bind the two verified
            # selected call edges as residualized semantic predicates so a
            # slow mapping-lookup edit cannot perturb this guarded receipt.
            path_predicates=(
                (
                    "selected-call-edge:bytecode-to-global-lookup-wrapper",
                    "true",
                ),
                (
                    "selected-call-edge:wrapper-to-exact-dict-lookup",
                    "true",
                ),
                (
                    "selected-route:" + profile,
                    "true",
                ),
                (exact_dict_condition, "true"),
                (null_outcome_condition, "false"),
                (lazy_outcome_condition, "false"),
            ),
            call_edges=(),
            reject_unknown_calls=False,
        )

        _action, action_regions, action_edges = index.action_graph(
            rule.name, max_call_depth=3
        )
        selected_action = tuple(
            (region, effect)
            for region in action_regions
            for effect in region.effects
        )
        action_binding = index.bind_regions(
            "load-global-installed-fast-action",
            action_regions,
            selected_effects=selected_action,
            selected_source_spans=_exact_selected_effect_spans(
                tuple(action_regions), selected_action
            ),
            call_edges=action_edges,
            reject_unknown_calls=True,
        )
        installer = index.installing(rule.name)
        installs = tuple(
            effect
            for effect in installer.effects_of("install")
            if effect.value == rule.name
        )
        if len(installs) != 1:
            raise GenericPathExtractionError(
                "LOAD_GLOBAL installation route disappeared or became ambiguous"
            )
        route_binding = index.bind_regions(
            "load-global-installation-context",
            (installer,),
            selected_effects=((installer, installs[0]),),
            selected_source_spans=_exact_selected_effect_spans(
                (installer,), ((installer, installs[0]),)
            ),
            reject_unknown_calls=True,
        )
    except SourceEffectError as error:
        raise GenericPathExtractionError(str(error)) from error

    branch_atoms = (
        ("selected-globals-hit", "nonlazy-installed-value")
        if profile == "globals-hit"
        else (
            "selected-globals-miss",
            "selected-builtins-hit",
            "nonlazy-installed-value",
        )
    )
    atoms = tuple(sorted({
        effect.atomic_contract_id
        for _region, effect in (*selected_generic, *selected_action)
        if effect.atomic_contract_id is not None
    } | {
        "guard-selected-global-route",
        "global-fast-generic-selected-cell-agreement",
        *branch_atoms,
    }))
    source = SimpleNamespace(
        transition_kind=(
            "guarded-global-selected-cell-read+newref+conditional-null"
        ),
        semantic_atoms=atoms,
        generic_bindings=(generic_binding,),
        context_bindings=(action_binding, route_binding),
        relational_bindings=(),
        frontier_contracts=retained_frontier,
    )
    promoted_evidence = SimpleNamespace(
        guard_directed_source=source,
        installation_invariant=evidence.installation_invariant,
        stability_protocol=evidence.stability_protocol,
        generic_operation=evidence.generic_operation,
        evidence_kind="load-global-source-slice",
    )
    return extract_construction_guard_directed_generic_path(
        rule,
        root,
        promoted_evidence,
        source_overrides=overrides,
    )


def extract_load_attr_guard_directed_generic_path(
    rule: SpecializationRule,
    cpython_root: Path,
    evidence: Any,
    *,
    source_overrides: Mapping[str, Path] | None = None,
) -> GenericPathIR:
    """Extract only the generic attribute branch selected by installation.

    CPython has two generic entries (ordinary attribute and method-shaped
    attribute lookup).  The installed action shape selects one entry and one
    terminal descriptor/dictionary/class effect.  The entire generic opcode
    is never translated into a handwritten Rocq function.
    """

    if rule.family != "LOAD_ATTR" or rule.deopt.target != "LOAD_ATTR":
        raise GenericPathExtractionError(
            "attribute generic source path was bound to another family"
        )
    profile = _load_attr_source_profile(rule, evidence)
    root = cpython_root.resolve()
    overrides = {
        relative: path.resolve()
        for relative, path in (source_overrides or {}).items()
    }
    try:
        index = _load_attr_effect_index(root, overrides)
        generic_uop = _unique_region(index, "_LOAD_ATTR", kinds=("op",))
        generic_regions: list[SourceEffectRegion] = [generic_uop]
        selected_generic: list[tuple[SourceEffectRegion, SourceEffect]] = []
        extra_edges: list[SourceCallGraphEdge] = []

        if profile == "method-descriptor":
            entry = _unique_region(
                index, "_Py_LoadAttr_StackRefSteal", kinds=("function",)
            )
            leaf = _unique_region(
                index, "_PyObject_GetMethodStackRef", kinds=("function",)
            )
            generic_regions.extend((entry, leaf))
            root_effects = _required_effects(
                generic_uop,
                "method entry",
                lambda effect: effect.kind == "branch"
                and _branch_condition(effect) == "oparg & 1",
                lambda effect: effect.kind == "call"
                and effect.subject == "_Py_LoadAttr_StackRefSteal",
            )
            entry_effects = _required_effects(
                entry,
                "method wrapper",
                lambda effect: effect.kind == "call"
                and effect.subject == "_PyObject_GetMethodStackRef",
                lambda effect: effect.kind == "return",
            )
            leaf_effects = _required_effects(
                leaf,
                "method descriptor branch",
                lambda effect: effect.kind == "call"
                and effect.subject == "_PyType_LookupStackRefAndVersion",
                lambda effect: effect.kind == "branch"
                and "Py_TPFLAGS_METHOD_DESCRIPTOR"
                in _branch_condition(effect),
                lambda effect: effect.kind == "branch"
                and _branch_condition(effect) == "meth_found",
                lambda effect: effect.kind == "return"
                and effect.subject.replace(" ", "") == "1"
                and "meth_found" in effect.branch_conditions,
            )
            selected_generic.extend(
                (generic_uop, effect) for effect in root_effects
            )
            selected_generic.extend((entry, effect) for effect in entry_effects)
            selected_generic.extend((leaf, effect) for effect in leaf_effects)
        else:
            ordinary_entry_names = tuple(
                name
                for name in (
                    "_PyObject_GetAttrStackRef",
                    "PyObject_GetAttr",
                )
                if any(
                    effect.kind == "call" and effect.subject == name
                    for effect in generic_uop.effects
                )
            )
            if len(ordinary_entry_names) != 1:
                raise GenericPathExtractionError(
                    "ordinary LOAD_ATTR entry is missing or ambiguous"
                )
            ordinary_entry_name = ordinary_entry_names[0]
            legacy_direct_entry = ordinary_entry_name == "PyObject_GetAttr"
            entry = _unique_region(
                index, ordinary_entry_name, kinds=("function",)
            )
            generic_regions.append(entry)
            root_effects = _required_effects(
                generic_uop,
                "ordinary entry",
                lambda effect: effect.kind == "branch"
                and _branch_condition(effect) == "oparg & 1",
                lambda effect: effect.kind == "call"
                and effect.subject == ordinary_entry_name,
            )
            selected_generic.extend(
                (generic_uop, effect) for effect in root_effects
            )

            if legacy_direct_entry:
                # Older CPython revisions call PyObject_GetAttr directly from
                # the bytecode body.  Its complete source region is the
                # generic protocol boundary; profile-specific descriptor and
                # dictionary details remain in the reviewed frontier instead
                # of being recovered from a version-specific wrapper name.
                selected_generic.extend(
                    (entry, effect) for effect in entry.effects
                )
            elif profile == "class-dict-descriptor":
                leaf = _unique_region(
                    index, "_Py_type_getattro_stackref", kinds=("function",)
                )
                generic_regions.append(leaf)
                entry_effects = _required_effects(
                    entry,
                    "class getattro entry",
                    lambda effect: effect.kind == "branch"
                    and "tp_getattro == _Py_type_getattro"
                    in _branch_condition(effect),
                    lambda effect: effect.kind == "call"
                    and effect.subject == "_Py_type_getattro_stackref",
                )
                leaf_effects = _required_effects(
                    leaf,
                    "class dictionary result",
                    lambda effect: effect.kind == "call"
                    and effect.subject == "_PyType_LookupStackRefAndVersion"
                    and len(effect.arguments) >= 3
                    and effect.arguments[0] == "type"
                    and "attribute_ref" in effect.arguments[2]
                    and "meta_attribute_ref" not in effect.arguments[2],
                    lambda effect: effect.kind == "branch"
                    and "attribute_ref" in _branch_condition(effect)
                    and "meta_attribute_ref" not in _branch_condition(effect),
                    lambda effect: effect.kind == "branch"
                    and _branch_condition(effect) == "local_get != NULL",
                    lambda effect: effect.kind == "return"
                    and "PopCStackRefSteal" in effect.subject,
                )
                selected_generic.extend((entry, effect) for effect in entry_effects)
                selected_generic.extend((leaf, effect) for effect in leaf_effects)
            else:
                dynamic_calls = _required_effects(
                    entry,
                    "dynamic getattro entry",
                    lambda effect: effect.kind == "call"
                    and effect.subject == "tp -> tp_getattro",
                )
                selected_generic.extend((entry, effect) for effect in dynamic_calls)

                if profile == "python-getattribute-call":
                    leaf = None
                elif profile == "module-dict-value":
                    leaf = _unique_region(
                        index, "_Py_module_getattro_impl", kinds=("function",)
                    )
                    generic_helper = _unique_region(
                        index,
                        "_PyObject_GenericGetAttrWithDict",
                        kinds=("function",),
                    )
                    generic_regions.extend((leaf, generic_helper))
                    leaf_effects = _required_effects(
                        leaf,
                        "module dictionary result",
                        lambda effect: effect.kind == "call"
                        and effect.subject == "_PyObject_GenericGetAttrWithDict",
                        lambda effect: effect.kind == "branch"
                        and _branch_condition(effect) == "attr",
                        lambda effect: effect.kind == "return"
                        and effect.subject == "attr",
                    )
                    helper_effects = _required_effects(
                        generic_helper,
                        "module generic dictionary lookup",
                        lambda effect: effect.kind == "call"
                        and effect.subject == "PyDict_GetItemRef",
                        lambda effect: effect.kind == "branch"
                        and _branch_condition(effect) == "res != NULL",
                    )
                    selected_generic.extend((leaf, effect) for effect in leaf_effects)
                    selected_generic.extend(
                        (generic_helper, effect) for effect in helper_effects
                    )
                    extra_edges.append(_binding_edge(entry, dynamic_calls[0], leaf))
                else:
                    provider = _unique_region(
                        index, "PyObject_GenericGetAttr", kinds=("function",)
                    )
                    leaf = _unique_region(
                        index,
                        "_PyObject_GenericGetAttrWithDict",
                        kinds=("function",),
                    )
                    generic_regions.extend((provider, leaf))
                    provider_effects = _required_effects(
                        provider,
                        "generic getattro provider",
                        lambda effect: effect.kind == "call"
                        and effect.subject == "_PyObject_GenericGetAttrWithDict",
                        lambda effect: effect.kind == "return",
                    )
                    profile_predicates: dict[str, tuple[Any, ...]] = {
                        "inline-instance-value": (
                            lambda effect: effect.kind == "call"
                            and effect.subject == "_PyObject_TryGetInstanceAttribute",
                            lambda effect: effect.kind == "branch"
                            and "_PyObject_TryGetInstanceAttribute"
                            in _branch_condition(effect),
                            lambda effect: effect.kind == "branch"
                            and _branch_condition(effect) == "res != NULL",
                        ),
                        "materialized-dict-value": (
                            lambda effect: effect.kind == "call"
                            and effect.subject == "_PyObject_GetManagedDict",
                            lambda effect: effect.kind == "call"
                            and effect.subject == "PyDict_GetItemRef",
                            lambda effect: effect.kind == "branch"
                            and _branch_condition(effect) == "res != NULL",
                        ),
                        "data-descriptor-slot": (
                            lambda effect: effect.kind == "branch"
                            and "PyDescr_IsData" in _branch_condition(effect),
                            lambda effect: effect.kind == "call"
                            and effect.subject == "f"
                            and any("PyDescr_IsData" in item
                                    for item in effect.branch_conditions),
                        ),
                        "python-property-descriptor-call": (
                            lambda effect: effect.kind == "branch"
                            and "PyDescr_IsData" in _branch_condition(effect),
                            lambda effect: effect.kind == "call"
                            and effect.subject == "f"
                            and any("PyDescr_IsData" in item
                                    for item in effect.branch_conditions),
                        ),
                        "nondata-descriptor": (
                            lambda effect: effect.kind == "branch"
                            and _branch_condition(effect) == "f != NULL",
                            lambda effect: effect.kind == "branch"
                            and _branch_condition(effect) == "descr != NULL"
                            and "f != NULL" in effect.branch_conditions,
                            lambda effect: effect.kind == "call"
                            and effect.subject == "PyStackRef_AsPyObjectSteal",
                        ),
                    }
                    predicates = profile_predicates.get(profile)
                    if predicates is None:
                        raise GenericPathExtractionError(
                            f"unknown ordinary LOAD_ATTR source profile: {profile}"
                        )
                    leaf_effects = _required_effects(
                        leaf, profile, *predicates
                    )
                    selected_generic.extend(
                        (provider, effect) for effect in provider_effects
                    )
                    selected_generic.extend((leaf, effect) for effect in leaf_effects)
                    extra_edges.append(
                        _binding_edge(entry, dynamic_calls[0], provider)
                    )

        generic_region_tuple = tuple(dict.fromkeys(generic_regions))
        generic_selected_tuple = tuple(dict.fromkeys(selected_generic))
        generic_binding = index.bind_regions(
            "load-attr-guard-selected-generic-branch",
            generic_region_tuple,
            selected_effects=generic_selected_tuple,
            selected_source_spans=_exact_selected_effect_spans(
                generic_region_tuple, generic_selected_tuple
            ),
            call_edges=tuple(dict.fromkeys((
                *_internal_call_edges(index, generic_region_tuple),
                *extra_edges,
            ))),
            reject_unknown_calls=False,
        )

        _action, action_regions, action_edges = index.action_graph(
            rule.name, max_call_depth=3
        )
        selected_action = tuple(
            (region, effect)
            for region in action_regions
            for effect in region.effects
        )
        action_binding = index.bind_regions(
            "load-attr-installed-fast-action",
            action_regions,
            selected_effects=selected_action,
            selected_source_spans=_exact_selected_effect_spans(
                tuple(action_regions), selected_action
            ),
            call_edges=action_edges,
            reject_unknown_calls=True,
        )
        installer = index.installing(rule.name)
        installs = tuple(
            effect
            for effect in installer.effects_of("install")
            if effect.value == rule.name
        )
        if not installs:
            raise GenericPathExtractionError(
                "LOAD_ATTR installation route disappeared"
            )
        route_binding = index.bind_regions(
            "load-attr-installation-context",
            (installer,),
            selected_effects=tuple((installer, install) for install in installs),
            selected_source_spans=_exact_selected_effect_spans(
                (installer,),
                tuple((installer, install) for install in installs),
            ),
            reject_unknown_calls=True,
        )
    except SourceEffectError as error:
        raise GenericPathExtractionError(str(error)) from error

    atoms = tuple(sorted({
        effect.atomic_contract_id
        for _, effect in (*generic_selected_tuple, *selected_action)
        if effect.atomic_contract_id is not None
    } | {
        "guard-selected-attribute-route",
        "attribute-fast-generic-agreement",
    }))
    source = SimpleNamespace(
        transition_kind="guarded-attribute-lookup-source-branch",
        semantic_atoms=atoms,
        generic_bindings=(generic_binding,),
        context_bindings=(action_binding, route_binding),
        relational_bindings=(),
        frontier_contracts=(
            "the installer-selected attribute provider and cached fast action "
            "agree on value, exception, ownership, and frame-entry observations",
        ),
    )
    promoted_evidence = SimpleNamespace(
        guard_directed_source=source,
        installation_invariant=evidence.installation_invariant,
        stability_protocol=evidence.stability_protocol,
        generic_operation=evidence.generic_operation,
        evidence_kind="load-attr-source-slice",
    )
    return extract_construction_guard_directed_generic_path(
        rule,
        root,
        promoted_evidence,
        source_overrides=overrides,
    )


def _store_attr_effect_index(
    root: Path,
    source_overrides: Mapping[str, Path] | None = None,
) -> SourceEffectIndex:
    """Build the source index needed by selected STORE_ATTR routes."""

    overrides = {
        relative: path.resolve()
        for relative, path in (source_overrides or {}).items()
    }
    files = tuple(
        relative
        for relative in _STORE_ATTR_SOURCE_FILES
        if relative in overrides or (root / relative).is_file()
    )
    fingerprint = _source_fingerprint(root, files, overrides)
    key = (str(root.resolve()), fingerprint)
    cached = None if overrides else _STORE_ATTR_INDEX_CACHE.get(key)
    if cached is not None:
        return cached
    bytecodes_source = overrides.get(
        "Python/bytecodes.c", root / "Python/bytecodes.c"
    )
    session = analyze_cpython_source_file(root, bytecodes_source)
    index = SourceEffectIndex.build(
        root,
        session.analyzer.lexer,
        files,
        source_overrides=overrides,
    )
    if not overrides:
        if len(_STORE_ATTR_INDEX_CACHE) >= 4:
            _STORE_ATTR_INDEX_CACHE.pop(next(iter(_STORE_ATTR_INDEX_CACHE)))
        _STORE_ATTR_INDEX_CACHE[key] = index
    return index


def _store_attr_source_profile(rule: SpecializationRule, evidence: Any) -> str:
    """Select a mutation route from construction kind plus action shape.

    ``STORE_ATTR_WITH_HINT`` is deliberately rejected here.  Its fast body
    emits a dictionary-modified watcher event unconditionally, while the
    selected generic ``insertdict`` replacement emits that event only when
    ``old_value != value``.  Dictionary modification notifications are part
    of the repository's current observation model, so collapsing those two
    routes would be an unsound quotient.
    """

    if (
        evidence.evidence_kind != "cache-version-store-mutation-routing"
        or rule.family != "STORE_ATTR"
        or rule.deopt.target != "STORE_ATTR"
    ):
        raise GenericPathExtractionError(
            "STORE_ATTR generic path lacks versioned mutation construction"
        )
    body = rule.fast_action.body
    candidates = tuple(
        profile
        for condition, profile in (
            (
                evidence.variant_id == "object-slot"
                and "char * addr" in body
                and "FT_ATOMIC_STORE_PTR_RELEASE" in body,
                "object-slot",
            ),
            (
                evidence.variant_id == "managed-inline"
                and "value_ptr" in body
                and "_PyDictValues_AddToInsertionOrder" in body,
                "managed-inline",
            ),
        )
        if condition
    )
    if evidence.variant_id == "materialized-dict-hint":
        raise GenericPathExtractionError(
            "STORE_ATTR_WITH_HINT has an observable dictionary-notification "
            "mismatch: fast notifies unconditionally, generic insertdict "
            "notifies only when old_value != value"
        )
    if len(candidates) != 1:
        raise GenericPathExtractionError(
            "STORE_ATTR effects do not select one sound mutation profile: "
            f"{evidence.variant_id}:{candidates}"
        )
    return candidates[0]


def _store_required_effects(
    region: SourceEffectRegion,
    purpose: str,
    *predicates: Any,
) -> tuple[SourceEffect, ...]:
    selected: list[SourceEffect] = []
    for predicate in predicates:
        matches = tuple(effect for effect in region.effects if predicate(effect))
        if not matches:
            raise GenericPathExtractionError(
                f"STORE_ATTR {purpose} source effect changed in "
                f"{region.provenance_name}"
            )
        selected.extend(matches)
    return tuple(dict.fromkeys(selected))


def _has_branch_outcome(
    effect: SourceEffect, fragment: str, direction: str
) -> bool:
    return any(
        fragment in condition and actual == direction
        for condition, actual in zip(
            effect.branch_conditions,
            effect.branch_directions,
            strict=True,
        )
    )


def extract_store_attr_guard_directed_generic_path(
    rule: SpecializationRule,
    cpython_root: Path,
    evidence: Any,
    *,
    source_overrides: Mapping[str, Path] | None = None,
) -> GenericPathIR:
    """Extract only the generic attribute mutation selected by the guard.

    The ordinary ``STORE_ATTR`` implementation includes arbitrary
    ``tp_setattro`` callbacks, descriptors, missing dictionaries, deletion,
    and dictionary insertion.  The two supported specializations reach only
    (1) an object-member cell replacement or (2) an existing inline-values
    cell replacement.  This extractor binds the exact source statements on
    those routes and leaves descriptor/layout/refcount adequacy explicit as
    construction frontiers.
    """

    profile = _store_attr_source_profile(rule, evidence)
    root = cpython_root.resolve()
    overrides = {
        relative: path.resolve()
        for relative, path in (source_overrides or {}).items()
    }
    try:
        index = _store_attr_effect_index(root, overrides)
        generic_uop = _unique_region(index, "_STORE_ATTR", kinds=("op",))
        set_attr = _unique_region(
            index, "PyObject_SetAttr", kinds=("function",)
        )
        generic_wrapper = _unique_region(
            index, "PyObject_GenericSetAttr", kinds=("function",)
        )
        generic_set = _unique_region(
            index, "_PyObject_GenericSetAttrWithDict", kinds=("function",)
        )
        generic_regions: list[SourceEffectRegion] = [
            generic_uop,
            set_attr,
            generic_wrapper,
            generic_set,
        ]
        selected_generic: list[tuple[SourceEffectRegion, SourceEffect]] = []
        extra_edges: list[SourceCallGraphEdge] = []

        uop_effects = _store_required_effects(
            generic_uop,
            "bytecode entry/cleanup",
            lambda effect: effect.kind == "call"
            and effect.subject == "PyObject_SetAttr",
            lambda effect: effect.kind == "call"
            and effect.subject == "PyStackRef_CLOSE",
            lambda effect: effect.kind == "call"
            and effect.subject == "PyStackRef_XCLOSE",
            lambda effect: effect.kind == "call"
            and effect.subject == "ERROR_IF",
        )
        dispatch_effects = _store_required_effects(
            set_attr,
            "generic tp_setattro dispatch",
            lambda effect: effect.kind == "branch"
            and _branch_condition(effect) == "tp -> tp_setattro != NULL",
            lambda effect: effect.kind == "call"
            and effect.subject == "tp -> tp_setattro",
            lambda effect: effect.kind == "return"
            and effect.subject == "err"
            and _has_branch_outcome(
                effect, "tp -> tp_setattro != NULL", "true"
            ),
        )
        wrapper_effects = _store_required_effects(
            generic_wrapper,
            "generic-setattr wrapper",
            lambda effect: effect.kind == "call"
            and effect.subject == "_PyObject_GenericSetAttrWithDict",
            lambda effect: effect.kind == "return"
            and "_PyObject_GenericSetAttrWithDict" in effect.subject,
        )
        selected_generic.extend((generic_uop, effect) for effect in uop_effects)
        selected_generic.extend((set_attr, effect) for effect in dispatch_effects)
        selected_generic.extend(
            (generic_wrapper, effect) for effect in wrapper_effects
        )
        extra_edges.append(
            _binding_edge(set_attr, dispatch_effects[1], generic_wrapper)
        )

        lookup_effects = _store_required_effects(
            generic_set,
            "descriptor lookup",
            lambda effect: effect.kind == "call"
            and effect.subject == "_PyType_LookupStackRefAndVersion",
        )
        selected_generic.extend((generic_set, effect) for effect in lookup_effects)

        if profile == "object-slot":
            member_set = _unique_region(
                index, "member_set", kinds=("function",)
            )
            member_leaf = _unique_region(
                index, "PyMember_SetOne", kinds=("function",)
            )
            generic_regions.extend((member_set, member_leaf))
            descriptor_effects = _store_required_effects(
                generic_set,
                "object-slot descriptor dispatch",
                lambda effect: effect.kind == "branch"
                and _branch_condition(effect) == "descr != NULL",
                lambda effect: effect.kind == "branch"
                and _branch_condition(effect) == "f != NULL",
                lambda effect: effect.kind == "call"
                and effect.subject == "f"
                and _has_branch_outcome(effect, "f != NULL", "true"),
            )
            member_effects = _store_required_effects(
                member_set,
                "member descriptor leaf",
                lambda effect: effect.kind == "call"
                and effect.subject == "descr_setcheck",
                lambda effect: effect.kind == "call"
                and effect.subject == "PyMember_SetOne",
                lambda effect: effect.kind == "return"
                and "PyMember_SetOne" in effect.subject,
            )
            leaf_effects = _store_required_effects(
                member_leaf,
                "object member cell replacement",
                lambda effect: effect.kind == "call"
                and effect.subject == "_PyMember_GetOffset",
                lambda effect: effect.kind == "call"
                and effect.subject == "FT_ATOMIC_STORE_PTR_RELEASE"
                and any("Py_XNewRef" in argument for argument in effect.arguments),
                lambda effect: effect.kind == "call"
                and effect.subject == "Py_XNewRef",
                lambda effect: effect.kind == "call"
                and effect.subject == "Py_XDECREF"
                and effect.arguments == ("oldv",),
                lambda effect: effect.kind == "return"
                and effect.subject.replace(" ", "") == "0",
            )
            selected_generic.extend(
                (generic_set, effect) for effect in descriptor_effects
            )
            selected_generic.extend((member_set, effect) for effect in member_effects)
            selected_generic.extend((member_leaf, effect) for effect in leaf_effects)
            extra_edges.append(
                _binding_edge(generic_set, descriptor_effects[2], member_set)
            )
        else:
            store_entry = _unique_region(
                index, "_PyObject_StoreInstanceAttribute", kinds=("function",)
            )
            inline_leaf = _unique_region(
                index, "store_instance_attr_lock_held", kinds=("function",)
            )
            generic_regions.extend((store_entry, inline_leaf))
            inline_dispatch = _store_required_effects(
                generic_set,
                "inline-values dispatch",
                lambda effect: effect.kind == "branch"
                and "Py_TPFLAGS_INLINE_VALUES" in _branch_condition(effect),
                lambda effect: effect.kind == "call"
                and effect.subject == "_PyObject_StoreInstanceAttribute",
            )
            # The repository's ordinary execution profile excludes the
            # free-threaded retry branch.  Select the direct valid-inline
            # source arm whose only controlling outcome is ``valid == true``.
            store_effects = _store_required_effects(
                store_entry,
                "valid inline-values route",
                lambda effect: effect.kind == "branch"
                and "FT_ATOMIC_LOAD_UINT8" in _branch_condition(effect),
                lambda effect: effect.kind == "call"
                and effect.subject == "store_instance_attr_lock_held"
                and _has_branch_outcome(
                    effect, "! FT_ATOMIC_LOAD_UINT8", "false"
                )
                and not any(
                    "dict == NULL" in condition
                    for condition in effect.branch_conditions
                ),
            )
            inline_effects = _store_required_effects(
                inline_leaf,
                "inline selected-cell mutation",
                lambda effect: effect.kind == "call"
                and effect.subject == "insert_split_key",
                lambda effect: effect.kind == "write"
                and effect.subject == "old_value",
                lambda effect: effect.kind == "call"
                and effect.subject == "FT_ATOMIC_STORE_PTR_RELEASE"
                and any("values -> values [ ix ]" in item
                        for item in effect.arguments),
                lambda effect: effect.kind == "call"
                and effect.subject == "_PyDictValues_AddToInsertionOrder",
                lambda effect: effect.kind == "call"
                and effect.subject == "Py_DECREF"
                and effect.arguments == ("old_value",),
                lambda effect: effect.kind == "return"
                and effect.subject.replace(" ", "") == "0"
                and _has_branch_outcome(effect, "ix == DKIX_EMPTY", "false"),
            )
            selected_generic.extend(
                (generic_set, effect) for effect in inline_dispatch
            )
            selected_generic.extend((store_entry, effect) for effect in store_effects)
            selected_generic.extend((inline_leaf, effect) for effect in inline_effects)

        generic_region_tuple = tuple(dict.fromkeys(generic_regions))
        generic_selected_tuple = tuple(dict.fromkeys(selected_generic))
        generic_binding = index.bind_regions(
            "store-attr-guard-selected-generic-mutation",
            generic_region_tuple,
            selected_effects=generic_selected_tuple,
            selected_source_spans=_exact_selected_effect_spans(
                generic_region_tuple, generic_selected_tuple
            ),
            call_edges=tuple(dict.fromkeys((
                *_internal_call_edges(index, generic_region_tuple),
                *extra_edges,
            ))),
            reject_unknown_calls=False,
        )

        _action, action_regions, action_edges = index.action_graph(
            rule.name, max_call_depth=3
        )
        selected_action = tuple(
            (region, effect)
            for region in action_regions
            for effect in region.effects
        )
        action_binding = index.bind_regions(
            "store-attr-installed-fast-mutation",
            action_regions,
            selected_effects=selected_action,
            selected_source_spans=_exact_selected_effect_spans(
                tuple(action_regions), selected_action
            ),
            call_edges=action_edges,
            reject_unknown_calls=True,
        )
        installer = index.installing(rule.name)
        installs = tuple(
            effect
            for effect in installer.effects_of("install")
            if effect.value == rule.name
        )
        if not installs:
            raise GenericPathExtractionError(
                "STORE_ATTR installation route disappeared"
            )
        route_pairs = tuple((installer, install) for install in installs)
        route_binding = index.bind_regions(
            "store-attr-installation-context",
            (installer,),
            selected_effects=route_pairs,
            selected_source_spans=_exact_selected_effect_spans(
                (installer,), route_pairs
            ),
            reject_unknown_calls=True,
        )
    except SourceEffectError as error:
        raise GenericPathExtractionError(str(error)) from error

    atoms = tuple(sorted({
        effect.atomic_contract_id
        for _, effect in (*generic_selected_tuple, *selected_action)
        if effect.atomic_contract_id is not None
    } | {
        "guard-selected-attribute-mutation-route",
        "attribute-fast-generic-mutation-agreement",
    }))
    source = SimpleNamespace(
        transition_kind="guarded-attribute-store-source-branch",
        semantic_atoms=atoms,
        generic_bindings=(generic_binding,),
        context_bindings=(action_binding, route_binding),
        relational_bindings=(),
        frontier_contracts=evidence.remaining_contracts,
    )
    promoted_evidence = SimpleNamespace(
        guard_directed_source=source,
        installation_invariant=evidence.installation_invariant,
        stability_protocol=evidence.stability_protocol,
        generic_operation=evidence.generic_operation,
        evidence_kind="store-attr-source-slice",
    )
    return extract_construction_guard_directed_generic_path(
        rule,
        root,
        promoted_evidence,
        source_overrides=overrides,
    )


def _provider_slots(
    root: Path,
    index: SourceEffectIndex,
    provider: str,
    overrides: Mapping[str, Path],
) -> tuple[str, tuple[GenericPathStep, ...]]:
    """Extract the normal number slot selected by a generic provider."""

    regions = tuple(
        region
        for region in index.regions
        if region.provenance_name == provider
        and region.region_kind == "function"
    )
    if len(regions) == 1:
        region = regions[0]
        calls = tuple(
            effect
            for effect in region.effects_of("call")
            if effect.subject in {"BINARY_OP1", "BINARY_IOP1"}
        )
        if len(calls) != 1:
            raise GenericPathExtractionError(
                f"generic binary provider {provider} has {len(calls)} "
                "binary dispatch calls"
            )
        call = calls[0]
        slot_argument = call.arguments[2] if call.subject == "BINARY_OP1" else call.arguments[3]
        slot_match = re.fullmatch(r"NB_SLOT\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)", slot_argument)
        if slot_match is None:
            raise GenericPathExtractionError(
                f"generic provider slot expression drifted: {slot_argument}"
            )
        outcomes = (
            "exact-type-number-table-present",
            "same-exact-type-skips-reflected-slot",
        )
        if call.subject == "BINARY_IOP1":
            outcomes = (
                "exact-type-inplace-slot-absent",
                *outcomes,
            )
        return slot_match.group(1), (
            _step(
                kind="protocol-dispatch",
                transition=(
                    "inplace-slot-fallback-to-normal-binary-slot"
                    if call.subject == "BINARY_IOP1"
                    else "normal-binary-slot-dispatch"
                ),
                source_symbol=provider,
                source_span=_content_span(root, region.span, overrides),
                branch_outcomes=outcomes,
                input_roles=("left", "right", "number-slot"),
                output_roles=("python-result",),
            ),
        )

    abstract = "Objects/abstract.c"
    binary_pattern = (
        rf"BINARY_FUNC\s*\(\s*{re.escape(provider)}\s*,\s*"
        r"(?P<slot>[A-Za-z_][A-Za-z0-9_]*)\s*,[^)]*\)"
    )
    binary_matches = tuple(re.finditer(
        binary_pattern, _read_source(root, abstract, overrides)
    ))
    inplace_pattern = (
        rf"INPLACE_BINOP\s*\(\s*{re.escape(provider)}\s*,\s*"
        r"[A-Za-z_][A-Za-z0-9_]*\s*,\s*"
        r"(?P<slot>[A-Za-z_][A-Za-z0-9_]*)\s*,[^)]*\)"
    )
    inplace_matches = tuple(re.finditer(
        inplace_pattern, _read_source(root, abstract, overrides)
    ))
    matches = (*binary_matches, *inplace_matches)
    if len(matches) != 1:
        raise GenericPathExtractionError(
            f"generic provider {provider} is neither one function nor one "
            "binary macro instance"
        )
    match = matches[0]
    text = _read_source(root, abstract, overrides)
    start = text.count("\n", 0, match.start()) + 1
    end = text.count("\n", 0, match.end()) + 1
    inplace = bool(inplace_matches)
    return match.group("slot"), (
        _step(
            kind="protocol-dispatch",
            transition=(
                "inplace-slot-fallback-to-normal-binary-slot"
                if inplace
                else "normal-binary-slot-dispatch"
            ),
            source_symbol=provider,
            source_span=_line_span(root, abstract, start, end, overrides),
            branch_outcomes=(
                "exact-type-inplace-slot-absent",
                "exact-type-number-table-present",
                "same-exact-type-skips-reflected-slot",
            ) if inplace else (
                "exact-type-number-table-present",
                "same-exact-type-skips-reflected-slot",
            ),
            input_roles=("left", "right", "number-slot"),
            output_roles=("python-result",),
        ),
    )


def _method_leaf(
    root: Path,
    index: SourceEffectIndex,
    method: str,
    overrides: Mapping[str, Path],
) -> tuple[SourceEffectRegion, tuple[GenericPathStep, ...]]:
    method_region = _unique_region(index, method, kinds=("function",))
    method_text = _region_text(root, method_region, overrides)
    if "CONVERT_TO_DOUBLE" in method_text:
        return method_region, ()
    calls = tuple(
        effect
        for effect in method_region.effects_of("call")
        if effect.semantic_subject == "source-local-call"
        and effect.subject not in {"Py_TYPE"}
    )
    # CHECK_BINOP is a macro/type gate and therefore does not carry a local
    # edge.  The remaining source-local call must be the implementation leaf.
    if len(calls) != 1:
        raise GenericPathExtractionError(
            f"exact-type number method {method} does not determine one "
            f"implementation leaf: {tuple(call.subject for call in calls)}"
        )
    leaf = _unique_region(index, calls[0].subject, kinds=("function",))
    return leaf, (
        _step(
            kind="method-wrapper",
            transition="exact-type-method-to-implementation-leaf",
            source_symbol=method,
            source_span=_content_span(root, method_region.span, overrides),
            branch_outcomes=("exact-type-check-succeeds",),
            input_roles=("left", "right"),
            output_roles=("implementation-result",),
        ),
    )


def _arithmetic_primitive(
    root: Path,
    leaf: SourceEffectRegion,
    boundary: PredicateTypeBoundary,
    normal_slot: str,
    overrides: Mapping[str, Path],
) -> tuple[str, GenericPathStep, tuple[SemanticFrontierItem, ...]]:
    text = _region_text(root, leaf, overrides)
    compact_integer = boundary.value_domain == "exact-compact-int"
    if boundary.exact_type_object == "PyLong_Type":
        if not compact_integer:
            try:
                operation = _NUMBER_SLOT_OPERATION[normal_slot]
            except KeyError as error:
                raise GenericPathExtractionError(
                    "selected exact-int number slot has no relational "
                    f"binary identity: {normal_slot}"
                ) from error
            # An exact-int guard does not imply the compact sub-branch inside
            # long_add/long_sub/long_mul.  Do not inspect that sub-branch and
            # do not request a contract for the arbitrary-precision body.
            # Instead record the implementation leaf as an opaque transition;
            # CompCert later checks that the specialized wrapper and this
            # guard-selected generic route call this same leaf with the same
            # operands.
            return operation, _step(
                kind="primitive-transition",
                transition="shared-c-implementation-leaf",
                source_symbol=leaf.provenance_name,
                source_span=_content_span(root, leaf.span, overrides),
                branch_outcomes=("exact-type-number-slot-selected",),
                input_roles=("left-object", "right-object"),
                output_roles=("opaque-python-result",),
            ), ()
        selected_text, selected_span = _compact_long_guarded_block(
            root, leaf, overrides
        )
        expression = re.search(
            r"medium_value\s*\([^)]*\)\s*(?P<operator>[+*\-])\s*"
            r"medium_value\s*\([^)]*\)",
            selected_text,
        )
        if expression is None:
            # Exact-but-not-compact operations legitimately reach the full
            # long arithmetic implementation.  That implementation remains
            # an explicit frontier until a reusable arbitrary-precision
            # arithmetic contract is supplied; never guess from its name.
            raise GenericPathExtractionError(
                "selected long implementation has no source-derived "
                "single arithmetic primitive under this context"
            )
        boxer = re.search(r"_PyLong_FromSTwoDigits\s*\(", selected_text)
        if boxer is None:
            raise GenericPathExtractionError(
                "compact long path lacks its result boxing boundary"
            )
        selected_calls = tuple(
            effect
            for effect in leaf.effects_of("call")
            if selected_span.start_line
            <= effect.source_line
            <= selected_span.end_line
            and (
                not effect.branch_conditions
                or any(
                    "_PyLong_BothAreCompact" in condition
                    and direction == "true"
                    for condition, direction in zip(
                        effect.branch_conditions,
                        effect.branch_directions,
                        strict=True,
                    )
                )
            )
        )
        allowed_calls = {
            "_PyLong_BothAreCompact",
            "medium_value",
            "_PyLong_FromSTwoDigits",
        }
        unexpected = tuple(
            effect.subject
            for effect in selected_calls
            if effect.subject not in allowed_calls
        )
        if unexpected:
            raise GenericPathExtractionError(
                "compact long path contains an unresolved call: "
                + ", ".join(unexpected)
            )
        operator = expression.group("operator")
        operation = _C_OPERATOR_SEMANTICS[operator]
        span = selected_span
        step = _step(
            kind="primitive-transition",
            transition=f"c-arithmetic:{operation}",
            source_symbol=leaf.provenance_name,
            source_span=span,
            branch_outcomes=("compact-pair:true",),
            input_roles=("decoded-left", "decoded-right"),
            output_roles=("boxed-exact-int",),
        )
        frontier = (
            _frontier(
                primitive_kind="payload-decoding",
                contract_id=boundary.payload_codec_contract,
                source_symbol="medium_value",
                source_span=span,
            ),
            _frontier(
                primitive_kind="result-boxing",
                contract_id=boundary.result_codec_contract,
                source_symbol="_PyLong_FromSTwoDigits",
                source_span=span,
            ),
        )
        return operation, step, frontier

    expression = re.search(
        r"\b[a-zA-Z_][a-zA-Z0-9_]*\s*=\s*"
        r"[a-zA-Z_][a-zA-Z0-9_]*\s*(?P<operator>[+*\-])\s*"
        r"[a-zA-Z_][a-zA-Z0-9_]*\s*;",
        text,
    )
    if expression is None or "PyFloat_FromDouble" not in text:
        raise GenericPathExtractionError(
            "exact-float method lacks one arithmetic-and-boxing path"
        )
    allowed_calls = {"CONVERT_TO_DOUBLE", "PyFloat_FromDouble"}
    unexpected = tuple(
        effect.subject
        for effect in leaf.effects_of("call")
        if effect.subject not in allowed_calls
    )
    if unexpected:
        raise GenericPathExtractionError(
            "exact-float path contains an unresolved call: "
            + ", ".join(unexpected)
        )
    operator = expression.group("operator")
    operation = _C_OPERATOR_SEMANTICS[operator]
    span = _content_span(root, leaf.span, overrides)
    return operation, _step(
        kind="primitive-transition",
        transition=f"c-arithmetic:{operation}",
        source_symbol=leaf.provenance_name,
        source_span=span,
        branch_outcomes=("exact-float-conversion:true",),
        input_roles=("decoded-left", "decoded-right"),
        output_roles=("boxed-exact-float",),
    ), (
        _frontier(
            primitive_kind="payload-decoding",
            contract_id=boundary.payload_codec_contract,
            source_symbol="CONVERT_TO_DOUBLE",
            source_span=span,
        ),
        _frontier(
            primitive_kind="result-boxing",
            contract_id=boundary.result_codec_contract,
            source_symbol="PyFloat_FromDouble",
            source_span=span,
        ),
    )


def extract_guard_directed_generic_path(
    rule: SpecializationRule,
    cpython_root: Path,
    selectors: Iterable[str],
    *,
    effect_index: SourceEffectIndex | None = None,
    source_overrides: Mapping[str, Path] | None = None,
) -> GenericPathIR:
    """Extract the generic transition reachable under ``rule``'s guard.

    The first production provider covers binary numeric specializations.  The
    IR and failure/frontier protocol are family-independent, so subsequent
    CALL/cache/iterator providers add path rules without adding whole generic
    opcode models.
    """

    root = cpython_root.resolve()
    overrides = {
        relative: path.resolve()
        for relative, path in (source_overrides or {}).items()
    }
    selector_tuple = tuple(dict.fromkeys(selectors))
    if not selector_tuple:
        raise GenericPathExtractionError("generic path has no selector facts")
    if rule.family != "BINARY_OP":
        raise GenericPathExtractionError(
            f"no guard-directed generic path provider for {rule.family}"
        )
    index = effect_index or _effect_index(
        root, source_overrides=overrides
    )
    context, type_boundary = _context(rule, selector_tuple)

    generic = _unique_region(
        index,
        f"_{rule.family}",
        kinds=("op", "inst", "macro"),
        source_file=rule.source.file,
    )
    dispatch_writes = tuple(
        effect
        for effect in generic.effects_of("write")
        if re.search(
            r"([A-Za-z_][A-Za-z0-9_]*)\s*\[\s*oparg\s*\]\s*\(",
            effect.value,
        )
    )
    if len(dispatch_writes) != 1:
        raise GenericPathExtractionError(
            "generic BINARY_OP does not contain one selector-indexed call"
        )
    table_match = re.search(
        r"([A-Za-z_][A-Za-z0-9_]*)\s*\[\s*oparg\s*\]\s*\(",
        dispatch_writes[0].value,
    )
    assert table_match is not None
    dispatch_table = _unique_region(
        index, table_match.group(1), kinds=("initializer",)
    )

    provider_bindings = tuple(
        _unique_effect(dispatch_table, kind="bind", subject=selector)
        for selector in selector_tuple
    )
    steps: list[GenericPathStep] = [
        _step(
            kind="generic-dispatch",
            transition="selector-indexed-binary-call",
            source_symbol=generic.provenance_name,
            source_span=_content_span(root, generic.span, overrides),
            branch_outcomes=("selector-in-range",),
            input_roles=("left", "right", "selector"),
            output_roles=("provider-result",),
        ),
        _step(
            kind="selector-binding",
            transition="selector-to-provider",
            source_symbol=dispatch_table.provenance_name,
            source_span=_content_span(root, dispatch_table.span, overrides),
            branch_outcomes=tuple("selected" for _ in provider_bindings),
            input_roles=tuple("selector" for _ in provider_bindings),
            output_roles=tuple("binary-provider" for _ in provider_bindings),
        ),
    ]

    slots: list[str] = []
    for provider_binding in provider_bindings:
        slot, provider_steps = _provider_slots(
            root, index, provider_binding.value, overrides
        )
        slots.append(slot)
        steps.extend(provider_steps)
    if len(set(slots)) != 1:
        raise GenericPathExtractionError(
            f"generic selector routes disagree on normal number slot: {slots}"
        )
    normal_slot = slots[0]

    exact_type = _unique_region(
        index, type_boundary.exact_type_object, kinds=("initializer",)
    )
    number_table_binding = _unique_effect(
        exact_type, kind="bind", subject="tp_as_number"
    )
    number_table = _unique_region(
        index, number_table_binding.value, kinds=("initializer",)
    )
    method_binding = _unique_effect(
        number_table, kind="bind", subject=normal_slot
    )
    steps.append(_step(
        kind="exact-type-slot-binding",
        transition="exact-type-to-number-method",
        source_symbol=type_boundary.exact_type_object,
        source_span=_content_span(root, exact_type.span, overrides),
        branch_outcomes=(
            "exact-left-type",
            "exact-right-type",
            "number-table-present",
            "normal-slot-present",
        ),
        input_roles=("exact-runtime-type", "normal-number-slot"),
        output_roles=("number-method",),
    ))
    steps.append(_step(
        kind="number-method-binding",
        transition="number-slot-to-method",
        source_symbol=number_table.provenance_name,
        source_span=_content_span(root, number_table.span, overrides),
        input_roles=("normal-number-slot",),
        output_roles=("number-method",),
    ))

    leaf, wrapper_steps = _method_leaf(
        root, index, method_binding.value, overrides
    )
    steps.extend(wrapper_steps)
    operation, primitive_step, frontier = _arithmetic_primitive(
        root, leaf, type_boundary, normal_slot, overrides
    )
    steps.append(primitive_step)

    step_tuple = tuple(steps)
    semantic_payload = {
        "schema_version": GENERIC_PATH_IR_SCHEMA_VERSION,
        "extraction_kind": "guard-directed-relevant-path",
        "context": context.semantic_sha256,
        "semantic_operation": operation,
        "value_domain": type_boundary.value_domain,
        "input_arity": 2,
        "output_arity": 1,
        "steps": tuple(step.semantic_sha256 for step in step_tuple),
        "frontier": tuple(item.semantic_sha256 for item in frontier),
    }
    semantic_sha256 = _digest(semantic_payload)
    source_effect_semantic_hash = _digest({
        "regions": tuple(step.semantic_sha256 for step in step_tuple),
        "context": context.semantic_sha256,
    })
    source_content_hash = _digest(tuple(
        step.source_span.content_sha256 for step in step_tuple
    ))
    binding_sha256 = _digest({
        "semantic": semantic_sha256,
        "source": source_content_hash,
        "symbols": tuple(step.source_symbol for step in step_tuple),
        "selectors": selector_tuple,
    })
    return GenericPathIR(
        schema_version=GENERIC_PATH_IR_SCHEMA_VERSION,
        extraction_kind="guard-directed-relevant-path",
        context=context,
        semantic_operation=operation,
        value_domain=type_boundary.value_domain,
        input_arity=2,
        output_arity=1,
        steps=step_tuple,
        semantic_frontier=frontier,
        source_effect_semantic_hash=source_effect_semantic_hash,
        source_content_hash=source_content_hash,
        semantic_sha256=semantic_sha256,
        binding_sha256=binding_sha256,
        diagnostics=(),
    )
