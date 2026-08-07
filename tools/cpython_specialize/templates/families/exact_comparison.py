from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import (
    ComparisonVariantSpec,
    TEMPLATE_SCHEMA_VERSION,
    TemplateSpec,
)


COMPARISON_VARIANTS = (
    ComparisonVariantSpec(
        value_domain="exact-compact-int",
        guard_predicate="_PyLong_CheckExactAndCompact",
        guard_semantic_kind="exact-compact-int",
        selector_invariant="all-comparisons",
        action_features=(
            "bool-false-constant",
            "bool-true-constant",
            "compact-long-value",
            "comparison-bit",
        ),
        consuming_action_features=(
            "bool-false-constant",
            "bool-true-constant",
            "compact-long-value",
            "comparison-bit",
            "close-input",
        ),
        rocq_kind="CInt",
        consuming_guard_predicates=(
            "PyLong_CheckExact",
            "PyLong_CheckExact",
            "_PyLong_IsCompact",
            "_PyLong_IsCompact",
        ),
        consuming_guard_semantic_kinds=(
            "exact-int",
            "exact-int",
            "compact-int",
            "compact-int",
        ),
        consuming_guard_exit_kinds=(
            "EXIT_IF",
            "EXIT_IF",
            "DEOPT_IF",
            "DEOPT_IF",
        ),
        consuming_guard_offsets=((0,), (1,), (1, 0), (1, 0)),
        consuming_guard_physical_offsets=(
            ("0",),
            ("1",),
            ("1", "0"),
            ("1", "0"),
        ),
        consuming_exit_protocol=(
            ("guard", "EXIT_IF", "specialization_guard"),
            ("guard", "EXIT_IF", "specialization_guard"),
            ("action", "DEOPT_IF", "specialization_guard"),
            ("action", "DEOPT_IF", "specialization_guard"),
        ),
    ),
    ComparisonVariantSpec(
        value_domain="exact-float",
        guard_predicate="PyFloat_CheckExact",
        guard_semantic_kind="exact-float",
        selector_invariant="all-comparisons",
        action_features=(
            "bool-false-constant",
            "bool-true-constant",
            "float-value",
            "comparison-bit",
        ),
        consuming_action_features=(
            "bool-false-constant",
            "bool-true-constant",
            "float-value",
            "comparison-bit",
            "close-input",
        ),
        rocq_kind="CFloat",
        consuming_guard_predicates=("PyFloat_CheckExact", "PyFloat_CheckExact"),
        consuming_guard_semantic_kinds=("exact-float", "exact-float"),
        consuming_guard_exit_kinds=("EXIT_IF", "EXIT_IF"),
        consuming_guard_offsets=((0,), (1,)),
        consuming_guard_physical_offsets=(("0",), ("1",)),
        consuming_exit_protocol=(
            ("guard", "EXIT_IF", "specialization_guard"),
            ("guard", "EXIT_IF", "specialization_guard"),
        ),
    ),
    ComparisonVariantSpec(
        value_domain="exact-string",
        guard_predicate="PyUnicode_CheckExact",
        guard_semantic_kind="exact-string",
        selector_invariant="comparison-is-eq-or-ne",
        action_features=(
            "bool-false-constant",
            "bool-true-constant",
            "comparison-unicode-equal",
            "comparison-selector-eq-ne",
        ),
        consuming_action_features=(
            "bool-false-constant",
            "bool-true-constant",
            "comparison-unicode-equal",
            "comparison-selector-eq-ne",
            "close-input",
        ),
        rocq_kind="CString",
        consuming_guard_predicates=("PyUnicode_CheckExact", "PyUnicode_CheckExact"),
        consuming_guard_semantic_kinds=("exact-string", "exact-string"),
        consuming_guard_exit_kinds=("EXIT_IF", "EXIT_IF"),
        consuming_guard_offsets=((0,), (1,)),
        consuming_guard_physical_offsets=(("0",), ("1",)),
        consuming_exit_protocol=(
            ("guard", "EXIT_IF", "specialization_guard"),
            ("guard", "EXIT_IF", "specialization_guard"),
        ),
    ),
)


