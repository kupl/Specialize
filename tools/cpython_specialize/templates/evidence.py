from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from ..cache_construction import (
    CacheConstructionError,
    CacheConstructionReport,
    callable_construction_source_protocol,
)
from ..control_flow_construction import (
    CONTROL_FLOW_CONSTRUCTION_SCHEMA_VERSION,
    ControlFlowConstructionReport,
)
from ..call_construction import CallConstructionReport
from ..call_capability_construction import (
    CALL_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION,
    BuiltinFastCallConstructionReport,
    FixedPurposeOneArgCallConstructionReport,
    MethodDescriptorCallConstructionReport,
    NonPythonGeneralCallConstructionReport,
    OneArgBuiltinClassCallConstructionReport,
    PythonFrameCallConstructionReport,
)
from ..call_purpose_construction import (
    BUILTIN_CLASS as CALL_PURPOSE_BUILTIN_CLASS,
    CALL_PURPOSE_CONSTRUCTION_SCHEMA_VERSION,
    ISINSTANCE as CALL_PURPOSE_ISINSTANCE,
    LIST_APPEND as CALL_PURPOSE_LIST_APPEND,
    CallPurposeConstructionReport,
    generic_call_evidence_is_supported,
)
from ..final_rules_construction import FinalRulesReport
from ..call_alloc_init_construction import CallAllocInitConstructionReport
from ..call_ex_construction import CallExConstructionReport
from ..call_kw_construction import CallKwConstructionReport
from ..call_kw_capability_construction import (
    CALL_KW_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION,
    BoundMethodCallKwConstructionReport,
    NonPythonCallKwConstructionReport,
    PythonFrameCallKwConstructionReport,
)
from ..installations import InstallationReport
from ..extractor import ExtractionSession
from ..ir import SpecializationRule, UopPart
from ..load_global_construction import LoadGlobalConstructionReport
from ..load_class_construction import (
    LoadClassConstructionReport,
    load_class_source_protocol,
)
from ..load_method_construction import LoadMethodConstructionReport
from ..send_construction import (
    EXPECTED_PATHS as SEND_EXPECTED_PATHS,
    SEND_CONSTRUCTION_SCHEMA_VERSION,
    SendConstructionReport,
)
from ..get_iter_construction import (
    GET_ITER_CONSTRUCTION_SCHEMA_VERSION,
    GetIterConstructionReport,
)
from ..for_iter_construction import (
    EXPECTED_PATHS as FOR_ITER_EXPECTED_PATHS,
    FOR_ITER_CONSTRUCTION_SCHEMA_VERSION,
    ForIterConstructionReport,
)
from ..subscript_getitem_construction import SubscriptGetitemConstructionReport
from ..store_attr_construction import StoreAttrConstructionReport
from ..store_subscr_construction import (
    EXPECTED_PATHS as STORE_SUBSCR_EXPECTED_PATHS,
    STORE_SUBSCR_CONSTRUCTION_SCHEMA_VERSION,
    StoreSubscrConstructionReport,
)
from ..contains_op_construction import (
    CONTAINS_OP_CONSTRUCTION_SCHEMA_VERSION,
    EXPECTED_PATHS as CONTAINS_OP_EXPECTED_PATHS,
    ContainsOpConstructionReport,
)
from ..binary_extend_construction import (
    BINARY_EXTEND_CONSTRUCTION_SCHEMA_VERSION,
    BinaryExtendConstructionReport,
    descriptor_table_sha256,
)
from ..to_bool_construction import (
    TO_BOOL_CONSTRUCTION_SCHEMA_VERSION,
    ToBoolAlwaysTrueConstructionReport,
)
from ..load_super_attr_construction import (
    ATTR_TARGET as LOAD_SUPER_ATTR_ATTR_TARGET,
    EXPECTED_PATHS as LOAD_SUPER_ATTR_EXPECTED_PATHS,
    LOAD_SUPER_ATTR_CONSTRUCTION_SCHEMA_VERSION,
    METHOD_TARGET as LOAD_SUPER_ATTR_METHOD_TARGET,
    LoadSuperAttrConstructionReport,
)
from ..unicode_add_construction import (
    EXPECTED_PATHS as UNICODE_ADD_EXPECTED_PATHS,
    INPLACE_TARGET as UNICODE_ADD_INPLACE_TARGET,
    PLAIN_TARGET as UNICODE_ADD_PLAIN_TARGET,
    UNICODE_ADD_CONSTRUCTION_SCHEMA_VERSION,
    UnicodeAddConstructionReport,
)
from ..unpack_installation import UnpackInstallationReport
from ..version_invalidation import (
    TypeInvalidationReport,
    VersionInvalidationReport,
)
from ..versioned_property import (
    VersionedPropertyReport,
    versioned_property_source_protocol,
)


@dataclass(frozen=True)
class GenericOperationEvidence:
    operation: str
    switch_cases: tuple[str, ...]
    provenance: tuple[str, ...]


@dataclass(frozen=True)
class UnpackSequenceEvidence:
    container_kind: str
    arity_mode: str
    fixed_arity: int | None
    exact_type_predicate: str
    arity_gate: str
    provenance: tuple[str, ...]


@dataclass(frozen=True)
class TruthinessEvidence:
    value_domain: str
    selector_predicate: str
    installation_locations: tuple[str, ...]
    provenance: tuple[str, ...]


@dataclass(frozen=True)
class ComparisonEvidence:
    value_domain: str
    selector_invariant: str
    installation_locations: tuple[str, ...]
    provenance: tuple[str, ...]


@dataclass(frozen=True)
class SubscriptEvidence:
    variant_id: str
    installation_locations: tuple[str, ...]
    provenance: tuple[str, ...]


@dataclass(frozen=True)
class ConstructionEvidence:
    evidence_kind: str
    variant_id: str
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    installation_locations: tuple[str, ...]
    provenance: tuple[str, ...]
    remaining_contracts: tuple[str, ...]
    generic_operation: str | None = None
    semantic_digest: str | None = None
    failure_witness_theorem: str | None = None
    failure_state_predicate: str | None = None
    failure_generic_observation: str | None = None
    failure_specialized_observation: str | None = None
    bug_classification: bool | None = None


def load_const_construction_evidence(
    rule: SpecializationRule,
    session: ExtractionSession,
) -> ConstructionEvidence:
    """Recover the producer-side guard that installs a LOAD_CONST variant.

    The specialized instructions contain no runtime guard or deopt edge.  The
    relevant condition lives in generic LOAD_CONST, which reads the same
    constant and rewrites its opcode according to ``_Py_IsImmortal(obj)``.
    Target spellings are derived from the two structurally classified family
    members; no opcode-name table selects the semantic variant.
    """

    if (session.cpython_version, session.commit) != (
        rule.source.cpython_version,
        rule.source.commit,
    ):
        raise ValueError("LOAD_CONST construction revision mismatch")
    if rule.family != "LOAD_CONST" or rule.deopt.target != "LOAD_CONST":
        raise ValueError("LOAD_CONST construction bound to another family")
    try:
        generic = session.analysis.instructions[rule.family]
        specialized = session.analysis.instructions[rule.name]
    except KeyError as error:
        raise ValueError("LOAD_CONST generic/member instruction is missing") from error
    family = specialized.family
    if family is None or family.name != rule.family or len(family.members) != 2:
        raise ValueError("LOAD_CONST family membership changed")

    def direct_body(instruction: object) -> tuple[str, int]:
        parts = tuple(
            part
            for part in instruction.parts
            if isinstance(part, session.analyzer.Uop)
        )
        if len(parts) != 1 or len(instruction.parts) != 1:
            raise ValueError("LOAD_CONST instruction is no longer one direct uop")
        part = parts[0]
        return " ".join(token.text for token in part.body.tokens()), part.body.open.line

    def classify(body: str) -> str | None:
        has_lookup = "GETITEM ( FRAME_CO_CONSTS , oparg )" in body
        has_mortal = "PyStackRef_FromPyObjectNewMortal ( obj )" in body
        has_immortal = "PyStackRef_FromPyObjectImmortal ( obj )" in body
        has_assert = "assert ( _Py_IsImmortal ( obj ) )" in body
        if has_lookup and has_mortal and not has_immortal and not has_assert:
            return "mortal-stackref"
        if has_lookup and has_immortal and has_assert and not has_mortal:
            return "immortal-stackref"
        return None

    classified: dict[str, tuple[str, str, int]] = {}
    for member in family.members:
        body, line = direct_body(member)
        variant = classify(body)
        if variant is None or variant in classified:
            raise ValueError("LOAD_CONST member action structure is unknown/ambiguous")
        classified[variant] = (member.name, body, line)
    if set(classified) != {"immortal-stackref", "mortal-stackref"}:
        raise ValueError("LOAD_CONST mortal/immortal variants are incomplete")

    current = classify(rule.fast_action.body)
    if current is None or classified[current][0] != rule.name:
        raise ValueError("LOAD_CONST rule/action variant join changed")
    generic_body, generic_line = direct_body(generic)
    immortal_name = classified["immortal-stackref"][0]
    mortal_name = classified["mortal-stackref"][0]
    selection = (
        f"_Py_IsImmortal ( obj ) ? {immortal_name} : {mortal_name}"
    )
    required_generic_fragments = (
        "GETITEM ( FRAME_CO_CONSTS , oparg )",
        "PyStackRef_FromPyObjectNew ( obj )",
        f"this_instr -> op . code == {rule.family}",
        f"this_instr -> op . code = {selection}",
    )
    if any(fragment not in generic_body for fragment in required_generic_fragments):
        raise ValueError("LOAD_CONST generic self-rewrite protocol changed")

    payload = {
        "family": rule.family,
        "generic_body": generic_body,
        "members": {
            variant: {"body": body, "line": line}
            for variant, (_, body, line) in sorted(classified.items())
        },
        "selection": selection,
        "variant": current,
    }
    digest = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    constructor = (
        "PyStackRef_FromPyObjectImmortal"
        if current == "immortal-stackref"
        else "PyStackRef_FromPyObjectNewMortal"
    )
    member_line = classified[current][2]
    return ConstructionEvidence(
        evidence_kind="load-const-installation",
        variant_id=current,
        installation_invariant="same-const-slot+immortality-selected-variant",
        producer_consumer_protocol=(
            "generic-load+immortality-branch+opcode-self-rewrite"
        ),
        stability_protocol=(
            "code-constants-identity+immortality-stable-under-profile"
        ),
        execution_protocol=(
            "same-const-lookup+"
            + (
                "immortal-stackref-constructor"
                if current == "immortal-stackref"
                else "mortal-stackref-constructor"
            )
        ),
        installation_locations=(
            f"Python/bytecodes.c:{generic_line} (generic LOAD_CONST self-rewrite)",
            f"Python/bytecodes.c:{member_line} (selected direct action)",
        ),
        provenance=(
            f"Python/bytecodes.c:{generic_line}: same FRAME_CO_CONSTS[oparg] lookup",
            f"Python/bytecodes.c:{generic_line}: {selection}",
            f"Python/bytecodes.c:{member_line}: {constructor}(obj)",
        ),
        remaining_contracts=(
            "trusted:PyStackRef_FromPyObjectNew/value-observation",
            f"trusted:{constructor}/value-and-ownership-precondition",
        ),
        generic_operation="load-constant",
        semantic_digest=digest,
    )


def control_transfer_construction_evidence(
    rule: SpecializationRule,
    report: ControlFlowConstructionReport,
) -> ConstructionEvidence:
    """Bind JUMP/RESUME rules to installer, generic, and execution evidence.

    The concrete target spelling is only a cross-report join key.  The
    semantic variant is recovered from branch facts and typed action
    fragments, so a template never dispatches on an opcode name.
    """

    if report.schema_version != CONTROL_FLOW_CONSTRUCTION_SCHEMA_VERSION:
        raise ValueError("control-transfer construction schema changed")
    if (report.cpython_version, report.commit) != (
        rule.source.cpython_version,
        rule.source.commit,
    ):
        raise ValueError("control-transfer construction revision mismatch")
    if rule.family not in {"JUMP_BACKWARD", "RESUME"}:
        raise ValueError("control-transfer evidence bound to another family")
    if rule.deopt.target != rule.family:
        raise ValueError("control-transfer family/deopt target changed")

    executions = tuple(item for item in report.execution if item.target == rule.name)
    installations = tuple(
        item for item in report.installations if item.target == rule.name
    )
    if len(executions) != 1 or len(installations) != 1:
        raise ValueError(
            f"expected one control-transfer construction for {rule.name}, "
            f"got {len(executions)} execution/{len(installations)} installation"
        )
    execution = executions[0]
    installation = installations[0]
    parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    guards = tuple((guard.uop, guard.condition) for guard in rule.guards)
    if (
        execution.source_line != rule.source.line
        or execution.opcode != rule.opcode
        or execution.family != rule.family
        or execution.deopt_target != rule.deopt.target
        or execution.macro_parts != parts
        or execution.guards != guards
        or execution.runtime_effects != rule.runtime_effects
        or execution.trusted_contract != rule.fast_action.trusted_contract
    ):
        raise ValueError("control-transfer execution evidence changed")
    if tuple(item.name for item in report.generic_instructions) != (
        "JUMP_BACKWARD",
        "RESUME",
    ):
        raise ValueError("control-transfer generic evidence changed")
    if not (
        report.jit.checks_backoff_counter
        and report.jit.excludes_active_jit_tracing
        and report.jit.excludes_existing_executor
        and report.jit.calls_try_initialize_tracing
        and report.jit.enters_tracing_on_success
        and report.jit.restarts_or_advances_counter
    ):
        raise ValueError("control-transfer JIT evidence changed")
    if len(report.remaining_trusted_contracts) != 5:
        raise ValueError("control-transfer contract boundary changed")

    facts = tuple(
        (fact.condition, fact.branch_taken) for fact in installation.branch_facts
    )
    has_jump = "JUMPBY ( - oparg )" in rule.fast_action.body
    has_resume = "eval_breaker != version" in rule.fast_action.body
    has_jit = "_PyJit_TryInitializeTracing" in rule.fast_action.body
    candidates: list[tuple[str, str, str, str, str, tuple[int, ...], str]] = []
    if facts == (
        ("this_instr -> op . code == JUMP_BACKWARD", True),
        ("tstate -> interp -> jit", False),
    ) and has_jump and not has_resume and not has_jit:
        candidates.append((
            "backward-periodic-tier1",
            "generic-backward-opcode+interpreter-jit-disabled",
            "generic-backward-specializer+atomic-opcode-replacement",
            "verified-backward-offset+periodic-check-before-jump",
            "periodic-exception-then-negative-oparg-transfer",
            (0,),
            "backward-control-transfer",
        ))
    if facts == (
        ("this_instr -> op . code == JUMP_BACKWARD", True),
        ("tstate -> interp -> jit", True),
    ) and has_jump and not has_resume and has_jit:
        candidates.append((
            "backward-periodic-jit",
            "generic-backward-opcode+interpreter-jit-enabled",
            "generic-backward-specializer+atomic-opcode-replacement",
            "verified-backward-offset+periodic-check-before-jump",
            "periodic-exception+negative-oparg-transfer+guarded-tier2-entry",
            (0, 2, 3, 4),
            "backward-control-transfer",
        ))
    if facts == (
        ("tstate -> tracing == 0 && instr -> op . code == RESUME", True),
    ) and has_resume and not has_jump and not has_jit:
        candidates.append((
            "resume-maintenance-tier1",
            "untraced-resume+interpreter-jit-disabled-or-ineligible",
            "resume-specializer+direct-maintenance-check",
            "runtime-signal+eval-breaker-version+tlbc-revalidation",
            "three-way-deopt-or-observationally-silent-resume",
            (1, 4),
            "resume-maintenance-check",
        ))
    if facts == (
        ("tstate -> tracing == 0 && instr -> op . code == RESUME", True),
        ("tstate -> interp -> jit", True),
        (
            "co != NULL && PyCode_Check ( co ) && ( co -> co_flags & "
            "( CO_GENERATOR | CO_COROUTINE | CO_ASYNC_GENERATOR ) ) == 0",
            True,
        ),
    ) and has_resume and not has_jump and has_jit:
        candidates.append((
            "resume-maintenance-jit",
            "untraced-resume+interpreter-jit-enabled+non-generator-code",
            "resume-specializer+maintenance-check+jit-counter",
            "runtime-signal+eval-breaker-version+tlbc-revalidation",
            "three-way-deopt+observationally-silent-resume+guarded-tier2-entry",
            (1, 2, 3, 4),
            "resume-maintenance-check",
        ))
    if len(candidates) != 1:
        raise ValueError("control-transfer installer/action route is unknown")
    (
        variant,
        invariant,
        producer_consumer,
        stability,
        protocol,
        contract_indexes,
        generic_operation,
    ) = candidates[0]
    return ConstructionEvidence(
        evidence_kind="control-transfer-construction",
        variant_id=variant,
        installation_invariant=invariant,
        producer_consumer_protocol=producer_consumer,
        stability_protocol=stability,
        execution_protocol=protocol,
        installation_locations=(
            f"{installation.source_file}:{installation.source_line} "
            f"({installation.function})",
        ),
        provenance=(
            f"{installation.source_file}:{installation.source_line}:"
            f"{installation.function}:branch-facts",
            f"{report.bytecode_source_file}:{execution.source_line}:"
            "typed-control-action+guards+effects",
        ),
        remaining_contracts=tuple(
            report.remaining_trusted_contracts[index]
            for index in contract_indexes
        ),
        generic_operation=generic_operation,
    )


def send_construction_evidence(
    rule: SpecializationRule,
    report: SendConstructionReport,
) -> ConstructionEvidence:
    """Bind an extracted SEND action to the ordered source dispatch route."""

    if report.schema_version != SEND_CONSTRUCTION_SCHEMA_VERSION:
        raise ValueError("SEND construction schema changed")
    if (report.cpython_version, report.commit) != (
        rule.source.cpython_version,
        rule.source.commit,
    ):
        raise ValueError("SEND construction revision mismatch")
    if rule.family != "SEND" or rule.deopt.target != "SEND":
        raise ValueError("SEND evidence bound to another family")
    paths = tuple(
        path for path in report.installation_paths if path.target == rule.name
    )
    if len(paths) != 1:
        raise ValueError(
            f"expected one SEND construction for {rule.name}, got {len(paths)}"
        )
    path = paths[0]
    facts = tuple(
        (fact.condition, fact.branch_taken) for fact in path.branch_facts
    )
    if facts not in SEND_EXPECTED_PATHS.values():
        raise ValueError("SEND installer branch facts changed")
    generic = report.generic_send
    marker = report.marker_origin
    if (
        generic.op != "_SEND"
        or not generic.dispatches_inlined_frame
        or not generic.distinguishes_virtual_error_from_return
        or not generic.iter_send_is_virtual_else
        or not generic.distinguishes_send_error_from_return
        or marker.get_iter_function != "_PyEval_GetIter"
        or marker.await_codegen_function not in {
            "codegen_visit_expr",
            "codegen_visit_expr_impl",
        }
        or "PUSH_NULL" not in marker.await_sequence
    ):
        raise ValueError("SEND generic/marker evidence changed")
    if len(report.remaining_trusted_contracts) != 5:
        raise ValueError("SEND contract boundary changed")

    body = rule.fast_action.body
    candidates: list[tuple[str, str, str, str, str, int]] = []
    if facts == tuple(SEND_EXPECTED_PATHS["SEND_GEN"]) and "gen -> gi_iframe" in body:
        candidates.append((
            "generator-frame-entry",
            "exact-generator-or-coroutine-first-selector",
            "generic-send-generator-first+inlined-frame-dispatch",
            "runtime-no-pep523+exact-generator-or-coroutine+execution-claim",
            "generator-frame-push+exception-state-link+return-offset+recursion-accounting",
            2,
        ))
    if facts == tuple(SEND_EXPECTED_PATHS["SEND_VIRTUAL"]) and "_tp_iteritem ( iter_o , index )" in body:
        candidates.append((
            "virtual-indexed-send",
            "generator-selector-false+iteritem-slot-present",
            "tagged-get-iter-marker+generic-virtual-before-pyiter-send",
            "runtime-none-value+non-null-tagged-index+type-slot-stability",
            "iteritem-index-step+tagged-index-update+return-or-oparg-transfer",
            3,
        ))
    if facts == tuple(SEND_EXPECTED_PATHS["SEND_ASYNC_GEN"]) and "_PyAsyncGenASend_Send" in body:
        candidates.append((
            "async-generator-asend",
            "generator-selector-false+iteritem-slot-absent+exact-async-asend",
            "await-null-marker+generic-pyiter-send-fallback",
            "runtime-exact-async-asend+null-marker-protocol+type-stability",
            "async-send-helper+marker-forward+return-or-oparg-transfer",
            4,
        ))
    if len(candidates) != 1:
        raise ValueError("SEND installer/action route is unknown")
    variant, invariant, producer_consumer, stability, protocol, contract_index = candidates[0]
    return ConstructionEvidence(
        evidence_kind="ordered-send-construction",
        variant_id=variant,
        installation_invariant=invariant,
        producer_consumer_protocol=producer_consumer,
        stability_protocol=stability,
        execution_protocol=protocol,
        installation_locations=(
            f"{report.installation_source_file}:{path.source_line} "
            f"({report.installation_function})",
        ),
        provenance=(
            f"{report.installation_source_file}:{path.source_line}:"
            "ordered-selector-branch-facts",
            f"{rule.source.file}:{rule.source.line}:typed-send-action+guards+effects",
            f"{generic.source_file}:{generic.op_source_line}:generic-send-order",
            f"Python/codegen.c:{marker.await_case_line}:marker-origin",
        ),
        remaining_contracts=(
            report.remaining_trusted_contracts[0],
            report.remaining_trusted_contracts[1],
            report.remaining_trusted_contracts[contract_index],
        ),
        generic_operation="ordered-send-dispatch",
    )


def get_iter_construction_evidence(
    rule: SpecializationRule,
    report: GetIterConstructionReport,
) -> ConstructionEvidence:
    """Bind GET_ITER to the ordered virtual-before-self source protocol."""

    if report.schema_version != GET_ITER_CONSTRUCTION_SCHEMA_VERSION:
        raise ValueError("GET_ITER construction schema changed")
    if (report.cpython_version, report.commit) != (
        rule.source.cpython_version,
        rule.source.commit,
    ):
        raise ValueError("GET_ITER construction revision mismatch")
    if rule.family != "GET_ITER" or rule.deopt.target != "GET_ITER":
        raise ValueError("GET_ITER evidence bound to another family")

    paths = (report.virtual_installation, report.self_installation)
    matches = tuple(path for path in paths if path.target == rule.name)
    if len(matches) != 1:
        raise ValueError(
            f"expected one GET_ITER construction for {rule.name}, got {len(matches)}"
        )
    path = matches[0]
    facts = tuple(
        (fact.condition, fact.branch_taken) for fact in path.branch_facts
    )
    helper = report.generic_helper
    if (
        helper.source_file != "Python/ceval.c"
        or helper.function != "_PyEval_GetIter"
        or helper.virtual_branch.condition != "tp -> _tp_iteritem != NULL"
        or helper.virtual_branch.body
        != "* index_or_null = PyStackRef_TagInt ( 0 ) ; return iterable ;"
        or helper.virtual_branch.direct_return_expression != "iterable"
        or helper.self_branch.condition
        != "tp -> tp_iter == PyObject_SelfIter"
        or helper.self_branch.body != "return iterable ;"
        or helper.self_branch.direct_return_expression != "iterable"
        or not (
            helper.function_source_line
            < helper.virtual_branch.source_line
            < helper.null_assignment_line
            < helper.self_branch.source_line
        )
    ):
        raise ValueError("GET_ITER generic branch/marker evidence changed")
    if len(report.remaining_trusted_contracts) != 1:
        raise ValueError("GET_ITER contract boundary changed")

    body = rule.fast_action.body
    candidates: list[tuple[str, str, str, str, str]] = []
    if facts == (("tp -> _tp_iteritem != NULL", True),) and (
        "PyStackRef_TagInt ( 0 )" in body
    ):
        candidates.append((
            "virtual-iteritem-tagged-zero",
            "virtual-iteritem-first-selector",
            "generic-virtual-first+tagged-zero-marker",
            "runtime-iteritem-slot+type-slot-stability",
            "same-iterable+tagged-zero-marker",
        ))
    if facts == (
        ("tp -> _tp_iteritem != NULL", False),
        ("tp -> tp_iter == PyObject_SelfIter", True),
    ) and "PyStackRef_NULL" in body:
        candidates.append((
            "self-iterator-null-marker",
            "virtual-selector-false+self-iterator-selector-true",
            "generic-virtual-before-self+null-marker",
            "runtime-self-slot+source-negative-virtual-slot+type-slot-stability",
            "same-iterable+null-marker",
        ))
    if len(candidates) != 1:
        raise ValueError("GET_ITER installer/action route is unknown")
    variant, invariant, producer_consumer, stability, protocol = candidates[0]
    return ConstructionEvidence(
        evidence_kind="ordered-get-iter-construction",
        variant_id=variant,
        installation_invariant=invariant,
        producer_consumer_protocol=producer_consumer,
        stability_protocol=stability,
        execution_protocol=protocol,
        installation_locations=(
            f"{report.installation_source_file}:{path.source_line} "
            f"({report.installation_function})",
        ),
        provenance=(
            f"{report.installation_source_file}:{path.source_line}:"
            "ordered-selector-branch-facts",
            f"{rule.source.file}:{rule.source.line}:typed-get-iter-action+guard",
            f"{helper.source_file}:{helper.function_source_line}:"
            "generic-branch-order+marker",
        ),
        remaining_contracts=report.remaining_trusted_contracts,
        generic_operation="ordered-get-iter-dispatch",
    )


