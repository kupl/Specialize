"""CompCert evidence for a guard-selected opaque binary C call.

This module intentionally does not translate or interpret the selected leaf.
It extracts a routing equation from CPython source:

* the specialized action directly calls one two-argument C symbol;
* the runtime guard equates ``mp_subscript`` with that symbol; and
* the selected generic ``PyObject_GetItem`` branch calls ``mp_subscript``.

Two tiny C wrappers around the opaque symbol are then translated by
``clightgen``.  Their structural identity gives full Clight statement
observation agreement, and a separate generated-Tier-1 receipt projects that
agreement to value/NULL-error/stack observations.
"""

from __future__ import annotations

from pathlib import Path
import re

from .compcert_bridge import (
    GuardSelectedOpaqueBinaryCallClightEvidence,
    CompCertBridgeError,
    CompCertToolchain,
    _digest,
)
from .generic_path_ir import GenericPathIR, _subscript_effect_index
from .ir import SpecializationRule
from .source_effect_ir import SourceEffectIndex, SourceEffectRegion
from .templates.evidence import (
    SubscriptEvidence,
    subscript_evidence_is_coherent,
)
from .opaque_binary_call_compcert import (
    GuardSelectedOpaqueBinaryCallRoute,
    OPAQUE_BINARY_POINTER_NULL_OBSERVATION,
    OPAQUE_BINARY_PYOBJECT_PAIR_ABI,
    build_guard_selected_opaque_binary_call_from_route,
    validate_guard_selected_opaque_binary_call_clight_evidence as
        _validate_common_opaque_binary_evidence,
    validate_guard_selected_opaque_binary_call_macro_binding as
        _validate_common_opaque_binary_macro_binding,
)


OPAQUE_BINARY_SOURCE_VARIANT = (
    "guard-selected-mapping-slot-direct-binary-call"
)
OPAQUE_BINARY_SOURCE_NORMALIZATION_PROFILE = (
    "cpython.mapping-slot.same-opaque-binary-leaf-under-runtime-guard.v1"
)
OPAQUE_BINARY_FAST_POSTLUDE_SOURCE_PROTOCOL = (
    "direct-leaf+error-no-pop+steal-result+retained-inputs+two-pops"
)
OPAQUE_BINARY_GENERIC_POSTLUDE_SOURCE_PROTOCOL = (
    "selector+mapping-slot-call+error-no-pop+steal-result+two-pops"
)


def _unique_region(
    index: SourceEffectIndex,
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
            f"opaque binary route has no unique {kind} region {name}"
        )
    return matches[0]


def _slot_leaf_from_rule(rule: SpecializationRule) -> str | None:
    leaves = tuple(dict.fromkeys(
        match.group(1)
        for guard in rule.guards
        for match in re.finditer(
            r"mp_subscript\s*!=\s*([A-Za-z_][A-Za-z0-9_]*)",
            guard.condition,
        )
    ))
    return leaves[0] if len(leaves) == 1 else None


def supports_guard_selected_opaque_binary_call(
    rule: SpecializationRule,
    evidence: SubscriptEvidence | None,
) -> bool:
    """Recognize the capability from RuleIR shape, not an opcode name."""

    if evidence is None or not subscript_evidence_is_coherent(rule, evidence):
        return False
    leaf = _slot_leaf_from_rule(rule)
    action = rule.fast_action
    action_effects = tuple(
        effect
        for effect in rule.runtime_effects
        if effect.uop == action.uop
    )
    return bool(
        rule.family == "BINARY_OP"
        and rule.deopt.target == "BINARY_OP"
        and evidence.generic_operation == "subscript"
        and action.kind == "uop"
        and action.helper is None
        and action.semantic_operation is None
        and len(action.inputs) == 2
        and len(action.outputs) == 3
        and leaf is not None
        and f"mp_subscript == {leaf}" in action.body
        and re.search(
            rf"=\s*{re.escape(leaf)}\s*\(\s*"
            r"[A-Za-z_][A-Za-z0-9_]*\s*,\s*"
            r"[A-Za-z_][A-Za-z0-9_]*\s*\)",
            action.body,
        )
        is not None
        and "ERROR_NO_POP" in action.body
        and len(rule.guards) == 2
        and all(
            guard.uop == rule.guards[0].uop
            and guard.exit_kind == "DEOPT_IF"
            and guard.stack_offsets == (1,)
            for guard in rule.guards
        )
        and any(
            "tp_as_mapping" in guard.condition
            and "mp_subscript" not in guard.condition
            for guard in rule.guards
        )
        and any(
            "mp_subscript" in guard.condition and leaf in guard.condition
            for guard in rule.guards
        )
        and action_effects
        == tuple(rule.runtime_effects)
        and tuple(
            (effect.primitive, effect.classification)
            for effect in action_effects
        )
        == (("ERROR_NO_POP", "python_exception"),)
    )


