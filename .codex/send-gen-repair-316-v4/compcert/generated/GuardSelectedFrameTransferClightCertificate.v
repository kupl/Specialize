From Stdlib Require Import ZArith.
From compcert Require Import Clight ClightBigstep Globalenvs.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedFrameTransferClight.

Definition extracted_guard_selected_frame_transfer_globalenv : Clight.genv :=
  Clight.globalenv GuardSelectedFrameTransferClight.prog.

Definition extracted_fast_guard_selected_frame_transfer_function :
    Clight.function := GuardSelectedFrameTransferClight.f__CRISFastSendSelected.

Definition extracted_generic_guard_selected_frame_transfer_function :
    Clight.function := GuardSelectedFrameTransferClight.f__CRISGenericSendSelected.

Theorem extracted_guard_selected_frame_transfer_bodies_distinct :
  Clight.fn_body GuardSelectedFrameTransferClight.f__CRISFastSendSelected <> Clight.fn_body GuardSelectedFrameTransferClight.f__CRISGenericSendSelected.
Proof. unfold GuardSelectedFrameTransferClight.f__CRISFastSendSelected, GuardSelectedFrameTransferClight.f__CRISGenericSendSelected; simpl; discriminate. Qed.

Theorem extracted_guard_selected_frame_transfer_projection :
  statement_execution_agreement
    (Clight.fn_body GuardSelectedFrameTransferClight.f__CRISFastSendSelected)
    (Clight.fn_body GuardSelectedFrameTransferClight.f__CRISGenericSendSelected).
Proof.
  unfold GuardSelectedFrameTransferClight.f__CRISFastSendSelected, GuardSelectedFrameTransferClight.f__CRISGenericSendSelected; simpl.
  apply constant_true_branch_execution_agreement.
Qed.

Definition extracted_guard_selected_frame_recursion_normalization :=
  guarded_recursion_entry_normalization.

Theorem extracted_fast_guard_selected_frame_transfer_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_guard_selected_frame_transfer_globalenv
      GuardSelectedFrameTransferClight.__CRISFastSendSelected = Some block /\
    Genv.find_def extracted_guard_selected_frame_transfer_globalenv block =
      Some (AST.Gfun (Ctypes.Internal GuardSelectedFrameTransferClight.f__CRISFastSendSelected)).
Proof.
  unfold extracted_guard_selected_frame_transfer_globalenv.
  apply Genv.find_def_symbol. reflexivity.
Qed.

Theorem extracted_generic_guard_selected_frame_transfer_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_guard_selected_frame_transfer_globalenv
      GuardSelectedFrameTransferClight.__CRISGenericSendSelected = Some block /\
    Genv.find_def extracted_guard_selected_frame_transfer_globalenv block =
      Some (AST.Gfun (Ctypes.Internal GuardSelectedFrameTransferClight.f__CRISGenericSendSelected)).
Proof.
  unfold extracted_guard_selected_frame_transfer_globalenv.
  apply Genv.find_def_symbol. reflexivity.
Qed.

Theorem extracted_guard_selected_frame_transfer_execution_agreement :
  statement_execution_agreement
    (Clight.fn_body GuardSelectedFrameTransferClight.f__CRISFastSendSelected)
    (Clight.fn_body GuardSelectedFrameTransferClight.f__CRISGenericSendSelected) /\
  forall remaining slow_check_result,
    (1 < remaining)%Z ->
    direct_guarded_recursion_entry remaining =
    checked_guarded_recursion_entry remaining slow_check_result.
Proof.
  split.
  - exact extracted_guard_selected_frame_transfer_projection.
  - exact guarded_recursion_entry_normalization.
Qed.

Print Assumptions extracted_guard_selected_frame_transfer_bodies_distinct.
Print Assumptions extracted_guard_selected_frame_transfer_projection.
Print Assumptions extracted_guard_selected_frame_recursion_normalization.
Print Assumptions
  extracted_fast_guard_selected_frame_transfer_globalenv_binding.
Print Assumptions
  extracted_generic_guard_selected_frame_transfer_globalenv_binding.
Print Assumptions
  extracted_guard_selected_frame_transfer_execution_agreement.