def for_iter_construction_evidence(
    rule: SpecializationRule,
    report: ForIterConstructionReport,
) -> ConstructionEvidence:
    """Bind FOR_ITER to installer order and GET_ITER's tagged marker."""

    if report.schema_version != FOR_ITER_CONSTRUCTION_SCHEMA_VERSION:
        raise ValueError("FOR_ITER construction schema changed")
    if (report.cpython_version, report.commit) != (
        rule.source.cpython_version,
        rule.source.commit,
    ):
        raise ValueError("FOR_ITER construction revision mismatch")
    if rule.family != "FOR_ITER" or rule.deopt.target != "FOR_ITER":
        raise ValueError("FOR_ITER evidence bound to another family")
    matches = tuple(
        path for path in report.installation_paths if path.target == rule.name
    )
    if len(matches) != 1:
        raise ValueError(
            f"expected one FOR_ITER construction for {rule.name}, got {len(matches)}"
        )
    path = matches[0]
    facts = tuple(
        (fact.condition, fact.branch_taken) for fact in path.branch_facts
    )
    if facts not in FOR_ITER_EXPECTED_PATHS.values():
        raise ValueError("FOR_ITER installer branch facts changed")
    helper = report.generic_next
    marker = report.marker_origin
    if (
        helper.source_file != "Python/ceval.c"
        or helper.function != "_PyForIter_VirtualIteratorNext"
        or helper.tagged_selector != "PyStackRef_IsTaggedInt ( index )"
        or helper.virtual_call
        != "Py_TYPE ( iter_o ) -> _tp_iteritem ( iter_o , i )"
        or not helper.updates_tagged_index
        or not helper.distinguishes_error_from_exhaustion
        or helper.tp_iternext_call
        != "( * Py_TYPE ( iter_o ) -> tp_iternext ) ( iter_o )"
        or not helper.clears_stop_iteration
        or marker.source_file != "Python/ceval.c"
        or marker.function != "_PyEval_GetIter"
        or marker.virtual_selector != "tp -> _tp_iteritem != NULL"
        or marker.tagged_zero_assignment
        != "* index_or_null = PyStackRef_TagInt ( 0 )"
    ):
        raise ValueError("FOR_ITER generic/marker protocol evidence changed")
    if len(report.remaining_trusted_contracts) != 5:
        raise ValueError("FOR_ITER contract boundary changed")

    body = rule.fast_action.body
    candidates: list[
        tuple[str, str, str, str, str, tuple[int, ...]]
    ] = []
    routes = (
        (
            "FOR_ITER_LIST", "PyList_GET_ITEM", "tagged-list-direct-step",
            "tagged-marker+iteritem-slot+exact-list-selector",
            "get-iter-tagged-marker+generic-virtual-next",
            "runtime-exact-list+tagged-index+gil-or-retry",
            "direct-list-item+index-update+exhaustion-transfer", (0, 1),
        ),
        (
            "FOR_ITER_TUPLE", "PyTuple_GET_ITEM", "tagged-tuple-direct-step",
            "tagged-marker+iteritem-slot+list-selector-false+exact-tuple-selector",
            "get-iter-tagged-marker+generic-virtual-next",
            "runtime-exact-tuple+tagged-index",
            "direct-tuple-item+index-update+exhaustion-transfer", (0, 1),
        ),
        (
            "FOR_ITER_RANGE", "PyLong_FromLong", "null-range-direct-step",
            "null-marker+exact-range-selector",
            "get-iter-null-marker+generic-tp-iternext",
            "runtime-exact-range+unique-reference-when-free-threaded",
            "direct-range-state-update+boxing+exhaustion-transfer", (0, 2, 4),
        ),
        (
            "FOR_ITER_GEN", "gen -> gi_iframe", "null-generator-frame-step",
            "null-marker+range-selector-false+exact-generator-selector+short-oparg",
            "get-iter-null-marker+generic-generator-tp-iternext",
            "runtime-no-pep523+exact-generator+execution-claim",
            "generator-frame-push+exception-link+return-offset+recursion-accounting",
            (0, 3),
        ),
        (
            "FOR_ITER_VIRTUAL", "_tp_iteritem ( iter_o , index )",
            "tagged-virtual-iteritem-step",
            "non-null-tagged-marker-fallback-selector",
            "get-iter-tagged-marker+generic-virtual-next",
            "runtime-non-null-marker+iteritem-slot-stability",
            "virtual-iteritem+index-update+error-or-exhaustion-transfer", (0,),
        ),
    )
    for (
        target, fragment, variant, invariant, producer_consumer, stability,
        protocol, contract_indexes,
    ) in routes:
        if facts == tuple(FOR_ITER_EXPECTED_PATHS[target]) and fragment in body:
            candidates.append((
                variant, invariant, producer_consumer, stability, protocol,
                contract_indexes,
            ))
    if len(candidates) != 1:
        raise ValueError("FOR_ITER installer/action route is unknown")
    (
        variant, invariant, producer_consumer, stability, protocol,
        contract_indexes,
    ) = candidates[0]
    return ConstructionEvidence(
        evidence_kind="ordered-for-iter-construction",
        variant_id=variant,
        installation_invariant=invariant,
        producer_consumer_protocol=producer_consumer,
        stability_protocol=stability,
        execution_protocol=protocol,
        installation_locations=(
            f"{report.installation_source_file}:{path.source_line} "
            f"({report.installation_function})",
        ),
        provenance=(
            f"{report.installation_source_file}:{path.source_line}:"
            "ordered-selector-branch-facts",
            f"{rule.source.file}:{rule.source.line}:typed-for-iter-action+guards+effects",
            f"{helper.source_file}:{helper.function_source_line}:"
            "tagged-or-null-generic-next",
            f"{marker.source_file}:{marker.virtual_branch_line}:"
            "tagged-marker-origin",
        ),
        remaining_contracts=tuple(
            report.remaining_trusted_contracts[index]
            for index in contract_indexes
        ),
        generic_operation="tagged-marker-iteration-dispatch",
    )


def store_subscr_construction_evidence(
    rule: SpecializationRule,
    report: StoreSubscrConstructionReport,
) -> ConstructionEvidence:
    """Bind STORE_SUBSCR selectors and direct mutations to PyObject_SetItem.

    The opcode spelling is only a join key between independently extracted
    reports.  The semantic route is selected from installer branch facts and
    typed action fragments, so an alpha-renamed rule follows the same template.
    """

    if report.schema_version != STORE_SUBSCR_CONSTRUCTION_SCHEMA_VERSION:
        raise ValueError("STORE_SUBSCR construction schema changed")
    if (report.cpython_version, report.commit) != (
        rule.source.cpython_version,
        rule.source.commit,
    ):
        raise ValueError("STORE_SUBSCR construction revision mismatch")
    if rule.family != "STORE_SUBSCR" or rule.deopt.target != "STORE_SUBSCR":
        raise ValueError("STORE_SUBSCR evidence bound to another family")

    matches = tuple(
        path for path in report.installation_paths if path.target == rule.name
    )
    if len(matches) != 1:
        raise ValueError(
            f"expected one STORE_SUBSCR construction for {rule.name}, "
            f"got {len(matches)}"
        )
    path = matches[0]
    facts = tuple(
        (fact.condition, fact.branch_taken) for fact in path.branch_facts
    )
    if facts not in STORE_SUBSCR_EXPECTED_PATHS.values():
        raise ValueError("STORE_SUBSCR installer branch facts changed")

    generic = report.generic_store
    if (
        generic.source_file != "Python/bytecodes.c"
        or generic.op != "_STORE_SUBSCR"
        or "PyObject_SetItem" not in generic.setitem_call
        or not generic.decref_precedes_error_check
        or not (
            generic.source_line
            < generic.setitem_line
            <= generic.decref_inputs_line
            <= generic.error_check_line
        )
    ):
        raise ValueError("generic STORE_SUBSCR observation/order changed")

    fast = report.fast_store
    if (
        fast.source_file != "Python/bytecodes.c"
        or fast.list_op != "_STORE_SUBSCR_LIST_INT"
        or "LOCK_OBJECT" not in fast.list_lock_guard
        or "index < 0 || index >= len" not in fast.list_bounds_guard
        or "FT_ATOMIC_STORE_PTR_RELEASE" not in fast.list_update
        or not fast.list_unlock_precedes_decref
        or fast.dict_op != "_STORE_SUBSCR_DICT"
        or "_PyDict_StoreSubscript" not in fast.dict_slot_assertion
        or "_PyDict_SetItem_Take2" not in fast.dict_update_call
        or "ERROR_IF" not in fast.dict_error_check
        or not fast.dict_error_is_preserved
    ):
        raise ValueError("specialized STORE_SUBSCR mutation evidence changed")
    if len(report.remaining_trusted_contracts) != 4:
        raise ValueError("STORE_SUBSCR contract boundary changed")

    body = rule.fast_action.body
    candidates: list[
        tuple[str, str, str, str, str, tuple[int, ...], int]
    ] = []
    if (
        facts == tuple(STORE_SUBSCR_EXPECTED_PATHS["STORE_SUBSCR_LIST_INT"])
        and "FT_ATOMIC_STORE_PTR_RELEASE" in body
    ):
        candidates.append((
            "exact-list-compact-index-mutation",
            "exact-list+exact-int+nonnegative-compact-in-bounds-selector",
            "generic-pyobject-setitem+direct-list-slot-replacement",
            "runtime-exact-list+compact-int+lock+bounds-revalidation",
            "alias-visible-atomic-list-update+old-value-release",
            (0, 2, 3),
            fast.list_source_line,
        ))
    if (
        facts == tuple(STORE_SUBSCR_EXPECTED_PATHS["STORE_SUBSCR_DICT"])
        and "_PyDict_SetItem_Take2" in body
    ):
        candidates.append((
            "native-dict-store-slot-mutation",
            "mapping-slot-present+native-dict-store-selector",
            "generic-pyobject-setitem+native-dict-take2",
            "runtime-mapping-slot+native-store-slot-revalidation",
            "alias-visible-dict-update+preserved-python-exception",
            (1, 2, 3),
            fast.dict_source_line,
        ))
    if len(candidates) != 1:
        raise ValueError("STORE_SUBSCR installer/action route is unknown")
    (
        variant,
        invariant,
        producer_consumer,
        stability,
        protocol,
        contract_indexes,
        expected_source_line,
    ) = candidates[0]
    if expected_source_line != rule.fast_action.source_line:
        raise ValueError("STORE_SUBSCR action source binding changed")

    return ConstructionEvidence(
        evidence_kind="store-subscr-construction",
        variant_id=variant,
        installation_invariant=invariant,
        producer_consumer_protocol=producer_consumer,
        stability_protocol=stability,
        execution_protocol=protocol,
        installation_locations=(
            f"{report.installation_source_file}:{path.source_line} "
            f"({report.installation_function})",
        ),
        provenance=(
            f"{report.installation_source_file}:{path.source_line}:"
            "ordered-selector-branch-facts",
            f"{rule.source.file}:{rule.fast_action.source_line}:"
            "typed-store-subscr-action+guards+effects",
            f"{generic.source_file}:{generic.source_line}:"
            "generic-pyobject-setitem+cleanup-order",
        ),
        remaining_contracts=tuple(
            report.remaining_trusted_contracts[index]
            for index in contract_indexes
        ),
        generic_operation="alias-visible-item-assignment",
    )


def contains_op_construction_evidence(
    rule: SpecializationRule,
    report: ContainsOpConstructionReport,
) -> ConstructionEvidence:
    """Bind exact-container membership uops to generic protocol dispatch."""

    if report.schema_version != CONTAINS_OP_CONSTRUCTION_SCHEMA_VERSION:
        raise ValueError("CONTAINS_OP construction schema changed")
    if (report.cpython_version, report.commit) != (
        rule.source.cpython_version,
        rule.source.commit,
    ):
        raise ValueError("CONTAINS_OP construction revision mismatch")
    if rule.family != "CONTAINS_OP" or rule.deopt.target != "CONTAINS_OP":
        raise ValueError("CONTAINS_OP evidence bound to another family")

    matches = tuple(
        path for path in report.installation_paths if path.target == rule.name
    )
    if len(matches) != 1:
        raise ValueError(
            f"expected one CONTAINS_OP construction for {rule.name}, "
            f"got {len(matches)}"
        )
    path = matches[0]
    facts = tuple(
        (fact.condition, fact.branch_taken) for fact in path.branch_facts
    )
    if facts not in CONTAINS_OP_EXPECTED_PATHS.values():
        raise ValueError("CONTAINS_OP installer branch facts changed")

    generic = report.generic_step
    if (
        generic.source_file != "Python/bytecodes.c"
        or generic.op != "_CONTAINS_OP"
        or "PySequence_Contains" not in generic.helper_call
        or not generic.error_no_pop
        or not generic.boolean_xor_oparg
        or not generic.source_line < generic.helper_line
    ):
        raise ValueError("generic CONTAINS_OP step evidence changed")
    fast_steps = (report.dict_fast_step, report.set_fast_step)
    if any(
        step.source_file != "Python/bytecodes.c"
        or not step.error_no_pop
        or not step.boolean_xor_oparg
        or not step.source_line < step.helper_line
        for step in fast_steps
    ) or (
        report.dict_fast_step.op != "_CONTAINS_OP_DICT"
        or "PyDict_Contains" not in report.dict_fast_step.helper_call
        or report.set_fast_step.op != "_CONTAINS_OP_SET"
        or "_PySet_Contains" not in report.set_fast_step.helper_call
    ):
        raise ValueError("specialized CONTAINS_OP step evidence changed")

    protocol = report.protocol_dispatch
    if (
        protocol.abstract_source_file != "Objects/abstract.c"
        or protocol.sequence_function != "PySequence_Contains"
        or not protocol.reads_sequence_slot
        or not protocol.calls_sq_contains
        or not protocol.iterator_fallback
        or protocol.dict_source_file != "Objects/dictobject.c"
        or protocol.dict_public_helper != "PyDict_Contains"
        or protocol.dict_slot_helper != "dict_contains"
        or not protocol.dict_direct_and_slot_share_helper
        or not protocol.dict_and_frozendict_share_sequence_table
        or protocol.set_source_file != "Objects/setobject.c"
        or protocol.set_direct_helper != "_PySet_Contains"
        or protocol.set_slot_helper != "set_contains"
        or not protocol.set_slot_delegates_to_direct_helper
        or not protocol.set_and_frozenset_share_sequence_table
    ):
        raise ValueError("CONTAINS_OP protocol-dispatch evidence changed")
    if len(report.remaining_trusted_contracts) != 3:
        raise ValueError("CONTAINS_OP contract boundary changed")

    body = rule.fast_action.body
    candidates: list[
        tuple[str, str, str, str, str, tuple[int, ...], int]
    ] = []
    if (
        facts == tuple(CONTAINS_OP_EXPECTED_PATHS["CONTAINS_OP_DICT"])
        and "PyDict_Contains" in body
    ):
        candidates.append((
            "exact-dict-family-direct-membership",
            "exact-dict-or-frozendict-selector",
            "generic-sq-contains+dict-direct-helper-shared-implementation",
            "runtime-exact-dict-family",
            "boolean-xor-oparg+python-exception+inputs-dead",
            (0, 2),
            report.dict_fast_step.source_line,
        ))
    if (
        facts == tuple(CONTAINS_OP_EXPECTED_PATHS["CONTAINS_OP_SET"])
        and "_PySet_Contains" in body
    ):
        candidates.append((
            "exact-set-family-direct-membership",
            "dict-selector-false+exact-set-or-frozenset-selector",
            "generic-sq-contains+set-direct-helper-shared-implementation",
            "runtime-exact-set-family",
            "boolean-xor-oparg+python-exception+inputs-dead",
            (1, 2),
            report.set_fast_step.source_line,
        ))
    if len(candidates) != 1:
        raise ValueError("CONTAINS_OP installer/action route is unknown")
    (
        variant,
        invariant,
        producer_consumer,
        stability,
        execution,
        contract_indexes,
        expected_action_line,
    ) = candidates[0]
    if expected_action_line != rule.fast_action.source_line:
        raise ValueError("CONTAINS_OP action source binding changed")

    return ConstructionEvidence(
        evidence_kind="contains-op-construction",
        variant_id=variant,
        installation_invariant=invariant,
        producer_consumer_protocol=producer_consumer,
        stability_protocol=stability,
        execution_protocol=execution,
        installation_locations=(
            f"{report.installation_source_file}:{path.source_line} "
            f"({report.installation_function})",
        ),
        provenance=(
            f"{report.installation_source_file}:{path.source_line}:"
            "ordered-exact-container-selector",
            f"{rule.source.file}:{rule.fast_action.source_line}:"
            "typed-membership-action+guard+error-effect",
            f"{generic.source_file}:{generic.source_line}:"
            "generic-sequence-membership+xor+error",
            f"{protocol.abstract_source_file}:{protocol.sequence_function_line}:"
            "sequence-slot-or-iterator-dispatch",
        ),
        remaining_contracts=tuple(
            report.remaining_trusted_contracts[index]
            for index in contract_indexes
        ),
        generic_operation="membership-with-protocol-effects",
    )


def unicode_add_construction_evidence(
    rule: SpecializationRule,
    report: UnicodeAddConstructionReport,
) -> ConstructionEvidence:
    """Bind exact-string add uops to numeric/sequence protocol semantics."""

    if report.schema_version != UNICODE_ADD_CONSTRUCTION_SCHEMA_VERSION:
        raise ValueError("unicode-add construction schema changed")
    if (report.cpython_version, report.commit) != (
        rule.source.cpython_version,
        rule.source.commit,
    ):
        raise ValueError("unicode-add construction revision mismatch")
    if rule.family != "BINARY_OP" or rule.deopt.target != "BINARY_OP":
        raise ValueError("unicode-add evidence bound to another family")

    matches = tuple(
        path for path in report.installation_paths if path.target == rule.name
    )
    if len(matches) != 1:
        raise ValueError(
            f"expected one unicode-add construction for {rule.name}, "
            f"got {len(matches)}"
        )
    path = matches[0]
    facts = tuple((fact.condition, fact.branch_taken) for fact in path.branch_facts)
    if facts not in UNICODE_ADD_EXPECTED_PATHS.values():
        raise ValueError("unicode-add installer branch facts changed")
    if path.switch_cases != ("NB_ADD", "NB_INPLACE_ADD"):
        raise ValueError("unicode-add installer cases changed")

    generic = report.generic_protocol
    if (
        generic.bytecode_source_file != "Python/bytecodes.c"
        or generic.generic_op != "_BINARY_OP"
        or not generic.calls_binary_dispatch_table
        or not generic.error_no_pop
        or generic.success_cleanup_protocol not in {
            "retained-inputs+cleanup-uops",
            "consuming-decref-inputs",
        }
        or generic.dispatch_source_file != "Python/ceval.c"
        or generic.add_dispatch_helper != "PyNumber_Add"
        or generic.inplace_dispatch_helper != "PyNumber_InPlaceAdd"
        or generic.abstract_source_file != "Objects/abstract.c"
        or not generic.add_tries_number_slot
        or not generic.add_falls_back_to_sq_concat
        or not generic.inplace_tries_inplace_then_add_slots
        or not generic.inplace_falls_back_to_sq_inplace_or_concat
    ):
        raise ValueError("unicode-add generic protocol evidence changed")
    helpers = report.unicode_helpers
    if (
        helpers.source_file != "Objects/unicodeobject.c"
        or helpers.modifiable_helper not in {
            "_PyUnicode_IsModifiable",
            "unicode_modifiable",
        }
        or helpers.modifiable_helper not in {
            "_PyUnicode_IsModifiable",
            "unicode_modifiable",
        }
        or not helpers.exact_type_uses_sequence_table
        or not helpers.number_add_slot_is_null
        or not helpers.sequence_concat_is_unicode_concat
        or not helpers.concat_checks_overflow_and_allocation
        or not helpers.append_checks_overflow_and_allocation
        or not helpers.append_may_resize_or_allocate
        or not helpers.append_clears_left_on_error
    ):
        raise ValueError("unicode-add helper/slot evidence changed")
    plain = report.plain_fast_step
    inplace = report.inplace_fast_step
    retained_protocol = (
        plain.error_primitive == "ERROR_NO_POP"
        and plain.preserves_inputs_until_error
        and plain.output_arity == 3
        and inplace.output_arity == 1
        and inplace.guard_exit_primitive == "EXIT_IF"
    )
    consuming_protocol = (
        plain.error_primitive == "ERROR_IF"
        and not plain.preserves_inputs_until_error
        and plain.output_arity == 1
        and inplace.output_arity == 0
        and inplace.guard_exit_primitive == "DEOPT_IF"
    )
    if (
        plain.helper != "PyUnicode_Concat"
        or not plain.exact_operand_assertions
        or retained_protocol == consuming_protocol
        or (
            retained_protocol
            and generic.success_cleanup_protocol
            != "retained-inputs+cleanup-uops"
        )
        or (
            consuming_protocol
            and generic.success_cleanup_protocol != "consuming-decref-inputs"
        )
        or plain.guard_exit_primitive is not None
        or plain.requires_next_store_fast
        or plain.guards_target_local_alias
        or inplace.helper != "PyUnicode_Append"
        or inplace.error_primitive != "ERROR_IF"
        or not inplace.exact_operand_assertions
        or not inplace.requires_next_store_fast
        or not inplace.guards_target_local_alias
        or not inplace.closes_left_before_append
        or not inplace.clears_target_local
        or len(report.remaining_trusted_contracts) != 3
    ):
        raise ValueError("unicode-add fast-step/contract evidence changed")

    body = rule.fast_action.body
    candidates: list[
        tuple[str, str, str, str, str, str, tuple[int, ...], int]
    ] = []
    if (
        facts == tuple(UNICODE_ADD_EXPECTED_PATHS[UNICODE_ADD_PLAIN_TARGET])
        and "PyUnicode_Concat" in body
    ):
        candidates.append((
            (
                "exact-string-concat-value"
                if retained_protocol
                else "exact-string-concat-value-consuming"
            ),
            "same-type+exact-left+no-store-alias",
            "generic-add-sequence-concat+direct-unicode-concat",
            "runtime-exact-string-operands",
            (
                "one-step-result+python-exception+inputs-dead"
                if retained_protocol
                else "one-step-consuming-result+python-exception+inputs-dead"
            ),
            "unicode-add-value-observation",
            (0, 2),
            plain.source_line,
        ))
    if (
        facts == tuple(UNICODE_ADD_EXPECTED_PATHS[UNICODE_ADD_INPLACE_TARGET])
        and "PyUnicode_Append" in body
    ):
        candidates.append((
            (
                "exact-string-inplace-store-observation"
                if retained_protocol
                else "exact-string-inplace-store-observation-consuming"
            ),
            "same-type+exact-left+next-store-fast-alias",
            "generic-inplace-sequence-concat+append+certified-store",
            "runtime-exact-string-operands+target-local-alias",
            (
                "two-instruction-local-value-observation+python-exception"
                if retained_protocol
                else "two-instruction-consuming-local-value-observation+python-exception"
            ),
            "unicode-inplace-add-store-observation",
            (0, 1, 2),
            inplace.source_line,
        ))
    if len(candidates) != 1:
        raise ValueError("unicode-add installer/action route is unknown")
    (
        variant,
        invariant,
        producer_consumer,
        stability,
        execution,
        generic_operation,
        contract_indexes,
        expected_action_line,
    ) = candidates[0]
    if expected_action_line != rule.fast_action.source_line:
        raise ValueError("unicode-add action source binding changed")

    return ConstructionEvidence(
        evidence_kind="unicode-add-construction",
        variant_id=variant,
        installation_invariant=invariant,
        producer_consumer_protocol=producer_consumer,
        stability_protocol=stability,
        execution_protocol=execution,
        installation_locations=(
            f"{report.installation_source_file}:{path.source_line} "
            f"({report.installation_function})",
        ),
        provenance=(
            f"{report.installation_source_file}:{path.source_line}:"
            "same-type+exact-string+store-alias-selector",
            f"{rule.source.file}:{rule.fast_action.source_line}:"
            "typed-unicode-action+guards+exception-effect",
            f"{generic.bytecode_source_file}:{generic.generic_op_line}:"
            "generic-number-dispatch+error",
            f"{generic.abstract_source_file}:{generic.add_function_line}:"
            "number-slot+sequence-concat-protocol",
            f"{helpers.source_file}:{helpers.concat_function_line}:"
            "unicode-concat-and-append-semantics",
        ),
        remaining_contracts=tuple(
            report.remaining_trusted_contracts[index]
            for index in contract_indexes
        ),
        generic_operation=generic_operation,
    )


