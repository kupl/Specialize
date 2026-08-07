from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import CallFrameVariantSpec, TEMPLATE_SCHEMA_VERSION, TemplateSpec


def _slot(
    size: str = "", *, peek: bool = False, used: bool = True
) -> NormalizedSlot:
    return NormalizedSlot(size=size, peek=peek, used=used)


_PEEK_CALL = (
    _slot(peek=True),
    _slot(peek=True, used=False),
    _slot("oparg", peek=True, used=False),
)
_PEEK_BOUND = (
    _slot(peek=True),
    _slot(peek=True),
    _slot("oparg", peek=True, used=False),
)
_CONSUME_CALL = (_slot(), _slot(), _slot("oparg"))

_RECORD = NormalizedPart(
    "uop", "auxiliary", ("tier2",), _PEEK_CALL, _PEEK_CALL, (), None
)
_SKIP = NormalizedPart(
    "skip", "inline-cache-skip", (), (), (), (), 1
)
_EMPTY_GUARD = NormalizedPart(
    "uop", "guard:", (), (), (), (), None
)
_VERSION_GUARD = NormalizedPart(
    "uop", "guard:2", (), _PEEK_CALL, _PEEK_CALL, (2,), None
)
_CALL_GUARD = NormalizedPart(
    "uop", "guard:2", (), _PEEK_CALL, _PEEK_CALL, (), None
)
_BOUND_GUARD = NormalizedPart(
    "uop", "guard:2,1", (), _PEEK_BOUND, _PEEK_BOUND, (), None
)
_BOUND_VERSION_GUARD = NormalizedPart(
    "uop", "guard:2,1", (), _PEEK_BOUND, _PEEK_BOUND, (2,), None
)
_BOUND_EXPAND = NormalizedPart(
    "uop", "auxiliary", (), _PEEK_BOUND, _PEEK_BOUND, (), None
)
_FLUSH = NormalizedPart(
    "flush", "stack-materialization", (), (), (), (), None
)
_EXACT_FRAME = NormalizedPart(
    "uop", "auxiliary", ("pure", "replicate(0:5)"),
    _CONSUME_CALL, (_slot(),), (), None,
)
_IMPLICIT_EXACT_FRAME = NormalizedPart(
    "uop", "auxiliary", ("pure", "replicate(5)"),
    _CONSUME_CALL, (_slot(),), (), None,
)
_GENERAL_FRAME = NormalizedPart(
    "uop", "auxiliary", (), _CONSUME_CALL, (_slot(),), (), None
)
_SAVE_RETURN = NormalizedPart(
    "uop", "auxiliary", (), (), (), (), None
)
_PUSH_FRAME = NormalizedPart(
    "uop", "cleanup-pop", (), (_slot(),), (), (), None
)


EXPECTED_PARTS = {
    "direct-exact": (
        _RECORD, _SKIP, _EMPTY_GUARD, _VERSION_GUARD, _BOUND_GUARD,
        _CALL_GUARD, _EMPTY_GUARD, _EXACT_FRAME, _SAVE_RETURN, _PUSH_FRAME,
    ),
    "bound-exact": (
        _RECORD, _SKIP, _EMPTY_GUARD, _BOUND_GUARD, _BOUND_EXPAND, _FLUSH,
        _VERSION_GUARD, _BOUND_GUARD, _CALL_GUARD, _EMPTY_GUARD,
        _EXACT_FRAME, _SAVE_RETURN, _PUSH_FRAME,
    ),
    "direct-general": (
        _RECORD, _SKIP, _EMPTY_GUARD, _VERSION_GUARD, _EMPTY_GUARD,
        _GENERAL_FRAME, _SAVE_RETURN, _PUSH_FRAME,
    ),
    "bound-general": (
        _RECORD, _SKIP, _EMPTY_GUARD, _BOUND_VERSION_GUARD, _BOUND_EXPAND,
        _FLUSH, _EMPTY_GUARD, _GENERAL_FRAME, _SAVE_RETURN, _PUSH_FRAME,
    ),
    "direct-exact-implicit-stack": (
        _SKIP, _EMPTY_GUARD, _VERSION_GUARD, _BOUND_GUARD,
        _CALL_GUARD, _EMPTY_GUARD, _IMPLICIT_EXACT_FRAME,
        _SAVE_RETURN, _PUSH_FRAME,
    ),
    "bound-exact-implicit-stack": (
        _SKIP, _EMPTY_GUARD, _BOUND_GUARD, _BOUND_EXPAND, _FLUSH,
        _VERSION_GUARD, _BOUND_GUARD, _CALL_GUARD, _EMPTY_GUARD,
        _IMPLICIT_EXACT_FRAME, _SAVE_RETURN, _PUSH_FRAME,
    ),
    "direct-general-implicit-stack": (
        _SKIP, _EMPTY_GUARD, _VERSION_GUARD, _EMPTY_GUARD,
        _GENERAL_FRAME, _SAVE_RETURN, _PUSH_FRAME,
    ),
    "bound-general-implicit-stack": (
        _SKIP, _EMPTY_GUARD, _BOUND_VERSION_GUARD, _BOUND_EXPAND,
        _FLUSH, _EMPTY_GUARD, _GENERAL_FRAME, _SAVE_RETURN, _PUSH_FRAME,
    ),
}


