from __future__ import annotations

"""Guard-selected observable paths for exact builtin one-argument calls.

The three supported source shapes are deliberately structural:

* an exact object projection returned through two ownership wrappers,
* a direct opaque unary provider used by both routes, and
* an exact-type constructor branch that reaches the same opaque unary
  provider.

No provider spelling is assigned a Python denotation.  The installer and
runtime guards select one immutable builtin type, its source initializer
selects one ``tp_vectorcall`` provider, and local def-use proves that the fast
and selected generic paths feed that provider/projection the same object.
Only the generic result validator and, for the projection variant, the
generic-only periodic suffix remain as explicit observable conditions.
"""

from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
from pathlib import Path
import re
from typing import Iterable, Sequence

from .call_builtin_observable_ir import (
    BuiltinCallObservablePrecondition,
    BuiltinCallSourceSlice,
    _native_result_coherence_expression,
    _observable_precondition,
    _region_for_symbol,
    _resolve_vectorcall_dispatch_chain,
    _source_slice,
    _validate_result_validation_region,
)
from .installations import BranchFact
from .ir import SpecializationRule
from .source_effect_ir import (
    SourceEffect,
    SourceEffectError,
    SourceEffectIndex,
    SourceEffectRegion,
    SourceEvidenceBinding,
)


ONE_ARG_BUILTIN_OBSERVABLE_IR_SCHEMA_VERSION = 1
ONE_ARG_BUILTIN_OBSERVABLE_IR_GRAMMAR_ID = (
    "cpython.call.exact-builtin-one-arg.guard-selected-observation.v1"
)

_VARIANT_SHAPES = {
    "builtin-class-type-one": (
        "exact-type-projection", "direct-projection", "generic-only"
    ),
    "builtin-class-str-one": (
        "string-conversion-boundary", "direct-unary-provider", "shared-suffix"
    ),
    "builtin-class-tuple-one": (
        "tuple-conversion-boundary",
        "constructor-mediated-unary-provider",
        "shared-suffix",
    ),
}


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


def _call_key(effect: SourceEffect) -> str:
    return _compact(f"{effect.subject}({','.join(effect.arguments)})")


def _one_effect(effects: Iterable[SourceEffect], label: str) -> SourceEffect:
    items = tuple(effects)
    if len(items) != 1:
        raise SourceEffectError(f"expected one {label}, got {len(items)}")
    return items[0]


def _one_region(
    regions: Iterable[SourceEffectRegion], label: str
) -> SourceEffectRegion:
    grouped: dict[str, list[SourceEffectRegion]] = {}
    for region in regions:
        grouped.setdefault(region.semantic_hash, []).append(region)
    if len(grouped) != 1:
        raise SourceEffectError(
            f"expected one semantic {label} region, got {len(grouped)}"
        )
    return sorted(
        next(iter(grouped.values())),
        key=lambda item: (
            item.span.source_file,
            item.span.start_line,
            item.source_hash,
        ),
    )[0]


def _write_for_call(
    region: SourceEffectRegion,
    call: SourceEffect,
    *,
    before: int | None = None,
    label: str,
) -> SourceEffect:
    key = _call_key(call)
    return _one_effect(
        (
            effect
            for effect in region.effects_of("write")
            if (before is None or effect.ordinal < before)
            and key in _compact(effect.value)
        ),
        label,
    )


def _branch_mentions(
    region: SourceEffectRegion,
    expression: str,
    *,
    direction: str | None = None,
) -> bool:
    wanted = _compact(expression)
    return any(
        wanted in _compact(effect.value or effect.subject)
        and (direction is None or direction in effect.branch_directions)
        for effect in region.effects_of("branch")
    )


