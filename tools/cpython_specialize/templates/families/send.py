from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import SendVariantSpec, TEMPLATE_SCHEMA_VERSION, TemplateSpec


def _slot(*, peek: bool = False, used: bool = True) -> NormalizedSlot:
    return NormalizedSlot("", peek, used)


def _skip() -> NormalizedPart:
    return NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1)


def _uop(
    role: str,
    annotations: tuple[str, ...] = (),
    inputs: tuple[NormalizedSlot, ...] = (),
    outputs: tuple[NormalizedSlot, ...] = (),
) -> NormalizedPart:
    return NormalizedPart("uop", role, annotations, inputs, outputs, (), None)


_THREE_PEEK = (_slot(peek=True), _slot(peek=True, used=False), _slot(peek=True, used=False))
_GEN_FRAME_INPUTS = (_slot(peek=True), _slot(peek=True, used=False), _slot())
_ONE_PEEK = (_slot(peek=True),)
_TWO_PEEK = (_slot(peek=True), _slot(peek=True, used=False))
_THREE_USED_PEEK = (_slot(peek=True), _slot(peek=True), _slot())
_THREE_USED = (_slot(), _slot(), _slot())


SEND_GEN = SendVariantSpec(
    variant_id="generator-frame-entry",
    rocq_kind="SendGen",
    construction_kind="ordered-send-construction",
    installation_invariant="exact-generator-or-coroutine-first-selector",
    producer_consumer_protocol="generic-send-generator-first+inlined-frame-dispatch",
    stability_protocol="runtime-no-pep523+exact-generator-or-coroutine+execution-claim",
    execution_protocol="generator-frame-push+exception-state-link+return-offset+recursion-accounting",
    guard_predicates=(None, None, "gen_try_set_executing"),
    guard_conditions=(
        "IS_PEP523_HOOKED ( tstate )",
        "Py_TYPE ( gen ) != & PyGen_Type && Py_TYPE ( gen ) != & PyCoro_Type",
        None,
    ),
    guard_semantic_kinds=(
        "no-pep523-hook",
        "exact-generator-or-coroutine",
        "generator-execution-claim",
    ),
    guard_exit_kinds=("DEOPT_IF", "EXIT_IF", "EXIT_IF"),
    guard_offsets=((), (2, 0), (2, 0)),
    guard_physical_offsets=((), ("2", "0"), ("2", "0")),
    action_kind="macro",
    action_input_arity=3,
    action_output_arity=0,
    action_features=(
        "frame-sync-stack",
        "frame-switch-current",
        "send-generator-frame",
        "send-generator-exc-state",
        "send-return-offset",
        "send-recursion-decrement",
    ),
    runtime_effects=(),
    part_protocol="cache-skip+record+pep523-guard+generator-frame+frame-push",
    exit_protocol=(("guard", "DEOPT_IF", "specialization_guard"),)
    + (("guard", "EXIT_IF", "specialization_guard"),) * 2,
)

SEND_VIRTUAL = SendVariantSpec(
    variant_id="virtual-indexed-send",
    rocq_kind="SendVirtual",
    construction_kind="ordered-send-construction",
    installation_invariant="generator-selector-false+iteritem-slot-present",
    producer_consumer_protocol="tagged-get-iter-marker+generic-virtual-before-pyiter-send",
    stability_protocol="runtime-none-value+non-null-tagged-index+type-slot-stability",
    execution_protocol="iteritem-index-step+tagged-index-update+return-or-oparg-transfer",
    guard_predicates=("PyStackRef_IsNone", None),
    guard_conditions=(None, "PyStackRef_IsNull ( nos )"),
    guard_semantic_kinds=("none-singleton", "non-null-send-marker"),
    guard_exit_kinds=("EXIT_IF", "EXIT_IF"),
    guard_offsets=((0,), (1,)),
    guard_physical_offsets=(("0",), ("1",)),
    action_kind="uop",
    action_input_arity=3,
    action_output_arity=3,
    action_features=(
        "send-virtual-iteritem",
        "send-tagged-index-update",
        "send-oparg-branch",
    ),
    runtime_effects=(("action", "ERROR_NO_POP", "python_exception"),),
    part_protocol="cache-skip+none-and-marker-guards+virtual-indexed-action",
    exit_protocol=(("guard", "EXIT_IF", "specialization_guard"),) * 2,
)