def _extract_source_bindings(
    *,
    cpython_root: Path,
    rule: SpecializationRule,
    subscript_evidence: SubscriptEvidence,
    generic_path: GenericPathIR,
) -> tuple[
    str,
    SourceEffectRegion,
    tuple[tuple[str, str, str, int, int, str], ...],
]:
    if not supports_guard_selected_opaque_binary_call(
        rule, subscript_evidence
    ):
        raise CompCertBridgeError(
            "rule lacks a guard-selected opaque binary call shape"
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
    ):
        raise CompCertBridgeError(
            "opaque binary evidence requires a frontier-free guard-selected "
            "subscript path"
        )

    leaf = _slot_leaf_from_rule(rule)
    assert leaf is not None
    index = _subscript_effect_index(cpython_root)
    action = _unique_region(index, rule.fast_action.uop, kind="op")
    if (
        action.span.source_file != rule.source.file
        or action.span.start_line != rule.fast_action.source_line
    ):
        raise CompCertBridgeError("fast action SourceEffect region drifted")

    result_writes = tuple(
        effect
        for effect in action.effects_of("write")
        if effect.subject == "res_o"
        and re.fullmatch(
            rf"= {re.escape(leaf)} \( "
            r"[A-Za-z_][A-Za-z0-9_]* , "
            r"[A-Za-z_][A-Za-z0-9_]* \)",
            effect.value,
        )
        is not None
    )
    direct_calls = tuple(
        effect
        for effect in action.effects_of("call")
        if effect.subject == leaf and len(effect.arguments) == 2
    )
    slot_assertions = tuple(
        effect
        for effect in action.effects_of("call")
        if effect.subject == "assert"
        and len(effect.arguments) == 1
        and f"mp_subscript == {leaf}" in effect.arguments[0]
    )
    null_errors = tuple(
        effect
        for effect in action.effects_of("call")
        if effect.subject == "ERROR_NO_POP"
        and ("res_o == NULL", "true")
        in tuple(zip(
            effect.branch_conditions,
            effect.branch_directions,
            strict=True,
        ))
    )
    if not (
        len(result_writes) == len(direct_calls) == len(slot_assertions)
        == len(null_errors) == 1
        and tuple(direct_calls[0].arguments)
        == tuple(
            token
            for token in re.findall(
                r"[A-Za-z_][A-Za-z0-9_]*", result_writes[0].value
            )[1:]
        )
    ):
        raise CompCertBridgeError(
            "fast subscript action no longer has one guarded direct leaf call"
        )

    generic_uop = _unique_region(index, "_BINARY_OP", kind="op")
    wrapper = _unique_region(index, "PyObject_GetItem", kind="function")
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
    if len(dispatch_candidates) != 1:
        raise CompCertBridgeError(
            "NB_SUBSCR no longer selects one PyObject_GetItem provider"
        )
    dispatch = dispatch_candidates[0]
    mapping_calls = tuple(
        effect
        for effect in wrapper.effects_of("call")
        if effect.subject == "m -> mp_subscript"
        and tuple(effect.arguments) == tuple(wrapper.parameters)
        and ("m && m -> mp_subscript", "true")
        in tuple(zip(
            effect.branch_conditions,
            effect.branch_directions,
            strict=True,
        ))
    )
    mapping_returns = tuple(
        effect
        for effect in wrapper.effects_of("return")
        if effect.subject == "item"
        and ("m && m -> mp_subscript", "true")
        in tuple(zip(
            effect.branch_conditions,
            effect.branch_directions,
            strict=True,
        ))
    )
    if len(mapping_calls) != 1 or len(mapping_returns) != 1:
        raise CompCertBridgeError(
            "PyObject_GetItem mapping-slot branch changed"
        )

    installer_facts = tuple(
        fact
        for fact in subscript_evidence.source_branch_facts
        if fact[1]
        and "tp_as_mapping" in fact[0]
        and "mp_subscript" in fact[0]
        and leaf in fact[0]
    )
    if len(installer_facts) != 1:
        raise CompCertBridgeError(
            "installer evidence does not select the guarded mapping leaf"
        )

    def binding(
        role: str, symbol: str, region: SourceEffectRegion
    ) -> tuple[str, str, str, int, int, str]:
        return (
            role,
            symbol,
            region.span.source_file,
            region.span.start_line,
            region.span.end_line,
            region.source_hash,
        )

    bindings = (
        binding("fast-direct-call", leaf, action),
        binding(
            "generic-selector-table", dispatch.provenance_name, dispatch
        ),
        binding("generic-dispatch-uop", "_BINARY_OP", generic_uop),
        binding(
            "generic-mapping-slot-dispatch", "PyObject_GetItem", wrapper
        ),
    )
    return leaf, action, bindings



