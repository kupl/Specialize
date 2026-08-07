from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import CallAllocInitVariantSpec, TEMPLATE_SCHEMA_VERSION, TemplateSpec


def _slot(
    size: str = "", *, peek: bool = False, used: bool = True
) -> NormalizedSlot:
    return NormalizedSlot(size=size, peek=peek, used=used)


_RECORD = (
    _slot(peek=True),
    _slot(peek=True, used=False),
    _slot("oparg", peek=True, used=False),
)
_OBJECT_GUARD = (
    _slot(peek=True),
    _slot(peek=True),
    _slot("oparg", peek=True, used=False),
)
_PARTS = (
    NormalizedPart("uop", "auxiliary", ("tier2",), _RECORD, _RECORD, (), None),
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1),
    NormalizedPart("uop", "guard:", (), (), (), (), None),
    NormalizedPart(
        "uop", "guard:2,1", (),
        _OBJECT_GUARD, _OBJECT_GUARD, (2,), None,
    ),
    NormalizedPart("uop", "guard:", (), (), (), (), None),
    NormalizedPart(
        "uop", "guard:2,1", (),
        _OBJECT_GUARD, _OBJECT_GUARD, (), None,
    ),
    NormalizedPart(
        "uop", "auxiliary", (),
        (_slot(), _slot(), _slot("oparg")), (_slot(),), (), None,
    ),
    NormalizedPart("uop", "cleanup-pop", (), (_slot(),), (), (), None),
)

_CONSUMING_PARTS = (
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1),
    NormalizedPart("uop", "guard:", (), (), (), (), None),
    NormalizedPart(
        "uop", "guard:2,1", (),
        _OBJECT_GUARD, _OBJECT_GUARD, (2,), None,
    ),
    NormalizedPart(
        "uop", "auxiliary", (),
        (_slot(), _slot(), _slot("oparg")), (_slot(),), (), None,
    ),
    NormalizedPart("uop", "cleanup-pop", (), (_slot(),), (), (), None),
)


CACHED_INIT_FRAME = CallAllocInitVariantSpec(
    variant_id="cached-init-frame-entry",
    rocq_kind="CallAllocAndEnterInit",
    construction_kind="call-alloc-init-construction",
    installation_invariant=(
        "simple-managed-python-class+cached-init-function+type-version"
    ),
    producer_consumer_protocol=(
        "type-init-cache-acquire+func-version-read+init-cleanup-shim"
    ),
    stability_protocol="runtime-type-version+pep523+recursion+stack-space-revalidation",
    execution_protocol=(
        "generic-allocation+python-init-frame+exit-init-check+two-frame-accounting"
    ),
    generic_operation="class-call-with-init-frame-and-cleanup-effects",
    guard_predicates=(
        None,
        "PyStackRef_IsNull",
        "PyType_Check",
        None,
        None,
        "_PyThreadState_HasStackSpace",
    ),
    guard_conditions=(
        "IS_PEP523_HOOKED ( tstate )",
        None,
        None,
        "FT_ATOMIC_LOAD_UINT32_RELAXED ( tp -> tp_version_tag ) != type_version",
        "tstate -> py_recursion_remaining <= 1",
        None,
    ),
    guard_semantic_kinds=(
        "no-pep523-hook",
        "null-self-sentinel",
        "type-object",
        "type-version-match",
        "recursion-budget",
        "stack-space",
    ),
    guard_exit_kinds=(
        "DEOPT_IF", "EXIT_IF", "EXIT_IF", "EXIT_IF", "DEOPT_IF", "EXIT_IF",
    ),
    guard_offsets=((), (2, 1), (2, 1), (2, 1), (), (2, 1)),
    guard_physical_offsets=(
        (),
        ("oparg + 1", "oparg"),
        ("oparg + 1", "oparg"),
        ("oparg + 1", "oparg"),
        (),
        ("oparg + 1", "oparg"),
    ),
    action_input_arity=3,
    action_output_arity=0,
    action_features=(
        "frame-sync-stack",
        "frame-switch-current",
        "call-recursion-decrement",
        "call-load-ip-zero",
        "call-general-frame-init",
        "call-alloc-generic-object",
        "call-init-cache-acquire",
        "call-init-cleanup-shim",
        "call-general-binding-error",
        "new-stackrefs",
        "close-input",
    ),
    runtime_effects=(
        ("guard", "ERROR_NO_POP", "python_exception"),
        ("auxiliary", "ERROR_NO_POP", "python_exception"),
    ),
    part_protocol=(
        "callable-record+cache-skip+pep523-object-type-version-recursion-and-"
        "stack-space-guards+allocate+init-frame+push-frame"
    ),
    exit_protocol=(
        ("guard", "DEOPT_IF", "specialization_guard"),
        ("guard", "EXIT_IF", "specialization_guard"),
        ("guard", "EXIT_IF", "specialization_guard"),
        ("guard", "EXIT_IF", "specialization_guard"),
        ("guard", "DEOPT_IF", "specialization_guard"),
        ("guard", "EXIT_IF", "specialization_guard"),
    ),
)


