from __future__ import annotations

"""CompCert receipt for guard-selected exact builtin one-argument CALLs.

The source extractor has already established that both routes reach the same
projection or opaque unary provider on argument zero.  This module compiles
that name-erased observation, including the admissible result/error residual.
It deliberately does not assign a Python meaning to the provider.  TYPE's
generic-only periodic suffix remains an explicit context frontier; STR and
TUPLE have a source-identical periodic suffix.
"""

from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import re
import shutil

from .call_one_arg_observable_ir import (
    ONE_ARG_BUILTIN_OBSERVABLE_IR_GRAMMAR_ID,
    ONE_ARG_BUILTIN_OBSERVABLE_IR_SCHEMA_VERSION,
    OneArgBuiltinObservableIR,
    validate_one_arg_builtin_observable_ir,
)
from .compcert_bridge import (
    _ALLOWED_COMPCERT_AXIOMS,
    CompCertBridgeError,
    CompCertToolchain,
    GuardSelectedOneArgCallClightEvidence,
    _run,
    _sha256_file,
)
from .generic_path_ir import GenericPathIR
from .ir import SpecializationRule


GUARD_SELECTED_ONE_ARG_CALL_CLIGHT_EVIDENCE_SCHEMA_VERSION = 1
GUARD_SELECTED_ONE_ARG_CALL_SOURCE_NORMALIZATION_PROFILE = (
    "cpython.call.exact-builtin-one-arg+same-selected-unary-observation.v1"
)
GUARD_SELECTED_ONE_ARG_CALL_OBSERVATION_MODEL_ID = (
    "cpython.call.one-arg.result-exception-stack-periodic-quotient.v1"
)
GUARD_SELECTED_ONE_ARG_CALL_SOURCE_PROJECTION_KIND = (
    "exact-type-initializer-selected-vectorcall+same-argument-zero-action+"
    "same-result-null-observation+typed-result-validation-residual"
)


def _validate_inputs(
    ir: OneArgBuiltinObservableIR, generic_path: GenericPathIR
) -> None:
    validate_one_arg_builtin_observable_ir(ir)
    if (
        ir.schema_version != ONE_ARG_BUILTIN_OBSERVABLE_IR_SCHEMA_VERSION
        or ir.grammar_id != ONE_ARG_BUILTIN_OBSERVABLE_IR_GRAMMAR_ID
        or not generic_path.resolved
        or generic_path.extraction_kind
        != "guard-directed-source-effect-slice"
        or generic_path.semantic_operation
        != "exact-builtin-class-one-arg-direct-call"
        or generic_path.value_domain
        != "exact-builtin-class-one-arg"
        or generic_path.input_arity != 3
        or generic_path.output_arity not in {1, 2}
        or tuple(
            item.contract_id for item in generic_path.semantic_frontier
        )
        != ("exact-builtin-one-arg-operation-agrees-with-generic-vectorcall",)
    ):
        raise CompCertBridgeError(
            "one-argument CALL CompCert evidence requires its exact "
            "guard-selected vectorcall branch"
        )


def render_guard_selected_one_arg_call_slice(
    ir: OneArgBuiltinObservableIR,
) -> str:
    """Lower the source-proved common result path to two C actions."""

    validate_one_arg_builtin_observable_ir(ir)
    body = "{\n    return _CRISCommonUnaryObservation(object);\n}"
    residual = "{\n    return result_error_coherent;\n}"
    return (
        "extern void *_CRISCommonUnaryObservation(void *object);\n\n"
        f"void *_CRISFast(void *object)\n{body}\n\n"
        f"void *_CRISGeneric(void *object)\n{body}\n\n"
        "int _CRISFastAdmissibleResidual(int result_error_coherent)\n"
        f"{residual}\n\n"
        "int _CRISGenericAdmissibleResidual(int result_error_coherent)\n"
        f"{residual}\n"
    )


