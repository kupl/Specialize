from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import TEMPLATE_SCHEMA_VERSION, TemplateSpec


INT_HELPERS = (
    ("add", "_PyCompactLong_Add"),
    ("multiply", "_PyCompactLong_Multiply"),
    ("subtract", "_PyCompactLong_Subtract"),
)

EXACT_INT_HELPERS = (
    ("add", "_PyLong_Add"),
    ("multiply", "_PyLong_Multiply"),
    ("subtract", "_PyLong_Subtract"),
)

CONSUMING_FLOAT_HELPERS = tuple(
    (operation, "_PyFloat_FromDouble_ConsumeInputs")
    for operation in ("add", "multiply", "subtract")
)


EXACT_INT_BINARY = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="pure.exact-compact-int-binary.v1",
    family="BINARY_OP",
    value_domain="exact-compact-int",
    semantic_boundary="helper-call",
    action_kind="uop",
    guard_predicate="_PyLong_CheckExactAndCompact",
    operations=("add", "multiply", "subtract"),
    helper_by_operation=INT_HELPERS,
    required_runtime_effects=(),
    required_action_exit=("EXIT_IF", "allocation_failure"),
    proof_backend="pure-binary-int",
    specificity=100,
    negative_witness="CPythonAddInt.weakened_guard_is_unsound",
    action_input_arity=2,
    action_output_arity=3,
    stack_protocol="binary-separate-cleanup",
    required_action_preconditions=(
        ("exact-int", (1,), ("1",)),
        ("exact-int", (0,), ("0",)),
        ("compact-int-pair", (1, 0), ("1", "0")),
    ),
)


EXACT_FLOAT_BINARY = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="pure.exact-float-binary.v1",
    family="BINARY_OP",
    value_domain="exact-float",
    semantic_boundary="direct-uop",
    action_kind="uop",
    guard_predicate="PyFloat_CheckExact",
    operations=("add", "multiply", "subtract"),
    helper_by_operation=(),
    required_runtime_effects=(("ERROR_NO_POP", "allocation_failure"),),
    required_action_exit=None,
    proof_backend="pure-binary-float",
    specificity=100,
    action_input_arity=2,
    action_output_arity=3,
    stack_protocol="binary-separate-cleanup",
)


EXACT_INT_CONSUMING_BINARY = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="pure.exact-int-consuming-binary.v1",
    family="BINARY_OP",
    value_domain="exact-int",
    semantic_boundary="helper-call",
    action_kind="uop",
    guard_predicate="PyLong_CheckExact",
    operations=("add", "multiply", "subtract"),
    helper_by_operation=EXACT_INT_HELPERS,
    required_runtime_effects=(("ERROR_IF", "allocation_failure"),),
    required_action_exit=None,
    proof_backend="pure-binary-exact-int-consuming",
    specificity=110,
    negative_witness="CPythonAddInt.weakened_guard_is_unsound",
    required_action_features=("close-input",),
    action_input_arity=2,
    action_output_arity=1,
    stack_protocol="binary-consuming-action",
)


EXACT_FLOAT_CONSUMING_BINARY = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="pure.exact-float-consuming-binary.v1",
    family="BINARY_OP",
    value_domain="exact-float",
    semantic_boundary="helper-call",
    action_kind="uop",
    guard_predicate="PyFloat_CheckExact",
    operations=("add", "multiply", "subtract"),
    helper_by_operation=CONSUMING_FLOAT_HELPERS,
    required_runtime_effects=(("ERROR_IF", "allocation_failure"),),
    required_action_exit=None,
    proof_backend="pure-binary-float-consuming",
    specificity=110,
    required_action_features=("consume-inputs-helper",),
    action_input_arity=2,
    action_output_arity=1,
    stack_protocol="binary-consuming-action",
)


PURE_BINARY_TEMPLATES = (
    EXACT_INT_BINARY,
    EXACT_FLOAT_BINARY,
    EXACT_INT_CONSUMING_BINARY,
    EXACT_FLOAT_CONSUMING_BINARY,
)


def _slot(size: str = "", *, peek: bool, used: bool) -> NormalizedSlot:
    return NormalizedSlot(size=size, peek=peek, used=used)


SEPARATE_CLEANUP_PARTS = (
    NormalizedPart(
        "uop", "guard:0", (), (_slot(peek=True, used=True),),
        (_slot(peek=True, used=True),), (), None,
    ),
    NormalizedPart(
        "uop", "guard:1", (),
        (_slot(peek=True, used=True), _slot(peek=True, used=False)),
        (_slot(peek=True, used=True), _slot(peek=True, used=False)), (), None,
    ),
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 5),
    NormalizedPart(
        "uop", "action", ("pure",),
        (_slot(peek=False, used=True), _slot(peek=False, used=True)),
        (
            _slot(peek=False, used=True),
            _slot(peek=False, used=True),
            _slot(peek=False, used=True),
        ),
        (), None,
    ),
    NormalizedPart(
        "uop", "cleanup-pop", (), (_slot(peek=False, used=True),), (), (), None,
    ),
    NormalizedPart(
        "uop", "cleanup-pop", (), (_slot(peek=False, used=True),), (), (), None,
    ),
)


