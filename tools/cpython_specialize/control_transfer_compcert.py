"""CompCert evidence for guard-selected tier-1 control-flow routes.

The generic family first selects a tier mode and redispatches.  This module
normalizes only the route reachable under that installer choice and the
specialized runtime guard: periodic exception/backward target for tier-1
backward jumps, or silent continuation for tier-1 RESUME maintenance.  It
keeps source-to-quotient adequacy facts explicit and refuses JIT variants,
whose tier-2 entry needs a different observation model.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
import re
import shutil

from .compcert_bridge import (
    GUARD_SELECTED_CONTROL_TRANSFER_CLIGHT_EVIDENCE_SCHEMA_VERSION,
    GUARD_SELECTED_CONTROL_TRANSFER_OBSERVATION_MODEL_ID,
    GUARD_SELECTED_RESUME_MAINTENANCE_OBSERVATION_MODEL_ID,
    CompCertBridgeError,
    CompCertToolchain,
    GuardSelectedControlTransferClightEvidence,
    _ALLOWED_COMPCERT_AXIOMS,
    _digest,
    _run,
    _sha256_file,
    render_identical_action_certificate,
)
from .generic_path_ir import (
    GenericPathIR,
    extract_construction_guard_directed_generic_path,
)
from .ir import SpecializationRule, UopPart
from .templates.evidence import (
    ConstructionEvidence,
    construction_evidence_is_coherent,
)


CONTROL_TRANSFER_SOURCE_NORMALIZATION_PROFILE = (
    "cpython.control.guard-selected-periodic+backward-target.v1"
)
RESUME_MAINTENANCE_SOURCE_NORMALIZATION_PROFILE = (
    "cpython.control.guard-selected-resume-maintenance.v1"
)
_OFFSET_FRONTIER = (
    "the bytecode verifier and instruction decoder establish oparg <= the "
    "current instruction offset for backward jumps"
)
_RESUME_FRONTIERS = (
    "matching eval-breaker/instrumentation/TLBC checks make the omitted "
    "generic RESUME maintenance observationally silent",
    "free-threaded bytecode replacement and Emscripten signal-clock mutation "
    "are represented only by their extracted guards",
)


@dataclass(frozen=True)
class _ControlTransferProfile:
    construction_kind: str
    evidence_variant: str
    source_profile: str
    generic_operation: str
    execution_protocol: str
    required_features: frozenset[str]
    forbidden_feature_prefixes: tuple[str, ...]
    frontier_contracts: tuple[str, ...]
    guard_scope: str
    control_normalization: str
    stack_observation: str
    rocq_module_name: str
    action_kind: str
    guard_conditions: tuple[str, ...]
    guard_semantic_kinds: tuple[str, ...]
    runtime_protocol: tuple[tuple[str, str, str], ...]
    member_roles: tuple[str, ...]
    source_normalization_profile: str
    observation_model_id: str
    clight_stem: str
    normalization_source_files: tuple[str, ...]


_TIER1_BACKWARD = _ControlTransferProfile(
    construction_kind="control-transfer-construction",
    evidence_variant="backward-periodic-tier1",
    source_profile="periodic-backward-tier1",
    generic_operation="backward-control-transfer",
    execution_protocol="periodic-exception-then-negative-oparg-transfer",
    required_features=frozenset({
        "control-periodic-check",
        "control-backward-jump",
    }),
    forbidden_feature_prefixes=("control-jit-",),
    frontier_contracts=(_OFFSET_FRONTIER,),
    guard_scope="installer-selected-non-jit-backward-route-only",
    control_normalization=(
        "same-periodic-call+python-exception-or-current-offset-minus-oparg"
    ),
    stack_observation="zero-input+zero-output+periodic-before-transfer",
    rocq_module_name="JumpBackwardNoJitCompCertExtracted",
    action_kind="macro",
    guard_conditions=(),
    guard_semantic_kinds=(),
    runtime_protocol=(("auxiliary", "ERROR_IF", "python_exception"),),
    member_roles=("periodic-check", "backward-target"),
    source_normalization_profile=(
        CONTROL_TRANSFER_SOURCE_NORMALIZATION_PROFILE
    ),
    observation_model_id=(
        GUARD_SELECTED_CONTROL_TRANSFER_OBSERVATION_MODEL_ID
    ),
    clight_stem="GuardSelectedControlTransferClight",
    normalization_source_files=("Python/bytecodes.c",),
)

_TIER1_RESUME = _ControlTransferProfile(
    construction_kind="control-transfer-construction",
    evidence_variant="resume-maintenance-tier1",
    source_profile="resume-maintenance-tier1",
    generic_operation="resume-maintenance-check",
    execution_protocol="three-way-deopt-or-observationally-silent-resume",
    required_features=frozenset({
        "control-resume-eval-breaker",
        "control-resume-tlbc-index",
    }),
    forbidden_feature_prefixes=("control-jit-",),
    frontier_contracts=_RESUME_FRONTIERS,
    guard_scope=(
        "installer-selected-tier1-resume+all-runtime-deopt-guards-true"
    ),
    control_normalization=(
        "same-guard-selected-observationally-silent-resume-continuation"
    ),
    stack_observation="zero-input+zero-output+no-python-visible-stack-change",
    rocq_module_name="ResumeCheckCompCertExtracted",
    action_kind="uop",
    guard_conditions=(
        "_Py_emscripten_signal_clock == 0",
        "eval_breaker != version",
        "frame -> tlbc_index != ( ( _PyThreadStateImpl * ) tstate ) -> "
        "tlbc_index",
    ),
    guard_semantic_kinds=(
        "emscripten-signal-clock-ready",
        "resume-eval-breaker-version-match",
        "thread-local-bytecode-index-match",
    ),
    runtime_protocol=(),
    member_roles=("resume-maintenance",),
    source_normalization_profile=(
        RESUME_MAINTENANCE_SOURCE_NORMALIZATION_PROFILE
    ),
    observation_model_id=(
        GUARD_SELECTED_RESUME_MAINTENANCE_OBSERVATION_MODEL_ID
    ),
    clight_stem="GuardSelectedResumeMaintenanceClight",
    normalization_source_files=(
        "Python/bytecodes.c",
        "Python/specialize.c",
    ),
)

_CONTROL_TRANSFER_PROFILES = (_TIER1_BACKWARD, _TIER1_RESUME)


def _profile(
    rule: SpecializationRule,
    evidence: ConstructionEvidence | None,
) -> _ControlTransferProfile | None:
    if (
        evidence is None
        or not construction_evidence_is_coherent(evidence, rule)
        or rule.family != rule.deopt.target
        or rule.fast_action.helper is not None
        or rule.fast_action.semantic_operation is not None
        or rule.fast_action.inputs
        or rule.fast_action.outputs
    ):
        return None
    from .templates.normalize import normalize_rule

    normalized = normalize_rule(rule)
    features = frozenset(normalized.action.semantic_features)
    runtime_protocol = tuple(
        (effect.role, effect.primitive, effect.classification)
        for effect in normalized.runtime_effects
    )
    guard_conditions = tuple(guard.condition for guard in rule.guards)
    guard_semantic_kinds = tuple(
        guard.semantic_kind for guard in normalized.guards
    )
    matches = tuple(
        profile
        for profile in _CONTROL_TRANSFER_PROFILES
        if evidence.evidence_kind == profile.construction_kind
        and evidence.variant_id == profile.evidence_variant
        and evidence.generic_operation == profile.generic_operation
        and evidence.execution_protocol == profile.execution_protocol
        and evidence.remaining_contracts == profile.frontier_contracts
        and rule.fast_action.kind == profile.action_kind
        and guard_conditions == profile.guard_conditions
        and guard_semantic_kinds == profile.guard_semantic_kinds
        and all(guard.exit_kind == "DEOPT_IF" for guard in rule.guards)
        and profile.required_features <= features
        and not any(
            feature.startswith(prefix)
            for feature in features
            for prefix in profile.forbidden_feature_prefixes
        )
        and runtime_protocol == profile.runtime_protocol
    )
    if len(matches) != 1:
        return None
    profile = matches[0]
    if profile is _TIER1_BACKWARD and not (
        "check_periodics" in rule.fast_action.body
        and "JUMPBY" in rule.fast_action.body
        and "INSTR_OFFSET" in rule.fast_action.body
    ):
        return None
    if profile is _TIER1_RESUME and not (
        "_Py_atomic_load_uintptr_relaxed" in rule.fast_action.body
        and "FT_ATOMIC_LOAD_UINTPTR_ACQUIRE" in rule.fast_action.body
        and "_PY_EVAL_EVENTS_MASK" in rule.fast_action.body
        and rule.fast_action.body.count("DEOPT_IF") == 3
    ):
        return None
    return profile


def _macro_components(
    rule: SpecializationRule,
    profile: _ControlTransferProfile,
) -> tuple[object, tuple[tuple[str, UopPart], ...]]:
    from .templates.macro_effect_ir import compose_macro_effect
    from .templates.normalize import normalize_rule

    result = compose_macro_effect(normalize_rule(rule))
    parts = tuple(part for part in rule.parts if isinstance(part, UopPart))
    if profile is _TIER1_RESUME:
        action = tuple(
            part for part in parts if part.name == rule.fast_action.uop
        )
        if (
            result.status != "ready"
            or result.effect is None
            or len(parts) != 1
            or len(action) != 1
            or result.effect.input_extent.key() != (0, 0, 0)
            or result.effect.output_extent.key() != (0, 0, 0)
            or result.effect.realization_kind != "consuming-action"
            or result.effect.action_member_count != 1
            or result.effect.cleanup_member_count != 0
            or result.effect.auxiliary_member_count != 0
            or result.effect.guard_member_count != 0
            or result.effect.cache_skip_width != 1
        ):
            raise CompCertBridgeError(
                "control-flow macro lost its guarded RESUME tier-1 shape"
            )
        return result.effect, (("resume-maintenance", action[0]),)
    periodic = tuple(
        part
        for part in parts
        if "check_periodics" in part.body_text and "ERROR_IF" in part.body_text
    )
    backward = tuple(
        part
        for part in parts
        if "JUMPBY" in part.body_text and "INSTR_OFFSET" in part.body_text
    )
    if (
        result.status != "ready"
        or result.effect is None
        or len(parts) != 2
        or len(periodic) != 1
        or len(backward) != 1
        or periodic[0] is backward[0]
        or result.effect.input_extent.key() != (0, 0, 0)
        or result.effect.output_extent.key() != (0, 0, 0)
        or result.effect.realization_kind != "expanded-sequence"
        or result.effect.action_member_count != 0
        or result.effect.cleanup_member_count != 0
        or result.effect.auxiliary_member_count != 2
        or result.effect.guard_member_count != 0
        or result.effect.cache_skip_width != 1
    ):
        raise CompCertBridgeError(
            "control-transfer macro lost its periodic/backward tier-1 shape"
        )
    return result.effect, (
        ("periodic-check", periodic[0]),
        ("backward-target", backward[0]),
    )


def supports_guard_selected_control_transfer(
    rule: SpecializationRule,
    evidence: ConstructionEvidence | None,
) -> bool:
    """Recognize the tier-1 capability from typed effects, not names."""

    profile = _profile(rule, evidence)
    if profile is None:
        return False
    try:
        _macro_components(rule, profile)
    except CompCertBridgeError:
        return False
    return True


def _member_source_bindings(
    rule: SpecializationRule,
    profile: _ControlTransferProfile,
) -> tuple[tuple[str, str, str, int, str], ...]:
    _effect, members = _macro_components(rule, profile)
    return tuple(
        (role, part.name, rule.source.file, part.source_line, part.body_sha256)
        for role, part in members
    )


def _normalization_bindings(
    generic_path: GenericPathIR,
) -> tuple[tuple[str, str, str, int, int, str], ...]:
    steps = tuple(
        step
        for step in generic_path.steps
        if step.kind == "generic-specialized-relation"
    )
    if len(steps) < 4:
        raise CompCertBridgeError(
            "control-transfer generic path lacks the selected relation"
        )
    return tuple(
        (
            f"selected-control-route-{index}",
            step.source_symbol,
            step.source_span.source_file,
            step.source_span.start_line,
            step.source_span.end_line,
            step.source_span.content_sha256,
        )
        for index, step in enumerate(steps, start=1)
    )


def _validate_generic_path(
    rule: SpecializationRule,
    construction_evidence: ConstructionEvidence,
    generic_path: GenericPathIR,
    cpython_root: Path,
    profile: _ControlTransferProfile,
) -> None:
    current = extract_construction_guard_directed_generic_path(
        rule, cpython_root, construction_evidence
    )
    if (
        generic_path != current
        or generic_path.extraction_kind
        != "guard-directed-source-effect-slice"
        or generic_path.semantic_operation != profile.generic_operation
        or generic_path.value_domain != "control-transfer-construction"
        or generic_path.input_arity != 0
        or generic_path.output_arity != 0
        or generic_path.diagnostics
        or len(generic_path.semantic_frontier)
        != len(profile.frontier_contracts)
        or not generic_path.resolved
    ):
        raise CompCertBridgeError(
            "control transfer requires the current guard-selected source path"
        )


def render_control_transfer_slice(profile: _ControlTransferProfile) -> str:
    """Render one selected control-flow observation as two C actions."""

    if profile is _TIER1_BACKWARD:
        return """extern int _CRISCheckPeriodic(void);
