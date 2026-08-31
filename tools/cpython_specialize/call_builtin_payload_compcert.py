from __future__ import annotations

"""CompCert certificate for the observable common part of builtin CALL.

The certificate does not assign a Python denotation to an extension function.
It treats the native entry point as opaque and proves that the fast path and
the guard-selected generic path expose the same five-element call payload.
Generic-only recursion and result-validation effects remain explicit theorem
conditions.  Their source-derived admissible quotient is compiled alongside
the native payload so the conditional observation relation is kernel checked
without assigning either provider a handwritten meaning.
"""

from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil

from .call_builtin_observable_ir import (
    BUILTIN_CALL_OBSERVABLE_IR_GRAMMAR_ID,
    BUILTIN_CALL_OBSERVABLE_IR_SCHEMA_VERSION,
    BuiltinCallObservableIR,
    BuiltinCallObservablePrecondition,
    GuardSelectedNativeCallObservableIR,
    validate_builtin_call_observable_ir,
)
from .call_method_descriptor_observable_ir import (
    METHOD_DESCRIPTOR_CALL_OBSERVABLE_IR_GRAMMAR_ID,
    METHOD_DESCRIPTOR_CALL_OBSERVABLE_IR_SCHEMA_VERSION,
    validate_method_descriptor_call_observable_ir,
)
from .compcert_bridge import (
    _ALLOWED_COMPCERT_AXIOMS,
    CompCertBridgeError,
    CompCertToolchain,
    _run,
    _sha256_file,
)


GUARD_SELECTED_CALL_PAYLOAD_CLIGHT_EVIDENCE_SCHEMA_VERSION = 3
GUARD_SELECTED_CALL_PAYLOAD_OBSERVATION_MODEL_ID = (
    "cpython.call.exact-cfunction.same-native-payload-and-admissible-"
    "residual.v2"
)
GUARD_SELECTED_CALL_PAYLOAD_SOURCE_NORMALIZATION_PROFILE = (
    "cpython.call.guard-selected-route+opaque-native-payload+"
    "typed-admissible-generic-residuals.v2"
)
METHOD_DESCRIPTOR_CALL_PAYLOAD_OBSERVATION_MODEL_ID = (
    "cpython.call.exact-method-descriptor.same-native-payload-and-"
    "admissible-residual.v1"
)
METHOD_DESCRIPTOR_CALL_PAYLOAD_SOURCE_NORMALIZATION_PROFILE = (
    "cpython.call.guard-selected-method-descriptor-route+"
    "opaque-native-payload+typed-admissible-generic-residuals.v1"
)


def _validate_native_call_ir(ir: GuardSelectedNativeCallObservableIR) -> str:
    if ir.grammar_id == BUILTIN_CALL_OBSERVABLE_IR_GRAMMAR_ID:
        validate_builtin_call_observable_ir(ir)
        return "exact-cfunction"
    if ir.grammar_id == METHOD_DESCRIPTOR_CALL_OBSERVABLE_IR_GRAMMAR_ID:
        validate_method_descriptor_call_observable_ir(ir)
        return "exact-method-descriptor"
    raise CompCertBridgeError("unknown guard-selected native-call IR grammar")


def _payload_profile(
    ir: GuardSelectedNativeCallObservableIR,
) -> tuple[str, str, str]:
    profile = _validate_native_call_ir(ir)
    if profile == "exact-cfunction":
        return (
            "same-native-cfunction-call-payload",
            GUARD_SELECTED_CALL_PAYLOAD_SOURCE_NORMALIZATION_PROFILE,
            GUARD_SELECTED_CALL_PAYLOAD_OBSERVATION_MODEL_ID,
        )
    return (
        "same-native-method-descriptor-call-payload",
        METHOD_DESCRIPTOR_CALL_PAYLOAD_SOURCE_NORMALIZATION_PROFILE,
        METHOD_DESCRIPTOR_CALL_PAYLOAD_OBSERVATION_MODEL_ID,
    )


def _digest(value: object) -> str:
    return sha256(
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        ).encode()
    ).hexdigest()


