From compcert Require Import Clight ClightBigstep Globalenvs.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedIteratorClight.

Definition extracted_guard_selected_iterator_globalenv : Clight.genv :=
  Clight.globalenv GuardSelectedIteratorClight.prog.

Definition extracted_fast_guard_selected_iterator_function :
    Clight.function := GuardSelectedIteratorClight.f__CRISFastGetIterSelected.

Definition extracted_generic_guard_selected_iterator_function :
    Clight.function := GuardSelectedIteratorClight.f__CRISGenericGetIterSelected.

Theorem extracted_guard_selected_iterator_bodies_distinct :
  Clight.fn_body GuardSelectedIteratorClight.f__CRISFastGetIterSelected <> Clight.fn_body GuardSelectedIteratorClight.f__CRISGenericGetIterSelected.
Proof. unfold GuardSelectedIteratorClight.f__CRISFastGetIterSelected, GuardSelectedIteratorClight.f__CRISGenericGetIterSelected; simpl; discriminate. Qed.

Theorem extracted_guard_selected_iterator_projection :
  statement_execution_agreement
    (Clight.fn_body GuardSelectedIteratorClight.f__CRISFastGetIterSelected)
    (Clight.fn_body GuardSelectedIteratorClight.f__CRISGenericGetIterSelected).
Proof.
  unfold GuardSelectedIteratorClight.f__CRISFastGetIterSelected, GuardSelectedIteratorClight.f__CRISGenericGetIterSelected; simpl.

  eapply statement_execution_agreement_transitive.
  - apply constant_true_branch_execution_agreement.
  - apply constant_false_branch_execution_agreement.
Qed.

Theorem extracted_fast_guard_selected_iterator_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_guard_selected_iterator_globalenv
      GuardSelectedIteratorClight.__CRISFastGetIterSelected = Some block /\
    Genv.find_def extracted_guard_selected_iterator_globalenv block =
      Some (AST.Gfun (Ctypes.Internal GuardSelectedIteratorClight.f__CRISFastGetIterSelected)).
Proof.
  unfold extracted_guard_selected_iterator_globalenv.
  apply Genv.find_def_symbol. reflexivity.
Qed.

Theorem extracted_generic_guard_selected_iterator_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_guard_selected_iterator_globalenv
      GuardSelectedIteratorClight.__CRISGenericGetIterSelected = Some block /\
    Genv.find_def extracted_guard_selected_iterator_globalenv block =
      Some (AST.Gfun (Ctypes.Internal GuardSelectedIteratorClight.f__CRISGenericGetIterSelected)).
Proof.
  unfold extracted_guard_selected_iterator_globalenv.
  apply Genv.find_def_symbol. reflexivity.
Qed.


Definition extracted_guard_selected_iterator_execution_agreement :=
  extracted_guard_selected_iterator_projection.


Print Assumptions extracted_guard_selected_iterator_bodies_distinct.
Print Assumptions extracted_guard_selected_iterator_projection.
Print Assumptions extracted_fast_guard_selected_iterator_globalenv_binding.
Print Assumptions extracted_generic_guard_selected_iterator_globalenv_binding.
Print Assumptions extracted_guard_selected_iterator_execution_agreement.
