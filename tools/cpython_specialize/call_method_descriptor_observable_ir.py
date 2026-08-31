from __future__ import annotations

"""Guard-selected observable C path for exact method-descriptor CALLs.

The IR stops at the native method pointer.  It does not assign a Python
meaning to ``ml_meth``.  Instead it checks, by local def-use and the selected
vectorcall constructor arm, that the specialized action and only the generic
CALL branch reachable under its guards expose the same native entry point,
receiver, argument vector, arity, and keyword-name value.

Generic-only descriptor validation, recursion entry/restore, and result
validation are retained as source-derived admissibility conditions.  This is
the same observation quotient used for exact C functions; only the source
projection profile differs.
"""

from dataclasses import asdict
from pathlib import Path
import re
from typing import Iterable, Sequence

from .call_builtin_observable_ir import (
    BUILTIN_CALL_GUARD_EFFECT_PROTOCOL,
    GuardSelectedNativeCallObservableIR,
    GuardSelectedNativeCallObservablePrecondition,
    GuardSelectedNativeCallSourceSlice,
    _call_expression,
    _compact,
    _extract_fast_guard_prefix,
    _expression_key,
    _native_result_coherence_expression,
    _observable_precondition,
    _one_effect,
    _one_region,
    _opcode_value,
    _recursion_success_expression,
    _region_for_symbol,
    _resolve_vectorcall_dispatch_chain,
    _semantic_classes,
    _source_slice,
    _validate_result_validation_region,
    _write_from_call,
)
from .ir import SpecializationRule
from .source_effect_ir import (
    SourceEffect,
    SourceEffectError,
    SourceEffectIndex,
    SourceEffectRegion,
    SourceEvidenceBinding,
)


METHOD_DESCRIPTOR_CALL_OBSERVABLE_IR_SCHEMA_VERSION = 1
METHOD_DESCRIPTOR_CALL_OBSERVABLE_IR_GRAMMAR_ID = (
    "cpython.call.exact-method-descriptor.guard-selected-native-payload.v1"
)
METHOD_DESCRIPTOR_CALL_GUARD_EFFECT_PROTOCOL = (
    BUILTIN_CALL_GUARD_EFFECT_PROTOCOL
)

_VARIANT_KINDS = {
    "descriptor-fastcall": "fastcall",
    "descriptor-fastcall-consuming": "fastcall",
    "descriptor-fastcall-keywords": "fastcall-keywords",
    "descriptor-fastcall-keywords-consuming": "fastcall-keywords",
    "descriptor-noargs": "noargs",
    "descriptor-noargs-consuming": "noargs",
    "descriptor-one-arg": "one-arg",
    "descriptor-one-arg-consuming": "one-arg",
}


def _variant_kind(variant_id: str) -> str:
    try:
        return _VARIANT_KINDS[variant_id]
    except KeyError as error:
        raise SourceEffectError(
            "unknown method-descriptor observable variant"
        ) from error


def _action_region(
    rule: SpecializationRule,
    fast_regions: Sequence[SourceEffectRegion],
) -> SourceEffectRegion:
    return _one_region(
        (
            region
            for region in fast_regions
            if region.region_kind in {"op", "inst"}
            and region.provenance_name == rule.fast_action.uop
        ),
        "method-descriptor fast action",
    )


def _source_local_callee(
    index: SourceEffectIndex,
    region: SourceEffectRegion,
    effect: SourceEffect,
    label: str,
) -> SourceEffectRegion:
    if effect.semantic_subject != "source-local-call":
        raise SourceEffectError(f"{label} is not a source-local call")
    return _region_for_symbol(index, effect.subject, label)


def _flags_expression(rule: SpecializationRule) -> str:
    candidates = []
    for guard in rule.guards:
        match = re.search(r"\bml_flags\s*!=\s*(.*)$", guard.condition)
        if match is not None:
            candidates.append(match.group(1).strip())
    if len(candidates) != 1:
        raise SourceEffectError(
            "method-descriptor guard does not expose one flags selector"
        )
    return candidates[0]


def _guard_type_symbol(rule: SpecializationRule) -> str:
    symbols = []
    for guard in rule.guards:
        symbols.extend(re.findall(
            r"Py_IS_TYPE\s*\([^,]+,\s*&\s*([A-Za-z_]\w*)\s*\)",
            guard.condition,
        ))
    unique = tuple(dict.fromkeys(symbols))
    if len(unique) != 1:
        raise SourceEffectError(
            "method-descriptor guard does not select one exact global type"
        )
    return unique[0]


