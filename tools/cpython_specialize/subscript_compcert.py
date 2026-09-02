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

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re

from .compcert_bridge import (
    GuardSelectedOpaqueBinaryCallClightEvidence,
    CompCertBridgeError,
    CompCertToolchain,
    _digest,
)
from .generic_path_ir import (
    GenericPathIR,
    _SUBSCRIPT_BOUNDARIES,
    _subscript_effect_index,
)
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
OPAQUE_BINARY_SLICE_SOURCE_VARIANT = (
    "guard-selected-mapping-slot-one-wrapper-binary-call"
)
OPAQUE_BINARY_SLICE_SOURCE_NORMALIZATION_PROFILE = (
    "cpython.mapping-slot.slice-branch.same-opaque-binary-leaf-under-"
    "exact-container-guard.v1"
)
OPAQUE_BINARY_SLICE_FAST_POSTLUDE_SOURCE_PROTOCOL = (
    "one-wrapper-leaf+error-no-pop+steal-result+retained-inputs+two-pops"
)
OPAQUE_BINARY_SLICE_GENERIC_POSTLUDE_SOURCE_PROTOCOL = (
    "selector+mapping-slot+slice-branch-leaf+error-no-pop+"
    "steal-result+two-pops"
)


@dataclass(frozen=True)
class _OpaqueSubscriptRouteInputs:
    selected_leaf: str
    fast_entry_symbol: str
    action_region: SourceEffectRegion
    source_variant: str
    source_normalization_profile: str
    source_normalization_bindings: tuple[
        tuple[str, str, str, int, int, str], ...
    ]
    fast_postlude_source_protocol: str
    generic_postlude_source_protocol: str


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


def _retained_pointer_result_call(
    rule: SpecializationRule,
) -> tuple[str, tuple[str, str]] | None:
    """Return the unique two-operand call assigned to ``res_o``."""

    matches = tuple(re.finditer(
        r"\bPyObject\s*\*\s*res_o\s*=\s*"
        r"([A-Za-z_][A-Za-z0-9_]*)\s*\(\s*"
        r"([A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
        r"([A-Za-z_][A-Za-z0-9_]*)\s*\)",
        rule.fast_action.body,
    ))
    if len(matches) != 1:
        return None
    return matches[0].group(1), (
        matches[0].group(2), matches[0].group(3)
    )


def _retained_pointer_postlude_shape(rule: SpecializationRule) -> bool:
    action = rule.fast_action
    action_effects = tuple(
        effect
        for effect in rule.runtime_effects
        if effect.uop == action.uop
    )
    return bool(
        action.kind == "uop"
        and action.helper is None
        and action.semantic_operation is None
        and len(action.inputs) == 2
        and len(action.outputs) == 3
        and _retained_pointer_result_call(rule) is not None
        and "ERROR_NO_POP" in action.body
        and "INPUTS_DEAD" in action.body
        and "DECREF_INPUTS" not in action.body
        and action_effects == tuple(rule.runtime_effects)
        and tuple(
            (effect.primitive, effect.classification)
            for effect in action_effects
        ) == (("ERROR_NO_POP", "python_exception"),)
    )


def _direct_slot_shape(rule: SpecializationRule) -> bool:
    leaf = _slot_leaf_from_rule(rule)
    call = _retained_pointer_result_call(rule)
    return bool(
        leaf is not None
        and call is not None
        and call[0] == leaf
        and f"mp_subscript == {leaf}" in rule.fast_action.body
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
    )


def _exact_slice_forwarding_shape(
    rule: SpecializationRule,
    evidence: SubscriptEvidence,
) -> bool:
    predicates = {
        (guard.predicate, guard.stack_offsets)
        for guard in rule.guards
    }
    taken_installers = tuple(
        condition
        for condition, taken in evidence.source_branch_facts
        if taken
    )
    return bool(
        len(rule.guards) == 2
        and predicates
        == {
            ("PySlice_Check", (0,)),
            ("PyList_CheckExact", (1,)),
        }
        and all(
            guard.exit_kind in {"EXIT_IF", "DEOPT_IF"}
            for guard in rule.guards
        )
        and len(taken_installers) == 1
        and "PySlice_Check" in taken_installers[0]
        and "PyList_CheckExact" in taken_installers[0]
        and "PySlice_Check" in rule.fast_action.body
        and "PyList_CheckExact" in rule.fast_action.body
    )


