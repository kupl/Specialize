From compcert Require Import AST Clight ClightBigstep Ctypes Events
  Globalenvs Integers Maps Memory Values.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GeneratedUnaryFramePublicationClight GuardedUnaryStackCommitClightCertificate.

Definition extracted_source_frame_globalenv : Clight.genv :=
  Clight.globalenv GeneratedUnaryFramePublicationClight.prog.

Definition extracted_fast_source_frame_publication_kind :
    generated_unary_cleanup_frame_publication_kind :=
  GeneratedCleanupNoPublication.

Definition extracted_generic_source_frame_publication_kind :
    generated_unary_cleanup_frame_publication_kind :=
  GeneratedCleanupPublishInputExcluded.

Theorem extracted_fast_source_frame_prefix_body_binding :
  Clight.fn_body GeneratedUnaryFramePublicationClight.f__CRISFastSourceFramePrefix =
  generated_source_frame_publication_call_body
    extracted_fast_source_frame_publication_kind GeneratedUnaryFramePublicationClight.__PyFrame_SetStackPointer
    (Some GeneratedUnaryFramePublicationClight.__PyFrame_StackPointerValidate) GeneratedUnaryFramePublicationClight._frame GeneratedUnaryFramePublicationClight._stack_pointer GeneratedUnaryFramePublicationClight.__PyInterpreterFrame.
Proof. reflexivity. Qed.

Theorem extracted_generic_source_frame_prefix_body_binding :
  Clight.fn_body GeneratedUnaryFramePublicationClight.f__CRISGenericSourceFramePrefix =
  generated_source_frame_publication_call_body
    extracted_generic_source_frame_publication_kind GeneratedUnaryFramePublicationClight.__PyFrame_SetStackPointer
    (Some GeneratedUnaryFramePublicationClight.__PyFrame_StackPointerValidate) GeneratedUnaryFramePublicationClight._frame GeneratedUnaryFramePublicationClight._stack_pointer GeneratedUnaryFramePublicationClight.__PyInterpreterFrame.
Proof. reflexivity. Qed.

Theorem extracted_source_setter_body_binding :
  Clight.fn_body GeneratedUnaryFramePublicationClight.f__PyFrame_SetStackPointer =
  generated_frame_set_stackpointer_helper_body GeneratedUnaryFramePublicationClight._frame GeneratedUnaryFramePublicationClight._stack_pointer
    GeneratedUnaryFramePublicationClight.__PyInterpreterFrame GeneratedUnaryFramePublicationClight._stackpointer.
Proof. reflexivity. Qed.

Theorem extracted_source_setter_globalenv_binding :
  exists function_block,
    Genv.find_symbol extracted_source_frame_globalenv GeneratedUnaryFramePublicationClight.__PyFrame_SetStackPointer =
      Some function_block /\
    Genv.find_def extracted_source_frame_globalenv function_block =
      Some (AST.Gfun (Ctypes.Internal
        (generated_frame_set_stackpointer_helper_function
          GeneratedUnaryFramePublicationClight._frame GeneratedUnaryFramePublicationClight._stack_pointer GeneratedUnaryFramePublicationClight.__PyInterpreterFrame GeneratedUnaryFramePublicationClight._stackpointer))).
Proof.
  unfold extracted_source_frame_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_source_stackpointervalidate_body_binding :
  Clight.fn_body GeneratedUnaryFramePublicationClight.f__PyFrame_StackPointerValidate =
  Clight.Sskip.
Proof. reflexivity. Qed.

Theorem extracted_source_stackpointervalidate_globalenv_binding :
  exists function_block,
    Genv.find_symbol extracted_source_frame_globalenv
      GeneratedUnaryFramePublicationClight.__PyFrame_StackPointerValidate = Some function_block /\
    Genv.find_def extracted_source_frame_globalenv function_block =
      Some (AST.Gfun (Ctypes.Internal
        (generated_empty_frame_validity_helper_function
          GeneratedUnaryFramePublicationClight._frame GeneratedUnaryFramePublicationClight.__PyInterpreterFrame))).
Proof.
  unfold extracted_source_frame_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.


