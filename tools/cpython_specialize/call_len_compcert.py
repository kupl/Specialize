from __future__ import annotations

"""CompCert receipt for the observable part of guard-selected ``CALL_LEN``.

The source extractor establishes that the specialized ``_CALL_LEN`` path and
the guard-selected generic ``len`` provider both query ``PyObject_Size`` on
the same argument, branch on the same negative result, and pass that result
to the same ``PyLong_FromSsize_t`` boxer.  This module compiles that normalized
C observation.  The providers stay opaque, so the receipt does not invent a
Python denotation for either helper name.

Two genuinely contextual facts are deliberately not hidden in this receipt:
the raw-runtime adequacy of ``interp->callable_cache.len`` and quiescence of
the generic-only periodic suffix.  They remain explicit proof frontiers.
"""

from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import re
import shutil

from .call_len_observable_ir import (
    CALL_LEN_OBSERVABLE_IR_GRAMMAR_ID,
    CALL_LEN_OBSERVABLE_IR_SCHEMA_VERSION,
    CallLenObservableIR,
    validate_call_len_observable_ir,
)
from .compcert_bridge import (
    _ALLOWED_COMPCERT_AXIOMS,
    CompCertBridgeError,
    CompCertToolchain,
    GuardSelectedLenCallClightEvidence,
    _run,
    _sha256_file,
)
from .generic_path_ir import GenericPathIR
from .ir import SpecializationRule


GUARD_SELECTED_LEN_CALL_CLIGHT_EVIDENCE_SCHEMA_VERSION = 1
GUARD_SELECTED_LEN_CALL_SOURCE_NORMALIZATION_PROFILE = (
    "cpython.call.guard-selected-len+same-object-size-and-boxing.v1"
)
GUARD_SELECTED_LEN_CALL_OBSERVATION_MODEL_ID = (
    "cpython.call.fixed-len.same-length-result-boxing-and-exception.v1"
)
GUARD_SELECTED_LEN_CALL_SOURCE_PROJECTION_KIND = (
    "same-opaque-object-size-call+negative-error-branch+"
    "same-opaque-ssize-boxer+typed-admissible-generic-residual"
)


def _validate_inputs(ir: CallLenObservableIR, generic_path: GenericPathIR) -> None:
    validate_call_len_observable_ir(ir)
    if (
        ir.grammar_id != CALL_LEN_OBSERVABLE_IR_GRAMMAR_ID
        or ir.schema_version != CALL_LEN_OBSERVABLE_IR_SCHEMA_VERSION
        or ir.variant_id != "fixed-len-one"
        or not generic_path.resolved
        or generic_path.extraction_kind
        != "guard-directed-source-effect-slice"
        or generic_path.semantic_operation
        != "fixed-purpose-native-one-arg-call"
        or generic_path.value_domain != "fixed-purpose-native-call"
        or generic_path.input_arity != 3
        or generic_path.output_arity not in {1, 3}
        or tuple(
            item.contract_id for item in generic_path.semantic_frontier
        )
        != ("length-query-and-boxing-agree-with-generic-len-call",)
    ):
        raise CompCertBridgeError(
            "CALL_LEN CompCert evidence requires the guard-selected len path"
        )


def render_guard_selected_len_call_slice(ir: CallLenObservableIR) -> str:
    """Lower the source-proved common path to two observable C actions."""

    validate_call_len_observable_ir(ir)
    body = (
        "{\n"
        "    intptr_t length = _CRISPyObjectSize(object);\n"
        "    if (length < 0) {\n"
        "        return (void *)0;\n"
        "    }\n"
        "    return _CRISPyLongFromSsizeT(length);\n"
        "}"
    )
    residual = (
        "{\n"
        "    return recursion_entry_succeeded && result_error_coherent;\n"
        "}"
    )
    return (
        "#include <stdint.h>\n\n"
        "extern intptr_t _CRISPyObjectSize(void *object);\n"
        "extern void *_CRISPyLongFromSsizeT(intptr_t value);\n\n"
        f"void *_CRISFast(void *object)\n{body}\n\n"
        f"void *_CRISGeneric(void *object)\n{body}\n\n"
        "int _CRISFastAdmissibleResidual(\n"
        "    int recursion_entry_succeeded, int result_error_coherent)\n"
        f"{residual}\n\n"
        "int _CRISGenericAdmissibleResidual(\n"
        "    int recursion_entry_succeeded, int result_error_coherent)\n"
        f"{residual}\n"
    )


