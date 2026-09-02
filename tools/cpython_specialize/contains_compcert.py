"""Source frontend for opaque exact-container membership calls.

This module discovers a common C leaf from two independently extracted call
routes.  It follows at most one source-present delegating wrapper on either
side and never opens the common leaf body:

* specialized action -> optional public wrapper -> common leaf;
* guard-selected ``sq_contains`` provider -> optional wrapper -> common leaf.

The common family-neutral CompCert bridge then checks the normalized wrappers
and the generated Tier-1 Boolean/error/stack observation.
"""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import re

from .compact_long_c_verification import _function_fragment
from .compcert_bridge import (
    CompCertBridgeError,
    CompCertToolchain,
    GuardSelectedOpaqueBinaryCallClightEvidence,
    _digest,
    _dsl_definition_fragment,
    _normalized_c_fragment,
)
from .contains_op_component_construction import (
    ContainsOpConstructionReport,
    InstallationPath,
    build_contains_op_construction_report,
)
from .generic_path_ir import GenericPathIR
from .ir import SpecializationRule
from .opaque_binary_call_compcert import (
    GuardSelectedOpaqueBinaryCallRoute,
    OPAQUE_BINARY_CONSUMING_MEMBERSHIP_INT_OBSERVATION,
    OPAQUE_BINARY_MEMBERSHIP_INT_OBSERVATION,
    OPAQUE_BINARY_PYOBJECT_PAIR_ABI,
    OPAQUE_BINARY_PYSETOBJECT_FIRST_ABI,
    build_guard_selected_opaque_binary_call_from_route,
)
from .templates.evidence import (
    ConstructionEvidence,
    construction_evidence_is_coherent,
    contains_op_construction_evidence,
)


OPAQUE_MEMBERSHIP_SOURCE_VARIANT = (
    "guard-selected-sequence-slot-opaque-binary-membership-call"
)
OPAQUE_MEMBERSHIP_SOURCE_NORMALIZATION_PROFILE = (
    "cpython.sequence-slot.same-opaque-membership-leaf-under-"
    "exact-container-guard.v1"
)
OPAQUE_MEMBERSHIP_FAST_POSTLUDE_SOURCE_PROTOCOL = (
    "direct-or-one-wrapper-leaf+negative-error-no-pop+"
    "xor-oparg-boolean+retained-inputs+two-pops"
)
OPAQUE_MEMBERSHIP_GENERIC_POSTLUDE_SOURCE_PROTOCOL = (
    "selected-sq-contains+zero-or-one-wrapper-leaf+negative-error-no-pop+"
    "xor-oparg-boolean+retained-inputs+two-pops"
)
OPAQUE_MEMBERSHIP_CONSUMING_FAST_POSTLUDE_SOURCE_PROTOCOL = (
    "direct-or-one-wrapper-leaf+decref-inputs+negative-error+"
    "xor-oparg-boolean+action-consumes-two"
)
OPAQUE_MEMBERSHIP_CONSUMING_GENERIC_POSTLUDE_SOURCE_PROTOCOL = (
    "selected-sq-contains+zero-or-one-wrapper-leaf+decref-inputs+"
    "negative-error+xor-oparg-boolean+action-consumes-two"
)


