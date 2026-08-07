from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import BinaryExtendVariantSpec, TEMPLATE_SCHEMA_VERSION, TemplateSpec


APPROVED_DESCRIPTOR_TABLE_SHA256 = (
    "cde21001d93a24f1dad2293b4b22159a628aae3b39099337f1b388ea40e0c252"
)
APPROVED_GUARD_ONLY_DESCRIPTOR_TABLE_SHA256 = (
    "0367b1d64f20b5804db57700440f4022416a838e9870764f3ceebc540b31046b"
)


def _slot(*, peek: bool = False) -> NormalizedSlot:
    return NormalizedSlot("", peek, True)


def _uop(
    role: str,
    inputs: tuple[NormalizedSlot, ...] = (),
    outputs: tuple[NormalizedSlot, ...] = (),
    caches: tuple[int, ...] = (),
    annotations: tuple[str, ...] = (),
) -> NormalizedPart:
    return NormalizedPart("uop", role, annotations, inputs, outputs, caches, None)


_PEEK_TWO = (_slot(peek=True), _slot(peek=True))
_TWO = (_slot(), _slot())
_THREE = (_slot(), _slot(), _slot())
_PARTS = (
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1),
    _uop("guard:1,0", _PEEK_TWO, _PEEK_TWO, (4,)),
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), -4),
    _uop("action", _TWO, _THREE, (4,)),
    _uop("cleanup-pop", (_slot(),), ()),
    _uop("cleanup-pop", (_slot(),), ()),
)
_CONSUMING_PARTS = (
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1),
    _uop("guard:1,0", _PEEK_TWO, _PEEK_TWO, (4,)),
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), -4),
    _uop("action", _TWO, (_slot(),), (4,), ("pure",)),
)


DESCRIPTOR_DISPATCH = BinaryExtendVariantSpec(
    variant_id="approved-static-descriptor-dispatch",
    rocq_kind="BinaryDescriptorDispatch",
    construction_kind="binary-extend-construction",
    installation_invariant="ordered-oparg+guard-or-exact-types+cache-pointer",
    producer_consumer_protocol="static-descriptor-selection+external-cache/4-read",
    stability_protocol="approved-static-table+runtime-guard-recheck",
    execution_protocol=(
        "descriptor-action+error-no-pop+result-claims+two-input-cleanup"
    ),
    generic_operation="descriptor-dispatched-binary-operation",
    descriptor_table_sha256=APPROVED_DESCRIPTOR_TABLE_SHA256,
    guard_conditions=("! match",),
    guard_semantic_kinds=("descriptor-guard-or-exact-types",),
    guard_exit_kinds=("EXIT_IF",),
    guard_offsets=((1, 0),),
    guard_physical_offsets=(("1", "0"),),
    action_input_arity=2,
    action_output_arity=3,
    action_features=(
        "binary-extend-descriptor-action",
        "binary-extend-result-type-assert",
        "binary-extend-result-unique-assert",
        "binary-extend-left-dead",
        "binary-extend-right-dead",
    ),
    runtime_effects=(("action", "ERROR_NO_POP", "python_exception"),),
    part_protocol="cache-skip+descriptor-guard+rewind+action+two-pop",
    exit_protocol=(("guard", "EXIT_IF", "specialization_guard"),),
)


GUARD_ONLY_CONSUMING_DESCRIPTOR_DISPATCH = BinaryExtendVariantSpec(
    variant_id="approved-static-descriptor-dispatch-guard-only-consuming",
    rocq_kind="BinaryDescriptorDispatch",
    construction_kind="binary-extend-construction",
    installation_invariant="ordered-oparg+guard-only+cache-pointer",
    producer_consumer_protocol="static-descriptor-selection+external-cache/4-read",
    stability_protocol="approved-static-table+runtime-guard-recheck",
    execution_protocol="descriptor-action+consuming-error+no-result-claims",
    generic_operation="descriptor-dispatched-binary-operation",
    descriptor_table_sha256=APPROVED_GUARD_ONLY_DESCRIPTOR_TABLE_SHA256,
    guard_conditions=("! res",),
    guard_semantic_kinds=("descriptor-guard",),
    guard_exit_kinds=("DEOPT_IF",),
    guard_offsets=((1, 0),),
    guard_physical_offsets=(("1", "0"),),
    action_input_arity=2,
    action_output_arity=1,
    action_features=(
        "decref-inputs",
        "binary-extend-descriptor-action",
    ),
    runtime_effects=(("action", "ERROR_IF", "python_exception"),),
    part_protocol="cache-skip+descriptor-guard+rewind+consuming-action",
    exit_protocol=(("guard", "DEOPT_IF", "specialization_guard"),),
)