def binary_extend_construction_evidence(
    rule: SpecializationRule,
    report: BinaryExtendConstructionReport,
) -> ConstructionEvidence:
    """Bind descriptor-table selection, cache transport, and indirect action."""

    if report.schema_version != BINARY_EXTEND_CONSTRUCTION_SCHEMA_VERSION:
        raise ValueError("binary-extend construction schema changed")
    if (report.cpython_version, report.commit) != (
        rule.source.cpython_version,
        rule.source.commit,
    ):
        raise ValueError("binary-extend construction revision mismatch")
    if rule.family != "BINARY_OP" or rule.deopt.target != "BINARY_OP":
        raise ValueError("binary-extend evidence bound to another family")
    if (
        not report.descriptor_rows
        or len(report.descriptor_table_sha256) != 64
        or descriptor_table_sha256(report.descriptor_rows)
        != report.descriptor_table_sha256
    ):
        raise ValueError("binary descriptor table evidence is incomplete")
    for row in report.descriptor_rows:
        if (
            not row.oparg.startswith("NB_")
            or row.action == "NULL"
            or row.field_count not in {3, 7}
            or (row.field_count == 3 and row.guard == "NULL")
            or (
                row.field_count == 7
                and row.guard == "NULL"
                and (row.lhs_type == "NULL" or row.rhs_type == "NULL")
            )
        ):
            raise ValueError("binary descriptor row invariant changed")
    layout = report.descriptor_layout_fields
    layout_protocol = report.descriptor_layout_protocol
    expected_layouts = {
        "guard-only-three-field": (
            "int oparg;",
            "binaryopguardfunc guard;",
            "binaryopactionfunc action;",
        ),
        "guard-or-exact-types-seven-field": (
            "int oparg;",
            "binaryopguardfunc guard;",
            "binaryopactionfunc action;",
            "PyTypeObject *result_type;",
            "int result_unique;",
            "PyTypeObject *lhs_type;",
            "PyTypeObject *rhs_type;",
        ),
    }
    if expected_layouts.get(layout_protocol) != layout:
        raise ValueError("binary descriptor layout evidence changed")
    if {row.field_count for row in report.descriptor_rows} != {
        3 if layout_protocol == "guard-only-three-field" else 7
    }:
        raise ValueError("binary descriptor row/layout protocol mismatch")

    selection = report.selection
    if (
        selection.source_file != "Python/specialize.c"
        or selection.function != "binary_op_extended_specialization"
        or not selection.iterates_static_table
        or not selection.matches_oparg_first
        or selection.selection_protocol != layout_protocol
        or selection.selects_guard_or_exact_types
        != (layout_protocol == "guard-or-exact-types-seven-field")
        or not selection.writes_selected_descriptor
        or not selection.returns_success_only_after_write
        or not selection.returns_failure_after_scan
    ):
        raise ValueError("binary descriptor selection evidence changed")
    installation = report.installation
    if (
        installation.source_file != "Python/specialize.c"
        or installation.function != "_Py_Specialize_BinaryOp"
        or "binary_op_extended_specialization" not in installation.selector_call
        or not installation.specializes_before_cache_write
        or installation.cache_field != "external_cache/4"
        or "cache -> external_cache" not in installation.pointer_write
    ):
        raise ValueError("binary descriptor installation evidence changed")
    generic = report.generic_step
    if (
        generic.source_file != "Python/bytecodes.c"
        or generic.op != "_BINARY_OP"
        or "_PyEval_BinaryOps" not in generic.dispatch_call
        or generic.error_primitive != "ERROR_NO_POP"
        or not generic.preserves_inputs_on_error
        or not generic.consumes_inputs_on_success
        or generic.success_cleanup_protocol not in {
            "retained-inputs+cleanup-uops",
            "consuming-decref-inputs",
        }
    ):
        raise ValueError("generic binary descriptor evidence changed")
    guard = report.guard_step
    if (
        guard.source_file != "Python/bytecodes.c"
        or guard.cache_width != 4
        or not guard.checks_non_null_descriptor
        or not guard.invokes_guard_or_checks_exact_types
        or not guard.exits_on_mismatch
        or guard.guard_protocol != layout_protocol
        or guard.exit_primitive
        != (
            "DEOPT_IF"
            if layout_protocol == "guard-only-three-field"
            else "EXIT_IF"
        )
    ):
        raise ValueError("binary descriptor guard evidence changed")
    action = report.action_step
    retained_protocol = layout_protocol == "guard-or-exact-types-seven-field"
    if (
        action.source_file != "Python/bytecodes.c"
        or action.cache_width != 4
        or not action.calls_descriptor_action
        or action.action_protocol != layout_protocol
        or action.error_primitive
        != ("ERROR_NO_POP" if retained_protocol else "ERROR_IF")
        or action.preserves_inputs_on_error != retained_protocol
        or action.checks_result_type != retained_protocol
        or action.checks_result_uniqueness != retained_protocol
        or not action.consumes_inputs_on_success
        or generic.success_cleanup_protocol
        != (
            "retained-inputs+cleanup-uops"
            if retained_protocol
            else "consuming-decref-inputs"
        )
        or action.source_line != rule.fast_action.source_line
        or len(report.remaining_trusted_contracts) != 2
    ):
        raise ValueError("binary descriptor action/contract evidence changed")
    body = rule.fast_action.body
    expected_body_fragments = (
        (
            "d -> action ( left_o , right_o )",
            "ERROR_NO_POP",
            "d -> result_type",
            "d -> result_unique",
            "DEAD ( left )",
            "DEAD ( right )",
        )
        if retained_protocol
        else (
            "d -> action ( left_o , right_o )",
            "DECREF_INPUTS",
            "ERROR_IF",
        )
    )
    if not all(fragment in body for fragment in expected_body_fragments):
        raise ValueError("binary descriptor source action binding changed")

    variant_id = (
        "approved-static-descriptor-dispatch"
        if retained_protocol
        else "approved-static-descriptor-dispatch-guard-only-consuming"
    )
    installation_invariant = (
        "ordered-oparg+guard-or-exact-types+cache-pointer"
        if retained_protocol
        else "ordered-oparg+guard-only+cache-pointer"
    )
    execution_protocol = (
        "descriptor-action+error-no-pop+result-claims+two-input-cleanup"
        if retained_protocol
        else "descriptor-action+consuming-error+no-result-claims"
    )
    selection_provenance = (
        "oparg+guard-or-type-selection"
        if retained_protocol
        else "oparg+guard-only-selection"
    )
    action_provenance = (
        "indirect-action+error+result-claims+cleanup"
        if retained_protocol
        else "indirect-action+consuming-error+cleanup"
    )

    return ConstructionEvidence(
        evidence_kind="binary-extend-construction",
        variant_id=variant_id,
        installation_invariant=installation_invariant,
        producer_consumer_protocol=(
            "static-descriptor-selection+external-cache/4-read"
        ),
        stability_protocol="approved-static-table+runtime-guard-recheck",
        execution_protocol=execution_protocol,
        installation_locations=(
            f"{installation.source_file}:{installation.source_line} "
            f"({installation.function})",
        ),
        provenance=(
            f"{report.descriptor_source_file}:{report.descriptor_table_line}:"
            f"descriptor-table:{report.descriptor_table_sha256}",
            f"{selection.source_file}:{selection.source_line}:"
            f"{selection_provenance}",
            f"{installation.source_file}:{installation.source_line}:"
            "selected-descriptor-cache-write",
            f"{generic.source_file}:{generic.source_line}:"
            "generic-dispatch+error+cleanup",
            f"{guard.source_file}:{guard.source_line}:"
            "cached-descriptor-runtime-recheck",
            f"{action.source_file}:{action.source_line}:"
            f"{action_provenance}",
        ),
        remaining_contracts=report.remaining_trusted_contracts,
        generic_operation="descriptor-dispatched-binary-operation",
        semantic_digest=report.descriptor_table_sha256,
    )


def always_true_construction_evidence(
    rule: SpecializationRule,
    report: ToBoolAlwaysTrueConstructionReport,
) -> ConstructionEvidence:
    """Bind heap-type validation, version caching, and guarded truth result."""

    if report.schema_version != TO_BOOL_CONSTRUCTION_SCHEMA_VERSION:
        raise ValueError("always-true construction schema changed")
    if (report.cpython_version, report.commit) != (
        rule.source.cpython_version,
        rule.source.commit,
    ):
        raise ValueError("always-true construction revision mismatch")
    if rule.family != "TO_BOOL" or rule.deopt.target != "TO_BOOL":
        raise ValueError("always-true evidence bound to another family")

    validator = report.validator
    expected_slot_checks = (
        (
            "ty -> tp_as_number",
            "nb_bool",
            "nb && nb -> nb_bool",
            "SPEC_FAIL_TO_BOOL_NUMBER",
        ),
        (
            "ty -> tp_as_mapping",
            "mp_length",
            "mp && mp -> mp_length",
            "SPEC_FAIL_TO_BOOL_MAPPING",
        ),
        (
            "ty -> tp_as_sequence",
            "sq_length",
            "sq && sq -> sq_length",
            "SPEC_FAIL_TO_BOOL_SEQUENCE",
        ),
    )
    if (
        validator.source_file != "Python/specialize.c"
        or validator.function != "check_type_always_true"
        or tuple(
            (
                check.table_binding,
                check.slot,
                check.condition,
                check.rejection_code,
            )
            for check in validator.slot_checks
        )
        != expected_slot_checks
        or validator.accepted_return != "0"
    ):
        raise ValueError("always-true truth-slot validator changed")

    type_validate = report.type_validate
    if (
        type_validate.source_file != "Objects/typeobject.c"
        or type_validate.function != "_PyType_Validate"
        or type_validate.validator_call != "validate ( ty )"
        or type_validate.version_assignment
        != "* tp_version = ty -> tp_version_tag"
        or type_validate.assignment_guard
        != "! err && assign_version_tag ( _PyInterpreterState_GET ( ) , ty )"
        or type_validate.lock_begin_line >= type_validate.lock_end_line
    ):
        raise ValueError("always-true type validation/version assignment changed")

    installation = report.installation
    if (
        installation.source_file != "Python/specialize.c"
        or installation.function != "_Py_Specialize_ToBool"
        or "Py_TPFLAGS_HEAPTYPE" not in installation.heap_type_condition
        or installation.validation_callee != "_PyType_Validate"
        or installation.validation_arguments
        != ("Py_TYPE ( value )", "check_type_always_true", "& version")
        or installation.version_initializer != "0"
        or installation.failure_conditions != ("err < 0", "err > 0")
        or installation.success_assertions != ("err == 0", "version")
        or installation.cache_writer != "write_u32"
        or installation.cache_field != "version"
        or installation.cache_value != "version"
        or installation.target != report.execution.opcode
        or not (
            installation.validation_call_line
            < installation.cache_write_line
            < installation.target_assignment_line
            < installation.install_call_line
        )
    ):
        raise ValueError("always-true installation/cache protocol changed")

    execution = report.execution
    execution_protocols = {
        "validated-heap-type-always-true": (
            "version-guard+true-replacement+input-close",
            "version-guard+true-replacement+cleanup",
        ),
        "validated-heap-type-always-true-compact-consuming": (
            "version-guard+consuming-true-replacement",
            "version-guard+consuming-true-replacement",
        ),
    }
    execution_protocol = execution_protocols.get(execution.protocol_variant)
    if (
        execution_protocol is None
        or execution.source_file != rule.source.file
        or execution.source_line != rule.source.line
        or execution.family != rule.family
        or execution.deopt_target != rule.deopt.target
        or execution.macro_parts != tuple(part.name for part in rule.parts)
        or execution.cache_name != "type_version"
        or execution.cache_size != 2
        or execution.guard_condition
        != "FT_ATOMIC_LOAD_UINT_RELAXED ( tp -> tp_version_tag ) != type_version"
        or tuple(guard.condition for guard in rule.guards)
        != (execution.guard_condition,)
        or "res = PyStackRef_True" not in rule.fast_action.body
    ):
        raise ValueError("always-true execution binding changed")

    invalidation = report.invalidation
    if (
        invalidation.source_file != "Objects/typeobject.c"
        or invalidation.invalidator_function not in {
            "type_modified_unlocked",
            "_PyType_Modified_Unlocked",
        }
        or not invalidation.recursive_invalidation_lines
        or not invalidation.version_clear_lines
        or any(line <= 0 for line in invalidation.recursive_invalidation_lines)
        or any(line <= 0 for line in invalidation.version_clear_lines)
    ):
        raise ValueError("always-true type-version invalidation evidence changed")
    if report.remaining_trusted_contract != (
        "matching valid type-version tags preserve absence of nb_bool, "
        "mp_length, and sq_length"
    ):
        raise ValueError("always-true hybrid boundary changed")

    return ConstructionEvidence(
        evidence_kind="to-bool-always-true-construction",
        variant_id=execution.protocol_variant,
        installation_invariant=(
            "heap-type+truth-slots-absent+validated-nonzero-version"
        ),
        producer_consumer_protocol=(
            "type-version-write+cache-version/2-read"
        ),
        stability_protocol="recursive-type-version-invalidation",
        execution_protocol=execution_protocol[0],
        installation_locations=(
            f"{installation.source_file}:{installation.install_call_line} "
            f"({installation.function})",
        ),
        provenance=(
            f"{validator.source_file}:{validator.source_line}:"
            "truth-slot-validator",
            f"{type_validate.source_file}:{type_validate.source_line}:"
            "validated-nonzero-type-version",
            f"{installation.source_file}:{installation.validation_call_line}:"
            "heap-type-validator+cache-write+installation",
            f"{execution.source_file}:{execution.source_line}:"
            f"{execution_protocol[1]}",
            f"{invalidation.source_file}:"
            f"{invalidation.recursive_invalidation_lines[0]}:"
            "recursive-type-version-invalidation",
        ),
        remaining_contracts=(report.remaining_trusted_contract,),
        generic_operation="truthiness-with-user-code-effects",
    )


def load_super_attr_construction_evidence(
    rule: SpecializationRule,
    report: LoadSuperAttrConstructionReport,
) -> ConstructionEvidence:
    """Bind compiler lowering through installer selection to super lookup."""

    if report.schema_version != LOAD_SUPER_ATTR_CONSTRUCTION_SCHEMA_VERSION:
        raise ValueError("LOAD_SUPER_ATTR construction schema changed")
    if (report.cpython_version, report.commit) != (
        rule.source.cpython_version,
        rule.source.commit,
    ):
        raise ValueError("LOAD_SUPER_ATTR construction revision mismatch")
    if rule.family != "LOAD_SUPER_ATTR" or rule.deopt.target != "LOAD_SUPER_ATTR":
        raise ValueError("LOAD_SUPER_ATTR evidence bound to another family")
    if (
        report.installation_source_file != "Python/specialize.c"
        or report.bytecode_source_file != rule.source.file
        or report.installation_function != "_Py_Specialize_LoadSuperAttr"
    ):
        raise ValueError("LOAD_SUPER_ATTR source ownership changed")

    paths = {path.target: path for path in report.installation_paths}
    if set(paths) != set(LOAD_SUPER_ATTR_EXPECTED_PATHS):
        raise ValueError("LOAD_SUPER_ATTR installation targets changed")
    for target, expected in LOAD_SUPER_ATTR_EXPECTED_PATHS.items():
        actual = tuple(
            (fact.condition, fact.branch_taken)
            for fact in paths[target].branch_facts
        )
        if actual != expected or paths[target].source_line <= 0:
            raise ValueError("LOAD_SUPER_ATTR installer selector changed")

    compiler = report.compiler
    if (
        compiler.source_file != "Python/codegen.c"
        or compiler.optimize_function != "can_optimize_super_call"
        or compiler.method_function != "maybe_optimize_method_call"
        or compiler.encoding_function != "codegen_addop_name"
        or not compiler.excludes_dunder_class
        or not compiler.requires_global_implicit_super
        or not compiler.accepts_exactly_zero_or_two_args
        or not compiler.method_emits_following_call
        or (compiler.attr_low_bits, compiler.method_low_bits) != (2, 3)
        or min(
            compiler.optimize_function_line,
            compiler.method_function_line,
            compiler.encoding_function_line,
        )
        <= 0
    ):
        raise ValueError("LOAD_SUPER_ATTR compiler boundary changed")

    generic = report.generic_step
    if (
        generic.source_file != rule.source.file
        or generic.op != "_LOAD_SUPER_ATTR"
        or not generic.constructs_super_with_vectorcall
        or not generic.gets_attribute_from_super_object
        or not generic.models_python_exception
        or not generic.pushes_null_conditionally
        or min(generic.source_line, generic.push_null_line) <= 0
    ):
        raise ValueError("LOAD_SUPER_ATTR generic execution changed")

    protocol = report.super_protocol
    if (
        protocol.source_file != "Objects/typeobject.c"
        or protocol.lookup_function != "_PySuper_Lookup"
        or not protocol.lookup_calls_supercheck
        or not protocol.lookup_calls_do_super_lookup
        or not protocol.method_descriptor_flag_checked
        or not protocol.descriptor_get_called
        or not protocol.generic_getattr_fallback
        or not protocol.getattro_special_cases_dunder_class
        or min(
            protocol.lookup_function_line,
            protocol.do_lookup_function_line,
            protocol.getattro_function_line,
        )
        <= 0
    ):
        raise ValueError("LOAD_SUPER_ATTR lookup/descriptor protocol changed")

    steps = {
        report.attr_fast_step.target: report.attr_fast_step,
        report.method_fast_step.target: report.method_fast_step,
    }
    if set(steps) != {
        LOAD_SUPER_ATTR_ATTR_TARGET,
        LOAD_SUPER_ATTR_METHOD_TARGET,
    }:
        raise ValueError("LOAD_SUPER_ATTR specialized targets changed")
    step = steps.get(rule.name)
    if step is None:
        raise ValueError("LOAD_SUPER_ATTR rule has no construction path")
    if (
        step.action_line != rule.fast_action.source_line
        or not step.checks_exact_global_super
        or not step.checks_class_is_type
        or not step.calls_direct_super_lookup
    ):
        raise ValueError("LOAD_SUPER_ATTR source action binding changed")

    if step.target == LOAD_SUPER_ATTR_ATTR_TARGET:
        if (
            step.guard_op != step.target
            or step.action_op != step.target
            or step.guard_line != step.action_line
            or step.passes_method_found_pointer_conditionally
            or step.returns_self_or_null_call_shape
            or step.error_primitive != "ERROR_IF"
        ):
            raise ValueError("LOAD_SUPER_ATTR plain fast path changed")
        variant = "plain-non-dunder-super-lookup"
        installation_invariant = (
            "compiler-global-super+zero-or-two-args+non-dunder+attr-low-bits+"
            "load-method-false"
        )
        stability = "compiler-certified-name-boundary"
        execution = (
            "exact-super+type-guard+direct-lookup+error+three-input-close"
        )
        contract_indexes = (0, 2)
    else:
        if (
            step.guard_op == step.action_op
            or step.guard_line == step.action_line
            or not step.passes_method_found_pointer_conditionally
            or not step.returns_self_or_null_call_shape
            or step.error_primitive != "ERROR_NO_POP"
        ):
            raise ValueError("LOAD_SUPER_ATTR method fast path changed")
        variant = "method-following-call-super-lookup"
        installation_invariant = (
            "compiler-global-super+zero-or-two-args+non-dunder+method-low-bits+"
            "load-method-true+following-call"
        )
        stability = "compiler-certified-name+following-call-boundary"
        execution = (
            "exact-super+type-guard+conditional-method-binding+error-no-pop+"
            "self-or-null-shape"
        )
        contract_indexes = (0, 1, 2)

    if len(report.remaining_trusted_contracts) != 3:
        raise ValueError("LOAD_SUPER_ATTR hybrid contract boundary changed")
    return ConstructionEvidence(
        evidence_kind="load-super-attr-construction",
        variant_id=variant,
        installation_invariant=installation_invariant,
        producer_consumer_protocol=(
            "compiler-lowering+installer-selector+runtime-kind"
        ),
        stability_protocol=stability,
        execution_protocol=execution,
        installation_locations=(
            f"{report.installation_source_file}:{paths[step.target].source_line} "
            f"({report.installation_function})",
        ),
        provenance=(
            f"{compiler.source_file}:{compiler.optimize_function_line}:"
            "global-super+arity+non-dunder-compiler-gate",
            f"{compiler.source_file}:{compiler.encoding_function_line}:"
            f"low-bit-encoding:{compiler.attr_low_bits}/{compiler.method_low_bits}",
            f"{report.installation_source_file}:{paths[step.target].source_line}:"
            f"load-method-selector:{step.target}",
            f"{generic.source_file}:{generic.source_line}:"
            "generic-vectorcall+getattr+exception",
            f"{rule.source.file}:{step.guard_line}:"
            "exact-super+class-type-guards",
            f"{rule.source.file}:{step.action_line}:"
            "direct-super-lookup+result-shape+exception",
            f"{protocol.source_file}:{protocol.lookup_function_line}:"
            "supercheck+mro+descriptor-protocol",
        ),
        remaining_contracts=tuple(
            report.remaining_trusted_contracts[index]
            for index in contract_indexes
        ),
        generic_operation=(
            "super-attribute-lookup-with-descriptor-and-call-effects"
        ),
    )


CASE_OPERATIONS = {
    "NB_ADD": "add",
    "NB_INPLACE_ADD": "add",
    "NB_MULTIPLY": "multiply",
    "NB_INPLACE_MULTIPLY": "multiply",
    "NB_SUBTRACT": "subtract",
    "NB_INPLACE_SUBTRACT": "subtract",
    "NB_SUBSCR": "subscript",
}


TRUTHINESS_SELECTORS = {
    "PyBool_Check": "exact-bool",
    "PyLong_CheckExact": "exact-int",
    "PyList_CheckExact": "exact-list",
    "Py_IsNone": "none-singleton",
    "PyUnicode_CheckExact": "exact-string",
}


def generic_operation_evidence(
    rule: SpecializationRule, report: InstallationReport
) -> GenericOperationEvidence:
    """Join a specialized target to the generic BINARY_OP selector branch.

    The target name is used only as a cross-artifact join key.  The operation
    is derived from the enclosing ``switch (oparg)`` cases in
    ``Python/specialize.c``; it is never parsed from the opcode spelling.
    """

    matching = tuple(
        site for site in report.sites if rule.name in site.target_candidates
    )
    if not matching:
        raise ValueError(f"no installation evidence for {rule.name}")
    cases = tuple(
        dict.fromkeys(case for site in matching for case in site.switch_cases)
    )
    unknown = tuple(case for case in cases if case not in CASE_OPERATIONS)
    if unknown:
        raise ValueError(
            f"unsupported generic BINARY_OP selector cases for {rule.name}: {unknown}"
        )
    operations = {CASE_OPERATIONS[case] for case in cases}
    if len(operations) != 1:
        raise ValueError(
            f"installation sites do not determine one generic operation: {operations}"
        )
    operation = next(iter(operations))
    return GenericOperationEvidence(
        operation=operation,
        switch_cases=cases,
        provenance=tuple(
            f"{site.source_file}:{site.source_line}:{site.function}"
            for site in matching
        ),
    )


def unpack_sequence_evidence(
    rule: SpecializationRule, report: UnpackInstallationReport
) -> UnpackSequenceEvidence:
    """Derive exact-container and arity facts from the installer CFG."""

    matches = tuple(
        item for item in report.constructions if item.target_opcode == rule.name
    )
    if len(matches) != 1:
        raise ValueError(
            f"expected one unpack construction for {rule.name}, got {len(matches)}"
        )
    item = matches[0]
    if not item.exact_type_branch:
        raise ValueError(f"{rule.name} is not dominated by an exact-type branch")
    if not item.arity_gate.failure_branch_returns:
        raise ValueError(f"{rule.name} arity-failure branch no longer returns")
    if "PyTuple_CheckExact" in item.exact_type_predicate:
        container = "exact-tuple"
        size_primitive = "PyTuple_GET_SIZE"
    elif "PyList_CheckExact" in item.exact_type_predicate:
        container = "exact-list"
        size_primitive = "PyList_GET_SIZE"
    else:
        raise ValueError(
            f"unsupported unpack type predicate: {item.exact_type_predicate}"
        )
    if (
        size_primitive not in item.arity_gate.condition
        or "!= oparg" not in item.arity_gate.condition
    ):
        raise ValueError(f"{rule.name} lost its generic arity equality gate")
    if item.fixed_arity_branch is True:
        if (
            item.fixed_arity != 2
            or not item.fixed_arity_condition
            or "== 2" not in item.fixed_arity_condition
        ):
            raise ValueError(
                f"{rule.name} fixed-arity installation is not exactly two"
            )
        arity_mode = "fixed"
        fixed_arity = 2
    else:
        arity_mode = "dynamic"
        fixed_arity = None
    return UnpackSequenceEvidence(
        container_kind=container,
        arity_mode=arity_mode,
        fixed_arity=fixed_arity,
        exact_type_predicate=item.exact_type_predicate,
        arity_gate=item.arity_gate.condition,
        provenance=(
            f"{report.source_file}:{item.install_source_line}:{report.function}",
            f"{report.source_file}:{item.arity_gate.source_line}:arity-gate",
        ),
    )


