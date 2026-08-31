from __future__ import annotations

"""Guard-selected observable C path for exact builtin C-function calls.

This IR deliberately stops at the native C function pointer.  It proves the
part of the fast/generic comparison that can be obtained from CPython source:
both routes project and invoke the same native entry point with the same
``self``, argument vector, arity, and keyword-name value.  Effects that exist
only on the generic route (recursion accounting and result validation) remain
explicit residual obligations instead of being hidden in a helper contract.
"""

from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
from pathlib import Path
import re
from typing import Iterable, Sequence

from .ir import SpecializationRule
from .guard_prefix_ir import GUARD_EVALUATION_PREFIX_PROTOCOL
from .source_effect_ir import (
    SourceEffect,
    SourceEffectError,
    SourceEffectIndex,
    SourceEffectRegion,
    SourceEvidenceBinding,
)


BUILTIN_CALL_OBSERVABLE_IR_SCHEMA_VERSION = 4
BUILTIN_CALL_OBSERVABLE_IR_GRAMMAR_ID = (
    "cpython.call.exact-cfunction.guard-selected-native-payload.v4"
)
BUILTIN_CALL_GUARD_EFFECT_PROTOCOL = GUARD_EVALUATION_PREFIX_PROTOCOL


def _digest(value: object) -> str:
    return sha256(
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        ).encode()
    ).hexdigest()


def _compact(text: str) -> str:
    return re.sub(r"\s+", "", text).strip("()")


@dataclass(frozen=True)
class BuiltinCallSourceSlice:
    role: str
    symbol: str
    source_file: str
    start_line: int
    end_line: int
    source_sha256: str
    semantic_sha256: str


@dataclass(frozen=True)
class BuiltinCallObservablePrecondition:
    """One source-derived admissibility condition for the CALL quotient.

    ``semantic_kind`` and ``normalized_condition`` are name-independent proof
    vocabulary.  ``source_expression`` and ``source_roles`` bind that meaning
    back to the concrete CPython implementation without making a helper name
    the semantic authority.
    """

    semantic_kind: str
    normalized_condition: str
    source_expression: str
    source_roles: tuple[str, ...]
    semantic_sha256: str
    binding_sha256: str


@dataclass(frozen=True)
class BuiltinCallObservableIR:
    schema_version: int
    grammar_id: str
    variant_id: str
    guard_type_symbol: str
    generic_frame_type_symbol: str
    generic_opcode_symbol: str
    generic_opcode_value: int
    instrumented_opcode_symbol: str
    instrumented_opcode_value: int
    fast_provider: str
    generic_entry_provider: str
    vectorcall_provider: str
    vectorcall_tstate_provider: str
    vectorcall_selector_provider: str
    vectorcall_constructor_provider: str
    selected_vectorcall_provider: str
    native_entry_projection_provider: str
    self_projection_provider: str
    nargs_projection_provider: str
    payload_components: tuple[str, ...]
    payload_dataflow_kind: str
    fast_guard_effect_protocol: str
    fast_guard_layout_kind: str
    fast_guard_source_bindings: tuple[BuiltinCallSourceSlice, ...]
    generic_only_observable_effects: tuple[str, ...]
    observable_preconditions: tuple[BuiltinCallObservablePrecondition, ...]
    generic_path_predicates: tuple[tuple[str, str], ...]
    source_slices: tuple[BuiltinCallSourceSlice, ...]
    semantic_sha256: str
    binding_sha256: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)

    def semantic_payload(self) -> dict[str, object]:
        return {
            "grammar": self.grammar_id,
            "variant": self.variant_id,
            "payload": self.payload_components,
            "payload-dataflow": self.payload_dataflow_kind,
            "fast-guard-effect-protocol": self.fast_guard_effect_protocol,
            "generic-only": self.generic_only_observable_effects,
            "preconditions": tuple(
                (
                    item.semantic_kind,
                    item.normalized_condition,
                    item.source_roles,
                    item.semantic_sha256,
                )
                for item in self.observable_preconditions
            ),
            "path-directions": tuple(
                direction for _, direction in self.generic_path_predicates
            ),
        }

    def binding_payload(self) -> dict[str, object]:
        slices_by_role = {item.role: item for item in self.source_slices}
        return {
            "semantic": self.semantic_payload(),
            "symbols": {
                "guard-type": self.guard_type_symbol,
                "frame-type": self.generic_frame_type_symbol,
                "generic-opcode": (
                    self.generic_opcode_symbol,
                    self.generic_opcode_value,
                ),
                "instrumented-opcode": (
                    self.instrumented_opcode_symbol,
                    self.instrumented_opcode_value,
                ),
                "fast": self.fast_provider,
                "generic-entry": self.generic_entry_provider,
                "vectorcall": self.vectorcall_provider,
                "vectorcall-tstate": self.vectorcall_tstate_provider,
                "selector": self.vectorcall_selector_provider,
                "constructor": self.vectorcall_constructor_provider,
                "selected-vectorcall": self.selected_vectorcall_provider,
                "entry-projection": self.native_entry_projection_provider,
                "recursion-entry": slices_by_role["recursion-entry"].symbol,
                "recursion-restore": slices_by_role["recursion-restore"].symbol,
                "self-projection": self.self_projection_provider,
                "nargs-projection": self.nargs_projection_provider,
                "result-check": slices_by_role["result-validation"].symbol,
            },
            "fast-guard-layout": self.fast_guard_layout_kind,
            "fast-guard-sources": tuple(
                asdict(item) for item in self.fast_guard_source_bindings
            ),
            "precondition-source-expressions": tuple(
                item.source_expression for item in self.observable_preconditions
            ),
            "path-predicates": self.generic_path_predicates,
            "source": tuple(asdict(item) for item in self.source_slices),
        }

    def with_identity(self) -> "BuiltinCallObservableIR":
        semantic_sha256 = _digest(self.semantic_payload())
        identified = replace(self, semantic_sha256=semantic_sha256)
        return replace(
            identified,
            binding_sha256=_digest(identified.binding_payload()),
        )