def render_guard_selected_len_call_certificate(*, generated_module: str) -> str:
    return f'''From Stdlib Require Import String.
From compcert Require Import Clight Globalenvs.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import {generated_module}.

Open Scope string_scope.

Theorem extracted_len_observation_clight_identity :
  {generated_module}.f__CRISFast =
  {generated_module}.f__CRISGeneric.
Proof. reflexivity. Qed.

Definition extracted_checked_len_observation_pair :
    checked_identical_action_pair :=
  {{| ciap_fast_function := {generated_module}.f__CRISFast;
     ciap_generic_function := {generated_module}.f__CRISGeneric;
     ciap_function_identity := extracted_len_observation_clight_identity |}}.

Theorem extracted_len_residual_clight_identity :
  {generated_module}.f__CRISFastAdmissibleResidual =
  {generated_module}.f__CRISGenericAdmissibleResidual.
Proof. reflexivity. Qed.

Definition extracted_checked_len_residual_pair :
    checked_identical_action_pair :=
  {{| ciap_fast_function :=
       {generated_module}.f__CRISFastAdmissibleResidual;
     ciap_generic_function :=
       {generated_module}.f__CRISGenericAdmissibleResidual;
     ciap_function_identity := extracted_len_residual_clight_identity |}}.

Definition extracted_len_observation_globalenv : genv :=
  Clight.globalenv {generated_module}.prog.

Definition extracted_len_observation_execution_agreement :=
  checked_identical_action_pair_observation_agreement
    extracted_checked_len_observation_pair
    Clight.function_entry2 extracted_len_observation_globalenv.

Definition extracted_len_residual_execution_agreement :=
  checked_identical_action_pair_observation_agreement
    extracted_checked_len_residual_pair
    Clight.function_entry2 extracted_len_observation_globalenv.

Print Assumptions extracted_len_observation_clight_identity.
Print Assumptions extracted_checked_len_observation_pair.
Print Assumptions extracted_len_residual_clight_identity.
Print Assumptions extracted_checked_len_residual_pair.
Print Assumptions extracted_len_observation_execution_agreement.
Print Assumptions extracted_len_residual_execution_agreement.
'''


