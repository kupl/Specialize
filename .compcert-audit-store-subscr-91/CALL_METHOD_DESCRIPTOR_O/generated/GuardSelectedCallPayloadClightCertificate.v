From Stdlib Require Import String ZArith.
From compcert Require Import Clight Globalenvs.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedCallPayloadClight.

Open Scope string_scope.
Open Scope Z_scope.

Theorem extracted_native_payload_clight_identity :
  GuardSelectedCallPayloadClight.f__CRISFast =
  GuardSelectedCallPayloadClight.f__CRISGeneric.
Proof. reflexivity. Qed.

Definition extracted_checked_native_payload_pair :
    checked_identical_action_pair :=
  {| ciap_fast_function := GuardSelectedCallPayloadClight.f__CRISFast;
     ciap_generic_function := GuardSelectedCallPayloadClight.f__CRISGeneric;
     ciap_function_identity := extracted_native_payload_clight_identity |}.

Theorem extracted_admissible_residual_clight_identity :
  GuardSelectedCallPayloadClight.f__CRISFastAdmissibleOutcome =
  GuardSelectedCallPayloadClight.f__CRISGenericAdmissibleOutcome.
Proof. reflexivity. Qed.

Definition extracted_checked_admissible_residual_pair :
    checked_identical_action_pair :=
  {| ciap_fast_function :=
       GuardSelectedCallPayloadClight.f__CRISFastAdmissibleOutcome;
     ciap_generic_function :=
       GuardSelectedCallPayloadClight.f__CRISGenericAdmissibleOutcome;
     ciap_function_identity :=
       extracted_admissible_residual_clight_identity |}.

Definition extracted_native_payload_globalenv : genv :=
  Clight.globalenv GuardSelectedCallPayloadClight.prog.

Theorem extracted_call_type_symbols_distinct :
  forall guard_block frame_block,
    Genv.find_symbol extracted_native_payload_globalenv
      GuardSelectedCallPayloadClight._PyMethodDescr_Type = Some guard_block ->
    Genv.find_symbol extracted_native_payload_globalenv
      GuardSelectedCallPayloadClight._PyFunction_Type = Some frame_block ->
    guard_block <> frame_block.
Proof.
  intros guard_block frame_block Hguard Hframe.
  eapply Genv.global_addresses_distinct; eauto.
  discriminate.
Qed.

Definition extracted_generic_opcode_value : Z :=
  50%Z.
Definition extracted_instrumented_opcode_value : Z :=
  249%Z.

Theorem extracted_call_opcode_symbols_distinct :
  extracted_generic_opcode_value <>
  extracted_instrumented_opcode_value.
Proof. discriminate. Qed.

Definition extracted_guard_selected_call_route : Prop :=
  (forall guard_block frame_block,
    Genv.find_symbol extracted_native_payload_globalenv
      GuardSelectedCallPayloadClight._PyMethodDescr_Type = Some guard_block ->
    Genv.find_symbol extracted_native_payload_globalenv
      GuardSelectedCallPayloadClight._PyFunction_Type = Some frame_block ->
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