def truthiness_evidence(
    rule: SpecializationRule, report: InstallationReport
) -> TruthinessEvidence:
    """Derive the selected exact-value domain from the TO_BOOL installer CFG.

    The opcode spelling is only the join key between the bytecode-DSL rule and
    the installation report.  The semantic domain comes from the positive
    branch fact that reaches the installed target.
    """

    matches = []
    for site in report.sites:
        if rule.name not in site.target_candidates:
            continue
        if site.function != "_Py_Specialize_ToBool" or site.resolution != "dataflow":
            continue
        for target in site.target_provenance:
            if target.target != rule.name:
                continue
            selectors = tuple(
                predicate
                for predicate, domain in TRUTHINESS_SELECTORS.items()
                if any(
                    predicate in fact.condition and fact.branch_taken
                    for fact in target.branch_facts
                )
            )
            if len(selectors) == 1:
                matches.append((site, target, selectors[0]))
    if len(matches) != 1:
        raise ValueError(
            f"expected one exact-value TO_BOOL installation for {rule.name}, "
            f"got {len(matches)}"
        )
    site, target, selector = matches[0]
    return TruthinessEvidence(
        value_domain=TRUTHINESS_SELECTORS[selector],
        selector_predicate=selector,
        installation_locations=(
            f"{site.source_file}:{site.source_line} ({site.function})",
        ),
        provenance=(
            f"{site.source_file}:{site.source_line}:{site.function}",
            f"{site.source_file}:{target.origin_line}:selector:{selector}",
        ),
    )


def comparison_evidence(
    rule: SpecializationRule, report: InstallationReport
) -> ComparisonEvidence:
    """Derive comparison domain and selector invariant from installer CFG."""

    matches = []
    for site in report.sites:
        if rule.name not in site.target_candidates:
            continue
        if site.function != "_Py_Specialize_CompareOp" or site.resolution != "dataflow":
            continue
        for target in site.target_provenance:
            if target.target != rule.name:
                continue
            facts = target.branch_facts
            if (
                any("PyLong_CheckExact" in fact.condition and fact.branch_taken for fact in facts)
                and any("_PyLong_IsCompact" in fact.condition and fact.branch_taken for fact in facts)
            ):
                domain = "exact-compact-int"
                invariant = "all-comparisons"
            elif any(
                "PyFloat_CheckExact" in fact.condition and fact.branch_taken
                for fact in facts
            ):
                domain = "exact-float"
                invariant = "all-comparisons"
            elif (
                any("PyUnicode_CheckExact" in fact.condition and fact.branch_taken for fact in facts)
                and any(
                    "cmp != Py_EQ" in fact.condition
                    and "Py_NE" in fact.condition
                    and not fact.branch_taken
                    for fact in facts
                )
            ):
                domain = "exact-string"
                invariant = "comparison-is-eq-or-ne"
            else:
                continue
            matches.append((site, target, domain, invariant))
    if len(matches) != 1:
        raise ValueError(
            f"expected one exact COMPARE_OP installation for {rule.name}, "
            f"got {len(matches)}"
        )
    site, target, domain, invariant = matches[0]
    return ComparisonEvidence(
        value_domain=domain,
        selector_invariant=invariant,
        installation_locations=(
            f"{site.source_file}:{site.source_line} ({site.function})",
        ),
        provenance=(
            f"{site.source_file}:{site.source_line}:{site.function}",
            f"{site.source_file}:{target.origin_line}:selector:{invariant}",
        ),
    )


def subscript_evidence(
    rule: SpecializationRule, report: InstallationReport
) -> SubscriptEvidence:
    """Derive a direct subscript variant from the NB_SUBSCR installer path."""

    matches = []
    for site in report.sites:
        if rule.name not in site.target_candidates:
            continue
        if (
            site.function != "_Py_Specialize_BinaryOp"
            or site.resolution != "direct"
            or "NB_SUBSCR" not in site.switch_cases
        ):
            continue
        targets = tuple(
            target
            for target in site.target_provenance
            if target.target == rule.name and "NB_SUBSCR" in target.switch_cases
        )
        if len(targets) != 1:
            continue
        target = targets[0]
        facts = target.branch_facts

        def has(fragment: str, branch: bool = True) -> bool:
            return any(
                fragment in fact.condition and fact.branch_taken is branch
                for fact in facts
            )

        consuming = (
            len(rule.fast_action.inputs) == 2
            and len(rule.fast_action.outputs) == 1
        )

        if has("PyDict_CheckExact") and consuming:
            variant = "exact-dict-consuming"
        elif has("_PyDict_Subscript") and has("tp_as_mapping"):
            variant = "native-dict"
        elif has("PyList_CheckExact") and has("PySlice_Check"):
            variant = "list-slice-consuming" if consuming else "list-slice"
        elif has("PyUnicode_CheckExact") and has("_PyLong_IsNonNegativeCompact"):
            if has("PyUnicode_IS_COMPACT_ASCII", True):
                variant = "compact-ascii-int"
            elif has("PyUnicode_IS_COMPACT_ASCII", False):
                variant = "unicode-int"
            elif consuming:
                variant = "unicode-int-consuming"
            else:
                continue
        elif has("PyTuple_CheckExact") and has("_PyLong_IsNonNegativeCompact"):
            variant = "tuple-int-consuming" if consuming else "tuple-int"
        elif has("PyList_CheckExact") and has("_PyLong_IsNonNegativeCompact"):
            variant = (
                "list-nonnegative-int-consuming" if consuming else "list-int"
            )
        else:
            continue
        matches.append((site, target, variant))
    if len(matches) != 1:
        raise ValueError(
            f"expected one direct NB_SUBSCR installation for {rule.name}, "
            f"got {len(matches)}"
        )
    site, target, variant = matches[0]
    return SubscriptEvidence(
        variant_id=variant,
        installation_locations=(
            f"{site.source_file}:{site.source_line} ({site.function})",
        ),
        provenance=(
            f"{site.source_file}:{site.source_line}:{site.function}:NB_SUBSCR",
            f"{site.source_file}:{target.origin_line}:variant:{variant}",
        ),
    )


def getitem_construction_evidence(
    rule: SpecializationRule,
    report: SubscriptGetitemConstructionReport,
) -> ConstructionEvidence:
    """Bind the hybrid getitem construction/invalidation certificate to a rule."""

    execution = report.execution
    installation = report.installation
    constructor = report.cache_constructor
    invalidation = report.invalidation
    if (report.cpython_version, report.commit) != (
        rule.source.cpython_version,
        rule.source.commit,
    ):
        raise ValueError("getitem construction certificate revision mismatch")
    if (
        execution.opcode != rule.name
        or execution.opcode_number != rule.opcode
        or execution.family != rule.family
        or execution.deopt_target != rule.deopt.target
    ):
        raise ValueError("getitem execution certificate does not bind this rule")
    if installation.switch_cases != ("NB_SUBSCR",):
        raise ValueError("getitem installation is not selected by NB_SUBSCR")
    if (
        constructor.pointer_store.target != "ht -> _spec_cache . getitem"
        or constructor.version_store.target
        != "ht -> _spec_cache . getitem_version"
        or execution.pointer_load.arguments
        != ("ht -> _spec_cache . getitem",)
        or execution.version_load.arguments
        != ("ht -> _spec_cache . getitem_version",)
    ):
        raise ValueError("getitem cache producer/consumer layout mismatch")
    if len(invalidation.type_sites) != 2 or not invalidation.function_mutators:
        raise ValueError("getitem invalidation certificate is incomplete")
    if len(report.remaining_trusted_contracts) != 3:
        raise ValueError("getitem hybrid contract boundary changed")
    execution_variants = {
        "python-frame-entry-two-positional": "python-getitem-frame",
        "python-frame-entry-two-positional-all-deopt": (
            "python-getitem-frame-all-deopt"
        ),
    }
    try:
        variant_id = execution_variants[execution.execution_protocol]
    except KeyError as error:
        raise ValueError("unknown getitem execution protocol") from error
    return ConstructionEvidence(
        evidence_kind="cache-version-frame-entry",
        variant_id=variant_id,
        installation_invariant="exact-python-function+simple+arity-two",
        producer_consumer_protocol="heap-type-getitem-pointer+function-version",
        stability_protocol="type-and-function-version-invalidation",
        execution_protocol=execution.execution_protocol,
        installation_locations=(
            f"{installation.source_file}:{installation.install_source_line} "
            f"({installation.function})",
        ),
        provenance=(
            f"{installation.source_file}:{installation.install_source_line}:installer",
            f"{constructor.source_file}:{constructor.pointer_store.source_line}:pointer-write",
            f"{constructor.source_file}:{constructor.version_store.source_line}:version-write",
            f"{execution.source_file}:{execution.pointer_load.source_line}:pointer-read",
            f"{execution.source_file}:{execution.version_load.source_line}:version-read",
            *(
                f"{invalidation.type_source_file}:"
                f"{site.pointer_clear.source_line}:type-invalidation"
                for site in invalidation.type_sites
            ),
            f"{invalidation.function_source_file}:"
            f"{invalidation.function_clear_line}:function-invalidation",
        ),
        remaining_contracts=report.remaining_trusted_contracts,
    )


def load_global_construction_evidence(
    rule: SpecializationRule,
    report: LoadGlobalConstructionReport,
) -> ConstructionEvidence:
    """Bind ordered-lookup installation and cache provenance to LOAD_GLOBAL.

    The opcode spelling is only the join key into the construction report.
    The semantic variant is derived from the installer's branch direction and
    the producer/consumer cache fields.
    """

    if (report.cpython_version, report.commit) != (
        rule.source.cpython_version,
        rule.source.commit,
    ):
        raise ValueError("LOAD_GLOBAL construction certificate revision mismatch")
    if rule.family != "LOAD_GLOBAL" or rule.deopt.target != "LOAD_GLOBAL":
        raise ValueError("LOAD_GLOBAL construction evidence bound to another family")
    paths = tuple(
        path for path in report.installation_paths if path.target == rule.name
    )
    if len(paths) != 1:
        raise ValueError(
            f"expected one LOAD_GLOBAL installation path for {rule.name}, "
            f"got {len(paths)}"
        )
    path = paths[0]
    branch = tuple(
        (fact.condition, fact.branch_taken) for fact in path.branch_facts
    )
    if branch == (("index != DKIX_EMPTY", True),):
        variant = "globals-hit"
        installation = "exact-globals+name-present"
        expected_fields = {"module_keys_version", "index"}
        cache_protocol = "globals-version+index"
    elif branch == (("index != DKIX_EMPTY", False),):
        variant = "builtins-fallback"
        installation = "exact-globals-absent+exact-builtins+name-present"
        expected_fields = {
            "module_keys_version",
            "builtin_keys_version",
            "index",
        }
        cache_protocol = "globals-version+builtins-version+index"
    else:
        raise ValueError("LOAD_GLOBAL installer selector path changed")

    bindings = tuple(
        binding for binding in report.cache_bindings if binding.target == rule.name
    )
    if {binding.field for binding in bindings} != expected_fields:
        raise ValueError("LOAD_GLOBAL cache producer/consumer field join changed")
    layout = {field.name: (field.offset, field.size) for field in report.cache_layout}
    for binding in bindings:
        if layout.get(binding.field) != (binding.offset, binding.size):
            raise ValueError("LOAD_GLOBAL cache producer/consumer layout mismatch")
    generic = report.generic_load
    if (
        generic.op != "_LOAD_GLOBAL"
        or "_PyEval_LoadGlobalStackRef" not in generic.helper_call
        or "PyStackRef_IsNull" not in generic.error_check
        or not (generic.source_line < generic.helper_line < generic.error_line)
    ):
        raise ValueError("LOAD_GLOBAL ordered generic lookup evidence changed")
    if len(report.remaining_trusted_contracts) != 4:
        raise ValueError("LOAD_GLOBAL hybrid contract boundary changed")
    semantic_contracts = report.remaining_trusted_contracts[:3]
    profile_boundary = report.remaining_trusted_contracts[3]
    if not all(
        fragment in profile_boundary
        for fragment in (
            "allocation failure",
            "free-threaded retry",
            "tracing",
            "Tier 2/JIT",
            "signals",
        )
    ):
        raise ValueError("LOAD_GLOBAL proof-profile boundary changed")
    return ConstructionEvidence(
        evidence_kind="cache-version-ordered-lookup",
        variant_id=variant,
        installation_invariant=installation,
        producer_consumer_protocol=cache_protocol,
        stability_protocol="watched-dict-keys-version+name-index",
        execution_protocol="ordered-globals-then-builtins+name-error",
        installation_locations=(
            f"{report.construction_source_file}:{path.source_line} "
            f"({report.construction_function})",
        ),
        provenance=(
            f"{report.construction_source_file}:{path.source_line}:installer",
            *(
                f"{report.construction_source_file}:{binding.writer_line}:"
                f"write:{binding.field}"
                for binding in bindings
            ),
            *(
                f"{report.bytecode_source_file}:{binding.reader_uop}:"
                f"read:{binding.field}@{binding.offset}"
                for binding in bindings
            ),
            f"{generic.source_file}:{generic.source_line}:generic-op",
            f"{generic.source_file}:{generic.helper_line}:ordered-lookup-helper",
            f"{generic.source_file}:{generic.error_line}:name-error-edge",
        ),
        remaining_contracts=semantic_contracts,
        generic_operation="ordered-global-lookup",
    )


def load_attr_construction_evidence(
    rule: SpecializationRule,
    report: VersionedPropertyReport,
    invalidation_report: TypeInvalidationReport | VersionInvalidationReport,
) -> ConstructionEvidence:
    """Bind LOAD_ATTR cache construction, execution, and invalidation evidence.

    The opcode spelling is only a join key.  The semantic variant is derived
    from the set of construction paths and their writer/reader cache joins.
    """

    revision = (rule.source.cpython_version, rule.source.commit)
    if (report.cpython_version, report.commit) != revision:
        raise ValueError("LOAD_ATTR construction certificate revision mismatch")
    if (
        invalidation_report.cpython_version,
        invalidation_report.commit,
    ) != revision:
        raise ValueError("LOAD_ATTR invalidation certificate revision mismatch")
    if rule.family != "LOAD_ATTR" or rule.deopt.target != "LOAD_ATTR":
        raise ValueError("LOAD_ATTR construction evidence bound to another family")

    constructions = tuple(
        item for item in report.constructions if item.target_opcode == rule.name
    )
    if not constructions:
        raise ValueError(f"no versioned LOAD_ATTR construction for {rule.name}")
    if any(
        item.execution_source_line != rule.source.line
        or item.deopt_target != rule.deopt.target
        or item.fast_contract != rule.fast_action.trusted_contract
        for item in constructions
    ):
        raise ValueError("LOAD_ATTR construction does not bind this execution rule")

    kinds = frozenset(item.construction_kind for item in constructions)
    source_protocol = "current"
    try:
        if kinds == frozenset({"OBJECT_SLOT", "DUNDER_CLASS"}):
            source_protocol = versioned_property_source_protocol(
                next(
                    item
                    for item in constructions
                    if item.construction_kind == "OBJECT_SLOT"
                )
            )
            versioned_property_source_protocol(
                next(
                    item
                    for item in constructions
                    if item.construction_kind == "DUNDER_CLASS"
                )
            )
        elif kinds == frozenset({"MODULE_DICT"}):
            source_protocol = versioned_property_source_protocol(constructions[0])
    except CacheConstructionError as error:
        raise ValueError(
            f"LOAD_ATTR source construction protocol changed: {error}"
        ) from error

    variants: dict[
        tuple[frozenset[str], str],
        tuple[
            str,
            str,
            str,
            str,
            tuple[tuple[int, int, str, str, str], ...],
            tuple[int, ...],
        ],
    ] = {
        (frozenset({"INLINE_VALUES"}), "current"): (
            "inline-values",
            "descriptor-routed-inline-values+exact-name-index",
            "type-version+inline-byte-offset",
            "recursive-type-version-invalidation+shared-keys-contract",
            ((1, 2, "version", "tp_version", "type_version"),
             (3, 1, "index", "( uint16_t ) offset", "offset")),
            (0, 1),
        ),
        (frozenset({"OBJECT_SLOT", "DUNDER_CLASS"}),
         "object-slot-after-items+audit"): (
            "object-slot",
            "descriptor-routed-object-slot",
            "type-version+object-byte-offset",
            "recursive-type-version-invalidation+slot-layout-contract",
            ((1, 2, "version", "tp_version", "type_version"),
             (3, 1, "index", "( uint16_t ) offset", "index")),
            (0, 2),
        ),
        (frozenset({"OBJECT_SLOT", "DUNDER_CLASS"}),
         "object-slot-audit-only"): (
            "object-slot-audit-only",
            "descriptor-routed-object-slot+audit-only-layout",
            "type-version+object-byte-offset",
            "recursive-type-version-invalidation+slot-layout-contract",
            ((1, 2, "version", "tp_version", "type_version"),
             (3, 1, "index", "( uint16_t ) offset", "index")),
            (0, 2),
        ),
        (frozenset({"MATERIALIZED_DICT_HINT"}), "current"): (
            "materialized-dict-hint",
            "descriptor-routed-materialized-dict",
            "type-version+dict-entry-hint",
            "recursive-type-version-invalidation+dict-hint-revalidation",
            ((1, 2, "version", "tp_version", "type_version"),
             (3, 1, "index", "( uint16_t ) index", "hint")),
            (0, 3),
        ),
        (frozenset({"MODULE_DICT"}), "module-lazy-value-rejection"): (
            "module-dict",
            "default-module-getattro+unicode-dict-entry",
            "dict-keys-version+entry-index",
            "dict-keys-version-index-contract",
            ((1, 2, "version", "keys_version", "dict_version"),
             (3, 1, "index", "( uint16_t ) index", "index")),
            (4,),
        ),
        (frozenset({"MODULE_DICT"}), "module-getattr-absence"): (
            "module-dict-getattr-absence",
            "default-module-getattro+module-getattr-absence+unicode-dict-entry",
            "dict-keys-version+entry-index",
            "dict-keys-version-index-contract",
            ((1, 2, "version", "keys_version", "dict_version"),
             (3, 1, "index", "( uint16_t ) index", "index")),
            (4,),
        ),
    }
    try:
        (
            variant,
            installation,
            cache_protocol,
            stability,
            expected_bindings,
            contract_indexes,
        ) = variants[(kinds, source_protocol)]
    except KeyError as error:
        raise ValueError(
            f"unsupported LOAD_ATTR construction path set: {sorted(kinds)}"
        ) from error

    if report.cache_size != 4 or tuple(
        (field.name, field.offset, field.size) for field in report.cache_layout
    ) != (("counter", 0, 1), ("version", 1, 2), ("index", 3, 1)):
        raise ValueError("LOAD_ATTR _PyAttrCache layout changed")
    for construction in constructions:
        actual = tuple(
            (
                binding.offset,
                binding.size,
                binding.layout_field,
                binding.written_value,
                binding.execution_name,
            )
            for binding in construction.cache_bindings
        )
        if actual != expected_bindings:
            raise ValueError(
                f"LOAD_ATTR {construction.construction_kind} cache join changed"
            )

    if len(report.remaining_trusted_contracts) != 5:
        raise ValueError("LOAD_ATTR hybrid contract boundary changed")
    contracts = tuple(report.remaining_trusted_contracts[index] for index in contract_indexes)

    type_evidence = invalidation_report.type_invalidation
    type_stable_variant = not variant.startswith("module-dict")
    if type_stable_variant and (
        not any(call.arguments == ("subclass",) for call in type_evidence.recursive_calls)
        or not any(
            call.arguments == ("type", "0")
            for call in type_evidence.version_clear_calls
        )
        or {item.value for item in type_evidence.guarded_version_returns}
        != {"entry_version", "version_tag"}
    ):
        raise ValueError("LOAD_ATTR recursive type-version evidence is incomplete")

    return ConstructionEvidence(
        evidence_kind="cache-version-attribute-lookup",
        variant_id=variant,
        installation_invariant=installation,
        producer_consumer_protocol=cache_protocol,
        stability_protocol=stability,
        execution_protocol="attribute-lookup-preserving-descriptor-user-code-effects",
        installation_locations=tuple(
            f"{report.construction_source_file}:{item.install_source_line} "
            f"({item.construction_function})"
            for item in constructions
        ),
        provenance=(
            *(
                f"{report.construction_source_file}:{item.install_source_line}:installer"
                for item in constructions
            ),
            *(
                f"{report.construction_source_file}:{write.source_line}:"
                f"write:{write.field}"
                for item in constructions
                for write in item.cache_writes
            ),
            *(
                f"{rule.source.file}:{read.source_line}:"
                f"read:{read.name}@{read.offset}"
                for item in constructions
                for read in item.execution_cache_reads
            ),
            *(
                (
                    f"{type_evidence.source_file}:"
                    f"{type_evidence.version_clear_calls[0].source_line}:"
                    "recursive-type-invalidation",
                )
                if type_stable_variant
                else ()
            ),
        ),
        remaining_contracts=contracts,
        generic_operation="attribute-lookup-with-descriptor-user-code",
    )