def build_guard_selected_opaque_binary_call_clight_evidence(
    *,
    cpython_root: Path,
    project_root: Path,
    rule: SpecializationRule,
    subscript_evidence: SubscriptEvidence,
    generic_path: GenericPathIR,
    output_dir: Path,
    toolchain: CompCertToolchain,
) -> GuardSelectedOpaqueBinaryCallClightEvidence:
    """Build a kernel-checked same-leaf receipt without a helper contract."""

    cpython_root = cpython_root.resolve()
    project_root = project_root.resolve()
    output_dir = output_dir.resolve()
    leaf, action_region, source_bindings = _extract_source_bindings(
        cpython_root=cpython_root,
        rule=rule,
        subscript_evidence=subscript_evidence,
        generic_path=generic_path,
    )

    def remap(
        role: str,
        symbol: str,
        binding: tuple[str, str, str, int, int, str],
    ) -> tuple[str, str, str, int, int, str]:
        return (role, symbol, *binding[2:])

    common_bindings = (
        remap("fast-action-entry", leaf, source_bindings[0]),
        remap("fast-selected-leaf-route", leaf, source_bindings[0]),
        remap(
            "generic-selector-route",
            source_bindings[1][1],
            source_bindings[1],
        ),
        remap(
            "generic-dispatch-uop", "_BINARY_OP", source_bindings[2]
        ),
        remap(
            "generic-selected-leaf-route", leaf, source_bindings[3]
        ),
    )
    route = GuardSelectedOpaqueBinaryCallRoute(
        operation="subscript",
        value_domain="subscript-source-slice",
        source_variant=OPAQUE_BINARY_SOURCE_VARIANT,
        selected_leaf=leaf,
        fast_entry_symbol=leaf,
        result_observation_kind=OPAQUE_BINARY_POINTER_NULL_OBSERVATION,
        call_abi_profile=OPAQUE_BINARY_PYOBJECT_PAIR_ABI,
        fast_source_file=action_region.span.source_file,
        fast_source_line=action_region.span.start_line,
        fast_source_end_line=action_region.span.end_line,
        fast_region_source_sha256=action_region.source_hash,
        generic_dispatch_symbol=source_bindings[1][1],
        generic_wrapper_symbol="PyObject_GetItem",
        source_normalization_profile=(
            OPAQUE_BINARY_SOURCE_NORMALIZATION_PROFILE
        ),
        source_normalization_bindings=common_bindings,
        installation_source_facts=subscript_evidence.source_branch_facts,
        installation_semantic_sha256=_digest({
            "variant": subscript_evidence.variant_id,
            "facts": subscript_evidence.source_branch_facts,
            "locations": subscript_evidence.installation_locations,
        }),
        fast_postlude_source_protocol=(
            OPAQUE_BINARY_FAST_POSTLUDE_SOURCE_PROTOCOL
        ),
        generic_postlude_source_protocol=(
            OPAQUE_BINARY_GENERIC_POSTLUDE_SOURCE_PROTOCOL
        ),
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


def validate_guard_selected_opaque_binary_call_clight_evidence(
    evidence: GuardSelectedOpaqueBinaryCallClightEvidence,
) -> None:
    return _validate_common_opaque_binary_evidence(evidence)


def validate_guard_selected_opaque_binary_call_macro_binding(
    rule: SpecializationRule,
    evidence: GuardSelectedOpaqueBinaryCallClightEvidence,
) -> None:
    """Bind an opaque-binary receipt to the exact current RuleIR."""

    return _validate_common_opaque_binary_macro_binding(rule, evidence)
