from __future__ import annotations

from ..ir import SpecializationRule
from .normalize import normalize_rule


LOAD_ATTR_DIRECT_CAPABILITY = "load-attr-direct"
LOAD_ATTR_CALLABLE_CAPABILITY = "load-attr-callable"
LOAD_ATTR_METHOD_CAPABILITY = "load-attr-method"
LOAD_ATTR_CLASS_CAPABILITY = "load-attr-class"

LOAD_ATTR_DIRECT_INSTANCE_VALUE_CAPABILITY = (
    "load-attr-direct-instance-value"
)
LOAD_ATTR_DIRECT_SLOT_CAPABILITY = "load-attr-direct-slot"
LOAD_ATTR_DIRECT_WITH_HINT_CAPABILITY = "load-attr-direct-with-hint"
LOAD_ATTR_DIRECT_MODULE_CAPABILITY = "load-attr-direct-module"
LOAD_ATTR_CALLABLE_PROPERTY_CAPABILITY = "load-attr-callable-property"
LOAD_ATTR_CALLABLE_GETATTRIBUTE_CAPABILITY = (
    "load-attr-callable-getattribute"
)
LOAD_ATTR_CLASS_IMMUTABLE_CAPABILITY = "load-attr-class-immutable"
LOAD_ATTR_CLASS_METACLASS_CAPABILITY = "load-attr-class-metaclass"

LOAD_ATTR_CAPABILITIES = (
    LOAD_ATTR_DIRECT_CAPABILITY,
    LOAD_ATTR_CALLABLE_CAPABILITY,
    LOAD_ATTR_METHOD_CAPABILITY,
    LOAD_ATTR_CLASS_CAPABILITY,
)

LOAD_ATTR_DIRECT_SUBCAPABILITIES = (
    LOAD_ATTR_DIRECT_INSTANCE_VALUE_CAPABILITY,
    LOAD_ATTR_DIRECT_SLOT_CAPABILITY,
    LOAD_ATTR_DIRECT_WITH_HINT_CAPABILITY,
    LOAD_ATTR_DIRECT_MODULE_CAPABILITY,
)

LOAD_ATTR_CALLABLE_SUBCAPABILITIES = (
    LOAD_ATTR_CALLABLE_PROPERTY_CAPABILITY,
    LOAD_ATTR_CALLABLE_GETATTRIBUTE_CAPABILITY,
)

LOAD_ATTR_CLASS_SUBCAPABILITIES = (
    LOAD_ATTR_CLASS_IMMUTABLE_CAPABILITY,
    LOAD_ATTR_CLASS_METACLASS_CAPABILITY,
)

LOAD_ATTR_EVIDENCE_CAPABILITIES = (
    *LOAD_ATTR_DIRECT_SUBCAPABILITIES,
    *LOAD_ATTR_CALLABLE_SUBCAPABILITIES,
    LOAD_ATTR_METHOD_CAPABILITY,
    *LOAD_ATTR_CLASS_SUBCAPABILITIES,
)

LOAD_ATTR_COARSE_CAPABILITY = {
    **{
        capability: LOAD_ATTR_DIRECT_CAPABILITY
        for capability in LOAD_ATTR_DIRECT_SUBCAPABILITIES
    },
    **{
        capability: LOAD_ATTR_CALLABLE_CAPABILITY
        for capability in LOAD_ATTR_CALLABLE_SUBCAPABILITIES
    },
    LOAD_ATTR_METHOD_CAPABILITY: LOAD_ATTR_METHOD_CAPABILITY,
    **{
        capability: LOAD_ATTR_CLASS_CAPABILITY
        for capability in LOAD_ATTR_CLASS_SUBCAPABILITIES
    },
}

CALL_PYTHON_FRAME_CAPABILITY = "call-python-frame"
CALL_NON_PYTHON_GENERAL_CAPABILITY = "call-non-python-general"
CALL_BUILTIN_FAST_CAPABILITY = "call-builtin-fast"
CALL_METHOD_DESCRIPTOR_CAPABILITY = "call-method-descriptor"
CALL_ONE_ARG_BUILTIN_CLASS_CAPABILITY = "call-one-arg-builtin-class"
CALL_FIXED_PURPOSE_ONE_ARG_CAPABILITY = "call-fixed-purpose-one-arg"
CALL_PURPOSE_CAPABILITY = "call-purpose"
CALL_ALLOC_INIT_CAPABILITY = "call-alloc-init"

CALL_KW_PYTHON_FRAME_CAPABILITY = "call-kw-python-frame"
CALL_KW_BOUND_METHOD_CAPABILITY = "call-kw-bound-method"
CALL_KW_NON_PYTHON_CAPABILITY = "call-kw-non-python"