EXACT_VALUE_COMPARISON = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="comparison.exact-value.v1",
    family="COMPARE_OP",
    value_domain="exact-value",
    semantic_boundary="direct-uop",
    action_kind="uop",
    guard_predicate="$variant",
    operations=("compare",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="comparison-exact-value",
    specificity=100,
    requires_installation_evidence=True,
    comparison_variants=COMPARISON_VARIANTS,
)


CONSUMING_EXACT_VALUE_COMPARISON = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="comparison.exact-value-consuming.v1",
    family="COMPARE_OP",
    value_domain="exact-value",
    semantic_boundary="direct-uop",
    action_kind="uop",
    guard_predicate="$variant",
    operations=("compare",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="comparison-exact-value-consuming",
    specificity=110,
    action_input_arity=2,
    action_output_arity=1,
    stack_protocol="action-consumes-inputs",
    requires_installation_evidence=True,
    comparison_variants=COMPARISON_VARIANTS,
)


EXACT_COMPARISON_TEMPLATES = (
    EXACT_VALUE_COMPARISON,
    CONSUMING_EXACT_VALUE_COMPARISON,
)


def _slot(*, peek: bool, used: bool) -> NormalizedSlot:
    return NormalizedSlot(size="", peek=peek, used=used)


EXPECTED_PARTS = (
    NormalizedPart(
        "uop",
        "guard:0",
        (),
        (_slot(peek=True, used=True),),
        (_slot(peek=True, used=True),),
        (),
        None,
    ),
    NormalizedPart(
        "uop",
        "guard:1",
        (),
        (
            _slot(peek=True, used=True),
            _slot(peek=True, used=False),
        ),
        (
            _slot(peek=True, used=True),
            _slot(peek=True, used=False),
        ),
        (),
        None,
    ),
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1),
    NormalizedPart(
        "uop",
        "action",
        (),
        (
            _slot(peek=False, used=True),
            _slot(peek=False, used=True),
        ),
        (
            _slot(peek=False, used=True),
            _slot(peek=False, used=True),
            _slot(peek=False, used=True),
        ),
        (),
        None,
    ),
    NormalizedPart(
        "uop",
        "cleanup-pop",
        (),
        (_slot(peek=False, used=True),),
        (),
        (),
        None,
    ),
    NormalizedPart(
        "uop",
        "cleanup-pop",
        (),
        (_slot(peek=False, used=True),),
        (),
        (),
        None,
    ),
)


EXPECTED_CONSUMING_PARTS = (
    NormalizedPart(
        "uop",
        "guard:0",
        (),
        (_slot(peek=True, used=True),),
        (_slot(peek=True, used=True),),
        (),
        None,
    ),
    NormalizedPart(
        "uop",
        "guard:1",
        (),
        (
            _slot(peek=True, used=True),
            _slot(peek=True, used=False),
        ),
        (
            _slot(peek=True, used=True),
            _slot(peek=True, used=False),
        ),
        (),
        None,
    ),
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1),
    NormalizedPart(
        "uop",
        "action",
        (),
        (
            _slot(peek=False, used=True),
            _slot(peek=False, used=True),
        ),
        (_slot(peek=False, used=True),),
        (),
        None,
    ),
)


def resolve_comparison_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> ComparisonVariantSpec | None:
    if template.proof_backend == "comparison-exact-value-consuming":
        matches = tuple(
            variant
            for variant in template.comparison_variants
            if variant.value_domain == rule.comparison_value_domain
        )
        return matches[0] if len(matches) == 1 else None
    if len(rule.guards) != 2:
        return None
    kinds = {guard.semantic_kind for guard in rule.guards}
    if len(kinds) != 1:
        return None
    semantic_kind = next(iter(kinds))
    matches = tuple(
        variant
        for variant in template.comparison_variants
        if variant.guard_semantic_kind == semantic_kind
    )
    return matches[0] if len(matches) == 1 else None


