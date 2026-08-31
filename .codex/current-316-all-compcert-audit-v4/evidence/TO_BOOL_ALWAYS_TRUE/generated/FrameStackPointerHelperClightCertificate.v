From compcert Require Import AST Clight ClightBigstep Ctypes Events
  Globalenvs Maps Memory Values.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import FrameStackPointerHelperClight.

Definition extracted_frame_helper_globalenv : Clight.genv :=
  Clight.globalenv FrameStackPointerHelperClight.prog.

Definition extracted_frame_set_stackpointer_body : Clight.statement :=
  generated_frame_set_stackpointer_helper_body
    FrameStackPointerHelperClight._frame FrameStackPointerHelperClight._stack_pointer
    FrameStackPointerHelperClight.__PyInterpreterFrame FrameStackPointerHelperClight._stackpointer.

Theorem extracted_frame_set_stackpointer_body_binding :
  Clight.fn_body FrameStackPointerHelperClight.f__PyFrame_SetStackPointer =
  extracted_frame_set_stackpointer_body.
Proof. reflexivity. Qed.

Theorem extracted_frame_set_stackpointer_source_call_body_binding :
  Clight.fn_body FrameStackPointerHelperClight.f__CRISFrameSetProbe =
  generated_frame_set_stackpointer_call FrameStackPointerHelperClight.__PyFrame_SetStackPointer
    FrameStackPointerHelperClight._frame FrameStackPointerHelperClight._stack_pointer FrameStackPointerHelperClight.__PyInterpreterFrame.
Proof. reflexivity. Qed.

Theorem extracted_frame_set_stackpointer_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_frame_helper_globalenv
      FrameStackPointerHelperClight.__PyFrame_SetStackPointer = Some block /\
    Genv.find_def extracted_frame_helper_globalenv block =
      Some (AST.Gfun (Ctypes.Internal
        (generated_frame_set_stackpointer_helper_function
          FrameStackPointerHelperClight._frame FrameStackPointerHelperClight._stack_pointer
          FrameStackPointerHelperClight.__PyInterpreterFrame FrameStackPointerHelperClight._stackpointer))).
Proof.
  unfold extracted_frame_helper_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_frame_set_stackpointer_contract :
  forall function_entry ge environment temporary_environment
    initial_memory final_memory frame_block frame_offset
    field_block field_offset stack_block stack_offset,
    temporary_environment ! FrameStackPointerHelperClight._frame =
      Some (Values.Vptr frame_block frame_offset) ->
    temporary_environment ! FrameStackPointerHelperClight._stack_pointer =
      Some (Values.Vptr stack_block stack_offset) ->
    Clight.eval_lvalue ge environment temporary_environment initial_memory
      (generated_frame_stackpointer_lvalue FrameStackPointerHelperClight._frame
        FrameStackPointerHelperClight.__PyInterpreterFrame FrameStackPointerHelperClight._stackpointer)
      field_block field_offset Ctypes.Full ->
    Memory.Mem.storev AST.Mptr initial_memory
      (Values.Vptr field_block field_offset)
      (Values.Vptr stack_block stack_offset) = Some final_memory ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment initial_memory
      (Clight.fn_body FrameStackPointerHelperClight.f__PyFrame_SetStackPointer) Events.E0
      temporary_environment final_memory ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment temporary_environment
    initial_memory final_memory frame_block frame_offset
    field_block field_offset stack_block stack_offset
    Hframe Hstack Hfield Hstore.
  rewrite extracted_frame_set_stackpointer_body_binding.
  eapply generated_frame_set_stackpointer_helper_body_executes;
    eassumption.
Qed.

