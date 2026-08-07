from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import TEMPLATE_SCHEMA_VERSION, TemplateSpec


EXACT_TUPLE_UNPACK = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="sequence.unpack-exact-tuple.v1",
    family="UNPACK_SEQUENCE",
    value_domain="exact-tuple",
    semantic_boundary="direct-uop",
    action_kind="uop",
    guard_predicate="PyTuple_CheckExact",
    operations=("unpack",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=("EXIT_IF", "specialization_guard"),
    proof_backend="unpack-exact-tuple",
    specificity=100,
    negative_witness="CPythonUnpackTuple.weakened_tuple_guard_is_unsound",
    sequence_arity_mode="dynamic",
    required_action_features=(
        "tuple-size",
        "tuple-items",
        "new-stackrefs",
        "reverse-oparg-loop",
        "decref-inputs",
    ),
    requires_installation_evidence=True,
)


# CPython 3.14 uses the same exact-tuple/arity protocol and direct fast action,
# but the arity check lives in the action uop as a DEOPT_IF rather than an
# EXIT_IF. Keep this as a distinct template: accepting either exit kind in a
# single template would erase a control-flow fact from the source certificate.
EXACT_TUPLE_UNPACK_ACTION_DEOPT = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="sequence.unpack-exact-tuple-action-deopt.v1",
    family="UNPACK_SEQUENCE",
    value_domain="exact-tuple",
    semantic_boundary="direct-uop",
    action_kind="uop",
    guard_predicate="PyTuple_CheckExact",
    operations=("unpack",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=("DEOPT_IF", "specialization_guard"),
    proof_backend="unpack-exact-tuple",
    specificity=100,
    negative_witness="CPythonUnpackTuple.weakened_tuple_guard_is_unsound",
    sequence_arity_mode="dynamic",
    required_action_features=(
        "tuple-size",
        "tuple-items",
        "new-stackrefs",
        "reverse-oparg-loop",
        "decref-inputs",
    ),
    requires_installation_evidence=True,
)


EXACT_LIST_UNPACK = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="sequence.unpack-exact-list.v1",
    family="UNPACK_SEQUENCE",
    value_domain="exact-list",
    semantic_boundary="direct-uop",
    action_kind="uop",
    guard_predicate="PyList_CheckExact",
    operations=("unpack",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=("DEOPT_IF", "specialization_guard"),
    proof_backend="unpack-exact-list",
    specificity=100,
    sequence_arity_mode="dynamic",
    required_action_features=(
        "list-size",
        "list-items",
        "object-lock",
        "object-unlock",
        "new-stackrefs",
        "reverse-oparg-loop",
        "decref-inputs",
    ),
    requires_installation_evidence=True,
)


EXACT_TWO_TUPLE_UNPACK = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="sequence.unpack-exact-two-tuple.v1",
    family="UNPACK_SEQUENCE",
    value_domain="exact-tuple",
    semantic_boundary="direct-uop",
    action_kind="uop",
    guard_predicate="PyTuple_CheckExact",
    operations=("unpack",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=("EXIT_IF", "specialization_guard"),
    proof_backend="unpack-exact-two-tuple",
    specificity=110,
    negative_witness="CPythonUnpackTuple.weakened_tuple_guard_is_unsound",
    sequence_arity_mode="fixed",
    sequence_fixed_arity=2,
    required_action_features=(
        "assert-oparg-two",
        "tuple-size",
        "tuple-get-item",
        "new-stackrefs",
        "close-input",
    ),
    requires_installation_evidence=True,
)


EXACT_TWO_TUPLE_UNPACK_ACTION_DEOPT = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="sequence.unpack-exact-two-tuple-action-deopt.v1",
    family="UNPACK_SEQUENCE",
    value_domain="exact-tuple",
    semantic_boundary="direct-uop",
    action_kind="uop",
    guard_predicate="PyTuple_CheckExact",
    operations=("unpack",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=("DEOPT_IF", "specialization_guard"),
    proof_backend="unpack-exact-two-tuple",
    specificity=110,
    negative_witness="CPythonUnpackTuple.weakened_tuple_guard_is_unsound",
    sequence_arity_mode="fixed",
    sequence_fixed_arity=2,
    required_action_features=(
        "assert-oparg-two",
        "tuple-size",
        "tuple-get-item",
        "new-stackrefs",
        "close-input",
    ),
    requires_installation_evidence=True,
)