_DIRECT_EXACT_FEATURES = (
    "frame-sync-stack", "frame-switch-current", "call-frame-return-offset",
    "call-recursion-decrement", "call-load-ip-zero", "call-push-unchecked",
    "call-exact-argument-transfer",
)
_DIRECT_GENERAL_FEATURES = (
    "frame-sync-stack", "frame-switch-current", "call-frame-return-offset",
    "call-recursion-decrement", "call-load-ip-zero", "call-general-frame-init",
    "call-general-binding-error",
)
_BOUND_FEATURES = (
    "call-bound-method-self", "call-bound-method-function",
    "new-stackrefs", "close-input",
)


def _variant(
    *,
    variant_id: str,
    rocq_kind: str,
    installation: str,
    execution: str,
    predicates: tuple[str | None, ...],
    conditions: tuple[str | None, ...],
    semantic_kinds: tuple[str, ...],
    exits: tuple[str, ...],
    offsets: tuple[tuple[int, ...], ...],
    physical_offsets: tuple[tuple[str, ...], ...],
    features: tuple[str, ...],
    runtime_effects: tuple[tuple[str, str], ...],
    part_protocol: str,
    action_input_arity: int = 3,
) -> CallFrameVariantSpec:
    return CallFrameVariantSpec(
        variant_id=variant_id,
        rocq_kind=rocq_kind,
        installation_invariant=installation,
        cache_protocol="function-version-cache-writer-reader-join",
        stability_protocol="function-version-invalidation+default-vectorcall",
        execution_protocol=execution,
        guard_predicates=predicates,
        guard_conditions=conditions,
        guard_semantic_kinds=semantic_kinds,
        guard_exit_kinds=exits,
        guard_offsets=offsets,
        guard_physical_offsets=physical_offsets,
        action_input_arity=action_input_arity,
        action_output_arity=0,
        action_features=features,
        runtime_effects=runtime_effects,
        part_protocol=part_protocol,
        exit_protocol=tuple(
            ("guard", exit_kind, "specialization_guard")
            for exit_kind in exits
        ),
    )


DIRECT_EXACT = _variant(
    variant_id="direct-exact",
    rocq_kind="DirectExact",
    installation="exact-python-function+exact-arity+unbound-selector",
    execution="unchecked-exact-argument-frame-transfer",
    predicates=(None, "PyFunction_Check", None, None,
                "_PyThreadState_HasStackSpace", None),
    conditions=(
        "IS_PEP523_HOOKED ( tstate )", None,
        "func -> func_version != func_version",
        "code -> co_argcount != oparg + "
        "( ! PyStackRef_IsNull ( self_or_null ) )",
        None, "tstate -> py_recursion_remaining <= 1",
    ),
    semantic_kinds=(
        "no-pep523-hook", "exact-python-function", "function-version-match",
        "exact-positional-arity", "stack-space", "recursion-budget",
    ),
    exits=("DEOPT_IF", "EXIT_IF", "EXIT_IF", "EXIT_IF", "DEOPT_IF", "DEOPT_IF"),
    offsets=((), (2,), (2,), (2, 1), (2,), ()),
    physical_offsets=((), ("oparg + 1",), ("oparg + 1",),
                      ("oparg + 1", "oparg"), ("oparg + 1",), ()),
    features=_DIRECT_EXACT_FEATURES,
    runtime_effects=(),
    part_protocol="direct+exact-arity+stack-space+unchecked-frame",
)


