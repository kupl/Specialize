From Stdlib Require Import ZArith.
From compcert Require Import Clight ClightBigstep Globalenvs.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedCallExactFrameClight.

Definition extracted_guard_selected_call_exact_frame_globalenv :
    Clight.genv :=
  Clight.globalenv GuardSelectedCallExactFrameClight.prog.

Definition extracted_fast_call_exact_frame_function :
    Clight.function := GuardSelectedCallExactFrameClight.f__CRISFastExactCallFrame.
Definition extracted_generic_call_exact_frame_function :
    Clight.function := GuardSelectedCallExactFrameClight.f__CRISGenericSelectedExactCallFrame.

Theorem extracted_call_exact_frame_bodies_distinct :
  Clight.fn_body GuardSelectedCallExactFrameClight.f__CRISFastExactCallFrame <> Clight.fn_body GuardSelectedCallExactFrameClight.f__CRISGenericSelectedExactCallFrame.
Proof. unfold GuardSelectedCallExactFrameClight.f__CRISFastExactCallFrame, GuardSelectedCallExactFrameClight.f__CRISGenericSelectedExactCallFrame; simpl; discriminate. Qed.

Theorem extracted_call_exact_frame_projection :
  statement_execution_agreement
    (Clight.fn_body GuardSelectedCallExactFrameClight.f__CRISFastExactCallFrame)
    (Clight.fn_body GuardSelectedCallExactFrameClight.f__CRISGenericSelectedExactCallFrame).
Proof.
  unfold GuardSelectedCallExactFrameClight.f__CRISFastExactCallFrame, GuardSelectedCallExactFrameClight.f__CRISGenericSelectedExactCallFrame; simpl.
  apply constant_true_branch_execution_agreement.
Qed.

Definition extracted_call_exact_frame_recursion_normalization :=
  guarded_recursion_entry_normalization.

Theorem extracted_fast_call_exact_frame_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_guard_selected_call_exact_frame_globalenv
      GuardSelectedCallExactFrameClight.__CRISFastExactCallFrame = Some block /\
    Genv.find_def extracted_guard_selected_call_exact_frame_globalenv block =
      Some (AST.Gfun (Ctypes.Internal GuardSelectedCallExactFrameClight.f__CRISFastExactCallFrame)).
Proof.
  unfold extracted_guard_selected_call_exact_frame_globalenv.
  apply Genv.find_def_symbol. reflexivity.
Qed.

Theorem extracted_generic_call_exact_frame_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_guard_selected_call_exact_frame_globalenv
      GuardSelectedCallExactFrameClight.__CRISGenericSelectedExactCallFrame =
      Some block /\
    Genv.find_def extracted_guard_selected_call_exact_frame_globalenv block =
      Some (AST.Gfun (Ctypes.Internal GuardSelectedCallExactFrameClight.f__CRISGenericSelectedExactCallFrame)).
Proof.
  unfold extracted_guard_selected_call_exact_frame_globalenv.
  apply Genv.find_def_symbol. reflexivity.
Qed.

Theorem extracted_guard_selected_call_exact_frame_execution_agreement :
  statement_execution_agreement
    (Clight.fn_body GuardSelectedCallExactFrameClight.f__CRISFastExactCallFrame)
    (Clight.fn_body GuardSelectedCallExactFrameClight.f__CRISGenericSelectedExactCallFrame) /\
  forall remaining slow_check_result,
    (1 < remaining)%Z ->
    direct_guarded_recursion_entry remaining =
    checked_guarded_recursion_entry remaining slow_check_result.
Proof.
  split.
  - exact extracted_call_exact_frame_projection.
  - exact guarded_recursion_entry_normalization.
Qed.

Print Assumptions extracted_call_exact_frame_bodies_distinct.
Print Assumptions extracted_call_exact_frame_projection.
Print Assumptions extracted_call_exact_frame_recursion_normalization.
Print Assumptions extracted_fast_call_exact_frame_globalenv_binding.
Print Assumptions extracted_generic_call_exact_frame_globalenv_binding.
Print Assumptions
  extracted_guard_selected_call_exact_frame_execution_agreement.