Theorem extracted_frame_setstackpointer_source_call_contract :
  forall environment temporary_environment initial_memory final_memory
    frame_block frame_offset field_block field_offset stack_block stack_offset,
    environment ! FrameStackPointerHelperClight.__PyFrame_SetStackPointer = None ->
    temporary_environment ! FrameStackPointerHelperClight._frame =
      Some (Values.Vptr frame_block frame_offset) ->
    temporary_environment ! FrameStackPointerHelperClight._stack_pointer =
      Some (Values.Vptr stack_block stack_offset) ->
    Clight.eval_lvalue extracted_frame_helper_globalenv Clight.empty_env
      (PTree.set FrameStackPointerHelperClight._stack_pointer
        (Values.Vptr stack_block stack_offset)
        (PTree.set FrameStackPointerHelperClight._frame
          (Values.Vptr frame_block frame_offset) (PTree.empty _)))
      initial_memory
      (generated_frame_stackpointer_lvalue FrameStackPointerHelperClight._frame
        FrameStackPointerHelperClight.__PyInterpreterFrame FrameStackPointerHelperClight._stackpointer)
      field_block field_offset Ctypes.Full ->
    Memory.Mem.storev AST.Mptr initial_memory
      (Values.Vptr field_block field_offset)
      (Values.Vptr stack_block stack_offset) = Some final_memory ->
    ClightBigstep.exec_stmt Clight.function_entry2
      extracted_frame_helper_globalenv environment temporary_environment
      initial_memory (Clight.fn_body FrameStackPointerHelperClight.f__CRISFrameSetProbe) Events.E0
      temporary_environment final_memory ClightBigstep.Out_normal.
Proof.
  intros environment temporary_environment initial_memory final_memory
    frame_block frame_offset field_block field_offset stack_block stack_offset
    Hnot_local Hframe Hstack Hfield Hstore.
  rewrite extracted_frame_set_stackpointer_source_call_body_binding.
  destruct extracted_frame_set_stackpointer_globalenv_binding as
    (function_block & Hsymbol & Hdefinition).
  eapply generated_frame_set_stackpointer_call_executes
    with (function_block := function_block).
  - vm_compute. congruence.
  - exact Hnot_local.
  - exact Hsymbol.
  - exact Hdefinition.
  - exact Hframe.
  - exact Hstack.
  - exact Hfield.
  - exact Hstore.
Qed.

Theorem extracted_stackpointervalidate_body_binding :
  Clight.fn_body FrameStackPointerHelperClight.f__PyFrame_StackPointerValidate = Clight.Sskip.
Proof. reflexivity. Qed.

Theorem extracted_stackpointervalidate_source_call_body_binding :
  Clight.fn_body FrameStackPointerHelperClight.f__CRISFrameValidateProbe =
  generated_empty_frame_validity_call FrameStackPointerHelperClight.__PyFrame_StackPointerValidate
    FrameStackPointerHelperClight._frame FrameStackPointerHelperClight.__PyInterpreterFrame.
Proof. reflexivity. Qed.

Theorem extracted_stackpointervalidate_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_frame_helper_globalenv
      FrameStackPointerHelperClight.__PyFrame_StackPointerValidate = Some block /\
    Genv.find_def extracted_frame_helper_globalenv block =
      Some (AST.Gfun (Ctypes.Internal
        (generated_empty_frame_validity_helper_function
          FrameStackPointerHelperClight._frame FrameStackPointerHelperClight.__PyInterpreterFrame))).
Proof.
  unfold extracted_frame_helper_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_stackpointervalidate_contract :
  forall function_entry ge environment temporary_environment memory,
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment memory (Clight.fn_body FrameStackPointerHelperClight.f__PyFrame_StackPointerValidate)
      Events.E0 temporary_environment memory ClightBigstep.Out_normal.
Proof.
  intros.
  rewrite extracted_stackpointervalidate_body_binding.
  apply generated_empty_frame_validity_helper_body_executes.
Qed.

Theorem extracted_stackpointervalidate_source_call_contract :
  forall environment temporary_environment memory frame_block frame_offset,
    environment ! FrameStackPointerHelperClight.__PyFrame_StackPointerValidate = None ->
    temporary_environment ! FrameStackPointerHelperClight._frame =
      Some (Values.Vptr frame_block frame_offset) ->
    ClightBigstep.exec_stmt Clight.function_entry2
      extracted_frame_helper_globalenv environment temporary_environment
      memory (Clight.fn_body FrameStackPointerHelperClight.f__CRISFrameValidateProbe) Events.E0
      temporary_environment memory ClightBigstep.Out_normal.
