from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import (
    TEMPLATE_SCHEMA_VERSION,
    TemplateSpec,
    TruthinessVariantSpec,
)


TRUTHINESS_VARIANTS = (
    TruthinessVariantSpec(
        value_domain="exact-bool",
        installed_domain="exact-bool",
        guard_predicate="PyStackRef_BoolCheck",
        guard_semantic_kind="exact-bool",
        selector_predicate="PyBool_Check",
        semantic_boundary="direct-uop",
        helper=None,
        action_features=("truth-bool-check",),
        action_input_arity=1,
        action_output_arity=1,
        stack_protocol="guard-in-action-peek",
        rocq_kind="KBool",
    ),
    TruthinessVariantSpec(
        value_domain="exact-compact-int",
        installed_domain="exact-int",
        guard_predicate="_PyLong_CheckExactAndCompact",
        guard_semantic_kind="exact-compact-int",
        selector_predicate="PyLong_CheckExact",
        semantic_boundary="direct-uop",
        helper=None,
        action_features=(
            "truth-long-is-zero",
            "bool-false-constant",
            "bool-true-constant",
        ),
        action_input_arity=1,
        action_output_arity=2,
        stack_protocol="separate-guard-result-retained-input",
        rocq_kind="KInt",
    ),
    TruthinessVariantSpec(
        value_domain="exact-int",
        installed_domain="exact-int",
        guard_predicate="PyLong_CheckExact",
        guard_semantic_kind="exact-int",
        selector_predicate="PyLong_CheckExact",
        semantic_boundary="direct-uop",
        helper=None,
        action_features=(
            "truth-long-is-zero",
            "bool-false-constant",
            "bool-true-constant",
            "close-input",
        ),
        action_input_arity=1,
        action_output_arity=1,
        stack_protocol="guard-in-action-consuming-replace",
        rocq_kind="KIntExact",
    ),
    TruthinessVariantSpec(
        value_domain="exact-list",
        installed_domain="exact-list",
        guard_predicate="PyList_CheckExact",
        guard_semantic_kind="exact-list",
        selector_predicate="PyList_CheckExact",
        semantic_boundary="helper-call",
        helper="PyList_GET_SIZE",
        action_features=(
            "list-size",
            "bool-false-constant",
            "bool-true-constant",
        ),
        action_input_arity=1,
        action_output_arity=2,
        stack_protocol="separate-guard-result-retained-input",
        rocq_kind="KList",
    ),
    TruthinessVariantSpec(
        value_domain="exact-list",
        installed_domain="exact-list",
        guard_predicate="PyList_CheckExact",
        guard_semantic_kind="exact-list",
        selector_predicate="PyList_CheckExact",
        semantic_boundary="helper-call",
        helper="PyList_GET_SIZE",
        action_features=(
            "list-size",
            "bool-false-constant",
            "bool-true-constant",
            "decref-inputs",
        ),
        action_input_arity=1,
        action_output_arity=1,
        stack_protocol="separate-guard-consuming-replace",
        rocq_kind="KList",
    ),
    TruthinessVariantSpec(
        value_domain="none-singleton",
        installed_domain="none-singleton",
        guard_predicate="PyStackRef_IsNone",
        guard_semantic_kind="none-singleton",
        selector_predicate="Py_IsNone",
        semantic_boundary="direct-uop",
        helper=None,
        action_features=("truth-none-check", "bool-false-constant"),
        action_input_arity=1,
        action_output_arity=1,
        stack_protocol="guard-in-action-replace",
        rocq_kind="KNone",
    ),
    TruthinessVariantSpec(
        value_domain="exact-string",
        installed_domain="exact-string",
        guard_predicate="PyUnicode_CheckExact",
        guard_semantic_kind="exact-string",
        selector_predicate="PyUnicode_CheckExact",
        semantic_boundary="direct-uop",
        helper=None,
        action_features=(
            "truth-unicode-empty",
            "bool-false-constant",
            "bool-true-constant",
        ),
        action_input_arity=1,
        action_output_arity=2,
        stack_protocol="separate-guard-result-retained-input",
        rocq_kind="KString",
    ),
    TruthinessVariantSpec(
        value_domain="exact-string",
        installed_domain="exact-string",
        guard_predicate="PyUnicode_CheckExact",
        guard_semantic_kind="exact-string",
        selector_predicate="PyUnicode_CheckExact",
        semantic_boundary="direct-uop",
        helper=None,
        action_features=(
            "truth-unicode-empty",
            "bool-false-constant",
            "bool-true-constant",
            "close-input",
        ),
        action_input_arity=1,
        action_output_arity=1,
        stack_protocol="separate-guard-consuming-replace",
        rocq_kind="KString",
    ),
)


EXACT_VALUE_TRUTHINESS = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="truthiness.exact-value.v1",
    family="TO_BOOL",
    value_domain="exact-value",
    semantic_boundary="variant",
    action_kind="uop",
    guard_predicate="$variant",
    operations=("truth-test",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=("EXIT_IF", "specialization_guard"),
    proof_backend="truthiness-exact-value",
    specificity=100,
    requires_installation_evidence=True,
    truthiness_variants=TRUTHINESS_VARIANTS,
)


EXACT_TRUTHINESS_TEMPLATES = (EXACT_VALUE_TRUTHINESS,)


