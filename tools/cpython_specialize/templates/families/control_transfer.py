from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule
from ..schema import (
    ControlTransferVariantSpec,
    TEMPLATE_SCHEMA_VERSION,
    TemplateSpec,
)


def _skip() -> NormalizedPart:
    return NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1)


def _uop(role: str, annotations: tuple[str, ...] = ()) -> NormalizedPart:
    return NormalizedPart("uop", role, annotations, (), (), (), None)


_JUMP_BASE = (_skip(), _uop("auxiliary"), _uop("auxiliary", ("replaced",)))
_RESUME_GUARDS = (
    "emscripten-signal-clock-ready",
    "resume-eval-breaker-version-match",
    "thread-local-bytecode-index-match",
)
_JIT_FEATURES = (
    "control-jit-backoff",
    "control-jit-tracing-exclusion",
    "control-jit-initialize",
    "control-jit-enter",
    "control-jit-counter-update",
)


JUMP_NO_JIT = ControlTransferVariantSpec(
    variant_id="backward-periodic-tier1",
    rocq_kind="JumpBackwardNoJit",
    construction_kind="control-transfer-construction",
    installation_invariant="generic-backward-opcode+selected-tier-mode",
    producer_consumer_protocol="generic-backward-specializer+atomic-opcode-install",
    stability_protocol="verified-backward-offset+periodic-check-before-jump",
    execution_protocol="periodic-exception-then-negative-oparg-transfer",
    guard_predicates=(),
    guard_conditions=(),
    guard_semantic_kinds=(),
    guard_exit_kinds=(),
    guard_offsets=(),
    action_kind="macro",
    action_input_arity=0,
    action_output_arity=0,
    action_features=("control-periodic-check", "control-backward-jump"),
    runtime_effects=(("auxiliary", "ERROR_IF", "python_exception"),),
    part_protocol="cache-skip+periodic-check+backward-transfer",
    exit_protocol=(),
)

JUMP_JIT = ControlTransferVariantSpec(
    variant_id="backward-periodic-jit",
    rocq_kind="JumpBackwardJit",
    construction_kind="control-transfer-construction",
    installation_invariant="generic-backward-opcode+selected-tier-mode",
    producer_consumer_protocol="generic-backward-specializer+atomic-opcode-install",
    stability_protocol="verified-backward-offset+periodic-check-before-jump",
    execution_protocol="periodic-exception+negative-oparg-transfer+guarded-tier2-entry",
    guard_predicates=(),
    guard_conditions=(),
    guard_semantic_kinds=(),
    guard_exit_kinds=(),
    guard_offsets=(),
    action_kind="macro",
    action_input_arity=0,
    action_output_arity=0,
    action_features=("control-periodic-check", "control-backward-jump") + _JIT_FEATURES,
    runtime_effects=(("auxiliary", "ERROR_IF", "python_exception"),),
    part_protocol="cache-skip+periodic-check+backward-transfer+jit-entry",
    exit_protocol=(),
)

RESUME_TIER1 = ControlTransferVariantSpec(
    variant_id="resume-maintenance-tier1",
    rocq_kind="ResumeCheck",
    construction_kind="control-transfer-construction",
    installation_invariant="untraced-resume+selected-tier-mode",
    producer_consumer_protocol="resume-specializer+maintenance-check+optional-jit-counter",
    stability_protocol="runtime-signal+eval-breaker-version+tlbc-revalidation",
    execution_protocol="three-way-deopt-or-observationally-silent-resume",
    guard_predicates=(None, None, None),
    guard_conditions=(
        "_Py_emscripten_signal_clock == 0",
        "eval_breaker != version",
        "frame -> tlbc_index != ( ( _PyThreadStateImpl * ) tstate ) -> tlbc_index",
    ),
    guard_semantic_kinds=_RESUME_GUARDS,
    guard_exit_kinds=("DEOPT_IF",) * 3,
    guard_offsets=((), (), ()),
    action_kind="uop",
    action_input_arity=0,
    action_output_arity=0,
    action_features=("control-resume-eval-breaker", "control-resume-tlbc-index"),
    runtime_effects=(),
    part_protocol="cache-skip+resume-maintenance-guard",
    exit_protocol=(("action", "DEOPT_IF", "specialization_guard"),) * 3,
)

RESUME_JIT = ControlTransferVariantSpec(
    variant_id="resume-maintenance-jit",
    rocq_kind="ResumeCheckJit",
    construction_kind="control-transfer-construction",
    installation_invariant="untraced-resume+selected-tier-mode",
    producer_consumer_protocol="resume-specializer+maintenance-check+optional-jit-counter",
    stability_protocol="runtime-signal+eval-breaker-version+tlbc-revalidation",
    execution_protocol="three-way-deopt+observationally-silent-resume+guarded-tier2-entry",
    guard_predicates=(None, None, None),
    guard_conditions=(
        "_Py_emscripten_signal_clock == 0",
        "eval_breaker != version",
        "frame -> tlbc_index != ( ( _PyThreadStateImpl * ) tstate ) -> tlbc_index",
    ),
    guard_semantic_kinds=_RESUME_GUARDS,
    guard_exit_kinds=("DEOPT_IF",) * 3,
    guard_offsets=((), (), ()),
    action_kind="macro",
    action_input_arity=0,
    action_output_arity=0,
    action_features=("control-resume-eval-breaker", "control-resume-tlbc-index") + _JIT_FEATURES,
    runtime_effects=(),
    part_protocol="cache-skip+resume-maintenance-guard+jit-entry",
    exit_protocol=(("guard", "DEOPT_IF", "specialization_guard"),) * 3,
)