CALL_KW_CAPABILITIES = (
    CALL_KW_PYTHON_FRAME_CAPABILITY,
    CALL_KW_BOUND_METHOD_CAPABILITY,
    CALL_KW_NON_PYTHON_CAPABILITY,
)

CALL_CORE_CAPABILITIES = (
    CALL_PYTHON_FRAME_CAPABILITY,
    CALL_NON_PYTHON_GENERAL_CAPABILITY,
    CALL_BUILTIN_FAST_CAPABILITY,
    CALL_METHOD_DESCRIPTOR_CAPABILITY,
    CALL_ONE_ARG_BUILTIN_CLASS_CAPABILITY,
    CALL_FIXED_PURPOSE_ONE_ARG_CAPABILITY,
)

CALL_CAPABILITIES = (
    *CALL_CORE_CAPABILITIES,
    CALL_PURPOSE_CAPABILITY,
    CALL_ALLOC_INIT_CAPABILITY,
)


def load_attr_capability(rule: SpecializationRule) -> str | None:
    """Classify the evidence capability from execution structure alone.

    This intentionally runs before construction evidence is available.  It
    therefore cannot use an opcode-name table or a construction variant id.
    The subsequent construction-evidence binder still checks the exact
    producer/consumer join, so this routing step cannot establish a proof on
    its own.
    """

    if rule.family != "LOAD_ATTR" or rule.deopt.target != "LOAD_ATTR":
        return None
    features = frozenset(normalize_rule(rule).action.semantic_features)

    if "load-attr-callable-frame-push" in features:
        return LOAD_ATTR_CALLABLE_CAPABILITY
    if (
        "load-attr-method-descriptor" in features
        or (
            "load-attr-non-method-oparg" in features
            and "load-attr-cached-descriptor-result" in features
        )
    ):
        return LOAD_ATTR_METHOD_CAPABILITY
    if features.intersection(
        {
            "load-attr-inline-byte-offset",
            "load-attr-slot-byte-offset",
            "load-attr-managed-dict",
            "load-attr-module-dict",
        }
    ):
        return LOAD_ATTR_DIRECT_CAPABILITY
    if "load-attr-cached-descriptor-result" in features:
        return LOAD_ATTR_CLASS_CAPABILITY
    return None


def load_attr_provider_id(capability: str) -> str:
    if capability not in (*LOAD_ATTR_CAPABILITIES, *LOAD_ATTR_EVIDENCE_CAPABILITIES):
        raise ValueError(f"unknown LOAD_ATTR capability: {capability}")
    return f"{capability}-construction"


def load_attr_evidence_capability(rule: SpecializationRule) -> str | None:
    """Select the smallest independent LOAD_ATTR evidence provider.

    The coarse classifier above remains the semantic-template family.  This
    second classifier controls source construction dependencies, so a drift
    in one producer path cannot mask a sibling rule with the same template.
    Both are derived only from normalized execution structure.
    """

    coarse = load_attr_capability(rule)
    if coarse is None:
        return None
    if coarse == LOAD_ATTR_METHOD_CAPABILITY:
        return LOAD_ATTR_METHOD_CAPABILITY

    features = frozenset(normalize_rule(rule).action.semantic_features)
    candidates: tuple[str, ...]
    if coarse == LOAD_ATTR_DIRECT_CAPABILITY:
        candidates = tuple(
            capability
            for feature, capability in (
                (
                    "load-attr-inline-byte-offset",
                    LOAD_ATTR_DIRECT_INSTANCE_VALUE_CAPABILITY,
                ),
                (
                    "load-attr-slot-byte-offset",
                    LOAD_ATTR_DIRECT_SLOT_CAPABILITY,
                ),
                (
                    "load-attr-managed-dict",
                    LOAD_ATTR_DIRECT_WITH_HINT_CAPABILITY,
                ),
                (
                    "load-attr-module-dict",
                    LOAD_ATTR_DIRECT_MODULE_CAPABILITY,
                ),
            )
            if feature in features
        )
    elif coarse == LOAD_ATTR_CALLABLE_CAPABILITY:
        candidates = tuple(
            capability
            for feature, capability in (
                (
                    "load-attr-callable-one-positional",
                    LOAD_ATTR_CALLABLE_PROPERTY_CAPABILITY,
                ),
                (
                    "load-attr-callable-two-positional",
                    LOAD_ATTR_CALLABLE_GETATTRIBUTE_CAPABILITY,
                ),
            )
            if feature in features
        )
    elif coarse == LOAD_ATTR_CLASS_CAPABILITY:
        candidates = (
            LOAD_ATTR_CLASS_METACLASS_CAPABILITY
            if "load-attr-owner-borrow" in features
            else LOAD_ATTR_CLASS_IMMUTABLE_CAPABILITY,
        )
    else:  # pragma: no cover - coarse classification is exhaustive.
        return None
    return candidates[0] if len(candidates) == 1 else None


