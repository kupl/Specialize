from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import (
    SubscriptVariantSpec,
    TEMPLATE_SCHEMA_VERSION,
    TemplateSpec,
)


SUBSCRIPT_VARIANTS = (
    SubscriptVariantSpec(
        variant_id="list-int",
        value_domain="exact-list × exact-compact-int",
        model_kind="KListInt",
        guard_predicates=(
            "_PyLong_CheckExactAndCompact",
            "PyList_CheckExact",
            None,
            None,
        ),
        guard_semantic_kinds=(
            "exact-compact-int",
            "exact-list",
            "list-item-null",
            "list-index-in-bounds",
        ),
        guard_exit_kinds=("EXIT_IF",) * 4,
        guard_offsets=((0,), (1,), (1, 0), (1, 0)),
        exit_roles=("guard", "guard", "action", "action"),
        part_protocol="standard-binary",
        action_input_arity=2,
        action_output_arity=3,
        action_features=(
            "list-size",
            "compact-long-value",
            "negative-index-normalization",
            "list-get-item",
            "new-stackrefs",
        ),
        runtime_effects=(),
    ),
    SubscriptVariantSpec(
        variant_id="tuple-int",
        value_domain="exact-tuple × exact-compact-int",
        model_kind="KTupleInt",
        guard_predicates=(
            "_PyLong_CheckExactAndCompact",
            "PyTuple_CheckExact",
            "_PyLong_IsNonNegativeCompact",
            None,
        ),
        guard_semantic_kinds=(
            "exact-compact-int",
            "exact-tuple",
            "nonnegative-compact-int",
            "tuple-index-in-bounds",
        ),
        guard_exit_kinds=("EXIT_IF",) * 4,
        guard_offsets=((0,), (1,), (1, 0), (1, 0)),
        exit_roles=("guard",) * 4,
        part_protocol="extra-bounds-guard",
        action_input_arity=2,
        action_output_arity=3,
        action_features=(
            "compact-long-digit-zero",
            "tuple-get-item",
            "new-stackrefs",
        ),
        runtime_effects=(),
    ),
    SubscriptVariantSpec(
        variant_id="compact-ascii-int",
        value_domain="exact-compact-ascii-string × exact-compact-int",
        model_kind="KStrInt",
        guard_predicates=(
            "_PyLong_CheckExactAndCompact",
            "PyUnicode_CheckExact",
            "PyUnicode_IS_COMPACT_ASCII",
            "_PyLong_IsNonNegativeCompact",
            None,
        ),
        guard_semantic_kinds=(
            "exact-compact-int",
            "exact-string",
            "compact-ascii-string",
            "nonnegative-compact-int",
            "string-index-in-bounds",
        ),
        guard_exit_kinds=("EXIT_IF",) * 5,
        guard_offsets=((0,), (1,), (1,), (1, 0), (1, 0)),
        exit_roles=("guard", "guard", "guard", "action", "action"),
        part_protocol="standard-binary",
        action_input_arity=2,
        action_output_arity=3,
        action_features=(
            "compact-long-digit-zero",
            "unicode-one-byte-data",
            "ascii-singleton-table",
        ),
        runtime_effects=(),
    ),
    SubscriptVariantSpec(
        variant_id="unicode-int",
        value_domain="exact-string × exact-compact-int",
        model_kind="KUstrInt",
        guard_predicates=(
            "_PyLong_CheckExactAndCompact",
            "PyUnicode_CheckExact",
            "_PyLong_IsNonNegativeCompact",
            None,
            None,
        ),
        guard_semantic_kinds=(
            "exact-compact-int",
            "exact-string",
            "nonnegative-compact-int",
            "string-index-in-bounds",
            "ascii-singleton-in-range",
        ),
        guard_exit_kinds=("EXIT_IF",) * 5,
        guard_offsets=((0,), (1,), (1, 0), (1, 0), (1, 0)),
        exit_roles=("guard", "guard", "action", "action", "action"),
        part_protocol="standard-binary",
        action_input_arity=2,
        action_output_arity=3,
        action_features=(
            "compact-long-digit-zero",
            "unicode-read-char",
            "ascii-singleton-table",
        ),
        runtime_effects=(),
    ),
    SubscriptVariantSpec(
        variant_id="native-dict",
        value_domain="native-dict-slot × arbitrary-key",
        model_kind="KDict",
        guard_predicates=("Py_TYPE", None),
        guard_semantic_kinds=(
            "mapping-slot-present",
            "native-dict-subscript-slot",
        ),
        guard_exit_kinds=("DEOPT_IF", "DEOPT_IF"),
        guard_offsets=((1,), (1,)),
        exit_roles=("guard", "guard"),
        part_protocol="mapping-record",
        action_input_arity=2,
        action_output_arity=3,
        action_features=("native-dict-subscript",),
        runtime_effects=(("ERROR_NO_POP", "python_exception"),),
    ),
    SubscriptVariantSpec(
        variant_id="list-slice",
        value_domain="exact-list × slice",
        model_kind="KListSlice",
        guard_predicates=("PySlice_Check", "PyList_CheckExact"),
        guard_semantic_kinds=("slice", "exact-list"),
        guard_exit_kinds=("EXIT_IF", "EXIT_IF"),
        guard_offsets=((0,), (1,)),
        exit_roles=("guard", "guard"),
        part_protocol="standard-binary",
        action_input_arity=2,
        action_output_arity=3,
        action_features=("list-slice-helper",),
        runtime_effects=(("ERROR_NO_POP", "python_exception"),),
    ),
    SubscriptVariantSpec(
        variant_id="list-nonnegative-int-consuming",
        value_domain="exact-list × exact-int with nonnegative compact guard",
        model_kind="KListNonnegativeInt",
        guard_predicates=(
            "PyLong_CheckExact",
            "PyList_CheckExact",
            "_PyLong_IsNonNegativeCompact",
            None,
            None,
        ),
        guard_semantic_kinds=(
            "exact-int",
            "exact-list",
            "nonnegative-compact-int",
            "list-item-null",
            "list-index-in-bounds",
        ),
        guard_exit_kinds=("EXIT_IF", "EXIT_IF", "DEOPT_IF", "DEOPT_IF", "DEOPT_IF"),
        guard_offsets=((0,), (1,), (1, 0), (1, 0), (1, 0)),
        exit_roles=("guard", "guard", "action", "action", "action"),
        part_protocol="consuming-standard-binary",
        action_input_arity=2,
        action_output_arity=1,
        action_features=(
            "list-size",
            "compact-long-digit-zero",
            "list-get-item",
            "new-stackrefs",
            "decref-inputs",
        ),
        runtime_effects=(),
    ),
    SubscriptVariantSpec(
        variant_id="tuple-int-consuming",
        value_domain="exact-tuple × exact-int with nonnegative compact guard",
        model_kind="KTupleInt",
        guard_predicates=(
            "PyLong_CheckExact",
            "PyTuple_CheckExact",
            "_PyLong_IsNonNegativeCompact",
            None,
        ),
        guard_semantic_kinds=(
            "exact-int",
            "exact-tuple",
            "nonnegative-compact-int",
            "tuple-index-in-bounds",
        ),
        guard_exit_kinds=("EXIT_IF", "EXIT_IF", "DEOPT_IF", "DEOPT_IF"),
        guard_offsets=((0,), (1,), (1, 0), (1, 0)),
        exit_roles=("guard", "guard", "action", "action"),
        part_protocol="consuming-standard-binary",
        action_input_arity=2,
        action_output_arity=1,
        action_features=(
            "tuple-size",
            "compact-long-digit-zero",
            "tuple-get-item",
            "new-stackrefs",
            "decref-inputs",
            "close-input",
        ),
        runtime_effects=(),
    ),
    SubscriptVariantSpec(
        variant_id="unicode-int-consuming",
        value_domain="exact-string × exact-int with nonnegative compact guard",
        model_kind="KUnicodeInt",
        guard_predicates=(
            "PyLong_CheckExact",
            "PyUnicode_CheckExact",
            "_PyLong_IsNonNegativeCompact",
            None,
            None,
        ),
        guard_semantic_kinds=(
            "exact-int",
            "exact-string",
            "nonnegative-compact-int",
            "string-index-in-bounds",
            "ascii-singleton-in-range",
        ),
        guard_exit_kinds=("EXIT_IF", "EXIT_IF", "DEOPT_IF", "DEOPT_IF", "DEOPT_IF"),
        guard_offsets=((0,), (1,), (1, 0), (1, 0), (1, 0)),
        exit_roles=("guard", "guard", "action", "action", "action"),
        part_protocol="consuming-standard-binary",
        action_input_arity=2,
        action_output_arity=1,
        action_features=(
            "compact-long-digit-zero",
            "unicode-read-char",
            "ascii-singleton-table",
            "close-input",
        ),
        runtime_effects=(),
    ),
    SubscriptVariantSpec(
        variant_id="exact-dict-consuming",
        value_domain="exact-dict × arbitrary-key",
        model_kind="KExactDict",
        guard_predicates=("PyDict_CheckExact",),
        guard_semantic_kinds=("exact-dict",),
        guard_exit_kinds=("EXIT_IF",),
        guard_offsets=((1,),),
        exit_roles=("guard",),
        part_protocol="consuming-nos-guard",
        action_input_arity=2,
        action_output_arity=1,
        action_features=("dict-get-item-ref", "dict-key-error", "decref-inputs"),
        runtime_effects=(("ERROR_IF", "python_exception"),),
    ),
    SubscriptVariantSpec(
        variant_id="list-slice-consuming",
        value_domain="exact-list × slice",
        model_kind="KListSlice",
        guard_predicates=("PySlice_Check", "PyList_CheckExact"),
        guard_semantic_kinds=("slice", "exact-list"),
        guard_exit_kinds=("EXIT_IF", "EXIT_IF"),
        guard_offsets=((0,), (1,)),
        exit_roles=("guard", "guard"),
        part_protocol="consuming-standard-binary",
        action_input_arity=2,
        action_output_arity=1,
        action_features=("list-slice-helper", "decref-inputs"),
        runtime_effects=(("ERROR_IF", "python_exception"),),
    ),
)


