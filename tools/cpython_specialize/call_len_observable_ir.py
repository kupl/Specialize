from __future__ import annotations

"""Guard-selected observable C path for the fixed-purpose ``len`` call.

The specialized action calls ``PyObject_Length`` and then boxes the returned
``Py_ssize_t``.  The generic callable selected by the cache guard executes the
``builtin_len`` C provider, which calls ``PyObject_Size`` and the same boxer.
This module proves that source shape without assigning either length provider
or the boxer a Python denotation.  ``PyObject_Size`` and the boxer stay opaque;
the observable fact is that both routes call them in the same order with the
same dataflow and failure branches.

The module deliberately does *not* claim that module initialization makes the
runtime cache object denote ``builtin_len`` for every raw CPython heap.  The
method table, module definition, cache initialization, and execution guard are
content-bound here, while that raw-runtime adequacy and the generic periodic
quiescence condition remain explicit context frontiers.
"""

from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
from pathlib import Path
import re
from typing import Iterable, Sequence

from .call_builtin_observable_ir import (
    BuiltinCallObservableIR,
    BuiltinCallObservablePrecondition,
    BuiltinCallSourceSlice,
    _observable_precondition,
    _source_slice,
    _native_result_coherence_expression,
    validate_builtin_call_observable_ir,
)
from .ir import SpecializationRule
from .source_effect_ir import (
    SourceEffect,
    SourceEffectError,
    SourceEffectIndex,
    SourceEffectRegion,
)


CALL_LEN_OBSERVABLE_IR_SCHEMA_VERSION = 1
CALL_LEN_OBSERVABLE_IR_GRAMMAR_ID = (
    "cpython.call.fixed-len.guard-selected-length-and-boxing.v1"
)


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
class CallLenObservableIR:
    schema_version: int
    grammar_id: str
    variant_id: str
    fast_provider: str
    fast_length_provider: str
    generic_provider: str
    common_length_provider: str
    common_boxer_provider: str
    cache_initializer_provider: str
    method_table_symbol: str
    module_definition_symbol: str
    fast_guard_effect_protocol: str
    dataflow_kind: str
    observation_components: tuple[str, ...]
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
            "guard-protocol": self.fast_guard_effect_protocol,
            "dataflow": self.dataflow_kind,
            "observation": self.observation_components,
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
                "fast": self.fast_provider,
                "fast-length": self.fast_length_provider,
                "generic": self.generic_provider,
                "common-length": self.common_length_provider,
                "boxer": self.common_boxer_provider,
                "cache-initializer": self.cache_initializer_provider,
                "method-table": self.method_table_symbol,
                "module-definition": self.module_definition_symbol,
            },
            "precondition-expressions": tuple(
                item.source_expression for item in self.observable_preconditions
            ),
            "path-predicates": self.generic_path_predicates,
            "source": tuple(asdict(item) for item in self.source_slices),
        }

    def with_identity(self) -> "CallLenObservableIR":
        semantic_sha256 = _digest(self.semantic_payload())
        identified = replace(self, semantic_sha256=semantic_sha256)
        return replace(
            identified,
            binding_sha256=_digest(identified.binding_payload()),
        )


def _semantic_regions(
    regions: Iterable[SourceEffectRegion],
) -> tuple[tuple[SourceEffectRegion, ...], ...]:
    grouped: dict[str, list[SourceEffectRegion]] = {}
    for region in regions:
        grouped.setdefault(region.semantic_hash, []).append(region)
    return tuple(tuple(items) for items in grouped.values())


def _one_region(
    regions: Iterable[SourceEffectRegion], label: str
) -> SourceEffectRegion:
    classes = _semantic_regions(regions)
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


def _one_effect(effects: Iterable[SourceEffect], label: str) -> SourceEffect:
    items = tuple(effects)
    if len(items) != 1:
        raise SourceEffectError(f"expected one {label} effect, got {len(items)}")
    return items[0]


def _call_key(effect: SourceEffect) -> str:
    return _compact(f"{effect.subject}({','.join(effect.arguments)})")


def _write_for_call(
    region: SourceEffectRegion,
    call: SourceEffect,
    *,
    before: int | None = None,
    label: str,
) -> SourceEffect:
    key = _call_key(call)
    matches = tuple(
        effect
        for effect in region.effects_of("write")
        if (before is None or effect.ordinal < before)
        and key in _compact(effect.value)
    )
    return _one_effect(matches, label)