def render_guard_selected_one_arg_call_certificate(
    *, generated_module: str
) -> str:
    return f'''From Stdlib Require Import String.
From compcert Require Import Clight Globalenvs.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import {generated_module}.

Open Scope string_scope.

Theorem extracted_one_arg_observation_clight_identity :
  {generated_module}.f__CRISFast =
  {generated_module}.f__CRISGeneric.
Proof. reflexivity. Qed.

Definition extracted_checked_one_arg_observation_pair :
    checked_identical_action_pair :=
  {{| ciap_fast_function := {generated_module}.f__CRISFast;
     ciap_generic_function := {generated_module}.f__CRISGeneric;
     ciap_function_identity :=
       extracted_one_arg_observation_clight_identity |}}.

Theorem extracted_one_arg_residual_clight_identity :
  {generated_module}.f__CRISFastAdmissibleResidual =
  {generated_module}.f__CRISGenericAdmissibleResidual.
Proof. reflexivity. Qed.

Definition extracted_checked_one_arg_residual_pair :
    checked_identical_action_pair :=
  {{| ciap_fast_function :=
       {generated_module}.f__CRISFastAdmissibleResidual;
     ciap_generic_function :=
       {generated_module}.f__CRISGenericAdmissibleResidual;
     ciap_function_identity :=
       extracted_one_arg_residual_clight_identity |}}.

Definition extracted_one_arg_observation_globalenv : genv :=
  Clight.globalenv {generated_module}.prog.

Definition extracted_one_arg_observation_execution_agreement :=
  checked_identical_action_pair_observation_agreement
    extracted_checked_one_arg_observation_pair
    Clight.function_entry2 extracted_one_arg_observation_globalenv.

Definition extracted_one_arg_residual_execution_agreement :=
  checked_identical_action_pair_observation_agreement
    extracted_checked_one_arg_residual_pair
    Clight.function_entry2 extracted_one_arg_observation_globalenv.

Print Assumptions extracted_one_arg_observation_clight_identity.
Print Assumptions extracted_checked_one_arg_observation_pair.
Print Assumptions extracted_one_arg_residual_clight_identity.
Print Assumptions extracted_checked_one_arg_residual_pair.
Print Assumptions extracted_one_arg_observation_execution_agreement.
Print Assumptions extracted_one_arg_residual_execution_agreement.
'''


