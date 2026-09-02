From Stdlib Require Import String.
From compcert Require Import Clight Globalenvs.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import BinaryExtendRow15compactlong_float_subtractClight.

Open Scope string_scope.

Theorem extracted_fast_generic_clight_identity :
  BinaryExtendRow15compactlong_float_subtractClight.f__CRISFast =
  BinaryExtendRow15compactlong_float_subtractClight.f__CRISGeneric.
Proof. reflexivity. Qed.

Definition extracted_checked_identical_action_pair :
    checked_identical_action_pair :=
  {| ciap_fast_function := BinaryExtendRow15compactlong_float_subtractClight.f__CRISFast;
     ciap_generic_function := BinaryExtendRow15compactlong_float_subtractClight.f__CRISGeneric;
     ciap_function_identity := extracted_fast_generic_clight_identity |}.

Definition extracted_action_globalenv : genv :=
  Clight.globalenv BinaryExtendRow15compactlong_float_subtractClight.prog.

Theorem extracted_fast_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_action_globalenv
      BinaryExtendRow15compactlong_float_subtractClight.__CRISFast = Some block /\
    Genv.find_def extracted_action_globalenv block =
      Some (AST.Gfun
        (Ctypes.Internal BinaryExtendRow15compactlong_float_subtractClight.f__CRISFast)).
Proof.
  unfold extracted_action_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_generic_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_action_globalenv
      BinaryExtendRow15compactlong_float_subtractClight.__CRISGeneric = Some block /\
    Genv.find_def extracted_action_globalenv block =
      Some (AST.Gfun
        (Ctypes.Internal BinaryExtendRow15compactlong_float_subtractClight.f__CRISGeneric)).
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