CACHED_INIT_FRAME_CONSUMING = CallAllocInitVariantSpec(
    variant_id="cached-init-frame-entry-consuming",
    rocq_kind="CallAllocAndEnterInitConsuming",
    construction_kind="call-alloc-init-construction",
    installation_invariant=(
        "simple-managed-python-class+cached-init-function+type-version"
    ),
    producer_consumer_protocol=(
        "type-init-cache-acquire+func-version-read+init-cleanup-shim"
    ),
    stability_protocol="runtime-type-version+pep523+stack-space-revalidation",
    execution_protocol=(
        "generic-allocation+python-init-frame+exit-init-check+"
        "two-frame-accounting-consuming"
    ),
    generic_operation="class-call-with-init-frame-and-cleanup-effects",
    guard_predicates=(
        None,
        "PyStackRef_IsNull",
        "PyType_Check",
        None,
        "_PyThreadState_HasStackSpace",
    ),
    guard_conditions=(
        "tstate -> interp -> eval_frame",
        None,
        None,
        "FT_ATOMIC_LOAD_UINT32_RELAXED ( tp -> tp_version_tag ) != type_version",
        None,
    ),
    guard_semantic_kinds=(
        "no-pep523-hook",
        "null-self-sentinel",
        "type-object",
        "type-version-match",
        "stack-space",
    ),
    guard_exit_kinds=("DEOPT_IF",) * 5,
    guard_offsets=((), (2, 1), (2, 1), (2, 1), (2, 1)),
    guard_physical_offsets=(
        (),
        ("oparg + 1", "oparg"),
        ("oparg + 1", "oparg"),
        ("oparg + 1", "oparg"),
        ("oparg + 1", "oparg"),
    ),
    action_input_arity=0,
    action_output_arity=0,
    action_features=CACHED_INIT_FRAME.action_features,
    runtime_effects=CACHED_INIT_FRAME.runtime_effects,
    part_protocol=(
        "cache-skip+pep523-inline-object-type-version-and-stack-space-guards+"
        "allocate+consuming-init-frame+push-frame"
    ),
    exit_protocol=(
        ("guard", "DEOPT_IF", "specialization_guard"),
    ) * 5,
)


CALL_ALLOC_INIT = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="call.cached-init-frame-entry.v1",
    family="CALL",
    value_domain="class-call-result+init-frame+exception",
    semantic_boundary="expanded-macro",
    action_kind="macro",
    guard_predicate="$cached-init-frame-entry",
    operations=("class-call-with-init-frame-and-cleanup-effects",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="call-alloc-init-frame-entry",
    specificity=245,
    requires_installation_evidence=True,
    call_alloc_init_variants=(CACHED_INIT_FRAME, CACHED_INIT_FRAME_CONSUMING),
)


CALL_ALLOC_INIT_TEMPLATES = (CALL_ALLOC_INIT,)


def resolve_call_alloc_init_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> CallAllocInitVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.call_alloc_init_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_call_alloc_init(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != "CALL" or rule.deopt_target != "CALL":
        return False, "family/deopt target differs from CALL"
    variant = resolve_call_alloc_init_variant(template, rule)
    if variant is None:
        return False, "cached-init construction variant is missing"
    if rule.generic_operation != variant.generic_operation:
        return False, "generic class-call evidence changed"
    if (
        rule.construction_kind != variant.construction_kind
        or rule.construction_installation_invariant != variant.installation_invariant
        or rule.construction_producer_consumer_protocol
        != variant.producer_consumer_protocol
        or rule.construction_stability_protocol != variant.stability_protocol
        or rule.construction_execution_protocol != variant.execution_protocol
    ):
        return False, "cached-init construction protocol changed"
    if (
        rule.action.kind != "macro"
        or rule.action.semantic_boundary != "expanded-macro"
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity != variant.action_output_arity
        or rule.action.semantic_features != variant.action_features
    ):
        return False, "cached-init frame action changed"
    if tuple(g.predicate for g in rule.guards) != variant.guard_predicates:
        return False, "cached-init guard predicates changed"
    if tuple(g.condition for g in rule.guards) != variant.guard_conditions:
        return False, "cached-init guard conditions changed"
    if tuple(g.semantic_kind for g in rule.guards) != variant.guard_semantic_kinds:
        return False, "cached-init guard semantics changed"
    if tuple(g.exit_kind for g in rule.guards) != variant.guard_exit_kinds:
        return False, "cached-init guard exits changed"
    if tuple(g.stack_offsets for g in rule.guards) != variant.guard_offsets:
        return False, "cached-init logical guard offsets changed"
    if tuple(g.physical_offsets for g in rule.guards) != variant.guard_physical_offsets:
        return False, "cached-init physical guard offsets changed"
    expected_parts = (
        _CONSUMING_PARTS
        if variant.variant_id == CACHED_INIT_FRAME_CONSUMING.variant_id
        else _PARTS
    )
    if rule.parts != expected_parts:
        return False, "cached-init part protocol changed"
    if tuple(
        (effect.role, effect.primitive, effect.classification)
        for effect in rule.runtime_effects
    ) != variant.runtime_effects:
        return False, "cached-init exception effects changed"
    if tuple(
        (exit_.role, exit_.exit_kind, exit_.classification)
        for exit_ in rule.exits
    ) != variant.exit_protocol:
        return False, "cached-init exit protocol changed"
    return True, "matched"