DIRECT_SUBSCRIPT = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="subscript.direct.v1",
    family="BINARY_OP",
    value_domain="subscript-variant",
    semantic_boundary="direct-uop",
    action_kind="uop",
    guard_predicate="$variant",
    operations=("subscript",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="subscript-direct",
    specificity=120,
    requires_installation_evidence=True,
    subscript_variants=SUBSCRIPT_VARIANTS,
)


DIRECT_SUBSCRIPT_TEMPLATES = (DIRECT_SUBSCRIPT,)


def _slot(*, peek: bool, used: bool) -> NormalizedSlot:
    return NormalizedSlot(size="", peek=peek, used=used)


TOS_GUARD = NormalizedPart(
    "uop",
    "guard:0",
    (),
    (_slot(peek=True, used=True),),
    (_slot(peek=True, used=True),),
    (),
    None,
)
NOS_GUARD = NormalizedPart(
    "uop",
    "guard:1",
    (),
    (_slot(peek=True, used=True), _slot(peek=True, used=False)),
    (_slot(peek=True, used=True), _slot(peek=True, used=False)),
    (),
    None,
)
BOUNDS_GUARD = NormalizedPart(
    "uop",
    "guard:1,0",
    (),
    (_slot(peek=True, used=True), _slot(peek=True, used=True)),
    (_slot(peek=True, used=True), _slot(peek=True, used=True)),
    (),
    None,
)
RECORD_NOS_TYPE = NormalizedPart(
    "uop",
    "auxiliary",
    ("tier2",),
    (_slot(peek=True, used=True), _slot(peek=True, used=False)),
    (_slot(peek=True, used=True), _slot(peek=True, used=False)),
    (),
    None,
)
SKIP = NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 5)
ACTION = NormalizedPart(
    "uop",
    "action",
    (),
    (_slot(peek=False, used=True), _slot(peek=False, used=True)),
    (
        _slot(peek=False, used=True),
        _slot(peek=False, used=True),
        _slot(peek=False, used=True),
    ),
    (),
    None,
)
CONSUMING_ACTION = NormalizedPart(
    "uop",
    "action",
    (),
    (_slot(peek=False, used=True), _slot(peek=False, used=True)),
    (_slot(peek=False, used=True),),
    (),
    None,
)
CLEANUP = NormalizedPart(
    "uop",
    "cleanup-pop",
    (),
    (_slot(peek=False, used=True),),
    (),
    (),
    None,
)