# Canonical names used by additional native-call families.  The original
# Builtin* spellings remain public for artifact compatibility, but the record
# itself contains no Python denotation for a builtin: it is a source-bound
# guard-selected opaque native-call payload.  Method descriptors and future
# native-call routes reuse this representation with their own grammar and
# validator instead of teaching the CompCert layer another family-specific
# tuple format.
GuardSelectedNativeCallSourceSlice = BuiltinCallSourceSlice
GuardSelectedNativeCallObservablePrecondition = BuiltinCallObservablePrecondition
GuardSelectedNativeCallObservableIR = BuiltinCallObservableIR


def _semantic_classes(
    regions: Iterable[SourceEffectRegion],
) -> tuple[tuple[SourceEffectRegion, ...], ...]:
    grouped: dict[str, list[SourceEffectRegion]] = {}
    for region in regions:
        grouped.setdefault(region.semantic_hash, []).append(region)
    return tuple(tuple(items) for items in grouped.values())


def _one_region(
    regions: Iterable[SourceEffectRegion], label: str
) -> SourceEffectRegion:
    classes = _semantic_classes(regions)
    if len(classes) != 1:
        raise SourceEffectError(
            f"expected one semantic {label} region, got {len(classes)}"
        )
    return sorted(
        classes[0],
        key=lambda item: (
            item.span.source_file,
            item.span.start_line,
            item.source_hash,
        ),
    )[0]


def _region_for_symbol(
    index: SourceEffectIndex, symbol: str, label: str
) -> SourceEffectRegion:
    return _one_region(
        (
            region
            for region in index.regions
            if region.region_kind == "function"
            and region.provenance_name == symbol
        ),
        label,
    )


def _one_effect(
    effects: Iterable[SourceEffect], label: str
) -> SourceEffect:
    items = tuple(effects)
    if len(items) != 1:
        raise SourceEffectError(
            f"expected one {label} effect, got {len(items)}"
        )
    return items[0]


def _expression_key(text: str) -> str:
    return re.sub(r"\s+", "", text).removeprefix("=")


def _call_expression(effect: SourceEffect) -> str:
    return _expression_key(
        f"{effect.subject}({','.join(effect.arguments)})"
    )


def _write_from_call(
    region: SourceEffectRegion,
    *,
    target: str,
    call: SourceEffect,
    before_ordinal: int,
    label: str,
) -> SourceEffect:
    target_key = _expression_key(target)
    call_key = _call_expression(call)
    matches = tuple(
        effect
        for effect in region.effects_of("write")
        if effect.ordinal < before_ordinal
        and _expression_key(effect.subject) == target_key
        and call_key in _expression_key(effect.value)
    )
    if len(matches) != 1:
        raise SourceEffectError(
            f"expected one {label} dataflow write, got {len(matches)}"
        )
    return matches[0]


def _indexed_zero_expression(text: str) -> str | None:
    match = re.fullmatch(r"([A-Za-z_]\w*)\[0\]", _expression_key(text))
    return None if match is None else match.group(1)


