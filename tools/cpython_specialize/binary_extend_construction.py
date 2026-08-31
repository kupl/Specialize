from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
import re
from typing import Any

from .cache_construction import (
    CacheConstructionError,
    _function_body,
    _op_body,
    _render,
    _significant,
)
from .extractor import ExtractionError, analyze_cpython
from .source_effect_ir import SourceEffectIndex, SourceEvidenceBinding


BINARY_EXTEND_CONSTRUCTION_SCHEMA_VERSION = 4


@dataclass(frozen=True)
class DescriptorRow:
    source_line: int
    oparg: str
    guard: str
    action: str
    result_type: str
    result_unique: bool
    lhs_type: str
    rhs_type: str
    field_count: int

    def semantic_tuple(self) -> tuple[str, ...]:
        if self.field_count == 3:
            return (self.oparg, self.guard, self.action)
        return (
            self.oparg,
            self.guard,
            self.action,
            self.result_type,
            "1" if self.result_unique else "0",
            self.lhs_type,
            self.rhs_type,
        )


@dataclass(frozen=True)
class DescriptorSelectionEvidence:
    source_file: str
    function: str
    source_line: int
    iterates_static_table: bool
    matches_oparg_first: bool
    selects_guard_or_exact_types: bool
    selection_protocol: str
    writes_selected_descriptor: bool
    returns_success_only_after_write: bool
    returns_failure_after_scan: bool


@dataclass(frozen=True)
class InstallationEvidence:
    source_file: str
    function: str
    source_line: int
    selector_call: str
    specializes_before_cache_write: bool
    cache_field: str
    pointer_write: str


@dataclass(frozen=True)
class GenericStepEvidence:
    source_file: str
    op: str
    source_line: int
    dispatch_call: str
    error_primitive: str
    preserves_inputs_on_error: bool
    consumes_inputs_on_success: bool
    success_cleanup_protocol: str


@dataclass(frozen=True)
class GuardStepEvidence:
    source_file: str
    source_line: int
    cache_width: int
    checks_non_null_descriptor: bool
    invokes_guard_or_checks_exact_types: bool
    exits_on_mismatch: bool
    guard_protocol: str
    exit_primitive: str


@dataclass(frozen=True)
class ActionStepEvidence:
    source_file: str
    source_line: int
    cache_width: int
    calls_descriptor_action: bool
    error_primitive: str
    preserves_inputs_on_error: bool
    checks_result_type: bool
    checks_result_uniqueness: bool
    consumes_inputs_on_success: bool
    action_protocol: str


@dataclass(frozen=True)
class BinaryExtendConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    descriptor_source_file: str
    descriptor_table_line: int
    descriptor_rows: tuple[DescriptorRow, ...]
    descriptor_table_sha256: str
    descriptor_source_binding_sha256: str
    descriptor_layout_source_file: str
    descriptor_layout_line: int
    descriptor_layout_fields: tuple[str, ...]
    descriptor_layout_protocol: str
    selection: DescriptorSelectionEvidence
    installation: InstallationEvidence
    generic_step: GenericStepEvidence
    guard_step: GuardStepEvidence
    action_step: ActionStepEvidence
    remaining_trusted_contracts: tuple[str, ...]
    generic_binding_capability: str = ""
    relation_binding_capability: str = ""
    route_binding_capability: str = ""
    atomic_contract_ids: tuple[str, ...] = ()
    source_effect_bindings: tuple[SourceEvidenceBinding, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _require(body: str, fragment: str, owner: str) -> None:
    if fragment not in body:
        raise CacheConstructionError(f"{owner} source fragment changed: {fragment}")


def _line(text: str, fragment: str, owner: str) -> int:
    matches = [
        number
        for number, line in enumerate(text.splitlines(), 1)
        if fragment in line
    ]
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one {owner} line containing {fragment!r}, got {len(matches)}"
        )
    return matches[0]


