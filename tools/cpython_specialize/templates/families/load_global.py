from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import (
    LoadGlobalVariantSpec,
    TEMPLATE_SCHEMA_VERSION,
    TemplateSpec,
)


GLOBALS_HIT = LoadGlobalVariantSpec(
    variant_id="globals-hit",
    rocq_kind="LoadModule",
    installation_invariant="exact-globals+name-present",
    cache_protocol="globals-version+index",
    stability_protocol="watched-dict-keys-version+name-index",
    execution_protocol="ordered-globals-then-builtins+name-error",
    guard_predicates=("PyDict_CheckExact", None, None),
    guard_semantic_kinds=(
        "exact-dict",
        "dict-keys-version-match",
        "dict-entry-present",
    ),
    guard_exit_kinds=("DEOPT_IF", "DEOPT_IF", "DEOPT_IF"),
    action_kind="uop",
    action_boundary="direct-uop",
    action_input_arity=0,
    action_output_arity=1,
    action_features=(
        "new-stackrefs",
        "load-global-globals-scope",
        "load-global-dict-keys-acquire",
        "load-global-dict-version-read",
        "load-global-unicode-entries",
        "load-global-indexed-value",
        "load-global-index-bound",
    ),
    part_protocol="globals-cache-read+conditional-null",
)


BUILTINS_FALLBACK = LoadGlobalVariantSpec(
    variant_id="builtins-fallback",
    rocq_kind="LoadBuiltin",
    installation_invariant="exact-globals-absent+exact-builtins+name-present",
    cache_protocol="globals-version+builtins-version+index",
    stability_protocol="watched-dict-keys-version+name-index",
    execution_protocol="ordered-globals-then-builtins+name-error",
    guard_predicates=("PyDict_CheckExact", None, "PyDict_CheckExact", None, None),
    guard_semantic_kinds=(
        "exact-dict",
        "dict-keys-version-match",
        "exact-dict",
        "dict-keys-version-match",
        "dict-entry-present",
    ),
    guard_exit_kinds=("DEOPT_IF",) * 5,
    action_kind="macro",
    action_boundary="expanded-macro",
    action_input_arity=0,
    action_output_arity=1,
    action_features=(
        "new-stackrefs",
        "load-global-globals-scope",
        "load-global-builtins-scope",
        "load-global-dict-keys-acquire",
        "load-global-dict-version-read",
        "load-global-unicode-entries",
        "load-global-indexed-value",
        "load-global-push-null",
    ),
    part_protocol="globals-guard+builtins-cache-read+conditional-null",
)


LOAD_GLOBAL_ORDERED_LOOKUP = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="load-global.ordered-cache-lookup.v1",
    family="LOAD_GLOBAL",
    value_domain="exact-global-and-builtins-dicts",
    semantic_boundary="cache-version-ordered-lookup",
    action_kind="$variant",
    guard_predicate="$load-global-cache",
    operations=("ordered-global-lookup",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="load-global-ordered-cache",
    specificity=170,
    requires_installation_evidence=True,
    load_global_variants=(GLOBALS_HIT, BUILTINS_FALLBACK),
)


LOAD_GLOBAL_TEMPLATES = (LOAD_GLOBAL_ORDERED_LOOKUP,)


def _slot(size: str = "") -> NormalizedSlot:
    return NormalizedSlot(size=size, peek=False, used=True)


EXPECTED_PARTS = {
    "globals-hit": (
        NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1),
        NormalizedPart("uop", "auxiliary", ("pure",), (), (), (), None),
        NormalizedPart(
            "uop", "action", (), (), (_slot(),), (1, 1, 1), None
        ),
        NormalizedPart(
            "uop", "auxiliary", (), (), (_slot("oparg & 1"),), (), None
        ),
    ),
    "builtins-fallback": (
        NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1),
        NormalizedPart("uop", "guard:", (), (), (), (1,), None),
        NormalizedPart(
            "uop", "guard:", (), (), (_slot(),), (1, 1), None
        ),
        NormalizedPart(
            "uop", "auxiliary", (), (), (_slot("oparg & 1"),), (), None
        ),
    ),
}


def resolve_load_global_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> LoadGlobalVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.load_global_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_load_global(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != "LOAD_GLOBAL" or rule.deopt_target != "LOAD_GLOBAL":
        return False, "family/deopt target differs from LOAD_GLOBAL"
    if rule.generic_operation != "ordered-global-lookup":
        return False, "ordered globals-then-builtins generic evidence is missing"
    variant = resolve_load_global_variant(template, rule)
    if variant is None:
        return False, "LOAD_GLOBAL construction variant is missing"
    if (
        rule.construction_kind != "cache-version-ordered-lookup"
        or rule.construction_installation_invariant
        != variant.installation_invariant
        or rule.construction_producer_consumer_protocol != variant.cache_protocol
        or rule.construction_stability_protocol != variant.stability_protocol
        or rule.construction_execution_protocol != variant.execution_protocol
    ):
        return False, "LOAD_GLOBAL construction/cache protocol changed"
    if (
        rule.action.kind != variant.action_kind
        or rule.action.semantic_boundary != variant.action_boundary
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity != variant.action_output_arity
        or rule.action.semantic_features != variant.action_features
    ):
        return False, "LOAD_GLOBAL fast action semantics changed"
    if tuple(guard.predicate for guard in rule.guards) != variant.guard_predicates:
        return False, "LOAD_GLOBAL guard predicates changed"
    if tuple(guard.semantic_kind for guard in rule.guards) != variant.guard_semantic_kinds:
        return False, "LOAD_GLOBAL guard semantics changed"
    if tuple(guard.exit_kind for guard in rule.guards) != variant.guard_exit_kinds:
        return False, "LOAD_GLOBAL guard exit kinds changed"
    if any(guard.stack_offsets or guard.physical_offsets for guard in rule.guards):
        return False, "LOAD_GLOBAL unexpectedly acquired stack-relative guards"
    if rule.parts != EXPECTED_PARTS[variant.variant_id]:
        return False, "LOAD_GLOBAL stack/cache part protocol changed"
    expected_role = "action" if variant.variant_id == "globals-hit" else "guard"
    expected_exit_count = 4 if variant.variant_id == "globals-hit" else 6
    if len(rule.exits) != expected_exit_count or any(
        item.role != expected_role or item.exit_kind != "DEOPT_IF"
        for item in rule.exits
    ):
        return False, "LOAD_GLOBAL exit protocol changed"
    if tuple(item.classification for item in rule.exits) != (
        *("specialization_guard" for _ in range(expected_exit_count - 1)),
        "free_threaded_retry",
    ):
        return False, "LOAD_GLOBAL exit classification changed"
    if rule.runtime_effects:
        return False, "LOAD_GLOBAL gained a modeled runtime effect"
    return True, "matched"