@dataclass(frozen=True)
class OneArgBuiltinObservableIR:
    schema_version: int
    grammar_id: str
    variant_id: str
    route_kind: str
    installed_type_symbol: str
    fast_provider: str
    generic_entry_provider: str
    vectorcall_provider: str
    vectorcall_tstate_provider: str
    vectorcall_selector_provider: str
    selected_vectorcall_provider: str
    selected_constructor_provider: str | None
    common_action_provider: str
    result_validation_provider: str
    fast_stackref_provider: str
    generic_stackref_provider: str
    periodic_provider: str
    periodic_alignment_kind: str
    dataflow_kind: str
    observation_components: tuple[str, ...]
    ownership_observation_kind: str
    generic_only_observable_effects: tuple[str, ...]
    observable_preconditions: tuple[BuiltinCallObservablePrecondition, ...]
    context_frontiers: tuple[str, ...]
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
            "route": self.route_kind,
            "periodic-alignment": self.periodic_alignment_kind,
            "dataflow": self.dataflow_kind,
            "observation": self.observation_components,
            "ownership-observation": self.ownership_observation_kind,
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
            "context-frontiers": self.context_frontiers,
            "path-directions": tuple(
                direction for _, direction in self.generic_path_predicates
            ),
        }

    def binding_payload(self) -> dict[str, object]:
        return {
            "semantic": self.semantic_payload(),
            "symbols": {
                "installed-type": self.installed_type_symbol,
                "fast": self.fast_provider,
                "generic-entry": self.generic_entry_provider,
                "vectorcall": self.vectorcall_provider,
                "vectorcall-tstate": self.vectorcall_tstate_provider,
                "selector": self.vectorcall_selector_provider,
                "selected-vectorcall": self.selected_vectorcall_provider,
                "selected-constructor": self.selected_constructor_provider,
                "common-action": self.common_action_provider,
                "result-validation": self.result_validation_provider,
                "fast-stackref": self.fast_stackref_provider,
                "generic-stackref": self.generic_stackref_provider,
                "periodic": self.periodic_provider,
            },
            "precondition-source-expressions": tuple(
                item.source_expression for item in self.observable_preconditions
            ),
            "path-predicates": self.generic_path_predicates,
            "source": tuple(asdict(item) for item in self.source_slices),
        }

    def with_identity(self) -> "OneArgBuiltinObservableIR":
        semantic_sha256 = _digest(self.semantic_payload())
        identified = replace(self, semantic_sha256=semantic_sha256)
        return replace(
            identified,
            binding_sha256=_digest(identified.binding_payload()),
        )


def _selected_type_symbol(
    branch_facts: Sequence[BranchFact],
) -> str:
    matches = []
    for fact in branch_facts:
        if not fact.branch_taken:
            continue
        match = re.fullmatch(
            r"\s*[A-Za-z_]\w*\s*==\s*&\s*([A-Za-z_]\w*)\s*",
            fact.condition,
        )
        if match is not None:
            matches.append(match.group(1))
    if len(matches) != 1:
        raise SourceEffectError(
            "one-argument installer does not select one exact builtin type"
        )
    return matches[0]


def _line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _type_vectorcall_initializer(
    root: Path, type_symbol: str
) -> tuple[str, BuiltinCallSourceSlice]:
    pattern = re.compile(
        r"(?:^|\n)\s*(?:PyAPI_DATA\([^\n]+\)\s*)?PyTypeObject\s+"
        + re.escape(type_symbol)
        + r"\s*=\s*\{(?P<body>.*?)^\s*\};",
        re.MULTILINE | re.DOTALL,
    )
    matches: list[tuple[Path, str, re.Match[str]]] = []
    for source in sorted((root / "Objects").rglob("*.c")):
        text = source.read_text(errors="surrogateescape")
        matches.extend((source, text, match) for match in pattern.finditer(text))
    if len(matches) != 1:
        raise SourceEffectError(
            f"exact builtin type {type_symbol} has {len(matches)} initializers"
        )
    source, text, match = matches[0]
    providers = re.findall(
        r"\.tp_vectorcall\s*=\s*([A-Za-z_]\w*)\s*,",
        match.group("body"),
    )
    if len(providers) != 1:
        raise SourceEffectError(
            "exact builtin type does not select one tp_vectorcall provider"
        )
    snippet = match.group(0)
    normalized = re.sub(r"\s+", " ", snippet).strip()
    relative = source.relative_to(root).as_posix()
    role = "type-vectorcall-initializer"
    return providers[0], BuiltinCallSourceSlice(
        role=role,
        symbol=type_symbol,
        source_file=relative,
        start_line=_line_number(text, match.start()),
        end_line=_line_number(text, match.end()),
        source_sha256=sha256(
            snippet.encode(errors="surrogateescape")
        ).hexdigest(),
        semantic_sha256=_digest(
            {"role": role, "source": normalized}
        ),
    )


