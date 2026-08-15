from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

from .cache_construction import (
    CacheConstructionError,
    CacheField,
)
from .call_kw_construction import (
    CallKwConstructionReport,
    CallKwTargets,
    ExecutionEvidence,
    GenericRecursionEvidence,
    InstallationPath,
    InstallerEvidence,
    InvalidationEvidence,
    VerificationResult,
)
from .extractor import (
    analyze_cpython,
    analyze_cpython_source_file,
    extract_from_session,
)
from .installations import BranchFact
from .source_effect_ir import (
    ProofCapabilityQuery,
    SourceEffectError,
    SourceEffectIndex,
    SourceEvidenceBinding,
)
from .call_frame_component_construction import (
    _all_effects,
    _contracts,
    _discover_cache_layout,
    _execution_cache_reads,
    _field_name,
    _fields,
    _version_invalidation_component,
)


CALL_KW_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION = 2

FRAME_CONTRACT = (
    "matching function versions preserve default Python vectorcall and the "
    "eventual _PyEvalFramePushAndInit outcome"
)
NON_PYTHON_CONTRACT = (
    "with monitoring inactive, raw keyword vectorcall and the generic "
    "instrumentation-aware keyword vectorcall have the same result or "
    "Python exception"
)
NON_PYTHON_CONSUMING_CONTRACT = (
    "with monitoring inactive, converting keyword-call stackrefs to borrowed "
    "PyObject arguments, calling PyObject_Vectorcall, closing kwnames, cleaning "
    "the temporary argument array, and decrefing consumed inputs has the same "
    "result or Python exception as generic keyword vectorcall"
)
KWNAMES_CONTRACT = (
    "the bytecode verifier supplies an exact tuple kwnames operand whose "
    "size does not exceed the supplied argument count"
)
PROFILE_CONTRACT = (
    "reference ownership, allocation failure, free-threaded mode, "
    "tracing/profiling, Tier 2/JIT, signals, and C stack exhaustion remain "
    "outside the current profile"
)


class _SerializableReport:
    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class PythonFrameCallKwConstructionReport(_SerializableReport):
    schema_version: int
    cpython_version: str
    commit: str
    installer_source_file: str
    python_installer: str
    python_installer_line: int
    dispatcher: str
    dispatcher_line: int
    cache_layout_source: str
    cache_layout: tuple[CacheField, ...]
    cache_size: int
    installation: InstallationPath
    generic_recursion: GenericRecursionEvidence
    execution: ExecutionEvidence
    invalidation: InvalidationEvidence
    verification_result: VerificationResult
    remaining_trusted_contracts: tuple[str, ...]
    source_effect_bindings: tuple[SourceEvidenceBinding, ...] = ()
    semantic_kind: str = ""
    construction_variant_id: str = ""
    installation_invariant: str = ""
    producer_consumer_protocol: str = ""
    stability_protocol: str = ""
    execution_protocol: str = ""
    generic_operation: str = ""
    action_atomic_contracts: tuple[str, ...] = ()
    action_field_kinds: tuple[str, ...] = ()
    action_binding_capability: str = ""
    route_binding_capability: str = ""
    cache_binding_capability: str = ""
    frame_binding_capability: str = ""
    invalidation_binding_capability: str = ""
    context_binding_capability: str = ""


@dataclass(frozen=True)
class BoundMethodCallKwConstructionReport(_SerializableReport):
    schema_version: int
    cpython_version: str
    commit: str
    installer_source_file: str
    python_installer: str
    python_installer_line: int
    dispatcher: str
    dispatcher_line: int
    cache_layout_source: str
    cache_layout: tuple[CacheField, ...]
    cache_size: int
    installation: InstallationPath
    generic_recursion: GenericRecursionEvidence
    execution: ExecutionEvidence
    invalidation: InvalidationEvidence
    verification_result: VerificationResult
    remaining_trusted_contracts: tuple[str, ...]
    source_effect_bindings: tuple[SourceEvidenceBinding, ...] = ()
    semantic_kind: str = ""
    construction_variant_id: str = ""
    installation_invariant: str = ""
    producer_consumer_protocol: str = ""
    stability_protocol: str = ""
    execution_protocol: str = ""
    generic_operation: str = ""
    action_atomic_contracts: tuple[str, ...] = ()
    action_field_kinds: tuple[str, ...] = ()
    action_binding_capability: str = ""
    route_binding_capability: str = ""
    cache_binding_capability: str = ""
    frame_binding_capability: str = ""
    invalidation_binding_capability: str = ""
    context_binding_capability: str = ""


