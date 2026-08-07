from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import TEMPLATE_SCHEMA_VERSION, TemplateSpec, UnicodeAddVariantSpec


def _slot(*, peek: bool = False, used: bool = True) -> NormalizedSlot:
    return NormalizedSlot("", peek, used)


def _uop(
    role: str,
    inputs: tuple[NormalizedSlot, ...] = (),
    outputs: tuple[NormalizedSlot, ...] = (),
    annotations: tuple[str, ...] = (),
) -> NormalizedPart:
    return NormalizedPart("uop", role, annotations, inputs, outputs, (), None)


_PEEK_ONE = (_slot(peek=True),)
_PEEK_TWO = (_slot(peek=True), _slot(peek=True, used=False))
_ACTION_INPUTS = (_slot(), _slot())
_PLAIN_PARTS = (
    _uop("guard:0", _PEEK_ONE, _PEEK_ONE),
    _uop("guard:1", _PEEK_TWO, _PEEK_TWO),
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 5),
    _uop("action", _ACTION_INPUTS, (_slot(), _slot(), _slot()), ("pure",)),
    _uop("cleanup-pop", (_slot(),), ()),
    _uop("cleanup-pop", (_slot(),), ()),
)
_PLAIN_CONSUMING_PARTS = (
    _uop("guard:0", _PEEK_ONE, _PEEK_ONE),
    _uop("guard:1", _PEEK_TWO, _PEEK_TWO),
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 5),
    _uop("action", _ACTION_INPUTS, (_slot(),), ("pure",)),
)
_INPLACE_PARTS = (
    _uop("guard:0", _PEEK_ONE, _PEEK_ONE),
    _uop("guard:1", _PEEK_TWO, _PEEK_TWO),
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 5),
    _uop("action", _ACTION_INPUTS, (_slot(),)),
)
_INPLACE_CONSUMING_PARTS = (
    _uop("guard:0", _PEEK_ONE, _PEEK_ONE),
    _uop("guard:1", _PEEK_TWO, _PEEK_TWO),
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 5),
    _uop("action", _ACTION_INPUTS, ()),
)


UNICODE_ADD_PLAIN = UnicodeAddVariantSpec(
    variant_id="exact-string-concat-value",
    rocq_kind="UnicodeAddPlain",
    construction_kind="unicode-add-construction",
    installation_invariant="same-type+exact-left+no-store-alias",
    producer_consumer_protocol="generic-add-sequence-concat+direct-unicode-concat",
    stability_protocol="runtime-exact-string-operands",
    execution_protocol="one-step-result+python-exception+inputs-dead",
    generic_operation="unicode-add-value-observation",
    guard_predicates=("PyUnicode_CheckExact", "PyUnicode_CheckExact"),
    guard_conditions=(None, None),
    guard_semantic_kinds=("exact-string", "exact-string"),
    guard_exit_kinds=("EXIT_IF", "EXIT_IF"),
    guard_offsets=((0,), (1,)),
    guard_physical_offsets=(("0",), ("1",)),
    action_input_arity=2,
    action_output_arity=3,
    action_features=(
        "unicode-add-exact-left-assert",
        "unicode-add-exact-right-assert",
        "unicode-add-concat-helper",
        "unicode-add-inputs-dead",
    ),
    runtime_effects=(("action", "ERROR_NO_POP", "python_exception"),),
    part_protocol="two-exact-string-guards+cache-skip+concat+two-pop",
    exit_protocol=(
        ("guard", "EXIT_IF", "specialization_guard"),
        ("guard", "EXIT_IF", "specialization_guard"),
    ),
)