BOUND_EXACT = _variant(
    variant_id="bound-exact",
    rocq_kind="BoundExact",
    installation="exact-bound-method+exact-python-function+exact-arity-selector",
    execution="bound-method-expansion+unchecked-exact-argument-frame-transfer",
    predicates=(None, "PyStackRef_IsNull", None, "PyFunction_Check", None,
                None, "_PyThreadState_HasStackSpace", None),
    conditions=(
        "IS_PEP523_HOOKED ( tstate )", None,
        "Py_TYPE ( PyStackRef_AsPyObjectBorrow ( callable ) ) "
        "!= & PyMethod_Type",
        None, "func -> func_version != func_version",
        "code -> co_argcount != oparg + "
        "( ! PyStackRef_IsNull ( self_or_null ) )",
        None, "tstate -> py_recursion_remaining <= 1",
    ),
    semantic_kinds=(
        "no-pep523-hook", "null-self-sentinel", "exact-bound-method",
        "exact-python-function", "function-version-match",
        "exact-positional-arity", "stack-space", "recursion-budget",
    ),
    exits=("DEOPT_IF", "EXIT_IF", "EXIT_IF", "EXIT_IF", "EXIT_IF",
           "EXIT_IF", "DEOPT_IF", "DEOPT_IF"),
    offsets=((), (2, 1), (2, 1), (2,), (2,), (2, 1), (2,), ()),
    physical_offsets=(
        (), ("oparg + 1", "oparg"), ("oparg + 1", "oparg"),
        ("oparg + 1",), ("oparg + 1",), ("oparg + 1", "oparg"),
        ("oparg + 1",), (),
    ),
    features=_DIRECT_EXACT_FEATURES + _BOUND_FEATURES,
    runtime_effects=(),
    part_protocol="bound-expand+exact-arity+stack-space+unchecked-frame",
)


DIRECT_GENERAL = _variant(
    variant_id="direct-general",
    rocq_kind="DirectGeneral",
    installation="exact-python-function+general-arity+unbound-selector",
    execution="general-argument-binding+python-exception+frame-transfer",
    predicates=(None, "PyFunction_Check", None, None),
    conditions=(
        "IS_PEP523_HOOKED ( tstate )", None,
        "func -> func_version != func_version",
        "tstate -> py_recursion_remaining <= 1",
    ),
    semantic_kinds=(
        "no-pep523-hook", "exact-python-function",
        "function-version-match", "recursion-budget",
    ),
    exits=("DEOPT_IF", "EXIT_IF", "EXIT_IF", "DEOPT_IF"),
    offsets=((), (2,), (2,), ()),
    physical_offsets=((), ("oparg + 1",), ("oparg + 1",), ()),
    features=_DIRECT_GENERAL_FEATURES,
    runtime_effects=(("ERROR_NO_POP", "python_exception"),),
    part_protocol="direct+general-binding+exception+frame-transfer",
)


BOUND_GENERAL = _variant(
    variant_id="bound-general",
    rocq_kind="BoundGeneral",
    installation="exact-bound-method+exact-python-function+general-arity-selector",
    execution="bound-method-expansion+general-binding+python-exception+frame-transfer",
    predicates=(None, None, "PyFunction_Check", None, "PyStackRef_IsNull", None),
    conditions=(
        "IS_PEP523_HOOKED ( tstate )",
        "Py_TYPE ( callable_o ) != & PyMethod_Type", None,
        "( ( PyFunctionObject * ) func ) -> func_version != func_version",
        None, "tstate -> py_recursion_remaining <= 1",
    ),
    semantic_kinds=(
        "no-pep523-hook", "exact-bound-method", "exact-python-function",
        "function-version-match", "null-self-sentinel", "recursion-budget",
    ),
    exits=("DEOPT_IF", "EXIT_IF", "EXIT_IF", "EXIT_IF", "EXIT_IF", "DEOPT_IF"),
    offsets=((), (2, 1), (2, 1), (2, 1), (2, 1), ()),
    physical_offsets=(
        (), ("oparg + 1", "oparg"), ("oparg + 1", "oparg"),
        ("oparg + 1", "oparg"), ("oparg + 1", "oparg"), (),
    ),
    features=_DIRECT_GENERAL_FEATURES + _BOUND_FEATURES,
    runtime_effects=(("ERROR_NO_POP", "python_exception"),),
    part_protocol="bound-expand+general-binding+exception+frame-transfer",
)


