From Stdlib Require Import String.
From compcert Require Import Clight Globalenvs.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedOneArgCallClight.

Open Scope string_scope.

Theorem extracted_one_arg_observation_clight_identity :
  GuardSelectedOneArgCallClight.f__CRISFast =
  GuardSelectedOneArgCallClight.f__CRISGeneric.
Proof. reflexivity. Qed.

Definition extracted_checked_one_arg_observation_pair :
    checked_identical_action_pair :=
  {| ciap_fast_function := GuardSelectedOneArgCallClight.f__CRISFast;
     ciap_generic_function := GuardSelectedOneArgCallClight.f__CRISGeneric;
     ciap_function_identity :=
       extracted_one_arg_observation_clight_identity |}.

Theorem extracted_one_arg_residual_clight_identity :
  GuardSelectedOneArgCallClight.f__CRISFastAdmissibleResidual =
  GuardSelectedOneArgCallClight.f__CRISGenericAdmissibleResidual.
Proof. reflexivity. Qed.

Definition extracted_checked_one_arg_residual_pair :
    checked_identical_action_pair :=
  {| ciap_fast_function :=
       GuardSelectedOneArgCallClight.f__CRISFastAdmissibleResidual;
     ciap_generic_function :=
       GuardSelectedOneArgCallClight.f__CRISGenericAdmissibleResidual;
     ciap_function_identity :=
       extracted_one_arg_residual_clight_identity |}.

Definition extracted_one_arg_observation_globalenv : genv :=
  Clight.globalenv GuardSelectedOneArgCallClight.prog.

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