def _selected_method_constructor_provider(
    index: SourceEffectIndex,
    flags_expression: str,
) -> tuple[SourceEffectRegion, SourceEffectRegion]:
    """Find the descriptor constructor arm and its selected vectorcall body."""

    wanted = _compact(flags_expression)
    candidates = []
    for region in index.regions:
        cases = tuple(region.effects_of("case"))
        writes = tuple(
            effect
            for effect in region.effects_of("write")
            if effect.subject == "vectorcall"
        )
        if not cases or not writes:
            continue
        for position, case in enumerate(cases):
            if _compact(case.subject) != wanted:
                continue
            next_case = (
                cases[position + 1].ordinal
                if position + 1 < len(cases)
                else 1 << 30
            )
            selected = tuple(
                effect
                for effect in writes
                if case.ordinal < effect.ordinal < next_case
            )
            if len(selected) != 1:
                continue
            provider_name = selected[0].value.lstrip("= ").strip()
            if re.fullmatch(r"[A-Za-z_]\w*", provider_name) is None:
                continue
            try:
                provider = _region_for_symbol(
                    index,
                    provider_name,
                    "selected method-descriptor vectorcall provider",
                )
            except SourceEffectError:
                continue
            local_calls = tuple(
                effect
                for effect in provider.effects_of("call")
                if effect.semantic_subject == "source-local-call"
            )
            entry_regions = []
            for effect in local_calls:
                try:
                    callee = _source_local_callee(
                        index,
                        provider,
                        effect,
                        "method-descriptor entry projection",
                    )
                except SourceEffectError:
                    continue
                if (
                    any(
                        item.atomic_contract_id == "recursion-check"
                        for item in callee.effects
                    )
                    and any(
                        item.field_kind == "method-descriptor-state"
                        for item in callee.effects
                    )
                ):
                    entry_regions.append(callee)
            if (
                len(_semantic_classes(entry_regions)) == 1
                and any(
                    effect.atomic_contract_id == "recursion-state-restore"
                    for effect in provider.effects
                )
            ):
                candidates.append((region, provider))
    grouped = {
        (constructor.semantic_hash, provider.semantic_hash):
            (constructor, provider)
        for constructor, provider in candidates
    }
    if len(grouped) != 1:
        raise SourceEffectError(
            "method-descriptor flags do not select one vectorcall route"
        )
    return next(iter(grouped.values()))


def _native_call(region: SourceEffectRegion, label: str) -> SourceEffect:
    return _one_effect(
        (
            effect
            for effect in region.effects_of("call")
            if effect.semantic_subject.startswith("indirect-call:")
            or effect.atomic_contract_id
            in {
                "native-trampoline-call-boundary",
                "method-descriptor-indirect-call-boundary",
            }
        ),
        label,
    )


def _native_entry_expression(effect: SourceEffect) -> str:
    if (
        effect.semantic_subject.startswith("indirect-call:")
        or effect.atomic_contract_id
        == "method-descriptor-indirect-call-boundary"
    ):
        return effect.subject
    if not effect.arguments:
        raise SourceEffectError("native trampoline call has no entrypoint")
    return effect.arguments[0]


def _native_payload_arguments(effect: SourceEffect) -> tuple[str, ...]:
    return (
        effect.arguments
        if (
            effect.semantic_subject.startswith("indirect-call:")
            or effect.atomic_contract_id
            == "method-descriptor-indirect-call-boundary"
        )
        else effect.arguments[1:]
    )


def _fast_native_provider(
    index: SourceEffectIndex,
    action: SourceEffectRegion,
) -> tuple[SourceEffectRegion, SourceEffect | None]:
    boundaries = tuple(
        effect
        for effect in action.effects_of("call")
        if effect.atomic_contract_id
        in {
            "method-descriptor-fast-call-boundary",
            "method-descriptor-fast-keywords-call-boundary",
        }
    )
    if len(boundaries) == 1:
        return (
            _region_for_symbol(
                index,
                boundaries[0].subject,
                "method-descriptor fast native provider",
            ),
            boundaries[0],
        )
    if boundaries:
        raise SourceEffectError(
            "method-descriptor fast helper boundary is ambiguous"
        )
    _native_call(action, "inline method-descriptor native call")
    return action, None


def _entrypoint_local(action: SourceEffectRegion) -> str:
    candidates = tuple(
        effect
        for effect in action.effects_of("write")
        if "ml_meth" in _compact(effect.value)
    )
    if len(candidates) != 1:
        raise SourceEffectError(
            "method-descriptor action does not project one ml_meth entrypoint"
        )
    reads = tuple(
        effect
        for effect in action.effects_of("read")
        if "ml_meth" in _compact(effect.subject)
    )
    if len(reads) != 1:
        raise SourceEffectError(
            "method-descriptor ml_meth projection is not source-bound"
        )
    return candidates[0].subject


def _write_values(region: SourceEffectRegion, subject: str) -> tuple[str, ...]:
    return tuple(
        _compact(effect.value)
        for effect in region.effects_of("write")
        if effect.subject == subject
    )