def _fast_action_shape(
    *,
    rule: SpecializationRule,
    operation_contract: str,
    regions: Sequence[SourceEffectRegion],
) -> tuple[SourceEffectRegion, SourceEffect, str]:
    provider = _one_region(
        (
            region
            for region in regions
            if region.span.source_file == rule.source.file
            and region.span.start_line
            <= rule.fast_action.source_line
            <= region.span.end_line
            and any(
                effect.atomic_contract_id == operation_contract
                for effect in region.effects
            )
        ),
        "one-argument fast action",
    )
    argument_borrow = _one_effect(
        (
            effect
            for effect in provider.effects_of("call")
            if effect.atomic_contract_id == "stackref-borrow-projection"
            and effect.arguments == (rule.fast_action.inputs[-1],)
        ),
        "one-argument fast argument borrow",
    )
    argument_write = _write_for_call(
        provider, argument_borrow, label="one-argument borrowed object"
    )
    action = _one_effect(
        (
            effect
            for effect in provider.effects_of("call")
            if effect.atomic_contract_id == operation_contract
        ),
        "one-argument fast semantic action",
    )
    if (
        len(action.arguments) != 1
        or _compact(action.arguments[0]) != _compact(argument_write.subject)
    ):
        raise SourceEffectError(
            "one-argument fast action does not consume the borrowed argument"
        )
    wrappers = tuple(
        effect
        for effect in provider.effects_of("call")
        if effect.atomic_contract_id == "stackref-ownership"
        and "FromPyObject" in effect.subject
    )
    if len(wrappers) != 1:
        raise SourceEffectError(
            "one-argument fast result has an ambiguous stackref wrapper"
        )
    wrapper = wrappers[0]
    if operation_contract == "exact-type-projection":
        if _call_key(action) not in _compact(",".join(wrapper.arguments)):
            raise SourceEffectError(
                "type projection is not the wrapped fast result"
            )
    else:
        result_write = _write_for_call(
            provider, action, before=wrapper.ordinal,
            label="one-argument fast action result",
        )
        exception_boundaries = tuple(
            effect
            for effect in provider.effects_of("call")
            if effect.atomic_contract_id == "exception-boundary"
        )
        null_condition = _compact(f"{result_write.subject} == NULL")
        explicit_null_exit = _branch_mentions(
            provider, f"{result_write.subject} == NULL"
        ) or any(
            null_condition in _compact(
                " ".join((*effect.arguments, effect.value, effect.subject))
            )
            for effect in exception_boundaries
        )
        if (
            wrapper.arguments != (result_write.subject,)
            or not explicit_null_exit
            or len(exception_boundaries) != 1
        ):
            raise SourceEffectError(
                "one-argument fast failure/result protocol changed"
            )
    return provider, action, wrapper.subject