def _validate_meth_o_payload_dataflow(
    *,
    rule: SpecializationRule,
    fast_provider: SourceEffectRegion,
    selected_provider: SourceEffectRegion,
    enter_provider: SourceEffectRegion,
    fast_function_projection: SourceEffect,
    fast_self_projection: SourceEffect,
    generic_function_projection: SourceEffect,
    generic_self_projection: SourceEffect,
    nargs_projection: SourceEffect,
    enter_call: SourceEffect,
    fast_native_call: SourceEffect,
    generic_native_call: SourceEffect,
) -> str:
    """Check the METH_O payload by local def-use structure.

    This is intentionally stricter than recognizing the trampoline helper:
    the entry point and ``self`` must come from the same exact C-function
    object, while the third native argument must be the borrowed element zero
    of the fast stack vector and element zero of the generic PyObject vector.
    Local variable spellings are irrelevant.
    """

    if (
        len(fast_native_call.arguments) != 3
        or len(generic_native_call.arguments) != 3
        or len(fast_function_projection.arguments) != 1
        or len(fast_self_projection.arguments) != 1
        or len(generic_function_projection.arguments) != 1
        or len(generic_self_projection.arguments) != 1
        or not rule.fast_action.inputs
    ):
        raise SourceEffectError("METH_O native payload arity changed")

    fast_callable = fast_function_projection.arguments[0]
    if fast_self_projection.arguments[0] != fast_callable:
        raise SourceEffectError(
            "METH_O fast entry point and self use different callables"
        )
    _write_from_call(
        fast_provider,
        target=fast_native_call.arguments[0],
        call=fast_function_projection,
        before_ordinal=fast_native_call.ordinal,
        label="METH_O fast entrypoint",
    )
    if (
        _expression_key(fast_native_call.arguments[1])
        != _call_expression(fast_self_projection)
    ):
        raise SourceEffectError("METH_O fast self projection changed")

    callable_borrows = tuple(
        effect
        for effect in fast_provider.effects_of("call")
        if effect.atomic_contract_id == "stackref-borrow-projection"
        and effect.arguments == (rule.fast_action.inputs[0],)
    )
    if len(callable_borrows) != 1:
        raise SourceEffectError(
            "METH_O fast callable is not borrowed from the callable input"
        )
    _write_from_call(
        fast_provider,
        target=fast_callable,
        call=callable_borrows[0],
        before_ordinal=fast_function_projection.ordinal,
        label="METH_O fast callable",
    )

    argument_borrow = _one_effect(
        (
            effect
            for effect in fast_provider.effects_of("call")
            if effect.atomic_contract_id == "stackref-borrow-projection"
            and _call_expression(effect)
            == _expression_key(fast_native_call.arguments[2])
        ),
        "METH_O fast positional-argument borrow",
    )
    if (
        len(argument_borrow.arguments) != 1
        or re.fullmatch(r"[A-Za-z_]\w*", argument_borrow.arguments[0]) is None
    ):
        raise SourceEffectError("METH_O fast positional argument changed")
    argument_local = argument_borrow.arguments[0]
    argument_writes = tuple(
        effect
        for effect in fast_provider.effects_of("write")
        if effect.ordinal < fast_native_call.ordinal
        and effect.subject == argument_local
        and _indexed_zero_expression(effect.value) is not None
    )
    if len(argument_writes) != 1:
        raise SourceEffectError(
            "METH_O fast argument does not originate at vector element zero"
        )
    fast_argument_vector = _indexed_zero_expression(argument_writes[0].value)
    assert fast_argument_vector is not None
    if fast_argument_vector not in rule.fast_action.inputs:
        raise SourceEffectError(
            "METH_O fast argument vector is not a macro input"
        )

    if len(enter_call.arguments) < 2:
        raise SourceEffectError("METH_O generic recursion entry changed")
    generic_callable = enter_call.arguments[-1]
    if (
        generic_function_projection.arguments[0] != generic_callable
        or generic_self_projection.arguments[0] != generic_callable
    ):
        raise SourceEffectError(
            "METH_O generic entry point and self use different callables"
        )
    _write_from_call(
        selected_provider,
        target=generic_native_call.arguments[0],
        call=enter_call,
        before_ordinal=generic_native_call.ordinal,
        label="METH_O generic entrypoint",
    )
    if (
        _expression_key(generic_native_call.arguments[1])
        != _call_expression(generic_self_projection)
    ):
        raise SourceEffectError("METH_O generic self projection changed")
    if _indexed_zero_expression(generic_native_call.arguments[2]) is None:
        raise SourceEffectError(
            "METH_O generic argument is not vector element zero"
        )

    nargs_writes = tuple(
        effect
        for effect in selected_provider.effects_of("write")
        if _call_expression(nargs_projection)
        in _expression_key(effect.value)
    )
    if len(nargs_writes) != 1:
        raise SourceEffectError("METH_O generic arity projection changed")
    nargs_name = _expression_key(nargs_writes[0].subject)
    if not any(
        _expression_key(effect.value or effect.subject)
        in {f"{nargs_name}!=1", f"1!={nargs_name}"}
        for effect in selected_provider.effects_of("branch")
    ):
        raise SourceEffectError("METH_O generic one-argument check changed")

    return "meth-o-same-callable+single-positional-argument"


def _condition_mentions_call(condition: str, subject: str) -> bool:
    if re.fullmatch(r"[A-Za-z_]\w*", subject) is None:
        return False
    return re.search(
        rf"\b{re.escape(subject)}\s*\(", condition
    ) is not None


