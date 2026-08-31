from __future__ import annotations

from ..renderer_terminal_catalog import renderer_terminal_by_id

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import (
    CallBuiltinVariantSpec,
    TEMPLATE_SCHEMA_VERSION,
    ExtractionAdapterSpec,
)


def _slot(
    size: str = "", *, peek: bool = False, used: bool = True
) -> NormalizedSlot:
    return NormalizedSlot(size=size, peek=peek, used=used)


_PEEK_CALL = (
    _slot(peek=True),
    _slot(peek=True, used=False),
    _slot("oparg", peek=True, used=False),
)
_ACTION_CALL = (
    _slot(peek=True),
    _slot(peek=True),
    _slot("oparg", peek=True),
)
_BUILTIN_O_GUARD = (
    _slot(peek=True),
    _slot(peek=True),
    _slot("oparg", peek=True, used=False),
)
_BUILTIN_O_ACTION = (
    _slot(),
    _slot(),
    _slot("oparg"),
)


RETAINED_EXPECTED_PARTS = (
    NormalizedPart(
        "uop", "auxiliary", ("tier2",), _PEEK_CALL, _PEEK_CALL, (), None
    ),
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1),
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 2),
    NormalizedPart("uop", "guard:2", (), _PEEK_CALL, _PEEK_CALL, (), None),
    NormalizedPart(
        "uop", "action", (), _ACTION_CALL, _ACTION_CALL, (), None
    ),
    NormalizedPart(
        "uop", "cleanup-pop", (), (_slot("oparg"),), (), (), None
    ),
    NormalizedPart(
        "uop", "cleanup-pop", (), (_slot(),), (), (), None
    ),
    NormalizedPart(
        "uop", "auxiliary", ("replaced",), (), (), (), None
    ),
)


CONSUMING_EXPECTED_PARTS = (
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1),
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 2),
    NormalizedPart(
        "uop",
        "action",
        (),
        (_slot(), _slot(), _slot("oparg")),
        (_slot(),),
        (),
        None,
    ),
    NormalizedPart("uop", "auxiliary", (), (), (), (), None),
)


BUILTIN_O_EXPECTED_PARTS = (
    NormalizedPart(
        "uop", "auxiliary", ("tier2",), _PEEK_CALL, _PEEK_CALL, (), None
    ),
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1),
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 2),
    NormalizedPart(
        "uop",
        "guard:2,1",
        (),
        _BUILTIN_O_GUARD,
        _BUILTIN_O_GUARD,
        (),
        None,
    ),
    NormalizedPart("uop", "guard:", (), (), (), (), None),
    NormalizedPart(
        "uop", "action", (), _BUILTIN_O_ACTION, (_slot(),) * 3, (), None
    ),
    NormalizedPart(
        "uop", "cleanup-pop", (), (_slot(),), (), (), None
    ),
    NormalizedPart(
        "uop", "cleanup-pop", (), (_slot(),), (), (), None
    ),
    NormalizedPart(
        "uop", "auxiliary", ("replaced",), (), (), (), None
    ),
)


def _variant(
    *,
    variant_id: str,
    rocq_kind: str,
    installation_invariant: str,
    execution_protocol: str,
    helper_feature: str,
    flags_condition: str,
    consuming: bool = False,
) -> CallBuiltinVariantSpec:
    guard_offsets = ((2, 1, 0), (2, 1, 0)) if consuming else ((2,), (2,))
    guard_physical_offsets = (
        (("oparg + 1", "oparg", "0"),) * 2
        if consuming
        else (("oparg + 1",), ("oparg + 1",))
    )
    return CallBuiltinVariantSpec(
        variant_id=variant_id,
        rocq_kind=rocq_kind,
        construction_kind="exact-cfunction-direct-call",
        installation_invariant=installation_invariant,
        cache_protocol="no-semantic-cache+specialize-c-call-route",
        stability_protocol="runtime-exact-cfunction+flags-revalidation",
        execution_protocol=execution_protocol,
        guard_predicates=("PyCFunction_CheckExact", None),
        guard_conditions=(None, flags_condition),
        guard_semantic_kinds=("exact-cfunction", "cfunction-flags-match"),
        guard_exit_kinds=(
            ("DEOPT_IF", "DEOPT_IF")
            if consuming
            else ("EXIT_IF", "EXIT_IF")
        ),
        guard_offsets=guard_offsets,
        guard_physical_offsets=guard_physical_offsets,
        action_input_arity=3,
        action_output_arity=1 if consuming else 3,
        action_features=(
            (
                helper_feature,
                "call-stackrefs-to-pyobjects",
                "call-stackrefs-to-pyobjects-cleanup",
                "call-builtin-o-function-load",
                "decref-inputs",
            )
            if consuming
            else (
                helper_feature,
                "call-general-binding-error",
                "close-input",
            )
        ),
        runtime_effects=(
            (
                ("ERROR_IF", "python_exception"),
                ("ERROR_IF", "python_exception"),
                ("ERROR_IF", "python_exception"),
            )
            if consuming
            else (
                ("ERROR_NO_POP", "python_exception"),
                ("ERROR_IF", "python_exception"),
            )
        ),
        part_protocol=(
            "two-cache-skips+guarded-consuming-direct-call+periodic-check"
            if consuming
            else "callable-record+two-cache-skips+direct-call+"
            "argument-cleanup+periodic-check"
        ),
        exit_protocol=(
            (
                ("action", "DEOPT_IF", "specialization_guard"),
                ("action", "DEOPT_IF", "specialization_guard"),
            )
            if consuming
            else (
                ("guard", "EXIT_IF", "specialization_guard"),
                ("guard", "EXIT_IF", "specialization_guard"),
            )
        ),
    )