def _branch_mentions(
    region: SourceEffectRegion,
    expression: str,
    *,
    direction: str | None = None,
) -> bool:
    wanted = _compact(expression)
    return any(
        wanted in _compact(effect.value or effect.subject)
        and (
            direction is None
            or direction in effect.branch_directions
        )
        for effect in region.effects_of("branch")
    )


def _validate_fast_action(
    rule: SpecializationRule,
    region: SourceEffectRegion,
) -> tuple[str, str]:
    if (
        region.provenance_name != rule.fast_action.uop
        or rule.fast_action.kind != "uop"
        or len(rule.fast_action.inputs) != 3
        or len(rule.fast_action.outputs) not in {1, 3}
    ):
        raise SourceEffectError("fixed len fast action shape changed")
    borrow = _one_effect(
        (
            effect
            for effect in region.effects_of("call")
            if effect.atomic_contract_id == "stackref-borrow-projection"
            and effect.arguments == (rule.fast_action.inputs[-1],)
        ),
        "fixed len argument borrow",
    )
    length_call = _one_effect(
        (
            effect
            for effect in region.effects_of("call")
            if effect.atomic_contract_id == "length-query-boundary"
        ),
        "fixed len length query",
    )
    if len(length_call.arguments) != 1:
        raise SourceEffectError("fixed len length-query arity changed")
    length_write = _write_for_call(
        region, length_call, before=None, label="fixed len length result"
    )
    if not _branch_mentions(region, f"{length_write.subject} < 0"):
        raise SourceEffectError("fixed len negative-length branch changed")
    boxer = _one_effect(
        (
            effect
            for effect in region.effects_of("call")
            if effect.atomic_contract_id == "ssize-int-boxing-boundary"
        ),
        "fixed len boxer",
    )
    if boxer.arguments != (length_write.subject,):
        raise SourceEffectError("fixed len boxer does not consume length result")
    box_write = _write_for_call(
        region, boxer, before=None, label="fixed len boxed result"
    )
    if not _branch_mentions(region, f"{box_write.subject} == NULL"):
        raise SourceEffectError("fixed len NULL-box branch changed")
    error_exits = tuple(
        effect
        for effect in region.effects_of("call")
        if effect.atomic_contract_id == "exception-boundary"
        and "ERROR" in effect.subject
    )
    if len(error_exits) != 2 or borrow.ordinal >= length_call.ordinal:
        raise SourceEffectError("fixed len error/order protocol changed")
    return length_call.subject, boxer.subject


def _validate_length_alias(
    region: SourceEffectRegion, common_provider: str
) -> None:
    returns = tuple(region.effects_of("return"))
    calls = tuple(
        effect
        for effect in region.effects_of("call")
        if effect.semantic_subject == "source-local-call"
    )
    if (
        len(region.parameters) != 1
        or len(returns) != 1
        or len(calls) != 1
        or calls[0].subject != common_provider
        or calls[0].arguments != region.parameters
        or _call_key(calls[0]) not in _compact(returns[0].subject)
    ):
        raise SourceEffectError(
            "fast length wrapper is not a direct common-provider alias"
        )


def _validate_generic_provider(
    region: SourceEffectRegion,
) -> tuple[str, str]:
    if len(region.parameters) != 2:
        raise SourceEffectError("generic len provider arity changed")
    size_call = _one_effect(
        (
            effect
            for effect in region.effects_of("call")
            if effect.semantic_subject == "source-local-call"
            and len(effect.arguments) == 1
        ),
        "generic len size query",
    )
    result_write = _write_for_call(
        region, size_call, before=None, label="generic len size result"
    )
    if not _branch_mentions(region, f"{result_write.subject} < 0"):
        raise SourceEffectError("generic len negative-size branch changed")
    returns = tuple(region.effects_of("return"))
    if sum(_compact(item.subject) == "NULL" for item in returns) != 1:
        raise SourceEffectError("generic len failure return changed")
    boxer = _one_effect(
        (
            effect
            for effect in region.effects_of("call")
            if effect.atomic_contract_id == "ssize-int-boxing-boundary"
        ),
        "generic len boxer",
    )
    if boxer.arguments != (result_write.subject,) or not any(
        _call_key(boxer) in _compact(item.subject) for item in returns
    ):
        raise SourceEffectError("generic len boxing return changed")
    return size_call.subject, boxer.subject