def _generic_entry_shape(
    *,
    index: SourceEffectIndex,
    generic_selected: Sequence[tuple[SourceEffectRegion, SourceEffect]],
) -> tuple[
    SourceEffectRegion,
    SourceEffectRegion,
    SourceEffectRegion,
    SourceEffectRegion,
    SourceEffectRegion,
    str,
    str,
]:
    entry_call = _one_effect(
        (
            effect
            for _region, effect in generic_selected
            if effect.kind == "call"
            and effect.atomic_contract_id == "generic-call-boundary"
        ),
        "one-argument guard-selected generic entry",
    )
    if (
        not any(
            _compact(argument) in {"NULL", "PyStackRef_NULL"}
            for argument in entry_call.arguments
        )
        or not any("total_args" in argument for argument in entry_call.arguments)
    ):
        raise SourceEffectError(
            "generic one-argument entry lost positional/no-keyword dataflow"
        )
    entry_owner = _one_region(
        (
            region
            for region, effect in generic_selected
            if effect is entry_call
        ),
        "generic CALL owner",
    )
    total_args_writes = tuple(
        effect for effect in entry_owner.effects_of("write")
        if _compact(effect.subject) == "total_args"
        and _compact(effect.value).lstrip("=") == "oparg"
    )
    argument_writes = tuple(
        effect for effect in entry_owner.effects_of("write")
        if _compact(effect.subject) == "arguments"
        and _compact(effect.value).lstrip("=") == "args"
    )
    null_self_branches = tuple(
        effect for effect in entry_owner.effects_of("branch")
        if "PyStackRef_IsNull" in effect.value
        and "self_or_null" in effect.value
    )
    if not (
        len(total_args_writes) == len(argument_writes)
        == len(null_self_branches) == 1
    ):
        raise SourceEffectError(
            "generic CALL one-argument vector construction changed"
        )
    generic_stackref = _one_effect(
        (
            effect
            for region, effect in generic_selected
            if region.semantic_hash == entry_owner.semantic_hash
            and effect.kind == "call"
            and effect.atomic_contract_id == "stackref-ownership"
            and "FromPyObject" in effect.subject
        ),
        "generic CALL result stackref wrapper",
    )
    entry = _region_for_symbol(
        index, entry_call.subject, "one-argument generic entry provider"
    )
    vectorcall, vectorcall_tstate, _selector_call, selector = (
        _resolve_vectorcall_dispatch_chain(index, entry)
    )
    indirect = tuple(
        effect for effect in vectorcall_tstate.effects_of("call")
        if effect.semantic_subject.startswith("indirect-call:")
    )
    if len(indirect) != 1:
        raise SourceEffectError(
            "one-argument vectorcall dispatch is not a single indirect call"
        )
    result_check = _one_effect(
        (
            effect
            for effect in vectorcall_tstate.effects_of("call")
            if effect.semantic_subject == "source-local-call"
            and effect.ordinal > indirect[0].ordinal
        ),
        "one-argument generic result validation",
    )
    result_validation = _region_for_symbol(
        index, result_check.subject,
        "one-argument generic result validator",
    )
    _validate_result_validation_region(result_validation)
    try:
        coherence_expression = _native_result_coherence_expression(entry)
    except SourceEffectError:
        # CPython 3.14 performs the coherence assertion in [_DO_CALL]
        # itself; newer revisions put it in the stackref/vectorcall wrapper.
        coherence_expression = _native_result_coherence_expression(entry_owner)
    return (
        entry_owner,
        entry,
        vectorcall,
        vectorcall_tstate,
        selector,
        generic_stackref.subject,
        coherence_expression,
    )


def _return_mentions(region: SourceEffectRegion, call: SourceEffect) -> bool:
    key = _call_key(call)
    return any(
        key in _compact(effect.subject)
        for effect in region.effects_of("return")
    )


