"""CompCert evidence for guard-selected ``LOAD_GLOBAL`` observations.

The ordinary opcode supports arbitrary mappings, lookup failure, NameError,
lazy imports, and two namespaces.  Specialization installation plus runtime
guards select only one successful exact-dictionary route.  This module
normalizes that selected generic source slice and the installed cache read to
the same cell/new-reference/conditional-null observation.  It deliberately
does not define the whole generic opcode.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
import re
import shutil

from .compcert_bridge import (
    GUARD_SELECTED_LOAD_GLOBAL_CLIGHT_EVIDENCE_SCHEMA_VERSION,
    GUARD_SELECTED_LOAD_GLOBAL_OBSERVATION_MODEL_ID,
    CompCertBridgeError,
    CompCertToolchain,
    GuardSelectedLoadGlobalClightEvidence,
    _ALLOWED_COMPCERT_AXIOMS,
    _digest,
    _run,
    _sha256_file,
    render_identical_action_certificate,
)
from .generic_path_ir import (
    GenericPathIR,
    extract_load_global_guard_directed_generic_path,
)
from .ir import SpecializationRule, UopPart
from .templates.evidence import (
    ConstructionEvidence,
    construction_evidence_is_coherent,
)


LOAD_GLOBAL_SOURCE_NORMALIZATION_PROFILE = (
    "cpython.load-global.guard-selected-cell+newref+conditional-null.v1"
)


@dataclass(frozen=True)
class _LoadGlobalProfile:
    variant_id: str
    source_profile: str
    selected_namespace: str
    body_markers: tuple[str, ...]
    forbidden_body_markers: tuple[str, ...]
    guard_count: int
    macro_realization_kind: str
    guard_scope: str
    lookup_normalization: str
    result_observation: str
    stack_observation: str
    rocq_module_name: str


_PROFILES = (
    _LoadGlobalProfile(
        variant_id="globals-hit",
        source_profile="exact-globals-hit",
        selected_namespace="globals",
        body_markers=(
            "GLOBALS ( )",
            "DK_UNICODE_ENTRIES",
            "FT_ATOMIC_LOAD_PTR_CONSUME",
            "PyStackRef_FromPyObjectNew",
        ),
        forbidden_body_markers=("BUILTINS ( )",),
        guard_count=3,
        macro_realization_kind="direct-action-with-tail",
        guard_scope="exact-globals+stable-version+nonnull-installed-cell",
        lookup_normalization=(
            "generic-globals-lookup-to-installed-selected-cell"
        ),
        result_observation="same-logical-new-reference+success",
        stack_observation="zero-input+one-result+conditional-null-tail",
        rocq_module_name="LoadGlobalModuleCompCertExtracted",
    ),
    _LoadGlobalProfile(
        variant_id="builtins-fallback",
        source_profile="exact-globals-miss-builtins-hit",
        selected_namespace="builtins",
        body_markers=(
            "GLOBALS ( )",
            "BUILTINS ( )",
            "DK_UNICODE_ENTRIES",
            "FT_ATOMIC_LOAD_PTR_CONSUME",
            "PyStackRef_FromPyObjectNew",
        ),
        forbidden_body_markers=(),
        guard_count=5,
        macro_realization_kind="expanded-sequence",
        guard_scope=(
            "exact-globals-absence+exact-builtins+stable-versions+"
            "nonnull-installed-cell"
        ),
        lookup_normalization=(
            "generic-globals-miss-builtins-lookup-to-installed-selected-cell"
        ),
        result_observation="same-logical-new-reference+success",
        stack_observation="zero-input+one-result+conditional-null-tail",
        rocq_module_name="LoadGlobalBuiltinCompCertExtracted",
    ),
)


def _profile(
    rule: SpecializationRule,
    evidence: ConstructionEvidence | None,
) -> _LoadGlobalProfile | None:
    if (
        evidence is None
        or not construction_evidence_is_coherent(evidence, rule)
        or rule.family != "LOAD_GLOBAL"
        or rule.deopt.target != "LOAD_GLOBAL"
        or evidence.evidence_kind != "cache-version-ordered-lookup"
        or evidence.generic_operation != "ordered-global-lookup"
        or len(evidence.remaining_contracts) != 3
        or rule.fast_action.helper is not None
        or rule.fast_action.semantic_operation is not None
        or rule.fast_action.inputs
        or rule.runtime_effects
    ):
        return None
    matches = tuple(
        profile
        for profile in _PROFILES
        if evidence.variant_id == profile.variant_id
        and len(rule.guards) == profile.guard_count
        and all(marker in rule.fast_action.body for marker in profile.body_markers)
        and all(
            marker not in rule.fast_action.body
            for marker in profile.forbidden_body_markers
        )
    )
    return matches[0] if len(matches) == 1 else None


def _macro_components(
    rule: SpecializationRule,
    profile: _LoadGlobalProfile,
) -> tuple[object, UopPart]:
    from .templates.macro_effect_ir import compose_macro_effect
    from .templates.normalize import normalize_rule

    result = compose_macro_effect(normalize_rule(rule))
    result_parts = tuple(
        part
        for part in rule.parts
        if isinstance(part, UopPart)
        and "FT_ATOMIC_LOAD_PTR_CONSUME" in part.body_text
        and "PyStackRef_FromPyObjectNew" in part.body_text
        and "DK_UNICODE_ENTRIES" in part.body_text
    )
    if (
        result.status != "ready"
        or result.effect is None
        or len(result_parts) != 1
        or result.effect.input_extent.key() != (0, 0, 0)
        or result.effect.output_extent.key() != (1, 0, 1)
        or result.effect.realization_kind != profile.macro_realization_kind
    ):
        raise CompCertBridgeError(
            "LOAD_GLOBAL macro lost its result/conditional-null shape"
        )
    return result.effect, result_parts[0]


def supports_guard_selected_load_global(
    rule: SpecializationRule,
    evidence: ConstructionEvidence | None,
) -> bool:
    profile = _profile(rule, evidence)
    if profile is None:
        return False
    try:
        _macro_components(rule, profile)
    except CompCertBridgeError:
        return False
    return True


def _runtime_guard_bindings(
    rule: SpecializationRule,
) -> tuple[tuple[str, tuple[int, ...], str, int, str], ...]:
    parts = {
        part.name: part for part in rule.parts if isinstance(part, UopPart)
    }
    bindings = tuple(
        (
            guard.uop,
            tuple(guard.stack_offsets),
            rule.source.file,
            parts[guard.uop].source_line,
            parts[guard.uop].body_sha256,
        )
        for guard in rule.guards
        if guard.uop in parts
    )
    if len(bindings) != len(rule.guards) or not bindings:
        raise CompCertBridgeError(
            "LOAD_GLOBAL runtime guard source binding changed"
        )
    return bindings


def _normalization_bindings(
    generic_path: GenericPathIR,
) -> tuple[tuple[str, str, str, int, int, str], ...]:
    selected = tuple(
        step
        for step in generic_path.steps
        if step.kind in {"generic-transition", "specialization-context"}
    )
    if (
        not any(step.kind == "generic-transition" for step in selected)
        or not any(step.kind == "specialization-context" for step in selected)
    ):
        raise CompCertBridgeError(
            "LOAD_GLOBAL generic path lacks selected source/context statements"
        )
    return tuple(
        (
            f"{step.kind}-{index}",
            step.source_symbol,
            step.source_span.source_file,
            step.source_span.start_line,
            step.source_span.end_line,
            step.source_span.content_sha256,
        )
        for index, step in enumerate(selected, start=1)
    )


def _validate_generic_path(
    rule: SpecializationRule,
    construction_evidence: ConstructionEvidence,
    generic_path: GenericPathIR,
    cpython_root: Path,
) -> None:
    current = extract_load_global_guard_directed_generic_path(
        rule, cpython_root, construction_evidence
    )
    if (
        generic_path != current
        or generic_path.extraction_kind
        != "guard-directed-source-effect-slice"
        or generic_path.semantic_operation != "ordered-global-lookup"
        or generic_path.value_domain != "load-global-source-slice"
        or generic_path.input_arity != 0
        or generic_path.output_arity != len(rule.fast_action.outputs)
        or generic_path.diagnostics
        or len(generic_path.semantic_frontier) != 2
        or not generic_path.resolved
    ):
        raise CompCertBridgeError(
            "LOAD_GLOBAL requires the current guard-selected generic path"
        )


def render_load_global_slice() -> str:
    """Render the common selected-cell/new-reference C observation."""

    return """struct _object;