def _has_optional_self_shift(
    region: SourceEffectRegion,
    *, require_arity_update: bool,
) -> bool:
    branches = tuple(_compact(effect.value) for effect in region.effects_of("branch"))
    pointer_subjects = {
        effect.subject
        for effect in region.effects_of("write")
        if _compact(effect.value) == "=args"
    }
    pointer_subjects.update(
        effect.subject
        for effect in region.effects_of("write")
        if effect.subject == "args"
        and _compact(effect.value) == "--"
    )
    shifted = any(
        "--" in _write_values(region, subject)
        for subject in pointer_subjects
    )
    arity = (
        any(
            _compact(effect.value) == "=oparg"
            for effect in region.effects_of("write")
        )
        and any(
            _compact(effect.value) == "++"
            for effect in region.effects_of("write")
        )
    )
    return (
        any(
            "PyStackRef_IsNull" in item and "self_or_null" in item
            for item in branches
        )
        and shifted
        and (arity or not require_arity_update)
    )


def _action_shift_payload_locals(
    action: SourceEffectRegion,
) -> tuple[str, str, str]:
    """Recover receiver, shifted vector, and arity locals from source.

    These are the values passed across the fast helper boundary.  Recovering
    them separately from the helper body prevents a valid-looking helper from
    hiding a changed call-site argument such as ``arguments + 1``.
    """

    pointer_candidates = tuple(
        subject
        for subject in {
            effect.subject
            for effect in action.effects_of("write")
            if _compact(effect.value) == "=args"
        }
        if "--" in _write_values(action, subject)
    )
    arity_candidates = tuple(
        subject
        for subject in {
            effect.subject
            for effect in action.effects_of("write")
            if _compact(effect.value) == "=oparg"
        }
        if "++" in _write_values(action, subject)
    )
    if len(pointer_candidates) != 1 or len(arity_candidates) != 1:
        raise SourceEffectError(
            "method fastcall shift locals are incomplete or ambiguous"
        )
    pointer = pointer_candidates[0]
    arity = arity_candidates[0]
    borrows = tuple(
        effect
        for effect in action.effects_of("call")
        if effect.atomic_contract_id == "stackref-borrow-projection"
        and len(effect.arguments) == 1
        and _expression_key(effect.arguments[0])
        == _expression_key(f"{pointer}[0]")
    )
    if len(borrows) != 1:
        raise SourceEffectError(
            "method fastcall receiver projection is incomplete or ambiguous"
        )
    call_key = _call_expression(borrows[0])
    receiver_writes = tuple(
        effect
        for effect in action.effects_of("write")
        if call_key in _expression_key(effect.value)
    )
    if len(receiver_writes) != 1:
        raise SourceEffectError(
            "method fastcall receiver local is not source-bound"
        )
    return receiver_writes[0].subject, pointer, arity


def _validate_fast_helper_boundary(
    *,
    action: SourceEffectRegion,
    fast_provider: SourceEffectRegion,
    fast_boundary: SourceEffect | None,
    fast_native: SourceEffect,
    entry_local: str,
) -> None:
    """Compose the action call site with the selected helper parameters."""

    if fast_boundary is None:
        return
    parameters = fast_provider.parameters
    actuals = fast_boundary.arguments
    native_args = _native_payload_arguments(fast_native)
    if len(parameters) != len(actuals) or len(native_args) < 3:
        raise SourceEffectError(
            "method fast helper boundary arity changed"
        )

    receiver_local, pointer_local, arity_local = (
        _action_shift_payload_locals(action)
    )
    entry_parameter = _expression_key(
        _native_entry_expression(fast_native)
    )
    receiver_parameter = _expression_key(native_args[0])
    provider_pointer_candidates = tuple(dict.fromkeys(
        match.group(1)
        for effect in fast_provider.effects_of("call")
        if effect.atomic_contract_id == "stackref-borrow-projection"
        for argument in effect.arguments
        for match in [re.fullmatch(
            r"([A-Za-z_]\w*)\[0\]", _expression_key(argument)
        )]
        if match is not None and match.group(1) in parameters
    ))
    arity_identifiers = set(re.findall(
        r"\b[A-Za-z_]\w*\b", _expression_key(native_args[2])
    ))
    provider_arity_candidates = tuple(
        parameter
        for parameter in parameters
        if parameter in arity_identifiers
    )
    if (
        entry_parameter not in parameters
        or receiver_parameter not in parameters
        or len(provider_pointer_candidates) != 1
        or len(provider_arity_candidates) != 1
    ):
        raise SourceEffectError(
            "method fast helper payload parameters are ambiguous"
        )

    expected = {
        entry_parameter: entry_local,
        receiver_parameter: receiver_local,
        provider_pointer_candidates[0]: pointer_local,
        provider_arity_candidates[0]: arity_local,
    }
    if len(expected) != 4:
        raise SourceEffectError(
            "method fast helper payload roles are not distinct"
        )
    for parameter, source_local in expected.items():
        index = parameters.index(parameter)
        if _expression_key(actuals[index]) != _expression_key(source_local):
            raise SourceEffectError(
                "method fast helper call-site payload mapping changed"
            )