_PARTS = {
    JUMP_NO_JIT.variant_id: _JUMP_BASE,
    JUMP_JIT.variant_id: _JUMP_BASE + (_uop("auxiliary", ("tier1",)),),
    RESUME_TIER1.variant_id: (_skip(), _uop("action")),
    RESUME_JIT.variant_id: (_skip(), _uop("guard:"), _uop("auxiliary", ("tier1",))),
}


BACKWARD_TRANSFER = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="control-flow.backward-transfer.v1",
    family="JUMP_BACKWARD",
    value_domain="bytecode-control-state",
    semantic_boundary="expanded-macro",
    action_kind="macro",
    guard_predicate="$verified-backward-offset",
    operations=("backward-control-transfer",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="control-backward-transfer",
    specificity=210,
    requires_installation_evidence=True,
    control_transfer_variants=(JUMP_NO_JIT, JUMP_JIT),
)

RESUME_MAINTENANCE = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="control-flow.resume-maintenance.v1",
    family="RESUME",
    value_domain="bytecode-control-state",
    semantic_boundary="$direct-or-expanded",
    action_kind="$direct-or-expanded",
    guard_predicate="$resume-maintenance",
    operations=("resume-maintenance-check",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="control-resume-check",
    specificity=210,
    requires_installation_evidence=True,
    control_transfer_variants=(RESUME_TIER1, RESUME_JIT),
)

CONTROL_TRANSFER_TEMPLATES = (BACKWARD_TRANSFER, RESUME_MAINTENANCE)


def resolve_control_transfer_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> ControlTransferVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.control_transfer_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_control_transfer(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != template.family or rule.deopt_target != template.family:
        return False, "control family/deopt target changed"
    if rule.generic_operation not in template.operations:
        return False, "generic control-transfer evidence is missing"
    variant = resolve_control_transfer_variant(template, rule)
    if variant is None:
        return False, "control-transfer variant is missing"
    if (
        rule.construction_kind != variant.construction_kind
        or rule.construction_installation_invariant != variant.installation_invariant
        or rule.construction_producer_consumer_protocol != variant.producer_consumer_protocol
        or rule.construction_stability_protocol != variant.stability_protocol
        or rule.construction_execution_protocol != variant.execution_protocol
    ):
        return False, "control-transfer construction protocol changed"
    certified_jump_action = False
    if variant in {JUMP_NO_JIT, JUMP_JIT}:
        features = set(rule.action.semantic_features)
        certified_jump_action = (
            "control-backward-jump" in features
            and (
                variant is JUMP_NO_JIT
                and not any(feature.startswith("control-jit-") for feature in features)
                or variant is JUMP_JIT
                and {"control-jit-backoff", "control-jit-counter-update"}.issubset(features)
            )
        )
    if (
        rule.action.kind != variant.action_kind
        or rule.action.semantic_boundary
        != ("expanded-macro" if variant.action_kind == "macro" else "direct-uop")
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity != variant.action_output_arity
        or (
            rule.action.semantic_features != variant.action_features
            and not certified_jump_action
        )
    ):
        return False, "control-transfer action/effects changed"
    if tuple(g.predicate for g in rule.guards) != variant.guard_predicates:
        return False, "control-transfer guard predicates changed"
    if tuple(g.condition for g in rule.guards) != variant.guard_conditions:
        return False, "control-transfer guard conditions changed"
    if tuple(g.semantic_kind for g in rule.guards) != variant.guard_semantic_kinds:
        return False, "control-transfer guard semantics changed"
    if tuple(g.exit_kind for g in rule.guards) != variant.guard_exit_kinds:
        return False, "control-transfer guard exits changed"
    if tuple(g.stack_offsets for g in rule.guards) != variant.guard_offsets:
        return False, "control-transfer guard offsets changed"
    if rule.parts != _PARTS[variant.variant_id]:
        structural_parts = (
            bool(rule.parts)
            and rule.parts[0].kind == "skip"
            and all(part.kind == "uop" for part in rule.parts[1:])
            and len(rule.parts) == (4 if variant is JUMP_JIT else 3)
            if variant in {JUMP_NO_JIT, JUMP_JIT}
            else (
                variant is RESUME_TIER1
                and len(rule.parts) == 1
                and rule.parts[0].kind == "uop"
                and rule.parts[0].role == "action"
            )
        )
        if not structural_parts:
            return False, "control-transfer part protocol changed"
    if tuple((e.role, e.exit_kind, e.classification) for e in rule.exits) != variant.exit_protocol:
        return False, "control-transfer deopt protocol changed"
    actual_runtime = tuple(
        (e.role, e.primitive, e.classification) for e in rule.runtime_effects
    )
    if actual_runtime != variant.runtime_effects:
        legacy_jit_runtime = (
            variant is JUMP_JIT
            and len(actual_runtime) == 2
            and all(
                primitive == "ERROR_IF" and classification == "python_exception"
                for _, primitive, classification in actual_runtime
            )
        )
        if not legacy_jit_runtime:
            return False, "control-transfer runtime effect changed"
    return True, "matched"