Proof.
  intros environment temporary_environment memory frame_block frame_offset
    Hnot_local Hframe.
  rewrite extracted_stackpointervalidate_source_call_body_binding.
  destruct extracted_stackpointervalidate_globalenv_binding as
    (function_block & Hsymbol & Hdefinition).
  eapply generated_empty_frame_validity_call_executes.
  - exact Hnot_local.
  - exact Hsymbol.
  - exact Hdefinition.
  - exact Hframe.
Qed.

Theorem extracted_stackpointerinvalidate_body_binding :
  Clight.fn_body FrameStackPointerHelperClight.f__PyFrame_StackPointerInvalidate = Clight.Sskip.
Proof. reflexivity. Qed.

Theorem extracted_stackpointerinvalidate_source_call_body_binding :
  Clight.fn_body FrameStackPointerHelperClight.f__CRISFrameInvalidateProbe =
  generated_empty_frame_validity_call FrameStackPointerHelperClight.__PyFrame_StackPointerInvalidate
    FrameStackPointerHelperClight._frame FrameStackPointerHelperClight.__PyInterpreterFrame.
Proof. reflexivity. Qed.

Theorem extracted_stackpointerinvalidate_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_frame_helper_globalenv
      FrameStackPointerHelperClight.__PyFrame_StackPointerInvalidate = Some block /\
    Genv.find_def extracted_frame_helper_globalenv block =
      Some (AST.Gfun (Ctypes.Internal
        (generated_empty_frame_validity_helper_function
          FrameStackPointerHelperClight._frame FrameStackPointerHelperClight.__PyInterpreterFrame))).
Proof.
  unfold extracted_frame_helper_globalenv.
  apply Genv.find_def_symbol.
  reflexivity.
Qed.

Theorem extracted_stackpointerinvalidate_contract :
  forall function_entry ge environment temporary_environment memory,
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment memory (Clight.fn_body FrameStackPointerHelperClight.f__PyFrame_StackPointerInvalidate)
      Events.E0 temporary_environment memory ClightBigstep.Out_normal.
Proof.
  intros.
  rewrite extracted_stackpointerinvalidate_body_binding.
  apply generated_empty_frame_validity_helper_body_executes.
Qed.

Theorem extracted_stackpointerinvalidate_source_call_contract :
  forall environment temporary_environment memory frame_block frame_offset,
    environment ! FrameStackPointerHelperClight.__PyFrame_StackPointerInvalidate = None ->
    temporary_environment ! FrameStackPointerHelperClight._frame =
      Some (Values.Vptr frame_block frame_offset) ->
    ClightBigstep.exec_stmt Clight.function_entry2
      extracted_frame_helper_globalenv environment temporary_environment
      memory (Clight.fn_body FrameStackPointerHelperClight.f__CRISFrameInvalidateProbe) Events.E0
      temporary_environment memory ClightBigstep.Out_normal.
Proof.
  intros environment temporary_environment memory frame_block frame_offset
    Hnot_local Hframe.
  rewrite extracted_stackpointerinvalidate_source_call_body_binding.
  destruct extracted_stackpointerinvalidate_globalenv_binding as
    (function_block & Hsymbol & Hdefinition).
  eapply generated_empty_frame_validity_call_executes.
  - exact Hnot_local.
  - exact Hsymbol.
  - exact Hdefinition.
  - exact Hframe.
Qed.

Print Assumptions extracted_frame_set_stackpointer_body_binding.
Print Assumptions extracted_frame_set_stackpointer_contract.
Print Assumptions extracted_frame_setstackpointer_source_call_contract.
Print Assumptions extracted_stackpointervalidate_body_binding.
Print Assumptions extracted_stackpointervalidate_contract.
Print Assumptions extracted_stackpointervalidate_source_call_contract.
Print Assumptions extracted_stackpointerinvalidate_body_binding.
Print Assumptions extracted_stackpointerinvalidate_contract.
Print Assumptions extracted_stackpointerinvalidate_source_call_contract.