def _generic_call_region(
    generic_selected: Sequence[tuple[SourceEffectRegion, SourceEffect]],
) -> tuple[SourceEffectRegion, SourceEffect]:
    candidates = tuple(
        (region, effect)
        for region, effect in generic_selected
        if effect.kind == "call"
        and effect.atomic_contract_id == "generic-call-boundary"
    )
    if len(candidates) != 1:
        raise SourceEffectError(
            "method-descriptor generic CALL entry is ambiguous"
        )
    region, effect = candidates[0]
    if (
        len(effect.arguments) < 4
        or _compact(effect.arguments[3])
        not in {"PyStackRef_NULL", "NULL"}
    ):
        raise SourceEffectError(
            "selected generic CALL does not pass null keyword names"
        )
    if not _has_optional_self_shift(region, require_arity_update=True):
        raise SourceEffectError(
            "selected generic CALL argument shift changed"
        )
    return region, effect


def _write_from_entry_call(
    selected: SourceEffectRegion,
    enter_call: SourceEffect,
    native: SourceEffect,
) -> None:
    _write_from_call(
        selected,
        target=_native_entry_expression(native),
        call=enter_call,
        before_ordinal=native.ordinal,
        label="generic method native entrypoint",
    )


def _validate_entrypoint_dataflow(
    *,
    action: SourceEffectRegion,
    fast_provider: SourceEffectRegion,
    fast_boundary: SourceEffect | None,
    fast_native: SourceEffect,
    entry_local: str,
    selected_provider: SourceEffectRegion,
    enter_provider: SourceEffectRegion,
    enter_call: SourceEffect,
    generic_native: SourceEffect,
) -> None:
    fast_entry = _native_entry_expression(fast_native)
    if fast_boundary is None:
        if _expression_key(fast_entry) != _expression_key(entry_local):
            raise SourceEffectError(
                "inline method native call does not use projected ml_meth"
            )
    else:
        if entry_local not in fast_boundary.arguments:
            raise SourceEffectError(
                "method helper boundary drops the projected ml_meth"
            )
        if (
            _expression_key(fast_entry)
            not in {_expression_key(item) for item in fast_provider.parameters}
            and _expression_key(fast_entry)
            != _expression_key(entry_local)
        ):
            raise SourceEffectError(
                "method helper native call does not use its entrypoint parameter"
            )
    returns = tuple(
        effect
        for effect in enter_provider.effects_of("return")
        if "ml_meth" in _compact(effect.subject)
    )
    if len(returns) != 1:
        raise SourceEffectError(
            "generic method entry provider does not return descriptor ml_meth"
        )
    _write_from_entry_call(
        selected_provider, enter_call, generic_native
    )


def _borrowed_indexes(region: SourceEffectRegion) -> frozenset[int]:
    indexes = set()
    writes = {
        effect.subject: effect.value
        for effect in region.effects_of("write")
        if re.search(r"\[\s*[01]\s*\]", effect.value)
    }
    for effect in region.effects_of("call"):
        if effect.atomic_contract_id != "stackref-borrow-projection":
            continue
        for argument in effect.arguments:
            direct = re.search(r"\[\s*([01])\s*\]", argument)
            if direct is not None:
                indexes.add(int(direct.group(1)))
                continue
            value = writes.get(argument)
            if value is not None:
                indirect = re.search(r"\[\s*([01])\s*\]", value)
                if indirect is not None:
                    indexes.add(int(indirect.group(1)))
    return frozenset(indexes)