def supports_guard_selected_opaque_binary_call(
    rule: SpecializationRule,
    evidence: SubscriptEvidence | None,
) -> bool:
    """Recognize the capability from RuleIR shape, not an opcode name."""

    if evidence is None or not subscript_evidence_is_coherent(rule, evidence):
        return False
    common = bool(
        rule.family == "BINARY_OP"
        and rule.deopt.target == "BINARY_OP"
        and evidence.generic_operation == "subscript"
        and _retained_pointer_postlude_shape(rule)
    )
    return common and (
        _direct_slot_shape(rule)
        or _exact_slice_forwarding_shape(rule, evidence)
    )


def _extract_direct_slot_route_inputs(
    *,
    cpython_root: Path,
    rule: SpecializationRule,
    subscript_evidence: SubscriptEvidence,
    generic_path: GenericPathIR,
) -> _OpaqueSubscriptRouteInputs:
    if (
        not supports_guard_selected_opaque_binary_call(
            rule, subscript_evidence
        )
        or not _direct_slot_shape(rule)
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

    common_bindings = (
        binding("fast-action-entry", leaf, action),
        binding("fast-selected-leaf-route", leaf, action),
        binding(
            "generic-selector-route", dispatch.provenance_name, dispatch
        ),
        binding("generic-dispatch-uop", "_BINARY_OP", generic_uop),
        binding(
            "generic-selected-leaf-route", leaf, wrapper
        ),
    )
    return _OpaqueSubscriptRouteInputs(
        selected_leaf=leaf,
        fast_entry_symbol=leaf,
        action_region=action,
        source_variant=OPAQUE_BINARY_SOURCE_VARIANT,
        source_normalization_profile=(
            OPAQUE_BINARY_SOURCE_NORMALIZATION_PROFILE
        ),
        source_normalization_bindings=common_bindings,
        fast_postlude_source_protocol=(
            OPAQUE_BINARY_FAST_POSTLUDE_SOURCE_PROTOCOL
        ),
        generic_postlude_source_protocol=(
            OPAQUE_BINARY_GENERIC_POSTLUDE_SOURCE_PROTOCOL
        ),
    )


def _extract_exact_slice_route_inputs(
    *,
    cpython_root: Path,
    rule: SpecializationRule,
    subscript_evidence: SubscriptEvidence,
    generic_path: GenericPathIR,
) -> _OpaqueSubscriptRouteInputs:
    """Join an exact-slice fast wrapper to its selected mapping branch."""

    if (
        not supports_guard_selected_opaque_binary_call(
            rule, subscript_evidence
        )
        or not _exact_slice_forwarding_shape(rule, subscript_evidence)
    ):
        raise CompCertBridgeError(
            "rule lacks an exact-slice shared-leaf binary call shape"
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
            "exact-slice evidence requires a frontier-free guard-selected "
            "subscript path"
        )

    boundary = _SUBSCRIPT_BOUNDARIES.get(subscript_evidence.variant_id)
    if boundary is None or boundary[1] != "slice":
        raise CompCertBridgeError(
            "exact-slice evidence lost its source-selected slot boundary"
        )
    type_name, _mode, slot_symbol = boundary
    result_call = _retained_pointer_result_call(rule)
    assert result_call is not None
    fast_entry, fast_arguments = result_call
    index = _subscript_effect_index(cpython_root)
    action = _unique_region(index, rule.fast_action.uop, kind="op")
    if (
        action.span.source_file != rule.source.file
        or action.span.start_line != rule.fast_action.source_line
    ):
        raise CompCertBridgeError("exact-slice fast action region drifted")

    result_writes = tuple(
        effect
        for effect in action.effects_of("write")
        if effect.subject == "res_o"
        and fast_entry in effect.value
    )
    fast_calls = tuple(
        effect
        for effect in action.effects_of("call")
        if effect.subject == fast_entry
        and tuple(effect.arguments) == fast_arguments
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
        len(result_writes) == len(fast_calls) == len(null_errors) == 1
    ):
        raise CompCertBridgeError(
            "exact-slice action lost its direct wrapper/null-error shape"
        )

    fast_wrapper = _unique_region(index, fast_entry, kind="function")
    fast_returns = tuple(
        fast_wrapper.effects_of("return")
    )
    if len(fast_returns) != 1:
        raise CompCertBridgeError(
            "exact-slice fast wrapper is no longer one forwarding return"
        )
    leaf_matches = tuple(re.finditer(
        r"^([A-Za-z_][A-Za-z0-9_]*)\s*\(",
        fast_returns[0].subject,
    ))
    if len(leaf_matches) != 1:
        raise CompCertBridgeError(
            "exact-slice fast wrapper has no unique opaque leaf"
        )
    leaf = leaf_matches[0].group(1)
    wrapper_calls = tuple(
        effect
        for effect in fast_wrapper.effects_of("call")
        if effect.subject == leaf
        and tuple(effect.arguments) == tuple(fast_wrapper.parameters)
    )
    if len(wrapper_calls) != 1:
        raise CompCertBridgeError(
            "exact-slice fast forwarding call changed"
        )

    type_region = _unique_region(index, type_name, kind="initializer")
    type_mapping = tuple(
        effect
        for effect in type_region.effects_of("bind")
        if effect.subject == "tp_as_mapping"
    )
    if len(type_mapping) != 1:
        raise CompCertBridgeError(
            "exact-slice container lost its mapping table"
        )
    mapping_table = _unique_region(
        index, type_mapping[0].value, kind="initializer"
    )
    mapping_slots = tuple(
        effect
        for effect in mapping_table.effects_of("bind")
        if effect.subject == "mp_subscript"
        and effect.value == slot_symbol
    )
    if len(mapping_slots) != 1:
        raise CompCertBridgeError(
            "exact-slice mapping slot provider changed"
        )
    slot = _unique_region(index, slot_symbol, kind="function")
    index_checks = tuple(
        effect
        for effect in slot.effects_of("call")
        if effect.subject == "_PyIndex_Check"
        and tuple(effect.arguments) == (slot.parameters[1],)
    )
    slice_checks = tuple(
        effect
        for effect in slot.effects_of("call")
        if effect.subject == "PySlice_Check"
        and tuple(effect.arguments) == (slot.parameters[1],)
        and any(
            "_PyIndex_Check" in condition and direction == "false"
            for condition, direction in zip(
                effect.branch_conditions,
                effect.branch_directions,
                strict=True,
            )
        )
    )
    selected_slot_calls = tuple(
        effect
        for effect in slot.effects_of("call")
        if effect.subject == leaf
        and tuple(effect.arguments) == tuple(slot.parameters)
        and any(
            "_PyIndex_Check" in condition and direction == "false"
            for condition, direction in zip(
                effect.branch_conditions,
                effect.branch_directions,
                strict=True,
            )
        )
        and any(
            "PySlice_Check" in condition and direction == "true"
            for condition, direction in zip(
                effect.branch_conditions,
                effect.branch_directions,
                strict=True,
            )
        )
    )
    selected_slot_returns = tuple(
        effect
        for effect in slot.effects_of("return")
        if leaf in effect.subject
        and any(
            "_PyIndex_Check" in condition and direction == "false"
            for condition, direction in zip(
                effect.branch_conditions,
                effect.branch_directions,
                strict=True,
            )
        )
        and any(
            "PySlice_Check" in condition and direction == "true"
            for condition, direction in zip(
                effect.branch_conditions,
                effect.branch_directions,
                strict=True,
            )
        )
    )
    if not (
        len(index_checks) == len(slice_checks) == 1
        and len(selected_slot_calls) == len(selected_slot_returns) == 1
    ):
        raise CompCertBridgeError(
            "exact-slice selected mapping branch no longer reaches the "
            "fast opaque leaf"
        )

    index_predicate = _unique_region(
        index, "_PyIndex_Check", kind="function"
    )
    index_returns = tuple(index_predicate.effects_of("return"))
    if not (
        len(index_returns) == 1
        and "tp_as_number != NULL" in index_returns[0].subject
        and "tp_as_number -> nb_index != NULL" in index_returns[0].subject
    ):
        raise CompCertBridgeError(
            "exact-slice index predicate implementation changed"
        )
    slice_type = _unique_region(index, "PySlice_Type", kind="initializer")
    if any(
        effect.kind == "bind" and effect.subject == "tp_as_number"
        for effect in slice_type.effects
    ):
        raise CompCertBridgeError(
            "exact slice unexpectedly acquired an index-number table"
        )
    slice_type_text = (
        cpython_root / slice_type.span.source_file
    ).read_text().splitlines()[
        slice_type.span.start_line - 1 : slice_type.span.end_line
    ]
    if re.search(
        r"\b0\s*,\s*/\*\s*tp_as_number\s*\*/",
        "\n".join(slice_type_text),
    ) is None:
        raise CompCertBridgeError(
            "exact-slice type no longer source-binds a null number table"
        )

    generic_uop = _unique_region(index, "_BINARY_OP", kind="op")
    generic_wrapper = _unique_region(
        index, "PyObject_GetItem", kind="function"
    )
    mapping_calls = tuple(
        effect
        for effect in generic_wrapper.effects_of("call")
        if effect.subject == "m -> mp_subscript"
        and tuple(effect.arguments) == tuple(generic_wrapper.parameters)
        and ("m && m -> mp_subscript", "true")
        in tuple(zip(
            effect.branch_conditions,
            effect.branch_directions,
            strict=True,
        ))
    )
    mapping_returns = tuple(
        effect
        for effect in generic_wrapper.effects_of("return")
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
        key=lambda item: (
            item.span.source_file,
            item.span.start_line,
            item.source_hash,
        ),
    )[0]

    installer_facts = tuple(
        fact for fact in subscript_evidence.source_branch_facts
        if fact[1]
        and "PySlice_Check" in fact[0]
        and "PyList_CheckExact" in fact[0]
    )
    if len(installer_facts) != 1:
        raise CompCertBridgeError(
            "installer evidence no longer selects exact-list slice dispatch"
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

    macro_file = "Include/sliceobject.h"
    macro_lines = (cpython_root / macro_file).read_text().splitlines()
    macro_matches = tuple(
        (line_number, line)
        for line_number, line in enumerate(macro_lines, start=1)
        if re.search(
            r"^\s*#\s*define\s+PySlice_Check\s*\(\s*op\s*\)\s*"
            r"Py_IS_TYPE\s*\(\s*\(\s*op\s*\)\s*,\s*"
            r"&\s*PySlice_Type\s*\)",
            line,
        )
    )
    if len(macro_matches) != 1:
        raise CompCertBridgeError(
            "PySlice_Check no longer uniquely selects PySlice_Type"
        )
    macro_line, macro_text = macro_matches[0]
    macro_binding = (
        "slice-exact-type-predicate",
        "PySlice_Check",
        macro_file,
        macro_line,
        macro_line,
        sha256(macro_text.encode()).hexdigest(),
    )
    common_bindings = (
        binding("fast-action-entry", fast_entry, action),
        binding("fast-forwarding-wrapper", fast_entry, fast_wrapper),
        binding("fast-selected-leaf-route", leaf, fast_wrapper),
        binding(
            "generic-selector-route", dispatch.provenance_name, dispatch
        ),
        binding("generic-dispatch-uop", "_BINARY_OP", generic_uop),
        binding(
            "generic-mapping-slot-dispatch",
            "PyObject_GetItem",
            generic_wrapper,
        ),
        binding("generic-exact-container-type", type_name, type_region),
        binding(
            "generic-mapping-table",
            type_mapping[0].value,
            mapping_table,
        ),
        binding("generic-slot-provider", slot_symbol, slot),
        binding("generic-selected-leaf-route", leaf, slot),
        macro_binding,
        binding("slice-index-predicate", "_PyIndex_Check", index_predicate),
        binding("slice-type-layout", "PySlice_Type", slice_type),
    )
    return _OpaqueSubscriptRouteInputs(
        selected_leaf=leaf,
        fast_entry_symbol=fast_entry,
        action_region=action,
        source_variant=OPAQUE_BINARY_SLICE_SOURCE_VARIANT,
        source_normalization_profile=(
            OPAQUE_BINARY_SLICE_SOURCE_NORMALIZATION_PROFILE
        ),
        source_normalization_bindings=common_bindings,
        fast_postlude_source_protocol=(
            OPAQUE_BINARY_SLICE_FAST_POSTLUDE_SOURCE_PROTOCOL
        ),
        generic_postlude_source_protocol=(
            OPAQUE_BINARY_SLICE_GENERIC_POSTLUDE_SOURCE_PROTOCOL
        ),
    )


def _extract_source_route_inputs(
    *,
    cpython_root: Path,
    rule: SpecializationRule,
    subscript_evidence: SubscriptEvidence,
    generic_path: GenericPathIR,
) -> _OpaqueSubscriptRouteInputs:
    if _direct_slot_shape(rule):
        return _extract_direct_slot_route_inputs(
            cpython_root=cpython_root,
            rule=rule,
            subscript_evidence=subscript_evidence,
            generic_path=generic_path,
        )
    if _exact_slice_forwarding_shape(rule, subscript_evidence):
        return _extract_exact_slice_route_inputs(
            cpython_root=cpython_root,
            rule=rule,
            subscript_evidence=subscript_evidence,
            generic_path=generic_path,
        )
    raise CompCertBridgeError(
        "rule has no source-derived opaque subscript route"
    )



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
    source_route = _extract_source_route_inputs(
        cpython_root=cpython_root,
        rule=rule,
        subscript_evidence=subscript_evidence,
        generic_path=generic_path,
    )
    selector_bindings = tuple(
        binding
        for binding in source_route.source_normalization_bindings
        if binding[0] == "generic-selector-route"
    )
    if len(selector_bindings) != 1:
        raise CompCertBridgeError(
            "opaque subscript route lost its generic selector binding"
        )
    route = GuardSelectedOpaqueBinaryCallRoute(
        operation="subscript",
        value_domain="subscript-source-slice",
        source_variant=source_route.source_variant,
        selected_leaf=source_route.selected_leaf,
        fast_entry_symbol=source_route.fast_entry_symbol,
        result_observation_kind=OPAQUE_BINARY_POINTER_NULL_OBSERVATION,
        call_abi_profile=OPAQUE_BINARY_PYOBJECT_PAIR_ABI,
        fast_source_file=source_route.action_region.span.source_file,
        fast_source_line=source_route.action_region.span.start_line,
        fast_source_end_line=source_route.action_region.span.end_line,
        fast_region_source_sha256=source_route.action_region.source_hash,
        generic_dispatch_symbol=selector_bindings[0][1],
        generic_wrapper_symbol="PyObject_GetItem",
        source_normalization_profile=(
            source_route.source_normalization_profile
        ),
        source_normalization_bindings=(
            source_route.source_normalization_bindings
        ),
        installation_source_facts=subscript_evidence.source_branch_facts,
        installation_semantic_sha256=_digest({
            "variant": subscript_evidence.variant_id,
            "facts": subscript_evidence.source_branch_facts,
            "locations": subscript_evidence.installation_locations,
        }),
        fast_postlude_source_protocol=(
            source_route.fast_postlude_source_protocol
        ),
        generic_postlude_source_protocol=(
            source_route.generic_postlude_source_protocol
        ),
    )
    result = build_guard_selected_opaque_binary_call_from_route(
        cpython_root=cpython_root,
        project_root=project_root,
        rule=rule,
        generic_path=generic_path,
        route=route,
        output_dir=output_dir,
        toolchain=toolchain,
    )
    validate_guard_selected_opaque_binary_call_clight_evidence(result)
    return result


def validate_guard_selected_opaque_binary_call_clight_evidence(
    evidence: GuardSelectedOpaqueBinaryCallClightEvidence,
) -> None:
    _validate_common_opaque_binary_evidence(evidence)
    if evidence.operation != "subscript":
        return
    role_symbols = {
        role: symbol
        for role, symbol, _source, _start, _end, _hash
        in evidence.source_normalization_bindings
    }
    if evidence.source_variant == OPAQUE_BINARY_SOURCE_VARIANT:
        if (
            evidence.source_normalization_profile
            != OPAQUE_BINARY_SOURCE_NORMALIZATION_PROFILE
            or evidence.fast_entry_symbol != evidence.selected_leaf
            or evidence.fast_postlude_source_protocol
            != OPAQUE_BINARY_FAST_POSTLUDE_SOURCE_PROTOCOL
            or evidence.generic_postlude_source_protocol
            != OPAQUE_BINARY_GENERIC_POSTLUDE_SOURCE_PROTOCOL
        ):
            raise CompCertBridgeError(
                "direct-slot opaque subscript receipt changed"
            )
        return
    if evidence.source_variant == OPAQUE_BINARY_SLICE_SOURCE_VARIANT:
        required = {
            "fast-forwarding-wrapper": evidence.fast_entry_symbol,
            "generic-mapping-slot-dispatch": "PyObject_GetItem",
            "generic-exact-container-type": "PyList_Type",
            "generic-mapping-table": "list_as_mapping",
            "generic-slot-provider": "list_subscript",
            "slice-exact-type-predicate": "PySlice_Check",
            "slice-index-predicate": "_PyIndex_Check",
            "slice-type-layout": "PySlice_Type",
        }
        if (
            evidence.source_normalization_profile
            != OPAQUE_BINARY_SLICE_SOURCE_NORMALIZATION_PROFILE
            or evidence.fast_entry_symbol == evidence.selected_leaf
            or evidence.fast_postlude_source_protocol
            != OPAQUE_BINARY_SLICE_FAST_POSTLUDE_SOURCE_PROTOCOL
            or evidence.generic_postlude_source_protocol
            != OPAQUE_BINARY_SLICE_GENERIC_POSTLUDE_SOURCE_PROTOCOL
            or any(
                role_symbols.get(role) != symbol
                for role, symbol in required.items()
            )
        ):
            raise CompCertBridgeError(
                "exact-slice opaque subscript receipt changed"
            )
        return
    raise CompCertBridgeError("unknown opaque subscript source variant")


def validate_guard_selected_opaque_binary_call_macro_binding(
    rule: SpecializationRule,
    evidence: GuardSelectedOpaqueBinaryCallClightEvidence,
) -> None:
    """Bind an opaque-binary receipt to the exact current RuleIR."""

    return _validate_common_opaque_binary_macro_binding(rule, evidence)