SEND_ASYNC = SendVariantSpec(
    variant_id="async-generator-asend",
    rocq_kind="SendAsyncGen",
    construction_kind="ordered-send-construction",
    installation_invariant="generator-selector-false+iteritem-slot-absent+exact-async-asend",
    producer_consumer_protocol="await-null-marker+generic-pyiter-send-fallback",
    stability_protocol="runtime-exact-async-asend+null-marker-protocol+type-stability",
    execution_protocol="async-send-helper+marker-forward+return-or-oparg-transfer",
    guard_predicates=("PyAsyncGenASend_CheckExact",),
    guard_conditions=(None,),
    guard_semantic_kinds=("exact-async-generator-asend",),
    guard_exit_kinds=("EXIT_IF",),
    guard_offsets=((2,),),
    guard_physical_offsets=(("2",),),
    action_kind="uop",
    action_input_arity=3,
    action_output_arity=3,
    action_features=(
        "send-async-helper",
        "send-async-marker-forward",
        "send-oparg-branch",
        "close-input",
    ),
    runtime_effects=(("action", "ERROR_NO_POP", "python_exception"),),
    part_protocol="cache-skip+exact-async-guard+async-send-action",
    exit_protocol=(("guard", "EXIT_IF", "specialization_guard"),),
)


_PARTS = {
    SEND_GEN.variant_id: (
        _skip(),
        _uop("auxiliary", ("tier2",), _THREE_PEEK, _THREE_PEEK),
        _uop("guard:"),
        _uop("guard:2,0", (), _GEN_FRAME_INPUTS, _GEN_FRAME_INPUTS),
        _uop("cleanup-pop", (), (_slot(),), ()),
    ),
    SEND_VIRTUAL.variant_id: (
        _skip(),
        _uop("guard:0", (), _ONE_PEEK, _ONE_PEEK),
        _uop("guard:1", (), _TWO_PEEK, _TWO_PEEK),
        _uop("action", ("replaced",), _THREE_USED_PEEK, _THREE_USED_PEEK),
    ),
    SEND_ASYNC.variant_id: (
        _skip(),
        _uop("guard:2", (), _THREE_PEEK, _THREE_PEEK),
        _uop("action", ("replaced",), _THREE_USED, _THREE_USED),
    ),
}


ORDERED_SEND = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="send.ordered-dispatch.v1",
    family="SEND",
    value_domain="send-stack-and-resumption-state",
    semantic_boundary="$direct-or-expanded",
    action_kind="$direct-or-expanded",
    guard_predicate="$ordered-send-route",
    operations=("ordered-send-dispatch",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="send-ordered-dispatch",
    specificity=210,
    requires_installation_evidence=True,
    send_variants=(SEND_GEN, SEND_VIRTUAL, SEND_ASYNC),
)

SEND_TEMPLATES = (ORDERED_SEND,)


def resolve_send_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> SendVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.send_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_send(template: TemplateSpec, rule: NormalizedRule) -> tuple[bool, str]:
    if rule.family != "SEND" or rule.deopt_target != "SEND":
        return False, "family/deopt target differs from SEND"
    if rule.generic_operation not in template.operations:
        return False, "generic SEND dispatch evidence is missing"
    variant = resolve_send_variant(template, rule)
    if variant is None:
        return False, "SEND construction variant is missing"
    if (
        rule.construction_kind != variant.construction_kind
        or rule.construction_installation_invariant != variant.installation_invariant
        or rule.construction_producer_consumer_protocol != variant.producer_consumer_protocol
        or rule.construction_stability_protocol != variant.stability_protocol
        or rule.construction_execution_protocol != variant.execution_protocol
    ):
        return False, "SEND construction protocol changed"
    if (
        rule.action.kind != variant.action_kind
        or rule.action.semantic_boundary
        != ("expanded-macro" if variant.action_kind == "macro" else "direct-uop")
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity != variant.action_output_arity
        or rule.action.semantic_features != variant.action_features
    ):
        return False, "SEND action/control effects changed"
    if tuple(g.predicate for g in rule.guards) != variant.guard_predicates:
        return False, "SEND guard predicates changed"
    if tuple(g.condition for g in rule.guards) != variant.guard_conditions:
        return False, "SEND guard conditions changed"
    if tuple(g.semantic_kind for g in rule.guards) != variant.guard_semantic_kinds:
        return False, "SEND guard semantics changed"
    if tuple(g.exit_kind for g in rule.guards) != variant.guard_exit_kinds:
        return False, "SEND guard exits changed"
    if tuple(g.stack_offsets for g in rule.guards) != variant.guard_offsets:
        return False, "SEND logical guard offsets changed"
    if tuple(g.physical_offsets for g in rule.guards) != variant.guard_physical_offsets:
        return False, "SEND physical guard offsets changed"
    if rule.parts != _PARTS[variant.variant_id]:
        return False, "SEND stack/control part protocol changed"
    if tuple((e.role, e.exit_kind, e.classification) for e in rule.exits) != variant.exit_protocol:
        return False, "SEND exit protocol changed"
    if tuple((e.role, e.primitive, e.classification) for e in rule.runtime_effects) != variant.runtime_effects:
        return False, "SEND exception effect changed"
    return True, "matched"