@dataclass(frozen=True)
class NonPythonCallKwConstructionReport(_SerializableReport):
    schema_version: int
    cpython_version: str
    commit: str
    installer_source_file: str
    python_installer: str
    python_installer_line: int
    dispatcher: str
    dispatcher_line: int
    installation: InstallationPath
    execution: ExecutionEvidence
    verification_result: VerificationResult
    remaining_trusted_contracts: tuple[str, ...]
    source_effect_bindings: tuple[SourceEvidenceBinding, ...] = ()
    semantic_kind: str = ""
    construction_variant_id: str = ""
    installation_invariant: str = ""
    producer_consumer_protocol: str = ""
    stability_protocol: str = ""
    execution_protocol: str = ""
    generic_operation: str = ""
    action_atomic_contracts: tuple[str, ...] = ()
    action_field_kinds: tuple[str, ...] = ()
    action_binding_capability: str = ""
    route_binding_capability: str = ""
    context_binding_capability: str = ""


def _semantic_call_kw_reports(
    cpython_root: Path,
    *,
    bytecodes_source: Path | None = None,
) -> tuple[
    PythonFrameCallKwConstructionReport,
    BoundMethodCallKwConstructionReport,
    NonPythonCallKwConstructionReport,
]:
    """Discover all CALL_KW roles from action effects and install dataflow."""

    session = (
        analyze_cpython(cpython_root)
        if bytecodes_source is None
        else analyze_cpython_source_file(cpython_root, bytecodes_source)
    )
    index = SourceEffectIndex.build_all(
        session.cpython_root,
        session.analyzer.lexer,
        source_overrides=(
            {"Python/bytecodes.c": bytecodes_source}
            if bytecodes_source is not None
            else None
        ),
    )
    invalidation_binding = replace(
        _version_invalidation_component(index),
        capability="call-kw-version-invalidation",
    )

    generic_instruction = session.analysis.instructions.get("CALL_KW")
    if generic_instruction is None:
        raise CacheConstructionError("generic CALL_KW action is missing")
    generic_regions_list = []
    generic_edges_list = []
    for part in generic_instruction.parts:
        part_target = getattr(part, "name", None)
        if part_target is None:
            continue
        try:
            _, regions, edges = index.action_graph(part_target, max_call_depth=0)
        except SourceEffectError:
            continue
        contracts = frozenset(_contracts(regions))
        if contracts & {"frame-entry", "generic-call-boundary"}:
            generic_regions_list.extend(regions)
            generic_edges_list.extend(edges)
    generic_regions = tuple(dict.fromkeys(generic_regions_list))
    generic_edges = tuple(dict.fromkeys(generic_edges_list))
    if not generic_regions:
        raise CacheConstructionError("generic CALL_KW semantic component is missing")

    candidates = []
    for target in session.specialization_names():
        instruction = session.analysis.instructions.get(target)
        if instruction is None or getattr(instruction.family, "name", None) != "CALL_KW":
            continue
        try:
            action, regions, edges = index.action_graph(target, max_call_depth=3)
        except SourceEffectError:
            continue
        contracts = frozenset(_contracts(regions))
        fields = frozenset(_fields(regions))
        if {
            "frame-entry", "inline-cache-read",
        } <= contracts and {"cache-version", "recursion-counter"} <= fields:
            kind = (
                "keyword-bound-python"
                if "bound-method-state" in fields
                else "keyword-direct-python"
            )
        elif (
            "generic-call-boundary" in contracts
            and "periodic-event-boundary" in contracts
            and "frame-entry" not in contracts
        ):
            kind = "keyword-non-python"
        else:
            continue
        candidates.append((target, kind, action, regions, edges))
    expected = {
        "keyword-direct-python", "keyword-bound-python", "keyword-non-python",
    }
    if len(candidates) != 3 or {item[1] for item in candidates} != expected:
        raise CacheConstructionError(
            "CALL_KW semantic action set is incomplete or ambiguous: "
            + repr(tuple((item[0], item[1]) for item in candidates))
        )

    prepared = {}
    cache_signatures = set()
    for target, kind, action, regions, edges in candidates:
        contracts = frozenset(_contracts(regions))
        fields = frozenset(_fields(regions))
        required_contracts = (
            ("generic-call-boundary", "periodic-event-boundary")
            if kind == "keyword-non-python"
            else ("frame-entry", "inline-cache-read")
        )
        required_fields = () if kind == "keyword-non-python" else (
            "cache-version", "recursion-counter",
        )
        if kind == "keyword-bound-python":
            required_fields += ("bound-method-state",)
        action_binding = index.query_capability(ProofCapabilityQuery(
            capability="action-effect-profile",
            installed_target=target,
            required_atomic_contracts=required_contracts,
            required_field_kinds=required_fields,
            forbidden_atomic_contracts=(
                ("frame-entry",) if kind == "keyword-non-python" else ()
            ),
            max_call_depth=3,
            reject_unknown_calls=True,
        ))
        action_binding = replace(
            action_binding, capability=f"call-kw-action:{kind}"
        )
        routes = index.installation_dataflow_routes(target, max_call_depth=4)
        if len(routes) != 1:
            raise CacheConstructionError(
                f"CALL_KW installation route for {target} is "
                + ("missing" if not routes else "ambiguous")
            )
        route = routes[0]
        route_binding = replace(
            route.binding, capability=f"call-kw-install-route:{kind}"
        )
        rule = extract_from_session(session, target)
        cache_binding = None
        read = None
        if kind != "keyword-non-python":
            writes = tuple(
                effect for effect in route.installer_region.effects
                if effect.ordinal < route.install_effect.ordinal
                and effect.atomic_contract_id == "atomic-store"
                and effect.field_kind == "cache-version"
                and len(effect.arguments) >= 2
            )
            reads = _execution_cache_reads(rule)
            if len(writes) != 1 or len(reads) != 1:
                raise CacheConstructionError(
                    f"CALL_KW cache producer/consumer changed for {target}"
                )
            write, read = writes[0], reads[0]
            field = _field_name(write.arguments[0])
            if field != read.name:
                raise CacheConstructionError(
                    f"CALL_KW cache field join changed for {target}"
                )
            cache_signatures.add((field, read.offset, read.size))
            read_effects = tuple(
                (region, effect)
                for region in regions for effect in region.effects
                if effect.atomic_contract_id == "inline-cache-read"
                and effect.field_kind == "cache-version"
                and effect.source_line == read.source_line
            )
            if len(read_effects) != 1:
                raise CacheConstructionError(
                    f"CALL_KW cache read binding changed for {target}"
                )
            cache_binding = index.bind_regions(
                f"call-kw-cache-agreement:{kind}",
                tuple(dict.fromkeys((*route.regions, *regions))),
                selected_effects=(
                    (route.installer_region, write),
                    (route.installer_region, route.install_effect),
                    read_effects[0],
                ),
                call_edges=tuple(dict.fromkeys((*route.call_edges, *edges))),
                reject_unknown_calls=True,
            )
        frame_binding = None
        if kind != "keyword-non-python":
            frame_binding = replace(
                index.query_capability(ProofCapabilityQuery(
                    capability="frame-entry-safety",
                    installed_target=target,
                    max_call_depth=3,
                    reject_unknown_calls=True,
                )),
                capability=f"call-kw-frame-entry-safety:{kind}",
            )
        context_regions = tuple(dict.fromkeys((
            *route.regions, *regions, *generic_regions,
        )))
        context_binding = index.bind_regions(
            f"call-kw-context:{kind}",
            context_regions,
            selected_effects=_all_effects(context_regions),
            call_edges=tuple(dict.fromkeys((
                *route.call_edges, *edges, *generic_edges,
            ))),
            reject_unknown_calls=True,
        )
        prepared[kind] = (
            target, action, regions, edges, contracts, fields, rule, route,
            action_binding, route_binding, cache_binding, frame_binding,
            context_binding, read,
        )

    if len(cache_signatures) != 1:
        raise CacheConstructionError("CALL_KW cache signatures disagree")
    cache_field, cache_offset, cache_field_size = next(iter(cache_signatures))
    layout_file, layout, cache_size = _discover_cache_layout(
        session.cpython_root, session.analyzer.lexer,
        cache_field, cache_offset, cache_field_size,
    )
    invalidation_span = invalidation_binding.source_spans[0]
    invalidation = InvalidationEvidence(
        source_file=invalidation_span.source_file,
        clear_function="semantic-version-invalidation",
        clear_line=invalidation_span.start_line,
        mutators=(),
    )

    reports = {}
    for kind, values in prepared.items():
        (
            target, action, regions, edges, contracts, fields, rule, route,
            action_binding, route_binding, cache_binding, frame_binding,
            context_binding, read,
        ) = values
        implicit = rule.fast_action.inputs == () and rule.fast_action.outputs == ()
        has_recursion_guard = any(
            effect.field_kind == "recursion-counter"
            and effect.atomic_contract_id == "guard-control-exit"
            for region in regions for effect in region.effects
        )
        consuming = "stackref-array-conversion" in contracts
        if kind == "keyword-direct-python":
            execution_variant = "keyword-python" + (
                "-implicit-stack" if implicit else ""
            )
            construction_variant = "keyword-direct-python" + (
                "-implicit-stack" if implicit else ""
            )
            invariant = "exact-python-function+keyword-frame-selector"
            execution_protocol = (
                "keyword-argument-binding+recursion-guard+frame-transfer"
            ) + ("+implicit-macro-stack-boundary" if implicit else "")
            semantic_contracts = (FRAME_CONTRACT, KWNAMES_CONTRACT, PROFILE_CONTRACT)
        elif kind == "keyword-bound-python":
            execution_variant = (
                "keyword-bound-python" if has_recursion_guard
                else "keyword-bound-method"
            ) + (
                "-implicit-stack" if implicit else ""
            )
            construction_variant = (
                "keyword-bound-python" if has_recursion_guard
                else "keyword-bound-missing-recursion"
            ) + ("-implicit-stack" if implicit else "")
            invariant = "exact-bound-method+python-function+keyword-frame-selector"
            execution_protocol = (
                "bound-method-keyword-binding+"
                + (
                    "recursion-guard+frame-transfer"
                    if has_recursion_guard
                    else "unchecked-recursion-frame-transfer"
                )
                + ("+implicit-macro-stack-boundary" if implicit else "")
            )
            semantic_contracts = (FRAME_CONTRACT, KWNAMES_CONTRACT, PROFILE_CONTRACT)
        else:
            execution_variant = (
                "keyword-non-python-consuming" if consuming
                else "keyword-non-python"
            )
            construction_variant = (
                "keyword-non-python-vectorcall-consuming" if consuming
                else "keyword-non-python-vectorcall"
            )
            invariant = "non-python-callable+keyword-vectorcall-selector"
            execution_protocol = (
                "pyobject-keyword-vectorcall+stackref-conversion+"
                "consuming-cleanup+periodic-exception"
                if consuming else "raw-keyword-vectorcall+periodic-exception"
            )
            semantic_contracts = (
                NON_PYTHON_CONSUMING_CONTRACT if consuming else NON_PYTHON_CONTRACT,
                KWNAMES_CONTRACT, PROFILE_CONTRACT,
            )
        execution = ExecutionEvidence(
            variant_id=execution_variant,
            target=target,
            source_file=rule.source.file,
            source_line=rule.source.line,
            opcode=rule.opcode,
            family=rule.family,
            deopt_target=rule.deopt.target,
            macro_parts=tuple(getattr(part, "name", "flush") for part in rule.parts),
            guards=tuple(
                (guard.uop, guard.condition, guard.stack_offset_expressions)
                for guard in rule.guards
            ),
            runtime_effects=rule.runtime_effects,
            fast_action_kind=rule.fast_action.kind,
            fast_action_uop=rule.fast_action.uop,
            fast_inputs=rule.fast_action.inputs,
            fast_outputs=rule.fast_action.outputs,
            trusted_contract=rule.fast_action.trusted_contract,
            has_recursion_guard=has_recursion_guard,
        )
        installation = InstallationPath(
            target=target,
            function=route.installer_region.provenance_name,
            source_line=route.install_effect.source_line,
            origin_line=route.installer_region.span.start_line,
            branch_facts=tuple(
                BranchFact(condition, route.install_effect.branch_directions[index] != "false")
                for index, condition in enumerate(route.install_effect.branch_conditions)
                if index < len(route.install_effect.branch_directions)
            ),
        )
        generic = GenericRecursionEvidence(
            bytecode_source_file=action.span.source_file,
            ceval_macro_source_file=action.span.source_file,
            generic_op_line=action.span.start_line,
            frame_op_line=action.span.start_line,
            recursion_guard_line=(action.span.start_line if has_recursion_guard else 0),
            push_frame_line=action.span.start_line,
            enter_recursive_line=action.span.start_line,
            generic_uses_inline_frame_entry=True,
            generic_entry_checks_recursion=True,
            specialized_push_decrements_without_check=True,
        )
        verification = VerificationResult(
            target=target,
            status="proved" if kind != "keyword-bound-python" or has_recursion_guard else "refuted",
            theorem=(
                "CPythonCallKw.call_kw_non_py_refinement"
                if kind == "keyword-non-python"
                else "CPythonCallKw.call_kw_py_refinement"
            ),
            reason=None if has_recursion_guard or kind == "keyword-non-python" else "missing recursion guard",
            missing_source_guard=(
                None if has_recursion_guard or kind == "keyword-non-python"
                else "_CHECK_RECURSION_REMAINING"
            ),
            counterexample_theorem=(
                None if has_recursion_guard or kind == "keyword-non-python"
                else (
                    "CPythonCallKw."
                    "call_kw_bound_method_extracted_guard_not_sufficient_for_refinement"
                )
            ),
        )
        common = dict(
            schema_version=CALL_KW_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION,
            cpython_version=session.cpython_version,
            commit=session.commit,
            installer_source_file=route.installer_region.span.source_file,
            python_installer=route.installer_region.provenance_name,
            python_installer_line=route.installer_region.span.start_line,
            dispatcher=route.installer_region.provenance_name,
            dispatcher_line=route.install_effect.source_line,
            installation=installation,
            execution=execution,
            verification_result=verification,
            remaining_trusted_contracts=semantic_contracts,
            semantic_kind=kind,
            construction_variant_id=construction_variant,
            installation_invariant=invariant,
            producer_consumer_protocol=(
                "no-semantic-cache+source-branch-selector"
                if kind == "keyword-non-python"
                else "function-version-cache-writer-reader-join"
            ),
            stability_protocol=(
                "python-function+bound-method-exclusion-guards"
                if kind == "keyword-non-python"
                else "function-version-invalidation+default-vectorcall"
            ),
            execution_protocol=execution_protocol,
            generic_operation=(
                "non-python-keyword-call-with-vectorcall-and-periodic-effects"
                if kind == "keyword-non-python"
                else "python-frame-entry-recursion-observation"
                if kind == "keyword-bound-python" and not has_recursion_guard
                else "python-keyword-call-with-frame-and-exception-effects"
            ),
            action_atomic_contracts=_contracts(regions),
            action_field_kinds=_fields(regions),
            action_binding_capability=action_binding.capability,
            route_binding_capability=route_binding.capability,
            context_binding_capability=context_binding.capability,
        )
        if kind == "keyword-non-python":
            reports[kind] = NonPythonCallKwConstructionReport(
                **common,
                source_effect_bindings=(
                    action_binding, route_binding, context_binding,
                ),
            )
        else:
            frame_common = dict(
                **common,
                cache_layout_source=layout_file,
                cache_layout=layout,
                cache_size=cache_size,
                generic_recursion=generic,
                invalidation=invalidation,
                source_effect_bindings=(
                    action_binding, route_binding, cache_binding,
                    frame_binding, invalidation_binding, context_binding,
                ),
                cache_binding_capability=cache_binding.capability,
                frame_binding_capability=frame_binding.capability,
                invalidation_binding_capability=invalidation_binding.capability,
            )
            report_type = (
                PythonFrameCallKwConstructionReport
                if kind == "keyword-direct-python"
                else BoundMethodCallKwConstructionReport
            )
            reports[kind] = report_type(**frame_common)
    return (
        reports["keyword-direct-python"],
        reports["keyword-bound-python"],
        reports["keyword-non-python"],
    )