Theorem extracted_fast_source_abstract_publication_kind_agreement :
  extracted_fast_source_frame_publication_kind =
  GuardedUnaryStackCommitClightCertificate.extracted_fast_cleanup_frame_publication_kind.
Proof. reflexivity. Qed.

Theorem extracted_generic_source_abstract_publication_kind_agreement :
  extracted_generic_source_frame_publication_kind =
  GuardedUnaryStackCommitClightCertificate.extracted_generic_cleanup_frame_publication_kind.
Proof. reflexivity. Qed.

Theorem extracted_fast_source_callback_publication_binding :
  generated_cleanup_callback_publication_of_frame_kind
    extracted_fast_source_frame_publication_kind =
  GeneratedCleanupFrameUnpublished.
Proof. reflexivity. Qed.

Theorem extracted_generic_source_callback_publication_binding :
  generated_cleanup_callback_publication_of_frame_kind
    extracted_generic_source_frame_publication_kind =
  GeneratedCleanupFramePublished.
Proof. reflexivity. Qed.

Theorem extracted_fast_source_frame_prefix_executes :
  forall temporary_environment initial_memory final_memory
    frame_block frame_offset field_block
    field_offset stack_block entry_stack_pointer_offset,
    temporary_environment ! GeneratedUnaryFramePublicationClight._frame =
      Some (Values.Vptr frame_block frame_offset) ->
    temporary_environment ! GeneratedUnaryFramePublicationClight._stack_pointer =
      Some (Values.Vptr stack_block entry_stack_pointer_offset) ->
    generated_source_frame_publication_call_access_condition
      extracted_fast_source_frame_publication_kind
      extracted_source_frame_globalenv initial_memory final_memory
      GeneratedUnaryFramePublicationClight._frame GeneratedUnaryFramePublicationClight._stack_pointer GeneratedUnaryFramePublicationClight.__PyInterpreterFrame GeneratedUnaryFramePublicationClight._stackpointer
      frame_block field_block stack_block frame_offset field_offset
      entry_stack_pointer_offset ->
    exists final_temporary_environment,
      ClightBigstep.exec_stmt Clight.function_entry2
        extracted_source_frame_globalenv Clight.empty_env
        temporary_environment initial_memory
        (Clight.fn_body GeneratedUnaryFramePublicationClight.f__CRISFastSourceFramePrefix) Events.E0
        final_temporary_environment final_memory
        (ClightBigstep.Out_return
          (Some (Values.Vptr stack_block
            (match extracted_fast_source_frame_publication_kind with
             | GeneratedCleanupPublishInputExcluded =>
                 generated_unary_stack_memory_top_offset
                   entry_stack_pointer_offset
             | _ => entry_stack_pointer_offset
             end), generated_frame_stackpointer_pointer_type))) /\
      final_temporary_environment ! GeneratedUnaryFramePublicationClight._stack_pointer =
        Some (Values.Vptr stack_block
          (match extracted_fast_source_frame_publication_kind with
           | GeneratedCleanupPublishInputExcluded =>
               generated_unary_stack_memory_top_offset
                 entry_stack_pointer_offset
           | _ => entry_stack_pointer_offset
           end)).
Proof.
  intros temporary_environment initial_memory final_memory
    frame_block frame_offset field_block
    field_offset stack_block entry_stack_pointer_offset Hframe Hstack Haccess.
  rewrite extracted_fast_source_frame_prefix_body_binding.
  destruct extracted_source_setter_globalenv_binding as
    (setter_block & Hsetter_symbol & Hsetter_definition).
  eapply generated_source_frame_publication_call_body_executes
    with (setter_block := setter_block).
  - vm_compute. congruence.
  - reflexivity.
  - exact Hsetter_symbol.
  - exact Hsetter_definition.
  -
    destruct extracted_source_stackpointervalidate_globalenv_binding as
      (validity_block & Hvalidity_symbol & Hvalidity_definition).
    eapply generated_source_frame_validity_call_support_some
      with (function_block := validity_block).
    + reflexivity.
    + exact Hvalidity_symbol.
    + exact Hvalidity_definition.
  - exact Hframe.
  - exact Hstack.
  - exact Haccess.
Qed.

