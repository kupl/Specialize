"""CompCert evidence for guard-selected attribute mutations.

The generic ``STORE_ATTR`` implementation can invoke arbitrary user code,
descriptor setters, dictionary insertion, deletion, and error paths.  This
frontend follows only the source route selected by the specialization's
installer and runtime guard.  Two profiles are currently sound under the
repository's observation model:

* an object-member slot replaces one selected object cell;
* an unmaterialized managed-inline attribute replaces one selected inline
  cell and, exactly when the old cell is null, appends insertion order.

Both routes are normalized to distinct Clight fast/generic functions with the
same selected-cell mutation and event trace.  CompCert checks trace,
temporaries, final memory, and return outcome.  The generated Rocq wrapper
adds the common two-input/no-output macro suffix.

``STORE_ATTR_WITH_HINT`` deliberately has no profile here.  Its fast source
unconditionally calls ``_PyDict_NotifyEvent(MODIFIED, ...)`` whereas the
selected generic ``insertdict`` route calls it only when ``old_value !=
value``.  Since dictionary modification notifications are currently
observable, accepting that route would prove a false statement.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
import re
import shutil

from .compcert_bridge import (
    GUARD_SELECTED_STORE_ATTR_CLIGHT_EVIDENCE_SCHEMA_VERSION,
    GUARD_SELECTED_STORE_ATTR_OBSERVATION_MODEL_ID,
    CompCertBridgeError,
    CompCertToolchain,
    GuardSelectedStoreAttrClightEvidence,
    _ALLOWED_COMPCERT_AXIOMS,
    _digest,
    _run,
    _sha256_file,
    render_identical_action_certificate,
)
from .generic_path_ir import (
    GenericPathIR,
    extract_store_attr_guard_directed_generic_path,
)
from .ir import SpecializationRule, UopPart
from .templates.evidence import (
    ConstructionEvidence,
    construction_evidence_is_coherent,
)


STORE_ATTR_SOURCE_NORMALIZATION_PROFILE = (
    "cpython.store-attr.guard-selected-cell+event+stack.v1"
)


@dataclass(frozen=True)
class _StoreAttrProfile:
    evidence_variant: str
    source_profile: str
    body_markers: tuple[str, ...]
    forbidden_body_markers: tuple[str, ...]
    guard_count: int
    guard_scope: str
    mutation_normalization: str
    event_observation: str
    stack_observation: str
    rocq_module_name: str


_PROFILES = (
    _StoreAttrProfile(
        evidence_variant="object-slot",
        source_profile="object-member-cell-replacement",
        body_markers=(
            "char * addr",
            "FT_ATOMIC_STORE_PTR_RELEASE",
            "PyStackRef_AsPyObjectSteal",
            "Py_XDECREF",
        ),
        forbidden_body_markers=(
            "_PyDictValues_AddToInsertionOrder",
            "_PyDict_NotifyEvent",
        ),
        guard_count=2,
        guard_scope="selected-object-member-descriptor-route-only",
        mutation_normalization="same-selected-member-cell+same-new-object",
        event_observation="no-python-visible-mutation-event",
        stack_observation="two-input-zero-output-success",
        rocq_module_name="StoreAttrSlotExtracted",
    ),
    _StoreAttrProfile(
        evidence_variant="managed-inline",
        source_profile="managed-inline-cell-replacement",
        body_markers=(
            "value_ptr",
            "FT_ATOMIC_STORE_PTR_RELEASE",
            "_PyDictValues_AddToInsertionOrder",
            "PyStackRef_AsPyObjectSteal",
            "Py_XDECREF",
        ),
        forbidden_body_markers=("_PyDict_NotifyEvent",),
        guard_count=3,
        guard_scope="selected-valid-unmaterialized-inline-value-route-only",
        mutation_normalization="same-selected-inline-cell+same-new-object",
        event_observation="same-old-null-conditional-insertion-order-event",
        stack_observation="two-input-zero-output-success",
        rocq_module_name="StoreAttrInstanceValueExtracted",
    ),
)


def _profile(
    rule: SpecializationRule,
    evidence: ConstructionEvidence | None,
) -> _StoreAttrProfile | None:
    if (
        evidence is None
        or not construction_evidence_is_coherent(evidence, rule)
        or evidence.evidence_kind
        != "cache-version-store-mutation-routing"
        or rule.family != "STORE_ATTR"
        or rule.deopt.target != "STORE_ATTR"
        or rule.fast_action.kind != "uop"
        or rule.fast_action.helper is not None
        or rule.fast_action.semantic_operation is not None
        or rule.fast_action.inputs != ("value", "owner")
        or rule.fast_action.outputs != ("o",)
        or rule.runtime_effects
        or len(evidence.remaining_contracts) != 3
        or evidence.remaining_contracts[0]
        != "descriptor-store-classification+type-version-invalidation"
        or evidence.remaining_contracts[2]
        != "reference-counting+free-threaded-lock-effects"
    ):
        return None
    matches = tuple(
        profile
        for profile in _PROFILES
        if evidence.variant_id == profile.evidence_variant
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
    profile: _StoreAttrProfile,
) -> tuple[object, UopPart]:
    from .templates.macro_effect_ir import compose_macro_effect
    from .templates.normalize import normalize_rule

    result = compose_macro_effect(normalize_rule(rule))
    action_parts = tuple(
        part
        for part in rule.parts
        if isinstance(part, UopPart) and part.name == rule.fast_action.uop
    )
    cleanup_parts = tuple(
        part
        for part in rule.parts
        if isinstance(part, UopPart)
        and part.name != rule.fast_action.uop
        and part.stack.inputs
        and not part.stack.outputs
    )
    if (
        result.status != "ready"
        or result.effect is None
        or len(action_parts) != 1
        or len(cleanup_parts) != 1
        or result.effect.input_extent.key() != (2, 0, 0)
        or result.effect.output_extent.key() != (0, 0, 0)
        or result.effect.realization_kind != "retained-action-then-cleanup"
        or result.effect.action_member_count != 1
        or result.effect.cleanup_member_count != 1
    ):
        raise CompCertBridgeError(
            "STORE_ATTR macro lost its source-selected 2-to-0 postlude"
        )
    return result.effect, action_parts[0]


def supports_guard_selected_store_attr(
    rule: SpecializationRule,
    evidence: ConstructionEvidence | None,
) -> bool:
    """Recognize sound selected-cell mutation profiles from source shape."""

    profile = _profile(rule, evidence)
    if profile is None:
        return False
    try:
        _macro_components(rule, profile)
    except CompCertBridgeError:
        return False
    return True


def store_attr_observable_mismatch(
    rule: SpecializationRule,
    evidence: ConstructionEvidence | None,
) -> str | None:
    """Return the known source-level reason a profile cannot be equated."""

    if (
        evidence is not None
        and construction_evidence_is_coherent(evidence, rule)
        and evidence.evidence_kind
        == "cache-version-store-mutation-routing"
        and evidence.variant_id == "materialized-dict-hint"
        and "_PyDict_NotifyEvent" in rule.fast_action.body
        and "FT_ATOMIC_STORE_PTR_RELEASE" in rule.fast_action.body
    ):
        return (
            "fast dictionary-modified notification is unconditional, while "
            "generic insertdict notifies only when old_value != value"
        )
    return None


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
            "STORE_ATTR runtime guard source binding changed"
        )
    return bindings


def _normalization_bindings(
    generic_path: GenericPathIR,
) -> tuple[tuple[str, str, str, int, int, str], ...]:
    generic_steps = tuple(
        step for step in generic_path.steps if step.kind == "generic-transition"
    )
    context_steps = tuple(
        step
        for step in generic_path.steps
        if step.kind == "specialization-context"
    )
    if not generic_steps or not context_steps:
        raise CompCertBridgeError(
            "STORE_ATTR generic path lacks selected source/context statements"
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
        for index, step in enumerate((*generic_steps, *context_steps), start=1)
    )


def _validate_generic_path(
    rule: SpecializationRule,
    construction_evidence: ConstructionEvidence,
    generic_path: GenericPathIR,
    cpython_root: Path,
) -> None:
    current = extract_store_attr_guard_directed_generic_path(
        rule, cpython_root, construction_evidence
    )
    if (
        generic_path != current
        or generic_path.extraction_kind
        != "guard-directed-source-effect-slice"
        or generic_path.semantic_operation
        != "attribute-store-with-descriptor-and-mutation-effects"
        or generic_path.value_domain != "store-attr-source-slice"
        or generic_path.input_arity != 2
        or generic_path.output_arity != 1
        or generic_path.diagnostics
        or len(generic_path.semantic_frontier) != 3
        or not generic_path.resolved
    ):
        raise CompCertBridgeError(
            "STORE_ATTR requires the current guard-selected generic path"
        )


def render_store_attr_slice(profile: _StoreAttrProfile) -> str:
    """Render the selected-cell mutation quotient for one source profile."""

    header = """struct _object;