def _extract_fast_guard_prefix(
    *,
    rule: SpecializationRule,
    fast_regions: Sequence[SourceEffectRegion],
    fast_provider: SourceEffectRegion,
) -> tuple[str, str, tuple[BuiltinCallSourceSlice, ...]]:
    """Prove that source-layout guards form a prefix of the fast action.

    CPython 3.14 embeds exact-C-function guards in the consuming action uop,
    while newer revisions split the same guards into preceding uops and move
    ownership cleanup after a retained action.  The distinction is not a
    semantic calling-convention variant.  It is safe to erase only after the
    SourceEffect order proves that every guard evaluation precedes the first
    non-guard observable action.

    Local scalar/pointer bookkeeping is allowed in the prefix.  State writes,
    unresolved calls, returns, installs, and observable calls that are not
    themselves guard predicates fail closed.
    """

    if not rule.guards:
        raise SourceEffectError(
            "builtin fast action has no source guard prefix"
        )
    part_positions: dict[str, list[int]] = {}
    for index, part in enumerate(rule.parts):
        name = getattr(part, "name", None)
        if name is not None:
            part_positions.setdefault(name, []).append(index)
    action_positions = part_positions.get(rule.fast_action.uop, [])
    if len(action_positions) != 1:
        raise SourceEffectError(
            "builtin fast action is not one macro member"
        )
    action_position = action_positions[0]

    guards_by_uop: dict[str, list[object]] = {}
    for guard in rule.guards:
        guards_by_uop.setdefault(guard.uop, []).append(guard)

    layouts: set[str] = set()
    source_slices: list[BuiltinCallSourceSlice] = []
    for ordinal, (uop, guards) in enumerate(sorted(
        guards_by_uop.items(), key=lambda item: min(
            part_positions.get(item[0], [10**9])
        )
    )):
        positions = part_positions.get(uop, [])
        if len(positions) != 1:
            raise SourceEffectError(
                "builtin guard does not identify one macro member"
            )
        region = _one_region(
            (
                item for item in fast_regions
                if item.region_kind in {"op", "inst"}
                and item.provenance_name == uop
            ),
            "builtin fast guard",
        )
        control_exits = tuple(
            effect for effect in region.effects_of("call")
            if effect.atomic_contract_id == "guard-control-exit"
        )
        if len(control_exits) != len(guards):
            raise SourceEffectError(
                "builtin guard exits do not match extracted guard atoms"
            )
        guard_conditions = tuple(
            str(getattr(guard, "condition")) for guard in guards
        )
        # A provider name can occur again later in the action (for example a
        # stackref borrow used by both the last receiver guard and the native
        # call).  Bind each guard expression to the closest occurrence of
        # each provider around its own EXIT_IF token instead of selecting all
        # equal spellings in the region.
        ordered_exits = tuple(sorted(control_exits, key=lambda item: item.ordinal))
        condition_call_list: list[SourceEffect] = []
        for condition, control_exit in zip(
            guard_conditions, ordered_exits, strict=True
        ):
            candidates = tuple(
                effect
                for effect in region.effects_of("call")
                if _condition_mentions_call(condition, effect.subject)
            )
            by_subject: dict[str, list[SourceEffect]] = {}
            for effect in candidates:
                by_subject.setdefault(effect.subject, []).append(effect)
            condition_call_list.extend(
                min(
                    effects,
                    key=lambda effect: (
                        abs(effect.ordinal - control_exit.ordinal),
                        effect.ordinal,
                    ),
                )
                for effects in by_subject.values()
            )
        condition_calls = tuple(dict.fromkeys(condition_call_list))
        guard_effect_orders = {
            effect.ordinal for effect in (*control_exits, *condition_calls)
        }
        if not guard_effect_orders:
            raise SourceEffectError(
                "builtin guard prefix has no ordered source effects"
            )
        prefix_end = max(guard_effect_orders)
        prefix = tuple(
            effect for effect in region.effects
            if effect.ordinal <= prefix_end
        )
        for effect in prefix:
            is_guard_evaluation = effect.ordinal in guard_effect_orders
            if (
                effect.atomic_contract_observable is True
                and not is_guard_evaluation
            ):
                raise SourceEffectError(
                    "builtin guard prefix has an earlier observable effect"
                )
            # ``field_kind`` also records a runtime field read flowing into a
            # local definition (for example ``meth = method->d_method``).
            # Such a scalar/pointer binding is allowed in the guard prefix;
            # only a write whose lvalue is itself non-local mutates runtime
            # state before the guard has completed.
            if (
                effect.kind == "write"
                and effect.field_kind is not None
                and re.fullmatch(r"[A-Za-z_]\w*", effect.subject) is None
            ):
                raise SourceEffectError(
                    "builtin guard prefix writes runtime state"
                )
            if effect.kind in {"install", "return"}:
                raise SourceEffectError(
                    "builtin guard prefix transfers control or installs state"
                )
            if (
                effect.kind in {"call", "compose"}
                and effect.atomic_contract_id is None
                and not is_guard_evaluation
            ):
                raise SourceEffectError(
                    "builtin guard prefix contains an unresolved call"
                )

        non_guard_observable = tuple(
            effect for effect in region.effects
            if effect.atomic_contract_observable is True
            and effect.ordinal not in guard_effect_orders
        )
        if uop == rule.fast_action.uop:
            layouts.add("inline-action-prefix")
            if (
                region.semantic_hash != fast_provider.semantic_hash
                or not non_guard_observable
                or min(effect.ordinal for effect in non_guard_observable)
                <= prefix_end
            ):
                raise SourceEffectError(
                    "inline builtin guards do not precede the native action"
                )
        else:
            layouts.add("separate-prefix-members")
            if positions[0] >= action_position or non_guard_observable:
                raise SourceEffectError(
                    "split builtin guard is not an effect-free prefix member"
                )
        source_slices.append(_source_slice(
            f"fast-guard-{ordinal}", region
        ))

    layout_kind = (
        next(iter(layouts))
        if len(layouts) == 1
        else "mixed-prefix-members-and-inline-prefix"
    )
    return (
        BUILTIN_CALL_GUARD_EFFECT_PROTOCOL,
        layout_kind,
        tuple(source_slices),
    )


def _local_callee_regions(
    index: SourceEffectIndex,
    region: SourceEffectRegion,
) -> tuple[tuple[SourceEffect, SourceEffectRegion], ...]:
    """Resolve source-local call edges without relying on helper names."""

    resolved = []
    for effect in region.effects_of("call"):
        if (
            effect.semantic_subject != "source-local-call"
            and effect.atomic_contract_id != "generic-call-boundary"
        ):
            continue
        try:
            callee = _region_for_symbol(
                index, effect.subject, "source-local call target"
            )
        except SourceEffectError:
            continue
        resolved.append((effect, callee))
    return tuple(resolved)


def _vectorcall_selector_edges(
    index: SourceEffectIndex,
    region: SourceEffectRegion,
) -> tuple[tuple[SourceEffect, SourceEffectRegion], ...]:
    """Find calls whose callee structurally reads type vectorcall state."""

    return tuple(
        (effect, callee)
        for effect, callee in _local_callee_regions(index, region)
        if any(
            item.kind == "read"
            and item.field_kind == "type-vectorcall-state"
            for item in callee.effects
        )
    )