UNICODE_ADD_INPLACE = UnicodeAddVariantSpec(
    variant_id="exact-string-inplace-store-observation",
    rocq_kind="UnicodeAddInplace",
    construction_kind="unicode-add-construction",
    installation_invariant="same-type+exact-left+next-store-fast-alias",
    producer_consumer_protocol="generic-inplace-sequence-concat+append+certified-store",
    stability_protocol="runtime-exact-string-operands+target-local-alias",
    execution_protocol="two-instruction-local-value-observation+python-exception",
    generic_operation="unicode-inplace-add-store-observation",
    guard_predicates=("PyUnicode_CheckExact", "PyUnicode_CheckExact", None),
    guard_conditions=(
        None,
        None,
        "PyStackRef_AsPyObjectBorrow ( * target_local ) != left_o",
    ),
    guard_semantic_kinds=(
        "exact-string",
        "exact-string",
        "target-local-aliases-left",
    ),
    guard_exit_kinds=("EXIT_IF", "EXIT_IF", "EXIT_IF"),
    guard_offsets=((0,), (1,), (1, 0)),
    guard_physical_offsets=(("0",), ("1",), ("1", "0")),
    action_input_arity=2,
    action_output_arity=1,
    action_features=(
        "close-input",
        "unicode-add-exact-left-assert",
        "unicode-add-exact-right-assert",
        "unicode-add-next-store-fast",
        "unicode-add-target-local",
        "unicode-add-target-alias-guard",
        "unicode-add-close-left-before-append",
        "unicode-add-append-helper",
        "unicode-add-clear-target-local",
    ),
    runtime_effects=(("action", "ERROR_IF", "python_exception"),),
    part_protocol="two-exact-string-guards+cache-skip+alias-guarded-append",
    exit_protocol=(
        ("guard", "EXIT_IF", "specialization_guard"),
        ("guard", "EXIT_IF", "specialization_guard"),
        ("action", "EXIT_IF", "specialization_guard"),
    ),
)


UNICODE_ADD_PLAIN_CONSUMING = UnicodeAddVariantSpec(
    variant_id="exact-string-concat-value-consuming",
    rocq_kind="UnicodeAddPlain",
    construction_kind="unicode-add-construction",
    installation_invariant="same-type+exact-left+no-store-alias",
    producer_consumer_protocol="generic-add-sequence-concat+direct-unicode-concat",
    stability_protocol="runtime-exact-string-operands",
    execution_protocol="one-step-consuming-result+python-exception+inputs-dead",
    generic_operation="unicode-add-value-observation",
    guard_predicates=("PyUnicode_CheckExact", "PyUnicode_CheckExact"),
    guard_conditions=(None, None),
    guard_semantic_kinds=("exact-string", "exact-string"),
    guard_exit_kinds=("EXIT_IF", "EXIT_IF"),
    guard_offsets=((0,), (1,)),
    guard_physical_offsets=(("0",), ("1",)),
    action_input_arity=2,
    action_output_arity=1,
    action_features=(
        "close-input",
        "unicode-add-exact-left-assert",
        "unicode-add-exact-right-assert",
        "unicode-add-concat-helper",
        "unicode-add-inputs-dead",
    ),
    runtime_effects=(("action", "ERROR_IF", "python_exception"),),
    part_protocol="two-exact-string-guards+cache-skip+consuming-concat",
    exit_protocol=(
        ("guard", "EXIT_IF", "specialization_guard"),
        ("guard", "EXIT_IF", "specialization_guard"),
    ),
)


UNICODE_ADD_INPLACE_CONSUMING = UnicodeAddVariantSpec(
    variant_id="exact-string-inplace-store-observation-consuming",
    rocq_kind="UnicodeAddInplace",
    construction_kind="unicode-add-construction",
    installation_invariant="same-type+exact-left+next-store-fast-alias",
    producer_consumer_protocol="generic-inplace-sequence-concat+append+certified-store",
    stability_protocol="runtime-exact-string-operands+target-local-alias",
    execution_protocol="two-instruction-consuming-local-value-observation+python-exception",
    generic_operation="unicode-inplace-add-store-observation",
    guard_predicates=("PyUnicode_CheckExact", "PyUnicode_CheckExact", None),
    guard_conditions=(
        None,
        None,
        "PyStackRef_AsPyObjectBorrow ( * target_local ) != left_o",
    ),
    guard_semantic_kinds=(
        "exact-string",
        "exact-string",
        "target-local-aliases-left",
    ),
    guard_exit_kinds=("EXIT_IF", "EXIT_IF", "DEOPT_IF"),
    guard_offsets=((0,), (1,), (1, 0)),
    guard_physical_offsets=(("0",), ("1",), ("1", "0")),
    action_input_arity=2,
    action_output_arity=0,
    action_features=UNICODE_ADD_INPLACE.action_features,
    runtime_effects=(("action", "ERROR_IF", "python_exception"),),
    part_protocol="two-exact-string-guards+cache-skip+consuming-alias-guarded-append",
    exit_protocol=(
        ("guard", "EXIT_IF", "specialization_guard"),
        ("guard", "EXIT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "specialization_guard"),
    ),
)


EXACT_UNICODE_ADD = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="binary.unicode-add-exact.v1",
    family="BINARY_OP",
    value_domain="exact-string-value+alias-visible-local+python-exception",
    semantic_boundary="direct-uop",
    action_kind="uop",
    guard_predicate="$exact-string-and-observation-guard",
    operations=(
        "unicode-add-value-observation",
        "unicode-inplace-add-store-observation",
    ),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="unicode-add-exact",
    specificity=230,
    requires_installation_evidence=True,
    unicode_add_variants=(
        UNICODE_ADD_PLAIN,
        UNICODE_ADD_INPLACE,
        UNICODE_ADD_PLAIN_CONSUMING,
        UNICODE_ADD_INPLACE_CONSUMING,
    ),
)


