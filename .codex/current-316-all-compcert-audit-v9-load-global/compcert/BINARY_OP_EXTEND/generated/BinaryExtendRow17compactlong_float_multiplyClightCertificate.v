From Stdlib Require Import String.
From compcert Require Import Clight Globalenvs.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import BinaryExtendRow17compactlong_float_multiplyClight.

Open Scope string_scope.

Theorem extracted_fast_generic_clight_identity :
  BinaryExtendRow17compactlong_float_multiplyClight.f__CRISFast =
  BinaryExtendRow17compactlong_float_multiplyClight.f__CRISGeneric.
Proof. reflexivity. Qed.

Definition extracted_checked_identical_action_pair :
    checked_identical_action_pair :=
  {| ciap_fast_function := BinaryExtendRow17compactlong_float_multiplyClight.f__CRISFast;
     ciap_generic_function := BinaryExtendRow17compactlong_float_multiplyClight.f__CRISGeneric;
     ciap_function_identity := extracted_fast_generic_clight_identity |}.

Definition extracted_action_globalenv : genv :=
  Clight.globalenv BinaryExtendRow17compactlong_float_multiplyClight.prog.

Theorem extracted_fast_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_action_globalenv
      BinaryExtendRow17compactlong_float_multiplyClight.__CRISFast = Some block /\
    Genv.find_def extracted_action_globalenv block =
      Some (AST.Gfun
        (Ctypes.Internal BinaryExtendRow17compactlong_float_multiplyClight.f__CRISFast)).
Proof.
  unfold extracted_action_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_generic_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_action_globalenv
      BinaryExtendRow17compactlong_float_multiplyClight.__CRISGeneric = Some block /\
    Genv.find_def extracted_action_globalenv block =
      Some (AST.Gfun
        (Ctypes.Internal BinaryExtendRow17compactlong_float_multiplyClight.f__CRISGeneric)).
Proof.
  unfold extracted_action_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Definition extracted_action_execution_agreement :=
  checked_identical_action_pair_observation_agreement
    extracted_checked_identical_action_pair
    Clight.function_entry2 extracted_action_globalenv.

Print Assumptions extracted_fast_generic_clight_identity.
Print Assumptions extracted_checked_identical_action_pair.
Print Assumptions extracted_fast_globalenv_binding.
Print Assumptions extracted_generic_globalenv_binding.
Print Assumptions extracted_action_execution_agreement.