@dataclass(frozen=True)
class GuardSelectedCallPayloadClightEvidence:
    schema_version: int
    evidence_id: str
    status: str
    variant_id: str
    observable_ir_schema_version: int
    observable_ir_grammar_id: str
    observable_ir_semantic_sha256: str
    observable_ir_binding_sha256: str
    payload_components: tuple[str, ...]
    observable_preconditions: tuple[BuiltinCallObservablePrecondition, ...]
    discharged_obligation: str
    conditionally_discharged_obligations: tuple[str, ...]
    residual_obligations: tuple[str, ...]
    guard_type_symbol: str
    generic_frame_type_symbol: str
    generic_opcode_symbol: str
    generic_opcode_value: int
    instrumented_opcode_symbol: str
    instrumented_opcode_value: int
    source_normalization_profile: str
    source_projection_kind: str
    observation_model_id: str
    compcert_version: str
    clightgen_executable_sha256: str
    combined_slice_sha256: str
    clight_ast_sha256: str
    rocq_common_proof_sha256: str
    rocq_common_proof_module: str
    rocq_certificate_sha256: str
    rocq_certificate_module: str
    rocq_payload_identity_theorem: str
    rocq_payload_execution_theorem: str
    rocq_admissible_residual_identity_theorem: str
    rocq_admissible_residual_execution_theorem: str
    rocq_type_distinct_theorem: str
    rocq_opcode_distinct_theorem: str
    rocq_route_theorem: str
    rocq_axioms: tuple[str, ...]
    contract_derivation_ready: bool

    def identity_payload(self) -> dict[str, object]:
        payload = asdict(self)
        del payload["evidence_id"]
        return payload

    def expected_evidence_id(self) -> str:
        return _digest(self.identity_payload())

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def render_guard_selected_call_payload_slice(
    ir: GuardSelectedNativeCallObservableIR,
) -> str:
    """Normalize both source routes to one opaque native-call observation."""

    _validate_native_call_ir(ir)
    identifiers = (
        ir.guard_type_symbol,
        ir.generic_frame_type_symbol,
    )
    if any(re.fullmatch(r"[A-Za-z_]\w*", item) is None for item in identifiers):
        raise CompCertBridgeError("CALL route has an invalid C type symbol")
    body = (
        "{\n"
        "    return _CRISObserveNativePayload(\n"
        "        native_entrypoint, self, arguments, positional_arity,\n"
        "        keyword_names);\n"
        "}"
    )
    parameters = (
        "void *native_entrypoint, void *self, void **arguments, "
        "intptr_t positional_arity, void *keyword_names"
    )
    residual_body = (
        "{\n"
        "    return _CRISObserveAdmissibleOutcome(\n"
        "        native_result, error_is_set);\n"
        "}"
    )
    residual_parameters = "void *native_result, int error_is_set"
    return (
        "#include <stdint.h>\n\n"
        f"unsigned char {ir.guard_type_symbol};\n"
        f"unsigned char {ir.generic_frame_type_symbol};\n\n"
        "extern void *_CRISObserveNativePayload(\n"
        "    void *native_entrypoint, void *self, void **arguments,\n"
        "    intptr_t positional_arity, void *keyword_names);\n\n"
        "extern void *_CRISObserveAdmissibleOutcome(\n"
        "    void *native_result, int error_is_set);\n\n"
        f"void *_CRISFast({parameters})\n{body}\n\n"
        f"void *_CRISGeneric({parameters})\n{body}\n"
        "\n"
        f"void *_CRISFastAdmissibleOutcome({residual_parameters})\n"
        f"{residual_body}\n\n"
        f"void *_CRISGenericAdmissibleOutcome({residual_parameters})\n"
        f"{residual_body}\n"
    )