def match_exact_comparison(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != template.family or rule.deopt_target != template.family:
        return False, "family/deopt target differs from COMPARE_OP"
    if (
        rule.action.kind != "uop"
        or rule.action.semantic_boundary != "direct-uop"
        or rule.action.helper is not None
        or rule.action.semantic_operation is not None
    ):
        return False, "comparison action is not a direct semantic uop"
    if len(rule.guards) != 2:
        return False, f"guard count is {len(rule.guards)}, expected 2"
    variant = resolve_comparison_variant(template, rule)
    if variant is None:
        return False, "comparison guards have no exact-value variant"
    for index, guard in enumerate(rule.guards):
        if guard.predicate != variant.guard_predicate:
            return False, f"comparison guard {index} predicate changed"
        if guard.exit_kind != "EXIT_IF":
            return False, f"comparison guard {index} exit kind changed"
        expected_offset = (index,)
        if (
            guard.stack_offsets != expected_offset
            or guard.physical_offsets != (str(index),)
        ):
            return False, f"comparison guard {index} stack offset changed"
    if rule.comparison_value_domain is None:
        return False, "COMPARE_OP installation evidence is missing"
    if rule.comparison_value_domain != variant.value_domain:
        return False, (
            f"installed comparison domain is {rule.comparison_value_domain}, "
            f"expected {variant.value_domain}"
        )
    if rule.comparison_selector_invariant != variant.selector_invariant:
        return False, "comparison selector invariant changed"
    if rule.action.input_arity != 2 or rule.action.output_arity != 3:
        return False, "comparison action arity changed"
    if rule.action.semantic_features != variant.action_features:
        return False, (
            f"comparison action features are {rule.action.semantic_features!r}, "
            f"expected {variant.action_features!r}"
        )
    if rule.parts != EXPECTED_PARTS:
        return False, "comparison stack/cache protocol changed"
    if rule.runtime_effects:
        return False, "comparison gained an unmodeled runtime effect"
    if tuple(
        (item.exit_kind, item.classification) for item in rule.exits
    ) != (
        ("EXIT_IF", "specialization_guard"),
        ("EXIT_IF", "specialization_guard"),
    ):
        return False, "comparison exit profile changed"
    return True, "matched"


def match_consuming_exact_comparison(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != template.family or rule.deopt_target != template.family:
        return False, "family/deopt target differs from COMPARE_OP"
    if (
        rule.action.kind != "uop"
        or rule.action.semantic_boundary != "direct-uop"
        or rule.action.helper is not None
        or rule.action.semantic_operation is not None
    ):
        return False, "comparison action is not a direct semantic uop"
    variant = resolve_comparison_variant(template, rule)
    if variant is None:
        return False, "comparison installation evidence has no consuming variant"
    actual_guards = tuple(
        (
            guard.predicate,
            guard.semantic_kind,
            guard.exit_kind,
            guard.stack_offsets,
            guard.physical_offsets,
        )
        for guard in rule.guards
    )
    expected_guards = tuple(
        zip(
            variant.consuming_guard_predicates,
            variant.consuming_guard_semantic_kinds,
            variant.consuming_guard_exit_kinds,
            variant.consuming_guard_offsets,
            variant.consuming_guard_physical_offsets,
        )
    )
    if actual_guards != expected_guards:
        return False, "consuming comparison guard placement/protocol changed"
    if rule.comparison_selector_invariant != variant.selector_invariant:
        return False, "comparison selector invariant changed"
    if rule.action.input_arity != 2 or rule.action.output_arity != 1:
        return False, "consuming comparison action arity changed"
    if rule.action.semantic_features != variant.consuming_action_features:
        return False, (
            f"comparison action features are {rule.action.semantic_features!r}, "
            f"expected {variant.consuming_action_features!r}"
        )
    if rule.parts != EXPECTED_CONSUMING_PARTS:
        return False, "consuming comparison stack/cache protocol changed"
    if rule.runtime_effects:
        return False, "comparison gained an unmodeled runtime effect"
    if tuple(
        (item.role, item.exit_kind, item.classification) for item in rule.exits
    ) != variant.consuming_exit_protocol:
        return False, "consuming comparison exit profile changed"
    return True, "matched"
