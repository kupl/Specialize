From compcert Require Import Clight ClightBigstep Globalenvs.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedCleanupClight.

Definition extracted_guard_selected_cleanup_globalenv : Clight.genv :=
  Clight.globalenv GuardSelectedCleanupClight.prog.

Definition extracted_fast_guard_selected_cleanup_function :
    Clight.function := GuardSelectedCleanupClight.f__CRISFastGuardSelectedCleanup.

Definition extracted_generic_guard_selected_cleanup_function :
    Clight.function := GuardSelectedCleanupClight.f__CRISGenericGuardSelectedCleanup.

Theorem extracted_guard_selected_destructor_bodies_distinct :
  Clight.fn_body GuardSelectedCleanupClight.f__CRISFastGuardSelectedDestructor <>
  Clight.fn_body GuardSelectedCleanupClight.f__CRISGenericGuardSelectedDestructor.
Proof. unfold GuardSelectedCleanupClight.f__CRISFastGuardSelectedDestructor, GuardSelectedCleanupClight.f__CRISGenericGuardSelectedDestructor;
  simpl; discriminate. Qed.

Theorem extracted_guard_selected_destructor_projection :
  statement_execution_agreement
    (Clight.fn_body GuardSelectedCleanupClight.f__CRISFastGuardSelectedDestructor)
    (Clight.fn_body GuardSelectedCleanupClight.f__CRISGenericGuardSelectedDestructor).
Proof.
  unfold GuardSelectedCleanupClight.f__CRISFastGuardSelectedDestructor, GuardSelectedCleanupClight.f__CRISGenericGuardSelectedDestructor; simpl.
  apply constant_true_branch_execution_agreement.
Qed.

Theorem extracted_guard_selected_destructor_execution_agreement :
  forall function_entry ge environment initial_temporary_environment
    initial_memory trace final_temporary_environment final_memory outcome,
    ClightBigstep.exec_stmt function_entry ge environment
      initial_temporary_environment initial_memory
      (Clight.fn_body GuardSelectedCleanupClight.f__CRISFastGuardSelectedDestructor) trace
      final_temporary_environment final_memory outcome <->
    ClightBigstep.exec_stmt function_entry ge environment
      initial_temporary_environment initial_memory
      (Clight.fn_body GuardSelectedCleanupClight.f__CRISGenericGuardSelectedDestructor) trace
      final_temporary_environment final_memory outcome.
Proof.
  exact extracted_guard_selected_destructor_projection.
Qed.

Theorem extracted_guard_selected_cleanup_bodies_distinct :
  Clight.fn_body GuardSelectedCleanupClight.f__CRISFastGuardSelectedCleanup <>
  Clight.fn_body GuardSelectedCleanupClight.f__CRISGenericGuardSelectedCleanup.
Proof. unfold GuardSelectedCleanupClight.f__CRISFastGuardSelectedCleanup, GuardSelectedCleanupClight.f__CRISGenericGuardSelectedCleanup;
  simpl; discriminate. Qed.

Theorem extracted_guard_selected_cleanup_projection :
  statement_execution_agreement
    (Clight.fn_body GuardSelectedCleanupClight.f__CRISFastGuardSelectedCleanup)
    (Clight.fn_body GuardSelectedCleanupClight.f__CRISGenericGuardSelectedCleanup).
Proof.
  unfold GuardSelectedCleanupClight.f__CRISFastGuardSelectedCleanup, GuardSelectedCleanupClight.f__CRISGenericGuardSelectedCleanup; simpl.
  apply statement_if_then_execution_agreement.
  apply statement_sequence_right_execution_agreement.
  apply statement_if_then_execution_agreement.
  apply statement_sequence_right_execution_agreement.
  apply constant_true_branch_execution_agreement.
Qed.

Theorem extracted_guard_selected_cleanup_execution_agreement :
  forall function_entry ge environment initial_temporary_environment
    initial_memory trace final_temporary_environment final_memory outcome,
    ClightBigstep.exec_stmt function_entry ge environment
      initial_temporary_environment initial_memory
      (Clight.fn_body GuardSelectedCleanupClight.f__CRISFastGuardSelectedCleanup) trace
      final_temporary_environment final_memory outcome <->
    ClightBigstep.exec_stmt function_entry ge environment
      initial_temporary_environment initial_memory
      (Clight.fn_body GuardSelectedCleanupClight.f__CRISGenericGuardSelectedCleanup) trace
      final_temporary_environment final_memory outcome.
Proof.
  exact extracted_guard_selected_cleanup_projection.
Qed.

Print Assumptions extracted_guard_selected_destructor_bodies_distinct.
Print Assumptions extracted_guard_selected_destructor_projection.
Print Assumptions extracted_guard_selected_destructor_execution_agreement.
Print Assumptions extracted_guard_selected_cleanup_bodies_distinct.
Print Assumptions extracted_guard_selected_cleanup_projection.
Print Assumptions extracted_guard_selected_cleanup_execution_agreement.