def _validate_cache_initialization(
    region: SourceEffectRegion,
) -> None:
    cache_writes = tuple(
        effect
        for effect in region.effects_of("write")
        if _compact(effect.subject).endswith("->callable_cache.len")
    )
    cache_write = _one_effect(cache_writes, "len callable-cache write")
    local = _compact(cache_write.value).lstrip("=")
    lookup_calls = tuple(
        effect
        for effect in region.effects_of("call")
        if len(effect.arguments) == 2
        and "Dict_GetItem" in effect.subject
        and "_Py_ID(len)" in re.sub(r"\s+", "", effect.arguments[1])
    )
    lookup = _one_effect(lookup_calls, "builtin len dictionary lookup")
    lookup_write = _write_for_call(
        region,
        lookup,
        before=cache_write.ordinal,
        label="builtin len lookup result",
    )
    if _compact(lookup_write.subject) != local:
        raise SourceEffectError("len cache does not store the lookup result")


def _line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _text_slice(
    *,
    root: Path,
    source_file: str,
    role: str,
    match: re.Match[str],
    symbol: str,
) -> BuiltinCallSourceSlice:
    path = root / source_file
    text = path.read_text(errors="surrogateescape")
    snippet = match.group(0)
    normalized = re.sub(r"\s+", " ", snippet).strip()
    return BuiltinCallSourceSlice(
        role=role,
        symbol=symbol,
        source_file=source_file,
        start_line=_line_number(text, match.start()),
        end_line=_line_number(text, match.end()),
        source_sha256=sha256(snippet.encode(errors="surrogateescape")).hexdigest(),
        semantic_sha256=_digest({"role": role, "source": normalized}),
    )


def _one_match(pattern: str, text: str, label: str) -> re.Match[str]:
    matches = tuple(re.finditer(pattern, text, re.MULTILINE | re.DOTALL))
    if len(matches) != 1:
        raise SourceEffectError(f"expected one {label}, got {len(matches)}")
    return matches[0]


def _method_table_slices(
    root: Path,
) -> tuple[
    str,
    str,
    str,
    tuple[BuiltinCallSourceSlice, ...],
]:
    clinic_file = "Python/clinic/bltinmodule.c.h"
    clinic_text = (root / clinic_file).read_text(errors="surrogateescape")
    methoddef = _one_match(
        r"^\s*#\s*define\s+([A-Za-z_]\w*)\s+\\\s*\n"
        r"\s*\{\s*\"len\"\s*,\s*\(PyCFunction\)\s*"
        r"([A-Za-z_]\w*)\s*,\s*METH_O\s*,[^\n]+\}",
        clinic_text,
        "builtin len method definition",
    )
    methoddef_symbol, provider = methoddef.group(1), methoddef.group(2)

    module_file = "Python/bltinmodule.c"
    module_text = (root / module_file).read_text(errors="surrogateescape")
    table = _one_match(
        r"static\s+PyMethodDef\s+([A-Za-z_]\w*)\s*\[\]\s*=\s*\{"
        r"(?:(?!\n\};).)*\b" + re.escape(methoddef_symbol) + r"\b"
        r"(?:(?!\n\};).)*\n\};",
        module_text,
        "builtin method table containing len",
    )
    table_symbol = table.group(1)
    moduledef = _one_match(
        r"static\s+struct\s+PyModuleDef\s+([A-Za-z_]\w*)\s*=\s*\{"
        r"(?:(?!\n\};).)*\b" + re.escape(table_symbol) + r"\b"
        r"(?:(?!\n\};).)*\n\};",
        module_text,
        "builtin module definition",
    )
    module_symbol = moduledef.group(1)
    init = _one_match(
        r"PyObject\s*\*\s*\n\s*_PyBuiltin_Init\s*\([^)]*\)\s*\{"
        r"(?:(?!\n\}).)*_PyModule_CreateInitialized\s*\(\s*&\s*"
        + re.escape(module_symbol)
        + r"\s*,\s*PYTHON_API_VERSION\s*\)",
        module_text,
        "builtin module initialization",
    )
    return (
        provider,
        table_symbol,
        module_symbol,
        (
            _text_slice(
                root=root,
                source_file=clinic_file,
                role="builtin-len-methoddef",
                match=methoddef,
                symbol=methoddef_symbol,
            ),
            _text_slice(
                root=root,
                source_file=module_file,
                role="builtin-method-table",
                match=table,
                symbol=table_symbol,
            ),
            _text_slice(
                root=root,
                source_file=module_file,
                role="builtin-module-definition",
                match=moduledef,
                symbol=module_symbol,
            ),
            _text_slice(
                root=root,
                source_file=module_file,
                role="builtin-module-initialization",
                match=init,
                symbol="_PyBuiltin_Init",
            ),
        ),
    )