def _implicit_stack_variant(
    base: CallFrameVariantSpec,
) -> CallFrameVariantSpec:
    return CallFrameVariantSpec(
        variant_id=f"{base.variant_id}-implicit-stack",
        rocq_kind=base.rocq_kind,
        installation_invariant=base.installation_invariant,
        cache_protocol=base.cache_protocol,
        stability_protocol=base.stability_protocol,
        execution_protocol=(
            f"{base.execution_protocol}+implicit-macro-stack-boundary"
        ),
        guard_predicates=base.guard_predicates,
        guard_conditions=(
            "tstate -> interp -> eval_frame",
            *base.guard_conditions[1:],
        ),
        guard_semantic_kinds=base.guard_semantic_kinds,
        guard_exit_kinds=base.guard_exit_kinds,
        guard_offsets=base.guard_offsets,
        guard_physical_offsets=base.guard_physical_offsets,
        action_input_arity=0,
        action_output_arity=base.action_output_arity,
        action_features=base.action_features,
        runtime_effects=base.runtime_effects,
        part_protocol=f"{base.part_protocol}+implicit-macro-stack-boundary",
        exit_protocol=base.exit_protocol,
    )


DIRECT_EXACT_IMPLICIT = _implicit_stack_variant(DIRECT_EXACT)
BOUND_EXACT_IMPLICIT = _implicit_stack_variant(BOUND_EXACT)
DIRECT_GENERAL_IMPLICIT = _implicit_stack_variant(DIRECT_GENERAL)
BOUND_GENERAL_IMPLICIT = _implicit_stack_variant(BOUND_GENERAL)


PYTHON_CALL_FRAME = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="call.python-function-frame-entry.v1",
    family="CALL",
    value_domain="python-call-with-frame-and-exception-effects",
    semantic_boundary="python-function-version-frame-entry",
    action_kind="macro",
    guard_predicate="$python-call-frame-entry",
    operations=("python-call-with-frame-and-exception-effects",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="call-python-function-frame",
    specificity=190,
    requires_installation_evidence=True,
    call_frame_variants=(
        DIRECT_EXACT,
        BOUND_EXACT,
        DIRECT_GENERAL,
        BOUND_GENERAL,
        DIRECT_EXACT_IMPLICIT,
        BOUND_EXACT_IMPLICIT,
        DIRECT_GENERAL_IMPLICIT,
        BOUND_GENERAL_IMPLICIT,
    ),
)


CALL_FRAME_TEMPLATES = (PYTHON_CALL_FRAME,)


def resolve_call_frame_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> CallFrameVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.call_frame_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_call_frame(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != "CALL" or rule.deopt_target != "CALL":
        return False, "family/deopt target differs from CALL"
    if rule.generic_operation != "python-call-with-frame-and-exception-effects":
        return False, "generic Python-call observation evidence is missing"
    variant = resolve_call_frame_variant(template, rule)
    if variant is None:
        return False, "Python-call construction variant is missing"
    if (
        rule.construction_kind != "python-function-version-frame-entry"
        or rule.construction_installation_invariant != variant.installation_invariant
        or rule.construction_producer_consumer_protocol != variant.cache_protocol
        or rule.construction_stability_protocol != variant.stability_protocol
        or rule.construction_execution_protocol != variant.execution_protocol
    ):
        return False, "Python-call construction/frame protocol changed"
    if (
        rule.action.kind != "macro"
        or rule.action.semantic_boundary != "expanded-macro"
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity != variant.action_output_arity
        or rule.action.semantic_features != variant.action_features
    ):
        return False, "Python-call frame action changed"
    if tuple(guard.predicate for guard in rule.guards) != variant.guard_predicates:
        return False, "Python-call guard predicates changed"
    if tuple(guard.condition for guard in rule.guards) != variant.guard_conditions:
        return False, "Python-call guard conditions changed"
    if tuple(guard.semantic_kind for guard in rule.guards) != variant.guard_semantic_kinds:
        return False, "Python-call guard semantics changed"
    if tuple(guard.exit_kind for guard in rule.guards) != variant.guard_exit_kinds:
        return False, "Python-call guard exits changed"
    if tuple(guard.stack_offsets for guard in rule.guards) != variant.guard_offsets:
        return False, "Python-call logical guard offsets changed"
    if tuple(guard.physical_offsets for guard in rule.guards) != variant.guard_physical_offsets:
        return False, "Python-call physical guard offsets changed"
    if rule.parts != EXPECTED_PARTS[variant.variant_id]:
        return False, "Python-call stack/cache/frame part protocol changed"
    if tuple(
        (item.role, item.exit_kind, item.classification) for item in rule.exits
    ) != variant.exit_protocol:
        return False, "Python-call guard/exit protocol changed"
    if tuple(
        (effect.primitive, effect.classification)
        for effect in rule.runtime_effects
    ) != variant.runtime_effects:
        return False, "Python-call exception effects changed"
    return True, "matched"