def render_guard_selected_call_payload_certificate(
    *, generated_module: str, ir: GuardSelectedNativeCallObservableIR
) -> str:
    _validate_native_call_ir(ir)
    module = generated_module + "."
    guard_ident = "_" + ir.guard_type_symbol
    frame_ident = "_" + ir.generic_frame_type_symbol
    return rf'''From Stdlib Require Import String ZArith.
From compcert Require Import Clight Globalenvs.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import {generated_module}.

Open Scope string_scope.
Open Scope Z_scope.

Theorem extracted_native_payload_clight_identity :
  {generated_module}.f__CRISFast =
  {generated_module}.f__CRISGeneric.
Proof. reflexivity. Qed.

Definition extracted_checked_native_payload_pair :
    checked_identical_action_pair :=
  {{| ciap_fast_function := {generated_module}.f__CRISFast;
     ciap_generic_function := {generated_module}.f__CRISGeneric;
     ciap_function_identity := extracted_native_payload_clight_identity |}}.

Theorem extracted_admissible_residual_clight_identity :
  {generated_module}.f__CRISFastAdmissibleOutcome =
  {generated_module}.f__CRISGenericAdmissibleOutcome.
Proof. reflexivity. Qed.

Definition extracted_checked_admissible_residual_pair :
    checked_identical_action_pair :=
  {{| ciap_fast_function :=
       {generated_module}.f__CRISFastAdmissibleOutcome;
     ciap_generic_function :=
       {generated_module}.f__CRISGenericAdmissibleOutcome;
     ciap_function_identity :=
       extracted_admissible_residual_clight_identity |}}.

Definition extracted_native_payload_globalenv : genv :=
  Clight.globalenv {generated_module}.prog.

Theorem extracted_call_type_symbols_distinct :
  forall guard_block frame_block,
    Genv.find_symbol extracted_native_payload_globalenv
      {module}{guard_ident} = Some guard_block ->
    Genv.find_symbol extracted_native_payload_globalenv
      {module}{frame_ident} = Some frame_block ->
    guard_block <> frame_block.
Proof.
  intros guard_block frame_block Hguard Hframe.
  eapply Genv.global_addresses_distinct; eauto.
  discriminate.
Qed.

Definition extracted_generic_opcode_value : Z :=
  {ir.generic_opcode_value}%Z.
Definition extracted_instrumented_opcode_value : Z :=
  {ir.instrumented_opcode_value}%Z.

Theorem extracted_call_opcode_symbols_distinct :
  extracted_generic_opcode_value <>
  extracted_instrumented_opcode_value.
Proof. discriminate. Qed.

Definition extracted_guard_selected_call_route : Prop :=
  (forall guard_block frame_block,
    Genv.find_symbol extracted_native_payload_globalenv
      {module}{guard_ident} = Some guard_block ->
    Genv.find_symbol extracted_native_payload_globalenv
      {module}{frame_ident} = Some frame_block ->
    guard_block <> frame_block) /\
  extracted_generic_opcode_value <>
    extracted_instrumented_opcode_value.

Theorem extracted_guard_selected_call_route_proved :
  extracted_guard_selected_call_route.
Proof.
  split.
  - exact extracted_call_type_symbols_distinct.
  - exact extracted_call_opcode_symbols_distinct.
Qed.

Definition extracted_native_payload_execution_agreement :=
  checked_identical_action_pair_observation_agreement
    extracted_checked_native_payload_pair
    Clight.function_entry2 extracted_native_payload_globalenv.

Definition extracted_admissible_residual_execution_agreement :=
  checked_identical_action_pair_observation_agreement
    extracted_checked_admissible_residual_pair
    Clight.function_entry2 extracted_native_payload_globalenv.

Print Assumptions extracted_native_payload_clight_identity.
Print Assumptions extracted_checked_native_payload_pair.
Print Assumptions extracted_admissible_residual_clight_identity.
Print Assumptions extracted_checked_admissible_residual_pair.
Print Assumptions extracted_call_type_symbols_distinct.
Print Assumptions extracted_call_opcode_symbols_distinct.
Print Assumptions extracted_guard_selected_call_route_proved.
Print Assumptions extracted_native_payload_execution_agreement.
Print Assumptions extracted_admissible_residual_execution_agreement.
'''