EXACT_SEQUENCE_TEMPLATES = (
    EXACT_TUPLE_UNPACK,
    EXACT_TUPLE_UNPACK_ACTION_DEOPT,
    EXACT_LIST_UNPACK,
    EXACT_TWO_TUPLE_UNPACK,
    EXACT_TWO_TUPLE_UNPACK_ACTION_DEOPT,
)


def _slot(size: str = "", *, peek: bool, used: bool) -> NormalizedSlot:
    return NormalizedSlot(size=size, peek=peek, used=used)


def _expected_parts(template: TemplateSpec) -> tuple[NormalizedPart, ...]:
    guard = NormalizedPart(
        "uop",
        "guard:0",
        (),
        (_slot(peek=True, used=True),),
        (_slot(peek=True, used=True),),
        (),
        None,
    )
    skip = NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1)
    outputs = (
        (_slot("oparg", peek=False, used=True),)
        if template.sequence_arity_mode == "dynamic"
        else (
            _slot(peek=False, used=True),
            _slot(peek=False, used=True),
        )
    )
    action = NormalizedPart(
        "uop",
        "action",
        (),
        (_slot(peek=False, used=True),),
        outputs,
        (),
        None,
    )
    return guard, skip, action


def match_exact_sequence(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != template.family or rule.deopt_target != template.family:
        return False, "family/deopt target differs from UNPACK_SEQUENCE"
    if rule.action.kind != "uop" or rule.action.semantic_boundary != "direct-uop":
        return False, "unpack fast action is not a direct uop"
    if rule.action.helper is not None or rule.action.semantic_operation is not None:
        return False, "unpack fast action acquired a helper/arithmetic operation"
    if rule.sequence_container is None or rule.sequence_arity_mode is None:
        return False, "unpack installation evidence is missing"
    if rule.sequence_container != template.value_domain:
        return False, (
            f"installed container is {rule.sequence_container}, expected "
            f"{template.value_domain}"
        )
    if rule.sequence_arity_mode != template.sequence_arity_mode:
        return False, (
            f"installed arity mode is {rule.sequence_arity_mode}, expected "
            f"{template.sequence_arity_mode}"
        )
    if rule.sequence_fixed_arity != template.sequence_fixed_arity:
        return False, (
            f"installed fixed arity is {rule.sequence_fixed_arity}, expected "
            f"{template.sequence_fixed_arity}"
        )
    expected_guard_kinds = {
        "unpack-exact-tuple": ("exact-tuple", "arity-equals-oparg"),
        "unpack-exact-list": (
            "exact-list",
            "object-lock",
            "arity-equals-oparg",
        ),
        "unpack-exact-two-tuple": ("exact-tuple", "arity-equals-2"),
    }[template.proof_backend]
    actual_guard_kinds = tuple(guard.semantic_kind for guard in rule.guards)
    if actual_guard_kinds != expected_guard_kinds:
        return False, (
            f"guard semantics are {actual_guard_kinds!r}, expected "
            f"{expected_guard_kinds!r}"
        )
    if any(
        guard.stack_offsets != (0,) or guard.physical_offsets != ("0",)
        for guard in rule.guards
    ):
        return False, "unpack guard no longer observes TOS"
    if template.required_action_exit is None:
        return False, "unpack template is missing its action-exit protocol"
    action_exit_kind, action_exit_classification = template.required_action_exit
    if action_exit_classification != "specialization_guard":
        return False, "unpack action exit is not a specialization guard"
    expected_exit_kinds = (
        ("EXIT_IF", "DEOPT_IF", action_exit_kind)
        if template.proof_backend == "unpack-exact-list"
        else ("EXIT_IF", action_exit_kind)
    )
    if tuple(guard.exit_kind for guard in rule.guards) != expected_exit_kinds:
        return False, "unpack guard exit kinds changed"
    if rule.parts != _expected_parts(template):
        return False, "unpack stack/cache protocol changed"
    expected_output_arity = 1 if template.sequence_arity_mode == "dynamic" else 2
    if rule.action.input_arity != 1 or rule.action.output_arity != expected_output_arity:
        return False, "unpack action arity diverges from its macro stack protocol"
    if rule.action.semantic_features != template.required_action_features:
        return False, (
            f"fast-action features are {rule.action.semantic_features!r}, expected "
            f"{template.required_action_features!r}"
        )
    if rule.runtime_effects:
        return False, "unpack gained an unmodeled runtime effect"
    if any(item.classification != "specialization_guard" for item in rule.exits):
        return False, "unpack gained a non-guard exit"
    actual_exits = tuple(item.exit_kind for item in rule.exits)
    if actual_exits != expected_exit_kinds:
        return False, "unpack exit profile differs from its guards"
    return True, "matched"