def _membership_result_observation_kind(
    rule: SpecializationRule,
) -> str | None:
    """Classify retained versus consuming membership from RuleIR shape."""

    body = rule.fast_action.body
    direct_results = tuple(re.finditer(
        r"\bint\s+res\s*=\s*"
        r"([A-Za-z_][A-Za-z0-9_]*)\s*\(",
        body,
    ))
    action_effects = tuple(
        (effect.primitive, effect.classification)
        for effect in rule.runtime_effects
        if effect.uop == rule.fast_action.uop
    )
    cleanup = tuple(
        part
        for part in rule.parts
        if getattr(part, "name", None) != rule.fast_action.uop
        and getattr(getattr(part, "stack", None), "inputs", ())
        and not getattr(getattr(part, "stack", None), "outputs", ())
    )
    common = bool(
        len(direct_results) == 1
        and "res < 0" in body
        and "res ^ oparg" in body
        and "PyStackRef_True" in body
        and "PyStackRef_False" in body
        and len(rule.runtime_effects) == 1
    )
    if not common:
        return None
    if (
        len(rule.fast_action.outputs) == 3
        and "ERROR_NO_POP" in body
        and "INPUTS_DEAD" in body
        and "DECREF_INPUTS" not in body
        and action_effects == (("ERROR_NO_POP", "python_exception"),)
        and len(cleanup) == 2
    ):
        return OPAQUE_BINARY_MEMBERSHIP_INT_OBSERVATION
    if (
        len(rule.fast_action.outputs) == 1
        and "DECREF_INPUTS" in body
        and "ERROR_IF" in body
        and "ERROR_NO_POP" not in body
        and "INPUTS_DEAD" not in body
        and action_effects == (("ERROR_IF", "python_exception"),)
        and not cleanup
    ):
        return OPAQUE_BINARY_CONSUMING_MEMBERSHIP_INT_OBSERVATION
    return None


def supports_guard_selected_opaque_membership_call(
    rule: SpecializationRule,
    evidence: ConstructionEvidence | None,
) -> bool:
    """Recognize membership by source/effect shape, not opcode spelling."""

    if (
        evidence is None
        or evidence.evidence_kind != "contains-op-construction"
        or not construction_evidence_is_coherent(evidence, rule)
        or rule.family != "CONTAINS_OP"
        or rule.deopt.target != "CONTAINS_OP"
        or rule.fast_action.kind != "uop"
        or rule.fast_action.helper is not None
        or rule.fast_action.semantic_operation is not None
        or len(rule.fast_action.inputs) != 2
        or len(rule.guards) != 1
        or rule.guards[0].stack_offsets != (0,)
        or rule.guards[0].exit_kind not in {"EXIT_IF", "DEOPT_IF"}
    ):
        return False
    return _membership_result_observation_kind(rule) is not None


def _source_fragment(
    root: Path, source_file: str, start: int, end: int
) -> str:
    lines = (root / source_file).read_text().splitlines()
    if start < 1 or end < start or end > len(lines):
        raise CompCertBridgeError(
            f"invalid membership source span {source_file}:{start}-{end}"
        )
    return "\n".join(lines[start - 1 : end])


def _function(
    root: Path, source_file: str, symbol: str
) -> tuple[str, int, int]:
    try:
        return _function_fragment((root / source_file).read_text(), symbol)
    except ValueError as exc:
        raise CompCertBridgeError(
            f"membership wrapper {symbol} is missing or ambiguous"
        ) from exc


def _direct_delegate(fragment: str) -> str | None:
    """Return one tail-call delegate; other function bodies stay opaque."""

    normalized = _normalized_c_fragment(fragment)
    delegates = tuple(dict.fromkeys(re.findall(
        r"return([A-Za-z_][A-Za-z0-9_]*)\([^;]*\);",
        normalized,
    )))
    return delegates[0] if len(delegates) == 1 else None


def _matching_path(
    report: ContainsOpConstructionReport, rule: SpecializationRule
) -> InstallationPath:
    paths = tuple(
        path for path in report.installation_paths if path.target == rule.name
    )
    if len(paths) != 1:
        raise CompCertBridgeError(
            "membership report has no unique installed action path"
        )
    return paths[0]


def _matching_protocol_binding(
    report: ContainsOpConstructionReport, path: InstallationPath
):
    matches = tuple(
        binding
        for binding in report.source_effect_bindings
        if binding.capability == "protocol-slot-provider-agreement"
        and binding.source_effect_semantic_hash
        == path.protocol.source_effect_semantic_hash
        and binding.atomic_contract_hash == path.protocol.atomic_contract_hash
        and binding.source_content_hash == path.protocol.source_content_hash
        and binding.interprocedural_binding_hash
        == path.protocol.interprocedural_dataflow_hash
    )
    if len(matches) != 1:
        raise CompCertBridgeError(
            "membership protocol source binding is missing or ambiguous"
        )
    return matches[0]