BUILTIN_FAST = _variant(
    variant_id="builtin-fastcall",
    rocq_kind="BuiltinFast",
    installation_invariant="exact-cfunction+METH_FASTCALL-selector",
    execution_protocol=(
        "optional-self-shift+fastcall-helper+cleanup+periodic-exception"
    ),
    helper_feature="call-builtin-fast-helper",
    flags_condition="PyCFunction_GET_FLAGS ( callable_o ) != METH_FASTCALL",
)

BUILTIN_FAST_WITH_KEYWORDS = _variant(
    variant_id="builtin-fastcall-keywords",
    rocq_kind="BuiltinFastWithKeywords",
    installation_invariant=(
        "exact-cfunction+METH_FASTCALL-or-METH_KEYWORDS-selector"
    ),
    execution_protocol=(
        "optional-self-shift+fastcall-keywords-helper+cleanup+"
        "periodic-exception"
    ),
    helper_feature="call-builtin-fast-keywords-helper",
    flags_condition=(
        "PyCFunction_GET_FLAGS ( callable_o ) != "
        "( METH_FASTCALL | METH_KEYWORDS )"
    ),
)

BUILTIN_FAST_CONSUMING = _variant(
    variant_id="builtin-fastcall-consuming",
    rocq_kind="BuiltinFast",
    installation_invariant="exact-cfunction+METH_FASTCALL-selector",
    execution_protocol=(
        "optional-self-shift+pyobject-array-conversion+direct-cfunction+"
        "consuming-cleanup+periodic-exception"
    ),
    helper_feature="call-builtin-fast-direct-cast",
    flags_condition="PyCFunction_GET_FLAGS ( callable_o ) != METH_FASTCALL",
    consuming=True,
)

BUILTIN_FAST_WITH_KEYWORDS_CONSUMING = _variant(
    variant_id="builtin-fastcall-keywords-consuming",
    rocq_kind="BuiltinFastWithKeywords",
    installation_invariant=(
        "exact-cfunction+METH_FASTCALL-or-METH_KEYWORDS-selector"
    ),
    execution_protocol=(
        "optional-self-shift+pyobject-array-conversion+direct-cfunction+"
        "consuming-cleanup+periodic-exception"
    ),
    helper_feature="call-builtin-fast-keywords-direct-cast",
    flags_condition=(
        "PyCFunction_GET_FLAGS ( callable_o ) != "
        "( METH_FASTCALL | METH_KEYWORDS )"
    ),
    consuming=True,
)