def load_attr_callable_construction_evidence(
    rule: SpecializationRule,
    report: CacheConstructionReport,
    invalidation_report: VersionInvalidationReport,
) -> ConstructionEvidence:
    """Bind callable LOAD_ATTR installation, cache, and invalidation facts.

    ``rule.name`` is only the join key.  Property versus overridden
    ``__getattribute__`` is derived from the descriptor-analysis switch case,
    installation checks, physical cache bindings, and frame-entry shape.
    """

    revision = (rule.source.cpython_version, rule.source.commit)
    if (report.cpython_version, report.commit) != revision:
        raise ValueError("callable LOAD_ATTR construction revision mismatch")
    if (
        invalidation_report.cpython_version,
        invalidation_report.commit,
    ) != revision:
        raise ValueError("callable LOAD_ATTR invalidation revision mismatch")
    if rule.family != "LOAD_ATTR" or rule.deopt.target != "LOAD_ATTR":
        raise ValueError("callable LOAD_ATTR evidence bound to another family")

    matches = tuple(
        item for item in report.constructions if item.target_opcode == rule.name
    )
    if len(matches) != 1:
        raise ValueError(
            f"expected one callable LOAD_ATTR construction for {rule.name}, "
            f"got {len(matches)}"
        )
    construction = matches[0]
    if (
        construction.execution_source_line != rule.source.line
        or construction.deopt_target != rule.deopt.target
        or construction.fast_contract != rule.fast_action.trusted_contract
    ):
        raise ValueError("callable LOAD_ATTR construction does not bind this rule")
    if (
        construction.construction_function
        != "do_specialize_instance_load_attr"
        or construction.cache_type != "_PyLoadMethodCache"
        or construction.cache_size != 9
    ):
        raise ValueError("callable LOAD_ATTR construction/cache type changed")
    layout = tuple(
        (field.name, field.offset, field.size, field.alternative_group)
        for field in construction.layout
    )
    if layout != (
        ("counter", 0, 1, None),
        ("type_version", 1, 2, None),
        ("keys_version", 3, 2, "union@3"),
        ("dict_offset", 3, 1, "union@3"),
        ("descr", 5, 4, None),
    ):
        raise ValueError("callable LOAD_ATTR physical cache layout changed")

    binding_shape = tuple(
        (
            binding.offset,
            binding.size,
            binding.layout_field,
            binding.written_value,
            binding.execution_name,
        )
        for binding in construction.cache_bindings
    )
    conditions = tuple(check.condition for check in construction.failure_checks)

    def has(fragment: str) -> bool:
        return any(fragment in condition for condition in conditions)

    try:
        source_protocol = callable_construction_source_protocol(construction)
    except CacheConstructionError as error:
        raise ValueError(
            f"callable LOAD_ATTR cache writer/reader join changed: {error}"
        ) from error
    if source_protocol == "property-function-version-macro":
        expected_bindings = (
            (1, 2, "type_version", "tp_version", "type_version"),
            (3, 2, "keys_version", "func_version", "func_version"),
            (5, 4, "descr", "fget", "fget"),
        )
        required_checks = (
            "fget == NULL",
            "Py_IS_TYPE ( fget",
            "function_check_args ( fget , 1",
            "oparg & 1",
            "func_version == 0",
        )
        required_binding = (
            "fget",
            "( ( _PyPropertyObject * ) descr ) -> prop_get",
        )
        variant = "property-frame"
        installation = "python-property-fget+arity-one+non-method"
        execution = "python-frame-entry-property-call-one-positional"
        cache_protocol = "type-version+function-version+python-function-pointer"
        stability_protocol = "recursive-type-version+function-version-invalidation"
    elif source_protocol == "property-live-code-shape-tier1":
        expected_bindings = (
            (1, 2, "type_version", "tp_version", "type_version"),
            (5, 4, "descr", "fget", "fget"),
        )
        required_checks = (
            "fget == NULL",
            "Py_IS_TYPE ( fget",
            "function_check_args ( fget , 1",
            "oparg & 1",
            "_PyInterpreterState_GET ( ) -> eval_frame",
        )
        required_binding = (
            "fget",
            "( ( _PyPropertyObject * ) descr ) -> prop_get",
        )
        variant = "property-live-code-shape-tier1"
        installation = "python-property-fget+arity-one+non-method+eval-frame-null"
        execution = "python-frame-entry-property-live-code-shape-tier1"
        cache_protocol = "type-version+python-function-pointer+live-code-shape"
        stability_protocol = (
            "recursive-type-version+live-function-pointer-and-code-shape-checks"
        )
    elif source_protocol in {
        "getattribute-function-version-macro",
        "getattribute-function-version-monolithic-tier1",
    }:
        expected_bindings = (
            (1, 2, "type_version", "tp_version", "type_version"),
            (3, 2, "keys_version", "version", "func_version"),
            (5, 4, "descr", "descr", "getattribute"),
        )
        required_checks = [
            "function_check_args ( descr , 2",
            "oparg & 1",
            "version == 0",
        ]
        if source_protocol.endswith("monolithic-tier1"):
            required_checks.append("_PyInterpreterState_GET ( ) -> eval_frame")
        required_binding = (
            "version",
            "function_get_version ( descr , LOAD_ATTR )",
        )
        if source_protocol == "getattribute-function-version-macro":
            variant = "getattribute-frame"
            installation = "python-getattribute+arity-two+non-method"
            execution = "python-frame-entry-getattribute-call-two-positional"
        else:
            variant = "getattribute-monolithic-tier1"
            installation = (
                "python-getattribute+arity-two+non-method+eval-frame-null"
            )
            execution = "python-frame-entry-getattribute-monolithic-tier1"
        cache_protocol = "type-version+function-version+python-function-pointer"
        stability_protocol = "recursive-type-version+function-version-invalidation"
    else:
        raise ValueError(
            "unsupported callable LOAD_ATTR descriptor-analysis case"
        )
    if binding_shape != expected_bindings:
        raise ValueError("callable LOAD_ATTR cache writer/reader join changed")
    if not all(has(fragment) for fragment in required_checks):
        raise ValueError("callable LOAD_ATTR installation checks changed")
    if required_binding not in tuple(
        (binding.name, binding.expression)
        for binding in construction.source_bindings
    ):
        raise ValueError("callable LOAD_ATTR source binding changed")
    deferred = tuple(
        check
        for check in construction.failure_checks
        if "_PyObject_HasDeferredRefcount" in check.condition
    )
    if len(deferred) != 1 or deferred[0].feature_condition != (
        "defined(Py_GIL_DISABLED)",
    ):
        raise ValueError("callable LOAD_ATTR free-threaded exclusion changed")
    execution_fragments = {
        "property-function-version-macro": (
            "tp_version_tag",
            "IS_PEP523_HOOKED",
            "func_version != func_version",
            "_PyThreadState_HasStackSpace",
        ),
        "property-live-code-shape-tier1": (
            "tstate -> interp -> eval_frame",
            "tp_version_tag",
            "co_flags",
            "co_kwonlyargcount",
            "co_argcount != 1",
            "_PyThreadState_HasStackSpace",
        ),
        "getattribute-function-version-macro": (
            "tp_version_tag",
            "IS_PEP523_HOOKED",
            "func_version != func_version",
            "_PyThreadState_HasStackSpace",
        ),
        "getattribute-function-version-monolithic-tier1": (
            "tstate -> interp -> eval_frame",
            "tp_version_tag",
            "func_version != func_version",
            "_PyThreadState_HasStackSpace",
        ),
    }[source_protocol]
    for fragment in execution_fragments:
        if not any(fragment in guard for guard in construction.execution_guards):
            raise ValueError(
                f"callable LOAD_ATTR execution guard changed: {fragment}"
            )

    type_evidence = invalidation_report.type_invalidation
    if (
        not any(call.arguments == ("subclass",) for call in type_evidence.recursive_calls)
        or not any(
            call.arguments == ("type", "0")
            for call in type_evidence.version_clear_calls
        )
        or {item.value for item in type_evidence.guarded_version_returns}
        != {"entry_version", "version_tag"}
    ):
        raise ValueError("callable LOAD_ATTR type invalidation evidence is incomplete")
    function_evidence = invalidation_report.function_invalidation
    covered_fields = {
        field
        for mutator in function_evidence.mutators
        for field in mutator.relevant_fields
    }
    wrapper_clear_complete = (
        function_evidence.clear_protocol == "synchronized-wrapper-delegation"
        and any(
            call.arguments == ("interp", "func")
            for call in function_evidence.delegated_clear_calls
        )
    )
    direct_clear_complete = (
        function_evidence.clear_protocol == "direct-interpreter-clear"
        and bool(function_evidence.delegated_clear_calls)
        and all(
            len(call.arguments) == 2
            for call in function_evidence.delegated_clear_calls
        )
    )
    function_invalidation_required = (
        source_protocol != "property-live-code-shape-tier1"
    )
    if function_invalidation_required and (
        function_evidence.cleared_assignment.value != "FUNC_VERSION_CLEARED"
        or not (wrapper_clear_complete or direct_clear_complete)
        or not {
            "func_code",
            "func_defaults",
            "func_kwdefaults",
            "func_closure",
            "vectorcall",
        } <= covered_fields
    ):
        raise ValueError(
            "callable LOAD_ATTR function invalidation evidence is incomplete"
        )

    return ConstructionEvidence(
        evidence_kind="cache-version-callable-attribute-frame",
        variant_id=variant,
        installation_invariant=installation,
        producer_consumer_protocol=cache_protocol,
        stability_protocol=stability_protocol,
        execution_protocol=execution,
        installation_locations=(
            f"{report.construction_source_file}:{construction.install_source_line} "
            f"({construction.construction_function})",
        ),
        provenance=(
            f"{report.construction_source_file}:"
            f"{construction.construction_source_line}:descriptor-case:"
            f"{construction.descriptor_case}",
            *(
                f"{report.construction_source_file}:{write.source_line}:"
                f"write:{write.field}"
                for write in construction.cache_writes
            ),
            *(
                f"{rule.source.file}:{read.source_line}:"
                f"read:{read.name}@{read.offset}"
                for read in construction.execution_cache_reads
            ),
            *(
                f"{type_evidence.source_file}:{call.source_line}:"
                "recursive-type-invalidation"
                for call in type_evidence.recursive_calls
                if call.arguments == ("subclass",)
            ),
            *(
                (
                    f"{function_evidence.source_file}:"
                    f"{function_evidence.cleared_assignment.source_line}:"
                    "function-version-clear",
                )
                if function_invalidation_required
                else tuple(
                    f"{rule.source.file}:{guard.source_line}:"
                    "live-property-code-shape-guard"
                    for guard in rule.guards
                    if guard.uop == "_LOAD_ATTR_PROPERTY_FRAME"
                )
            ),
        ),
        remaining_contracts=(
            (
                "a matching recursively invalidated type version preserves the "
                "descriptor-selected generic lookup behavior"
            ),
            (
                "the cached live property getter pointer and immediate code-shape "
                "guards preserve one-argument Python frame entry and its observable "
                "call result"
                if not function_invalidation_required
                else
                "a matching function version preserves the cached Python function's "
                "code, arity, and observable call result"
            ),
        ),
        generic_operation="attribute-lookup-with-observable-python-call",
    )


def load_attr_method_construction_evidence(
    rule: SpecializationRule,
    report: LoadMethodConstructionReport,
    invalidation_report: TypeInvalidationReport | VersionInvalidationReport,
) -> ConstructionEvidence:
    """Bind cached method/nondescriptor routing to its physical construction."""

    revision = (rule.source.cpython_version, rule.source.commit)
    if (report.cpython_version, report.commit) != revision:
        raise ValueError("method LOAD_ATTR construction revision mismatch")
    if (
        invalidation_report.cpython_version,
        invalidation_report.commit,
    ) != revision:
        raise ValueError("method LOAD_ATTR invalidation revision mismatch")
    if rule.family != "LOAD_ATTR" or rule.deopt.target != "LOAD_ATTR":
        raise ValueError("method LOAD_ATTR evidence bound to another family")
    matches = tuple(
        item for item in report.constructions if item.target_opcode == rule.name
    )
    if len(matches) != 1:
        raise ValueError(
            f"expected one method LOAD_ATTR construction for {rule.name}, "
            f"got {len(matches)}"
        )
    item = matches[0]
    if (
        item.execution_source_line != rule.source.line
        or item.deopt_target != rule.deopt.target
        or item.fast_contract != rule.fast_action.trusted_contract
        or item.construction_function != "specialize_attr_loadclassattr"
        or item.cache_type != "_PyLoadMethodCache"
        or item.cache_size != 9
    ):
        raise ValueError("method LOAD_ATTR construction does not bind this rule")
    layout = tuple(
        (field.name, field.offset, field.size, field.alternative_group)
        for field in report.cache_layout
    )
    if layout != (
        ("counter", 0, 1, None),
        ("type_version", 1, 2, None),
        ("keys_version", 3, 2, "union@3"),
        ("dict_offset", 3, 1, "union@3"),
        ("descr", 5, 4, None),
    ):
        raise ValueError("method LOAD_ATTR physical cache layout changed")

    branch = tuple(
        (fact.condition, fact.branch_taken)
        for fact in item.installation_branch_facts
    )
    binding_shape = tuple(
        (
            binding.offset,
            binding.size,
            binding.layout_field,
            binding.written_value,
            binding.execution_name,
        )
        for binding in item.cache_bindings
    )
    common_type = (1, 2, "type_version", "tp_version", "type_version")
    descriptor = (5, 4, "descr", "descr", "descr")
    type_version_only_with_values = binding_shape == (
        common_type,
        descriptor,
    )
    variants = {
        ("WITH_VALUES", True): (
            "method-with-values",
            "inline-values+shared-keys-version+method-descriptor",
            (
                common_type,
                (3, 2, "keys_version", "shared_keys_version", "keys_version"),
                descriptor,
            ),
            (
                ("tp_flags & Py_TPFLAGS_INLINE_VALUES", True),
                ("is_method", True),
            ),
            "cached-method-self+descriptor-with-inline-values",
            (0, 1, 2),
        ),
        ("WITH_VALUES", False): (
            "nondescriptor-with-values",
            "inline-values+shared-keys-version+nondescriptor",
            (
                common_type,
                (3, 2, "keys_version", "shared_keys_version", "keys_version"),
                descriptor,
            ),
            (
                ("tp_flags & Py_TPFLAGS_INLINE_VALUES", True),
                ("is_method", False),
            ),
            "cached-nondescriptor-with-inline-values",
            (0, 1, 2),
        ),
        ("NO_DICT", True): (
            "method-no-dict",
            "zero-dict-offset+method-descriptor",
            (common_type, descriptor),
            (
                ("tp_flags & Py_TPFLAGS_INLINE_VALUES", False),
                ("dictoffset == 0", True),
                ("is_method", True),
            ),
            "cached-method-self+descriptor-without-instance-dict",
            (0, 1),
        ),
        ("NO_DICT", False): (
            "nondescriptor-no-dict",
            "zero-dict-offset+nondescriptor",
            (common_type, descriptor),
            (
                ("tp_flags & Py_TPFLAGS_INLINE_VALUES", False),
                ("dictoffset == 0", True),
                ("is_method", False),
            ),
            "cached-nondescriptor-without-instance-dict",
            (0, 1),
        ),
        ("LAZY_DICT", True): (
            "method-lazy-dict",
            "positive-dict-offset+absent-dict+method-descriptor",
            (
                common_type,
                (3, 1, "dict_offset", "( uint16_t ) dictoffset", "dictoffset"),
                descriptor,
            ),
            (
                ("tp_flags & Py_TPFLAGS_INLINE_VALUES", False),
                ("dictoffset == 0", False),
                ("is_method", True),
            ),
            "cached-method-self+descriptor-with-lazy-dict-absence",
            (0, 1, 2),
        ),
    }
    if item.profile == "WITH_VALUES" and type_version_only_with_values:
        if item.is_method:
            variant = "method-with-values-type-version-only"
            installation = (
                "inline-values+shared-keys-owner-type-version+method-descriptor"
            )
            execution = (
                "cached-method-self+descriptor-with-inline-values-"
                "type-version-only"
            )
        else:
            variant = "nondescriptor-with-values-type-version-only"
            installation = (
                "inline-values+shared-keys-owner-type-version+nondescriptor"
            )
            execution = (
                "cached-nondescriptor-with-inline-values-type-version-only"
            )
        expected_bindings = (common_type, descriptor)
        expected_branch = (
            ("tp_flags & Py_TPFLAGS_INLINE_VALUES", True),
            ("is_method", item.is_method),
        )
        contract_indexes = (0, 1, 2)
    else:
        try:
            (
                variant,
                installation,
                expected_bindings,
                expected_branch,
                execution,
                contract_indexes,
            ) = variants[(item.profile, item.is_method)]
        except KeyError as error:
            raise ValueError(
                "unsupported method LOAD_ATTR routing profile"
            ) from error
    if binding_shape != expected_bindings:
        raise ValueError("method LOAD_ATTR cache writer/reader join changed")
    if branch != expected_branch:
        raise ValueError("method LOAD_ATTR installation routing changed")
    if item.excluded_exit_classes or item.excluded_exit_conditions:
        raise ValueError("method LOAD_ATTR gained an excluded execution exit")
    if not any("descr != NULL" in assertion for assertion in item.assertions):
        raise ValueError("method LOAD_ATTR descriptor assertion changed")
    deferred = tuple(
        check
        for check in item.failure_checks
        if "_PyObject_HasDeferredRefcount" in check.condition
    )
    if len(deferred) != 1 or deferred[0].feature_condition != (
        "defined(Py_GIL_DISABLED)",
    ):
        raise ValueError("method LOAD_ATTR free-threaded exclusion changed")
    required_guard_fragments = {
        "WITH_VALUES": (
            ("tp_version_tag", "-> valid")
            if type_version_only_with_values
            else ("tp_version_tag", "ivs -> valid", "dk_version")
        ),
        "NO_DICT": ("tp_version_tag",),
        "LAZY_DICT": ("tp_version_tag", "dict != NULL"),
    }[item.profile]
    if len(item.execution_guards) != len(required_guard_fragments) or not all(
        fragment in guard
        for fragment, guard in zip(
            required_guard_fragments, item.execution_guards, strict=True
        )
    ):
        raise ValueError("method LOAD_ATTR execution guards changed")

    has_tier2_record = any(
        isinstance(part, UopPart) and "tier2" in part.annotations
        for part in rule.parts
    )
    guard_exits = tuple(guard.exit_kind for guard in rule.guards)
    retained_exits = ("EXIT_IF",) * len(rule.guards)
    tier1_exits = ("EXIT_IF",) + ("DEOPT_IF",) * (
        len(rule.guards) - 1
    )
    if has_tier2_record and guard_exits == retained_exits:
        pass
    elif not has_tier2_record and guard_exits == tier1_exits:
        variant = f"{variant}-tier1-deopt"
        execution = f"{execution}+tier1-no-record-secondary-deopt"
    else:
        raise ValueError(
            "method LOAD_ATTR tier/guard-exit protocol changed"
        )

    type_evidence = invalidation_report.type_invalidation
    if (
        not any(call.arguments == ("subclass",) for call in type_evidence.recursive_calls)
        or not any(
            call.arguments == ("type", "0")
            for call in type_evidence.version_clear_calls
        )
        or {entry.value for entry in type_evidence.guarded_version_returns}
        != {"entry_version", "version_tag"}
    ):
        raise ValueError("method LOAD_ATTR type invalidation evidence is incomplete")
    shared_keys_protocol = item.profile == "WITH_VALUES" and (
        type_version_only_with_values
    )
    if shared_keys_protocol:
        calls = type_evidence.shared_keys_owner_invalidation_calls
        if (
            type_evidence.shared_keys_mutator_function != "insert_split_key"
            or len(calls) != 1
            or calls[0].function != "insert_split_key"
            or calls[0].callee != type_evidence.invalidator_function
            or calls[0].arguments != ("type",)
        ):
            raise ValueError(
                "method LOAD_ATTR lacks shared-keys owning-type invalidation"
            )
    if len(report.remaining_trusted_contracts) != 3:
        raise ValueError("method LOAD_ATTR hybrid contract boundary changed")
    contracts = tuple(
        report.remaining_trusted_contracts[index]
        for index in contract_indexes
    )
    if shared_keys_protocol:
        contracts = tuple(
            (
                "instance-dict-layout+shared-keys-owner-type-invalidation"
                if contract
                == "instance-dict-layout+keys-version-invalidation"
                else contract
            )
            for contract in contracts
        )
    return ConstructionEvidence(
        evidence_kind="cache-version-method-descriptor-routing",
        variant_id=variant,
        installation_invariant=installation,
        producer_consumer_protocol=(
            "load-method-union-cache+descriptor-pointer"
        ),
        stability_protocol=(
            (
                "recursive-type-version+shared-keys-owner-invalidation+"
                "borrowed-descriptor-lifetime+profile-layout"
            )
            if shared_keys_protocol
            else (
                "recursive-type-version+borrowed-descriptor-lifetime+"
                "profile-layout"
            )
        ),
        execution_protocol=execution,
        installation_locations=(
            f"{report.construction_source_file}:{item.install_source_line} "
            f"({item.construction_function})",
        ),
        provenance=(
            f"{report.construction_source_file}:{item.target_origin_line}:"
            f"routing:{item.profile}:{item.is_method}",
            *(
                f"{report.construction_source_file}:{write.source_line}:"
                f"write:{write.field}"
                for write in item.cache_writes
            ),
            *(
                f"{rule.source.file}:{read.source_line}:"
                f"read:{read.name}@{read.offset}"
                for read in item.execution_cache_reads
            ),
            *(
                f"{type_evidence.source_file}:{call.source_line}:"
                "recursive-type-invalidation"
                for call in type_evidence.recursive_calls
                if call.arguments == ("subclass",)
            ),
            *(
                f"{type_evidence.shared_keys_source_file}:{call.source_line}:"
                "shared-keys-owner-type-invalidation"
                for call in type_evidence.shared_keys_owner_invalidation_calls
                if shared_keys_protocol
            ),
        ),
        remaining_contracts=contracts,
        generic_operation="attribute-lookup-with-descriptor-routing-effects",
    )


def load_attr_class_construction_evidence(
    rule: SpecializationRule,
    report: LoadClassConstructionReport,
    invalidation_report: TypeInvalidationReport | VersionInvalidationReport,
) -> ConstructionEvidence:
    """Bind class/metaclass descriptor routing to source cache construction."""

    revision = (rule.source.cpython_version, rule.source.commit)
    if (report.cpython_version, report.commit) != revision:
        raise ValueError("class LOAD_ATTR construction revision mismatch")
    if (
        invalidation_report.cpython_version,
        invalidation_report.commit,
    ) != revision:
        raise ValueError("class LOAD_ATTR invalidation revision mismatch")
    if rule.family != "LOAD_ATTR" or rule.deopt.target != "LOAD_ATTR":
        raise ValueError("class LOAD_ATTR evidence bound to another family")
    matches = tuple(
        item for item in report.constructions if item.target_opcode == rule.name
    )
    if len(matches) != 1:
        raise ValueError(
            f"expected one class LOAD_ATTR construction for {rule.name}, "
            f"got {len(matches)}"
        )
    item = matches[0]
    if (
        item.execution_source_line != rule.source.line
        or item.deopt_target != rule.deopt.target
        or item.fast_contract != rule.fast_action.trusted_contract
        or item.construction_function != "specialize_class_load_attr"
        or item.cache_type != "_PyLoadMethodCache"
        or item.cache_size != 9
    ):
        raise ValueError("class LOAD_ATTR construction does not bind this rule")
    layout = tuple(
        (field.name, field.offset, field.size, field.alternative_group)
        for field in report.cache_layout
    )
    if layout != (
        ("counter", 0, 1, None),
        ("type_version", 1, 2, None),
        ("keys_version", 3, 2, "union@3"),
        ("dict_offset", 3, 1, "union@3"),
        ("descr", 5, 4, None),
    ):
        raise ValueError("class LOAD_ATTR physical cache layout changed")

    binding_shape = tuple(
        (
            binding.offset,
            binding.size,
            binding.layout_field,
            binding.written_value,
            binding.execution_name,
        )
        for binding in item.cache_bindings
    )
    try:
        source_protocol = load_class_source_protocol(item)
    except CacheConstructionError as error:
        raise ValueError(
            f"class LOAD_ATTR cache writer/reader join changed: {error}"
        ) from error
    variants = {
        "immutable-class-version@type-version": (
            "immutable-metaclass",
            "immutable-metaclass+class-version+class-descriptor",
            (
                (1, 2, "type_version", "tp_version", "type_version"),
                (5, 4, "descr", "descr", "descr"),
            ),
            "exact-class+class-version+cached-descriptor",
            "class-or-metaclass-version+class-version+descriptor-pointer",
        ),
        "metaclass@type-version+class@keys-version": (
            "versioned-metaclass",
            "metaclass-version+class-version+class-descriptor",
            (
                (1, 2, "type_version", "meta_version", "type_version"),
                (3, 2, "keys_version", "tp_version", "type_version"),
                (5, 4, "descr", "descr", "descr"),
            ),
            "metaclass-version+exact-class+class-version+cached-descriptor",
            "class-or-metaclass-version+class-version+descriptor-pointer",
        ),
        "class@type-version+metaclass@keys-version": (
            "versioned-metaclass-class-first",
            "class-version+metaclass-version+class-descriptor",
            (
                (1, 2, "type_version", "tp_version", "type_version"),
                (3, 2, "keys_version", "meta_version", "type_version"),
                (5, 4, "descr", "descr", "descr"),
            ),
            "exact-class+class-version+metaclass-version+cached-descriptor",
            "class-version@type-version+metaclass-version@keys-version+descriptor-pointer",
        ),
    }
    (
        variant,
        installation,
        expected_bindings,
        execution,
        cache_protocol,
    ) = variants[source_protocol]
    if binding_shape != expected_bindings:
        raise ValueError("class LOAD_ATTR cache writer/reader join changed")
    branch = tuple(
        (fact.condition, fact.branch_taken)
        for fact in item.installation_branch_facts
    )
    if branch != (("metaclass_check", item.metaclass_check),):
        raise ValueError("class LOAD_ATTR installation routing changed")
    if item.excluded_exit_classes or item.excluded_exit_conditions:
        raise ValueError("class LOAD_ATTR gained an excluded execution exit")
    expected_guard_count = 3 if item.metaclass_check else 2
    if (
        len(item.execution_guards) != expected_guard_count
        or not any("PyType_Check" in guard for guard in item.execution_guards)
        or sum("tp_version_tag" in guard for guard in item.execution_guards)
        != (2 if item.metaclass_check else 1)
    ):
        raise ValueError("class LOAD_ATTR execution guards changed")
    checks = tuple(check.condition for check in item.failure_checks)
    if (
        not any("tp_getattro != _Py_type_getattro" in check for check in checks)
        or not any("tp_version == 0" in check for check in checks)
        or not any("meta_version == 0" in check for check in checks)
        or not any("PyType_Check ( owner )" in assertion for assertion in item.assertions)
    ):
        raise ValueError("class LOAD_ATTR construction classification changed")

    type_evidence = invalidation_report.type_invalidation
    if (
        not any(call.arguments == ("subclass",) for call in type_evidence.recursive_calls)
        or not any(
            call.arguments == ("type", "0")
            for call in type_evidence.version_clear_calls
        )
        or {entry.value for entry in type_evidence.guarded_version_returns}
        != {"entry_version", "version_tag"}
    ):
        raise ValueError("class LOAD_ATTR type invalidation evidence is incomplete")
    if len(report.remaining_trusted_contracts) != 3:
        raise ValueError("class LOAD_ATTR hybrid contract boundary changed")
    return ConstructionEvidence(
        evidence_kind="cache-version-class-descriptor-routing",
        variant_id=variant,
        installation_invariant=installation,
        producer_consumer_protocol=cache_protocol,
        stability_protocol=(
            "recursive-class+metaclass-type-version+borrowed-descriptor-lifetime"
        ),
        execution_protocol=execution,
        installation_locations=(
            f"{report.construction_source_file}:{item.install_source_line} "
            f"({item.construction_function})",
        ),
        provenance=(
            f"{report.construction_source_file}:{item.target_origin_line}:"
            f"metaclass-check:{item.metaclass_check}",
            *(
                f"{report.construction_source_file}:{write.source_line}:"
                f"write:{write.field}"
                for write in item.cache_writes
            ),
            *(
                f"{rule.source.file}:{read.source_line}:"
                f"read:{read.name}@{read.offset}"
                for read in item.execution_cache_reads
            ),
            *(
                f"{type_evidence.source_file}:{call.source_line}:"
                "recursive-type-invalidation"
                for call in type_evidence.recursive_calls
                if call.arguments == ("subclass",)
            ),
        ),
        remaining_contracts=report.remaining_trusted_contracts,
        generic_operation="class-attribute-lookup-with-metaclass-effects",
    )