BINARY_EXTEND = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="binary.descriptor-table-dispatch.v1",
    family="BINARY_OP",
    value_domain="binary-result+python-exception",
    semantic_boundary="direct-uop",
    action_kind="uop",
    guard_predicate="$descriptor-guard-or-exact-types",
    operations=("descriptor-dispatched-binary-operation",),
    helper_by_operation=(),
    required_runtime_effects=(("ERROR_NO_POP", "python_exception"),),
    required_action_exit=None,
    proof_backend="binary-extend-descriptor-dispatch",
    specificity=240,
    requires_installation_evidence=True,
    binary_extend_variants=(
        DESCRIPTOR_DISPATCH,
        GUARD_ONLY_CONSUMING_DESCRIPTOR_DISPATCH,
    ),
)


BINARY_EXTEND_TEMPLATES = (BINARY_EXTEND,)


def resolve_binary_extend_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> BinaryExtendVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.binary_extend_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_binary_extend(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != "BINARY_OP" or rule.deopt_target != "BINARY_OP":
        return False, "family/deopt target differs from BINARY_OP"
    variant = resolve_binary_extend_variant(template, rule)
    if variant is None:
        return False, "binary descriptor construction variant is missing"
    if rule.generic_operation != variant.generic_operation:
        return False, "generic descriptor-dispatch evidence changed"
    if (
        rule.construction_kind != variant.construction_kind
        or rule.construction_installation_invariant != variant.installation_invariant
        or rule.construction_producer_consumer_protocol
        != variant.producer_consumer_protocol
        or rule.construction_stability_protocol != variant.stability_protocol
        or rule.construction_execution_protocol != variant.execution_protocol
        or rule.construction_semantic_digest != variant.descriptor_table_sha256
    ):
        return False, "binary descriptor construction protocol changed"
    if (
        rule.action.kind != "uop"
        or rule.action.semantic_boundary != "direct-uop"
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity != variant.action_output_arity
        or rule.action.semantic_features != variant.action_features
    ):
        return False, "binary descriptor action semantics changed"
    if tuple(g.condition for g in rule.guards) != variant.guard_conditions:
        return False, "binary descriptor guard condition changed"
    if tuple(g.semantic_kind for g in rule.guards) != variant.guard_semantic_kinds:
        return False, "binary descriptor guard semantics changed"
    if tuple(g.exit_kind for g in rule.guards) != variant.guard_exit_kinds:
        return False, "binary descriptor guard exit changed"
    if tuple(g.stack_offsets for g in rule.guards) != variant.guard_offsets:
        return False, "binary descriptor logical guard offset changed"
    if tuple(g.physical_offsets for g in rule.guards) != variant.guard_physical_offsets:
        return False, "binary descriptor physical guard offset changed"
    expected_parts = (
        _PARTS
        if variant.variant_id == DESCRIPTOR_DISPATCH.variant_id
        else _CONSUMING_PARTS
    )
    if rule.parts != expected_parts:
        return False, "binary descriptor cache/stack protocol changed"
    if tuple(
        (effect.role, effect.primitive, effect.classification)
        for effect in rule.runtime_effects
    ) != variant.runtime_effects:
        return False, "binary descriptor exception effect changed"
    if tuple(
        (exit_condition.role, exit_condition.exit_kind, exit_condition.classification)
        for exit_condition in rule.exits
    ) != variant.exit_protocol:
        return False, "binary descriptor exit protocol changed"
    return True, "matched"