def _resolve_vectorcall_dispatch_chain(
    index: SourceEffectIndex,
    generic_entry: SourceEffectRegion,
) -> tuple[
    SourceEffectRegion,
    SourceEffectRegion,
    SourceEffect,
    SourceEffectRegion,
]:
    """Find wrapper, dispatcher, and selector by structural call effects.

    CPython 3.14 enters at ``PyObject_Vectorcall`` whereas newer generated
    bytecode may first enter a stack-reference wrapper.  Both routes converge
    on a dispatcher that calls one provider reading ``tp_vectorcall`` state.
    Searching for that effect shape avoids a version/helper-name branch.
    """

    queue: list[tuple[tuple[SourceEffectRegion, ...], SourceEffectRegion]] = [
        ((generic_entry,), generic_entry)
    ]
    visited: set[tuple[str, str]] = set()
    candidates = []
    while queue:
        path, region = queue.pop(0)
        key = (region.provenance_name, region.semantic_hash)
        if key in visited:
            continue
        visited.add(key)
        selector_edges = _vectorcall_selector_edges(index, region)
        if selector_edges:
            if len(selector_edges) != 1:
                raise SourceEffectError(
                    "vectorcall dispatcher has an ambiguous selector"
                )
            selector_call, selector = selector_edges[0]
            wrapper = path[-2] if len(path) > 1 else region
            candidates.append((
                tuple(item.semantic_hash for item in path),
                wrapper,
                region,
                selector_call,
                selector,
            ))
            continue
        if len(path) >= 4:
            continue
        for _effect, callee in _local_callee_regions(index, region):
            queue.append(((*path, callee), callee))

    grouped: dict[
        tuple[str, str, str],
        tuple[SourceEffectRegion, SourceEffectRegion, SourceEffect,
              SourceEffectRegion],
    ] = {}
    for _path_hashes, wrapper, dispatcher, selector_call, selector in candidates:
        grouped.setdefault(
            (
                wrapper.semantic_hash,
                dispatcher.semantic_hash,
                selector.semantic_hash,
            ),
            (wrapper, dispatcher, selector_call, selector),
        )
    if len(grouped) != 1:
        raise SourceEffectError(
            "generic CALL does not select one structural vectorcall route"
        )
    return next(iter(grouped.values()))


def _source_slice(role: str, region: SourceEffectRegion) -> BuiltinCallSourceSlice:
    return BuiltinCallSourceSlice(
        role=role,
        symbol=region.provenance_name,
        source_file=region.span.source_file,
        start_line=region.span.start_line,
        end_line=region.span.end_line,
        source_sha256=region.source_hash,
        semantic_sha256=region.semantic_hash,
    )


def _observable_precondition(
    *,
    semantic_kind: str,
    normalized_condition: str,
    source_expression: str,
    source_roles: tuple[str, ...],
    source_slices: tuple[BuiltinCallSourceSlice, ...],
) -> BuiltinCallObservablePrecondition:
    semantic_payload = {
        "semantic-kind": semantic_kind,
        "condition": normalized_condition,
        "source-roles": source_roles,
    }
    semantic_sha256 = _digest(semantic_payload)
    slices_by_role = {item.role: item for item in source_slices}
    if any(role not in slices_by_role for role in source_roles):
        raise SourceEffectError(
            "observable precondition has an unbound source role"
        )
    binding_payload = {
        "semantic-sha256": semantic_sha256,
        "source-expression": source_expression,
        "source-slices": tuple(
            asdict(slices_by_role[role]) for role in source_roles
        ),
    }
    return BuiltinCallObservablePrecondition(
        semantic_kind=semantic_kind,
        normalized_condition=normalized_condition,
        source_expression=source_expression,
        source_roles=source_roles,
        semantic_sha256=semantic_sha256,
        binding_sha256=_digest(binding_payload),
    )


def _native_result_coherence_expression(
    region: SourceEffectRegion,
) -> str:
    candidates = []
    for effect in region.effects_of("call"):
        if effect.atomic_contract_id != "assertion" or len(effect.arguments) != 1:
            continue
        expression = effect.arguments[0]
        compact = _compact(expression)
        if (
            "^" in compact
            and compact.count("!=NULL") == 2
            and "Err_Occurred" in compact
        ):
            candidates.append(expression)
    if len(candidates) != 1:
        raise SourceEffectError(
            "builtin fast provider does not expose one result/error "
            "coherence assertion"
        )
    return candidates[0]


def _recursion_success_expression(region: SourceEffectRegion) -> str:
    calls = tuple(
        effect
        for effect in region.effects_of("call")
        if effect.atomic_contract_id == "recursion-check"
    )
    returns = tuple(region.effects_of("return"))
    if (
        len(calls) != 2
        or len(returns) != 1
        or "&&" not in _compact(returns[0].subject)
    ):
        raise SourceEffectError(
            "generic recursion provider is not a two-stage short-circuit "
            "check"
        )
    return returns[0].subject


def _validate_result_validation_region(region: SourceEffectRegion) -> None:
    branches = tuple(
        _compact(effect.value or effect.subject)
        for effect in region.effects_of("branch")
    )
    returns = tuple(_compact(effect.subject) for effect in region.effects_of("return"))
    error_reads = tuple(
        effect
        for effect in region.effects_of("call")
        if effect.atomic_contract_id == "exception-boundary"
        and "Err_Occurred" in effect.subject
    )
    if (
        not any("result==NULL" in condition for condition in branches)
        or len(error_reads) != 2
        or returns.count("NULL") != 2
        or "result" not in returns
    ):
        raise SourceEffectError(
            "generic function-result validator shape changed"
        )


def _macro_exact_type_symbol(root: Path, predicate: str) -> str:
    pattern = re.compile(
        rf"^\s*#\s*define\s+{re.escape(predicate)}\s*\([^\n]*\)"
        rf"[^\n]*&\s*([A-Za-z_][A-Za-z0-9_]*)",
        re.MULTILINE,
    )
    matches = []
    for source in sorted((root / "Include").rglob("*.h")):
        text = source.read_text(errors="surrogateescape")
        matches.extend(match.group(1) for match in pattern.finditer(text))
    unique = tuple(dict.fromkeys(matches))
    if len(unique) != 1:
        raise SourceEffectError(
            f"exact-type predicate {predicate} does not select one type symbol"
        )
    return unique[0]


def _opcode_value(root: Path, symbol: str) -> int:
    header = root / "Include" / "opcode_ids.h"
    if not header.is_file():
        raise SourceEffectError("missing generated opcode identifier header")
    pattern = re.compile(
        rf"^\s*#\s*define\s+{re.escape(symbol)}\s+([0-9]+)\s*$",
        re.MULTILINE,
    )
    matches = pattern.findall(header.read_text(errors="surrogateescape"))
    if len(matches) != 1:
        raise SourceEffectError(
            f"opcode symbol {symbol} does not have one numeric definition"
        )
    return int(matches[0])


