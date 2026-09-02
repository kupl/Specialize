From Stdlib Require Import String.
From compcert Require Import Clight Globalenvs.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import FloatSubtractBinaryClight.

Open Scope string_scope.

Theorem extracted_float_fast_generic_clight_identity :
  FloatSubtractBinaryClight.f__CRISFast =
  FloatSubtractBinaryClight.f__CRISGeneric.
Proof. reflexivity. Qed.

Definition extracted_checked_identical_action_pair :
    checked_identical_action_pair :=
  {| ciap_fast_function := FloatSubtractBinaryClight.f__CRISFast;
     ciap_generic_function := FloatSubtractBinaryClight.f__CRISGeneric;
     ciap_function_identity :=
       extracted_float_fast_generic_clight_identity |}.

Definition extracted_float_action_globalenv : genv :=
  Clight.globalenv FloatSubtractBinaryClight.prog.

Theorem extracted_float_fast_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_float_action_globalenv
      FloatSubtractBinaryClight.__CRISFast = Some block /\
    Genv.find_def extracted_float_action_globalenv block =
      Some (AST.Gfun
        (Ctypes.Internal FloatSubtractBinaryClight.f__CRISFast)).
Proof.
  unfold extracted_float_action_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_float_generic_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_float_action_globalenv
      FloatSubtractBinaryClight.__CRISGeneric = Some block /\
    Genv.find_def extracted_float_action_globalenv block =
      Some (AST.Gfun
        (Ctypes.Internal FloatSubtractBinaryClight.f__CRISGeneric)).
Proof.
  unfold extracted_float_action_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Definition extracted_float_action_execution_agreement :=
  checked_identical_action_pair_observation_agreement
    extracted_checked_identical_action_pair
    Clight.function_entry2 extracted_float_action_globalenv.

Print Assumptions extracted_float_fast_generic_clight_identity.
Print Assumptions extracted_checked_identical_action_pair.
Print Assumptions extracted_float_fast_globalenv_binding.
Print Assumptions extracted_float_generic_globalenv_binding.
Print Assumptions extracted_float_action_execution_agreement.