UNICODE_ADD_TEMPLATES = (EXACT_UNICODE_ADD,)


def resolve_unicode_add_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> UnicodeAddVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.unicode_add_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_unicode_add(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != "BINARY_OP" or rule.deopt_target != "BINARY_OP":
        return False, "family/deopt target differs from BINARY_OP"
    variant = resolve_unicode_add_variant(template, rule)
    if variant is None:
        return False, "unicode-add construction variant is missing"
    if rule.generic_operation != variant.generic_operation:
        return False, "unicode-add generic observation changed"
    if (
        rule.construction_kind != variant.construction_kind
        or rule.construction_installation_invariant != variant.installation_invariant
        or rule.construction_producer_consumer_protocol
        != variant.producer_consumer_protocol
        or rule.construction_stability_protocol != variant.stability_protocol
        or rule.construction_execution_protocol != variant.execution_protocol
    ):
        return False, "unicode-add construction protocol changed"
    if (
        rule.action.kind != "uop"
        or rule.action.semantic_boundary != "direct-uop"
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity != variant.action_output_arity
        or rule.action.semantic_features != variant.action_features
    ):
        return False, "unicode-add action semantics changed"
    if tuple(g.predicate for g in rule.guards) != variant.guard_predicates:
        return False, "unicode-add guard predicate changed"
    if tuple(g.condition for g in rule.guards) != variant.guard_conditions:
        return False, "unicode-add guard condition changed"
    if tuple(g.semantic_kind for g in rule.guards) != variant.guard_semantic_kinds:
        return False, "unicode-add guard semantics changed"
    if tuple(g.exit_kind for g in rule.guards) != variant.guard_exit_kinds:
        return False, "unicode-add guard exit changed"
    if tuple(g.stack_offsets for g in rule.guards) != variant.guard_offsets:
        return False, "unicode-add logical guard offset changed"
    if tuple(g.physical_offsets for g in rule.guards) != variant.guard_physical_offsets:
        return False, "unicode-add physical guard offset changed"
    expected_parts = {
        UNICODE_ADD_PLAIN.variant_id: _PLAIN_PARTS,
        UNICODE_ADD_INPLACE.variant_id: _INPLACE_PARTS,
        UNICODE_ADD_PLAIN_CONSUMING.variant_id: _PLAIN_CONSUMING_PARTS,
        UNICODE_ADD_INPLACE_CONSUMING.variant_id: _INPLACE_CONSUMING_PARTS,
    }[variant.variant_id]
    if rule.parts != expected_parts:
        return False, "unicode-add stack/cleanup protocol changed"
    if tuple(
        (effect.role, effect.primitive, effect.classification)
        for effect in rule.runtime_effects
    ) != variant.runtime_effects:
        return False, "unicode-add exception effect changed"
    if tuple(
        (exit_condition.role, exit_condition.exit_kind, exit_condition.classification)
        for exit_condition in rule.exits
    ) != variant.exit_protocol:
        return False, "unicode-add exit protocol changed"
    return True, "matched"
