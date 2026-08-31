From Stdlib Require Import String.
From compcert Require Import Clight Globalenvs.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedLenCallClight.

Open Scope string_scope.

Theorem extracted_len_observation_clight_identity :
  GuardSelectedLenCallClight.f__CRISFast =
  GuardSelectedLenCallClight.f__CRISGeneric.
Proof. reflexivity. Qed.

Definition extracted_checked_len_observation_pair :
    checked_identical_action_pair :=
  {| ciap_fast_function := GuardSelectedLenCallClight.f__CRISFast;
     ciap_generic_function := GuardSelectedLenCallClight.f__CRISGeneric;
     ciap_function_identity := extracted_len_observation_clight_identity |}.

Theorem extracted_len_residual_clight_identity :
  GuardSelectedLenCallClight.f__CRISFastAdmissibleResidual =
  GuardSelectedLenCallClight.f__CRISGenericAdmissibleResidual.
Proof. reflexivity. Qed.

Definition extracted_checked_len_residual_pair :
    checked_identical_action_pair :=
  {| ciap_fast_function :=
       GuardSelectedLenCallClight.f__CRISFastAdmissibleResidual;
     ciap_generic_function :=
       GuardSelectedLenCallClight.f__CRISGenericAdmissibleResidual;
     ciap_function_identity := extracted_len_residual_clight_identity |}.

Definition extracted_len_observation_globalenv : genv :=
  Clight.globalenv GuardSelectedLenCallClight.prog.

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