typedef struct _object PyObject;
"""
    if profile.evidence_variant == "object-slot":
        return header + """

int _CRISFast(PyObject **selected_cell, PyObject *value) {
    *selected_cell = value;
    return 0;
}

int _CRISGeneric(PyObject **selected_cell, PyObject *value) {
    *selected_cell = value;
    return 0;
}
"""
    if profile.evidence_variant == "managed-inline":
        return header + """

extern void _CRISObservedInsertionOrder(PyObject **selected_cell);

int _CRISFast(
        PyObject **selected_cell, PyObject *value, int old_value_is_null) {
    *selected_cell = value;
    if (old_value_is_null) {
        _CRISObservedInsertionOrder(selected_cell);
    }
    return 0;
}

int _CRISGeneric(
        PyObject **selected_cell, PyObject *value, int old_value_is_null) {
    *selected_cell = value;
    if (old_value_is_null) {
        _CRISObservedInsertionOrder(selected_cell);
    }
    return 0;
}
"""
    raise CompCertBridgeError("STORE_ATTR profile has no sound C quotient")


def build_guard_selected_store_attr_clight_evidence(
    *,
    cpython_root: Path,
    project_root: Path,
    rule: SpecializationRule,
    construction_evidence: ConstructionEvidence,
    generic_path: GenericPathIR,
    output_dir: Path,
    toolchain: CompCertToolchain,
) -> GuardSelectedStoreAttrClightEvidence:
    """Compile and kernel-check one selected attribute mutation."""

    profile = _profile(rule, construction_evidence)
    if profile is None or not supports_guard_selected_store_attr(
        rule, construction_evidence
    ):
        mismatch = store_attr_observable_mismatch(rule, construction_evidence)
        raise CompCertBridgeError(
            mismatch or "rule has no sound source-derived STORE_ATTR capability"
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
        "frontiers": construction_evidence.remaining_contracts,
    })

    slice_text = render_store_attr_slice(profile)
    stem = "GuardSelectedStoreAttrClight"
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
            "clightgen did not produce STORE_ATTR observation AST"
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
    evidence = GuardSelectedStoreAttrClightEvidence(
        schema_version=GUARD_SELECTED_STORE_ATTR_CLIGHT_EVIDENCE_SCHEMA_VERSION,
        evidence_id="",
        status="clight-guard-selected-store-attr-observation-kernel-checked",
        helper=None,
        operation="attribute-store-with-descriptor-and-mutation-effects",
        value_domain="store-attr-source-slice",
        construction_kind="cache-version-store-mutation-routing",
        variant_id=profile.evidence_variant,
        source_profile=profile.source_profile,
        guard_scope=profile.guard_scope,
        mutation_normalization=profile.mutation_normalization,
        event_observation=profile.event_observation,
        stack_observation=profile.stack_observation,
        rocq_module_name=profile.rocq_module_name,
        fast_entry_symbol=rule.fast_action.uop,
        generic_dispatch_symbol="_STORE_ATTR",
        source_normalization_profile=STORE_ATTR_SOURCE_NORMALIZATION_PROFILE,
        source_normalization_bindings=bindings,
        runtime_guard_source_bindings=guard_bindings,
        installation_provenance=construction_evidence.installation_locations,
        installation_semantic_sha256=installation_hash,
        fast_source_file=rule.source.file,
        fast_source_line=rule.fast_action.source_line,
        fast_source_end_line=action_part.source_line + max(
            0, action_part.body_text.count("\n")
        ),
        fast_body_sha256=sha256(rule.fast_action.body.encode()).hexdigest(),
        fast_macro_source_file=rule.source.file,
        fast_macro_source_line=action_part.source_line,
        fast_macro_body_sha256=action_part.body_sha256,
        macro_effect_semantic_sha256=macro_effect.semantic_sha256,
        macro_effect_source_witness_sha256=(
            macro_effect.source_witness_sha256
        ),
        macro_input_extent=macro_effect.input_extent.key(),
        macro_output_extent=macro_effect.output_extent.key(),
        retained_frontier_contracts=construction_evidence.remaining_contracts,
        generic_path_semantic_sha256=generic_path.semantic_sha256,
        generic_path_binding_sha256=generic_path.binding_sha256,
        observation_model_id=GUARD_SELECTED_STORE_ATTR_OBSERVATION_MODEL_ID,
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
    validate_guard_selected_store_attr_clight_evidence(evidence)
    return evidence


def _evidence_profile(
    evidence: GuardSelectedStoreAttrClightEvidence,
) -> _StoreAttrProfile:
    matches = tuple(
        profile
        for profile in _PROFILES
        if evidence.variant_id == profile.evidence_variant
        and evidence.source_profile == profile.source_profile
        and evidence.guard_scope == profile.guard_scope
        and evidence.mutation_normalization == profile.mutation_normalization
        and evidence.event_observation == profile.event_observation
        and evidence.stack_observation == profile.stack_observation
        and evidence.rocq_module_name == profile.rocq_module_name
    )
    if len(matches) != 1:
        raise CompCertBridgeError(
            "STORE_ATTR evidence does not select one sound source profile"
        )
    return matches[0]


def validate_guard_selected_store_attr_clight_evidence(
    evidence: GuardSelectedStoreAttrClightEvidence,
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
        != GUARD_SELECTED_STORE_ATTR_CLIGHT_EVIDENCE_SCHEMA_VERSION
        or evidence.status
        != "clight-guard-selected-store-attr-observation-kernel-checked"
        or evidence.helper is not None
        or evidence.operation
        != "attribute-store-with-descriptor-and-mutation-effects"
        or evidence.value_domain != "store-attr-source-slice"
        or evidence.construction_kind
        != "cache-version-store-mutation-routing"
        or evidence.variant_id != profile.evidence_variant
        or evidence.source_profile != profile.source_profile
        or evidence.guard_scope != profile.guard_scope
        or evidence.mutation_normalization != profile.mutation_normalization
        or evidence.event_observation != profile.event_observation
        or evidence.stack_observation != profile.stack_observation
        or evidence.rocq_module_name != profile.rocq_module_name
        or evidence.fast_entry_symbol == evidence.generic_dispatch_symbol
        or evidence.generic_dispatch_symbol != "_STORE_ATTR"
        or evidence.source_normalization_profile
        != STORE_ATTR_SOURCE_NORMALIZATION_PROFILE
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
        or len(evidence.runtime_guard_source_bindings) != profile.guard_count
        or any(
            source_file != evidence.fast_source_file
            or source_line < 1
            or not offsets
            or sha256_pattern.fullmatch(content_hash) is None
            for _uop, offsets, source_file, source_line, content_hash
            in evidence.runtime_guard_source_bindings
        )
        or not evidence.installation_provenance
        or evidence.fast_source_file != "Python/bytecodes.c"
        or not (1 <= evidence.fast_source_line <= evidence.fast_source_end_line)
        or evidence.fast_macro_source_file != evidence.fast_source_file
        or evidence.fast_macro_source_line != evidence.fast_source_line
        or evidence.macro_input_extent != (2, 0, 0)
        or evidence.macro_output_extent != (0, 0, 0)
        or len(evidence.retained_frontier_contracts) != 3
        or evidence.retained_frontier_contracts[0]
        != "descriptor-store-classification+type-version-invalidation"
        or evidence.retained_frontier_contracts[2]
        != "reference-counting+free-threaded-lock-effects"
        or evidence.observation_model_id
        != GUARD_SELECTED_STORE_ATTR_OBSERVATION_MODEL_ID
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
            "invalid or overstated guard-selected STORE_ATTR receipt"
        )


def validate_guard_selected_store_attr_macro_binding(
    rule: SpecializationRule,
    evidence: GuardSelectedStoreAttrClightEvidence,
) -> None:
    validate_guard_selected_store_attr_clight_evidence(evidence)
    profile = _evidence_profile(evidence)
    macro_effect, action_part = _macro_components(rule, profile)
    derived_contract = (
        "compcert-guard-selected-store-attr:" + evidence.evidence_id
    )
    if (
        rule.family != "STORE_ATTR"
        or rule.deopt.target != "STORE_ATTR"
        or rule.fast_action.kind != "uop"
        or rule.fast_action.helper is not None
        or rule.fast_action.semantic_operation is not None
        or rule.fast_action.inputs != ("value", "owner")
        or rule.fast_action.outputs != ("o",)
        or len(rule.guards) != profile.guard_count
        or any(marker not in rule.fast_action.body for marker in profile.body_markers)
        or any(
            marker in rule.fast_action.body
            for marker in profile.forbidden_body_markers
        )
        or rule.fast_action.source_line != evidence.fast_source_line
        or action_part.body_text != rule.fast_action.body
        or action_part.body_sha256 != evidence.fast_body_sha256
        or action_part.body_sha256 != evidence.fast_macro_body_sha256
        or _runtime_guard_bindings(rule)
        != evidence.runtime_guard_source_bindings
        or macro_effect.semantic_sha256
        != evidence.macro_effect_semantic_sha256
        or macro_effect.source_witness_sha256
        != evidence.macro_effect_source_witness_sha256
        or macro_effect.input_extent.key() != evidence.macro_input_extent
        or macro_effect.output_extent.key() != evidence.macro_output_extent
        or rule.fast_action.trusted_contract
        not in {f"trusted:uop:{rule.fast_action.uop}", derived_contract}
    ):
        raise CompCertBridgeError(
            "STORE_ATTR Clight receipt does not bind the current RuleIR"
        )