def _expected_parts(protocol: str) -> tuple[NormalizedPart, ...]:
    tail = (SKIP, ACTION, CLEANUP, CLEANUP)
    if protocol == "standard-binary":
        return (TOS_GUARD, NOS_GUARD) + tail
    if protocol == "extra-bounds-guard":
        return (TOS_GUARD, NOS_GUARD, BOUNDS_GUARD) + tail
    if protocol == "mapping-record":
        return (RECORD_NOS_TYPE, NOS_GUARD) + tail
    if protocol == "consuming-standard-binary":
        return (TOS_GUARD, NOS_GUARD, SKIP, CONSUMING_ACTION)
    if protocol == "consuming-nos-guard":
        return (NOS_GUARD, SKIP, CONSUMING_ACTION)
    raise ValueError(f"unknown subscript part protocol: {protocol}")


def resolve_subscript_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> SubscriptVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.subscript_variants
        if variant.variant_id == rule.subscript_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_direct_subscript(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != "BINARY_OP" or rule.deopt_target != "BINARY_OP":
        return False, "family/deopt target differs from BINARY_OP"
    if rule.generic_operation != "subscript":
        return False, "generic NB_SUBSCR operation evidence is missing or changed"
    if (
        rule.action.kind != "uop"
        or rule.action.semantic_boundary != "direct-uop"
        or rule.action.helper is not None
        or rule.action.semantic_operation is not None
    ):
        return False, "subscript action is not a direct semantic uop"
    variant = resolve_subscript_variant(template, rule)
    if variant is None:
        return False, "direct subscript installation evidence is missing or unsupported"
    if tuple(guard.predicate for guard in rule.guards) != variant.guard_predicates:
        return False, "subscript guard predicates changed"
    if tuple(guard.semantic_kind for guard in rule.guards) != variant.guard_semantic_kinds:
        return False, "subscript guard semantics changed"
    if tuple(guard.exit_kind for guard in rule.guards) != variant.guard_exit_kinds:
        return False, "subscript guard exit kinds changed"
    if tuple(guard.stack_offsets for guard in rule.guards) != variant.guard_offsets:
        return False, "subscript logical stack offsets changed"
    if tuple(guard.physical_offsets for guard in rule.guards) != tuple(
        tuple(str(offset) for offset in offsets) for offsets in variant.guard_offsets
    ):
        return False, "subscript physical stack offsets changed"
    if (
        rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity != variant.action_output_arity
    ):
        return False, "subscript action arity changed"
    if rule.action.semantic_features != variant.action_features:
        return False, "subscript fast-action semantic features changed"
    if rule.parts != _expected_parts(variant.part_protocol):
        return False, "subscript stack/cache part protocol changed"
    if tuple(item.role for item in rule.exits) != variant.exit_roles:
        return False, "subscript exit ownership changed"
    if any(item.classification != "specialization_guard" for item in rule.exits):
        return False, "subscript gained a non-guard exit"
    effects = tuple(
        (item.primitive, item.classification) for item in rule.runtime_effects
    )
    if effects != variant.runtime_effects:
        return False, "subscript runtime effects changed"
    if any(item.role != "action" for item in rule.runtime_effects):
        return False, "subscript gained a non-action runtime effect"
    return True, "matched"