def _selected_provider_shape(
    *,
    index: SourceEffectIndex,
    provider: SourceEffectRegion,
    route_kind: str,
    operation_contract: str,
    installed_type_symbol: str,
    fast_action: SourceEffect,
) -> tuple[
    SourceEffect,
    SourceEffectRegion | None,
    str,
    tuple[tuple[str, str], ...],
]:
    nargs_calls = tuple(
        effect for effect in provider.effects_of("call")
        if "NARGS" in effect.subject and len(effect.arguments) == 1
    )
    if len(nargs_calls) != 1:
        raise SourceEffectError(
            "selected one-argument vectorcall provider lost its arity projection"
        )
    nargs_write = _write_for_call(
        provider, nargs_calls[0], label="selected vectorcall arity"
    )
    nargs_name = _compact(nargs_write.subject)
    if not any(
        nargs_name in _compact(effect.value or effect.subject)
        and ("1" in _compact(effect.value or effect.subject)
             or _compact(effect.value or effect.subject) == nargs_name)
        for effect in provider.effects_of("branch")
    ):
        raise SourceEffectError(
            "selected vectorcall provider has no one-argument branch"
        )

    if route_kind == "direct-projection":
        action = _one_effect(
            (
                effect for effect in provider.effects_of("call")
                if effect.atomic_contract_id == operation_contract
                and len(effect.arguments) == 1
                and "[ 0 ]" in effect.arguments[0]
            ),
            "selected type projection",
        )
        if (
            action.subject != fast_action.subject
            or not _return_mentions(provider, action)
            or not any(
                installed_type_symbol in condition
                for condition in action.branch_conditions
            )
            or not any(
                "kwnames" in condition
                for condition in action.branch_conditions
            )
        ):
            raise SourceEffectError(
                "selected type vectorcall projection path changed"
            )
        return (
            action,
            None,
            "same-exact-type-projection-on-argument-zero",
            tuple(zip(
                action.branch_conditions,
                action.branch_directions,
                strict=True,
            )),
        )

    if route_kind == "direct-unary-provider":
        action = _one_effect(
            (
                effect for effect in provider.effects_of("call")
                if effect.atomic_contract_id == operation_contract
            ),
            "selected direct unary provider",
        )
        argument = action.arguments[0] if len(action.arguments) == 1 else ""
        argument_writes = tuple(
            effect for effect in provider.effects_of("write")
            if _compact(effect.subject) == _compact(argument)
            and re.fullmatch(
                r"=?[A-Za-z_]\w*\[0\]", _compact(effect.value)
            )
        )
        if (
            action.subject != fast_action.subject
            or len(argument_writes) != 1
            or not _return_mentions(provider, action)
            or not any("kwnames" in item for item in action.branch_conditions)
        ):
            raise SourceEffectError(
                "selected direct unary vectorcall path changed"
            )
        return (
            action,
            None,
            "same-opaque-unary-provider-on-argument-zero",
            tuple(zip(
                action.branch_conditions,
                action.branch_directions,
                strict=True,
            )),
        )

    constructor_calls = tuple(
        effect for effect in provider.effects_of("call")
        if effect.semantic_subject == "source-local-call"
        and len(effect.arguments) == 2
        and "[ 0 ]" in effect.arguments[1]
        and _return_mentions(provider, effect)
    )
    if len(constructor_calls) != 1:
        raise SourceEffectError(
            "selected constructor-mediated vectorcall path is ambiguous"
        )
    constructor_call = constructor_calls[0]
    constructor = _region_for_symbol(
        index, constructor_call.subject,
        "selected one-argument constructor",
    )
    if (
        len(constructor.parameters) != 2
        or (
            constructor.parameters[0] not in constructor_call.arguments[0]
            and "type" not in constructor_call.arguments[0]
        )
    ):
        # The first argument is normally a checked cast of the provider's
        # callable parameter.  Local spelling may vary, so the exact-type
        # branch below remains the authoritative join.
        if "CAST" not in constructor_call.arguments[0]:
            raise SourceEffectError(
                "selected constructor does not receive the exact callable"
            )
    action = _one_effect(
        (
            effect for effect in constructor.effects_of("call")
            if effect.atomic_contract_id == operation_contract
        ),
        "selected constructor unary provider",
    )
    if (
        action.subject != fast_action.subject
        or action.arguments != (constructor.parameters[1],)
        or not _return_mentions(constructor, action)
        or not any(
            installed_type_symbol in condition
            for condition in action.branch_conditions
        )
        or not any(
            "NULL" in condition for condition in action.branch_conditions
        )
    ):
        raise SourceEffectError(
            "selected constructor does not reach the same unary provider"
        )
    return (
        action,
        constructor,
        "same-opaque-unary-provider-via-exact-type-constructor",
        tuple(dict.fromkeys((
            *zip(
                constructor_call.branch_conditions,
                constructor_call.branch_directions,
                strict=True,
            ),
            *zip(
                action.branch_conditions,
                action.branch_directions,
                strict=True,
            ),
        ))),
    )


