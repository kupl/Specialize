From compcert Require Import AST Clight ClightBigstep Ctypes
  Events Globalenvs Maps Memory Values.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import StackRefCleanupHelperClight.

Definition extracted_stackref_cleanup_globalenv : Clight.genv :=
  Clight.globalenv StackRefCleanupHelperClight.prog.

Theorem extracted_fast_close_function_identity :
  StackRefCleanupHelperClight.f_PyStackRef_XCLOSE = StackRefCleanupHelperClight.f_PyStackRef_CLOSE.
Proof. reflexivity. Qed.

Definition extracted_fast_close_pair : checked_identical_action_pair :=
  {| ciap_fast_function := StackRefCleanupHelperClight.f_PyStackRef_XCLOSE;
     ciap_generic_function := StackRefCleanupHelperClight.f_PyStackRef_CLOSE;
     ciap_function_identity :=
       extracted_fast_close_function_identity |}.

Theorem extracted_fast_close_execution_agreement :
  forall function_entry ge initial_environment
    initial_temporary_environment initial_memory trace
    final_temporary_environment final_memory outcome,
    identical_action_execution function_entry ge
      (Clight.fn_body StackRefCleanupHelperClight.f_PyStackRef_XCLOSE) initial_environment
      initial_temporary_environment initial_memory trace
      final_temporary_environment final_memory outcome <->
    identical_action_execution function_entry ge
      (Clight.fn_body StackRefCleanupHelperClight.f_PyStackRef_CLOSE) initial_environment
      initial_temporary_environment initial_memory trace
      final_temporary_environment final_memory outcome.
Proof.
  intros.
  exact (checked_identical_action_pair_observation_agreement
    extracted_fast_close_pair function_entry ge initial_environment
    initial_temporary_environment initial_memory trace
    final_temporary_environment final_memory outcome).
Qed.

Theorem extracted_fast_source_cleanup_call_body_binding :
  Clight.fn_body StackRefCleanupHelperClight.f__CRISFastSourceCleanup =
  generated_stackref_cleanup_source_call_body StackRefCleanupHelperClight._PyStackRef_XCLOSE
    StackRefCleanupHelperClight._value StackRefCleanupHelperClight.__187.
Proof. reflexivity. Qed.

Theorem extracted_generic_source_cleanup_call_body_binding :
  Clight.fn_body StackRefCleanupHelperClight.f__CRISGenericSourceCleanup =
  generated_stackref_cleanup_source_call_body StackRefCleanupHelperClight._PyStackRef_CLOSE
    StackRefCleanupHelperClight._value StackRefCleanupHelperClight.__187.
Proof. reflexivity. Qed.

Theorem extracted_canonical_cleanup_call_body_binding :
  Clight.fn_body StackRefCleanupHelperClight.f__CRISStackRefClose =
  generated_stackref_cleanup_source_call_body StackRefCleanupHelperClight._PyStackRef_CLOSE
    StackRefCleanupHelperClight._value StackRefCleanupHelperClight.__187.
Proof. reflexivity. Qed.

Theorem extracted_fast_cleanup_helper_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_stackref_cleanup_globalenv
      StackRefCleanupHelperClight._PyStackRef_XCLOSE = Some block /\
    Genv.find_def extracted_stackref_cleanup_globalenv block =
      Some (AST.Gfun (Ctypes.Internal StackRefCleanupHelperClight.f_PyStackRef_CLOSE)).
Proof.
  unfold extracted_stackref_cleanup_globalenv.
  rewrite <- extracted_fast_close_function_identity.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_generic_cleanup_helper_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_stackref_cleanup_globalenv
      StackRefCleanupHelperClight._PyStackRef_CLOSE = Some block /\
    Genv.find_def extracted_stackref_cleanup_globalenv block =
      Some (AST.Gfun (Ctypes.Internal StackRefCleanupHelperClight.f_PyStackRef_CLOSE)).
Proof.
  unfold extracted_stackref_cleanup_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

(** The exact generated-C wrapper bodies have the same complete execution
    observations.  The proof resolves both call symbols in the compiled
    global environment; no helper behavior is supplied as a premise. *)
