from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import (
    StoreSubscrVariantSpec,
    TEMPLATE_SCHEMA_VERSION,
    TemplateSpec,
)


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


_ONE_PEEK = (_slot(peek=True),)
_TWO_PEEK_SECOND_UNUSED = (_slot(peek=True), _slot(peek=True, used=False))
_THREE_PEEK_MIDDLE_USED = (
    _slot(peek=True, used=False),
    _slot(peek=True),
    _slot(peek=True, used=False),
)
_THREE_USED = (_slot(), _slot(), _slot())


STORE_LIST = StoreSubscrVariantSpec(
    variant_id="exact-list-compact-index-mutation",
    rocq_kind="StoreListInt",
    construction_kind="store-subscr-construction",
    installation_invariant="exact-list+exact-int+nonnegative-compact-in-bounds-selector",
    producer_consumer_protocol="generic-pyobject-setitem+direct-list-slot-replacement",
    stability_protocol="runtime-exact-list+compact-int+lock+bounds-revalidation",
    execution_protocol="alias-visible-atomic-list-update+old-value-release",
    guard_predicates=(
        "_PyLong_CheckExactAndCompact",
        "PyList_CheckExact",
        "LOCK_OBJECT",
        None,
    ),
    guard_conditions=(None, None, None, "index < 0 || index >= len"),
    guard_semantic_kinds=(
        "exact-compact-int",
        "exact-list",
        "object-lock",
        "list-assignment-index-in-bounds",
    ),
    guard_exit_kinds=("EXIT_IF", "EXIT_IF", "DEOPT_IF", "DEOPT_IF"),
    guard_offsets=((0,), (1,), (2, 1, 0), (2, 1, 0)),
    guard_physical_offsets=(("0",), ("1",), ("2", "1", "0"), ("2", "1", "0")),
    action_input_arity=3,
    action_output_arity=2,
    action_features=(
        "list-size",
        "compact-long-value",
        "list-get-item",
        "list-items",
        "object-lock",
        "object-unlock",
        "store-subscr-list-index-normalization",
        "store-subscr-list-atomic-replacement",
        "store-subscr-inputs-dead",
        "store-subscr-list-old-value-release",
    ),
    runtime_effects=(),
    part_protocol="compact-int-guard+exact-list-guard+cache-skip+mutation+two-pop",
    exit_protocol=(
        ("guard", "EXIT_IF", "specialization_guard"),
        ("guard", "EXIT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "specialization_guard"),
    ),
)

STORE_DICT = StoreSubscrVariantSpec(
    variant_id="native-dict-store-slot-mutation",
    rocq_kind="StoreDict",
    construction_kind="store-subscr-construction",
    installation_invariant="mapping-slot-present+native-dict-store-selector",
    producer_consumer_protocol="generic-pyobject-setitem+native-dict-take2",
    stability_protocol="runtime-mapping-slot+native-store-slot-revalidation",
    execution_protocol="alias-visible-dict-update+preserved-python-exception",
    guard_predicates=("Py_TYPE", None),
    guard_conditions=(
        None,
        "Py_TYPE ( o ) -> tp_as_mapping -> mp_ass_subscript != _PyDict_StoreSubscript",
    ),
    guard_semantic_kinds=("mapping-slot-present", "native-dict-store-slot"),
    guard_exit_kinds=("DEOPT_IF", "DEOPT_IF"),
    guard_offsets=((1,), (1,)),
    guard_physical_offsets=(("1",), ("1",)),
    action_input_arity=3,
    action_output_arity=1,
    action_features=(
        "close-input",
        "store-subscr-dict-slot-assert",
        "store-subscr-dict-take2",
        "store-subscr-dict-error-preserved",
    ),
    runtime_effects=(("action", "ERROR_IF", "python_exception"),),
    part_protocol="record-type+native-store-guard+cache-skip+mutation+one-pop",
    exit_protocol=(
        ("guard", "DEOPT_IF", "specialization_guard"),
        ("guard", "DEOPT_IF", "specialization_guard"),
    ),
)


_PARTS = {
    STORE_LIST.variant_id: (
        _uop("guard:0", (), _ONE_PEEK, _ONE_PEEK),
        _uop("guard:1", (), _TWO_PEEK_SECOND_UNUSED, _TWO_PEEK_SECOND_UNUSED),
        _skip(),
        _uop("action", (), _THREE_USED, (_slot(), _slot())),
        _uop("cleanup-pop", (), (_slot(),), ()),
        _uop("cleanup-pop", (), (_slot(),), ()),
    ),
    STORE_DICT.variant_id: (
        _uop("auxiliary", ("tier2",), _TWO_PEEK_SECOND_UNUSED, _TWO_PEEK_SECOND_UNUSED),
        _uop("guard:1", (), _THREE_PEEK_MIDDLE_USED, _THREE_PEEK_MIDDLE_USED),
        _skip(),
        _uop("action", (), _THREE_USED, (_slot(),)),
        _uop("cleanup-pop", (), (_slot(),), ()),
    ),
}


STORE_SUBSCR_MUTATION = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="mutation.store-subscr-direct.v1",
    family="STORE_SUBSCR",
    value_domain="alias-visible-container-mutation",
    semantic_boundary="direct-uop",
    action_kind="uop",
    guard_predicate="$store-subscr-route",
    operations=("alias-visible-item-assignment",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="store-subscr-direct-mutation",
    specificity=220,
    requires_installation_evidence=True,
    store_subscr_variants=(STORE_LIST, STORE_DICT),
)

STORE_SUBSCR_TEMPLATES = (STORE_SUBSCR_MUTATION,)


def resolve_store_subscr_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> StoreSubscrVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.store_subscr_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_store_subscr(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != "STORE_SUBSCR" or rule.deopt_target != "STORE_SUBSCR":
        return False, "family/deopt target differs from STORE_SUBSCR"
    if rule.generic_operation not in template.operations:
        return False, "generic alias-visible assignment evidence is missing"
    variant = resolve_store_subscr_variant(template, rule)
    if variant is None:
        return False, "STORE_SUBSCR construction variant is missing"
    if (
        rule.construction_kind != variant.construction_kind
        or rule.construction_installation_invariant != variant.installation_invariant
        or rule.construction_producer_consumer_protocol != variant.producer_consumer_protocol
        or rule.construction_stability_protocol != variant.stability_protocol
        or rule.construction_execution_protocol != variant.execution_protocol
    ):
        return False, "STORE_SUBSCR construction protocol changed"
    if (
        rule.action.kind != "uop"
        or rule.action.semantic_boundary != "direct-uop"
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity != variant.action_output_arity
        or rule.action.semantic_features != variant.action_features
    ):
        return False, "STORE_SUBSCR mutation action changed"
    if tuple(g.predicate for g in rule.guards) != variant.guard_predicates:
        return False, "STORE_SUBSCR guard predicates changed"
    if tuple(g.condition for g in rule.guards) != variant.guard_conditions:
        return False, "STORE_SUBSCR guard conditions changed"
    if tuple(g.semantic_kind for g in rule.guards) != variant.guard_semantic_kinds:
        return False, "STORE_SUBSCR guard semantics changed"
    if tuple(g.exit_kind for g in rule.guards) != variant.guard_exit_kinds:
        return False, "STORE_SUBSCR guard exits changed"
    if tuple(g.stack_offsets for g in rule.guards) != variant.guard_offsets:
        return False, "STORE_SUBSCR logical offsets changed"
    if tuple(g.physical_offsets for g in rule.guards) != variant.guard_physical_offsets:
        return False, "STORE_SUBSCR physical offsets changed"
    if rule.parts != _PARTS[variant.variant_id]:
        return False, "STORE_SUBSCR stack/mutation part protocol changed"
    if tuple((e.role, e.exit_kind, e.classification) for e in rule.exits) != variant.exit_protocol:
        return False, "STORE_SUBSCR exit protocol changed"
    if tuple((e.role, e.primitive, e.classification) for e in rule.runtime_effects) != variant.runtime_effects:
        return False, "STORE_SUBSCR exception effect changed"
    return True, "matched"
