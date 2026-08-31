from __future__ import annotations

"""Typed source proof input for CALL's function-version cache.

The CALL specializer chooses a Python-frame route from the function's current
code/vectorcall state, stores the current function version, and the selected
opcode later guards that version.  This module derives the small temporal
invariant needed by that optimization directly from CPython source:

* the installer stores an unchanged, valid version;
* the specialized guard compares the live version with that cache entry;
* constructor writes happen before ``FUNC_VERSION_UNSET`` is published; and
* every later write to an installer-observed function field is dominated by
  the function-version clear operation.

Concrete C names and locations are retained as binding provenance.  They do
not provide the logical invariant: the semantic payload consists of field
roles, source order, guard/store relations, and the extracted version values.
Unknown mutations fail closed instead of becoming a reviewed helper contract.
"""

from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
from pathlib import Path
import re
from typing import Any, TYPE_CHECKING

from .call_frame_component_construction import (
    CALL_FRAME_CONSTRUCTION_SCHEMA_VERSION,
    PythonFrameCallConstructionReport,
)
from .extractor import analyze_cpython
from .ir import SpecializationRule
from .source_effect_ir import (
    SourceEffect,
    SourceEffectIndex,
    SourceEffectRegion,
    SourceEvidenceBinding,
    SourceSpan,
)

if TYPE_CHECKING:
    from .templates.evidence import ConstructionEvidence


CALL_VERSION_CACHE_IR_SCHEMA_VERSION = 1
CALL_VERSION_CACHE_GRAMMAR_ID = (
    "cpython.call.version-cache.source-transition.v1"
)


class CallVersionCacheIRError(ValueError):
    pass


