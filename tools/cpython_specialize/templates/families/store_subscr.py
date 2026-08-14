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
    installation_invariant="exact-list+exact-compact-int+normalized-in-bounds-selector",
    producer_consumer_protocol="generic-item-assignment+direct-list-slot-replacement",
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
    installation_invariant="mapping-assignment-slot+native-dict-store-selector",
    producer_consumer_protocol="generic-item-assignment+native-dict-owned-input-mutation",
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
    features = set(rule.action.semantic_features)
    if variant.variant_id == STORE_LIST.variant_id:
        required_features = {
            "list-size", "list-get-item", "list-items", "object-lock",
            "object-unlock", "store-subscr-list-atomic-replacement",
            "store-subscr-list-old-value-release",
        }
        signed_selector = {
            "compact-long-value",
            "store-subscr-list-index-normalization",
        }
        nonnegative_selector = {"compact-long-digit-zero"}
        selector_ok = (
            signed_selector.issubset(features)
            and not (nonnegative_selector & features)
        ) or (
            nonnegative_selector.issubset(features)
            and not (signed_selector & features)
        )
        allowed_features = (
            required_features
            | signed_selector
            | nonnegative_selector
            | {"store-subscr-inputs-dead", "close-input"}
        )
        ownership_ok = (
            rule.action.output_arity == 2
            and "store-subscr-inputs-dead" in features
            and "close-input" not in features
        ) or (
            rule.action.output_arity == 0
            and "close-input" in features
        )
    else:
        required_features = {"close-input", "store-subscr-dict-take2"}
        selector_ok = True
        allowed_features = required_features | {
            "store-subscr-dict-slot-assert",
            "store-subscr-dict-error-preserved",
        }
        ownership_ok = rule.action.output_arity in {0, 1}
    if (
        rule.action.kind != "uop"
        or rule.action.semantic_boundary != "direct-uop"
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != variant.action_input_arity
        or not required_features.issubset(features)
        or features - allowed_features
        or not selector_ok
        or not ownership_ok
    ):
        return False, "STORE_SUBSCR mutation action changed"
    guard_kinds = tuple(g.semantic_kind for g in rule.guards)
    if variant.variant_id == STORE_LIST.variant_id:
        selector_guards = (
            guard_kinds == (
                "exact-compact-int", "exact-list", "object-lock",
                "list-assignment-index-in-bounds",
            )
            or guard_kinds == (
                "exact-int", "exact-list", "nonnegative-compact-int",
                "object-lock", "list-index-in-bounds",
            )
        )
    else:
        selector_guards = guard_kinds in {
            ("mapping-slot-present", "native-dict-store-slot"),
            ("exact-dict",),
        }
    if not selector_guards:
        return False, "STORE_SUBSCR guard semantics changed"
    if (
        len(rule.exits) != len(rule.guards)
        or any(g.exit_kind not in {"EXIT_IF", "DEOPT_IF"} for g in rule.guards)
        or any(e.classification != "specialization_guard" for e in rule.exits)
        or any(e.role not in {"guard", "action"} for e in rule.exits)
    ):
        return False, "STORE_SUBSCR guard exits changed"
    allowed_offsets = {(0,), (1,), (2, 1, 0)} if variant is STORE_LIST else {(1,)}
    if any(g.stack_offsets not in allowed_offsets for g in rule.guards):
        return False, "STORE_SUBSCR logical offsets changed"
    if any(
        g.physical_offsets != tuple(str(offset) for offset in g.stack_offsets)
        for g in rule.guards
    ):
        return False, "STORE_SUBSCR physical offsets changed"
    skips = tuple(part for part in rule.parts if part.kind == "skip")
    actions = tuple(part for part in rule.parts if part.role == "action")
    cleanups = tuple(part for part in rule.parts if part.role == "cleanup-pop")
    allowed_roles = {
        "inline-cache-skip", "auxiliary", "guard:0", "guard:1",
        "guard:2", "action", "cleanup-pop",
    }
    if (
        len(skips) != 1
        or skips[0].skip_size != 1
        or len(actions) != 1
        or len(actions[0].inputs) != 3
        or len(actions[0].outputs) != rule.action.output_arity
        or len(cleanups) != rule.action.output_arity
        or any(part.role not in allowed_roles for part in rule.parts)
        or rule.parts.index(skips[0]) >= rule.parts.index(actions[0])
    ):
        return False, "STORE_SUBSCR stack/mutation part protocol changed"
    effects = tuple(
        (effect.role, effect.primitive, effect.classification)
        for effect in rule.runtime_effects
    )
    if effects != (() if variant is STORE_LIST else (("action", "ERROR_IF", "python_exception"),)):
        return False, "STORE_SUBSCR exception effect changed"
    return True, "matched"