def _selected_constructor_provider(
    index: SourceEffectIndex, flags_expression: str
) -> tuple[SourceEffectRegion, str]:
    candidates = []
    wanted = _compact(flags_expression)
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
            provider = selected[0].value.lstrip("= ").strip()
            if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", provider):
                provider_classes = _semantic_classes(
                    item
                    for item in index.regions
                    if item.region_kind == "function"
                    and item.provenance_name == provider
                )
                if len(provider_classes) != 1:
                    continue
                provider_region = provider_classes[0][0]
                contracts = {
                    effect.atomic_contract_id
                    for effect in provider_region.effects
                    if effect.atomic_contract_id is not None
                }
                if (
                    "recursion-state-restore" in contracts
                    and any(
                        effect.kind == "call"
                        and effect.subject == "PyCFunction_GET_SELF"
                        for effect in provider_region.effects
                    )
                ):
                    candidates.append((region, provider))
    grouped: dict[tuple[str, str], tuple[SourceEffectRegion, str]] = {}
    for region, provider in candidates:
        grouped.setdefault((region.semantic_hash, provider), (region, provider))
    if len(grouped) != 1:
        raise SourceEffectError(
            "builtin flags do not select one vectorcall constructor route"
        )
    return next(iter(grouped.values()))


def _flags_expression(rule: SpecializationRule) -> str:
    candidates = []
    for guard in rule.guards:
        match = re.search(
            r"PyCFunction_GET_FLAGS\s*\([^)]*\)\s*!=\s*(.*)$",
            guard.condition,
        )
        if match is not None:
            candidates.append(match.group(1).strip())
    if len(candidates) != 1:
        raise SourceEffectError(
            "builtin specialization does not expose one flags selector"
        )
    return candidates[0]


def _predicate_symbol(rule: SpecializationRule) -> str:
    candidates = []
    for guard in rule.guards:
        match = re.search(r"!?\s*([A-Za-z_]\w*)\s*\(", guard.condition)
        if match is not None and "CheckExact" in match.group(1):
            candidates.append(match.group(1))
    if len(candidates) != 1:
        raise SourceEffectError(
            "builtin specialization does not expose one exact-type predicate"
        )
    return candidates[0]