def _periodic_region(
    *,
    index: SourceEffectIndex,
    part_names: Sequence[str],
    source_file: str,
) -> SourceEffectRegion | None:
    candidates = []
    for name in part_names:
        regions = tuple(
            region for region in index.regions
            if region.provenance_name == name
            and region.span.source_file == source_file
            and any(
                effect.atomic_contract_id == "periodic-event-boundary"
                for effect in region.effects
            )
        )
        candidates.extend(regions)
    if not candidates:
        return None
    return _one_region(candidates, "periodic suffix")


def extract_one_arg_builtin_observable_ir(
    *,
    root: Path,
    index: SourceEffectIndex,
    rule: SpecializationRule,
    variant_id: str,
    semantic_kind: str,
    installation_branch_facts: Sequence[BranchFact],
    fast_regions: Sequence[SourceEffectRegion],
    generic_selected: Sequence[tuple[SourceEffectRegion, SourceEffect]],
    generic_binding: SourceEvidenceBinding,
    generic_macro_parts: Sequence[str],
) -> OneArgBuiltinObservableIR:
    """Extract only the exact builtin branch selected by the guards."""

    try:
        expected_operation, route_kind, expected_periodic = _VARIANT_SHAPES[
            variant_id
        ]
    except KeyError as error:
        raise SourceEffectError(
            "unknown one-argument builtin observable variant"
        ) from error
    if (
        rule.family != "CALL"
        or rule.deopt.target != "CALL"
        or semantic_kind != expected_operation
    ):
        raise SourceEffectError(
            "one-argument observable variant disagrees with RuleIR"
        )
    root = root.resolve()
    installed_type = _selected_type_symbol(installation_branch_facts)
    fast, fast_action, fast_stackref = _fast_action_shape(
        rule=rule,
        operation_contract=expected_operation,
        regions=fast_regions,
    )
    (
        generic_owner,
        generic_entry,
        vectorcall,
        vectorcall_tstate,
        selector,
        generic_stackref,
        coherence_expression,
    ) = _generic_entry_shape(index=index, generic_selected=generic_selected)
    selected_name, initializer_slice = _type_vectorcall_initializer(
        root, installed_type
    )
    selected = _region_for_symbol(
        index, selected_name, "selected exact-builtin vectorcall provider"
    )
    (
        generic_action,
        constructor,
        dataflow_kind,
        selected_provider_predicates,
    ) = _selected_provider_shape(
        index=index,
        provider=selected,
        route_kind=route_kind,
        operation_contract=expected_operation,
        installed_type_symbol=installed_type,
        fast_action=fast_action,
    )
    if generic_action.subject != fast_action.subject:
        raise SourceEffectError(
            "fast and selected generic routes use different source actions"
        )

    indirect = _one_effect(
        (
            effect for effect in vectorcall_tstate.effects_of("call")
            if effect.semantic_subject.startswith("indirect-call:")
        ),
        "one-argument vectorcall indirect dispatch",
    )
    result_check = _one_effect(
        (
            effect for effect in vectorcall_tstate.effects_of("call")
            if effect.semantic_subject == "source-local-call"
            and effect.ordinal > indirect.ordinal
        ),
        "one-argument result validator",
    )
    result_validation = _region_for_symbol(
        index, result_check.subject, "one-argument result validator"
    )

    specialized_parts = tuple(
        getattr(part, "name", "flush") for part in rule.parts
    )
    generic_periodic = _periodic_region(
        index=index,
        part_names=generic_macro_parts,
        source_file=rule.source.file,
    )
    fast_periodic = _periodic_region(
        index=index,
        part_names=specialized_parts,
        source_file=rule.source.file,
    )
    if generic_periodic is None:
        raise SourceEffectError("generic CALL lost its periodic suffix")
    periodic_alignment = (
        "generic-only" if fast_periodic is None else "shared-suffix"
    )
    if (
        periodic_alignment != expected_periodic
        or (
            fast_periodic is not None
            and fast_periodic.semantic_hash != generic_periodic.semantic_hash
        )
    ):
        raise SourceEffectError(
            "one-argument fast/generic periodic profiles disagree"
        )

    role_regions: list[tuple[str, SourceEffectRegion]] = [
        ("fast-action", fast),
        ("generic-call-transition", generic_owner),
        ("generic-entry", generic_entry),
        ("vectorcall-provider", vectorcall),
        ("vectorcall-tstate", vectorcall_tstate),
        ("vectorcall-selector", selector),
        ("selected-vectorcall", selected),
        ("result-validation", result_validation),
        (
            "shared-periodic-suffix"
            if periodic_alignment == "shared-suffix"
            else "generic-periodic-suffix",
            generic_periodic,
        ),
    ]
    if constructor is not None:
        role_regions.append(("selected-constructor", constructor))
    slices = (
        initializer_slice,
        *( _source_slice(role, region) for role, region in role_regions ),
    )
    result_precondition = _observable_precondition(
        semantic_kind="native-result-error-coherence",
        normalized_condition="result-nonnull-xor-error-set",
        source_expression=coherence_expression,
        source_roles=(
            "generic-entry", "vectorcall-tstate", "result-validation"
        ),
        source_slices=slices,
    )
    path_predicates = tuple(dict.fromkeys((
        *generic_binding.path_predicates,
        *selected_provider_predicates,
    )))
    generic_only = ("generic-function-result-validation-observation",)
    context_frontiers: tuple[str, ...] = ()
    if periodic_alignment == "generic-only":
        generic_only += ("generic-periodic-quiescence",)
        context_frontiers = ("generic-periodic-quiescence",)

    result = OneArgBuiltinObservableIR(
        schema_version=ONE_ARG_BUILTIN_OBSERVABLE_IR_SCHEMA_VERSION,
        grammar_id=ONE_ARG_BUILTIN_OBSERVABLE_IR_GRAMMAR_ID,
        variant_id=variant_id,
        route_kind=route_kind,
        installed_type_symbol=installed_type,
        fast_provider=fast.provenance_name,
        generic_entry_provider=generic_entry.provenance_name,
        vectorcall_provider=vectorcall.provenance_name,
        vectorcall_tstate_provider=vectorcall_tstate.provenance_name,
        vectorcall_selector_provider=selector.provenance_name,
        selected_vectorcall_provider=selected.provenance_name,
        selected_constructor_provider=(
            None if constructor is None else constructor.provenance_name
        ),
        common_action_provider=fast_action.subject,
        result_validation_provider=result_validation.provenance_name,
        fast_stackref_provider=fast_stackref,
        generic_stackref_provider=generic_stackref,
        periodic_provider=generic_periodic.provenance_name,
        periodic_alignment_kind=periodic_alignment,
        dataflow_kind=dataflow_kind,
        observation_components=(
            "result-object",
            "success-or-python-exception",
            "stack-result-shape",
            "periodic-outcome",
        ),
        ownership_observation_kind=(
            "python-value-and-owned-result-reference-quotient"
        ),
        generic_only_observable_effects=generic_only,
        observable_preconditions=(result_precondition,),
        context_frontiers=context_frontiers,
        generic_path_predicates=path_predicates,
        source_slices=tuple(slices),
        semantic_sha256="",
        binding_sha256="",
    ).with_identity()
    validate_one_arg_builtin_observable_ir(result)
    return result


