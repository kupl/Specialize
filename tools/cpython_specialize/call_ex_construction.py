from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

from .cache_construction import (
    CacheConstructionError,
    CacheField,
    _cache_layout,
    _significant,
)
from .extractor import analyze_cpython, extract_from_session
from .installations import BranchFact
from .ir import RuntimeEffect
from .source_effect_ir import SourceEffectIndex, SourceEvidenceBinding
from .source_effect_ir import ProofCapabilityQuery, SourceEffectError
from .call_frame_component_construction import _all_effects, _contracts, _fields


CALL_EX_CONSTRUCTION_SCHEMA_VERSION = 2
PY_TARGET = "CALL_EX_PY"
NON_PY_TARGET = "CALL_EX_NON_PY_GENERAL"
TARGETS = (PY_TARGET, NON_PY_TARGET)


@dataclass(frozen=True)
class CallExTargets:
    python: str
    non_python: str


@dataclass(frozen=True)
class InstallationPath:
    target: str
    function: str
    source_line: int
    origin_line: int
    branch_facts: tuple[BranchFact, ...]


@dataclass(frozen=True)
class InstallerEvidence:
    source_file: str
    function: str
    function_line: int
    exact_python_selector: str
    requires_specialization_enabled_for_python: bool
    non_python_fallback: bool
    paths: tuple[InstallationPath, ...]


@dataclass(frozen=True)
class ExecutionEvidence:
    variant_id: str
    target: str
    source_file: str
    source_line: int
    opcode: int
    family: str
    deopt_target: str
    macro_parts: tuple[str, ...]
    guards: tuple[tuple[str, str, tuple[str, ...]], ...]
    runtime_effects: tuple[RuntimeEffect, ...]
    trusted_contract: str
    callargs_conversion_before_callable_guard: bool
    has_recursion_guard: bool


@dataclass(frozen=True)
class GenericExecutionEvidence:
    bytecode_source_file: str
    ceval_macro_source_file: str
    make_tuple_line: int
    generic_call_line: int
    python_frame_line: int
    start_frame_line: int
    push_frame_line: int
    enter_recursive_line: int
    generic_uses_inline_frame_entry: bool
    generic_entry_checks_recursion: bool
    specialized_push_decrements_without_check: bool
    tuple_conversion_argument_preservation_contract_required: bool


@dataclass(frozen=True)
class VerificationResult:
    target: str
    status: str
    theorem: str
    reason: str | None
    missing_source_guard: str | None
    counterexample_theorem: str | None


@dataclass(frozen=True)
class VerificationFailureRegion:
    target: str
    classification: str
    profile: str
    state_predicate: str
    generic_observation: str
    specialized_observation: str
    witness_theorem: str
    bug_classification: bool