def extract_builtin_call_observable_ir(
    *,
    index: SourceEffectIndex,
    rule: SpecializationRule,
    variant_id: str,
    fast_regions: Sequence[SourceEffectRegion],
    generic_regions: Sequence[SourceEffectRegion],
    generic_selected: Sequence[tuple[SourceEffectRegion, SourceEffect]],
    generic_binding: SourceEvidenceBinding,
) -> BuiltinCallObservableIR:
    """Extract only the generic C path reachable under the builtin guard."""

    if rule.family != "CALL" or rule.deopt.target != "CALL":
        raise SourceEffectError("builtin observable path is not a CALL route")

    provider_calls = tuple(
        effect
        for region in fast_regions
        for effect in region.effects_of("call")
        if effect.atomic_contract_id
        in {
            "builtin-fast-call-boundary",
            "builtin-fast-keywords-call-boundary",
        }
    )
    if len(provider_calls) == 1:
        fast_provider = _region_for_symbol(
            index, provider_calls[0].subject, "builtin fast provider"
        )
    elif not provider_calls:
        # Older generated uops inline the PyObject-array conversion and native
        # call.  In that representation the selected DSL region itself is the
        # fast provider; no C helper boundary exists to follow.
        fast_provider = _one_region(
            (
                region
                for region in fast_regions
                if any(
                    effect.kind == "call"
                    and effect.atomic_contract_id
                    in {
                        "native-fast-call-boundary",
                        "builtin-indirect-call-boundary",
                        "native-trampoline-call-boundary",
                    }
                    for effect in region.effects
                )
            ),
            "inline builtin fast provider",
        )
    else:
        raise SourceEffectError("builtin fast provider boundary is ambiguous")
    fast_function_projection = _one_effect(
        (
            effect
            for effect in fast_provider.effects_of("call")
            if effect.subject == "PyCFunction_GET_FUNCTION"
        ),
        "fast native-entry projection",
    )
    fast_self_projection = _one_effect(
        (
            effect
            for effect in fast_provider.effects_of("call")
            if effect.subject == "PyCFunction_GET_SELF"
        ),
        "fast self projection",
    )
    fast_native_call = _one_effect(
        (
            effect
            for effect in fast_provider.effects_of("call")
            if effect.atomic_contract_id
            in {
                "native-fast-call-boundary",
                "builtin-indirect-call-boundary",
                "native-trampoline-call-boundary",
            }
        ),
        "fast native call",
    )
    (
        fast_guard_effect_protocol,
        fast_guard_layout_kind,
        fast_guard_source_bindings,
    ) = _extract_fast_guard_prefix(
        rule=rule,
        fast_regions=fast_regions,
        fast_provider=fast_provider,
    )

    generic_entry_call = _one_effect(
        (
            effect
            for _region, effect in generic_selected
            if effect.kind == "call"
            and effect.atomic_contract_id == "generic-call-boundary"
        ),
        "guard-selected generic entry",
    )
    generic_entry = _region_for_symbol(
        index, generic_entry_call.subject, "generic entry provider"
    )
    (
        vectorcall,
        vectorcall_tstate,
        selector_call,
        selector,
    ) = _resolve_vectorcall_dispatch_chain(index, generic_entry)

    constructor, selected_provider_name = _selected_constructor_provider(
        index, _flags_expression(rule)
    )
    selected_provider = _region_for_symbol(
        index, selected_provider_name, "selected C-function vectorcall provider"
    )
    enter_candidates = []
    for effect in selected_provider.effects_of("call"):
        if effect.semantic_subject != "source-local-call":
            continue
        try:
            candidate = _region_for_symbol(
                index, effect.subject, "generic native-entry candidate"
            )
        except SourceEffectError:
            continue
        if any(
            item.atomic_contract_id == "recursion-check"
            for item in candidate.effects
        ):
            enter_candidates.append((effect, candidate))
    if len(enter_candidates) != 1:
        raise SourceEffectError(
            "generic native-entry recursion provider is ambiguous"
        )
    enter_call, enter_provider = enter_candidates[0]
    generic_function_projection = _one_effect(
        (
            effect
            for effect in enter_provider.effects_of("call")
            if effect.subject == fast_function_projection.subject
        ),
        "generic native-entry projection",
    )
    generic_self_projection = _one_effect(
        (
            effect
            for effect in selected_provider.effects_of("call")
            if effect.subject == fast_self_projection.subject
        ),
        "generic self projection",
    )
    nargs_projection = _one_effect(
        (
            effect
            for effect in selected_provider.effects_of("call")
            if "NARGS" in effect.subject
        ),
        "generic arity projection",
    )
    generic_native_call = _one_effect(
        (
            effect
            for effect in selected_provider.effects_of("call")
            if effect.semantic_subject.startswith("indirect-call:")
            or effect.atomic_contract_id == "native-trampoline-call-boundary"
        ),
        "generic native call",
    )
    recursion_entry_call = _one_effect(
        (
            effect
            for effect in enter_provider.effects_of("call")
            if effect.atomic_contract_id == "recursion-check"
        ),
        "generic recursion entry",
    )
    recursion_entry_provider = _region_for_symbol(
        index,
        recursion_entry_call.subject,
        "generic recursion-entry provider",
    )
    recursion_success_expression = _recursion_success_expression(
        recursion_entry_provider
    )
    recursion_restore_call = _one_effect(
        (
            effect
            for effect in selected_provider.effects_of("call")
            if effect.atomic_contract_id == "recursion-state-restore"
        ),
        "generic recursion restore",
    )
    recursion_restore_provider = _region_for_symbol(
        index,
        recursion_restore_call.subject,
        "generic recursion-restore provider",
    )
    if any(
        effect.atomic_contract_observable
        for effect in recursion_restore_provider.effects
        if effect.ordinal >= 0
    ):
        raise SourceEffectError(
            "generic recursion restore has an observable source effect"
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
        "generic result validation",
    )
    result_validation_provider = _region_for_symbol(
        index,
        result_check.subject,
        "generic function-result validator",
    )
    _validate_result_validation_region(result_validation_provider)
    native_result_coherence_expression = (
        _native_result_coherence_expression(fast_provider)
    )
    payload_dataflow_kind = (
        _validate_meth_o_payload_dataflow(
            rule=rule,
            fast_provider=fast_provider,
            selected_provider=selected_provider,
            enter_provider=enter_provider,
            fast_function_projection=fast_function_projection,
            fast_self_projection=fast_self_projection,
            generic_function_projection=generic_function_projection,
            generic_self_projection=generic_self_projection,
            nargs_projection=nargs_projection,
            enter_call=enter_call,
            fast_native_call=fast_native_call,
            generic_native_call=generic_native_call,
        )
        if variant_id in {"builtin-o", "fixed-builtin-o"}
        else (
            "fastcall-keywords-same-callable+argument-vector"
            if "keywords" in variant_id
            else "fastcall-same-callable+argument-vector"
        )
    )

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
            "builtin generic path does not retain frame/monitoring exclusions"
        )
    frame_types = re.findall(
        r"Py_TYPE\s*\([^)]*\)\s*==\s*&\s*([A-Za-z_]\w*)",
        frame_predicates[0],
    )
    monitored_symbols = re.findall(
        r"\b(INSTRUMENTED_CALL(?:_[A-Z_]+)?)\b",
        monitoring_predicates[0],
    )
    if len(frame_types) != 1 or len(set(monitored_symbols)) != 1:
        raise SourceEffectError("generic selector symbols are ambiguous")

    guard_type = _macro_exact_type_symbol(
        Path(index.cpython_root), _predicate_symbol(rule)
    )
    generic_opcode = rule.deopt.target
    instrumented_opcode = monitored_symbols[0]
    generic_opcode_value = _opcode_value(Path(index.cpython_root), generic_opcode)
    instrumented_opcode_value = _opcode_value(
        Path(index.cpython_root), instrumented_opcode
    )
    if generic_opcode_value == instrumented_opcode_value:
        raise SourceEffectError("generic and instrumented CALL identifiers alias")

    role_regions = (
        ("fast-provider", fast_provider),
        ("generic-entry", generic_entry),
        ("vectorcall-provider", vectorcall),
        ("vectorcall-tstate", vectorcall_tstate),
        ("vectorcall-selector", selector),
        ("vectorcall-constructor", constructor),
        ("selected-vectorcall", selected_provider),
        ("native-entry-projection", enter_provider),
        ("recursion-entry", recursion_entry_provider),
        ("recursion-restore", recursion_restore_provider),
        ("result-validation", result_validation_provider),
    )
    slices = tuple(_source_slice(role, region) for role, region in role_regions)
    payload_components = (
        "native-entrypoint",
        "self",
        "argument-vector",
        "positional-arity",
        "keyword-names",
    )
    residuals = (
        "generic-recursion-entry-and-restore-observation",
        "generic-function-result-validation-observation",
    )
    observable_preconditions = (
        _observable_precondition(
            semantic_kind="recursion-entry-success",
            normalized_condition=(
                "recursion-entry-expression-evaluates-zero-and-"
                "restore-has-no-observable-effect"
            ),
            source_expression=recursion_success_expression,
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
            source_expression=native_result_coherence_expression,
            source_roles=(
                "fast-provider",
                "vectorcall-tstate",
                "result-validation",
            ),
            source_slices=slices,
        ),
    )
    result = BuiltinCallObservableIR(
        schema_version=BUILTIN_CALL_OBSERVABLE_IR_SCHEMA_VERSION,
        grammar_id=BUILTIN_CALL_OBSERVABLE_IR_GRAMMAR_ID,
        variant_id=variant_id,
        guard_type_symbol=guard_type,
        generic_frame_type_symbol=frame_types[0],
        generic_opcode_symbol=generic_opcode,
        generic_opcode_value=generic_opcode_value,
        instrumented_opcode_symbol=instrumented_opcode,
        instrumented_opcode_value=instrumented_opcode_value,
        fast_provider=fast_provider.provenance_name,
        generic_entry_provider=generic_entry.provenance_name,
        vectorcall_provider=vectorcall.provenance_name,
        vectorcall_tstate_provider=vectorcall_tstate.provenance_name,
        vectorcall_selector_provider=selector.provenance_name,
        vectorcall_constructor_provider=constructor.provenance_name,
        selected_vectorcall_provider=selected_provider.provenance_name,
        native_entry_projection_provider=enter_provider.provenance_name,
        self_projection_provider=generic_self_projection.subject,
        nargs_projection_provider=nargs_projection.subject,
        payload_components=payload_components,
        payload_dataflow_kind=payload_dataflow_kind,
        fast_guard_effect_protocol=fast_guard_effect_protocol,
        fast_guard_layout_kind=fast_guard_layout_kind,
        fast_guard_source_bindings=fast_guard_source_bindings,
        generic_only_observable_effects=residuals,
        observable_preconditions=observable_preconditions,
        generic_path_predicates=generic_binding.path_predicates,
        source_slices=slices,
        semantic_sha256="",
        binding_sha256="",
    ).with_identity()
    validate_builtin_call_observable_ir(result)
    return result