def store_attr_construction_evidence(
    rule: SpecializationRule,
    report: StoreAttrConstructionReport,
    invalidation_report: VersionInvalidationReport,
) -> ConstructionEvidence:
    """Bind STORE_ATTR routing, cache layout, and mutation observations."""

    revision = (rule.source.cpython_version, rule.source.commit)
    if (report.cpython_version, report.commit) != revision:
        raise ValueError("STORE_ATTR construction revision mismatch")
    if (
        invalidation_report.cpython_version,
        invalidation_report.commit,
    ) != revision:
        raise ValueError("STORE_ATTR invalidation revision mismatch")
    if rule.family != "STORE_ATTR" or rule.deopt.target != "STORE_ATTR":
        raise ValueError("STORE_ATTR evidence bound to another family")
    layout = tuple((field.name, field.offset, field.size) for field in report.cache_layout)
    if layout != (("counter", 0, 1), ("version", 1, 2), ("index", 3, 1)):
        raise ValueError("STORE_ATTR physical cache layout changed")
    candidates = (report.slot, report.instance_value, report.with_hint)
    matches = tuple(item for item in candidates if item.target_opcode == rule.name)
    if len(matches) != 1:
        raise ValueError(
            f"expected one STORE_ATTR construction for {rule.name}, got {len(matches)}"
        )
    item = matches[0]
    if (
        item.execution_source_line != rule.source.line
        or item.deopt_target != rule.deopt.target
        or item.fast_contract != rule.fast_action.trusted_contract
        or item.cache_type != "_PyAttrCache"
        or item.cache_size != 4
    ):
        raise ValueError("STORE_ATTR construction does not bind this rule")
    bindings = tuple(
        (
            binding.offset,
            binding.size,
            binding.layout_field,
            binding.written_value,
            binding.execution_name,
        )
        for binding in item.cache_bindings
    )
    if item is report.slot:
        variant = "object-slot"
        installation = "object-slot-descriptor+type-version+byte-offset"
        execution = "locked-raw-slot-pointer-write"
        expected_bindings = (
            (1, 2, "version", "tp_version", "type_version"),
            (3, 1, "index", "( uint16_t ) offset", "index"),
        )
        if (
            item.construction_function != "_Py_Specialize_StoreAttr"
            or item.construction_case != "OBJECT_SLOT"
            or item.descriptor_analysis_function != "analyze_descriptor_store"
        ):
            raise ValueError("STORE_ATTR slot descriptor routing changed")
        checks = tuple(check.condition for check in item.failure_checks)
        required_checks = (
            "_PyType_IsReady", "PyModule_CheckExact", "tp_version == 0",
            "PyObject_TypeCheck", "_Py_AFTER_ITEMS", "Py_READONLY",
            "offset != ( uint16_t ) offset",
        )
        contract_indexes = (0, 1, 4)
    else:
        managed = item
        if managed.target_origin_switch_cases != ("ABSENT",):
            raise ValueError("STORE_ATTR managed descriptor routing changed")
        paths = tuple(
            (path.condition, path.branch_taken)
            for path in managed.routing_path_conditions
        )
        if managed is report.instance_value:
            variant = "managed-inline"
            installation = (
                "absent-descriptor+managed-inline+unmaterialized-dict+offset"
            )
            execution = "locked-inline-value-write+insertion-order"
            expected_bindings = (
                (1, 2, "version", "tp_version", "type_version"),
                (3, 1, "index", "( uint16_t ) offset", "offset"),
            )
            expected_path_fragments = (
                ("Py_TPFLAGS_MANAGED_DICT", False),
                ("Py_TPFLAGS_INLINE_VALUES", True),
                ("dict == NULL", True),
            )
            required_checks = ("index == DKIX_EMPTY", "offset != ( uint16_t ) offset")
            contract_indexes = (0, 2, 4)
        else:
            variant = "materialized-dict-hint"
            installation = (
                "absent-descriptor+materialized-exact-dict+name-index-hint"
            )
            execution = (
                "locked-existing-dict-value-write+modified-notification"
            )
            expected_bindings = (
                (1, 2, "version", "tp_version", "type_version"),
                (3, 1, "index", "( uint16_t ) index", "hint"),
            )
            expected_path_fragments = (
                ("Py_TPFLAGS_MANAGED_DICT", False),
                ("Py_TPFLAGS_INLINE_VALUES", False),
                ("dict == NULL || ! PyDict_CheckExact", False),
            )
            required_checks = ("_PyDict_HasSplitTable", "index != ( uint16_t ) index")
            contract_indexes = (0, 3, 4)
        if not all(
            any(fragment in condition and taken is expected_taken for condition, taken in paths)
            for fragment, expected_taken in expected_path_fragments
        ):
            raise ValueError("STORE_ATTR managed installation routing changed")
        checks = tuple(check.condition for check in managed.failure_checks)
    if bindings != expected_bindings:
        raise ValueError("STORE_ATTR cache writer/reader join changed")
    if not all(any(fragment in check for check in checks) for fragment in required_checks):
        raise ValueError("STORE_ATTR construction checks changed")
    if tuple(item.macro_parts) != tuple(part.name for part in rule.parts):
        raise ValueError("STORE_ATTR execution macro binding changed")
    if tuple(item.execution_guards) != tuple(guard.condition for guard in rule.guards):
        raise ValueError("STORE_ATTR execution guard binding changed")

    type_evidence = invalidation_report.type_invalidation
    if (
        not any(call.arguments == ("subclass",) for call in type_evidence.recursive_calls)
        or not any(
            call.arguments == ("type", "0")
            for call in type_evidence.version_clear_calls
        )
    ):
        raise ValueError("STORE_ATTR type invalidation evidence is incomplete")
    if len(report.remaining_trusted_contracts) != 5:
        raise ValueError("STORE_ATTR hybrid contract boundary changed")
    contracts = tuple(
        report.remaining_trusted_contracts[index] for index in contract_indexes
    )
    return ConstructionEvidence(
        evidence_kind="cache-version-store-mutation-routing",
        variant_id=variant,
        installation_invariant=installation,
        producer_consumer_protocol="attr-version+index-writer-reader-join",
        stability_protocol=(
            "recursive-type-version+descriptor-routing+mutation-layout"
        ),
        execution_protocol=execution,
        installation_locations=(
            f"{report.construction_source_file}:{item.install_source_line} "
            f"({item.construction_function})",
        ),
        provenance=(
            f"{report.construction_source_file}:{item.construction_source_line}:"
            f"variant:{variant}",
            *(
                f"{report.construction_source_file}:{write.source_line}:"
                f"write:{write.field}"
                for write in item.cache_writes
            ),
            *(
                f"{rule.source.file}:{read.source_line}:"
                f"read:{read.name}@{read.offset}"
                for read in item.execution_cache_reads
            ),
            *(
                f"{type_evidence.source_file}:{call.source_line}:"
                "recursive-type-invalidation"
                for call in type_evidence.recursive_calls
                if call.arguments == ("subclass",)
            ),
        ),
        remaining_contracts=contracts,
        generic_operation="attribute-store-with-descriptor-and-mutation-effects",
    )


def call_frame_construction_evidence(
    rule: SpecializationRule,
    report: CallConstructionReport | PythonFrameCallConstructionReport,
) -> ConstructionEvidence:
    """Bind Python-call dispatch, function-version cache, and frame transfer."""

    if (report.cpython_version, report.commit) != (
        rule.source.cpython_version,
        rule.source.commit,
    ):
        raise ValueError("Python-call construction revision mismatch")
    if rule.family != "CALL" or rule.deopt.target != "CALL":
        raise ValueError("Python-call evidence bound to another family")
    if report.schema_version not in {
        8,
        CALL_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION,
    }:
        raise ValueError("Python-call construction schema changed")
    layout = tuple(
        (field.name, field.offset, field.size) for field in report.cache_layout
    )
    if layout != (("counter", 0, 1), ("func_version", 1, 2)):
        raise ValueError("Python-call physical cache layout changed")

    candidates = (
        report.execution,
        report.bound_method_execution,
        report.general_execution,
        report.bound_method_general_execution,
    )
    matches = tuple(item for item in candidates if item.opcode == rule.name)
    if len(matches) != 1:
        raise ValueError(
            f"expected one Python-call construction for {rule.name}, "
            f"got {len(matches)}"
        )
    execution = matches[0]
    if (
        execution.source_file != rule.source.file
        or execution.source_line != rule.source.line
        or execution.opcode_number != rule.opcode
        or execution.family != rule.family
        or execution.deopt_target != rule.deopt.target
        or execution.trusted_contract != rule.fast_action.trusted_contract
        or execution.cache_name != "func_version"
        or execution.cache_size != 2
        or execution.fast_inputs != rule.fast_action.inputs
        or execution.fast_outputs != rule.fast_action.outputs
    ):
        raise ValueError("Python-call construction does not bind this rule")
    if execution.macro_parts != tuple(
        getattr(part, "name", "flush") for part in rule.parts
    ):
        raise ValueError("Python-call execution macro binding changed")
    if execution.guard_conditions != tuple(
        guard.condition for guard in rule.guards
    ):
        raise ValueError("Python-call execution guard binding changed")
    if execution.guard_offset_expressions != tuple(
        guard.stack_offset_expressions for guard in rule.guards
    ):
        raise ValueError("Python-call physical stack dataflow changed")
    if execution.runtime_effects != rule.runtime_effects:
        raise ValueError("Python-call exception-effect binding changed")

    installation = report.installation
    if (
        installation.cache_write.writer != "write_u32"
        or installation.cache_write.target != "cache -> func_version"
        or installation.cache_write.value != "version"
        or installation.install_call.callee != "specialize"
        or installation.install_call.arguments != ("instr", "opcode")
        or installation.final_return != "0"
    ):
        raise ValueError("Python-call cache installation protocol changed")
    required_checks = (
        "func -> vectorcall != _PyFunction_Vectorcall",
        "kind == SPEC_FAIL_CODE_NOT_OPTIMIZED",
        "_PyFunction_IsVersionValid",
    )
    checks = tuple(check.condition for check in installation.failure_checks)
    accepted_pep523_checks = {
        "! _PyInterpreterState_IsSpecializationEnabled "
        "( _PyInterpreterState_GET ( ) )",
        "_PyInterpreterState_GET ( ) -> eval_frame",
    }
    if (
        len(checks) != 4
        or checks[0] not in accepted_pep523_checks
        or not all(
            any(fragment in check for check in checks)
            for fragment in required_checks
        )
    ):
        raise ValueError("Python-call installation preconditions changed")

    if execution is report.execution:
        variant = "direct-exact"
        selector = installation.selector_facts
        invariant = "exact-python-function+exact-arity+unbound-selector"
        frame_protocol = "unchecked-exact-argument-frame-transfer"
        frame_contract_index = 1
    elif execution is report.bound_method_execution:
        variant = "bound-exact"
        selector = installation.bound_method_selector_facts
        invariant = (
            "exact-bound-method+exact-python-function+exact-arity-selector"
        )
        frame_protocol = (
            "bound-method-expansion+unchecked-exact-argument-frame-transfer"
        )
        frame_contract_index = 1
    elif execution is report.general_execution:
        variant = "direct-general"
        selector = installation.general_selector_facts
        invariant = "exact-python-function+general-arity+unbound-selector"
        frame_protocol = (
            "general-argument-binding+python-exception+frame-transfer"
        )
        frame_contract_index = 2
    else:
        variant = "bound-general"
        selector = installation.bound_method_general_selector_facts
        invariant = (
            "exact-bound-method+exact-python-function+general-arity-selector"
        )
        frame_protocol = (
            "bound-method-expansion+general-binding+python-exception+frame-transfer"
        )
        frame_contract_index = 2

    recorded_inputs = (
        ("func", "self", "args")
        if variant in {"direct-exact", "direct-general"}
        else ("callable", "self", "args")
    )
    record_uop = (
        "_RECORD_CALLABLE"
        if variant in {"direct-exact", "direct-general"}
        else "_RECORD_BOUND_METHOD"
    )
    if (
        execution.fast_inputs == recorded_inputs
        and execution.macro_parts[:1] == (record_uop,)
        and execution.guard_conditions[:1]
        == ("IS_PEP523_HOOKED ( tstate )",)
    ):
        pass
    elif (
        execution.fast_inputs == ()
        and execution.macro_parts[:1] == ("unused/1",)
        and execution.guard_conditions[:1]
        == ("tstate -> interp -> eval_frame",)
    ):
        variant = f"{variant}-implicit-stack"
        frame_protocol = (
            f"{frame_protocol}+implicit-macro-stack-boundary"
        )
    else:
        raise ValueError("Python-call macro stack boundary changed")
    selector_variant = variant.removesuffix("-implicit-stack")
    expected_selector = {
        "direct-exact": (
            ("argcount == nargs + bound_method", True),
            ("bound_method", False),
        ),
        "bound-exact": (
            ("argcount == nargs + bound_method", True),
            ("bound_method", True),
        ),
        "direct-general": (
            ("argcount == nargs + bound_method", False),
            ("bound_method", False),
        ),
        "bound-general": (
            ("argcount == nargs + bound_method", False),
            ("bound_method", True),
        ),
    }[selector_variant]
    if tuple(
        (fact.condition, fact.branch_taken) for fact in selector
    ) != expected_selector:
        raise ValueError("Python-call exact/general or bound selector changed")

    dispatcher = (
        report.bound_method_dispatcher
        if selector_variant.startswith("bound-")
        else report.dispatcher
    )
    if selector_variant.startswith("bound-"):
        if (
            dispatcher.method_condition != "PyMethod_Check ( callable )"
            or dispatcher.function_condition != "PyFunction_Check ( func )"
            or dispatcher.specialize_py_call.arguments
            != ("( PyFunctionObject * ) func", "instr", "nargs", "true")
        ):
            raise ValueError("Python-call bound-method dispatcher changed")
    else:
        if (
            dispatcher.exact_function_condition
            != "PyFunction_Check ( callable )"
            or dispatcher.specialize_py_call.arguments
            != ("( PyFunctionObject * ) callable", "instr", "nargs", "false")
        ):
            raise ValueError("Python-call exact-function dispatcher changed")

    invalidation = report.invalidation
    required_mutators = {
        "PyFunction_SetDefaults",
        "PyFunction_SetVectorcall",
        "PyFunction_SetKwDefaults",
        "PyFunction_SetClosure",
        "func_set_code",
    }
    if (
        invalidation.clear_function != "func_clear_version"
        or not required_mutators.issubset(invalidation.mutators)
        or not {"func_code", "func_defaults", "vectorcall"}.issubset(
            invalidation.relevant_fields
        )
    ):
        raise ValueError("Python-call function-version invalidation changed")
    if len(report.remaining_trusted_contracts) < 4:
        raise ValueError("Python-call hybrid contract boundary changed")
    remaining_contracts = (
        report.remaining_trusted_contracts[0],
        report.remaining_trusted_contracts[frame_contract_index],
        report.remaining_trusted_contracts[3],
    )
    return ConstructionEvidence(
        evidence_kind="python-function-version-frame-entry",
        variant_id=variant,
        installation_invariant=invariant,
        producer_consumer_protocol=(
            "function-version-cache-writer-reader-join"
        ),
        stability_protocol=(
            "function-version-invalidation+default-vectorcall"
        ),
        execution_protocol=frame_protocol,
        installation_locations=(
            f"{installation.source_file}:"
            f"{installation.install_call.source_line} (specialize_py_call)",
        ),
        provenance=(
            f"{report.dispatcher.source_file}:"
            f"{dispatcher.function_source_line}:{dispatcher.function}",
            f"{installation.source_file}:{installation.cache_write.source_line}:"
            "write:func_version",
            f"{execution.source_file}:{execution.source_line}:"
            "read:func_version+frame-entry",
            f"{invalidation.source_file}:{invalidation.clear_line}:"
            "function-version-invalidation",
            *(
                f"{invalidation.source_file}:{line}:mutator-clear"
                for line in invalidation.mutator_clear_lines
            ),
        ),
        remaining_contracts=remaining_contracts,
        generic_operation="python-call-with-frame-and-exception-effects",
    )


def call_non_python_construction_evidence(
    rule: SpecializationRule,
    report: CallConstructionReport | NonPythonGeneralCallConstructionReport,
) -> ConstructionEvidence:
    """Bind the generic non-Python vectorcall fallback to its source routes."""

    if (report.cpython_version, report.commit) != (
        rule.source.cpython_version,
        rule.source.commit,
    ):
        raise ValueError("non-Python call construction revision mismatch")
    if report.schema_version not in {
        8,
        CALL_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION,
    }:
        raise ValueError("non-Python call construction schema changed")
    if rule.family != "CALL" or rule.deopt.target != "CALL":
        raise ValueError("non-Python call evidence bound to another family")

    execution = report.non_py_execution
    if (
        execution.opcode != rule.name
        or execution.opcode_number != rule.opcode
        or execution.source_file != rule.source.file
        or execution.source_line != rule.source.line
        or execution.family != rule.family
        or execution.deopt_target != rule.deopt.target
        or execution.trusted_contract != rule.fast_action.trusted_contract
        or execution.macro_parts
        != tuple(getattr(part, "name", "flush") for part in rule.parts)
        or execution.guard_conditions
        != tuple(guard.condition for guard in rule.guards)
        or execution.guard_offset_expressions
        != tuple(guard.stack_offset_expressions for guard in rule.guards)
        or execution.fast_inputs != rule.fast_action.inputs
        or execution.fast_outputs != rule.fast_action.outputs
        or execution.runtime_effects != rule.runtime_effects
    ):
        raise ValueError("non-Python call execution evidence changed")

    sites = report.non_py_installation.sites
    if len(sites) != 4:
        raise ValueError("non-Python fallback installation routes changed")
    if {site.function for site in sites} != {
        "specialize_class_call",
        "specialize_method_descriptor",
        "specialize_c_call",
        "_Py_Specialize_Call",
    }:
        raise ValueError("non-Python fallback installer set changed")
    dispatcher = tuple(
        site for site in sites if site.function == "_Py_Specialize_Call"
    )
    if len(dispatcher) != 1:
        raise ValueError("non-Python fallback dispatcher is not unique")
    expected_dispatch_facts = (
        ("PyCFunction_CheckExact ( callable )", False),
        ("PyFunction_Check ( callable )", False),
        ("PyType_Check ( callable )", False),
        ("Py_IS_TYPE ( callable , & PyMethodDescr_Type )", False),
        ("PyMethod_Check ( callable )", False),
    )
    if tuple(
        (fact.condition, fact.branch_taken)
        for fact in dispatcher[0].branch_facts
    ) != expected_dispatch_facts:
        raise ValueError("non-Python fallback dispatcher exclusions changed")
    split_report = isinstance(report, NonPythonGeneralCallConstructionReport)
    if len(report.remaining_trusted_contracts) < (2 if split_report else 5):
        raise ValueError("non-Python call hybrid contract boundary changed")

    consuming = execution.macro_parts[-1:] == ("_CHECK_PERIODIC",)
    retained = execution.macro_parts[-1:] == ("_CHECK_PERIODIC_AT_END",)
    if not (consuming or retained):
        raise ValueError("non-Python call execution protocol changed")
    return ConstructionEvidence(
        evidence_kind="non-python-general-vectorcall",
        variant_id=(
            "general-vectorcall-consuming" if consuming else "general-vectorcall"
        ),
        installation_invariant=(
            "non-python-callable-fallback-after-specialized-selector-exclusions"
        ),
        producer_consumer_protocol=(
            "no-semantic-cache+direct-installation-route"
        ),
        stability_protocol="python-function+bound-method-exclusion-guards",
        execution_protocol=(
            "pyobject-vectorcall+stackref-conversion+consuming-cleanup+"
            "periodic-exception"
            if consuming
            else "raw-vectorcall-steal+argument-shift+periodic-exception"
        ),
        installation_locations=(
            f"{dispatcher[0].source_file}:{dispatcher[0].source_line} "
            f"({dispatcher[0].function})",
        ),
        provenance=(
            *(
                f"{site.source_file}:{site.source_line}:fallback-route:"
                f"{site.function}"
                for site in sites
            ),
            f"{execution.source_file}:{execution.source_line}:"
            + (
                "consuming-pyobject-vectorcall+periodic-effect"
                if consuming
                else "raw-vectorcall+periodic-effect"
            ),
        ),
        remaining_contracts=(
            report.remaining_trusted_contracts[0 if split_report else 3],
            report.remaining_trusted_contracts[1 if split_report else 4],
        ),
        generic_operation=(
            "non-python-call-with-vectorcall-and-periodic-effects"
        ),
    )


def call_builtin_construction_evidence(
    rule: SpecializationRule,
    report: CallConstructionReport | BuiltinFastCallConstructionReport,
) -> ConstructionEvidence:
    """Bind exact-PyCFunction FASTCALL variants to source construction.

    The opcode spelling is used only to join the analyzer rule to the
    construction report.  The semantic variant comes from the installer
    switch case and the extracted helper/action protocol.
    """

    if (report.cpython_version, report.commit) != (
        rule.source.cpython_version,
        rule.source.commit,
    ):
        raise ValueError("builtin CALL construction revision mismatch")
    if report.schema_version not in {
        8,
        CALL_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION,
    }:
        raise ValueError("builtin CALL construction schema changed")
    if rule.family != "CALL" or rule.deopt.target != "CALL":
        raise ValueError("builtin CALL evidence bound to another family")

    candidates = (
        (report.builtin_execution.fast, report.builtin_installation.fast),
        (
            report.builtin_execution.fast_with_keywords,
            report.builtin_installation.fast_with_keywords,
        ),
    )
    matches = tuple(
        pair for pair in candidates if pair[0].opcode == rule.name
    )
    if len(matches) != 1:
        raise ValueError(
            f"expected one builtin CALL construction for {rule.name}, "
            f"got {len(matches)}"
        )
    execution, installation = matches[0]
    if (
        execution.opcode_number != rule.opcode
        or execution.source_file != rule.source.file
        or execution.source_line != rule.source.line
        or execution.family != rule.family
        or execution.deopt_target != rule.deopt.target
        or execution.trusted_contract != rule.fast_action.trusted_contract
        or execution.macro_parts
        != tuple(getattr(part, "name", "flush") for part in rule.parts)
        or execution.guard_conditions
        != tuple(guard.condition for guard in rule.guards)
        or execution.guard_offset_expressions
        != tuple(guard.stack_offset_expressions for guard in rule.guards)
        or execution.fast_inputs != rule.fast_action.inputs
        or execution.fast_outputs != rule.fast_action.outputs
        or execution.runtime_effects != rule.runtime_effects
    ):
        raise ValueError("builtin CALL execution evidence changed")
    if (
        installation.function != "specialize_c_call"
        or installation.branch_facts
        or len(installation.switch_cases) != 1
    ):
        raise ValueError("builtin CALL installer route changed")

    switch_case = installation.switch_cases[0]
    if switch_case == "METH_FASTCALL":
        base_variant = "builtin-fastcall"
        invariant = "exact-cfunction+METH_FASTCALL-selector"
        retained_helper = "_Py_BuiltinCallFast_StackRef"
        consuming_helper = "_PyCFunctionFast_CAST ( cfunc )"
    elif switch_case == "METH_FASTCALL | METH_KEYWORDS":
        base_variant = "builtin-fastcall-keywords"
        invariant = (
            "exact-cfunction+METH_FASTCALL-or-METH_KEYWORDS-selector"
        )
        retained_helper = "_Py_BuiltinCallFastWithKeywords_StackRef"
        consuming_helper = "_PyCFunctionFastWithKeywords_CAST"
    else:
        raise ValueError("unknown builtin CALL calling convention")
    if (
        execution.fast_outputs
        == ("callable", "self_or_null", "args")
        and retained_helper in rule.fast_action.body
    ):
        variant = base_variant
        execution_protocol = (
            "optional-self-shift+fastcall-helper+cleanup+periodic-exception"
            if switch_case == "METH_FASTCALL"
            else "optional-self-shift+fastcall-keywords-helper+cleanup+"
            "periodic-exception"
        )
    elif (
        execution.fast_outputs == ("res",)
        and consuming_helper in rule.fast_action.body
        and "STACKREFS_TO_PYOBJECTS (" in rule.fast_action.body
        and "STACKREFS_TO_PYOBJECTS_CLEANUP (" in rule.fast_action.body
        and "DECREF_INPUTS ( )" in rule.fast_action.body
    ):
        variant = f"{base_variant}-consuming"
        execution_protocol = (
            "optional-self-shift+pyobject-array-conversion+direct-cfunction+"
            "consuming-cleanup+periodic-exception"
        )
    else:
        raise ValueError(
            "builtin CALL helper/execution protocol does not match "
            "installer variant"
        )
    split_report = isinstance(report, BuiltinFastCallConstructionReport)
    if len(report.remaining_trusted_contracts) < (2 if split_report else 6):
        raise ValueError("builtin CALL hybrid contract boundary changed")

    return ConstructionEvidence(
        evidence_kind="exact-cfunction-direct-call",
        variant_id=variant,
        installation_invariant=invariant,
        producer_consumer_protocol=(
            "no-semantic-cache+specialize-c-call-route"
        ),
        stability_protocol="runtime-exact-cfunction+flags-revalidation",
        execution_protocol=execution_protocol,
        installation_locations=(
            f"{installation.source_file}:{installation.source_line} "
            f"({installation.function})",
        ),
        provenance=(
            f"{installation.source_file}:{installation.source_line}:"
            f"selector:{switch_case}",
            f"{execution.source_file}:{execution.source_line}:"
            f"exact-cfunction-guards+{variant}+cleanup+periodic-effect",
        ),
        remaining_contracts=(
            report.remaining_trusted_contracts[0 if split_report else 4],
            report.remaining_trusted_contracts[1 if split_report else 5],
        ),
        generic_operation=(
            "exact-cfunction-direct-call-with-periodic-effects"
        ),
    )