extern void _CRISObservedPeriodicException(int error_code);
extern void _CRISObservedBackwardTarget(unsigned int target_offset);

int _CRISFast(unsigned int current_offset, unsigned int oparg) {
    int error_code = _CRISCheckPeriodic();
    if (error_code != 0) {
        _CRISObservedPeriodicException(error_code);
        return -1;
    }
    _CRISObservedBackwardTarget(current_offset - oparg);
    return 0;
}

int _CRISGeneric(unsigned int current_offset, unsigned int oparg) {
    int error_code = _CRISCheckPeriodic();
    if (error_code != 0) {
        _CRISObservedPeriodicException(error_code);
        return -1;
    }
    _CRISObservedBackwardTarget(current_offset - oparg);
    return 0;
}
"""
    if profile is _TIER1_RESUME:
        return """int _CRISFast(void) {
    return 0;
}

int _CRISGeneric(void) {
    return 0;
}
"""
    raise CompCertBridgeError("unknown control-flow source profile")


def build_guard_selected_control_transfer_clight_evidence(
    *,
    cpython_root: Path,
    project_root: Path,
    rule: SpecializationRule,
    construction_evidence: ConstructionEvidence,
    generic_path: GenericPathIR,
    output_dir: Path,
    toolchain: CompCertToolchain,
) -> GuardSelectedControlTransferClightEvidence:
    """Compile and kernel-check one selected tier-1 control observation."""

    profile = _profile(rule, construction_evidence)
    if profile is None or not supports_guard_selected_control_transfer(
        rule, construction_evidence
    ):
        raise CompCertBridgeError(
            "rule has no source-derived control-transfer capability"
        )
    cpython_root = cpython_root.resolve()
    project_root = project_root.resolve()
    output_dir = output_dir.resolve()
    _validate_generic_path(
        rule, construction_evidence, generic_path, cpython_root, profile
    )
    macro_effect, _members = _macro_components(rule, profile)
    bindings = _normalization_bindings(generic_path)
    member_bindings = _member_source_bindings(rule, profile)
    installation_hash = _digest({
        "variant": construction_evidence.variant_id,
        "invariant": construction_evidence.installation_invariant,
        "producer_consumer": construction_evidence.producer_consumer_protocol,
        "stability": construction_evidence.stability_protocol,
        "locations": construction_evidence.installation_locations,
        "frontiers": construction_evidence.remaining_contracts,
    })

    slice_text = render_control_transfer_slice(profile)
    stem = profile.clight_stem
    generated_dir = output_dir / "generated"
    common_dir = output_dir / "common"
    generated_dir.mkdir(parents=True, exist_ok=True)
    common_dir.mkdir(parents=True, exist_ok=True)
    c_path = generated_dir / f"{stem}.c"
    c_path.write_text(slice_text)
    clightgen_axioms = _run(
        [str(toolchain.clightgen), "-normalize", c_path.name],
        cwd=generated_dir,
    )
    clight_path = generated_dir / f"{stem}.v"
    if not clight_path.is_file():
        raise CompCertBridgeError(
            "clightgen did not produce control-transfer observation AST"
        )

    common_source = (
        project_root
        / "tools/cpython_specialize/compcert/"
        "CompCertIdenticalActionObservation.v"
    )
    if not common_source.is_file():
        raise CompCertBridgeError(
            f"common identical-action proof is missing: {common_source}"
        )
    common_copy = common_dir / common_source.name
    shutil.copyfile(common_source, common_copy)
    certificate_path = generated_dir / f"{stem}Certificate.v"
    certificate_path.write_text(
        render_identical_action_certificate(generated_module=stem)
    )
    common_axioms = _run(
        [
            str(toolchain.coqc),
            "-Q", str(common_dir), "CRISCompCert",
            common_copy.name,
        ],
        cwd=common_dir,
    )
    generated_axioms = _run(
        [
            str(toolchain.coqc),
            "-Q", str(generated_dir), "ClightGenerated",
            clight_path.name,
        ],
        cwd=generated_dir,
    )
    certificate_axioms = _run(
        [
            str(toolchain.coqc),
            "-Q", str(common_dir), "CRISCompCert",
            "-Q", str(generated_dir), "ClightGenerated",
            certificate_path.name,
        ],
        cwd=generated_dir,
    )
    evidence = GuardSelectedControlTransferClightEvidence(
        schema_version=(
            GUARD_SELECTED_CONTROL_TRANSFER_CLIGHT_EVIDENCE_SCHEMA_VERSION
        ),
        evidence_id="",
        status=(
            "clight-guard-selected-control-transfer-observation-kernel-checked"
        ),
        helper=None,
        operation=profile.generic_operation,
        value_domain="control-transfer-construction",
        construction_kind=profile.construction_kind,
        variant_id=profile.evidence_variant,
        source_profile=profile.source_profile,
        guard_scope=profile.guard_scope,
        control_normalization=profile.control_normalization,
        stack_observation=profile.stack_observation,
        rocq_module_name=profile.rocq_module_name,
        fast_entry_symbol=rule.fast_action.uop,
        generic_dispatch_symbol=rule.deopt.target,
        source_normalization_profile=(
            profile.source_normalization_profile
        ),
        source_normalization_bindings=bindings,
        action_member_source_bindings=member_bindings,
        installation_provenance=construction_evidence.installation_locations,
        installation_semantic_sha256=installation_hash,
        fast_source_file=rule.source.file,
        fast_source_line=rule.fast_action.source_line,
        fast_body_sha256=sha256(rule.fast_action.body.encode()).hexdigest(),
        macro_effect_semantic_sha256=macro_effect.semantic_sha256,
        macro_effect_source_witness_sha256=(
            macro_effect.source_witness_sha256
        ),
        macro_input_extent=macro_effect.input_extent.key(),
        macro_output_extent=macro_effect.output_extent.key(),
        retained_frontier_contracts=construction_evidence.remaining_contracts,
        generic_path_semantic_sha256=generic_path.semantic_sha256,
        generic_path_binding_sha256=generic_path.binding_sha256,
        observation_model_id=(
            profile.observation_model_id
        ),
        compcert_version=toolchain.version,
        clightgen_executable_sha256=_sha256_file(toolchain.clightgen),
        combined_slice_sha256=sha256(slice_text.encode()).hexdigest(),
        clight_ast_sha256=_sha256_file(clight_path),
        rocq_common_proof_sha256=_sha256_file(common_copy),
        rocq_common_proof_module=common_copy.stem,
        rocq_certificate_sha256=_sha256_file(certificate_path),
        rocq_certificate_module=certificate_path.stem,
        rocq_fast_generic_identity_theorem=(
            "extracted_fast_generic_clight_identity"
        ),
        rocq_checked_pair="extracted_checked_identical_action_pair",
        rocq_globalenv="extracted_action_globalenv",
        rocq_fast_globalenv_theorem="extracted_fast_globalenv_binding",
        rocq_generic_globalenv_theorem="extracted_generic_globalenv_binding",
        rocq_relational_theorem="extracted_action_execution_agreement",
        rocq_axioms=tuple(sorted(
            set(clightgen_axioms)
            | set(common_axioms)
            | set(generated_axioms)
            | set(certificate_axioms)
        )),
        contract_derivation_ready=True,
    )
    evidence = replace(evidence, evidence_id=evidence.expected_evidence_id())
    validate_guard_selected_control_transfer_clight_evidence(evidence)
    return evidence


def validate_guard_selected_control_transfer_clight_evidence(
    evidence: GuardSelectedControlTransferClightEvidence,
) -> None:
    profile = _profile_from_evidence(evidence)
    sha256_pattern = re.compile(r"[0-9a-f]{64}")
    hashes = (
        evidence.installation_semantic_sha256,
        evidence.fast_body_sha256,
        evidence.macro_effect_semantic_sha256,
        evidence.macro_effect_source_witness_sha256,
        evidence.generic_path_semantic_sha256,
        evidence.generic_path_binding_sha256,
        evidence.clightgen_executable_sha256,
        evidence.combined_slice_sha256,
        evidence.clight_ast_sha256,
        evidence.rocq_common_proof_sha256,
        evidence.rocq_certificate_sha256,
    )
    roles = tuple(item[0] for item in evidence.source_normalization_bindings)
    member_roles = tuple(
        item[0] for item in evidence.action_member_source_bindings
    )
    if (
        evidence.schema_version
        != GUARD_SELECTED_CONTROL_TRANSFER_CLIGHT_EVIDENCE_SCHEMA_VERSION
        or evidence.status
        != "clight-guard-selected-control-transfer-observation-kernel-checked"
        or evidence.helper is not None
        or evidence.operation != profile.generic_operation
        or evidence.value_domain != "control-transfer-construction"
        or evidence.construction_kind != profile.construction_kind
        or evidence.variant_id != profile.evidence_variant
        or evidence.source_profile != profile.source_profile
        or evidence.guard_scope != profile.guard_scope
        or evidence.control_normalization != profile.control_normalization
        or evidence.stack_observation != profile.stack_observation
        or evidence.rocq_module_name != profile.rocq_module_name
        or evidence.fast_entry_symbol == evidence.generic_dispatch_symbol
        or evidence.source_normalization_profile
        != profile.source_normalization_profile
        or len(evidence.source_normalization_bindings) < 4
        or len(set(roles)) != len(roles)
        or any(
            source_file not in profile.normalization_source_files
            or start < 1
            or end < start
            or sha256_pattern.fullmatch(content_hash) is None
            for _role, _symbol, source_file, start, end, content_hash
            in evidence.source_normalization_bindings
        )
        or member_roles != profile.member_roles
        or any(
            source_file != evidence.fast_source_file
            or source_line < 1
            or sha256_pattern.fullmatch(content_hash) is None
            for _role, _uop, source_file, source_line, content_hash
            in evidence.action_member_source_bindings
        )
        or not evidence.installation_provenance
        or evidence.fast_source_file != "Python/bytecodes.c"
        or evidence.fast_source_line < 1
        or evidence.macro_input_extent != (0, 0, 0)
        or evidence.macro_output_extent != (0, 0, 0)
        or evidence.retained_frontier_contracts
        != profile.frontier_contracts
        or evidence.observation_model_id
        != profile.observation_model_id
        or evidence.rocq_common_proof_module
        != "CompCertIdenticalActionObservation"
        or evidence.rocq_fast_generic_identity_theorem
        != "extracted_fast_generic_clight_identity"
        or evidence.rocq_checked_pair
        != "extracted_checked_identical_action_pair"
        or evidence.rocq_globalenv != "extracted_action_globalenv"
        or evidence.rocq_fast_globalenv_theorem
        != "extracted_fast_globalenv_binding"
        or evidence.rocq_generic_globalenv_theorem
        != "extracted_generic_globalenv_binding"
        or evidence.rocq_relational_theorem
        != "extracted_action_execution_agreement"
        or any(sha256_pattern.fullmatch(item) is None for item in hashes)
        or not set(evidence.rocq_axioms) <= _ALLOWED_COMPCERT_AXIOMS
        or not evidence.contract_derivation_ready
        or evidence.evidence_id != evidence.expected_evidence_id()
    ):
        raise CompCertBridgeError(
            "invalid or overstated guard-selected control-transfer receipt"
        )


def validate_guard_selected_control_transfer_macro_binding(
    rule: SpecializationRule,
    evidence: GuardSelectedControlTransferClightEvidence,
) -> None:
    validate_guard_selected_control_transfer_clight_evidence(evidence)
    profile = _profile_from_evidence(evidence)
    current_profile = _profile_for_bound_rule(rule, evidence, profile)
    macro_effect, _members = _macro_components(rule, current_profile)
    derived_contract = (
        "compcert-guard-selected-control-transfer:" + evidence.evidence_id
    )
    original_contract = (
        f"trusted:macro:{rule.fast_action.uop.removeprefix('macro:')}"
        if rule.fast_action.kind == "macro"
        else f"trusted:uop:{rule.fast_action.uop}"
    )
    if (
        rule.fast_action.source_line != evidence.fast_source_line
        or sha256(rule.fast_action.body.encode()).hexdigest()
        != evidence.fast_body_sha256
        or _member_source_bindings(rule, current_profile)
        != evidence.action_member_source_bindings
        or macro_effect.semantic_sha256
        != evidence.macro_effect_semantic_sha256
        or macro_effect.source_witness_sha256
        != evidence.macro_effect_source_witness_sha256
        or macro_effect.input_extent.key() != evidence.macro_input_extent
        or macro_effect.output_extent.key() != evidence.macro_output_extent
        or rule.fast_action.trusted_contract
        not in {original_contract, derived_contract}
    ):
        raise CompCertBridgeError(
            "control-transfer Clight receipt does not bind current RuleIR"
        )


def _profile_from_evidence(
    evidence: GuardSelectedControlTransferClightEvidence,
) -> _ControlTransferProfile:
    matches = tuple(
        profile
        for profile in _CONTROL_TRANSFER_PROFILES
        if (
            evidence.construction_kind,
            evidence.variant_id,
            evidence.source_profile,
            evidence.operation,
        ) == (
            profile.construction_kind,
            profile.evidence_variant,
            profile.source_profile,
            profile.generic_operation,
        )
    )
    if len(matches) != 1:
        raise CompCertBridgeError(
            "control-transfer evidence does not select one source profile"
        )
    return matches[0]


def _profile_for_bound_rule(
    rule: SpecializationRule,
    evidence: GuardSelectedControlTransferClightEvidence,
    profile: _ControlTransferProfile,
) -> _ControlTransferProfile:
    """Recheck all profile facts without requiring the pre-bind contract."""

    # ``_profile`` accepts both the original construction contract and the
    # derived CompCert contract through ConstructionEvidence coherence, so a
    # tiny local evidence reconstruction keeps this validator independent of
    # the construction report object.
    from .templates.normalize import normalize_rule

    normalized = normalize_rule(rule)
    features = frozenset(normalized.action.semantic_features)
    guard_conditions = tuple(guard.condition for guard in rule.guards)
    guard_semantic_kinds = tuple(
        guard.semantic_kind for guard in normalized.guards
    )
    runtime_protocol = tuple(
        (effect.role, effect.primitive, effect.classification)
        for effect in normalized.runtime_effects
    )
    if (
        rule.family != rule.deopt.target
        or rule.fast_action.kind != profile.action_kind
        or rule.fast_action.helper is not None
        or rule.fast_action.semantic_operation is not None
        or rule.fast_action.inputs
        or rule.fast_action.outputs
        or guard_conditions != profile.guard_conditions
        or guard_semantic_kinds != profile.guard_semantic_kinds
        or any(guard.exit_kind != "DEOPT_IF" for guard in rule.guards)
        or not profile.required_features <= features
        or any(
            feature.startswith(prefix)
            for feature in features
            for prefix in profile.forbidden_feature_prefixes
        )
        or runtime_protocol != profile.runtime_protocol
        or evidence.generic_dispatch_symbol != rule.deopt.target
        or evidence.fast_entry_symbol != rule.fast_action.uop
    ):
        raise CompCertBridgeError(
            "control-transfer evidence no longer matches the typed rule"
        )
    return profile