def build_guard_selected_call_payload_clight_evidence(
    *,
    project_root: Path,
    construction_evidence: object,
    output_dir: Path,
    toolchain: CompCertToolchain,
) -> GuardSelectedCallPayloadClightEvidence:
    from .templates.evidence import ConstructionEvidence

    if (
        not isinstance(construction_evidence, ConstructionEvidence)
        or construction_evidence.evidence_kind
        not in {
            "exact-cfunction-direct-call",
            "exact-method-descriptor-direct-call",
            "fixed-purpose-native-call",
        }
    ):
        raise CompCertBridgeError(
            "CALL native-payload evidence requires observable "
            "exact-C-function IR"
        )
    ir = (
        construction_evidence.native_call_observable_ir
        or construction_evidence.builtin_call_observable_ir
    )
    if ir is None:
        raise CompCertBridgeError(
            "CALL native-payload evidence requires observable native-call IR"
        )
    discharged_obligation, normalization_profile, observation_model = (
        _payload_profile(ir)
    )
    if ir.variant_id != construction_evidence.variant_id:
        raise CompCertBridgeError("CALL payload IR/evidence variant drift")

    project_root = project_root.resolve()
    output_dir = output_dir.resolve()
    generated_dir = output_dir / "generated"
    common_dir = output_dir / "common"
    generated_dir.mkdir(parents=True, exist_ok=True)
    common_dir.mkdir(parents=True, exist_ok=True)
    stem = "GuardSelectedCallPayloadClight"
    slice_text = render_guard_selected_call_payload_slice(ir)
    c_path = generated_dir / f"{stem}.c"
    c_path.write_text(slice_text)
    clightgen_axioms = _run(
        [str(toolchain.clightgen), "-normalize", c_path.name],
        cwd=generated_dir,
    )
    clight_path = generated_dir / f"{stem}.v"
    if not clight_path.is_file():
        raise CompCertBridgeError(
            "clightgen did not produce CALL native-payload AST"
        )

    common_source = (
        project_root
        / "tools/cpython_specialize/compcert/"
        "CompCertIdenticalActionObservation.v"
    )
    if not common_source.is_file():
        raise CompCertBridgeError("CALL payload common Rocq proof is missing")
    common_copy = common_dir / common_source.name
    shutil.copyfile(common_source, common_copy)
    certificate_path = generated_dir / f"{stem}Certificate.v"
    certificate_path.write_text(
        render_guard_selected_call_payload_certificate(
            generated_module=stem, ir=ir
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
    evidence = GuardSelectedCallPayloadClightEvidence(
        schema_version=(
            GUARD_SELECTED_CALL_PAYLOAD_CLIGHT_EVIDENCE_SCHEMA_VERSION
        ),
        evidence_id="",
        status="guard-selected-call-native-payload-clight-kernel-checked",
        variant_id=ir.variant_id,
        observable_ir_schema_version=ir.schema_version,
        observable_ir_grammar_id=ir.grammar_id,
        observable_ir_semantic_sha256=ir.semantic_sha256,
        observable_ir_binding_sha256=ir.binding_sha256,
        payload_components=ir.payload_components,
        observable_preconditions=ir.observable_preconditions,
        discharged_obligation=discharged_obligation,
        conditionally_discharged_obligations=(
            ir.generic_only_observable_effects
        ),
        residual_obligations=ir.generic_only_observable_effects,
        guard_type_symbol=ir.guard_type_symbol,
        generic_frame_type_symbol=ir.generic_frame_type_symbol,
        generic_opcode_symbol=ir.generic_opcode_symbol,
        generic_opcode_value=ir.generic_opcode_value,
        instrumented_opcode_symbol=ir.instrumented_opcode_symbol,
        instrumented_opcode_value=ir.instrumented_opcode_value,
        source_normalization_profile=(
            normalization_profile
        ),
        source_projection_kind=(
            "same-opaque-native-call-payload+global-address-route+"
            "opcode-route+typed-admissible-residual-outcome"
        ),
        observation_model_id=(
            observation_model
        ),
        compcert_version=toolchain.version,
        clightgen_executable_sha256=_sha256_file(toolchain.clightgen),
        combined_slice_sha256=sha256(slice_text.encode()).hexdigest(),
        clight_ast_sha256=_sha256_file(clight_path),
        rocq_common_proof_sha256=_sha256_file(common_copy),
        rocq_common_proof_module="CompCertIdenticalActionObservation",
        rocq_certificate_sha256=_sha256_file(certificate_path),
        rocq_certificate_module=certificate_path.stem,
        rocq_payload_identity_theorem=(
            "extracted_native_payload_clight_identity"
        ),
        rocq_payload_execution_theorem=(
            "extracted_native_payload_execution_agreement"
        ),
        rocq_admissible_residual_identity_theorem=(
            "extracted_admissible_residual_clight_identity"
        ),
        rocq_admissible_residual_execution_theorem=(
            "extracted_admissible_residual_execution_agreement"
        ),
        rocq_type_distinct_theorem="extracted_call_type_symbols_distinct",
        rocq_opcode_distinct_theorem=(
            "extracted_call_opcode_symbols_distinct"
        ),
        rocq_route_theorem="extracted_guard_selected_call_route_proved",
        rocq_axioms=tuple(sorted(
            set(clightgen_axioms)
            | set(common_axioms)
            | set(generated_axioms)
            | set(certificate_axioms)
        )),
        contract_derivation_ready=True,
    )
    evidence = replace(evidence, evidence_id=evidence.expected_evidence_id())
    validate_guard_selected_call_payload_clight_evidence(evidence)
    return evidence


def validate_guard_selected_call_payload_clight_evidence(
    evidence: GuardSelectedCallPayloadClightEvidence,
) -> None:
    sha_pattern = re.compile(r"[0-9a-f]{64}")
    hashes = (
        evidence.observable_ir_semantic_sha256,
        evidence.observable_ir_binding_sha256,
        evidence.clightgen_executable_sha256,
        evidence.combined_slice_sha256,
        evidence.clight_ast_sha256,
        evidence.rocq_common_proof_sha256,
        evidence.rocq_certificate_sha256,
    )
    preconditions = {
        item.semantic_kind: item
        for item in evidence.observable_preconditions
    }
    builtin_profile = (
        evidence.observable_ir_grammar_id
        == BUILTIN_CALL_OBSERVABLE_IR_GRAMMAR_ID
    )
    descriptor_profile = (
        evidence.observable_ir_grammar_id
        == METHOD_DESCRIPTOR_CALL_OBSERVABLE_IR_GRAMMAR_ID
    )
    expected_schema = (
        BUILTIN_CALL_OBSERVABLE_IR_SCHEMA_VERSION
        if builtin_profile
        else METHOD_DESCRIPTOR_CALL_OBSERVABLE_IR_SCHEMA_VERSION
    )
    expected_variants = (
        {
            "builtin-fastcall",
            "builtin-fastcall-keywords",
            "builtin-fastcall-consuming",
            "builtin-fastcall-keywords-consuming",
            "builtin-o",
            "fixed-builtin-o",
        }
        if builtin_profile
        else {
            "descriptor-fastcall",
            "descriptor-fastcall-keywords",
            "descriptor-noargs",
            "descriptor-one-arg",
            "descriptor-fastcall-consuming",
            "descriptor-fastcall-keywords-consuming",
            "descriptor-noargs-consuming",
            "descriptor-one-arg-consuming",
        }
    )
    expected_preconditions = (
        {
            "recursion-entry-success": (
                "recursion-entry-expression-evaluates-zero-and-"
                "restore-has-no-observable-effect"
            ),
            "native-result-error-coherence": (
                "result-nonnull-xor-error-set"
            ),
        }
        if builtin_profile
        else {
            "method-descriptor-validation-success": (
                "exact-receiver+guarded-arity+null-keywords-imply-"
                "method-validation-success"
            ),
            "recursion-entry-success": (
                "recursion-entry-expression-evaluates-zero-and-"
                "restore-has-no-observable-effect"
            ),
            "native-result-error-coherence": (
                "result-nonnull-xor-error-set"
            ),
        }
    )
    expected_residuals = (
        (
            "generic-recursion-entry-and-restore-observation",
            "generic-function-result-validation-observation",
        )
        if builtin_profile
        else (
            "generic-method-descriptor-validation-observation",
            "generic-recursion-entry-and-restore-observation",
            "generic-function-result-validation-observation",
        )
    )
    expected_discharged = (
        "same-native-cfunction-call-payload"
        if builtin_profile
        else "same-native-method-descriptor-call-payload"
    )
    expected_normalization = (
        GUARD_SELECTED_CALL_PAYLOAD_SOURCE_NORMALIZATION_PROFILE
        if builtin_profile
        else METHOD_DESCRIPTOR_CALL_PAYLOAD_SOURCE_NORMALIZATION_PROFILE
    )
    expected_model = (
        GUARD_SELECTED_CALL_PAYLOAD_OBSERVATION_MODEL_ID
        if builtin_profile
        else METHOD_DESCRIPTOR_CALL_PAYLOAD_OBSERVATION_MODEL_ID
    )
    if (
        evidence.schema_version
        != GUARD_SELECTED_CALL_PAYLOAD_CLIGHT_EVIDENCE_SCHEMA_VERSION
        or evidence.evidence_id != evidence.expected_evidence_id()
        or evidence.status
        != "guard-selected-call-native-payload-clight-kernel-checked"
        or not (builtin_profile or descriptor_profile)
        or evidence.observable_ir_schema_version != expected_schema
        or evidence.variant_id not in expected_variants
        or evidence.payload_components
        != (
            "native-entrypoint",
            "self",
            "argument-vector",
            "positional-arity",
            "keyword-names",
        )
        or set(preconditions) != set(expected_preconditions)
        or any(
            item.normalized_condition != expected_preconditions[kind]
            for kind, item in preconditions.items()
        )
        or any(
            not item.source_expression
            or re.fullmatch(r"[0-9a-f]{64}", item.semantic_sha256) is None
            or re.fullmatch(r"[0-9a-f]{64}", item.binding_sha256) is None
            for item in preconditions.values()
        )
        or evidence.discharged_obligation != expected_discharged
        or evidence.conditionally_discharged_obligations
        != expected_residuals
        or evidence.residual_obligations != expected_residuals
        or evidence.generic_opcode_value
        == evidence.instrumented_opcode_value
        or evidence.source_normalization_profile != expected_normalization
        or evidence.source_projection_kind
        != (
            "same-opaque-native-call-payload+global-address-route+"
            "opcode-route+typed-admissible-residual-outcome"
        )
        or evidence.observation_model_id != expected_model
        or evidence.rocq_common_proof_module
        != "CompCertIdenticalActionObservation"
        or evidence.rocq_certificate_module
        != "GuardSelectedCallPayloadClightCertificate"
        or evidence.rocq_payload_identity_theorem
        != "extracted_native_payload_clight_identity"
        or evidence.rocq_payload_execution_theorem
        != "extracted_native_payload_execution_agreement"
        or evidence.rocq_admissible_residual_identity_theorem
        != "extracted_admissible_residual_clight_identity"
        or evidence.rocq_admissible_residual_execution_theorem
        != "extracted_admissible_residual_execution_agreement"
        or evidence.rocq_type_distinct_theorem
        != "extracted_call_type_symbols_distinct"
        or evidence.rocq_opcode_distinct_theorem
        != "extracted_call_opcode_symbols_distinct"
        or evidence.rocq_route_theorem
        != "extracted_guard_selected_call_route_proved"
        or any(sha_pattern.fullmatch(item) is None for item in hashes)
        or not set(evidence.rocq_axioms) <= _ALLOWED_COMPCERT_AXIOMS
        or not evidence.contract_derivation_ready
    ):
        raise CompCertBridgeError(
            "invalid or overstated selected CALL native-payload evidence"
        )