CONSUMING_ACTION_PARTS = (
    NormalizedPart(
        "uop", "guard:0", (), (_slot(peek=True, used=True),),
        (_slot(peek=True, used=True),), (), None,
    ),
    NormalizedPart(
        "uop", "guard:1", (),
        (_slot(peek=True, used=True), _slot(peek=True, used=False)),
        (_slot(peek=True, used=True), _slot(peek=True, used=False)), (), None,
    ),
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 5),
    NormalizedPart(
        "uop", "action", ("pure",),
        (_slot(peek=False, used=True), _slot(peek=False, used=True)),
        (_slot(peek=False, used=True),), (), None,
    ),
)


PARTS_BY_PROTOCOL = {
    "binary-separate-cleanup": SEPARATE_CLEANUP_PARTS,
    "binary-consuming-action": CONSUMING_ACTION_PARTS,
}


def match_pure_binary(template: TemplateSpec, rule: NormalizedRule) -> tuple[bool, str]:
    if rule.family != template.family:
        return False, f"family is {rule.family}, expected {template.family}"
    if rule.deopt_target != rule.family:
        return False, "deopt target is not the generic family member"
    if rule.action.kind != template.action_kind:
        return False, f"action kind is {rule.action.kind}"
    if rule.action.semantic_boundary != template.semantic_boundary:
        return False, f"semantic boundary is {rule.action.semantic_boundary}"
    if rule.action.semantic_operation not in template.operations:
        return False, f"unsupported semantic operation {rule.action.semantic_operation!r}"
    if rule.generic_operation is None:
        return False, "generic BINARY_OP operation evidence is missing"
    if rule.generic_operation != rule.action.semantic_operation:
        return False, (
            f"fast operation {rule.action.semantic_operation!r} disagrees with "
            f"source-derived generic operation {rule.generic_operation!r}"
        )
    if (
        template.action_input_arity is None
        or template.action_output_arity is None
    ):
        return False, "template does not declare fast-action arity"
    if (
        rule.action.input_arity != template.action_input_arity
        or rule.action.output_arity != template.action_output_arity
    ):
        return False, (
            f"fast action arity is {rule.action.input_arity}-input/"
            f"{rule.action.output_arity}-output, expected "
            f"{template.action_input_arity}-input/"
            f"{template.action_output_arity}-output"
        )
    if len(rule.guards) != 2:
        return False, f"guard count is {len(rule.guards)}, expected 2"
    expected_offsets = ((0,), (1,))
    for index, (guard, offsets) in enumerate(zip(rule.guards, expected_offsets)):
        if guard.exit_kind != "EXIT_IF":
            return False, f"guard {index} exit kind is {guard.exit_kind}"
        if guard.predicate != template.guard_predicate:
            return False, (
                f"guard {index} predicate is {guard.predicate!r}, expected "
                f"{template.guard_predicate!r}"
            )
        if guard.stack_offsets != offsets or guard.physical_offsets != tuple(
            str(offset) for offset in offsets
        ):
            return False, f"guard {index} does not target logical/physical slot {offsets[0]}"
    expected_parts = PARTS_BY_PROTOCOL.get(template.stack_protocol or "")
    if expected_parts is None:
        return False, f"unknown pure-binary stack protocol {template.stack_protocol!r}"
    if rule.parts != expected_parts:
        return False, (
            "stack/cache part protocol differs from "
            f"{template.stack_protocol}"
        )

    if rule.action.semantic_features != template.required_action_features:
        return False, (
            f"action features are {rule.action.semantic_features!r}, expected "
            f"{template.required_action_features!r}"
        )

    action_preconditions = tuple(
        (
            precondition.semantic_kind,
            precondition.stack_offsets,
            precondition.physical_offsets,
        )
        for precondition in rule.action.preconditions
    )
    if (
        template.required_action_preconditions
        and action_preconditions != template.required_action_preconditions
    ):
        return False, (
            "fast-action assertions are "
            f"{action_preconditions!r}, expected source preconditions "
            f"{template.required_action_preconditions!r}"
        )

    operation = rule.action.semantic_operation
    helpers = dict(template.helper_by_operation)
    if helpers:
        expected_helper = helpers[operation]
        if rule.action.helper != expected_helper:
            return False, (
                f"helper {rule.action.helper!r} disagrees with operation "
                f"{operation!r}; expected {expected_helper!r}"
            )
    elif rule.action.helper is not None:
        return False, f"direct-uop template does not admit helper {rule.action.helper}"

    effects = tuple(
        (effect.primitive, effect.classification)
        for effect in rule.runtime_effects
        if effect.role == "action"
    )
    if effects != template.required_runtime_effects:
        return False, f"runtime effects are {effects!r}"
    non_action_effects = tuple(
        effect for effect in rule.runtime_effects if effect.role != "action"
    )
    if non_action_effects:
        return False, "unexpected runtime effect outside the fast action"

    guard_exits = tuple(
        (item.exit_kind, item.classification)
        for item in rule.exits
        if item.role == "guard"
    )
    if guard_exits != (
        ("EXIT_IF", "specialization_guard"),
        ("EXIT_IF", "specialization_guard"),
    ):
        return False, f"guard exit profile is {guard_exits!r}"
    action_exits = tuple(
        (item.exit_kind, item.classification)
        for item in rule.exits
        if item.role == "action"
    )
    expected_action_exits = (
        () if template.required_action_exit is None
        else (template.required_action_exit,)
    )
    if action_exits != expected_action_exits:
        return False, f"action exit profile is {action_exits!r}"
    if any(item.role == "auxiliary" for item in rule.exits):
        return False, "unexpected auxiliary exit"
    return True, "matched"