def _descriptor_rows(text: str) -> tuple[int, tuple[DescriptorRow, ...], str]:
    table = re.search(
        r"static\s+_PyBinaryOpSpecializationDescr\s+"
        r"binaryop_extend_descrs\[\]\s*=\s*\{(.*?)\n\};",
        text,
        re.S,
    )
    if table is None:
        raise CacheConstructionError("binary descriptor table is missing")
    table_line = text.count("\n", 0, table.start()) + 1
    rows: list[DescriptorRow] = []
    for match in re.finditer(r"\{([^{}]+)\},", table.group(1)):
        fields = tuple(field.strip() for field in match.group(1).split(","))
        if len(fields) not in {3, 7}:
            raise CacheConstructionError(
                f"binary descriptor row has {len(fields)} fields, expected 3 or 7"
            )
        if len(fields) == 3:
            oparg, guard, action = fields
            result_type, unique, lhs_type, rhs_type = "NULL", "0", "NULL", "NULL"
        else:
            oparg, guard, action, result_type, unique, lhs_type, rhs_type = fields
        if (
            not oparg.startswith("NB_")
            or action == "NULL"
            or unique not in {"0", "1"}
            or (
                len(fields) == 3
                and guard == "NULL"
            )
            or (
                len(fields) == 7
                and guard == "NULL"
                and (lhs_type == "NULL" or rhs_type == "NULL")
            )
        ):
            raise CacheConstructionError(
                "binary descriptor row violates guard/action/type invariants: "
                + " | ".join(fields)
            )
        row_offset = table.start(1) + match.start()
        rows.append(
            DescriptorRow(
                source_line=text.count("\n", 0, row_offset) + 1,
                oparg=oparg,
                guard=guard,
                action=action,
                result_type=result_type,
                result_unique=unique == "1",
                lhs_type=lhs_type,
                rhs_type=rhs_type,
                field_count=len(fields),
            )
        )
    if not rows:
        raise CacheConstructionError("binary descriptor table is empty")
    if len({row.field_count for row in rows}) != 1:
        raise CacheConstructionError("binary descriptor table mixes layout protocols")
    digest = descriptor_table_sha256(tuple(rows))
    return table_line, tuple(rows), digest


def descriptor_table_sha256(rows: tuple[DescriptorRow, ...]) -> str:
    payload = json.dumps(
        [row.semantic_tuple() for row in rows],
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode()).hexdigest()