def call_method_descriptor_construction_evidence(
    rule: SpecializationRule,
    report: CallConstructionReport | MethodDescriptorCallConstructionReport,
) -> ConstructionEvidence:
    """Bind exact-method-descriptor variants to source construction.

    The opcode spelling is only the report join key.  The semantic variant is
    selected from the installer flag arm and the direct helper found in the
    extracted action body.
    """

    if (report.cpython_version, report.commit) != (
        rule.source.cpython_version,
        rule.source.commit,
    ):
        raise ValueError("method-descriptor CALL construction revision mismatch")
    if report.schema_version not in {
        8,
        CALL_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION,
    }:
        raise ValueError("method-descriptor CALL construction schema changed")
    if rule.family != "CALL" or rule.deopt.target != "CALL":
        raise ValueError("method-descriptor CALL evidence bound to another family")

    candidates = (
        (
            report.method_descriptor_execution.fast,
            report.method_descriptor_installation.fast,
        ),
        (
            report.method_descriptor_execution.fast_with_keywords,
            report.method_descriptor_installation.fast_with_keywords,
        ),
        (
            report.method_descriptor_execution.noargs,
            report.method_descriptor_installation.noargs,
        ),
        (
            report.method_descriptor_execution.one_arg,
            report.method_descriptor_installation.one_arg,
        ),
    )
    matches = tuple(pair for pair in candidates if pair[0].opcode == rule.name)
    if len(matches) != 1:
        raise ValueError(
            f"expected one method-descriptor CALL construction for {rule.name}, "
            f"got {len(matches)}"
        )
    execution, installation = matches[0]
    if (
        execution.opcode_number != rule.opcode
        or execution.source_file != rule.source.file
        or execution.source_line != rule.source.line
        or execution.family != rule.family
        or execution.deopt_target != rule.deopt.target
        or execution.trusted_contract != rule.fast_action.trusted_contract
        or execution.macro_parts
        != tuple(getattr(part, "name", "flush") for part in rule.parts)
        or execution.guard_conditions
        != tuple(guard.condition for guard in rule.guards)
        or execution.guard_offset_expressions
        != tuple(guard.stack_offset_expressions for guard in rule.guards)
        or execution.fast_inputs != rule.fast_action.inputs
        or execution.fast_outputs != rule.fast_action.outputs
        or execution.runtime_effects != rule.runtime_effects
    ):
        raise ValueError("method-descriptor CALL execution evidence changed")
    if (
        installation.function != "specialize_method_descriptor"
        or installation.branch_facts
        or len(installation.switch_cases) != 1
    ):
        raise ValueError("method-descriptor CALL installer route changed")

    switch_case = installation.switch_cases[0]
    consuming = execution.fast_outputs == ("res",)
    variants = {
        ("METH_FASTCALL", False): (
            "descriptor-fastcall",
            "exact-method-descriptor+METH_FASTCALL-selector",
            "fastcall-helper+receiver-shift+cleanup+periodic-exception",
            ("_PyCallMethodDescriptorFast_StackRef",),
        ),
        ("METH_FASTCALL | METH_KEYWORDS", False): (
            "descriptor-fastcall-keywords",
            "exact-method-descriptor+METH_FASTCALL-or-METH_KEYWORDS-selector",
            "fastcall-keywords-helper+receiver-shift+cleanup+periodic-exception",
            ("_PyCallMethodDescriptorFastWithKeywords_StackRef",),
        ),
        ("METH_NOARGS", False): (
            "descriptor-noargs",
            "exact-method-descriptor+METH_NOARGS-selector",
            "recursion-guard+noargs-trampoline+cleanup+periodic-exception",
            ("_PyCFunction_TrampolineCall ( cfunc , self , NULL )",),
        ),
        ("METH_O", False): (
            "descriptor-one-arg",
            "exact-method-descriptor+METH_O-selector",
            "recursion-guard+one-arg-trampoline+cleanup+periodic-exception",
            ("_PyCFunction_TrampolineCall ( cfunc , self , arg )",),
        ),
        ("METH_FASTCALL", True): (
            "descriptor-fastcall-consuming",
            "exact-method-descriptor+METH_FASTCALL-selector",
            "pyobject-array+direct-fastcall+consuming-cleanup+periodic-exception",
            (
                "_PyCFunctionFast_CAST ( meth -> ml_meth )",
                "STACKREFS_TO_PYOBJECTS (",
                "STACKREFS_TO_PYOBJECTS_CLEANUP (",
                "DECREF_INPUTS ( )",
            ),
        ),
        ("METH_FASTCALL | METH_KEYWORDS", True): (
            "descriptor-fastcall-keywords-consuming",
            "exact-method-descriptor+METH_FASTCALL-or-METH_KEYWORDS-selector",
            "pyobject-array+direct-fastcall-keywords+consuming-cleanup+"
            "periodic-exception",
            (
                "_PyCFunctionFastWithKeywords_CAST ( meth -> ml_meth )",
                "STACKREFS_TO_PYOBJECTS (",
                "STACKREFS_TO_PYOBJECTS_CLEANUP (",
                "DECREF_INPUTS ( )",
            ),
        ),
        ("METH_NOARGS", True): (
            "descriptor-noargs-consuming",
            "exact-method-descriptor+METH_NOARGS-selector",
            "inline-recursion-guard+noargs-trampoline+consuming-cleanup+"
            "periodic-exception",
            (
                "_PyCFunction_TrampolineCall ( cfunc , self , NULL )",
                "_Py_LeaveRecursiveCallTstate ( tstate )",
                "PyStackRef_CLOSE ( self_stackref )",
            ),
        ),
        ("METH_O", True): (
            "descriptor-one-arg-consuming",
            "exact-method-descriptor+METH_O-selector",
            "inline-recursion-guard+stackref-one-arg-trampoline+"
            "consuming-cleanup+periodic-exception",
            (
                "_PyCFunction_TrampolineCall ( cfunc , "
                "PyStackRef_AsPyObjectBorrow ( self_stackref )",
                "_Py_LeaveRecursiveCallTstate ( tstate )",
                "DECREF_INPUTS ( )",
            ),
        ),
    }
    try:
        variant, invariant, execution_protocol, helper_fragments = variants[
            (switch_case, consuming)
        ]
    except KeyError as error:
        raise ValueError(
            "unknown method-descriptor CALL calling convention"
        ) from error
    if not all(
        fragment in rule.fast_action.body for fragment in helper_fragments
    ):
        raise ValueError(
            "method-descriptor CALL helper does not match installer variant"
        )
    split_report = isinstance(report, MethodDescriptorCallConstructionReport)
    if len(report.remaining_trusted_contracts) < (2 if split_report else 7):
        raise ValueError("method-descriptor CALL hybrid contract boundary changed")

    return ConstructionEvidence(
        evidence_kind="exact-method-descriptor-direct-call",
        variant_id=variant,
        installation_invariant=invariant,
        producer_consumer_protocol=(
            "no-semantic-cache+specialize-method-descriptor-route"
        ),
        stability_protocol=(
            "runtime-exact-descriptor+flags+receiver-revalidation"
        ),
        execution_protocol=execution_protocol,
        installation_locations=(
            f"{installation.source_file}:{installation.source_line} "
            f"({installation.function})",
        ),
        provenance=(
            f"{installation.source_file}:{installation.source_line}:"
            f"selector:{switch_case}",
            f"{execution.source_file}:{execution.source_line}:"
            "exact-descriptor+flags+arity+receiver-guards+direct-call+"
            "cleanup+periodic-effect",
        ),
        remaining_contracts=(
            report.remaining_trusted_contracts[0 if split_report else 4],
            report.remaining_trusted_contracts[1 if split_report else 6],
        ),
        generic_operation=(
            "exact-method-descriptor-direct-call-with-periodic-effects"
        ),
    )


def call_fixed_purpose_construction_evidence(
    rule: SpecializationRule,
    report: (
        CallConstructionReport
        | OneArgBuiltinClassCallConstructionReport
        | FixedPurposeOneArgCallConstructionReport
    ),
) -> ConstructionEvidence:
    """Bind exact builtin-class and fixed native calls to source routes.

    Opcode spellings only join the rule to a construction-report row.  The
    selected semantic variant comes from installer branch facts and the
    extracted direct action helper.
    """

    if (report.cpython_version, report.commit) != (
        rule.source.cpython_version,
        rule.source.commit,
    ):
        raise ValueError("fixed-purpose CALL construction revision mismatch")
    if report.schema_version not in {
        8,
        CALL_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION,
    }:
        raise ValueError("fixed-purpose CALL construction schema changed")
    if rule.family != "CALL" or rule.deopt.target != "CALL":
        raise ValueError("fixed-purpose CALL evidence bound to another family")

    one_arg_candidates = ()
    if isinstance(
        report, (CallConstructionReport, OneArgBuiltinClassCallConstructionReport)
    ):
        one_arg_candidates = (
            (report.one_arg_execution.type_one, report.one_arg_installation.type_one),
            (report.one_arg_execution.str_one, report.one_arg_installation.str_one),
            (
                report.one_arg_execution.tuple_one,
                report.one_arg_installation.tuple_one,
            ),
        )
    fixed_candidates = ()
    if isinstance(
        report, (CallConstructionReport, FixedPurposeOneArgCallConstructionReport)
    ):
        fixed_candidates = (
            (
                report.fixed_purpose_execution.builtin_o,
                report.fixed_purpose_installation.builtin_o,
            ),
            (
                report.fixed_purpose_execution.length,
                report.fixed_purpose_installation.length,
            ),
        )
    matches = tuple(
        ("one-arg", execution, installation)
        for execution, installation in one_arg_candidates
        if execution.opcode == rule.name
    ) + tuple(
        ("fixed", execution, installation)
        for execution, installation in fixed_candidates
        if execution.opcode == rule.name
    )
    if len(matches) != 1:
        raise ValueError(
            f"expected one fixed-purpose CALL construction for {rule.name}, "
            f"got {len(matches)}"
        )
    group, execution, installation = matches[0]
    if (
        execution.opcode_number != rule.opcode
        or execution.source_file != rule.source.file
        or execution.source_line != rule.source.line
        or execution.family != rule.family
        or execution.deopt_target != rule.deopt.target
        or execution.trusted_contract != rule.fast_action.trusted_contract
        or execution.macro_parts
        != tuple(getattr(part, "name", "flush") for part in rule.parts)
        or execution.guard_conditions
        != tuple(guard.condition for guard in rule.guards)
        or execution.guard_offset_expressions
        != tuple(guard.stack_offset_expressions for guard in rule.guards)
        or execution.fast_inputs != rule.fast_action.inputs
        or execution.fast_outputs != rule.fast_action.outputs
        or execution.runtime_effects != rule.runtime_effects
    ):
        raise ValueError("fixed-purpose CALL execution evidence changed")

    if group == "one-arg":
        if (
            installation.function != "specialize_class_call"
            or installation.switch_cases
            or len(installation.branch_facts) < 3
            or installation.branch_facts[0].condition
            != "tp -> tp_flags & Py_TPFLAGS_IMMUTABLETYPE"
            or not installation.branch_facts[0].branch_taken
            or installation.branch_facts[1].condition
            != "nargs == 1 && oparg == 1"
            or not installation.branch_facts[1].branch_taken
        ):
            raise ValueError("one-argument builtin-class installer route changed")
        selectors = tuple(
            fact.condition
            for fact in installation.branch_facts[2:]
            if fact.branch_taken
        )
        variants = {
            "tp == & PyType_Type": (
                "builtin-class-type-one",
                "type-selector",
                "Py_TYPE ( arg_o )",
                "signal-quiescent-profile",
            ),
            "tp == & PyUnicode_Type": (
                "builtin-class-str-one",
                "str-selector",
                "PyObject_Str ( arg_o )",
                "periodic-exception",
            ),
            "tp == & PyTuple_Type": (
                "builtin-class-tuple-one",
                "tuple-selector",
                "PySequence_Tuple ( arg_o )",
                "periodic-exception",
            ),
        }
        if len(selectors) != 1 or selectors[0] not in variants:
            raise ValueError("unknown one-argument builtin-class selector")
        variant, selector, helper, final_protocol = variants[selectors[0]]
        if helper not in rule.fast_action.body:
            raise ValueError(
                "one-argument builtin-class helper does not match installer"
            )
        split_report = isinstance(
            report, OneArgBuiltinClassCallConstructionReport
        )
        if len(report.remaining_trusted_contracts) < (1 if split_report else 8):
            raise ValueError("one-argument builtin-class contract boundary changed")
        return ConstructionEvidence(
            evidence_kind="exact-builtin-class-one-arg",
            variant_id=variant,
            installation_invariant=(
                "immutable-exact-builtin-class+nargs-one+oparg-one+"
                + selector
            ),
            producer_consumer_protocol=(
                "no-semantic-cache+specialize-class-call-route"
            ),
            stability_protocol=(
                "runtime-null-self+exact-builtin-identity-revalidation"
            ),
            execution_protocol=(
                "one-arg-direct-helper+" + final_protocol
            ),
            installation_locations=(
                f"{installation.source_file}:{installation.source_line} "
                f"({installation.function})",
            ),
            provenance=(
                f"{installation.source_file}:{installation.source_line}:"
                f"selector:{selectors[0]}+nargs/oparg-one",
                f"{execution.source_file}:{execution.source_line}:"
                "null-self+callable-identity+direct-one-arg-action",
            ),
            remaining_contracts=(
                report.remaining_trusted_contracts[0 if split_report else 7],
            ),
            generic_operation="exact-builtin-class-one-arg-direct-call",
        )

    fixed = report.fixed_purpose_installation
    checks = (
        (
            fixed.function_nonnull_check,
            "PyCFunction_GET_FUNCTION ( callable ) == NULL",
            "1",
            "SPEC_FAIL_OTHER",
        ),
        (
            fixed.one_argument_check,
            "nargs != 1",
            "1",
            "SPEC_FAIL_WRONG_NUMBER_ARGUMENTS",
        ),
        (
            fixed.len_selector_check,
            "callable == interp -> callable_cache . len && "
            "instr -> op . arg == 1",
            "0",
            None,
        ),
    )
    if fixed.function != "specialize_c_call":
        raise ValueError("fixed native CALL installer function changed")
    for check, condition, failure_return, specialization_failure in checks:
        if (
            check.condition != condition
            or check.success_assumption != f"not ({condition})"
            or check.failure_return != failure_return
            or check.specialization_failure != specialization_failure
            or check.feature_condition
        ):
            raise ValueError("fixed native CALL dominating check changed")
    if not (
        fixed.function_nonnull_check.source_line
        < fixed.one_argument_check.source_line
        < fixed.len_selector_check.source_line
        < fixed.length.source_line
        < fixed.builtin_o.source_line
    ):
        raise ValueError("fixed native CALL dominance order changed")
    selector_condition = fixed.len_selector_check.condition
    if (
        installation.function != "specialize_c_call"
        or installation.switch_cases != ("METH_O",)
        or len(installation.branch_facts) != 1
        or installation.branch_facts[0].condition != selector_condition
    ):
        raise ValueError("fixed native CALL selector route changed")
    split_report = isinstance(report, FixedPurposeOneArgCallConstructionReport)
    if len(report.remaining_trusted_contracts) < (2 if split_report else 10):
        raise ValueError("fixed native CALL contract boundary changed")

    if installation.branch_facts[0].branch_taken:
        variant = "fixed-len-one"
        invariant = (
            "nonnull-cfunction+nargs-one+METH_O+"
            "positive-len-identity-and-oparg-one"
        )
        cache_protocol = "interpreter-len-identity+specialize-c-call-route"
        stability = "runtime-null-self+len-callable-identity-revalidation"
        execution_protocol = (
            "length-helper+exact-int-box+signal-quiescent-profile"
        )
        fragments = ("PyObject_Length ( arg_o )", "PyLong_FromSsize_t ( len_i )")
        contract = report.remaining_trusted_contracts[1 if split_report else 9]
    else:
        variant = "fixed-builtin-o"
        invariant = (
            "nonnull-cfunction+nargs-one+METH_O+negative-len-selector"
        )
        cache_protocol = "no-semantic-cache+specialize-c-call-route"
        stability = (
            "runtime-exact-cfunction+flags+arity+recursion-revalidation"
        )
        execution_protocol = (
            "METH_O-trampoline+recursion-leave+periodic-exception"
        )
        fragments = (
            "PyCFunction_GET_FUNCTION ( callable_o )",
            "_PyCFunction_TrampolineCall",
            "_Py_LeaveRecursiveCallTstate",
        )
        contract = report.remaining_trusted_contracts[0 if split_report else 8]
    if any(fragment not in rule.fast_action.body for fragment in fragments):
        raise ValueError("fixed native CALL helper does not match installer")
    return ConstructionEvidence(
        evidence_kind="fixed-purpose-native-call",
        variant_id=variant,
        installation_invariant=invariant,
        producer_consumer_protocol=cache_protocol,
        stability_protocol=stability,
        execution_protocol=execution_protocol,
        installation_locations=(
            f"{installation.source_file}:{installation.source_line} "
            f"({installation.function})",
        ),
        provenance=(
            f"{installation.source_file}:{installation.source_line}:"
            f"METH_O+len-selector:{installation.branch_facts[0].branch_taken}",
            f"{execution.source_file}:{execution.source_line}:"
            "fixed-purpose-guards+direct-action+effects",
        ),
        remaining_contracts=(contract,),
        generic_operation="fixed-purpose-native-one-arg-call",
    )


def call_purpose_construction_evidence(
    rule: SpecializationRule,
    report: CallPurposeConstructionReport,
) -> ConstructionEvidence:
    """Join observable fixed-purpose CALLs to installer and generic CALL facts."""

    if report.schema_version != CALL_PURPOSE_CONSTRUCTION_SCHEMA_VERSION:
        raise ValueError("call-purpose construction schema changed")
    if (report.cpython_version, report.commit) != (
        rule.source.cpython_version,
        rule.source.commit,
    ):
        raise ValueError("call-purpose construction revision mismatch")
    if (
        report.bytecode_source_file != "Python/bytecodes.c"
        or report.specialization_source_file != "Python/specialize.c"
        or rule.family != "CALL"
        or rule.deopt.target != "CALL"
    ):
        raise ValueError("call-purpose source ownership changed")
    if not generic_call_evidence_is_supported(report.generic_call):
        raise ValueError("generic CALL observation protocol changed")
    executions = tuple(item for item in report.execution if item.target == rule.name)
    installations = tuple(
        item for item in report.installations if item.target == rule.name
    )
    if len(executions) != 1 or len(installations) != 1:
        raise ValueError("call-purpose report does not uniquely bind this rule")
    execution, installation = executions[0], installations[0]
    if (
        execution.source_line != rule.source.line
        or execution.opcode != rule.opcode
        or execution.family != rule.family
        or execution.deopt_target != rule.deopt.target
        or execution.macro_parts
        != tuple(getattr(part, "name", "flush") for part in rule.parts)
        or execution.guards
        != tuple(
            (guard.uop, guard.condition, guard.stack_offset_expressions)
            for guard in rule.guards
        )
        or execution.runtime_effects != rule.runtime_effects
        or execution.trusted_contract != rule.fast_action.trusted_contract
    ):
        raise ValueError("call-purpose execution evidence changed")
    retained_routes = {
        "specialize_class_call": (
            (
                ("tp -> tp_flags & Py_TPFLAGS_IMMUTABLETYPE", True),
                ("tp -> tp_vectorcall != NULL", True),
            ),
            (),
        ),
        "specialize_c_call": (
            (
                ("nargs == 2", True),
                (
                    "callable == interp -> callable_cache . isinstance && instr -> op . arg == 2",
                    True,
                ),
            ),
            ("METH_FASTCALL",),
        ),
        "specialize_method_descriptor": (
            (
                ("( PyObject * ) descr == list_append && oparg == 1", True),
                ("PyList_CheckExact ( self_or_null )", True),
            ),
            ("METH_O",),
        ),
    }
    consuming_routes = {
        "specialize_class_call": retained_routes["specialize_class_call"],
        "specialize_c_call": (
            (
                ("nargs == 2", True),
                ("callable == interp -> callable_cache . isinstance", True),
            ),
            ("METH_FASTCALL",),
        ),
        "specialize_method_descriptor": (
            (
                (
                    "( PyObject * ) descr == list_append && oparg == 1 && pop",
                    True,
                ),
            ),
            ("METH_O",),
        ),
    }
    routes = (
        retained_routes
        if installation.protocol == "retained-split-guards"
        else consuming_routes
        if installation.protocol == "consuming-inline-guards"
        else {}
    )
    expected_route = routes.get(installation.function)
    actual_facts = tuple(
        (fact.condition, fact.branch_taken) for fact in installation.branch_facts
    )
    if (
        installation.source_file != "Python/specialize.c"
        or installation.resolution != "direct"
        or expected_route is None
        or (actual_facts, installation.switch_cases) != expected_route
    ):
        raise ValueError("call-purpose installer route changed")
    body = rule.fast_action.body
    if (
        installation.function == "specialize_class_call"
        and execution.has_periodic_check
        and not execution.observes_heap
        and "_Py_CallBuiltinClass_StackRef" in body
        and execution.protocol == "retained-split-guards"
    ):
        variant = "observable-builtin-class"
        installation_invariant = (
            "immutable-type+vectorcall+specialize-class-call-route"
        )
        cache_protocol = "no-semantic-cache+generic-call-observation"
        stability = "runtime-type+vectorcall-revalidation"
        protocol = "builtin-class-helper+periodic-exception"
        contract_indexes = (0, 3)
    elif (
        installation.function == "specialize_class_call"
        and execution.has_periodic_check
        and not execution.observes_heap
        and "tp -> tp_vectorcall" in body
        and "DECREF_INPUTS ( )" in body
        and execution.protocol == "consuming-inline-guards"
    ):
        variant = "observable-builtin-class-consuming"
        installation_invariant = (
            "immutable-type+vectorcall+specialize-class-call-route"
        )
        cache_protocol = "no-semantic-cache+generic-call-observation"
        stability = "runtime-type+vectorcall-revalidation"
        protocol = "builtin-class-direct-vectorcall+consuming+periodic-exception"
        contract_indexes = (0, 3)
    elif (
        installation.function == "specialize_c_call"
        and not execution.has_periodic_check
        and not execution.observes_heap
        and "PyObject_IsInstance" in body
        and execution.protocol == "retained-split-guards"
    ):
        variant = "observable-isinstance"
        installation_invariant = (
            "nargs-two+interpreter-isinstance-identity+specialize-c-call-route"
        )
        cache_protocol = "interpreter-callable-identity+generic-call-observation"
        stability = "runtime-null-marker+isinstance-identity-revalidation"
        protocol = "isinstance-helper+signal-quiescent-profile"
        contract_indexes = (0, 1, 3)
    elif (
        installation.function == "specialize_c_call"
        and not execution.has_periodic_check
        and not execution.observes_heap
        and "PyObject_IsInstance" in body
        and "total_args != 2" in body
        and execution.protocol == "consuming-inline-guards"
    ):
        variant = "observable-isinstance-consuming"
        installation_invariant = (
            "total-nargs-two+interpreter-isinstance-identity+specialize-c-call-route"
        )
        cache_protocol = "interpreter-callable-identity+generic-call-observation"
        stability = "runtime-total-arity+isinstance-identity-revalidation"
        protocol = "isinstance-helper+consuming+signal-quiescent-profile"
        contract_indexes = (0, 1, 3)
    elif (
        installation.function == "specialize_method_descriptor"
        and not execution.has_periodic_check
        and execution.observes_heap
        and "_PyList_AppendTakeRef" in body
        and execution.protocol == "retained-split-guards"
    ):
        variant = "observable-list-append"
        installation_invariant = (
            "list-append-descriptor+oparg-one+exact-list-receiver"
        )
        cache_protocol = (
            "interpreter-list-append-identity+generic-call-observation"
        )
        stability = (
            "runtime-callable+nonnull-self+exact-list+lock-revalidation"
        )
        protocol = (
            "locked-list-mutation+heap-observation+signal-quiescent-profile"
        )
        contract_indexes = (0, 1, 2, 3)
    elif (
        installation.function == "specialize_method_descriptor"
        and not execution.has_periodic_check
        and execution.observes_heap
        and "_PyList_AppendTakeRef" in body
        and "PyList_Check ( self_o )" in body
        and execution.protocol == "consuming-inline-guards"
    ):
        variant = "observable-list-append-consuming"
        installation_invariant = (
            "list-append-descriptor+oparg-one+list-compatible-receiver"
        )
        cache_protocol = (
            "interpreter-list-append-identity+generic-call-observation"
        )
        stability = (
            "runtime-callable+nonnull-self+list-compatible+lock-revalidation"
        )
        protocol = (
            "locked-list-mutation+consuming+heap-observation+"
            "signal-quiescent-profile"
        )
        contract_indexes = (0, 1, 2, 3)
    else:
        raise ValueError("unknown call-purpose semantic variant")
    if len(report.remaining_trusted_contracts) != 4:
        raise ValueError("call-purpose trusted boundary registry changed")
    failure_targets = tuple(
        item.target for item in report.verification_failure_regions
    )
    expected_failure_scope = (
        "outside_initial_signal_quiescent_profile"
        if report.generic_call.periodic_suppression_condition is None
        else (
            "outside_initial_signal_quiescent_profile_when_"
            "previous_opcode_is_not_load_special"
        )
    )
    if (
        failure_targets != (CALL_PURPOSE_ISINSTANCE, CALL_PURPOSE_LIST_APPEND)
        or any(
            item.scope != expected_failure_scope
            for item in report.verification_failure_regions
        )
    ):
        raise ValueError("call-purpose profile failure regions changed")
    return ConstructionEvidence(
        evidence_kind="fixed-purpose-observable-call",
        variant_id=variant,
        installation_invariant=installation_invariant,
        producer_consumer_protocol=cache_protocol,
        stability_protocol=stability,
        execution_protocol=protocol,
        installation_locations=(
            f"{installation.source_file}:{installation.source_line} "
            f"({installation.function})",
        ),
        provenance=(
            f"{installation.source_file}:{installation.source_line}:installer-route",
            f"{report.bytecode_source_file}:{execution.source_line}:guards+action+effects",
            f"{report.bytecode_source_file}:{report.generic_call.source_line}:generic-instrumented-call",
            f"{report.generic_call.periodic_definition_source_file}:"
            f"{report.generic_call.periodic_definition_line}:"
            f"generic-periodic-helper:{report.generic_call.periodic_helper}:"
            f"suppression={report.generic_call.periodic_suppression_condition or 'none'}",
        ),
        remaining_contracts=tuple(
            report.remaining_trusted_contracts[index]
            for index in contract_indexes
        ),
        generic_operation="fixed-purpose-call-with-heap-and-periodic-effects",
    )


