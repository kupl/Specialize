From compcert Require Import Clight ClightBigstep Events Maps.
From compcert Require Import Memory Integers Values.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardedUnaryStackCommitClight.

Definition extracted_fast_stack_memory_realization :
    generated_unary_stack_memory_realization :=
  GeneratedMemoryOverwriteCurrent.

Theorem extracted_fast_stack_commit_body_binding :
  Clight.fn_body GuardedUnaryStackCommitClight.f__CRISFastStackCommit =
  generated_unary_stack_memory_body
    extracted_fast_stack_memory_realization
    GuardedUnaryStackCommitClight._stack_pointer GuardedUnaryStackCommitClight._result
    GuardedUnaryStackCommitClight._selected_true GuardedUnaryStackCommitClight._t'1.
Proof. reflexivity. Qed.

Theorem extracted_generic_stack_commit_body_binding :
  Clight.fn_body GuardedUnaryStackCommitClight.f__CRISGenericStackCommit =
  generated_unary_stack_memory_body GeneratedMemoryPopPush
    GuardedUnaryStackCommitClight._stack_pointer GuardedUnaryStackCommitClight._result
    GuardedUnaryStackCommitClight._selected_true GuardedUnaryStackCommitClight._t'1.
Proof. reflexivity. Qed.

Definition extracted_fast_cleanup_frame_publication_kind :
    generated_unary_cleanup_frame_publication_kind :=
  GeneratedCleanupNoPublication.

Definition extracted_generic_cleanup_frame_publication_kind :
    generated_unary_cleanup_frame_publication_kind :=
  GeneratedCleanupPublishInputExcluded.

Definition extracted_cleanup_frame_observation_kind :
    generated_unary_cleanup_frame_observation_kind :=
  GeneratedCleanupObserveInputExcluded.

Theorem extracted_fast_cleanup_callback_publication_binding :
  generated_cleanup_callback_publication_of_frame_kind
    extracted_fast_cleanup_frame_publication_kind =
  GeneratedCleanupFrameUnpublished.
Proof. reflexivity. Qed.

Theorem extracted_generic_cleanup_callback_publication_binding :
  generated_cleanup_callback_publication_of_frame_kind
    extracted_generic_cleanup_frame_publication_kind =
  GeneratedCleanupFramePublished.
Proof. reflexivity. Qed.

Theorem extracted_fast_cleanup_frame_context_body_binding :
  Clight.fn_body GuardedUnaryStackCommitClight.f__CRISFastCleanupFrameContext =
  generated_unary_cleanup_frame_publication_body
    extracted_fast_cleanup_frame_publication_kind
    extracted_cleanup_frame_observation_kind
    GuardedUnaryStackCommitClight._frame_stackpointer_cell GuardedUnaryStackCommitClight._entry_stack_pointer.
Proof. reflexivity. Qed.

Theorem extracted_generic_cleanup_frame_context_body_binding :
  Clight.fn_body GuardedUnaryStackCommitClight.f__CRISGenericCleanupFrameContext =
  generated_unary_cleanup_frame_publication_body
    extracted_generic_cleanup_frame_publication_kind
    extracted_cleanup_frame_observation_kind
    GuardedUnaryStackCommitClight._frame_stackpointer_cell GuardedUnaryStackCommitClight._entry_stack_pointer.
Proof. reflexivity. Qed.

Theorem extracted_cleanup_frame_context_body_binding :
  Clight.fn_body GuardedUnaryStackCommitClight.f__CRISFastCleanupFrameContext =
    generated_unary_cleanup_frame_publication_body
      extracted_fast_cleanup_frame_publication_kind
      extracted_cleanup_frame_observation_kind
      GuardedUnaryStackCommitClight._frame_stackpointer_cell GuardedUnaryStackCommitClight._entry_stack_pointer /\
  Clight.fn_body GuardedUnaryStackCommitClight.f__CRISGenericCleanupFrameContext =
    generated_unary_cleanup_frame_publication_body
      extracted_generic_cleanup_frame_publication_kind
      extracted_cleanup_frame_observation_kind
      GuardedUnaryStackCommitClight._frame_stackpointer_cell GuardedUnaryStackCommitClight._entry_stack_pointer.