def descriptor_source_binding_sha256(
    table_sha256: str, binding: SourceEvidenceBinding
) -> str:
    """Bind the parsed descriptor rows to the SourceEffect relation slice."""

    payload = {
        "schema_version": 1,
        "descriptor_table_sha256": table_sha256,
        "capability": binding.capability,
        "source_effect_semantic_hash": binding.source_effect_semantic_hash,
        "atomic_contract_hash": binding.atomic_contract_hash,
        "source_content_hash": binding.source_content_hash,
        "interprocedural_binding_hash": binding.interprocedural_binding_hash,
    }
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def build_binary_extend_construction_report(
    cpython_root: Path,
) -> BinaryExtendConstructionReport:
    session = analyze_cpython(cpython_root)
    paths = {
        "bytecodes": session.cpython_root / "Python" / "bytecodes.c",
        "specialize": session.cpython_root / "Python" / "specialize.c",
        "layout": session.cpython_root / "Include" / "internal" / "pycore_code.h",
    }
    for path in paths.values():
        if not path.is_file():
            raise ExtractionError(f"missing binary-extend source: {path}")
    texts = {name: path.read_text() for name, path in paths.items()}
    lexer = session.analyzer.lexer

    def tokens(name: str) -> list[Any]:
        return _significant(
            lexer.tokenize(texts[name], filename=str(paths[name])), lexer
        )

    bytecode_tokens = tokens("bytecodes")
    specialize_tokens = tokens("specialize")
    table_line, rows, table_digest = _descriptor_rows(texts["specialize"])

    selection_tokens = _function_body(
        specialize_tokens, "binary_op_extended_specialization"
    )
    selection_body = _render(selection_tokens)
    layout_protocol = (
        "guard-only-three-field"
        if rows[0].field_count == 3
        else "guard-or-exact-types-seven-field"
    )
    common_selection_fragments = (
        "sizeof ( binaryop_extend_descrs ) / sizeof ( _PyBinaryOpSpecializationDescr )",
        "d -> guard ( lhs , rhs )",
        "* descr = d ; return 1",
        "return 0",
    )
    selection_fragments = (
        common_selection_fragments
        + (
            "d -> oparg == oparg && d -> guard ( lhs , rhs )",
        )
        if layout_protocol == "guard-only-three-field"
        else common_selection_fragments
        + (
            "d -> oparg != oparg",
            "d -> guard != NULL",
            "Py_TYPE ( lhs ) == d -> lhs_type && Py_TYPE ( rhs ) == d -> rhs_type",
        )
    )
    for fragment in selection_fragments:
        _require(selection_body, fragment, "binary_op_extended_specialization")
    if layout_protocol == "guard-only-three-field":
        if not (
            selection_body.index("d -> oparg == oparg")
            < selection_body.index("d -> guard ( lhs , rhs )")
            < selection_body.index("* descr = d ; return 1")
            < selection_body.rindex("return 0")
        ):
            raise CacheConstructionError("binary descriptor selection order changed")
    elif not (
        selection_body.index("d -> oparg != oparg")
        < selection_body.index("d -> guard != NULL")
        < selection_body.index("* descr = d ; return 1")
        < selection_body.rindex("return 0")
    ):
        raise CacheConstructionError("binary descriptor selection order changed")

    install_tokens = _function_body(specialize_tokens, "_Py_Specialize_BinaryOp")
    install_body = _render(install_tokens)
    selector = "binary_op_extended_specialization ( lhs , rhs , oparg , & descr )"
    specialize = "specialize ( instr , BINARY_OP_EXTEND )"
    cache_write = "write_ptr ( cache -> external_cache , ( void * ) descr )"
    for fragment in (selector, specialize, cache_write):
        _require(install_body, fragment, "_Py_Specialize_BinaryOp")
    if not install_body.index(selector) < install_body.index(specialize) < install_body.index(cache_write):
        raise CacheConstructionError("binary descriptor installation order changed")

    generic_line, generic_tokens = _op_body(bytecode_tokens, "_BINARY_OP")
    generic_body = _render(generic_tokens)
    for fragment in (
        "_PyEval_BinaryOps [ oparg ] ( lhs_o , rhs_o )",
        "if ( res_o == NULL ) { ERROR_NO_POP ( ) ; }",
    ):
        _require(generic_body, fragment, "_BINARY_OP")
    generic_retained = "DEAD ( lhs ) ; DEAD ( rhs )" in generic_body
    generic_consuming = "DECREF_INPUTS ( )" in generic_body
    if generic_retained == generic_consuming:
        raise CacheConstructionError("generic binary cleanup protocol changed")

    guard_line, guard_tokens = _op_body(
        bytecode_tokens, "_GUARD_BINARY_OP_EXTEND"
    )
    guard_body = _render(guard_tokens)
    guard_fragments = (
        (
            "assert ( d && d -> guard )",
            "d -> guard ( left_o , right_o )",
            "DEOPT_IF ( ! res )",
        )
        if layout_protocol == "guard-only-three-field"
        else (
            "assert ( d != NULL )",
            "d -> guard != NULL",
            "d -> guard ( left_o , right_o )",
            "Py_TYPE ( left_o ) == d -> lhs_type && Py_TYPE ( right_o ) == d -> rhs_type",
            "EXIT_IF ( ! match )",
        )
    )
    for fragment in guard_fragments:
        _require(guard_body, fragment, "binary descriptor runtime guard")

    action_line, action_tokens = _op_body(bytecode_tokens, "_BINARY_OP_EXTEND")
    action_body = _render(action_tokens)
    action_fragments = (
        (
            "d -> action ( left_o , right_o )",
            "DECREF_INPUTS ( )",
            "ERROR_IF ( res_o == NULL )",
        )
        if layout_protocol == "guard-only-three-field"
        else (
            "d -> action ( left_o , right_o )",
            "if ( res_o == NULL ) { ERROR_NO_POP ( ) ; }",
            "d -> result_type == NULL || Py_TYPE ( res_o ) == d -> result_type",
            "! d -> result_unique || Py_REFCNT ( res_o ) == 1",
            "DEAD ( left ) ; DEAD ( right )",
        )
    )
    for fragment in action_fragments:
        _require(action_body, fragment, "binary descriptor action")

    layout_text = texts["layout"]
    layout_fields = (
        (
            "int oparg;",
            "binaryopguardfunc guard;",
            "binaryopactionfunc action;",
        )
        if layout_protocol == "guard-only-three-field"
        else (
            "int oparg;",
            "binaryopguardfunc guard;",
            "binaryopactionfunc action;",
            "PyTypeObject *result_type;",
            "int result_unique;",
            "PyTypeObject *lhs_type;",
            "PyTypeObject *rhs_type;",
        )
    )
    for field in layout_fields:
        _require(layout_text, field, "_PyBinaryOpSpecializationDescr layout")

    effect_index = SourceEffectIndex.build(
        session.cpython_root,
        lexer,
        (
            "Python/bytecodes.c",
            "Python/specialize.c",
            "Include/internal/pycore_code.h",
        ),
    )

    def one_region(name: str, kinds: set[str]):
        candidates = tuple(
            region
            for region in effect_index.regions
            if region.provenance_name == name
            and region.region_kind in kinds
        )
        semantic_classes = {region.semantic_hash for region in candidates}
        if len(semantic_classes) != 1:
            raise CacheConstructionError(
                f"binary-extend source region {name} is missing or ambiguous"
            )
        return sorted(
            candidates,
            key=lambda region: (
                region.span.source_file,
                region.span.start_line,
                region.source_hash,
            ),
        )[0]

    generic_region = one_region("_BINARY_OP", {"op"})
    generic_capability = "binary-extend-generic-dispatch"
    generic_binding = effect_index.bind_regions(
        generic_capability,
        (generic_region,),
        selected_effects=tuple(
            (generic_region, effect) for effect in generic_region.effects
        ),
        reject_unknown_calls=True,
    )

    descriptor_region = one_region(
        "binaryop_extend_descrs", {"initializer"}
    )
    selection_region = one_region(
        "binary_op_extended_specialization", {"function"}
    )
    _action_root, action_regions, action_edges = effect_index.action_graph(
        "BINARY_OP_EXTEND", max_call_depth=1
    )
    relation_regions = tuple(dict.fromkeys((
        descriptor_region,
        selection_region,
        *action_regions,
    )))
    relation_unknown = {
        effect.subject
        for region in relation_regions
        for effect in region.unknown_calls
    }
    guard_indirect_aliases = {"d -> guard", "guard"}
    action_indirect_aliases = {"d -> action", "action"}
    selected_guard_aliases = relation_unknown & guard_indirect_aliases
    selected_action_aliases = relation_unknown & action_indirect_aliases
    allowed_indirect = guard_indirect_aliases | action_indirect_aliases | {
        "_Py_IsImmortal",
        "rewind / -4",
        "rewind / - 4",
    }
    if (
        len(selected_guard_aliases) != 1
        or len(selected_action_aliases) != 1
        or not relation_unknown.issubset(allowed_indirect)
    ):
        raise CacheConstructionError(
            "binary descriptor relation frontier changed: "
            + repr(sorted(relation_unknown))
        )
    relation_capability = "binary-extend-descriptor-relation"
    relation_binding = effect_index.bind_regions(
        relation_capability,
        relation_regions,
        selected_effects=tuple(
            (region, effect)
            for region in relation_regions
            for effect in region.effects
        ),
        call_edges=action_edges,
        # SourceEffect retains one of two equivalent spellings for each of
        # the two descriptor-indirect calls.  Those guard/action calls are
        # exactly the descriptor-row agreement frontier checked above.
        reject_unknown_calls=False,
    )

    installer = effect_index.installing("BINARY_OP_EXTEND")
    route_effects = tuple(
        effect
        for effect in installer.effects
        if (
            effect.kind == "install"
            and effect.value == "BINARY_OP_EXTEND"
        )
        or (
            effect.kind == "call"
            and effect.atomic_contract_id == "inline-cache-pointer-write"
            and "external_cache" in " ".join(effect.arguments)
            and effect.arguments[-1] != "NULL"
        )
    )
    if len(route_effects) != 2:
        raise CacheConstructionError(
            "binary-extend install/cache-pointer route changed"
        )
    route_capability = "binary-extend-install-cache-route"
    route_binding = effect_index.bind_regions(
        route_capability,
        (installer,),
        selected_effects=tuple(
            (installer, effect) for effect in route_effects
        ),
        reject_unknown_calls=True,
    )
    atomic_contract_ids = tuple(sorted({
        effect.atomic_contract_id
        for region in (
            generic_region,
            *relation_regions,
            installer,
        )
        for effect in region.effects
        if effect.atomic_contract_id is not None
    } | {
        "descriptor-row-agreement-frontier",
        "descriptor-table-content-address",
    }))

    return BinaryExtendConstructionReport(
        schema_version=BINARY_EXTEND_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        descriptor_source_file="Python/specialize.c",
        descriptor_table_line=table_line,
        descriptor_rows=rows,
        descriptor_table_sha256=table_digest,
        descriptor_source_binding_sha256=descriptor_source_binding_sha256(
            table_digest, relation_binding
        ),
        descriptor_layout_source_file="Include/internal/pycore_code.h",
        descriptor_layout_line=_line(
            layout_text, "binaryopactionfunc action;", "descriptor layout"
        ) - 2,
        descriptor_layout_fields=layout_fields,
        descriptor_layout_protocol=layout_protocol,
        selection=DescriptorSelectionEvidence(
            source_file="Python/specialize.c",
            function="binary_op_extended_specialization",
            source_line=selection_tokens[0].line,
            iterates_static_table=True,
            matches_oparg_first=True,
            selects_guard_or_exact_types=(
                layout_protocol == "guard-or-exact-types-seven-field"
            ),
            selection_protocol=layout_protocol,
            writes_selected_descriptor=True,
            returns_success_only_after_write=True,
            returns_failure_after_scan=True,
        ),
        installation=InstallationEvidence(
            source_file="Python/specialize.c",
            function="_Py_Specialize_BinaryOp",
            source_line=_line(
                texts["specialize"],
                "specialize(instr, BINARY_OP_EXTEND)",
                "binary-extend installation",
            ),
            selector_call=selector,
            specializes_before_cache_write=True,
            cache_field="external_cache/4",
            pointer_write=cache_write,
        ),
        generic_step=GenericStepEvidence(
            source_file="Python/bytecodes.c",
            op="_BINARY_OP",
            source_line=generic_line,
            dispatch_call="_PyEval_BinaryOps[oparg](lhs_o, rhs_o)",
            error_primitive="ERROR_NO_POP",
            preserves_inputs_on_error=True,
            consumes_inputs_on_success=True,
            success_cleanup_protocol=(
                "retained-inputs+cleanup-uops"
                if generic_retained
                else "consuming-decref-inputs"
            ),
        ),
        guard_step=GuardStepEvidence(
            source_file="Python/bytecodes.c",
            source_line=guard_line,
            cache_width=4,
            checks_non_null_descriptor=True,
            invokes_guard_or_checks_exact_types=True,
            exits_on_mismatch=True,
            guard_protocol=layout_protocol,
            exit_primitive=(
                "DEOPT_IF"
                if layout_protocol == "guard-only-three-field"
                else "EXIT_IF"
            ),
        ),
        action_step=ActionStepEvidence(
            source_file="Python/bytecodes.c",
            source_line=action_line,
            cache_width=4,
            calls_descriptor_action=True,
            error_primitive=(
                "ERROR_IF"
                if layout_protocol == "guard-only-three-field"
                else "ERROR_NO_POP"
            ),
            preserves_inputs_on_error=(
                layout_protocol == "guard-or-exact-types-seven-field"
            ),
            checks_result_type=(
                layout_protocol == "guard-or-exact-types-seven-field"
            ),
            checks_result_uniqueness=(
                layout_protocol == "guard-or-exact-types-seven-field"
            ),
            consumes_inputs_on_success=True,
            action_protocol=layout_protocol,
        ),
        remaining_trusted_contracts=(
            (
                "for every row in the approved descriptor-table digest, the row action has the same Python-level completion as _PyEval_BinaryOps[oparg] whenever the row guard holds"
                if layout_protocol == "guard-only-three-field"
                else "for every row in the approved descriptor-table digest, the row action has the same Python-level completion as _PyEval_BinaryOps[oparg] whenever the row guard or exact-type predicate holds"
            ),
            "allocation failure, reference counting, free-threaded mode, monitoring, signals, and Tier 2/JIT are outside the selected profile",
        ),
        generic_binding_capability=generic_capability,
        relation_binding_capability=relation_capability,
        route_binding_capability=route_capability,
        atomic_contract_ids=atomic_contract_ids,
        source_effect_bindings=(
            generic_binding,
            relation_binding,
            route_binding,
        ),
    )