def _copy_generic_preconditions(
    generic_native_ir: BuiltinCallObservableIR,
    source_slices: Sequence[BuiltinCallSourceSlice],
    fast_region: SourceEffectRegion,
) -> tuple[BuiltinCallObservablePrecondition, ...]:
    slices_by_role = {item.role: item for item in source_slices}
    copied = []
    for item in generic_native_ir.observable_preconditions:
        if item.semantic_kind != "recursion-entry-success":
            continue
        roles = tuple(f"generic-route-{role}" for role in item.source_roles)
        if any(role not in slices_by_role for role in roles):
            raise SourceEffectError(
                "generic len precondition lost its source route"
            )
        copied.append(_observable_precondition(
            semantic_kind=item.semantic_kind,
            normalized_condition=item.normalized_condition,
            source_expression=item.source_expression,
            source_roles=roles,
            source_slices=tuple(source_slices),
        ))
    result_roles = ("fast-action", "generic-route-result-validation")
    if any(role not in slices_by_role for role in result_roles):
        raise SourceEffectError(
            "generic len result-validation route is incomplete"
        )
    copied.append(_observable_precondition(
        semantic_kind="native-result-error-coherence",
        normalized_condition="result-nonnull-xor-error-set",
        source_expression=_native_result_coherence_expression(fast_region),
        source_roles=result_roles,
        source_slices=tuple(source_slices),
    ))
    return tuple(copied)