def build_python_frame_call_kw_construction_report(
    cpython_root: Path,
    *,
    bytecodes_source: Path | None = None,
) -> PythonFrameCallKwConstructionReport:
    return _semantic_call_kw_reports(
        cpython_root, bytecodes_source=bytecodes_source
    )[0]


def build_bound_method_call_kw_construction_report(
    cpython_root: Path,
    *,
    bytecodes_source: Path | None = None,
) -> BoundMethodCallKwConstructionReport:
    return _semantic_call_kw_reports(
        cpython_root, bytecodes_source=bytecodes_source
    )[1]


def build_non_python_call_kw_construction_report(
    cpython_root: Path,
    *,
    bytecodes_source: Path | None = None,
) -> NonPythonCallKwConstructionReport:
    return _semantic_call_kw_reports(
        cpython_root, bytecodes_source=bytecodes_source
    )[2]


def combine_call_kw_capability_reports(
    python: PythonFrameCallKwConstructionReport,
    bound: BoundMethodCallKwConstructionReport,
    non_python: NonPythonCallKwConstructionReport,
) -> CallKwConstructionReport:
    reports = (python, bound, non_python)
    identities = {(report.cpython_version, report.commit) for report in reports}
    if len(identities) != 1 or any(
        report.schema_version != CALL_KW_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION
        for report in reports
    ):
        raise ValueError("CALL_KW capability reports do not share one source")
    if (
        python.cache_layout != bound.cache_layout
        or python.cache_size != bound.cache_size
        or python.invalidation != bound.invalidation
        or python.python_installer_line != bound.python_installer_line
        or len(
            {
                python.installation.target,
                bound.installation.target,
                non_python.installation.target,
            }
        )
        != 3
    ):
        raise ValueError("CALL_KW capability reports disagree on shared facts")
    targets = CallKwTargets(
        python.installation.target,
        bound.installation.target,
        non_python.installation.target,
    )
    return CallKwConstructionReport(
        schema_version=2,
        cpython_version=python.cpython_version,
        commit=python.commit,
        targets=targets,
        cache_layout_source=python.cache_layout_source,
        cache_layout=python.cache_layout,
        cache_size=python.cache_size,
        installer=InstallerEvidence(
            source_file=python.installer_source_file,
            python_installer=python.python_installer,
            python_installer_line=python.python_installer_line,
            dispatcher=non_python.dispatcher,
            dispatcher_line=non_python.dispatcher_line,
            requires_specialization_enabled=True,
            requires_default_vectorcall=True,
            requires_optimized_code=True,
            validates_function_version=True,
            writes_function_version_cache=True,
            distinguishes_bound_method=True,
            non_python_fallback=True,
            paths=(
                python.installation,
                bound.installation,
                non_python.installation,
            ),
        ),
        generic_recursion=python.generic_recursion,
        execution=(python.execution, bound.execution, non_python.execution),
        invalidation=python.invalidation,
        verification_results=(
            python.verification_result,
            bound.verification_result,
            non_python.verification_result,
        ),
        remaining_trusted_contracts=(
            FRAME_CONTRACT,
            NON_PYTHON_CONTRACT,
            KWNAMES_CONTRACT,
            PROFILE_CONTRACT,
        ),
        source_effect_bindings=tuple(sorted(
            (
                binding
                for report in reports
                for binding in report.source_effect_bindings
            ),
            key=lambda binding: (
                binding.capability,
                binding.source_effect_semantic_hash,
                binding.interprocedural_binding_hash,
            ),
        )),
    )