def _validate_payload_shape(
    *,
    variant_kind: str,
    action: SourceEffectRegion,
    fast_native: SourceEffect,
    generic_native: SourceEffect,
    selected_provider: SourceEffectRegion,
) -> str:
    fast_args = tuple(
        _compact(item) for item in _native_payload_arguments(fast_native)
    )
    generic_args = tuple(
        _compact(item) for item in _native_payload_arguments(generic_native)
    )
    borrowed = _borrowed_indexes(action)
    nargs_calls = tuple(
        effect
        for effect in selected_provider.effects_of("call")
        if "NARGS" in effect.subject
    )
    if len(nargs_calls) != 1:
        raise SourceEffectError(
            "selected method vectorcall has no unique arity projection"
        )

    if variant_kind in {"fastcall", "fastcall-keywords"}:
        expected_len = 4 if variant_kind.endswith("keywords") else 3
        if len(fast_args) != expected_len or len(generic_args) != expected_len:
            raise SourceEffectError("method fastcall payload arity changed")
        fast_arity = fast_args[2]
        fast_arity_is_minus_one = "-1" in fast_arity or any(
            effect.subject == fast_native.arguments[2]
            and "-1" in _compact(effect.value)
            for effect in action.effects_of("write")
        )
        if (
            not any("+1" in item for item in fast_args)
            or not fast_arity_is_minus_one
            or "args[0]" not in generic_args[0]
            or "+1" not in generic_args[1]
            or "-1" not in generic_args[2]
        ):
            raise SourceEffectError(
                "method fastcall receiver/vector/arity dataflow changed"
            )
        if variant_kind.endswith("keywords"):
            if fast_args[-1] != "NULL" or generic_args[-1] != "kwnames":
                raise SourceEffectError(
                    "method keyword payload no longer selects null keywords"
                )
            return "method-fastcall-keywords-same-entry+receiver+vector+arity+null-keywords"
        return "method-fastcall-same-entry+receiver+vector+arity"

    if variant_kind == "noargs":
        if (
            len(fast_args) != 2
            or len(generic_args) != 2
            or fast_args[1] != "NULL"
            or generic_args != ("args[0]", "NULL")
            or 0 not in borrowed
        ):
            raise SourceEffectError("method NOARGS payload dataflow changed")
        if not any(
            _compact(effect.value or effect.subject) == "nargs!=1"
            for effect in selected_provider.effects_of("branch")
        ):
            raise SourceEffectError("method NOARGS generic arity check changed")
        return "method-noargs-same-entry+receiver+null-argument"

    if variant_kind == "one-arg":
        if (
            len(fast_args) != 2
            or len(generic_args) != 2
            or generic_args != ("args[0]", "args[1]")
            or not {0, 1} <= borrowed
        ):
            raise SourceEffectError("method METH_O payload dataflow changed")
        if not any(
            _compact(effect.value or effect.subject) == "nargs!=2"
            for effect in selected_provider.effects_of("branch")
        ):
            raise SourceEffectError("method METH_O generic arity check changed")
        return "method-one-arg-same-entry+receiver+single-argument"

    raise SourceEffectError("unsupported method descriptor payload kind")


def _method_validation_regions(
    index: SourceEffectIndex,
    selected_provider: SourceEffectRegion,
) -> tuple[SourceEffectRegion, SourceEffectRegion]:
    check_calls = tuple(
        effect
        for effect in selected_provider.effects_of("call")
        if effect.semantic_subject == "source-local-call"
        and "check" in effect.subject.lower()
    )
    candidates = []
    for call in check_calls:
        try:
            check = _source_local_callee(
                index, selected_provider, call, "method validation"
            )
        except SourceEffectError:
            continue
        nested = tuple(
            effect
            for effect in check.effects_of("call")
            if effect.semantic_subject == "source-local-call"
        )
        receiver_regions = []
        for effect in nested:
            try:
                region = _source_local_callee(
                    index, check, effect, "descriptor receiver validation"
                )
            except SourceEffectError:
                continue
            if any(
                item.atomic_contract_id == "predicate-or-lock"
                for item in region.effects
            ):
                receiver_regions.append(region)
        if len(_semantic_classes(receiver_regions)) == 1:
            candidates.append((check, receiver_regions[0]))
    grouped = {
        (check.semantic_hash, receiver.semantic_hash): (check, receiver)
        for check, receiver in candidates
    }
    if len(grouped) != 1:
        raise SourceEffectError(
            "selected method vectorcall validation route is ambiguous"
        )
    return next(iter(grouped.values()))


def _validation_success_expression(
    rule: SpecializationRule,
    method_check: SourceEffectRegion,
    receiver_check: SourceEffectRegion,
) -> str:
    method_branches = tuple(
        effect.value or effect.subject
        for effect in method_check.effects_of("branch")
    )
    receiver_branches = tuple(
        effect.value or effect.subject
        for effect in receiver_check.effects_of("branch")
    )
    if (
        not any("nargs < 1" in value for value in method_branches)
        or not any("kwnames" in value for value in method_branches)
        or not any("TypeCheck" in value for value in receiver_branches)
    ):
        raise SourceEffectError(
            "generic method validation conditions changed"
        )
    return " && ".join((
        *(guard.condition for guard in rule.guards),
        *method_branches,
        *receiver_branches,
    ))