def validate_one_arg_builtin_observable_ir(
    ir: OneArgBuiltinObservableIR,
) -> None:
    sha_pattern = re.compile(r"[0-9a-f]{64}")
    try:
        operation, expected_route, expected_periodic = _VARIANT_SHAPES[
            ir.variant_id
        ]
    except KeyError as error:
        raise SourceEffectError(
            "invalid one-argument builtin observable variant"
        ) from error
    del operation
    identifiers = (
        ir.installed_type_symbol,
        ir.fast_provider,
        ir.generic_entry_provider,
        ir.vectorcall_provider,
        ir.vectorcall_tstate_provider,
        ir.vectorcall_selector_provider,
        ir.selected_vectorcall_provider,
        ir.common_action_provider,
        ir.result_validation_provider,
        ir.fast_stackref_provider,
        ir.generic_stackref_provider,
        ir.periodic_provider,
    )
    if ir.selected_constructor_provider is not None:
        identifiers += (ir.selected_constructor_provider,)
    source_roles = {item.role for item in ir.source_slices}
    preconditions = {
        item.semantic_kind: item for item in ir.observable_preconditions
    }
    expected_dataflow = {
        "direct-projection": "same-exact-type-projection-on-argument-zero",
        "direct-unary-provider": (
            "same-opaque-unary-provider-on-argument-zero"
        ),
        "constructor-mediated-unary-provider": (
            "same-opaque-unary-provider-via-exact-type-constructor"
        ),
    }[expected_route]
    expected_generic_only = (
        "generic-function-result-validation-observation",
        *(("generic-periodic-quiescence",)
          if expected_periodic == "generic-only" else ()),
    )
    expected_frontiers = (
        ("generic-periodic-quiescence",)
        if expected_periodic == "generic-only" else ()
    )
    periodic_role = (
        "generic-periodic-suffix"
        if expected_periodic == "generic-only"
        else "shared-periodic-suffix"
    )
    required_roles = {
        "type-vectorcall-initializer",
        "fast-action",
        "generic-call-transition",
        "generic-entry",
        "vectorcall-provider",
        "vectorcall-tstate",
        "vectorcall-selector",
        "selected-vectorcall",
        "result-validation",
        periodic_role,
    }
    if expected_route == "constructor-mediated-unary-provider":
        required_roles.add("selected-constructor")
    condition = preconditions.get("native-result-error-coherence")
    if (
        ir.schema_version != ONE_ARG_BUILTIN_OBSERVABLE_IR_SCHEMA_VERSION
        or ir.grammar_id != ONE_ARG_BUILTIN_OBSERVABLE_IR_GRAMMAR_ID
        or ir.route_kind != expected_route
        or ir.periodic_alignment_kind != expected_periodic
        or ir.dataflow_kind != expected_dataflow
        or any(
            re.fullmatch(r"[A-Za-z_]\w*", item) is None
            for item in identifiers
        )
        or (
            (ir.selected_constructor_provider is None)
            != (expected_route != "constructor-mediated-unary-provider")
        )
        or ir.observation_components
        != (
            "result-object",
            "success-or-python-exception",
            "stack-result-shape",
            "periodic-outcome",
        )
        or ir.ownership_observation_kind
        != "python-value-and-owned-result-reference-quotient"
        or ir.generic_only_observable_effects != expected_generic_only
        or ir.context_frontiers != expected_frontiers
        or set(preconditions) != {"native-result-error-coherence"}
        or condition is None
        or condition.normalized_condition
        != "result-nonnull-xor-error-set"
        or condition.source_roles
        != ("generic-entry", "vectorcall-tstate", "result-validation")
        or not condition.source_expression
        or sha_pattern.fullmatch(condition.semantic_sha256) is None
        or sha_pattern.fullmatch(condition.binding_sha256) is None
        or source_roles != required_roles
        or len(source_roles) != len(ir.source_slices)
        or not ir.generic_path_predicates
        or any(direction not in {"true", "false"}
               for _, direction in ir.generic_path_predicates)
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
        raise SourceEffectError(
            "invalid one-argument builtin observable IR"
        )