BUILTIN_O = CallBuiltinVariantSpec(
    variant_id="builtin-o",
    rocq_kind="BuiltinO",
    construction_kind="exact-cfunction-direct-call",
    installation_invariant=(
        "nonnull-cfunction+nargs-one+METH_O+negative-len-selector"
    ),
    cache_protocol="no-semantic-cache+specialize-c-call-route",
    stability_protocol=(
        "runtime-exact-cfunction+flags-revalidation+arity+"
        "recursion-revalidation"
    ),
    execution_protocol="METH_O-trampoline+recursion-leave+periodic-exception",
    guard_predicates=("PyCFunction_CheckExact", None, None, None),
    guard_conditions=(
        None,
        "PyCFunction_GET_FLAGS ( callable_o ) != METH_O",
        "total_args != 1",
        "_Py_ReachedRecursionLimit ( tstate )",
    ),
    guard_semantic_kinds=(
        "exact-cfunction",
        "cfunction-flags-match",
        "call-total-arity",
        "recursion-limit",
    ),
    guard_exit_kinds=("EXIT_IF",) * 4,
    guard_offsets=((2, 1), (2, 1), (2, 1), ()),
    guard_physical_offsets=(
        ("oparg + 1", "oparg"),
        ("oparg + 1", "oparg"),
        ("oparg + 1", "oparg"),
        (),
    ),
    action_input_arity=3,
    action_output_arity=3,
    action_features=(
        "call-method-descriptor-leave-recursion",
        "call-builtin-o-function-load",
        "call-builtin-o-trampoline",
        "call-general-binding-error",
    ),
    runtime_effects=(
        ("ERROR_NO_POP", "python_exception"),
        ("ERROR_IF", "python_exception"),
    ),
    part_protocol=(
        "callable-record+two-cache-skips+exact-cfunction-flags-arity-and-"
        "recursion-guards+trampoline+two-pop-cleanup+periodic-check"
    ),
    exit_protocol=tuple(
        ("guard", "EXIT_IF", "specialization_guard") for _ in range(4)
    ),
)


CALL_BUILTIN = renderer_terminal_by_id('call.exact-cfunction-fastcall.v1').materialize_renderer_witness()


CALL_BUILTIN_EXTRACTION_ADAPTERS = (CALL_BUILTIN,)


def resolve_call_builtin_variant(
    template: ExtractionAdapterSpec, rule: NormalizedRule
) -> CallBuiltinVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.call_builtin_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_call_builtin(
    template: ExtractionAdapterSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != "CALL" or rule.deopt_target != "CALL":
        return False, "family/deopt target differs from CALL"
    if rule.generic_operation not in template.operations:
        return False, "generic exact-C-function call evidence is missing"
    variant = resolve_call_builtin_variant(template, rule)
    if variant is None:
        return False, "builtin calling-convention variant is missing"
    if (
        rule.construction_kind != variant.construction_kind
        or rule.construction_installation_invariant
        != variant.installation_invariant
        or rule.construction_producer_consumer_protocol != variant.cache_protocol
        or rule.construction_stability_protocol != variant.stability_protocol
        or rule.construction_execution_protocol != variant.execution_protocol
    ):
        return False, "builtin construction protocol changed"
    if (
        rule.action.kind != "uop"
        or rule.action.semantic_boundary != "direct-uop"
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity != variant.action_output_arity
        or rule.action.semantic_features != variant.action_features
    ):
        return False, "builtin direct-call action changed"
    if tuple(guard.predicate for guard in rule.guards) != variant.guard_predicates:
        return False, "builtin guard predicates changed"
    if tuple(guard.condition for guard in rule.guards) != variant.guard_conditions:
        return False, "builtin guard conditions changed"
    if tuple(guard.semantic_kind for guard in rule.guards) != variant.guard_semantic_kinds:
        return False, "builtin guard semantics changed"
    if tuple(guard.exit_kind for guard in rule.guards) != variant.guard_exit_kinds:
        return False, "builtin guard exits changed"
    if tuple(guard.stack_offsets for guard in rule.guards) != variant.guard_offsets:
        return False, "builtin logical guard offsets changed"
    if tuple(guard.physical_offsets for guard in rule.guards) != variant.guard_physical_offsets:
        return False, "builtin physical guard offsets changed"
    expected_parts = (
        BUILTIN_O_EXPECTED_PARTS
        if variant.variant_id == "builtin-o"
        else (
            CONSUMING_EXPECTED_PARTS
            if variant.variant_id.endswith("-consuming")
            else RETAINED_EXPECTED_PARTS
        )
    )
    if rule.parts != expected_parts:
        return False, "builtin stack/action part protocol changed"
    if tuple(
        (item.role, item.exit_kind, item.classification) for item in rule.exits
    ) != variant.exit_protocol:
        return False, "builtin exit protocol changed"
    if tuple(
        (effect.primitive, effect.classification)
        for effect in rule.runtime_effects
    ) != variant.runtime_effects:
        return False, "builtin exception effects changed"
    return True, "matched"