Theorem extracted_generated_cleanup_call_execution_agreement :
  forall function_entry environment initial_temporary_environment
    initial_memory trace final_temporary_environment final_memory outcome,
    environment ! StackRefCleanupHelperClight._PyStackRef_XCLOSE = None ->
    environment ! StackRefCleanupHelperClight._PyStackRef_CLOSE = None ->
    identical_action_execution function_entry
      extracted_stackref_cleanup_globalenv (Clight.fn_body StackRefCleanupHelperClight.f__CRISFastSourceCleanup)
      environment initial_temporary_environment initial_memory trace
      final_temporary_environment final_memory outcome <->
    identical_action_execution function_entry
      extracted_stackref_cleanup_globalenv (Clight.fn_body StackRefCleanupHelperClight.f__CRISGenericSourceCleanup)
      environment initial_temporary_environment initial_memory trace
      final_temporary_environment final_memory outcome.
Proof.
  intros function_entry environment initial_temporary_environment
    initial_memory trace final_temporary_environment final_memory outcome
    Hfast_local Hgeneric_local.
  rewrite extracted_fast_source_cleanup_call_body_binding.
  rewrite extracted_generic_source_cleanup_call_body_binding.
  destruct extracted_fast_cleanup_helper_globalenv_binding as
    (fast_block & Hfast_symbol & Hfast_definition).
  destruct extracted_generic_cleanup_helper_globalenv_binding as
    (generic_block & Hgeneric_symbol & Hgeneric_definition).
  eapply
    generated_stackref_cleanup_source_call_bodies_observationally_equivalent
      with (fast_block := fast_block) (generic_block := generic_block).
  - exact Hfast_local.
  - exact Hgeneric_local.
  - exact Hfast_symbol.
  - exact Hgeneric_symbol.
  - exact Hfast_definition.
  - exact Hgeneric_definition.
Qed.

Theorem extracted_fast_canonical_cleanup_execution_agreement :
  forall function_entry environment initial_temporary_environment
    initial_memory trace final_temporary_environment final_memory outcome,
    environment ! StackRefCleanupHelperClight._PyStackRef_XCLOSE = None ->
    environment ! StackRefCleanupHelperClight._PyStackRef_CLOSE = None ->
    identical_action_execution function_entry
      extracted_stackref_cleanup_globalenv (Clight.fn_body StackRefCleanupHelperClight.f__CRISFastSourceCleanup)
      environment initial_temporary_environment initial_memory trace
      final_temporary_environment final_memory outcome <->
    identical_action_execution function_entry
      extracted_stackref_cleanup_globalenv
      (Clight.fn_body StackRefCleanupHelperClight.f__CRISStackRefClose) environment
      initial_temporary_environment initial_memory trace
      final_temporary_environment final_memory outcome.
Proof.
  intros function_entry environment initial_temporary_environment
    initial_memory trace final_temporary_environment final_memory outcome
    Hfast_local Hgeneric_local.
  rewrite extracted_fast_source_cleanup_call_body_binding.
  rewrite extracted_canonical_cleanup_call_body_binding.
  destruct extracted_fast_cleanup_helper_globalenv_binding as
    (fast_block & Hfast_symbol & Hfast_definition).
  destruct extracted_generic_cleanup_helper_globalenv_binding as
    (generic_block & Hgeneric_symbol & Hgeneric_definition).
  eapply
    generated_stackref_cleanup_source_call_bodies_observationally_equivalent
      with (fast_block := fast_block) (generic_block := generic_block).
  - exact Hfast_local.
  - exact Hgeneric_local.
  - exact Hfast_symbol.
  - exact Hgeneric_symbol.
  - exact Hfast_definition.
  - exact Hgeneric_definition.
Qed.

Print Assumptions extracted_fast_close_function_identity.
Print Assumptions extracted_fast_close_execution_agreement.
Print Assumptions extracted_fast_source_cleanup_call_body_binding.
Print Assumptions extracted_generic_source_cleanup_call_body_binding.
Print Assumptions extracted_canonical_cleanup_call_body_binding.
Print Assumptions extracted_generated_cleanup_call_execution_agreement.
Print Assumptions extracted_fast_canonical_cleanup_execution_agreement.