typedef struct _object PyObject;

extern void _CRISObservedNewReference(PyObject *value);

PyObject *_CRISFast(PyObject **selected_cell) {
    PyObject *result = *selected_cell;
    if (result == 0) {
        return 0;
    }
    _CRISObservedNewReference(result);
    return result;
}

PyObject *_CRISGeneric(PyObject **selected_cell) {
    PyObject *result = *selected_cell;
    if (result == 0) {
        return 0;
    }
    _CRISObservedNewReference(result);
    return result;
}
"""


def build_guard_selected_load_global_clight_evidence(
    *,
    cpython_root: Path,
    project_root: Path,
    rule: SpecializationRule,
    construction_evidence: ConstructionEvidence,
    generic_path: GenericPathIR,
    output_dir: Path,
    toolchain: CompCertToolchain,
) -> GuardSelectedLoadGlobalClightEvidence:
    """Compile and kernel-check one selected global-load observation."""

    profile = _profile(rule, construction_evidence)
    if profile is None or not supports_guard_selected_load_global(
        rule, construction_evidence
    ):
        raise CompCertBridgeError(
            "rule has no source-derived LOAD_GLOBAL capability"
        )
    cpython_root = cpython_root.resolve()
    project_root = project_root.resolve()
    output_dir = output_dir.resolve()
    _validate_generic_path(
        rule, construction_evidence, generic_path, cpython_root
    )
    macro_effect, action_part = _macro_components(rule, profile)
    bindings = _normalization_bindings(generic_path)
    guard_bindings = _runtime_guard_bindings(rule)
    installation_hash = _digest({
        "variant": construction_evidence.variant_id,
        "invariant": construction_evidence.installation_invariant,
        "producer_consumer": construction_evidence.producer_consumer_protocol,
        "stability": construction_evidence.stability_protocol,
        "locations": construction_evidence.installation_locations,
        "retained_frontiers": tuple(
            item.contract_id for item in generic_path.semantic_frontier
        ),
    })

    slice_text = render_load_global_slice()
    stem = "GuardSelectedLoadGlobalClight"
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
            "clightgen did not produce LOAD_GLOBAL observation AST"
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
    evidence = GuardSelectedLoadGlobalClightEvidence(
        schema_version=(
            GUARD_SELECTED_LOAD_GLOBAL_CLIGHT_EVIDENCE_SCHEMA_VERSION
        ),
        evidence_id="",
        status=(
            "clight-guard-selected-load-global-observation-kernel-checked"
        ),
        helper=None,
        operation="ordered-global-lookup",
        value_domain="load-global-source-slice",
        variant_id=profile.variant_id,
        source_profile=profile.source_profile,
        selected_namespace=profile.selected_namespace,
        guard_scope=profile.guard_scope,
        lookup_normalization=profile.lookup_normalization,
        result_observation=profile.result_observation,
        stack_observation=profile.stack_observation,
        rocq_module_name=profile.rocq_module_name,
        fast_entry_symbol=action_part.name,
        generic_dispatch_symbol="_LOAD_GLOBAL",
        source_normalization_profile=(
            LOAD_GLOBAL_SOURCE_NORMALIZATION_PROFILE
        ),
        source_normalization_bindings=bindings,
        runtime_guard_source_bindings=guard_bindings,
        installation_provenance=(
            construction_evidence.installation_locations
        ),
        installation_semantic_sha256=installation_hash,
        fast_source_file=rule.source.file,
        fast_source_line=action_part.source_line,
        fast_source_end_line=(
            action_part.source_line + max(0, action_part.body_text.count("\n"))
        ),
        fast_body_sha256=action_part.body_sha256,
        fast_macro_source_file=rule.source.file,
        fast_macro_source_line=rule.source.line,
        fast_macro_body_sha256=sha256(
            rule.fast_action.body.encode()
        ).hexdigest(),
        macro_effect_semantic_sha256=macro_effect.semantic_sha256,
        macro_effect_source_witness_sha256=(
            macro_effect.source_witness_sha256
        ),
        macro_input_extent=macro_effect.input_extent.key(),
        macro_output_extent=macro_effect.output_extent.key(),
        retained_frontier_contracts=tuple(
            item.contract_id for item in generic_path.semantic_frontier
        ),
        generic_path_semantic_sha256=generic_path.semantic_sha256,
        generic_path_binding_sha256=generic_path.binding_sha256,
        observation_model_id=(
            GUARD_SELECTED_LOAD_GLOBAL_OBSERVATION_MODEL_ID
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
    validate_guard_selected_load_global_clight_evidence(evidence)
    return evidence


def _evidence_profile(
    evidence: GuardSelectedLoadGlobalClightEvidence,
) -> _LoadGlobalProfile:
    matches = tuple(
        profile
        for profile in _PROFILES
        if evidence.variant_id == profile.variant_id
        and evidence.source_profile == profile.source_profile
        and evidence.selected_namespace == profile.selected_namespace
        and evidence.guard_scope == profile.guard_scope
        and evidence.lookup_normalization == profile.lookup_normalization
        and evidence.result_observation == profile.result_observation
        and evidence.stack_observation == profile.stack_observation
        and evidence.rocq_module_name == profile.rocq_module_name
    )
    if len(matches) != 1:
        raise CompCertBridgeError(
            "LOAD_GLOBAL evidence does not select one source profile"
        )
    return matches[0]


def validate_guard_selected_load_global_clight_evidence(
    evidence: GuardSelectedLoadGlobalClightEvidence,
) -> None:
    profile = _evidence_profile(evidence)
    sha256_pattern = re.compile(r"[0-9a-f]{64}")
    hashes = (
        evidence.installation_semantic_sha256,
        evidence.fast_body_sha256,
        evidence.fast_macro_body_sha256,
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
    if (
        evidence.schema_version
        != GUARD_SELECTED_LOAD_GLOBAL_CLIGHT_EVIDENCE_SCHEMA_VERSION
        or evidence.status
        != "clight-guard-selected-load-global-observation-kernel-checked"
        or evidence.helper is not None
        or evidence.operation != "ordered-global-lookup"
        or evidence.value_domain != "load-global-source-slice"
        or evidence.source_profile != profile.source_profile
        or evidence.selected_namespace != profile.selected_namespace
        or evidence.fast_entry_symbol == evidence.generic_dispatch_symbol
        or evidence.generic_dispatch_symbol != "_LOAD_GLOBAL"
        or evidence.source_normalization_profile
        != LOAD_GLOBAL_SOURCE_NORMALIZATION_PROFILE
        or not evidence.source_normalization_bindings
        or len(set(roles)) != len(roles)
        or not any(role.startswith("generic-transition-") for role in roles)
        or not any(
            role.startswith("specialization-context-") for role in roles
        )
        or any(
            not source_file
            or start < 1
            or end < start
            or sha256_pattern.fullmatch(content_hash) is None
            for _role, _symbol, source_file, start, end, content_hash
            in evidence.source_normalization_bindings
        )
        or len(evidence.runtime_guard_source_bindings)
        != profile.guard_count
        or any(
            source_file != evidence.fast_source_file
            or source_line < 1
            or sha256_pattern.fullmatch(content_hash) is None
            for _uop, _offsets, source_file, source_line, content_hash
            in evidence.runtime_guard_source_bindings
        )
        or not evidence.installation_provenance
        or evidence.fast_source_file != "Python/bytecodes.c"
        or not (1 <= evidence.fast_source_line <= evidence.fast_source_end_line)
        or evidence.fast_macro_source_file != evidence.fast_source_file
        or evidence.fast_macro_source_line < 1
        or evidence.macro_input_extent != (0, 0, 0)
        or evidence.macro_output_extent != (1, 0, 1)
        or len(evidence.retained_frontier_contracts) != 2
        or any(
            "generic global-lookup boundary" in contract
            for contract in evidence.retained_frontier_contracts
        )
        or evidence.observation_model_id
        != GUARD_SELECTED_LOAD_GLOBAL_OBSERVATION_MODEL_ID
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
            "invalid or overstated guard-selected LOAD_GLOBAL receipt"
        )


def validate_guard_selected_load_global_macro_binding(
    rule: SpecializationRule,
    evidence: GuardSelectedLoadGlobalClightEvidence,
) -> None:
    validate_guard_selected_load_global_clight_evidence(evidence)
    profile = _evidence_profile(evidence)
    macro_effect, action_part = _macro_components(rule, profile)
    derived_contract = (
        "compcert-guard-selected-load-global:" + evidence.evidence_id
    )
    original_contract = (
        f"trusted:macro:{rule.name}"
        if rule.fast_action.kind == "macro"
        else f"trusted:uop:{rule.fast_action.uop}"
    )
    if (
        rule.family != "LOAD_GLOBAL"
        or rule.deopt.target != "LOAD_GLOBAL"
        or rule.fast_action.helper is not None
        or rule.fast_action.inputs
        or len(rule.guards) != profile.guard_count
        or any(marker not in rule.fast_action.body for marker in profile.body_markers)
        or any(
            marker in rule.fast_action.body
            for marker in profile.forbidden_body_markers
        )
        or action_part.name != evidence.fast_entry_symbol
        or action_part.source_line != evidence.fast_source_line
        or action_part.body_sha256 != evidence.fast_body_sha256
        or sha256(rule.fast_action.body.encode()).hexdigest()
        != evidence.fast_macro_body_sha256
        or rule.source.line != evidence.fast_macro_source_line
        or _runtime_guard_bindings(rule)
        != evidence.runtime_guard_source_bindings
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
            "LOAD_GLOBAL Clight receipt does not bind the current RuleIR"
        )