def call_alloc_init_construction_evidence(
    rule: SpecializationRule,
    report: FinalRulesReport | CallAllocInitConstructionReport,
) -> ConstructionEvidence:
    """Bind cached allocation/init frame entry to cross-file cache evidence."""

    if report.schema_version != 1:
        raise ValueError("alloc-init construction schema changed")
    if (report.cpython_version, report.commit) != (
        rule.source.cpython_version,
        rule.source.commit,
    ):
        raise ValueError("alloc-init construction revision mismatch")
    source = report.call_alloc_init
    if (
        rule.family != "CALL"
        or rule.deopt.target != "CALL"
        or source.target != rule.name
        or source.source_file != rule.source.file
        or source.source_line != rule.source.line
        or source.opcode != rule.opcode
        or source.family != rule.family
        or source.deopt_target != rule.deopt.target
        or source.macro_parts
        != tuple(getattr(part, "name", "flush") for part in rule.parts)
        or source.guards != tuple(guard.condition for guard in rule.guards)
        or source.effects
        != tuple(
            f"{effect.uop}:{effect.primitive}:{effect.classification}"
            for effect in rule.runtime_effects
        )
        or source.trusted_contract != rule.fast_action.trusted_contract
    ):
        raise ValueError("alloc-init execution evidence changed")
    if report.call_installer_fragments != (
        "get_init_for_simple_managed_python_class(tp, &tp_version)",
        "_PyType_CacheInitForSpecialization(",
        "write_u32(cache->func_version, tp_version)",
        "specialize(instr, CALL_ALLOC_AND_ENTER_INIT)",
    ):
        raise ValueError("alloc-init installer/cache writer changed")
    if (
        report.call_installation_source_file != "Python/specialize.c"
        or report.call_installation_function != "specialize_class_call"
        or report.call_installation_line <= 0
    ):
        raise ValueError("alloc-init installation provenance changed")
    if report.type_cache_fragments != (
        "tp_version_tag == tp_version",
        "FT_ATOMIC_STORE_PTR_RELEASE(type->_spec_cache.init, init)",
    ):
        raise ValueError("alloc-init type-cache protocol changed")
    if report.init_cleanup_fragments != (
        "EXIT_INIT_CHECK, 0",
        "RETURN_VALUE, 0",
        "__init__() should return None",
        "PyType_GenericAlloc(tp, 0)",
        "FT_ATOMIC_LOAD_PTR_ACQUIRE(cls->_spec_cache.init)",
    ):
        raise ValueError("alloc-init cleanup/frame protocol changed")
    if isinstance(report, CallAllocInitConstructionReport):
        if len(report.remaining_trusted_contracts) != 2:
            raise ValueError("alloc-init trusted boundary registry changed")
        remaining_contracts = report.remaining_trusted_contracts
    else:
        if len(report.remaining_trusted_contracts) != 3:
            raise ValueError("alloc-init trusted boundary registry changed")
        remaining_contracts = (
            report.remaining_trusted_contracts[1],
            report.remaining_trusted_contracts[2],
        )
    protocol_variant = getattr(report, "protocol", "retained-split-guards")
    if protocol_variant == "retained-split-guards":
        variant_id = "cached-init-frame-entry"
        stability_protocol = (
            "runtime-type-version+pep523+recursion+stack-space-revalidation"
        )
        execution_protocol = (
            "generic-allocation+python-init-frame+exit-init-check+"
            "two-frame-accounting"
        )
    elif protocol_variant == "consuming-inline-guards":
        variant_id = "cached-init-frame-entry-consuming"
        stability_protocol = (
            "runtime-type-version+pep523+stack-space-revalidation"
        )
        execution_protocol = (
            "generic-allocation+python-init-frame+exit-init-check+"
            "two-frame-accounting-consuming"
        )
    else:
        raise ValueError("alloc-init execution protocol changed")
    return ConstructionEvidence(
        evidence_kind="call-alloc-init-construction",
        variant_id=variant_id,
        installation_invariant=(
            "simple-managed-python-class+cached-init-function+type-version"
        ),
        producer_consumer_protocol=(
            "type-init-cache-acquire+func-version-read+init-cleanup-shim"
        ),
        stability_protocol=stability_protocol,
        execution_protocol=execution_protocol,
        installation_locations=(
            f"{report.call_installation_source_file}:"
            f"{report.call_installation_line} "
            f"({report.call_installation_function})",
        ),
        provenance=(
            f"{source.source_file}:{source.source_line}:expanded-alloc-init-frame-entry",
            "Python/specialize.c:init-cache-writer+cleanup-shim",
            "Objects/typeobject.c:type-versioned-init-cache",
        ),
        remaining_contracts=remaining_contracts,
        generic_operation="class-call-with-init-frame-and-cleanup-effects",
    )


def call_extended_construction_evidence(
    rule: SpecializationRule,
    *,
    call_kw_report: (
        CallKwConstructionReport
        | PythonFrameCallKwConstructionReport
        | BoundMethodCallKwConstructionReport
        | NonPythonCallKwConstructionReport
        | None
    ) = None,
    call_ex_report: CallExConstructionReport | None = None,
) -> ConstructionEvidence:
    """Bind keyword/extended Python calls to recursion-aware construction.

    The variant is selected from the extracted family, frame expansion, and
    recursion guard.  Opcode spellings are used only to join a rule to the
    corresponding source-report row.
    """

    revision = (rule.source.cpython_version, rule.source.commit)
    if rule.family == "CALL_KW":
        if call_kw_report is None:
            raise ValueError("CALL_KW construction report is missing")
        report = call_kw_report
        if (report.cpython_version, report.commit) != revision:
            raise ValueError("CALL_KW construction revision mismatch")
        if rule.deopt.target != "CALL_KW":
            raise ValueError("CALL_KW deopt target changed")
        if isinstance(report, CallKwConstructionReport):
            if report.schema_version != 2:
                raise ValueError("unsupported CALL_KW construction schema")
            matches = tuple(
                item for item in report.execution if item.target == rule.name
            )
            paths = tuple(
                path
                for path in report.installer.paths
                if path.target == rule.name
            )
            results = tuple(
                item
                for item in report.verification_results
                if item.target == rule.name
            )
            if len(matches) != 1 or len(paths) != 1 or len(results) != 1:
                raise ValueError(
                    "CALL_KW source report does not uniquely bind this rule"
                )
            execution, path, result = matches[0], paths[0], results[0]
            generic = report.generic_recursion
            invalidation = report.invalidation
            installer_source_file = report.installer.source_file
            contracts_available = report.remaining_trusted_contracts
            cache_layout = report.cache_layout
        elif isinstance(
            report,
            (
                PythonFrameCallKwConstructionReport,
                BoundMethodCallKwConstructionReport,
                NonPythonCallKwConstructionReport,
            ),
        ):
            if (
                report.schema_version
                != CALL_KW_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION
            ):
                raise ValueError("unsupported CALL_KW capability schema")
            if (
                report.execution.target != rule.name
                or report.installation.target != rule.name
                or report.verification_result.target != rule.name
            ):
                raise ValueError(
                    "CALL_KW capability report is bound to another rule"
                )
            execution = report.execution
            path = report.installation
            result = report.verification_result
            generic = getattr(report, "generic_recursion", None)
            invalidation = getattr(report, "invalidation", None)
            installer_source_file = report.installer_source_file
            contracts_available = report.remaining_trusted_contracts
            cache_layout = getattr(report, "cache_layout", ())
        else:
            raise ValueError("unsupported CALL_KW construction report type")
        if (
            execution.source_line != rule.source.line
            or execution.family != rule.family
            or execution.deopt_target != rule.deopt.target
            or execution.trusted_contract != rule.fast_action.trusted_contract
            or execution.macro_parts
            != tuple(getattr(part, "name", "flush") for part in rule.parts)
            or tuple(condition for _, condition, _ in execution.guards)
            != tuple(guard.condition for guard in rule.guards)
            or execution.runtime_effects != rule.runtime_effects
            or execution.fast_action_kind != rule.fast_action.kind
            or execution.fast_action_uop != rule.fast_action.uop
            or execution.fast_inputs != rule.fast_action.inputs
            or execution.fast_outputs != rule.fast_action.outputs
        ):
            raise ValueError("CALL_KW execution evidence changed")
        if generic is not None and tuple(
            (field.name, field.offset, field.size) for field in cache_layout
        ) != (("counter", 0, 1), ("func_version", 1, 2)):
            raise ValueError("CALL_KW function-version cache layout changed")
        python_frame_evidence_ok = generic is not None and all(
            (
                generic.generic_uses_inline_frame_entry,
                generic.generic_entry_checks_recursion,
                generic.specialized_push_decrements_without_check,
            )
        )
        python_stability_evidence_ok = (
            invalidation is not None
            and invalidation.clear_function == "func_clear_version"
            and len(contracts_available) in {3, 4}
        )
        bound = any("_EXPAND_METHOD_KW" == part for part in execution.macro_parts)
        recorded_execution_variants = {
            "keyword-python",
            "keyword-bound-method",
            "keyword-bound-python",
        }
        implicit_execution_variants = {
            "keyword-python-implicit-stack",
            "keyword-bound-method-implicit-stack",
            "keyword-bound-python-implicit-stack",
        }
        if execution.variant_id in {
            "keyword-non-python",
            "keyword-non-python-consuming",
        }:
            implicit_stack = False
        elif (
            execution.variant_id in recorded_execution_variants
            and execution.fast_inputs
            == ("func", "self", "args", "kwnames")
            and execution.macro_parts[:1] == ("_RECORD_CALLABLE_KW",)
            and execution.guards[:1]
            == (("_CHECK_PEP_523", "IS_PEP523_HOOKED ( tstate )", ()),)
        ):
            implicit_stack = False
        elif (
            execution.variant_id in implicit_execution_variants
            and execution.fast_inputs == ()
            and execution.macro_parts[:1] == ("unused/1",)
            and execution.guards[:1]
            == (("_CHECK_PEP_523", "tstate -> interp -> eval_frame", ()),)
        ):
            implicit_stack = True
        else:
            raise ValueError("CALL_KW Python-frame macro stack boundary changed")
        if (
            execution.has_recursion_guard
            and bound
            and result.status == "proved"
        ):
            if not python_frame_evidence_ok:
                raise ValueError("CALL_KW generic recursion evidence changed")
            if not python_stability_evidence_ok:
                raise ValueError("CALL_KW stability/contract evidence changed")
            variant = "keyword-bound-python"
            evidence_kind = "python-keyword-frame-entry"
            installation = (
                "exact-bound-method+python-function+keyword-frame-selector"
            )
            execution_protocol = (
                "bound-method-keyword-binding+recursion-guard+frame-transfer"
            )
            generic_operation = (
                "python-keyword-call-with-frame-and-exception-effects"
            )
            failure = None
        elif (
            execution.has_recursion_guard
            and not bound
            and result.status == "proved"
        ):
            if not python_frame_evidence_ok:
                raise ValueError("CALL_KW generic recursion evidence changed")
            if not python_stability_evidence_ok:
                raise ValueError("CALL_KW stability/contract evidence changed")
            variant = "keyword-direct-python"
            evidence_kind = "python-keyword-frame-entry"
            installation = "exact-python-function+keyword-frame-selector"
            execution_protocol = (
                "keyword-argument-binding+recursion-guard+frame-transfer"
            )
            generic_operation = (
                "python-keyword-call-with-frame-and-exception-effects"
            )
            failure = None
        elif (
            not execution.has_recursion_guard
            and bound
            and result.status == "refuted"
            and result.missing_source_guard == "_CHECK_RECURSION_REMAINING"
        ):
            if not python_frame_evidence_ok:
                raise ValueError("CALL_KW generic recursion evidence changed")
            if not python_stability_evidence_ok:
                raise ValueError("CALL_KW stability/contract evidence changed")
            variant = "keyword-bound-missing-recursion"
            evidence_kind = "python-frame-entry-missing-recursion-guard"
            installation = "exact-bound-method+python-function+keyword-frame-selector"
            execution_protocol = (
                "bound-method-keyword-binding+unchecked-recursion-frame-transfer"
            )
            generic_operation = "python-frame-entry-recursion-observation"
            failure = (
                "CallKwBoundMethodConstructionExtracted."
                "source_call_kw_bound_method_refinement_refuted",
                "exact bound method with a Python function, PEP 523 disabled, "
                "well-formed keyword-call stack, and py_recursion_remaining = 0",
                "RecursionError at generic inline-frame entry",
                "frame entry through unchecked _PUSH_FRAME",
            )
        elif (
            execution.variant_id in {
                "keyword-non-python",
                "keyword-non-python-consuming",
            }
            and not execution.has_recursion_guard
            and not bound
            and result.status == "proved"
            and len(path.branch_facts) == 2
            and all(not fact.branch_taken for fact in path.branch_facts)
            and any(
                "PyFunction_Check" in fact.condition
                for fact in path.branch_facts
            )
            and any(
                "PyMethod_Check" in fact.condition
                for fact in path.branch_facts
            )
        ):
            if len(contracts_available) not in {3, 4}:
                raise ValueError("CALL_KW non-Python contract evidence changed")
            consuming_non_python = (
                execution.variant_id == "keyword-non-python-consuming"
            )
            variant = (
                "keyword-non-python-vectorcall-consuming"
                if consuming_non_python
                else "keyword-non-python-vectorcall"
            )
            evidence_kind = "non-python-keyword-vectorcall"
            installation = "non-python-callable+keyword-vectorcall-selector"
            execution_protocol = (
                "pyobject-keyword-vectorcall+stackref-conversion+"
                "consuming-cleanup+periodic-exception"
                if consuming_non_python
                else "raw-keyword-vectorcall+periodic-exception"
            )
            generic_operation = (
                "non-python-keyword-call-with-vectorcall-and-periodic-effects"
            )
            failure = None
        else:
            raise ValueError("CALL_KW rule is outside the Python frame template slice")
        if implicit_stack and variant in {
            "keyword-direct-python",
            "keyword-bound-python",
            "keyword-bound-missing-recursion",
        }:
            variant = f"{variant}-implicit-stack"
            execution_protocol = (
                f"{execution_protocol}+implicit-macro-stack-boundary"
            )
        if variant in {
            "keyword-non-python-vectorcall",
            "keyword-non-python-vectorcall-consuming",
        }:
            provenance = (
                f"{installer_source_file}:{path.source_line}:{path.function}",
                f"{execution.source_file}:{execution.source_line}:"
                + (
                    "consuming-pyobject-keyword-vectorcall"
                    if variant.endswith("-consuming")
                    else "raw-keyword-vectorcall"
                ),
                *(
                    f"{execution.source_file}:{effect.source_line}:"
                    f"{effect.primitive}:{effect.classification}"
                    for effect in execution.runtime_effects
                ),
            )
        else:
            if generic is None or invalidation is None:
                raise ValueError("CALL_KW Python-frame evidence is incomplete")
            provenance = (
                f"{installer_source_file}:{path.source_line}:{path.function}",
                f"{execution.source_file}:{execution.source_line}:frame-entry",
                f"{generic.bytecode_source_file}:{generic.generic_op_line}:generic-recursion-check",
                f"{generic.bytecode_source_file}:{generic.push_frame_line}:unchecked-push-frame",
                f"{invalidation.source_file}:{invalidation.clear_line}:function-version-clear",
            )
        installation_location = (
            f"{installer_source_file}:{path.source_line} ({path.function})"
        )
        if variant in {
            "keyword-non-python-vectorcall",
            "keyword-non-python-vectorcall-consuming",
        }:
            contracts = (
                contracts_available[1:4]
                if len(contracts_available) == 4
                else contracts_available
            )
            producer = "no-semantic-cache+source-branch-selector"
            stability = "python-function+bound-method-exclusion-guards"
        else:
            contracts = (
                contracts_available[:3]
                if len(contracts_available) == 4
                else contracts_available
            )
            producer = "function-version-cache-writer-reader-join"
            stability = "function-version-invalidation+default-vectorcall"
    elif rule.family == "CALL_FUNCTION_EX":
        if call_ex_report is None:
            raise ValueError("CALL_FUNCTION_EX construction report is missing")
        report = call_ex_report
        if report.schema_version != 2:
            raise ValueError("unsupported CALL_FUNCTION_EX construction schema")
        if (report.cpython_version, report.commit) != revision:
            raise ValueError("CALL_FUNCTION_EX construction revision mismatch")
        if rule.deopt.target != "CALL_FUNCTION_EX":
            raise ValueError("CALL_FUNCTION_EX deopt target changed")
        matches = tuple(item for item in report.execution if item.target == rule.name)
        paths = tuple(path for path in report.installer.paths if path.target == rule.name)
        results = tuple(
            item for item in report.verification_results if item.target == rule.name
        )
        regions = tuple(
            item for item in report.verification_failure_regions
            if item.target == rule.name
        )
        if not (len(matches) == len(paths) == len(results) == 1):
            raise ValueError("CALL_FUNCTION_EX report does not uniquely bind this rule")
        execution, path, result = matches[0], paths[0], results[0]
        if (
            execution.source_line != rule.source.line
            or execution.family != rule.family
            or execution.deopt_target != rule.deopt.target
            or execution.trusted_contract != rule.fast_action.trusted_contract
            or execution.macro_parts
            != tuple(getattr(part, "name", "flush") for part in rule.parts)
            or tuple(condition for _, condition, _ in execution.guards)
            != tuple(guard.condition for guard in rule.guards)
        ):
            raise ValueError("CALL_FUNCTION_EX execution evidence changed")
        generic = report.generic_execution
        if execution.variant_id == "extended-python-guarded":
            if (
                regions
                or not execution.has_recursion_guard
                or not execution.callargs_conversion_before_callable_guard
                or result.status != "proved"
                or result.missing_source_guard is not None
                or not all(
                    (
                        generic.generic_uses_inline_frame_entry,
                        generic.generic_entry_checks_recursion,
                        generic.specialized_push_decrements_without_check,
                        generic.tuple_conversion_argument_preservation_contract_required,
                    )
                )
            ):
                raise ValueError("guarded CALL_FUNCTION_EX evidence changed")
            variant = "extended-python-guarded"
            evidence_kind = "python-extended-frame-entry"
            installation = (
                "exact-python-function+default-vectorcall+extended-call-selector"
            )
            execution_protocol = (
                "tuple-normalization+extended-binding+"
                "recursion-guard+frame-transfer"
            )
            generic_operation = (
                "python-extended-call-with-frame-and-exception-effects"
            )
            failure = None
            provenance = (
                f"{report.installer.source_file}:{path.source_line}:{path.function}",
                f"{execution.source_file}:{execution.source_line}:tuple+guarded-frame-entry",
                f"{generic.bytecode_source_file}:{generic.generic_call_line}:generic-recursion-check",
                f"{generic.bytecode_source_file}:{generic.push_frame_line}:guarded-push-frame",
                f"{generic.ceval_macro_source_file}:{generic.enter_recursive_line}:recursive-entry",
            )
            contracts = report.remaining_trusted_contracts[:3]
            producer = "exact-python-selector-no-cache"
            stability = "default-vectorcall-selector+source-stack-precondition"
        elif execution.variant_id == "extended-python":
            if (
                len(regions) != 1
                or execution.has_recursion_guard
                or not execution.callargs_conversion_before_callable_guard
                or result.status != "refuted"
                or result.missing_source_guard != "_CHECK_RECURSION_REMAINING"
                or regions[0].bug_classification
                or not all(
                    (
                        generic.generic_uses_inline_frame_entry,
                        generic.generic_entry_checks_recursion,
                        generic.specialized_push_decrements_without_check,
                        generic.tuple_conversion_argument_preservation_contract_required,
                    )
                )
            ):
                raise ValueError("CALL_FUNCTION_EX failure evidence changed")
            region = regions[0]
            variant = "extended-python-missing-recursion"
            evidence_kind = "python-frame-entry-missing-recursion-guard"
            installation = (
                "exact-python-function+default-vectorcall+extended-call-selector"
            )
            execution_protocol = (
                "tuple-normalization+extended-binding+"
                "unchecked-recursion-frame-transfer"
            )
            generic_operation = "python-frame-entry-recursion-observation"
            failure = (
                region.witness_theorem,
                region.state_predicate,
                region.generic_observation,
                region.specialized_observation,
            )
            provenance = (
                f"{report.installer.source_file}:{path.source_line}:{path.function}",
                f"{execution.source_file}:{execution.source_line}:tuple+frame-entry",
                f"{generic.bytecode_source_file}:{generic.generic_call_line}:generic-recursion-check",
                f"{generic.bytecode_source_file}:{generic.push_frame_line}:unchecked-push-frame",
                f"{generic.ceval_macro_source_file}:{generic.enter_recursive_line}:recursive-entry",
            )
            contracts = report.remaining_trusted_contracts[:3]
            producer = "exact-python-selector-no-cache"
            stability = "default-vectorcall-selector+source-stack-precondition"
        elif execution.variant_id == "extended-non-python":
            if (
                regions
                or execution.has_recursion_guard
                or execution.callargs_conversion_before_callable_guard
                or result.status != "proved"
                or not generic.tuple_conversion_argument_preservation_contract_required
                or len(report.remaining_trusted_contracts) != 5
            ):
                raise ValueError("CALL_FUNCTION_EX non-Python evidence changed")
            variant = "extended-non-python-direct"
            evidence_kind = "non-python-extended-direct-call"
            installation = (
                "non-python-callable+extended-call-fallback-selector"
            )
            execution_protocol = (
                "tuple-normalization+direct-pyobject-call+periodic-exception"
            )
            generic_operation = (
                "non-python-extended-call-with-tuple-and-periodic-effects"
            )
            failure = None
            provenance = (
                f"{report.installer.source_file}:{path.source_line}:{path.function}",
                f"{generic.bytecode_source_file}:{generic.make_tuple_line}:generic-tuple-normalization",
                f"{generic.bytecode_source_file}:{generic.generic_call_line}:generic-external-call",
                f"{execution.source_file}:{execution.source_line}:direct-pyobject-call",
                *(
                    f"{execution.source_file}:{effect.source_line}:"
                    f"{effect.primitive}:{effect.classification}"
                    for effect in execution.runtime_effects
                ),
            )
            contracts = (
                report.remaining_trusted_contracts[0],
                report.remaining_trusted_contracts[1],
                report.remaining_trusted_contracts[3],
            )
            producer = "no-semantic-cache+source-branch-selector"
            stability = "default-python-callable-exclusion-guard"
        else:
            raise ValueError("CALL_FUNCTION_EX execution variant is unsupported")
        installation_location = (
            f"{report.installer.source_file}:{path.source_line} ({path.function})"
        )
    else:
        raise ValueError("extended-call evidence bound to another family")

    return ConstructionEvidence(
        evidence_kind=evidence_kind,
        variant_id=variant,
        installation_invariant=installation,
        producer_consumer_protocol=producer,
        stability_protocol=stability,
        execution_protocol=execution_protocol,
        installation_locations=(installation_location,),
        provenance=provenance,
        remaining_contracts=contracts,
        generic_operation=generic_operation,
        failure_witness_theorem=None if failure is None else failure[0],
        failure_state_predicate=None if failure is None else failure[1],
        failure_generic_observation=None if failure is None else failure[2],
        failure_specialized_observation=None if failure is None else failure[3],
        bug_classification=None if failure is None else False,
    )