Proof.
  split.
  - exact extracted_fast_cleanup_frame_context_body_binding.
  - exact extracted_generic_cleanup_frame_context_body_binding.
Qed.

Theorem extracted_cleanup_frame_context_execution_agreement :
  forall function_entry ge environment temporary_environment
    initial_memory fast_final_memory generic_final_memory
    frame_cell_block stack_block frame_cell_offset
    entry_stack_pointer_offset,
    temporary_environment ! GuardedUnaryStackCommitClight._frame_stackpointer_cell =
      Some (Values.Vptr frame_cell_block frame_cell_offset) ->
    temporary_environment ! GuardedUnaryStackCommitClight._entry_stack_pointer =
      Some (Values.Vptr stack_block entry_stack_pointer_offset) ->
    generated_unary_cleanup_frame_publication_access_condition
      extracted_fast_cleanup_frame_publication_kind
      initial_memory fast_final_memory frame_cell_block stack_block
      frame_cell_offset entry_stack_pointer_offset ->
    generated_unary_cleanup_frame_publication_access_condition
      extracted_generic_cleanup_frame_publication_kind
      initial_memory generic_final_memory frame_cell_block stack_block
      frame_cell_offset entry_stack_pointer_offset ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment initial_memory
      (Clight.fn_body GuardedUnaryStackCommitClight.f__CRISFastCleanupFrameContext)
      Events.E0 temporary_environment fast_final_memory
      (ClightBigstep.Out_return
        (Some (Values.Vptr stack_block
          (match extracted_cleanup_frame_observation_kind with
           | GeneratedCleanupObserveEntry => entry_stack_pointer_offset
           | GeneratedCleanupObserveInputExcluded =>
               generated_unary_stack_memory_top_offset
                 entry_stack_pointer_offset
           end), generated_unary_stack_memory_pointer_type))) /\
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment initial_memory
      (Clight.fn_body GuardedUnaryStackCommitClight.f__CRISGenericCleanupFrameContext)
      Events.E0 temporary_environment generic_final_memory
      (ClightBigstep.Out_return
        (Some (Values.Vptr stack_block
          (match extracted_cleanup_frame_observation_kind with
           | GeneratedCleanupObserveEntry => entry_stack_pointer_offset
           | GeneratedCleanupObserveInputExcluded =>
               generated_unary_stack_memory_top_offset
                 entry_stack_pointer_offset
           end), generated_unary_stack_memory_pointer_type))).
Proof.
  intros function_entry ge environment temporary_environment
    initial_memory fast_final_memory generic_final_memory
    frame_cell_block stack_block frame_cell_offset
    entry_stack_pointer_offset Hframe_cell Hentry Hfast Hgeneric.
  split.
  - rewrite extracted_fast_cleanup_frame_context_body_binding.
    eapply generated_unary_cleanup_frame_publication_body_executes;
      eassumption.
  - rewrite extracted_generic_cleanup_frame_context_body_binding.
    eapply generated_unary_cleanup_frame_publication_body_executes;
      eassumption.
Qed.

Definition extracted_compiled_frame_publication_adequacy :=
  extracted_cleanup_frame_context_execution_agreement.