def validate_builtin_call_observable_ir(ir: BuiltinCallObservableIR) -> None:
    sha_pattern = re.compile(r"[0-9a-f]{64}")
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
    source_roles = {item.role for item in ir.source_slices}
    guard_source_roles = {
        item.role for item in ir.fast_guard_source_bindings
    }
    preconditions = {
        item.semantic_kind: item for item in ir.observable_preconditions
    }
    expected_preconditions = {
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
                "fast-provider",
                "vectorcall-tstate",
                "result-validation",
            ),
        ),
    }
    expected_dataflow = (
        "meth-o-same-callable+single-positional-argument"
        if ir.variant_id in {"builtin-o", "fixed-builtin-o"}
        else (
            "fastcall-keywords-same-callable+argument-vector"
            if "keywords" in ir.variant_id
            else "fastcall-same-callable+argument-vector"
        )
    )
    if (
        ir.schema_version != BUILTIN_CALL_OBSERVABLE_IR_SCHEMA_VERSION
        or ir.grammar_id != BUILTIN_CALL_OBSERVABLE_IR_GRAMMAR_ID
        or ir.variant_id
        not in {
            "builtin-fastcall",
            "builtin-fastcall-keywords",
            "builtin-fastcall-consuming",
            "builtin-fastcall-keywords-consuming",
            "builtin-o",
            "fixed-builtin-o",
        }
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
        != BUILTIN_CALL_GUARD_EFFECT_PROTOCOL
        or ir.fast_guard_layout_kind
        not in {
            "inline-action-prefix",
            "separate-prefix-members",
            "mixed-prefix-members-and-inline-prefix",
        }
        or not ir.fast_guard_source_bindings
        or len(guard_source_roles) != len(ir.fast_guard_source_bindings)
        or any(
            not item.role.startswith("fast-guard-")
            or not item.source_file
            or not (1 <= item.start_line <= item.end_line)
            or sha_pattern.fullmatch(item.source_sha256) is None
            or sha_pattern.fullmatch(item.semantic_sha256) is None
            for item in ir.fast_guard_source_bindings
        )
        or ir.generic_only_observable_effects
        != (
            "generic-recursion-entry-and-restore-observation",
            "generic-function-result-validation-observation",
        )
        or set(preconditions) != set(expected_preconditions)
        or any(
            item.normalized_condition != expected_preconditions[kind][0]
            or item.source_roles != expected_preconditions[kind][1]
            or not item.source_expression
            or sha_pattern.fullmatch(item.semantic_sha256) is None
            or sha_pattern.fullmatch(item.binding_sha256) is None
            or not set(item.source_roles) <= source_roles
            for kind, item in preconditions.items()
        )
        or len(ir.generic_path_predicates) != 2
        or any(direction != "false" for _, direction in ir.generic_path_predicates)
        or len(ir.source_slices) != 11
        or len(source_roles) != 11
        or not {
            "recursion-entry",
            "recursion-restore",
            "result-validation",
        } <= source_roles
        or any(
            not item.source_file
            or not (1 <= item.start_line <= item.end_line)
            or sha_pattern.fullmatch(item.source_sha256) is None
            or sha_pattern.fullmatch(item.semantic_sha256) is None
            for item in ir.source_slices
        )
        or sha_pattern.fullmatch(ir.semantic_sha256) is None
        or sha_pattern.fullmatch(ir.binding_sha256) is None
        or ir.semantic_sha256 != ir.with_identity().semantic_sha256
        or ir.binding_sha256 != ir.with_identity().binding_sha256
    ):
        raise SourceEffectError("invalid builtin CALL observable IR")