def build_guard_selected_len_call_clight_evidence(
    *,
    project_root: Path,
    observable_ir: CallLenObservableIR,
    generic_path: GenericPathIR,
    output_dir: Path,
    toolchain: CompCertToolchain,
) -> GuardSelectedLenCallClightEvidence:
    _validate_inputs(observable_ir, generic_path)
    project_root = project_root.resolve()
    output_dir = output_dir.resolve()
    generated_dir = output_dir / "generated"
    common_dir = output_dir / "common"
    generated_dir.mkdir(parents=True, exist_ok=True)
    common_dir.mkdir(parents=True, exist_ok=True)

    stem = "GuardSelectedLenCallClight"
    slice_text = render_guard_selected_len_call_slice(observable_ir)
    c_path = generated_dir / f"{stem}.c"
    c_path.write_text(slice_text)
    clightgen_axioms = _run(
        [str(toolchain.clightgen), "-normalize", c_path.name],
        cwd=generated_dir,
    )
    clight_path = generated_dir / f"{stem}.v"
    if not clight_path.is_file():
        raise CompCertBridgeError(
            "clightgen did not produce the CALL_LEN Clight AST"
        )

    common_source = (
        project_root
        / "tools/cpython_specialize/compcert/"
        "CompCertIdenticalActionObservation.v"
    )
    if not common_source.is_file():
        raise CompCertBridgeError("CALL_LEN common Rocq proof is missing")
    common_copy = common_dir / common_source.name
    shutil.copyfile(common_source, common_copy)
    certificate_path = generated_dir / f"{stem}Certificate.v"
    certificate_path.write_text(
        render_guard_selected_len_call_certificate(generated_module=stem)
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

    evidence = GuardSelectedLenCallClightEvidence(
        schema_version=GUARD_SELECTED_LEN_CALL_CLIGHT_EVIDENCE_SCHEMA_VERSION,
        evidence_id="",
        status="guard-selected-len-call-clight-kernel-checked",
        helper=None,
        operation="fixed-len-one-guard-selected-observation",
        value_domain="fixed-purpose-native-call",
        variant_id="fixed-len-one",
        branch_residualization_kind="selected-true-fixed-len-call",
        observable_ir=observable_ir,
        generic_path_semantic_sha256=generic_path.semantic_sha256,
        generic_path_binding_sha256=generic_path.binding_sha256,
        discharged_obligation=(
            "same-length-query-and-boxing-observation"
        ),
        conditionally_discharged_obligations=(
            observable_ir.generic_only_observable_effects
        ),
        context_frontiers=observable_ir.context_frontiers,
        source_normalization_profile=(
            GUARD_SELECTED_LEN_CALL_SOURCE_NORMALIZATION_PROFILE
        ),
        source_projection_kind=(
            GUARD_SELECTED_LEN_CALL_SOURCE_PROJECTION_KIND
        ),
        observation_model_id=(
            GUARD_SELECTED_LEN_CALL_OBSERVATION_MODEL_ID
        ),
        compcert_version=toolchain.version,
        clightgen_executable_sha256=_sha256_file(toolchain.clightgen),
        combined_slice_sha256=sha256(slice_text.encode()).hexdigest(),
        clight_ast_sha256=_sha256_file(clight_path),
        rocq_common_proof_sha256=_sha256_file(common_copy),
        rocq_common_proof_module=common_copy.stem,
        rocq_certificate_sha256=_sha256_file(certificate_path),
        rocq_certificate_module=certificate_path.stem,
        rocq_identity_theorem="extracted_len_observation_clight_identity",
        rocq_checked_pair="extracted_checked_len_observation_pair",
        rocq_relational_theorem=(
            "extracted_len_observation_execution_agreement"
        ),
        rocq_residual_identity_theorem=(
            "extracted_len_residual_clight_identity"
        ),
        rocq_residual_checked_pair="extracted_checked_len_residual_pair",
        rocq_residual_relational_theorem=(
            "extracted_len_residual_execution_agreement"
        ),
        rocq_axioms=tuple(sorted(
            set(clightgen_axioms)
            | set(common_axioms)
            | set(generated_axioms)
            | set(certificate_axioms)
        )),
        contract_derivation_ready=True,
    )
    evidence = replace(evidence, evidence_id=evidence.expected_evidence_id())
    validate_guard_selected_len_call_clight_evidence(evidence)
    return evidence


def validate_guard_selected_len_call_clight_evidence(
    evidence: GuardSelectedLenCallClightEvidence,
) -> None:
    validate_call_len_observable_ir(evidence.observable_ir)
    hashes = (
        evidence.generic_path_semantic_sha256,
        evidence.generic_path_binding_sha256,
        evidence.clightgen_executable_sha256,
        evidence.combined_slice_sha256,
        evidence.clight_ast_sha256,
        evidence.rocq_common_proof_sha256,
        evidence.rocq_certificate_sha256,
    )
    if (
        evidence.schema_version
        != GUARD_SELECTED_LEN_CALL_CLIGHT_EVIDENCE_SCHEMA_VERSION
        or evidence.evidence_id != evidence.expected_evidence_id()
        or evidence.status
        != "guard-selected-len-call-clight-kernel-checked"
        or evidence.helper is not None
        or evidence.operation
        != "fixed-len-one-guard-selected-observation"
        or evidence.value_domain != "fixed-purpose-native-call"
        or evidence.variant_id != "fixed-len-one"
        or evidence.branch_residualization_kind
        != "selected-true-fixed-len-call"
        or evidence.discharged_obligation
        != "same-length-query-and-boxing-observation"
        or evidence.conditionally_discharged_obligations
        != evidence.observable_ir.generic_only_observable_effects
        or evidence.context_frontiers != evidence.observable_ir.context_frontiers
        or evidence.source_normalization_profile
        != GUARD_SELECTED_LEN_CALL_SOURCE_NORMALIZATION_PROFILE
        or evidence.source_projection_kind
        != GUARD_SELECTED_LEN_CALL_SOURCE_PROJECTION_KIND
        or evidence.observation_model_id
        != GUARD_SELECTED_LEN_CALL_OBSERVATION_MODEL_ID
        or evidence.rocq_common_proof_module
        != "CompCertIdenticalActionObservation"
        or evidence.rocq_certificate_module
        != "GuardSelectedLenCallClightCertificate"
        or evidence.rocq_identity_theorem
        != "extracted_len_observation_clight_identity"
        or evidence.rocq_checked_pair
        != "extracted_checked_len_observation_pair"
        or evidence.rocq_relational_theorem
        != "extracted_len_observation_execution_agreement"
        or evidence.rocq_residual_identity_theorem
        != "extracted_len_residual_clight_identity"
        or evidence.rocq_residual_checked_pair
        != "extracted_checked_len_residual_pair"
        or evidence.rocq_residual_relational_theorem
        != "extracted_len_residual_execution_agreement"
        or any(re.fullmatch(r"[0-9a-f]{64}", item) is None for item in hashes)
        or not set(evidence.rocq_axioms) <= _ALLOWED_COMPCERT_AXIOMS
        or not evidence.contract_derivation_ready
    ):
        raise CompCertBridgeError(
            "invalid or overstated guard-selected CALL_LEN Clight evidence"
        )


def validate_guard_selected_len_call_macro_binding(
    rule: SpecializationRule,
    evidence: GuardSelectedLenCallClightEvidence,
    *,
    generic_path: GenericPathIR | None = None,
) -> None:
    """Fail closed unless the receipt is attached to its extracted RuleIR."""

    validate_guard_selected_len_call_clight_evidence(evidence)
    ir = evidence.observable_ir
    fast_slices = tuple(
        item for item in ir.source_slices if item.role == "fast-action"
    )
    cache_slices = tuple(
        item for item in ir.source_slices if item.role == "runtime-cache-guard"
    )
    derived_contract = (
        "compcert-guard-selected-len-call:" + evidence.evidence_id
    )
    if (
        len(fast_slices) != 1
        or len(cache_slices) != 1
        or rule.family != "CALL"
        or rule.deopt.target != "CALL"
        or rule.fast_action.kind != "uop"
        or rule.fast_action.uop != ir.fast_provider
        or rule.fast_action.helper is not None
        or len(rule.fast_action.inputs) != 3
        or len(rule.fast_action.outputs) not in {1, 3}
        or rule.source.file != fast_slices[0].source_file
        or not (
            fast_slices[0].start_line
            <= rule.fast_action.source_line
            <= fast_slices[0].end_line
        )
        or not any(
            "callable_cache" in guard.condition for guard in rule.guards
        )
        or rule.fast_action.trusted_contract
        not in {f"trusted:uop:{rule.fast_action.uop}", derived_contract}
        or (
            generic_path is not None
            and (
                generic_path.semantic_sha256
                != evidence.generic_path_semantic_sha256
                or generic_path.binding_sha256
                != evidence.generic_path_binding_sha256
            )
        )
    ):
        raise CompCertBridgeError(
            "guard-selected CALL_LEN receipt does not bind this RuleIR"
        )