Theorem extracted_stack_commit_execution_agreement :
  forall function_entry ge environment temporary_environment
    initial_memory fast_final_memory generic_final_memory
    stack_block stack_pointer_offset result_block result_offset truth,
    temporary_environment ! GuardedUnaryStackCommitClight._stack_pointer =
      Some (Values.Vptr stack_block stack_pointer_offset) ->
    temporary_environment ! GuardedUnaryStackCommitClight._result =
      Some (Values.Vptr result_block result_offset) ->
    temporary_environment ! GuardedUnaryStackCommitClight._selected_true =
      Some (Values.Vint truth) ->
    generated_unary_stack_memory_boolean_result truth ->
    generated_unary_stack_memory_access_condition
      extracted_fast_stack_memory_realization
      initial_memory fast_final_memory stack_block stack_pointer_offset
      result_block result_offset ->
    generated_unary_stack_memory_access_condition
      GeneratedMemoryPopPush initial_memory generic_final_memory
      stack_block stack_pointer_offset result_block result_offset ->
    exists fast_final_temporary_environment
      generic_final_temporary_environment,
      ClightBigstep.exec_stmt function_entry ge environment
        temporary_environment initial_memory
        (Clight.fn_body GuardedUnaryStackCommitClight.f__CRISFastStackCommit)
        Events.E0 fast_final_temporary_environment fast_final_memory
        (ClightBigstep.Out_return
          (Some (Values.Vptr result_block result_offset,
            generated_unary_stack_memory_observed_value_type))) /\
      ClightBigstep.exec_stmt function_entry ge environment
        temporary_environment initial_memory
        (Clight.fn_body GuardedUnaryStackCommitClight.f__CRISGenericStackCommit)
        Events.E0 generic_final_temporary_environment generic_final_memory
        (ClightBigstep.Out_return
          (Some (Values.Vptr result_block result_offset,
            generated_unary_stack_memory_observed_value_type))) /\
      fast_final_temporary_environment ! GuardedUnaryStackCommitClight._stack_pointer =
        Some (Values.Vptr stack_block stack_pointer_offset) /\
      generic_final_temporary_environment ! GuardedUnaryStackCommitClight._stack_pointer =
        Some (Values.Vptr stack_block stack_pointer_offset).
Proof.
  intros function_entry ge environment temporary_environment
    initial_memory fast_final_memory generic_final_memory
    stack_block stack_pointer_offset result_block result_offset truth
    Hstack_pointer Hresult Hselected Hboolean Hfast_access Hgeneric_access.
  assert (Hstack_result :
    GuardedUnaryStackCommitClight._stack_pointer <> GuardedUnaryStackCommitClight._result) by
    (vm_compute; congruence).
  assert (Hstack_selected :
    GuardedUnaryStackCommitClight._stack_pointer <> GuardedUnaryStackCommitClight._selected_true) by
    (vm_compute; congruence).
  assert (Htemporary_stack :
    GuardedUnaryStackCommitClight._t'1 <> GuardedUnaryStackCommitClight._stack_pointer) by
    (vm_compute; congruence).
  destruct (generated_unary_stack_memory_body_executes
    function_entry ge environment temporary_environment initial_memory
    fast_final_memory extracted_fast_stack_memory_realization
    GuardedUnaryStackCommitClight._stack_pointer GuardedUnaryStackCommitClight._result GuardedUnaryStackCommitClight._selected_true
    GuardedUnaryStackCommitClight._t'1 stack_block stack_pointer_offset result_block result_offset
    truth Hstack_result Hstack_selected Htemporary_stack Hstack_pointer
    Hresult Hselected Hboolean Hfast_access)
    as (fast_final & Hfast & Hfast_stack).
  destruct (generated_unary_stack_memory_body_executes
    function_entry ge environment temporary_environment initial_memory
    generic_final_memory GeneratedMemoryPopPush
    GuardedUnaryStackCommitClight._stack_pointer GuardedUnaryStackCommitClight._result GuardedUnaryStackCommitClight._selected_true
    GuardedUnaryStackCommitClight._t'1 stack_block stack_pointer_offset result_block result_offset
    truth Hstack_result Hstack_selected Htemporary_stack Hstack_pointer
    Hresult Hselected Hboolean Hgeneric_access)
    as (generic_final & Hgeneric & Hgeneric_stack).
  exists fast_final, generic_final.
  repeat split.
  - rewrite extracted_fast_stack_commit_body_binding.
    exact Hfast.
  - rewrite extracted_generic_stack_commit_body_binding.
    exact Hgeneric.
  - exact Hfast_stack.
  - exact Hgeneric_stack.
Qed.

Print Assumptions extracted_fast_stack_commit_body_binding.
Print Assumptions extracted_generic_stack_commit_body_binding.
Print Assumptions extracted_fast_cleanup_frame_context_body_binding.
Print Assumptions extracted_generic_cleanup_frame_context_body_binding.
Print Assumptions extracted_fast_cleanup_callback_publication_binding.
Print Assumptions extracted_generic_cleanup_callback_publication_binding.
Print Assumptions extracted_cleanup_frame_context_body_binding.
Print Assumptions extracted_cleanup_frame_context_execution_agreement.
Print Assumptions extracted_compiled_frame_publication_adequacy.
Print Assumptions extracted_stack_commit_execution_agreement.