def _span_for_line(binding, source_file: str, line: int):
    spans = binding.selected_source_spans or binding.source_spans
    matches = tuple(
        span
        for span in spans
        if span.source_file == source_file
        and span.start_line <= line <= span.end_line
    )
    if len(matches) != 1:
        raise CompCertBridgeError(
            "membership source line has no unique bound region"
        )
    return matches[0]


def _extract_route(
    *,
    cpython_root: Path,
    rule: SpecializationRule,
    evidence: ConstructionEvidence,
    report: ContainsOpConstructionReport,
    generic_path: GenericPathIR,
) -> GuardSelectedOpaqueBinaryCallRoute:
    if not supports_guard_selected_opaque_membership_call(rule, evidence):
        raise CompCertBridgeError(
            "rule lacks a supported opaque membership call shape"
        )
    observation_kind = _membership_result_observation_kind(rule)
    assert observation_kind is not None
    rebuilt = contains_op_construction_evidence(rule, report)
    if rebuilt != evidence:
        raise CompCertBridgeError(
            "membership construction evidence changed before CompCert routing"
        )
    if (
        generic_path.extraction_kind
        != "guard-directed-source-effect-slice"
        or generic_path.semantic_operation
        != "membership-with-protocol-effects"
        or generic_path.value_domain != "contains-op-construction"
        or generic_path.input_arity != 2
        or generic_path.output_arity != len(rule.fast_action.outputs)
        or generic_path.diagnostics != ("relational-c-evidence-required",)
    ):
        raise CompCertBridgeError(
            "membership CompCert route lacks its guard-selected generic path"
        )

    path = _matching_path(report, rule)
    provider_contract = path.action.provider_contract_id
    if provider_contract == "dict-membership":
        slot_provider = report.protocol_dispatch.dict_slot_helper
    elif provider_contract == "set-membership":
        slot_provider = report.protocol_dispatch.set_slot_helper
    else:
        raise CompCertBridgeError(
            "membership protocol provider kind is unresolved"
        )
    fast_entry = path.action.helper_call

    bytecodes_source = (cpython_root / rule.source.file).read_text()
    fast_fragment, fast_start, fast_end = _dsl_definition_fragment(
        bytecodes_source, rule.fast_action.uop
    )
    generic_fragment, generic_start, generic_end = _dsl_definition_fragment(
        bytecodes_source, report.generic_step.op
    )
    fast_normalized = _normalized_c_fragment(fast_fragment)
    generic_normalized = _normalized_c_fragment(generic_fragment)
    common_normalization = bool(
        f"intres={fast_entry}(" in fast_normalized
        and "b=(res^oparg)?PyStackRef_True:PyStackRef_False;"
        in fast_normalized
        and f"intres={report.generic_step.helper_call}("
        in generic_normalized
        and "b=(res^oparg)?PyStackRef_True:PyStackRef_False;"
        in generic_normalized
        and rule.fast_action.source_line in {fast_start, fast_start + 1}
    )
    if observation_kind == OPAQUE_BINARY_MEMBERSHIP_INT_OBSERVATION:
        postlude_normalization = bool(
            "if(res<0){ERROR_NO_POP();}" in fast_normalized
            and "if(res<0){ERROR_NO_POP();}" in generic_normalized
            and "INPUTS_DEAD();" in fast_normalized
            and "INPUTS_DEAD();" in generic_normalized
        )
        fast_postlude_protocol = (
            OPAQUE_MEMBERSHIP_FAST_POSTLUDE_SOURCE_PROTOCOL
        )
        generic_postlude_protocol = (
            OPAQUE_MEMBERSHIP_GENERIC_POSTLUDE_SOURCE_PROTOCOL
        )
    else:
        postlude_normalization = bool(
            "DECREF_INPUTS();ERROR_IF(res<0);" in fast_normalized
            and "DECREF_INPUTS();ERROR_IF(res<0);" in generic_normalized
        )
        fast_postlude_protocol = (
            OPAQUE_MEMBERSHIP_CONSUMING_FAST_POSTLUDE_SOURCE_PROTOCOL
        )
        generic_postlude_protocol = (
            OPAQUE_MEMBERSHIP_CONSUMING_GENERIC_POSTLUDE_SOURCE_PROTOCOL
        )
    if not common_normalization or not postlude_normalization:
        raise CompCertBridgeError(
            "membership fast/generic result normalization changed"
        )

    protocol_fragment, protocol_start, protocol_end = _function(
        cpython_root,
        path.protocol.generic_source_file,
        report.protocol_dispatch.sequence_function,
    )
    protocol_normalized = _normalized_c_fragment(protocol_fragment)
    if not (
        "sqm->sq_contains" in protocol_normalized
        and "(*sqm->sq_contains)(seq,ob)" in protocol_normalized
        and "_PySequence_IterSearch" in protocol_normalized
    ):
        raise CompCertBridgeError(
            "generic membership protocol dispatch changed"
        )

    slot_fragment, slot_start, slot_end = _function(
        cpython_root, path.protocol.provider_source_file, slot_provider
    )
    slot_delegate = _direct_delegate(slot_fragment)
    fast_wrapper: tuple[str, int, int] | None = None
    if fast_entry == slot_provider:
        selected_leaf = fast_entry
        fast_selected_span = (
            rule.source.file, fast_start, fast_end, fast_fragment
        )
        generic_selected_span = None
    elif slot_delegate == fast_entry:
        selected_leaf = fast_entry
        fast_selected_span = (
            rule.source.file, fast_start, fast_end, fast_fragment
        )
        generic_selected_span = (
            path.protocol.provider_source_file,
            slot_start,
            slot_end,
            slot_fragment,
        )
    else:
        fast_wrapper = _function(
            cpython_root, path.protocol.provider_source_file, fast_entry
        )
        fast_delegate = _direct_delegate(fast_wrapper[0])
        if fast_delegate != slot_provider:
            raise CompCertBridgeError(
                "fast and selected generic membership routes do not share "
                "one shallow opaque leaf"
            )
        selected_leaf = slot_provider
        fast_selected_span = (
            path.protocol.provider_source_file,
            fast_wrapper[1],
            fast_wrapper[2],
            fast_wrapper[0],
        )
        generic_selected_span = None

    protocol_binding = _matching_protocol_binding(report, path)
    table_span = _span_for_line(
        protocol_binding,
        path.protocol.table_source_file,
        path.protocol.table_source_line,
    )
    table_fragment = _source_fragment(
        cpython_root,
        table_span.source_file,
        table_span.start_line,
        table_span.end_line,
    )
    if slot_provider not in _normalized_c_fragment(table_fragment):
        raise CompCertBridgeError(
            "selected sequence table no longer binds the slot provider"
        )
    if generic_selected_span is None:
        generic_selected_span = (
            table_span.source_file,
            table_span.start_line,
            table_span.end_line,
            table_fragment,
        )

    route_binding = tuple(
        binding
        for binding in report.source_effect_bindings
        if binding.capability == path.binding_capability
    )
    if len(route_binding) != 1:
        raise CompCertBridgeError(
            "membership installer route binding is missing"
        )
    installer_span = _span_for_line(
        route_binding[0], path.source_file, path.source_line
    )
    installer_fragment = _source_fragment(
        cpython_root,
        installer_span.source_file,
        installer_span.start_line,
        installer_span.end_line,
    )

    def bound(
        role: str,
        symbol: str,
        source_file: str,
        start: int,
        end: int,
        fragment: str,
    ) -> tuple[str, str, str, int, int, str]:
        return (
            role,
            symbol,
            source_file,
            start,
            end,
            sha256(fragment.encode()).hexdigest(),
        )

    bindings = [
        bound(
            "fast-action-entry",
            fast_entry,
            rule.source.file,
            fast_start,
            fast_end,
            fast_fragment,
        ),
        bound(
            "fast-selected-leaf-route",
            selected_leaf,
            *fast_selected_span,
        ),
        bound(
            "generic-dispatch-uop",
            report.generic_step.op,
            rule.source.file,
            generic_start,
            generic_end,
            generic_fragment,
        ),
        bound(
            "generic-protocol-dispatch",
            report.protocol_dispatch.sequence_function,
            path.protocol.generic_source_file,
            protocol_start,
            protocol_end,
            protocol_fragment,
        ),
        bound(
            "generic-selector-route",
            slot_provider,
            table_span.source_file,
            table_span.start_line,
            table_span.end_line,
            table_fragment,
        ),
        bound(
            "generic-selected-leaf-route",
            selected_leaf,
            *generic_selected_span,
        ),
        bound(
            "installer-route",
            rule.name,
            installer_span.source_file,
            installer_span.start_line,
            installer_span.end_line,
            installer_fragment,
        ),
    ]
    if len({item[0] for item in bindings}) != len(bindings):
        raise CompCertBridgeError("membership route roles overlap")

    direct_call = re.search(
        rf"\b{re.escape(selected_leaf)}\s*\((.*?)\)",
        rule.fast_action.body,
    )
    call_abi = OPAQUE_BINARY_PYOBJECT_PAIR_ABI
    if direct_call is not None and "PySetObject" in direct_call.group(1):
        call_abi = OPAQUE_BINARY_PYSETOBJECT_FIRST_ABI
    if slot_delegate == selected_leaf and "_PySet_CAST" in slot_fragment:
        call_abi = OPAQUE_BINARY_PYSETOBJECT_FIRST_ABI

    facts = tuple(
        (fact.condition, fact.branch_taken) for fact in path.branch_facts
    )
    return GuardSelectedOpaqueBinaryCallRoute(
        operation=evidence.generic_operation or "membership",
        value_domain=evidence.evidence_kind,
        source_variant=OPAQUE_MEMBERSHIP_SOURCE_VARIANT,
        selected_leaf=selected_leaf,
        fast_entry_symbol=fast_entry,
        result_observation_kind=observation_kind,
        call_abi_profile=call_abi,
        fast_source_file=rule.source.file,
        fast_source_line=rule.fast_action.source_line,
        fast_source_end_line=fast_end,
        fast_region_source_sha256=sha256(
            fast_fragment.encode()
        ).hexdigest(),
        generic_dispatch_symbol=slot_provider,
        generic_wrapper_symbol=(
            report.protocol_dispatch.sequence_function
        ),
        source_normalization_profile=(
            OPAQUE_MEMBERSHIP_SOURCE_NORMALIZATION_PROFILE
        ),
        source_normalization_bindings=tuple(bindings),
        installation_source_facts=facts,
        installation_semantic_sha256=_digest({
            "variant": evidence.variant_id,
            "facts": facts,
            "branch-path": path.branch_path_hash,
            "source-rule": evidence.source_rule_binding_sha256,
        }),
        fast_postlude_source_protocol=fast_postlude_protocol,
        generic_postlude_source_protocol=generic_postlude_protocol,
    )


def build_guard_selected_opaque_membership_call_clight_evidence(
    *,
    cpython_root: Path,
    project_root: Path,
    rule: SpecializationRule,
    construction_evidence: ConstructionEvidence,
    generic_path: GenericPathIR,
    output_dir: Path,
    toolchain: CompCertToolchain,
    construction_report: ContainsOpConstructionReport | None = None,
) -> GuardSelectedOpaqueBinaryCallClightEvidence:
    """Build a helper-contract-free membership observation receipt."""

    report = construction_report or build_contains_op_construction_report(
        cpython_root
    )
    route = _extract_route(
        cpython_root=cpython_root.resolve(),
        rule=rule,
        evidence=construction_evidence,
        report=report,
        generic_path=generic_path,
    )
    return build_guard_selected_opaque_binary_call_from_route(
        cpython_root=cpython_root,
        project_root=project_root,
        rule=rule,
        generic_path=generic_path,
        route=route,
        output_dir=output_dir,
        toolchain=toolchain,
    )