def _slot(*, peek: bool, used: bool) -> NormalizedSlot:
    return NormalizedSlot(size="", peek=peek, used=used)


def _skip(size: int) -> NormalizedPart:
    return NormalizedPart(
        "skip", "inline-cache-skip", (), (), (), (), size
    )


def _guard_part() -> NormalizedPart:
    slot = _slot(peek=True, used=True)
    return NormalizedPart("uop", "guard:0", (), (slot,), (slot,), (), None)


def _cleanup_part() -> NormalizedPart:
    return NormalizedPart(
        "uop",
        "cleanup-pop",
        (),
        (_slot(peek=False, used=True),),
        (),
        (),
        None,
    )


def _expected_parts(variant: TruthinessVariantSpec) -> tuple[NormalizedPart, ...]:
    skips = (_skip(1), _skip(2))
    if variant.stack_protocol == "guard-in-action-peek":
        slot = _slot(peek=True, used=True)
        action = NormalizedPart(
            "uop", "action", (), (slot,), (slot,), (), None
        )
        return skips + (action,)
    if variant.stack_protocol == "guard-in-action-replace":
        slot = _slot(peek=False, used=True)
        action = NormalizedPart(
            "uop", "action", (), (slot,), (slot,), (), None
        )
        return skips + (action,)
    if variant.stack_protocol == "guard-in-action-consuming-replace":
        slot = _slot(peek=False, used=True)
        action = NormalizedPart(
            "uop", "action", (), (slot,), (slot,), (), None
        )
        return skips + (action,)
    if variant.stack_protocol == "separate-guard-result-retained-input":
        slot = _slot(peek=False, used=True)
        action = NormalizedPart(
            "uop", "action", (), (slot,), (slot, slot), (), None
        )
        return (_guard_part(),) + skips + (action, _cleanup_part())
    if variant.stack_protocol == "separate-guard-consuming-replace":
        slot = _slot(peek=False, used=True)
        action = NormalizedPart(
            "uop", "action", (), (slot,), (slot,), (), None
        )
        return (_guard_part(),) + skips + (action,)
    raise ValueError(f"unknown truthiness stack protocol: {variant.stack_protocol}")


def resolve_truthiness_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> TruthinessVariantSpec | None:
    if len(rule.guards) != 1:
        return None
    matches = tuple(
        variant
        for variant in template.truthiness_variants
        if variant.guard_semantic_kind == rule.guards[0].semantic_kind
        and variant.guard_predicate == rule.guards[0].predicate
        and variant.semantic_boundary == rule.action.semantic_boundary
        and variant.helper == rule.action.helper
        and variant.action_input_arity == rule.action.input_arity
        and variant.action_output_arity == rule.action.output_arity
        and variant.action_features == rule.action.semantic_features
        and _expected_parts(variant) == rule.parts
    )
    return matches[0] if len(matches) == 1 else None


def match_exact_truthiness(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != template.family or rule.deopt_target != template.family:
        return False, "family/deopt target differs from TO_BOOL"
    if rule.action.kind != "uop" or rule.action.semantic_operation is not None:
        return False, "truthiness action is not a direct semantic uop"
    if len(rule.guards) != 1:
        return False, f"guard count is {len(rule.guards)}, expected 1"
    variant = resolve_truthiness_variant(template, rule)
    if variant is None:
        return False, "truthiness guard has no exact-value variant"
    guard = rule.guards[0]
    if guard.predicate != variant.guard_predicate:
        return False, "truthiness guard predicate changed"
    if guard.exit_kind != "EXIT_IF":
        return False, f"truthiness guard exit kind is {guard.exit_kind}"
    if guard.stack_offsets != (0,) or guard.physical_offsets != ("0",):
        return False, "truthiness guard no longer observes TOS"
    if rule.truth_value_domain is None or rule.truth_selector_predicate is None:
        return False, "TO_BOOL installation evidence is missing"
    if rule.truth_value_domain != variant.installed_domain:
        return False, (
            f"installed domain is {rule.truth_value_domain}, expected "
            f"{variant.installed_domain}"
        )
    if rule.truth_selector_predicate != variant.selector_predicate:
        return False, "installer selector disagrees with the runtime guard"
    if rule.action.semantic_boundary != variant.semantic_boundary:
        return False, (
            f"semantic boundary is {rule.action.semantic_boundary}, expected "
            f"{variant.semantic_boundary}"
        )
    if rule.action.helper != variant.helper:
        return False, (
            f"truthiness helper is {rule.action.helper!r}, expected "
            f"{variant.helper!r}"
        )
    if (
        rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity != variant.action_output_arity
    ):
        return False, "truthiness action arity changed"
    if rule.action.semantic_features != variant.action_features:
        return False, (
            f"truthiness action features are {rule.action.semantic_features!r}, "
            f"expected {variant.action_features!r}"
        )
    if rule.parts != _expected_parts(variant):
        return False, "truthiness stack/cache protocol changed"
    if rule.runtime_effects:
        return False, "truthiness action gained an unmodeled runtime effect"
    if tuple(
        (item.exit_kind, item.classification) for item in rule.exits
    ) != (("EXIT_IF", "specialization_guard"),):
        return False, "truthiness exit profile changed"
    return True, "matched"