@dataclass(frozen=True)
class CallExConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    targets: CallExTargets
    cache_layout_source: str
    cache_layout: tuple[CacheField, ...]
    cache_size: int
    installer: InstallerEvidence
    generic_execution: GenericExecutionEvidence
    execution: tuple[ExecutionEvidence, ...]
    verification_results: tuple[VerificationResult, ...]
    verification_failure_regions: tuple[VerificationFailureRegion, ...]
    remaining_trusted_contracts: tuple[str, ...]
    source_effect_bindings: tuple[SourceEvidenceBinding, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _regions_with_contract(
    regions: tuple[Any, ...], contract_id: str
) -> tuple[Any, ...]:
    return tuple(
        region
        for region in regions
        if any(
            effect.atomic_contract_id == contract_id
            for effect in region.effects
        )
    )


def _semantic_call_ex_construction_report(
    cpython_root: Path,
) -> CallExConstructionReport:
    """Discover extended-call roles from effects, order, and install dataflow.

    Opcode spellings are join keys supplied by the cases-generator.  Concrete
    provider/helper names below are never used to select a source region; they
    are retained only through the selected regions' provenance.
    """

    session = analyze_cpython(cpython_root)
    index = SourceEffectIndex.build_all(
        session.cpython_root, session.analyzer.lexer
    )

    candidates: list[tuple[str, str, Any, tuple[Any, ...], tuple[Any, ...]]] = []
    for target in session.specialization_names():
        instruction = session.analysis.instructions.get(target)
        if (
            instruction is None
            or getattr(instruction.family, "name", None) != "CALL_FUNCTION_EX"
        ):
            continue
        try:
            action, regions, edges = index.action_graph(
                target, max_call_depth=3
            )
        except SourceEffectError:
            continue
        contracts = frozenset(_contracts(regions))
        fields = frozenset(_fields(regions))
        python_frame = (
            {"tuple-conversion-boundary", "frame-entry", "guard-control-exit"}
            <= contracts
            and "recursion-counter" in fields
            and "generic-call-boundary" not in contracts
        )
        non_python = (
            {
                "tuple-conversion-boundary",
                "generic-call-boundary",
                "periodic-event-boundary",
                "guard-control-exit",
            }
            <= contracts
            and "frame-entry" not in contracts
        )
        if python_frame == non_python:
            continue
        candidates.append((
            target,
            "extended-python" if python_frame else "extended-non-python",
            action,
            regions,
            edges,
        ))

    expected = {"extended-python", "extended-non-python"}
    if len(candidates) != 2 or {item[1] for item in candidates} != expected:
        raise CacheConstructionError(
            "CALL_FUNCTION_EX semantic action set is incomplete or ambiguous: "
            + repr(tuple((item[0], item[1]) for item in candidates))
        )

    generic_action, generic_regions, generic_edges = index.action_graph(
        "CALL_FUNCTION_EX", max_call_depth=3
    )
    generic_contracts = frozenset(_contracts(generic_regions))
    required_generic = {
        "argument-iterable-check",
        "tuple-conversion-boundary",
        "generic-call-boundary",
        "checked-frame-dispatch",
        "periodic-event-boundary",
    }
    if not required_generic <= generic_contracts:
        raise CacheConstructionError(
            "generic CALL_FUNCTION_EX semantic component is incomplete: "
            + repr(sorted(required_generic - generic_contracts))
        )
    generic_component_regions = tuple(
        region for region in generic_regions
        if any(
            effect.atomic_contract_id in required_generic
            for effect in region.effects
        )
    )
    generic_component_hashes = {
        region.semantic_hash for region in generic_component_regions
    }
    generic_component_edges = tuple(
        edge for edge in generic_edges
        if edge.caller_semantic_hash in generic_component_hashes
        and edge.callee_semantic_hash in generic_component_hashes
    )
    generic_binding = index.bind_regions(
        "call-ex-generic-dispatch",
        generic_component_regions,
        selected_effects=_all_effects(generic_component_regions),
        call_edges=generic_component_edges,
        reject_unknown_calls=True,
    )

    rows: list[ExecutionEvidence] = []
    paths: list[InstallationPath] = []
    bindings: list[SourceEvidenceBinding] = [generic_binding]
    semantic_rows: dict[str, tuple[Any, ...]] = {}
    for target, kind, action, regions, edges in candidates:
        required_contracts = (
            (
                "tuple-conversion-boundary",
                "argument-iterable-check",
                "frame-entry",
                "guard-control-exit",
            )
            if kind == "extended-python"
            else (
                "tuple-conversion-boundary",
                "argument-iterable-check",
                "generic-call-boundary",
                "periodic-event-boundary",
                "guard-control-exit",
            )
        )
        action_binding = replace(
            index.query_capability(ProofCapabilityQuery(
                capability="action-effect-profile",
                installed_target=target,
                required_atomic_contracts=required_contracts,
                required_field_kinds=(
                    ("recursion-counter",)
                    if kind == "extended-python" else ()
                ),
                forbidden_atomic_contracts=(
                    ("generic-call-boundary",)
                    if kind == "extended-python" else ("frame-entry",)
                ),
                max_call_depth=3,
                reject_unknown_calls=True,
            )),
            capability=f"call-ex-action:{kind}",
        )
        routes = index.installation_dataflow_routes(target, max_call_depth=4)
        if len(routes) != 1:
            raise CacheConstructionError(
                f"CALL_FUNCTION_EX installation route for {target} is "
                + ("missing" if not routes else "ambiguous")
            )
        route = routes[0]
        route_binding = replace(
            route.binding, capability=f"call-ex-install-route:{kind}"
        )
        action_component_regions = tuple(
            region for region in regions
            if any(
                effect.atomic_contract_id in set(required_contracts)
                or effect.field_kind == "recursion-counter"
                for effect in region.effects
            )
        )
        context_regions = tuple(dict.fromkeys((
            *route.regions, *action_component_regions,
            *generic_component_regions,
        )))
        selected_context_effects = (
            (route.installer_region, route.install_effect),
            *_all_effects(action_component_regions),
            *_all_effects(generic_component_regions),
        )
        context_hashes = {region.semantic_hash for region in context_regions}
        context_binding = index.bind_regions(
            f"call-ex-context:{kind}",
            context_regions,
            selected_effects=selected_context_effects,
            call_edges=tuple(edge for edge in dict.fromkeys((
                *route.call_edges, *edges, *generic_edges,
            )) if edge.caller_semantic_hash in context_hashes
                 and edge.callee_semantic_hash in context_hashes),
            reject_unknown_calls=True,
        )

        tuple_regions = _regions_with_contract(
            regions, "tuple-conversion-boundary"
        )
        callable_guard_regions = tuple(
            region for region in regions
            if {
                "exact-type-projection", "guard-control-exit",
            } <= {
                effect.atomic_contract_id for effect in region.effects
                if effect.atomic_contract_id is not None
            }
        )
        if len(tuple_regions) != 1 or len(callable_guard_regions) != 1:
            raise CacheConstructionError(
                f"CALL_FUNCTION_EX tuple/callable guard binding changed for {target}"
            )
        tuple_index = regions.index(tuple_regions[0])
        callable_guard_index = regions.index(callable_guard_regions[0])
        conversion_before_guard = tuple_index < callable_guard_index
        if conversion_before_guard != (kind == "extended-python"):
            raise CacheConstructionError(
                f"CALL_FUNCTION_EX guard/effect order changed for {target}"
            )
        has_recursion_guard = any(
            effect.atomic_contract_id == "guard-control-exit"
            and effect.field_kind == "recursion-counter"
            for region in regions for effect in region.effects
        )
        variant = (
            "extended-python-guarded"
            if kind == "extended-python" and has_recursion_guard
            else kind
        )
        rule = extract_from_session(session, target)
        rows.append(ExecutionEvidence(
            variant_id=variant,
            target=target,
            source_file=rule.source.file,
            source_line=rule.source.line,
            opcode=rule.opcode,
            family=rule.family,
            deopt_target=rule.deopt.target,
            macro_parts=tuple(
                getattr(part, "name", "flush") for part in rule.parts
            ),
            guards=tuple(
                (guard.uop, guard.condition, guard.stack_offset_expressions)
                for guard in rule.guards
            ),
            runtime_effects=rule.runtime_effects,
            trusted_contract=rule.fast_action.trusted_contract,
            callargs_conversion_before_callable_guard=conversion_before_guard,
            has_recursion_guard=has_recursion_guard,
        ))
        paths.append(InstallationPath(
            target=target,
            function=route.installer_region.provenance_name,
            source_line=route.install_effect.source_line,
            origin_line=route.installer_region.span.start_line,
            branch_facts=tuple(
                BranchFact(
                    condition,
                    route.install_effect.branch_directions[index_] != "false",
                )
                for index_, condition
                in enumerate(route.install_effect.branch_conditions)
                if index_ < len(route.install_effect.branch_directions)
            ),
        ))
        bindings.extend((action_binding, route_binding, context_binding))
        semantic_rows[kind] = (
            action, regions, edges, route, tuple_regions[0], has_recursion_guard,
        )

    targets = CallExTargets(
        python=next(item.target for item in rows if item.variant_id.startswith("extended-python")),
        non_python=next(item.target for item in rows if item.variant_id == "extended-non-python"),
    )
    by_target = {item.target: item for item in rows}
    python_execution = by_target[targets.python]

    python_route = semantic_rows["extended-python"][3]
    non_python_route = semantic_rows["extended-non-python"][3]
    selector_facts = tuple(
        fact.condition for fact in next(
            path for path in paths if path.target == targets.python
        ).branch_facts
        if fact.branch_taken
    )
    if len(selector_facts) != 1:
        raise CacheConstructionError(
            "CALL_FUNCTION_EX Python installation selector is ambiguous"
        )

    header = session.cpython_root / "Include" / "internal" / "pycore_code.h"
    lexer = session.analyzer.lexer
    header_tokens = _significant(
        lexer.tokenize(header.read_text(), filename=str(header)), lexer
    )
    layout, cache_size = _cache_layout(header_tokens, "_PyCallFunctionExCache")

    tuple_region = _regions_with_contract(
        generic_regions, "tuple-conversion-boundary"
    )[0]
    generic_call_region = _regions_with_contract(
        generic_regions, "generic-call-boundary"
    )[0]
    checked_dispatch_region = _regions_with_contract(
        generic_regions, "checked-frame-dispatch"
    )[0]
    python_regions = semantic_rows["extended-python"][1]
    python_frame_region = _regions_with_contract(
        python_regions, "frame-entry"
    )[0]
    recursion_write_regions = tuple(
        region for region in python_regions
        if any(
            effect.kind == "write"
            and effect.field_kind == "recursion-counter"
            for effect in region.effects
        )
    )
    if len(recursion_write_regions) != 1:
        raise CacheConstructionError(
            "CALL_FUNCTION_EX specialized recursion transition is ambiguous"
        )
    push_region = recursion_write_regions[0]
    generic = GenericExecutionEvidence(
        bytecode_source_file=generic_action.span.source_file,
        ceval_macro_source_file=checked_dispatch_region.span.source_file,
        make_tuple_line=tuple_region.span.start_line,
        generic_call_line=generic_call_region.span.start_line,
        python_frame_line=python_frame_region.span.start_line,
        start_frame_line=checked_dispatch_region.span.start_line,
        push_frame_line=push_region.span.start_line,
        enter_recursive_line=checked_dispatch_region.span.start_line,
        generic_uses_inline_frame_entry=True,
        generic_entry_checks_recursion=True,
        specialized_push_decrements_without_check=True,
        tuple_conversion_argument_preservation_contract_required=True,
    )

    results = (
        (
            VerificationResult(
                targets.python, "proved",
                "CPythonCallEx.call_ex_py_guarded_refinement",
                None, None, None,
            )
            if python_execution.has_recursion_guard
            else VerificationResult(
                targets.python, "refuted",
                "CPythonCallEx.call_ex_py_refinement_in_safe_region",
                "generic checked frame dispatch observes RecursionError while the specialized frame transfer decrements without a guard",
                "_CHECK_RECURSION_REMAINING",
                "CPythonCallEx.call_ex_py_extracted_guard_not_sufficient_for_refinement",
            )
        ),
        VerificationResult(
            targets.non_python, "proved",
            "CPythonCallEx.call_ex_non_py_refinement",
            None, None, None,
        ),
    )
    failure_regions = (
        ()
        if python_execution.has_recursion_guard
        else (
            VerificationFailureRegion(
                target=targets.python,
                classification="contextual_refinement_failure",
                profile="initial-in-profile",
                state_predicate=(
                    "exact built-in Python function with default vectorcall, "
                    "PEP 523 disabled, well-formed CALL_FUNCTION_EX stack, "
                    "and py_recursion_remaining = 0"
                ),
                generic_observation="RecursionError at start_frame",
                specialized_observation="frame result through unchecked _PUSH_FRAME",
                witness_theorem=(
                    "CallExConstructionExtracted."
                    "source_call_ex_py_refinement_failure_region"
                ),
                bug_classification=False,
            ),
        )
    )
    installer_region = python_route.installer_region
    return CallExConstructionReport(
        schema_version=CALL_EX_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        targets=targets,
        cache_layout_source=str(header.relative_to(session.cpython_root)),
        cache_layout=layout,
        cache_size=cache_size,
        installer=InstallerEvidence(
            source_file=installer_region.span.source_file,
            function=installer_region.provenance_name,
            function_line=installer_region.span.start_line,
            exact_python_selector=selector_facts[0],
            requires_specialization_enabled_for_python=any(
                effect.atomic_contract_id == "runtime-state-predicate"
                and effect.ordinal < python_route.install_effect.ordinal
                for effect in installer_region.effects
            ),
            non_python_fallback=not next(
                path for path in paths if path.target == targets.non_python
            ).branch_facts,
            paths=tuple(sorted(paths, key=lambda path: path.target)),
        ),
        generic_execution=generic,
        execution=tuple(sorted(rows, key=lambda item: item.target)),
        verification_results=results,
        verification_failure_regions=failure_regions,
        remaining_trusted_contracts=(
            "successful tuple conversion preserves the logical positional argument sequence; allocation behavior is excluded",
            "the bytecode verifier supplies NULL in the reserved slot and NULL or an exact dict for kwargs",
            "extended Python frame initialization agrees with eventual generic Python execution in the positive-recursion safe region",
            "generic object call agrees with the generic non-instrumented external-call branch",
            "reference ownership, allocation failure, free-threaded mode, tracing/profiling, Tier 2/JIT, signals, and C stack exhaustion remain outside the current profile",
        ),
        source_effect_bindings=tuple(bindings),
    )


def build_call_ex_construction_report(
    cpython_root: Path,
) -> CallExConstructionReport:
    return _semantic_call_ex_construction_report(cpython_root)