def build_guard_selected_one_arg_call_clight_evidence(
    *,
    project_root: Path,
    observable_ir: OneArgBuiltinObservableIR,
    generic_path: GenericPathIR,
    output_dir: Path,
    toolchain: CompCertToolchain,
) -> GuardSelectedOneArgCallClightEvidence:
    _validate_inputs(observable_ir, generic_path)
    project_root = project_root.resolve()
    output_dir = output_dir.resolve()
    generated_dir = output_dir / "generated"
    common_dir = output_dir / "common"
    generated_dir.mkdir(parents=True, exist_ok=True)
    common_dir.mkdir(parents=True, exist_ok=True)

    stem = "GuardSelectedOneArgCallClight"
    slice_text = render_guard_selected_one_arg_call_slice(observable_ir)
    c_path = generated_dir / f"{stem}.c"
    c_path.write_text(slice_text)
    clightgen_axioms = _run(
        [str(toolchain.clightgen), "-normalize", c_path.name],
        cwd=generated_dir,
    )
    clight_path = generated_dir / f"{stem}.v"
    if not clight_path.is_file():
        raise CompCertBridgeError(
            "clightgen did not produce one-argument CALL Clight AST"
        )

    common_source = (
        project_root
        / "tools/cpython_specialize/compcert/"
        "CompCertIdenticalActionObservation.v"
    )
    if not common_source.is_file():
        raise CompCertBridgeError(
            "one-argument CALL common Rocq proof is missing"
        )
    common_copy = common_dir / common_source.name
    shutil.copyfile(common_source, common_copy)
    certificate_path = generated_dir / f"{stem}Certificate.v"
    certificate_path.write_text(
        render_guard_selected_one_arg_call_certificate(
            generated_module=stem
        )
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

    conditional = (
        "generic-function-result-validation-observation",
    )
    evidence = GuardSelectedOneArgCallClightEvidence(
        schema_version=(
            GUARD_SELECTED_ONE_ARG_CALL_CLIGHT_EVIDENCE_SCHEMA_VERSION
        ),
        evidence_id="",
        status="guard-selected-one-arg-call-clight-kernel-checked",
        helper=None,
        operation="exact-builtin-one-arg-guard-selected-observation",
        value_domain="exact-builtin-class-one-arg",
        variant_id=observable_ir.variant_id,
        route_kind=observable_ir.route_kind,
        branch_residualization_kind=(
            "selected-true-exact-builtin-one-arg-vectorcall"
        ),
        observable_ir=observable_ir,
        generic_path_semantic_sha256=generic_path.semantic_sha256,
        generic_path_binding_sha256=generic_path.binding_sha256,
        discharged_obligation=(
            "same-selected-one-argument-result-observation"
        ),
        conditionally_discharged_obligations=conditional,
        context_frontiers=observable_ir.context_frontiers,
        source_normalization_profile=(
            GUARD_SELECTED_ONE_ARG_CALL_SOURCE_NORMALIZATION_PROFILE
        ),
        source_projection_kind=(
            GUARD_SELECTED_ONE_ARG_CALL_SOURCE_PROJECTION_KIND
        ),
        observation_model_id=(
            GUARD_SELECTED_ONE_ARG_CALL_OBSERVATION_MODEL_ID
        ),
        compcert_version=toolchain.version,
        clightgen_executable_sha256=_sha256_file(toolchain.clightgen),
        combined_slice_sha256=sha256(slice_text.encode()).hexdigest(),
        clight_ast_sha256=_sha256_file(clight_path),
        rocq_common_proof_sha256=_sha256_file(common_copy),
        rocq_common_proof_module=common_copy.stem,
        rocq_certificate_sha256=_sha256_file(certificate_path),
        rocq_certificate_module=certificate_path.stem,
        rocq_identity_theorem=(
            "extracted_one_arg_observation_clight_identity"
        ),
        rocq_checked_pair="extracted_checked_one_arg_observation_pair",
        rocq_relational_theorem=(
            "extracted_one_arg_observation_execution_agreement"
        ),
        rocq_residual_identity_theorem=(
            "extracted_one_arg_residual_clight_identity"
        ),
        rocq_residual_checked_pair=(
            "extracted_checked_one_arg_residual_pair"
        ),
        rocq_residual_relational_theorem=(
            "extracted_one_arg_residual_execution_agreement"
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
    validate_guard_selected_one_arg_call_clight_evidence(evidence)
    return evidence


def validate_guard_selected_one_arg_call_clight_evidence(
    evidence: GuardSelectedOneArgCallClightEvidence,
) -> None:
    validate_one_arg_builtin_observable_ir(evidence.observable_ir)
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
        != GUARD_SELECTED_ONE_ARG_CALL_CLIGHT_EVIDENCE_SCHEMA_VERSION
        or evidence.evidence_id != evidence.expected_evidence_id()
        or evidence.status
        != "guard-selected-one-arg-call-clight-kernel-checked"
        or evidence.helper is not None
        or evidence.operation
        != "exact-builtin-one-arg-guard-selected-observation"
        or evidence.value_domain != "exact-builtin-class-one-arg"
        or evidence.variant_id != evidence.observable_ir.variant_id
        or evidence.route_kind != evidence.observable_ir.route_kind
        or evidence.branch_residualization_kind
        != "selected-true-exact-builtin-one-arg-vectorcall"
        or evidence.discharged_obligation
        != "same-selected-one-argument-result-observation"
        or evidence.conditionally_discharged_obligations
        != ("generic-function-result-validation-observation",)
        or evidence.context_frontiers
        != evidence.observable_ir.context_frontiers
        or tuple(dict.fromkeys((
            *evidence.conditionally_discharged_obligations,
            *evidence.context_frontiers,
        ))) != evidence.observable_ir.generic_only_observable_effects
        or evidence.source_normalization_profile
        != GUARD_SELECTED_ONE_ARG_CALL_SOURCE_NORMALIZATION_PROFILE
        or evidence.source_projection_kind
        != GUARD_SELECTED_ONE_ARG_CALL_SOURCE_PROJECTION_KIND
        or evidence.observation_model_id
        != GUARD_SELECTED_ONE_ARG_CALL_OBSERVATION_MODEL_ID
        or evidence.rocq_common_proof_module
        != "CompCertIdenticalActionObservation"
        or evidence.rocq_certificate_module
        != "GuardSelectedOneArgCallClightCertificate"
        or evidence.rocq_identity_theorem
        != "extracted_one_arg_observation_clight_identity"
        or evidence.rocq_checked_pair
        != "extracted_checked_one_arg_observation_pair"
        or evidence.rocq_relational_theorem
        != "extracted_one_arg_observation_execution_agreement"
        or evidence.rocq_residual_identity_theorem
        != "extracted_one_arg_residual_clight_identity"
        or evidence.rocq_residual_checked_pair
        != "extracted_checked_one_arg_residual_pair"
        or evidence.rocq_residual_relational_theorem
        != "extracted_one_arg_residual_execution_agreement"
        or any(re.fullmatch(r"[0-9a-f]{64}", item) is None for item in hashes)
        or not set(evidence.rocq_axioms) <= _ALLOWED_COMPCERT_AXIOMS
        or not evidence.contract_derivation_ready
    ):
        raise CompCertBridgeError(
            "invalid or overstated guard-selected one-argument CALL evidence"
        )


def validate_guard_selected_one_arg_call_macro_binding(
    rule: SpecializationRule,
    evidence: GuardSelectedOneArgCallClightEvidence,
    *,
    generic_path: GenericPathIR | None = None,
) -> None:
    """Fail closed unless the receipt is attached to its exact RuleIR."""

    validate_guard_selected_one_arg_call_clight_evidence(evidence)
    ir = evidence.observable_ir
    fast_slices = tuple(
        item for item in ir.source_slices if item.role == "fast-action"
    )
    derived_contract = (
        "compcert-guard-selected-one-arg-call:" + evidence.evidence_id
    )
    if (
        len(fast_slices) != 1
        or rule.family != "CALL"
        or rule.deopt.target != "CALL"
        or rule.fast_action.kind != "uop"
        or rule.fast_action.uop != ir.fast_provider
        or len(rule.fast_action.inputs) != 3
        or len(rule.fast_action.outputs) not in {1, 2}
        or rule.source.file != fast_slices[0].source_file
        or not (
            fast_slices[0].start_line
            <= rule.fast_action.source_line
            <= fast_slices[0].end_line
        )
        or not any(
            ir.installed_type_symbol in guard.condition
            for guard in rule.guards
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
            "one-argument CALL receipt does not bind this RuleIR"
        )