def extract_call_len_observable_ir(
    *,
    index: SourceEffectIndex,
    rule: SpecializationRule,
    fast_regions: Sequence[SourceEffectRegion],
    generic_native_ir: BuiltinCallObservableIR,
) -> CallLenObservableIR:
    """Extract the common length/boxing path under explicit context fronts."""

    validate_builtin_call_observable_ir(generic_native_ir)
    if (
        rule.family != "CALL"
        or rule.deopt.target != "CALL"
        or len(rule.guards) != 2
        or not any("callable_cache" in guard.condition for guard in rule.guards)
    ):
        raise SourceEffectError("fixed len rule/guard shape changed")

    fast = _one_region(
        (
            region
            for region in fast_regions
            if region.region_kind in {"op", "inst"}
            and region.provenance_name == rule.fast_action.uop
        ),
        "fixed len fast action",
    )
    fast_length_symbol, fast_boxer_symbol = _validate_fast_action(rule, fast)
    fast_length = _region_for_symbol(
        index, fast_length_symbol, "fast length wrapper"
    )

    provider, method_table, module_definition, table_slices = (
        _method_table_slices(Path(index.cpython_root))
    )
    generic = _region_for_symbol(index, provider, "generic builtin len")
    generic_length_symbol, generic_boxer_symbol = _validate_generic_provider(
        generic
    )
    if fast_boxer_symbol != generic_boxer_symbol:
        raise SourceEffectError("fast/generic len boxer providers differ")
    _validate_length_alias(fast_length, generic_length_symbol)
    common_length = _region_for_symbol(
        index, generic_length_symbol, "common object-size provider"
    )
    boxer = _region_for_symbol(
        index, generic_boxer_symbol, "common ssize boxer"
    )

    cache_guard = _one_region(
        (
            region
            for region in fast_regions
            if any(
                effect.atomic_contract_id == "guard-control-exit"
                and "callable_cache" in " ".join(effect.arguments)
                for effect in region.effects_of("call")
            )
        ),
        "fixed len callable-cache guard",
    )
    cache_initializer = _one_region(
        (
            region
            for region in index.regions
            if region.region_kind == "function"
            and any(
                _compact(effect.subject).endswith("->callable_cache.len")
                for effect in region.effects_of("write")
            )
        ),
        "len callable-cache initializer",
    )
    _validate_cache_initialization(cache_initializer)

    generic_slices = tuple(
        replace(item, role=f"generic-route-{item.role}")
        for item in generic_native_ir.source_slices
        if not item.role.startswith("fast")
    )
    slices = tuple(dict.fromkeys((
        _source_slice("fast-action", fast),
        _source_slice("fast-length-alias", fast_length),
        _source_slice("common-length-provider", common_length),
        _source_slice("generic-len-provider", generic),
        _source_slice("common-boxer-provider", boxer),
        _source_slice("runtime-cache-guard", cache_guard),
        _source_slice("runtime-cache-initializer", cache_initializer),
        *table_slices,
        *generic_slices,
    )))
    preconditions = _copy_generic_preconditions(
        generic_native_ir, slices, fast
    )
    result = CallLenObservableIR(
        schema_version=CALL_LEN_OBSERVABLE_IR_SCHEMA_VERSION,
        grammar_id=CALL_LEN_OBSERVABLE_IR_GRAMMAR_ID,
        variant_id="fixed-len-one",
        fast_provider=fast.provenance_name,
        fast_length_provider=fast_length.provenance_name,
        generic_provider=generic.provenance_name,
        common_length_provider=common_length.provenance_name,
        common_boxer_provider=boxer.provenance_name,
        cache_initializer_provider=cache_initializer.provenance_name,
        method_table_symbol=method_table,
        module_definition_symbol=module_definition,
        fast_guard_effect_protocol=(
            "null-and-callable-cache-identity-before-length-action"
        ),
        dataflow_kind=(
            "same-object-size-result+negative-error+same-ssize-boxer"
        ),
        observation_components=(
            "argument-object",
            "length-result-or-python-exception",
            "boxed-result-or-python-exception",
        ),
        generic_only_observable_effects=(
            "generic-recursion-entry-and-restore-observation",
            "generic-function-result-validation-observation",
        ),
        observable_preconditions=preconditions,
        context_frontiers=(
            "callable-cache-len-provider-runtime-adequacy",
            "generic-periodic-quiescence",
        ),
        generic_path_predicates=generic_native_ir.generic_path_predicates,
        source_slices=slices,
        semantic_sha256="",
        binding_sha256="",
    ).with_identity()
    validate_call_len_observable_ir(result)
    return result


def validate_call_len_observable_ir(ir: CallLenObservableIR) -> None:
    roles = tuple(item.role for item in ir.source_slices)
    preconditions = {
        item.semantic_kind: item for item in ir.observable_preconditions
    }
    expected = ir.with_identity()
    if (
        ir.schema_version != CALL_LEN_OBSERVABLE_IR_SCHEMA_VERSION
        or ir.grammar_id != CALL_LEN_OBSERVABLE_IR_GRAMMAR_ID
        or ir.variant_id != "fixed-len-one"
        or ir.semantic_sha256 != expected.semantic_sha256
        or ir.binding_sha256 != expected.binding_sha256
        or len(roles) != len(set(roles))
        or set(preconditions)
        != {"recursion-entry-success", "native-result-error-coherence"}
        or ir.dataflow_kind
        != "same-object-size-result+negative-error+same-ssize-boxer"
        or ir.observation_components
        != (
            "argument-object",
            "length-result-or-python-exception",
            "boxed-result-or-python-exception",
        )
        or ir.generic_only_observable_effects
        != (
            "generic-recursion-entry-and-restore-observation",
            "generic-function-result-validation-observation",
        )
        or ir.context_frontiers
        != (
            "callable-cache-len-provider-runtime-adequacy",
            "generic-periodic-quiescence",
        )
        or not {
            "fast-action",
            "fast-length-alias",
            "common-length-provider",
            "generic-len-provider",
            "common-boxer-provider",
            "runtime-cache-guard",
            "runtime-cache-initializer",
            "builtin-len-methoddef",
            "builtin-method-table",
            "builtin-module-definition",
            "builtin-module-initialization",
        } <= set(roles)
        or any(
            re.fullmatch(r"[0-9a-f]{64}", digest) is None
            for digest in (ir.semantic_sha256, ir.binding_sha256)
        )
    ):
        raise SourceEffectError("invalid fixed len observable IR")