def _digest(value: object) -> str:
    return sha256(
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()


@dataclass(frozen=True)
class BoundSourceSpan:
    source_file: str
    start_line: int
    end_line: int
    content_sha256: str


@dataclass(frozen=True)
class VersionFieldMutation:
    field_role: str
    transition_kind: str
    source_file: str
    source_region: str
    source_line: int
    source_order: int
    invalidation_line: int | None
    branch_conditions: tuple[str, ...]
    branch_directions: tuple[str, ...]
    source_sha256: str
    region_semantic_sha256: str

    @property
    def semantic_payload(self) -> dict[str, object]:
        return {
            "field_role": self.field_role,
            "transition_kind": self.transition_kind,
            "source_order": self.source_order,
            "has_invalidation": self.invalidation_line is not None,
            "branch_arity": len(self.branch_conditions),
            "branch_directions": self.branch_directions,
            "region_semantic_sha256": self.region_semantic_sha256,
        }


@dataclass(frozen=True)
class CallVersionCacheIR:
    schema_version: int
    grammar_id: str
    opcode: str
    variant_id: str
    cache_field_role: str
    cache_offset: int
    cache_size: int
    cache_total_size: int
    cached_value_role: str
    live_version_field_role: str
    installer_observed_field_roles: tuple[str, ...]
    version_unset: int
    version_cleared: int
    version_first_valid: int
    constructor_initializations: tuple[VersionFieldMutation, ...]
    invalidating_mutations: tuple[VersionFieldMutation, ...]
    cache_binding_capability: str
    invalidation_binding_capability: str
    cache_binding_semantic_sha256: str
    invalidation_binding_semantic_sha256: str
    source_spans: tuple[BoundSourceSpan, ...]
    mutation_scope_kind: str
    semantic_sha256: str
    binding_sha256: str

    def semantic_payload(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "grammar_id": self.grammar_id,
            "variant_id": self.variant_id,
            "cache_field_role": self.cache_field_role,
            "cache_offset": self.cache_offset,
            "cache_size": self.cache_size,
            "cache_total_size": self.cache_total_size,
            "cached_value_role": self.cached_value_role,
            "live_version_field_role": self.live_version_field_role,
            "installer_observed_field_roles": (
                self.installer_observed_field_roles
            ),
            "version_unset": self.version_unset,
            "version_cleared": self.version_cleared,
            "version_first_valid": self.version_first_valid,
            "constructor_initializations": tuple(
                item.semantic_payload
                for item in self.constructor_initializations
            ),
            "invalidating_mutations": tuple(
                item.semantic_payload for item in self.invalidating_mutations
            ),
            "cache_binding_semantic_sha256": (
                self.cache_binding_semantic_sha256
            ),
            "invalidation_binding_semantic_sha256": (
                self.invalidation_binding_semantic_sha256
            ),
            "mutation_scope_kind": self.mutation_scope_kind,
        }

    def binding_payload(self) -> dict[str, object]:
        return {
            "semantic_sha256": self.semantic_sha256,
            "opcode": self.opcode,
            "cache_binding_capability": self.cache_binding_capability,
            "invalidation_binding_capability": (
                self.invalidation_binding_capability
            ),
            "source_spans": tuple(asdict(item) for item in self.source_spans),
            "constructor_sources": tuple(
                (
                    item.source_file,
                    item.source_region,
                    item.source_line,
                    item.invalidation_line,
                    item.source_sha256,
                )
                for item in self.constructor_initializations
            ),
            "mutation_sources": tuple(
                (
                    item.source_file,
                    item.source_region,
                    item.source_line,
                    item.invalidation_line,
                    item.source_sha256,
                )
                for item in self.invalidating_mutations
            ),
        }

    def with_identity(self) -> "CallVersionCacheIR":
        semantic = _digest(self.semantic_payload())
        provisional = replace(self, semantic_sha256=semantic)
        return replace(
            provisional,
            binding_sha256=_digest(provisional.binding_payload()),
        )

    def validate(self) -> None:
        if (
            self.schema_version != CALL_VERSION_CACHE_IR_SCHEMA_VERSION
            or self.grammar_id != CALL_VERSION_CACHE_GRAMMAR_ID
            or not self.opcode
            or not self.variant_id
            or not self.cache_field_role
            or self.cache_offset < 0
            or self.cache_size <= 0
            or self.cache_total_size != self.cache_offset + self.cache_size
            or not self.cached_value_role
            or self.live_version_field_role != self.cache_field_role
            or not self.installer_observed_field_roles
            or self.version_unset == self.version_cleared
            or not (
                self.version_unset < self.version_first_valid
                and self.version_cleared < self.version_first_valid
            )
            or not self.constructor_initializations
            or not self.invalidating_mutations
            or {
                item.field_role for item in self.constructor_initializations
            }
            != set(self.installer_observed_field_roles)
            or {
                item.field_role for item in self.invalidating_mutations
            }
            != set(self.installer_observed_field_roles)
            or any(
                item.transition_kind != "constructor-before-version-unset"
                or item.invalidation_line is not None
                for item in self.constructor_initializations
            )
            or any(
                item.transition_kind != "clear-dominated-field-mutation"
                or item.invalidation_line is None
                or item.invalidation_line >= item.source_line
                for item in self.invalidating_mutations
            )
            or not self.cache_binding_capability
            or not self.invalidation_binding_capability
            or not self.cache_binding_semantic_sha256
            or not self.invalidation_binding_semantic_sha256
            or not self.source_spans
            or self.mutation_scope_kind
            != "function-runtime-owning-translation-unit"
            or self.semantic_sha256 != _digest(self.semantic_payload())
            or self.binding_sha256 != _digest(self.binding_payload())
        ):
            raise CallVersionCacheIRError(
                "CALL version-cache IR is incomplete or inconsistent"
            )


def _source_path(
    root: Path,
    source_file: str,
    source_index: SourceEffectIndex | None,
) -> Path:
    if source_index is not None:
        override = dict(source_index.source_override_paths).get(source_file)
        if override is not None:
            return Path(override)
    return root / source_file


def _line_text(
    root: Path,
    source_file: str,
    line: int,
    source_index: SourceEffectIndex | None = None,
) -> str:
    lines = _source_path(root, source_file, source_index).read_text(
        errors="surrogateescape"
    ).splitlines(keepends=True)
    if line <= 0 or line > len(lines):
        raise CallVersionCacheIRError(
            f"source line is outside {source_file}: {line}"
        )
    return lines[line - 1]


def _bound_span(
    root: Path,
    span: SourceSpan,
    source_index: SourceEffectIndex | None = None,
) -> BoundSourceSpan:
    lines = _source_path(root, span.source_file, source_index).read_text(
        errors="surrogateescape"
    ).splitlines(keepends=True)
    if (
        span.start_line <= 0
        or span.end_line < span.start_line
        or span.end_line > len(lines)
    ):
        raise CallVersionCacheIRError(
            f"invalid source span: {span.source_file}:"
            f"{span.start_line}-{span.end_line}"
        )
    text = "".join(lines[span.start_line - 1:span.end_line])
    return BoundSourceSpan(
        span.source_file,
        span.start_line,
        span.end_line,
        sha256(text.encode()).hexdigest(),
    )


def _binding(
    report: PythonFrameCallConstructionReport,
    capability: str,
) -> SourceEvidenceBinding:
    matches = tuple(
        item for item in report.source_effect_bindings
        if item.capability == capability
    )
    if len(matches) != 1:
        raise CallVersionCacheIRError(
            f"source capability is missing or ambiguous: {capability}"
        )
    binding = matches[0]
    if not binding.selected_source_spans:
        raise CallVersionCacheIRError(
            f"source capability lacks an exact selected span: {capability}"
        )
    return binding


def _macro_values(
    root: Path,
    source_index: SourceEffectIndex | None = None,
) -> tuple[int, int, int, tuple[SourceSpan, ...]]:
    wanted = (
        "FUNC_VERSION_UNSET",
        "FUNC_VERSION_CLEARED",
        "FUNC_VERSION_FIRST_VALID",
    )
    found: dict[str, tuple[int, SourceSpan]] = {}
    for path in sorted((root / "Include").rglob("*.h")):
        relative = str(path.relative_to(root))
        effective_path = _source_path(root, relative, source_index)
        for number, line in enumerate(
            effective_path.read_text(errors="surrogateescape").splitlines(),
            start=1,
        ):
            match = re.fullmatch(
                r"\s*#\s*define\s+(FUNC_VERSION_[A-Z_]+)\s+"
                r"([0-9]+)[uUlL]*\s*",
                line,
            )
            if match is None or match.group(1) not in wanted:
                continue
            name = match.group(1)
            if name in found:
                raise CallVersionCacheIRError(
                    f"duplicate function-version constant: {name}"
                )
            found[name] = (
                int(match.group(2)),
                SourceSpan(relative, number, number),
            )
    if set(found) != set(wanted):
        raise CallVersionCacheIRError(
            "function-version constants are incomplete"
        )
    return (
        found["FUNC_VERSION_UNSET"][0],
        found["FUNC_VERSION_CLEARED"][0],
        found["FUNC_VERSION_FIRST_VALID"][0],
        tuple(found[name][1] for name in wanted),
    )


def _field_from_expression(expression: str) -> str | None:
    matches = re.findall(r"->\s*([A-Za-z_]\w*)", expression)
    return matches[-1] if matches else None


_MUTATING_REFERENCE_MACROS = frozenset({
    "Py_XSETREF",
    "Py_SETREF",
    "Py_CLEAR",
    "Py_XDECREF_SET",
})


def _mutation_field(effect: SourceEffect) -> str | None:
    if effect.kind == "write":
        return _field_from_expression(effect.subject)
    if (
        effect.kind == "call"
        and effect.subject in _MUTATING_REFERENCE_MACROS
        and effect.arguments
    ):
        return _field_from_expression(effect.arguments[0])
    return None


def _same_path_prefix(before: SourceEffect, after: SourceEffect) -> bool:
    length = len(before.branch_conditions)
    return (
        before.branch_conditions
        == after.branch_conditions[:length]
        and before.branch_directions
        == after.branch_directions[:length]
    )


def _mutation_witness(
    root: Path,
    region: SourceEffectRegion,
    effect: SourceEffect,
    *,
    field: str,
    transition_kind: str,
    invalidation: SourceEffect | None,
    source_index: SourceEffectIndex | None = None,
) -> VersionFieldMutation:
    return VersionFieldMutation(
        field_role=field,
        transition_kind=transition_kind,
        source_file=region.span.source_file,
        source_region=region.provenance_name,
        source_line=effect.source_line,
        source_order=effect.ordinal,
        invalidation_line=(
            None if invalidation is None else invalidation.source_line
        ),
        branch_conditions=effect.branch_conditions,
        branch_directions=effect.branch_directions,
        source_sha256=sha256(
            _line_text(
                root,
                region.span.source_file,
                effect.source_line,
                source_index,
            )
            .encode()
        ).hexdigest(),
        region_semantic_sha256=region.semantic_hash,
    )


def derive_call_version_cache_ir(
    cpython_root: Path,
    rule: SpecializationRule,
    report: PythonFrameCallConstructionReport,
    construction_evidence: "ConstructionEvidence",
    *,
    source_index: SourceEffectIndex | None = None,
) -> CallVersionCacheIR:
    """Derive one fail-closed CALL version/cache transition model."""

    root = cpython_root.resolve()
    if (
        report.schema_version != CALL_FRAME_CONSTRUCTION_SCHEMA_VERSION
        or (report.cpython_version, report.commit)
        != (rule.source.cpython_version, rule.source.commit)
        or construction_evidence.evidence_kind
        != "python-function-version-frame-entry"
        or construction_evidence.variant_id == ""
        or construction_evidence.producer_consumer_protocol
        != "function-version-cache-writer-reader-join"
        or construction_evidence.stability_protocol
        != "function-version-invalidation+default-vectorcall"
    ):
        raise CallVersionCacheIRError(
            "CALL version-cache inputs do not describe one source revision"
        )
    matches = tuple(item for item in report.rules if item.target == rule.name)
    if len(matches) != 1:
        raise CallVersionCacheIRError(
            f"CALL version-cache component is ambiguous for {rule.name}"
        )
    component = matches[0]
    if (
        component.variant_id != construction_evidence.variant_id
        or component.cache_value != "version"
        or component.cache_field == ""
        or component.cache_size <= 0
    ):
        raise CallVersionCacheIRError(
            "CALL version-cache component changed"
        )
    cache_binding = _binding(report, component.cache_binding_capability)
    invalidation_binding = _binding(
        report, report.invalidation_binding_capability
    )
    selected_source = construction_evidence.guard_directed_source
    if selected_source is None:
        raise CallVersionCacheIRError(
            "CALL version-cache construction lacks source bindings"
        )
    selected_hashes = {
        binding.source_effect_semantic_hash
        for binding in (
            *selected_source.generic_bindings,
            *selected_source.context_bindings,
        )
    }
    if not {
        cache_binding.source_effect_semantic_hash,
        invalidation_binding.source_effect_semantic_hash,
    } <= selected_hashes:
        raise CallVersionCacheIRError(
            "CALL version-cache source projection drifted"
        )

    if source_index is None:
        session = analyze_cpython(root)
        source_index = SourceEffectIndex.build_all(
            root, session.analyzer.lexer
        )
    routes = source_index.installation_dataflow_routes(
        rule.name, max_call_depth=4
    )
    if len(routes) != 1:
        raise CallVersionCacheIRError(
            "CALL version-cache installer route is missing or ambiguous"
        )
    route = routes[0]
    stores = tuple(
        effect
        for effect in route.installer_region.effects
        if effect.ordinal < route.install_effect.ordinal
        and effect.kind == "call"
        and effect.atomic_contract_id == "atomic-store"
        and effect.field_kind == "cache-version"
        and len(effect.arguments) >= 2
    )
    if (
        len(stores) != 1
        or stores[0].arguments[1] != component.cache_value
        or _field_from_expression(stores[0].arguments[0])
        != component.cache_field
    ):
        raise CallVersionCacheIRError(
            "CALL installer no longer stores the selected version unchanged"
        )
    store = stores[0]
    installer_fields = tuple(sorted({
        field
        for effect in route.installer_region.effects
        if effect.ordinal < store.ordinal and effect.kind == "read"
        for field in (_field_from_expression(effect.subject),)
        if field is not None
        and effect.subject.lstrip().startswith("func ->")
        and field != component.cache_field
    }))
    if not installer_fields:
        raise CallVersionCacheIRError(
            "CALL installer-observed function fields are unresolved"
        )

    actions = tuple(
        source_index.action_graph(rule.name, max_call_depth=3)
        for _ in (0,)
    )
    _action, action_regions, _edges = actions[0]
    version_guards = tuple(
        effect
        for region in action_regions
        for effect in region.effects
        if (
            effect.kind == "branch"
            or (
                effect.kind == "call"
                and effect.atomic_contract_id == "guard-control-exit"
            )
        )
        and re.search(
            rf"->\s*{re.escape(component.cache_field)}\s*!=\s*"
            rf"{re.escape(component.cache_field)}\b",
            (
                effect.value
                if effect.kind == "branch"
                else " ".join(effect.arguments)
            ),
        )
    )
    if len(version_guards) != 1:
        raise CallVersionCacheIRError(
            "CALL live-version equality guard is missing or ambiguous"
        )

    unset, cleared, first_valid, constant_spans = _macro_values(
        root, source_index
    )
    mutation_file = invalidation_binding.source_spans[0].source_file
    mutation_regions = tuple(
        region for region in source_index.regions
        if region.span.source_file == mutation_file
    )
    constructors: list[VersionFieldMutation] = []
    mutations: list[VersionFieldMutation] = []
    unresolved: list[tuple[str, int, str]] = []
    for region in mutation_regions:
        unset_writes = tuple(
            effect
            for effect in region.effects
            if effect.kind == "write"
            and _field_from_expression(effect.subject)
            == component.cache_field
            and "FUNC_VERSION_UNSET" in effect.value
        )
        for effect in region.effects:
            field = _mutation_field(effect)
            if field not in installer_fields:
                continue
            later_unset = tuple(
                item for item in unset_writes
                if item.ordinal > effect.ordinal
                and _same_path_prefix(effect, item)
            )
            if later_unset:
                constructors.append(_mutation_witness(
                    root,
                    region,
                    effect,
                    field=field,
                    transition_kind="constructor-before-version-unset",
                    invalidation=None,
                    source_index=source_index,
                ))
                continue
            clear_calls = tuple(
                item
                for item in region.effects
                if item.kind == "call"
                and item.ordinal < effect.ordinal
                and (
                    "ClearVersion" in item.subject
                    or "clear_version" in item.subject
                )
                and _same_path_prefix(item, effect)
            )
            if len(clear_calls) == 1:
                mutations.append(_mutation_witness(
                    root,
                    region,
                    effect,
                    field=field,
                    transition_kind="clear-dominated-field-mutation",
                    invalidation=clear_calls[0],
                    source_index=source_index,
                ))
                continue
            unresolved.append((
                region.provenance_name,
                effect.source_line,
                field,
            ))
    if unresolved:
        raise CallVersionCacheIRError(
            "installer-observed function mutation lacks constructor/clear "
            f"classification: {unresolved}"
        )
    if (
        {item.field_role for item in constructors} != set(installer_fields)
        or {item.field_role for item in mutations} != set(installer_fields)
    ):
        raise CallVersionCacheIRError(
            "CALL field mutation coverage is incomplete"
        )

    spans = tuple(dict.fromkeys((
        *(_bound_span(root, span, source_index)
          for span in cache_binding.selected_source_spans),
        *(_bound_span(root, span, source_index)
          for span in invalidation_binding.selected_source_spans),
        *(_bound_span(root, span, source_index) for span in constant_spans),
        *(
            BoundSourceSpan(
                item.source_file,
                item.source_line,
                item.source_line,
                item.source_sha256,
            )
            for item in (*constructors, *mutations)
        ),
    )))
    ir = CallVersionCacheIR(
        schema_version=CALL_VERSION_CACHE_IR_SCHEMA_VERSION,
        grammar_id=CALL_VERSION_CACHE_GRAMMAR_ID,
        opcode=rule.name,
        variant_id=component.variant_id,
        cache_field_role=component.cache_field,
        cache_offset=component.cache_offset,
        cache_size=component.cache_size,
        cache_total_size=report.cache_size,
        cached_value_role=component.cache_value,
        live_version_field_role=component.cache_field,
        installer_observed_field_roles=installer_fields,
        version_unset=unset,
        version_cleared=cleared,
        version_first_valid=first_valid,
        constructor_initializations=tuple(sorted(
            constructors,
            key=lambda item: (
                item.field_role,
                item.region_semantic_sha256,
                item.source_order,
            ),
        )),
        invalidating_mutations=tuple(sorted(
            mutations,
            key=lambda item: (
                item.field_role,
                item.region_semantic_sha256,
                item.source_order,
            ),
        )),
        cache_binding_capability=cache_binding.capability,
        invalidation_binding_capability=invalidation_binding.capability,
        cache_binding_semantic_sha256=(
            cache_binding.source_effect_semantic_hash
        ),
        invalidation_binding_semantic_sha256=(
            invalidation_binding.source_effect_semantic_hash
        ),
        source_spans=spans,
        mutation_scope_kind="function-runtime-owning-translation-unit",
        semantic_sha256="",
        binding_sha256="",
    ).with_identity()
    ir.validate()
    return ir