def extract_method_descriptor_call_observable_ir(
    *,
    index: SourceEffectIndex,
    rule: SpecializationRule,
    variant_id: str,
    fast_regions: Sequence[SourceEffectRegion],
    generic_regions: Sequence[SourceEffectRegion],
    generic_selected: Sequence[tuple[SourceEffectRegion, SourceEffect]],
    generic_binding: SourceEvidenceBinding,
) -> GuardSelectedNativeCallObservableIR:
    """Extract only CALL's generic vectorcall route selected by the guard."""

    if rule.family != "CALL" or rule.deopt.target != "CALL":
        raise SourceEffectError(
            "method-descriptor observable path is not a CALL route"
        )
    kind = _variant_kind(variant_id)
    action = _action_region(rule, fast_regions)
    fast_provider, fast_boundary = _fast_native_provider(index, action)
    fast_native = _native_call(
        fast_provider, "method-descriptor fast native call"
    )
    entry_local = _entrypoint_local(action)
    (
        guard_protocol,
        guard_layout,
        guard_sources,
    ) = _extract_fast_guard_prefix(
        rule=rule,
        fast_regions=fast_regions,
        fast_provider=action,
    )

    generic_call_region, generic_entry_call = _generic_call_region(
        generic_selected
    )
    generic_entry = _region_for_symbol(
        index,
        generic_entry_call.subject,
        "method-descriptor generic entry provider",
    )
    (
        vectorcall,
        vectorcall_tstate,
        _selector_call,
        selector,
    ) = _resolve_vectorcall_dispatch_chain(index, generic_entry)
    constructor, selected_provider = _selected_method_constructor_provider(
        index, _flags_expression(rule)
    )
    enter_calls = []
    for effect in selected_provider.effects_of("call"):
        if effect.semantic_subject != "source-local-call":
            continue
        try:
            candidate = _source_local_callee(
                index,
                selected_provider,
                effect,
                "method native-entry candidate",
            )
        except SourceEffectError:
            continue
        if (
            any(
                item.atomic_contract_id == "recursion-check"
                for item in candidate.effects
            )
            and any(
                item.field_kind == "method-descriptor-state"
                for item in candidate.effects
            )
        ):
            enter_calls.append((effect, candidate))
    if len(enter_calls) != 1:
        raise SourceEffectError(
            "method-descriptor generic entry projection is ambiguous"
        )
    enter_call, enter_provider = enter_calls[0]
    generic_native = _native_call(
        selected_provider, "method-descriptor generic native call"
    )
    _validate_entrypoint_dataflow(
        action=action,
        fast_provider=fast_provider,
        fast_boundary=fast_boundary,
        fast_native=fast_native,
        entry_local=entry_local,
        selected_provider=selected_provider,
        enter_provider=enter_provider,
        enter_call=enter_call,
        generic_native=generic_native,
    )
    _validate_fast_helper_boundary(
        action=action,
        fast_provider=fast_provider,
        fast_boundary=fast_boundary,
        fast_native=fast_native,
        entry_local=entry_local,
    )
    if kind in {"fastcall", "fastcall-keywords"}:
        if not _has_optional_self_shift(
            action, require_arity_update=True
        ):
            raise SourceEffectError(
                "method fastcall action argument shift changed"
            )
    elif not _has_optional_self_shift(
        action, require_arity_update=False
    ):
        raise SourceEffectError(
            "method descriptor action receiver shift changed"
        )
    payload_dataflow = _validate_payload_shape(
        variant_kind=kind,
        action=action,
        fast_native=fast_native,
        generic_native=generic_native,
        selected_provider=selected_provider,
    )

    method_check, receiver_check = _method_validation_regions(
        index, selected_provider
    )
    validation_expression = _validation_success_expression(
        rule, method_check, receiver_check
    )
    recursion_entry_call = _one_effect(
        (
            effect
            for effect in enter_provider.effects_of("call")
            if effect.atomic_contract_id == "recursion-check"
        ),
        "method generic recursion entry",
    )
    recursion_entry_provider = _region_for_symbol(
        index,
        recursion_entry_call.subject,
        "method generic recursion-entry provider",
    )
    recursion_expression = _recursion_success_expression(
        recursion_entry_provider
    )
    recursion_restore_call = _one_effect(
        (
            effect
            for effect in selected_provider.effects_of("call")
            if effect.atomic_contract_id == "recursion-state-restore"
        ),
        "method generic recursion restore",
    )
    recursion_restore_provider = _region_for_symbol(
        index,
        recursion_restore_call.subject,
        "method generic recursion-restore provider",
    )
    if any(
        effect.atomic_contract_observable
        for effect in recursion_restore_provider.effects
    ):
        raise SourceEffectError(
            "method generic recursion restore became observable"
        )
    result_check = _one_effect(
        (
            effect
            for effect in vectorcall_tstate.effects_of("call")
            if effect.semantic_subject == "source-local-call"
            and effect.ordinal
            > max(
                item.ordinal
                for item in vectorcall_tstate.effects_of("call")
                if item.semantic_subject.startswith("indirect-call:")
            )
        ),
        "method generic result validation",
    )
    result_validation_provider = _region_for_symbol(
        index,
        result_check.subject,
        "method generic function-result validator",
    )
    _validate_result_validation_region(result_validation_provider)
    result_expression = _native_result_coherence_expression(fast_provider)

    frame_predicates = tuple(
        condition
        for condition, direction in generic_binding.path_predicates
        if direction == "false" and "PyFunction_Type" in condition
    )
    monitoring_predicates = tuple(
        condition
        for condition, direction in generic_binding.path_predicates
        if direction == "false" and "INSTRUMENTED_CALL" in condition
    )
    if len(frame_predicates) != 1 or len(monitoring_predicates) != 1:
        raise SourceEffectError(
            "method generic path lost frame/monitoring exclusions"
        )
    frame_types = re.findall(
        r"Py_TYPE\s*\([^)]*\)\s*==\s*&\s*([A-Za-z_]\w*)",
        frame_predicates[0],
    )
    monitored = tuple(dict.fromkeys(re.findall(
        r"\b(INSTRUMENTED_CALL(?:_[A-Z_]+)?)\b",
        monitoring_predicates[0],
    )))
    if len(frame_types) != 1 or len(monitored) != 1:
        raise SourceEffectError(
            "method generic selector symbols are ambiguous"
        )

    role_regions = (
        ("fast-provider", action),
        ("fast-native-provider", fast_provider),
        ("generic-call-shift", generic_call_region),
        ("generic-entry", generic_entry),
        ("vectorcall-provider", vectorcall),
        ("vectorcall-tstate", vectorcall_tstate),
        ("vectorcall-selector", selector),
        ("vectorcall-constructor", constructor),
        ("selected-vectorcall", selected_provider),
        ("method-validation", method_check),
        ("receiver-validation", receiver_check),
        ("native-entry-projection", enter_provider),
        ("recursion-entry", recursion_entry_provider),
        ("recursion-restore", recursion_restore_provider),
        ("result-validation", result_validation_provider),
    )
    slices = tuple(
        _source_slice(role, region) for role, region in role_regions
    )
    preconditions = (
        _observable_precondition(
            semantic_kind="method-descriptor-validation-success",
            normalized_condition=(
                "exact-receiver+guarded-arity+null-keywords-imply-"
                "method-validation-success"
            ),
            source_expression=validation_expression,
            source_roles=(
                "fast-provider",
                "generic-call-shift",
                "selected-vectorcall",
                "method-validation",
                "receiver-validation",
            ),
            source_slices=slices,
        ),
        _observable_precondition(
            semantic_kind="recursion-entry-success",
            normalized_condition=(
                "recursion-entry-expression-evaluates-zero-and-"
                "restore-has-no-observable-effect"
            ),
            source_expression=recursion_expression,
            source_roles=(
                "native-entry-projection",
                "recursion-entry",
                "recursion-restore",
            ),
            source_slices=slices,
        ),
        _observable_precondition(
            semantic_kind="native-result-error-coherence",
            normalized_condition="result-nonnull-xor-error-set",
            source_expression=result_expression,
            source_roles=(
                "fast-native-provider",
                "vectorcall-tstate",
                "result-validation",
            ),
            source_slices=slices,
        ),
    )
    result = GuardSelectedNativeCallObservableIR(
        schema_version=(
            METHOD_DESCRIPTOR_CALL_OBSERVABLE_IR_SCHEMA_VERSION
        ),
        grammar_id=METHOD_DESCRIPTOR_CALL_OBSERVABLE_IR_GRAMMAR_ID,
        variant_id=variant_id,
        guard_type_symbol=_guard_type_symbol(rule),
        generic_frame_type_symbol=frame_types[0],
        generic_opcode_symbol=rule.deopt.target,
        generic_opcode_value=_opcode_value(
            Path(index.cpython_root), rule.deopt.target
        ),
        instrumented_opcode_symbol=monitored[0],
        instrumented_opcode_value=_opcode_value(
            Path(index.cpython_root), monitored[0]
        ),
        fast_provider=action.provenance_name,
        generic_entry_provider=generic_entry.provenance_name,
        vectorcall_provider=vectorcall.provenance_name,
        vectorcall_tstate_provider=vectorcall_tstate.provenance_name,
        vectorcall_selector_provider=selector.provenance_name,
        vectorcall_constructor_provider=constructor.provenance_name,
        selected_vectorcall_provider=selected_provider.provenance_name,
        native_entry_projection_provider=enter_provider.provenance_name,
        self_projection_provider=selected_provider.provenance_name,
        nargs_projection_provider="PyVectorcall_NARGS",
        payload_components=(
            "native-entrypoint",
            "self",
            "argument-vector",
            "positional-arity",
            "keyword-names",
        ),
        payload_dataflow_kind=payload_dataflow,
        fast_guard_effect_protocol=guard_protocol,
        fast_guard_layout_kind=guard_layout,
        fast_guard_source_bindings=guard_sources,
        generic_only_observable_effects=(
            "generic-method-descriptor-validation-observation",
            "generic-recursion-entry-and-restore-observation",
            "generic-function-result-validation-observation",
        ),
        observable_preconditions=preconditions,
        generic_path_predicates=generic_binding.path_predicates,
        source_slices=slices,
        semantic_sha256="",
        binding_sha256="",
    ).with_identity()
    validate_method_descriptor_call_observable_ir(result)
    return result