Theorem extracted_generic_source_frame_prefix_executes :
  forall temporary_environment initial_memory final_memory
    frame_block frame_offset field_block
    field_offset stack_block entry_stack_pointer_offset,
    temporary_environment ! GeneratedUnaryFramePublicationClight._frame =
      Some (Values.Vptr frame_block frame_offset) ->
    temporary_environment ! GeneratedUnaryFramePublicationClight._stack_pointer =
      Some (Values.Vptr stack_block entry_stack_pointer_offset) ->
    generated_source_frame_publication_call_access_condition
      extracted_generic_source_frame_publication_kind
      extracted_source_frame_globalenv initial_memory final_memory
      GeneratedUnaryFramePublicationClight._frame GeneratedUnaryFramePublicationClight._stack_pointer GeneratedUnaryFramePublicationClight.__PyInterpreterFrame GeneratedUnaryFramePublicationClight._stackpointer
      frame_block field_block stack_block frame_offset field_offset
      entry_stack_pointer_offset ->
    exists final_temporary_environment,
      ClightBigstep.exec_stmt Clight.function_entry2
        extracted_source_frame_globalenv Clight.empty_env
        temporary_environment initial_memory
        (Clight.fn_body GeneratedUnaryFramePublicationClight.f__CRISGenericSourceFramePrefix) Events.E0
        final_temporary_environment final_memory
        (ClightBigstep.Out_return
          (Some (Values.Vptr stack_block
            (match extracted_generic_source_frame_publication_kind with
             | GeneratedCleanupPublishInputExcluded =>
                 generated_unary_stack_memory_top_offset
                   entry_stack_pointer_offset
             | _ => entry_stack_pointer_offset
             end), generated_frame_stackpointer_pointer_type))) /\
      final_temporary_environment ! GeneratedUnaryFramePublicationClight._stack_pointer =
        Some (Values.Vptr stack_block
          (match extracted_generic_source_frame_publication_kind with
           | GeneratedCleanupPublishInputExcluded =>
               generated_unary_stack_memory_top_offset
                 entry_stack_pointer_offset
           | _ => entry_stack_pointer_offset
           end)).
Proof.
  intros temporary_environment initial_memory final_memory
    frame_block frame_offset field_block
    field_offset stack_block entry_stack_pointer_offset Hframe Hstack Haccess.
  rewrite extracted_generic_source_frame_prefix_body_binding.
  destruct extracted_source_setter_globalenv_binding as
    (setter_block & Hsetter_symbol & Hsetter_definition).
  eapply generated_source_frame_publication_call_body_executes
    with (setter_block := setter_block).
  - vm_compute. congruence.
  - reflexivity.
  - exact Hsetter_symbol.
  - exact Hsetter_definition.
  -
    destruct extracted_source_stackpointervalidate_globalenv_binding as
      (validity_block & Hvalidity_symbol & Hvalidity_definition).
    eapply generated_source_frame_validity_call_support_some
      with (function_block := validity_block).
    + reflexivity.
    + exact Hvalidity_symbol.
    + exact Hvalidity_definition.
  - exact Hframe.
  - exact Hstack.
  - exact Haccess.
Qed.

Definition extracted_source_frame_publication_adequacy :=
  (
   extracted_source_setter_body_binding,
   extracted_source_setter_globalenv_binding,
   extracted_source_stackpointervalidate_body_binding,
   extracted_source_stackpointervalidate_globalenv_binding,
   extracted_fast_source_frame_prefix_executes,
   extracted_generic_source_frame_prefix_executes).

Print Assumptions extracted_fast_source_frame_prefix_body_binding.
Print Assumptions extracted_generic_source_frame_prefix_body_binding.
Print Assumptions extracted_source_setter_body_binding.
Print Assumptions extracted_source_setter_globalenv_binding.
Print Assumptions extracted_source_stackpointervalidate_body_binding.
Print Assumptions extracted_source_stackpointervalidate_globalenv_binding.
Print Assumptions extracted_fast_source_frame_prefix_executes.
Print Assumptions extracted_generic_source_frame_prefix_executes.
Print Assumptions extracted_source_frame_publication_adequacy.