def call_capability(rule: SpecializationRule) -> str | None:
    """Route CALL evidence by normalized execution structure.

    The uop spellings identify producer/consumer protocols inside CPython's
    analyzer IR; the specialized opcode spelling is deliberately ignored.
    Construction binders still validate installer paths and semantic facts.
    """

    if rule.family != "CALL" or rule.deopt.target != "CALL":
        return None
    features = frozenset(normalize_rule(rule).action.semantic_features)
    guard_semantics = frozenset(
        guard.semantic_kind for guard in normalize_rule(rule).guards
    )
    part_names = frozenset(
        getattr(part, "name", "flush") for part in rule.parts
    )
    if {
        "call-alloc-generic-object",
        "call-init-cleanup-shim",
    } <= features:
        return CALL_ALLOC_INIT_CAPABILITY
    if part_names.intersection(
        {"_CALL_BUILTIN_CLASS", "_CALL_ISINSTANCE", "_CALL_LIST_APPEND"}
    ):
        return CALL_PURPOSE_CAPABILITY
    if "call-frame-return-offset" in features:
        return CALL_PYTHON_FRAME_CAPABILITY
    if "call-raw-keyword-vectorcall" in features or (
        {
            "call-consuming-pyobject-vectorcall",
            "call-stackrefs-to-pyobjects",
            "call-stackrefs-to-pyobjects-cleanup",
            "decref-inputs",
        }
        <= features
        and {
            "python-function-exclusion",
            "bound-method-exclusion",
        }
        <= guard_semantics
    ):
        return CALL_NON_PYTHON_GENERAL_CAPABILITY
    if features.intersection(
        {"call-builtin-fast-helper", "call-builtin-fast-keywords-helper"}
    ) or (
        "exact-cfunction" in guard_semantics
        and features.intersection(
            {
                "call-builtin-fast-direct-cast",
                "call-builtin-fast-keywords-direct-cast",
                "call-builtin-o-trampoline",
            }
        )
    ):
        return CALL_BUILTIN_FAST_CAPABILITY
    if features.intersection(
        {
            "call-method-descriptor-fast-helper",
            "call-method-descriptor-fast-keywords-helper",
            "call-method-descriptor-fast-direct-cast",
            "call-method-descriptor-fast-keywords-direct-cast",
            "call-method-descriptor-noargs-trampoline",
            "call-method-descriptor-one-arg-trampoline",
            "call-method-descriptor-one-arg-stackref-trampoline",
        }
    ):
        return CALL_METHOD_DESCRIPTOR_CAPABILITY
    if (
        "call-oparg-one-assert" in features
        and features.intersection(
            {
                "call-one-arg-type-result",
                "call-one-arg-str-helper",
                "call-one-arg-tuple-helper",
            }
        )
    ):
        return CALL_ONE_ARG_BUILTIN_CLASS_CAPABILITY
    if features.intersection(
        {
            "call-len-helper",
        }
    ):
        return CALL_FIXED_PURPOSE_ONE_ARG_CAPABILITY
    return None


def call_provider_id(capability: str) -> str:
    if capability not in CALL_CAPABILITIES:
        raise ValueError(f"unknown CALL capability: {capability}")
    return f"{capability}-construction"


def call_kw_capability(rule: SpecializationRule) -> str | None:
    """Route CALL_KW construction evidence from normalized structure only."""

    if rule.family != "CALL_KW" or rule.deopt.target != "CALL_KW":
        return None
    normalized = normalize_rule(rule)
    features = frozenset(normalized.action.semantic_features)
    guard_semantics = frozenset(
        guard.semantic_kind for guard in normalized.guards
    )
    if "call-raw-keyword-vectorcall" in features or (
        {
            "call-consuming-pyobject-vectorcall",
            "call-stackrefs-to-pyobjects",
            "call-stackrefs-to-pyobjects-cleanup",
            "decref-inputs",
        }
        <= features
        and {
            "python-function-exclusion",
            "bound-method-exclusion",
        }
        <= guard_semantics
    ):
        return CALL_KW_NON_PYTHON_CAPABILITY
    if {
        "call-bound-method-self",
        "call-bound-method-function",
    } <= features:
        return CALL_KW_BOUND_METHOD_CAPABILITY
    if (
        "call-frame-return-offset" in features
        and "call-keyword-count" in features
        and "call-bound-method-function" not in features
    ):
        return CALL_KW_PYTHON_FRAME_CAPABILITY
    return None


def call_kw_provider_id(capability: str) -> str:
    if capability not in CALL_KW_CAPABILITIES:
        raise ValueError(f"unknown CALL_KW capability: {capability}")
    return f"{capability}-construction"