def validate_method_descriptor_call_observable_ir(
    ir: GuardSelectedNativeCallObservableIR,
) -> None:
    sha = re.compile(r"[0-9a-f]{64}")
    kind = _variant_kind(ir.variant_id)
    expected_dataflow = {
        "fastcall": "method-fastcall-same-entry+receiver+vector+arity",
        "fastcall-keywords": (
            "method-fastcall-keywords-same-entry+receiver+vector+arity+"
            "null-keywords"
        ),
        "noargs": "method-noargs-same-entry+receiver+null-argument",
        "one-arg": (
            "method-one-arg-same-entry+receiver+single-argument"
        ),
    }[kind]
    source_roles = {item.role for item in ir.source_slices}
    guard_roles = {item.role for item in ir.fast_guard_source_bindings}
    preconditions = {
        item.semantic_kind: item for item in ir.observable_preconditions
    }
    expected_preconditions = {
        "method-descriptor-validation-success": (
            "exact-receiver+guarded-arity+null-keywords-imply-"
            "method-validation-success",
            (
                "fast-provider",
                "generic-call-shift",
                "selected-vectorcall",
                "method-validation",
                "receiver-validation",
            ),
        ),
        "recursion-entry-success": (
            "recursion-entry-expression-evaluates-zero-and-"
            "restore-has-no-observable-effect",
            (
                "native-entry-projection",
                "recursion-entry",
                "recursion-restore",
            ),
        ),
        "native-result-error-coherence": (
            "result-nonnull-xor-error-set",
            (
                "fast-native-provider",
                "vectorcall-tstate",
                "result-validation",
            ),
        ),
    }
    identifiers = (
        ir.guard_type_symbol,
        ir.generic_frame_type_symbol,
        ir.generic_opcode_symbol,
        ir.instrumented_opcode_symbol,
        ir.fast_provider,
        ir.generic_entry_provider,
        ir.vectorcall_provider,
        ir.vectorcall_tstate_provider,
        ir.vectorcall_selector_provider,
        ir.vectorcall_constructor_provider,
        ir.selected_vectorcall_provider,
        ir.native_entry_projection_provider,
        ir.self_projection_provider,
        ir.nargs_projection_provider,
    )
    required_roles = {
        "fast-provider",
        "fast-native-provider",
        "generic-call-shift",
        "generic-entry",
        "vectorcall-provider",
        "vectorcall-tstate",
        "vectorcall-selector",
        "vectorcall-constructor",
        "selected-vectorcall",
        "method-validation",
        "receiver-validation",
        "native-entry-projection",
        "recursion-entry",
        "recursion-restore",
        "result-validation",
    }
    if (
        ir.schema_version
        != METHOD_DESCRIPTOR_CALL_OBSERVABLE_IR_SCHEMA_VERSION
        or ir.grammar_id != METHOD_DESCRIPTOR_CALL_OBSERVABLE_IR_GRAMMAR_ID
        or any(re.fullmatch(r"[A-Za-z_]\w*", item) is None for item in identifiers)
        or ir.generic_opcode_value == ir.instrumented_opcode_value
        or ir.payload_components
        != (
            "native-entrypoint",
            "self",
            "argument-vector",
            "positional-arity",
            "keyword-names",
        )
        or ir.payload_dataflow_kind != expected_dataflow
        or ir.fast_guard_effect_protocol
        != METHOD_DESCRIPTOR_CALL_GUARD_EFFECT_PROTOCOL
        or ir.fast_guard_layout_kind
        not in {
            "inline-action-prefix",
            "separate-prefix-members",
            "mixed-prefix-members-and-inline-prefix",
        }
        or not ir.fast_guard_source_bindings
        or len(guard_roles) != len(ir.fast_guard_source_bindings)
        or any(
            not item.role.startswith("fast-guard-")
            or not item.source_file
            or not (1 <= item.start_line <= item.end_line)
            or sha.fullmatch(item.source_sha256) is None
            or sha.fullmatch(item.semantic_sha256) is None
            for item in ir.fast_guard_source_bindings
        )
        or ir.generic_only_observable_effects
        != (
            "generic-method-descriptor-validation-observation",
            "generic-recursion-entry-and-restore-observation",
            "generic-function-result-validation-observation",
        )
        or set(preconditions) != set(expected_preconditions)
        or any(
            item.normalized_condition != expected_preconditions[name][0]
            or item.source_roles != expected_preconditions[name][1]
            or not item.source_expression
            or sha.fullmatch(item.semantic_sha256) is None
            or sha.fullmatch(item.binding_sha256) is None
            or not set(item.source_roles) <= source_roles
            for name, item in preconditions.items()
        )
        or len(ir.generic_path_predicates) != 2
        or any(
            direction != "false"
            for _, direction in ir.generic_path_predicates
        )
        or source_roles != required_roles
        or len(ir.source_slices) != len(required_roles)
        or any(
            not item.source_file
            or not (1 <= item.start_line <= item.end_line)
            or sha.fullmatch(item.source_sha256) is None
            or sha.fullmatch(item.semantic_sha256) is None
            for item in ir.source_slices
        )
        or sha.fullmatch(ir.semantic_sha256) is None
        or sha.fullmatch(ir.binding_sha256) is None
        or ir.semantic_sha256 != ir.with_identity().semantic_sha256
        or ir.binding_sha256 != ir.with_identity().binding_sha256
    ):
        raise SourceEffectError(
            "invalid method-descriptor CALL observable IR"
        )
