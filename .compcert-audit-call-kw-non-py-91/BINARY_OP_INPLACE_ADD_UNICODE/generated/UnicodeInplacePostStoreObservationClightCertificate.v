From Stdlib Require Import ZArith String Lia.
From compcert Require Import Clight ClightBigstep Clightdefs
  Cop Ctypes Errors Events Globalenvs Integers Maps Memory Values.
From CRISCompCert Require Import CompCertUnicodeInplaceObservation.
From ClightGenerated Require Import UnicodeInplacePostStoreObservationClight.

Import Clightdefs.ClightNotations.
Local Open Scope Z_scope.
Local Open Scope string_scope.

Definition extracted_fast_function : Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISFast.
Definition extracted_generic_function : Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISGeneric.
Definition extracted_canonical_function : Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCanonical.
Definition extracted_fast_layout_function : Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISFastLayout.
Definition extracted_generic_layout_function : Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISGenericLayout.
Definition extracted_canonical_layout_function : Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCanonicalLayout.
Definition extracted_copy_kernel_function : Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCopyKernel.
Definition extracted_canonical_copy_kernel_function : Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCanonicalCopyKernel.
Definition extracted_copy_cell_1_to_1_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCopyCell1To1.
Definition extracted_canonical_copy_cell_1_to_1_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCanonicalCopyCell1To1.
Definition extracted_copy_cell_2_to_2_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCopyCell2To2.
Definition extracted_canonical_copy_cell_2_to_2_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCanonicalCopyCell2To2.
Definition extracted_copy_cell_4_to_4_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCopyCell4To4.
Definition extracted_canonical_copy_cell_4_to_4_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCanonicalCopyCell4To4.
Definition extracted_copy_cell_1_to_2_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCopyCell1To2.
Definition extracted_canonical_copy_cell_1_to_2_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCanonicalCopyCell1To2.
Definition extracted_copy_cell_1_to_4_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCopyCell1To4.
Definition extracted_canonical_copy_cell_1_to_4_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCanonicalCopyCell1To4.
Definition extracted_copy_cell_2_to_4_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCopyCell2To4.
Definition extracted_canonical_copy_cell_2_to_4_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCanonicalCopyCell2To4.
Definition extracted_copy_four_1_to_2_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCopyFour1To2.
Definition extracted_canonical_copy_four_1_to_2_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCanonicalCopyFour1To2.
Definition extracted_copy_four_1_to_4_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCopyFour1To4.
Definition extracted_canonical_copy_four_1_to_4_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCanonicalCopyFour1To4.
Definition extracted_copy_four_2_to_4_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCopyFour2To4.
Definition extracted_canonical_copy_four_2_to_4_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCanonicalCopyFour2To4.
Definition extracted_copy_four_object_1_to_2_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCopyFourObject1To2.
Definition extracted_canonical_copy_four_object_1_to_2_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCanonicalCopyFourObject1To2.
Definition extracted_copy_four_object_1_to_4_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCopyFourObject1To4.
Definition extracted_canonical_copy_four_object_1_to_4_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCanonicalCopyFourObject1To4.
Definition extracted_copy_four_object_2_to_4_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCopyFourObject2To4.
Definition extracted_canonical_copy_four_object_2_to_4_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCanonicalCopyFourObject2To4.
Definition extracted_copy_loop_object_1_to_2_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCopyLoopObject1To2.
Definition extracted_canonical_copy_loop_object_1_to_2_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCanonicalCopyLoopObject1To2.
Definition extracted_copy_loop_object_1_to_4_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCopyLoopObject1To4.
Definition extracted_canonical_copy_loop_object_1_to_4_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCanonicalCopyLoopObject1To4.
Definition extracted_copy_loop_object_2_to_4_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCopyLoopObject2To4.
Definition extracted_canonical_copy_loop_object_2_to_4_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCanonicalCopyLoopObject2To4.
Definition extracted_copy_same_kind_object_function : Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCopySameKindObject.
Definition extracted_canonical_copy_same_kind_object_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISCanonicalCopySameKindObject.
Definition extracted_resize_allocator_classifier_function :
    Clight.function :=
  UnicodeInplacePostStoreObservationClight.f__CRISResizeAllocatorClassify.
Definition extracted_copy_cell_source_identifier : AST.ident :=
  UnicodeInplacePostStoreObservationClight._from.
Definition extracted_copy_cell_destination_identifier : AST.ident :=
  UnicodeInplacePostStoreObservationClight._to.
Definition extracted_copy_cell_temporary_identifier : AST.ident :=
  UnicodeInplacePostStoreObservationClight._t'1.
Definition extracted_copy_four_object_source_identifier : AST.ident :=
  UnicodeInplacePostStoreObservationClight._from_object.
Definition extracted_copy_four_object_destination_identifier : AST.ident :=
  UnicodeInplacePostStoreObservationClight._to_object.
Definition extracted_copy_loop_from_start_identifier : AST.ident :=
  UnicodeInplacePostStoreObservationClight._from_start.
Definition extracted_copy_loop_to_start_identifier : AST.ident :=
  UnicodeInplacePostStoreObservationClight._to_start.
Definition extracted_copy_loop_how_many_identifier : AST.ident :=
  UnicodeInplacePostStoreObservationClight._how_many.
Definition extracted_strategy_identifier : AST.ident :=
  UnicodeInplacePostStoreObservationClight._append_strategy.
Definition extracted_left_length_identifier : AST.ident :=
  UnicodeInplacePostStoreObservationClight._left_length.
Definition extracted_right_length_identifier : AST.ident :=
  UnicodeInplacePostStoreObservationClight._right_length.
Definition extracted_maximum_length_identifier : AST.ident :=
  UnicodeInplacePostStoreObservationClight._maximum_length.
Definition extracted_resource_failure_identifier : AST.ident :=
  UnicodeInplacePostStoreObservationClight._resource_failure.
Definition extracted_resize_allocator_result_identifier : AST.ident :=
  UnicodeInplacePostStoreObservationClight._result.
Definition extracted_resize_allocator_call_result_identifier : AST.ident :=
  UnicodeInplacePostStoreObservationClight._t'1.
Definition extracted_resize_allocator_callback_identifier : AST.ident :=
  UnicodeInplacePostStoreObservationClight.__CRISObjectReallocCallback.
Definition extracted_resize_allocator_context_identifier : AST.ident :=
  UnicodeInplacePostStoreObservationClight._context.
Definition extracted_resize_allocator_pointer_identifier : AST.ident :=
  UnicodeInplacePostStoreObservationClight._pointer.
Definition extracted_resize_allocator_size_identifier : AST.ident :=
  UnicodeInplacePostStoreObservationClight._new_size.
Definition extracted_action_globalenv : Clight.genv :=
  Clight.globalenv UnicodeInplacePostStoreObservationClight.prog.

Definition extracted_resize_allocator_external_function :
    AST.external_function :=
  AST.EF_external "_CRISObjectReallocCallback"
    (AST.mksignature
      (AST.Xptr :: AST.Xptr :: AST.Xlong :: nil)
      AST.Xptr AST.cc_default).

Theorem extracted_resize_allocator_classifier_body :
  Clight.fn_body extracted_resize_allocator_classifier_function =
  unicode_allocator_result_classifier_body
    extracted_resize_allocator_result_identifier
    extracted_resize_allocator_call_result_identifier
    extracted_resize_allocator_callback_identifier
    extracted_resize_allocator_context_identifier
    extracted_resize_allocator_pointer_identifier
    extracted_resize_allocator_size_identifier.
Proof. reflexivity. Qed.

Theorem extracted_resize_allocator_callback_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_action_globalenv
      extracted_resize_allocator_callback_identifier = Some block /\
    Genv.find_def extracted_action_globalenv block =
      Some (AST.Gfun
        (Ctypes.External extracted_resize_allocator_external_function
          unicode_allocator_callback_argument_types
          (Tpointer tvoid noattr) AST.cc_default)).
Proof.
  unfold extracted_action_globalenv,
    extracted_resize_allocator_callback_identifier,
    extracted_resize_allocator_external_function,
    unicode_allocator_callback_argument_types.
  apply Genv.find_def_symbol. reflexivity.
Qed.

Theorem extracted_resize_allocator_classifier_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_action_globalenv
      UnicodeInplacePostStoreObservationClight.__CRISResizeAllocatorClassify =
        Some block /\
    Genv.find_def extracted_action_globalenv block =
      Some (AST.Gfun
        (Ctypes.Internal extracted_resize_allocator_classifier_function)).
Proof.
  unfold extracted_action_globalenv,
    extracted_resize_allocator_classifier_function.
  apply Genv.find_def_symbol. reflexivity.
Qed.

Theorem extracted_resize_allocator_classifier_executes_memory_error :
  forall function_entry environment temporary_environment
    initial_memory final_memory argument_values trace,
    environment ! extracted_resize_allocator_callback_identifier = None ->
    Clight.eval_exprlist extracted_action_globalenv environment
      temporary_environment initial_memory
      (unicode_allocator_callback_arguments
        extracted_resize_allocator_context_identifier
        extracted_resize_allocator_pointer_identifier
        extracted_resize_allocator_size_identifier)
      unicode_allocator_callback_argument_types argument_values ->
    Events.external_call extracted_resize_allocator_external_function
      extracted_action_globalenv argument_values initial_memory trace
      Values.Vnullptr final_memory ->
    ClightBigstep.exec_stmt function_entry extracted_action_globalenv
      environment temporary_environment initial_memory
      (Clight.fn_body extracted_resize_allocator_classifier_function)
      trace
      (unicode_allocator_classifier_temps
        extracted_resize_allocator_result_identifier
        extracted_resize_allocator_call_result_identifier
        Values.Vnullptr temporary_environment)
      final_memory
      (ClightBigstep.Out_return
        (Some (Values.Vint
          (unicode_resource_outcome_code UnicodeResourceMemoryError),
          tint))).
Proof.
  intros function_entry environment temporary_environment.
  intros initial_memory final_memory argument_values trace.
  intros Hnot_local Harguments Hexternal.
  rewrite extracted_resize_allocator_classifier_body.
  destruct extracted_resize_allocator_callback_globalenv_binding
    as (callback_block & Hsymbol & Hdefinition).
  eapply unicode_allocator_classifier_executes_memory_error; eauto.
Qed.

Theorem extracted_resize_allocator_classifier_executes_success :
  forall function_entry environment temporary_environment
    initial_memory final_memory argument_values trace
    result_block result_offset,
    environment ! extracted_resize_allocator_callback_identifier = None ->
    Clight.eval_exprlist extracted_action_globalenv environment
      temporary_environment initial_memory
      (unicode_allocator_callback_arguments
        extracted_resize_allocator_context_identifier
        extracted_resize_allocator_pointer_identifier
        extracted_resize_allocator_size_identifier)
      unicode_allocator_callback_argument_types argument_values ->
    Events.external_call extracted_resize_allocator_external_function
      extracted_action_globalenv argument_values initial_memory trace
      (Values.Vptr result_block result_offset) final_memory ->
    Memory.Mem.valid_pointer final_memory result_block
      (Integers.Ptrofs.unsigned result_offset) = true ->
    ClightBigstep.exec_stmt function_entry extracted_action_globalenv
      environment temporary_environment initial_memory
      (Clight.fn_body extracted_resize_allocator_classifier_function)
      trace
      (unicode_allocator_classifier_temps
        extracted_resize_allocator_result_identifier
        extracted_resize_allocator_call_result_identifier
        (Values.Vptr result_block result_offset) temporary_environment)
      final_memory
      (ClightBigstep.Out_return
        (Some (Values.Vint
          (unicode_resource_outcome_code UnicodeResourceSuccess), tint))).
Proof.
  intros function_entry environment temporary_environment.
  intros initial_memory final_memory argument_values trace.
  intros result_block result_offset Hnot_local Harguments Hexternal Hvalid.
  rewrite extracted_resize_allocator_classifier_body.
  destruct extracted_resize_allocator_callback_globalenv_binding
    as (callback_block & Hsymbol & Hdefinition).
  eapply unicode_allocator_classifier_executes_success; eauto.
Qed.

Definition extracted_unicode_composite_env :
    Ctypes.composite_env :=
  Ctypes.prog_comp_env UnicodeInplacePostStoreObservationClight.prog.

Definition extracted_unicode_members
    (identifier : AST.ident) : Ctypes.members :=
  match Maps.PTree.get identifier extracted_unicode_composite_env with
  | Some composite => Ctypes.co_members composite
  | None => nil
  end.

Definition extracted_unicode_abi_sizes_claim : Prop :=
  Ctypes.sizeof extracted_unicode_composite_env (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyObject noattr) = 16
  /\ Ctypes.sizeof extracted_unicode_composite_env (Tstruct UnicodeInplacePostStoreObservationClight._CRISUnicodeState noattr) = 4
  /\ Ctypes.sizeof extracted_unicode_composite_env (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject noattr) = 40
  /\ Ctypes.sizeof extracted_unicode_composite_env (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyCompactUnicodeObject noattr) = 56
  /\ Ctypes.sizeof extracted_unicode_composite_env (Tunion UnicodeInplacePostStoreObservationClight._CRISPyUnicodeData noattr) = 8
  /\ Ctypes.sizeof extracted_unicode_composite_env (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyUnicodeObject noattr) = 64.

Theorem extracted_unicode_abi_sizes :
  extracted_unicode_abi_sizes_claim.
Proof. repeat split; reflexivity. Qed.

Definition extracted_unicode_abi_offsets_claim : Prop :=
  Ctypes.field_offset extracted_unicode_composite_env UnicodeInplacePostStoreObservationClight._ob_refcnt_full
    (extracted_unicode_members UnicodeInplacePostStoreObservationClight._CRISPyObject) =
      Errors.OK (0, Ctypes.Full)
  /\ Ctypes.field_offset extracted_unicode_composite_env UnicodeInplacePostStoreObservationClight._ob_type
    (extracted_unicode_members UnicodeInplacePostStoreObservationClight._CRISPyObject) =
      Errors.OK (8, Ctypes.Full)
  /\ Ctypes.field_offset extracted_unicode_composite_env UnicodeInplacePostStoreObservationClight._ob_base
    (extracted_unicode_members UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject) =
      Errors.OK (0, Ctypes.Full)
  /\ Ctypes.field_offset extracted_unicode_composite_env UnicodeInplacePostStoreObservationClight._length
    (extracted_unicode_members UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject) =
      Errors.OK (16, Ctypes.Full)
  /\ Ctypes.field_offset extracted_unicode_composite_env UnicodeInplacePostStoreObservationClight._hash
    (extracted_unicode_members UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject) =
      Errors.OK (24, Ctypes.Full)
  /\ Ctypes.field_offset extracted_unicode_composite_env UnicodeInplacePostStoreObservationClight._state
    (extracted_unicode_members UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject) =
      Errors.OK (32, Ctypes.Full)
  /\ Ctypes.field_offset extracted_unicode_composite_env UnicodeInplacePostStoreObservationClight.__base
    (extracted_unicode_members UnicodeInplacePostStoreObservationClight._CRISPyCompactUnicodeObject) =
      Errors.OK (0, Ctypes.Full)
  /\ Ctypes.field_offset extracted_unicode_composite_env UnicodeInplacePostStoreObservationClight._utf8_length
    (extracted_unicode_members UnicodeInplacePostStoreObservationClight._CRISPyCompactUnicodeObject) =
      Errors.OK (40, Ctypes.Full)
  /\ Ctypes.field_offset extracted_unicode_composite_env UnicodeInplacePostStoreObservationClight._utf8
    (extracted_unicode_members UnicodeInplacePostStoreObservationClight._CRISPyCompactUnicodeObject) =
      Errors.OK (48, Ctypes.Full)
  /\ Ctypes.field_offset extracted_unicode_composite_env UnicodeInplacePostStoreObservationClight.__base
    (extracted_unicode_members UnicodeInplacePostStoreObservationClight._CRISPyUnicodeObject) =
      Errors.OK (0, Ctypes.Full)
  /\ Ctypes.field_offset extracted_unicode_composite_env UnicodeInplacePostStoreObservationClight._data
    (extracted_unicode_members UnicodeInplacePostStoreObservationClight._CRISPyUnicodeObject) =
      Errors.OK (56, Ctypes.Full)
  /\ Ctypes.union_field_offset extracted_unicode_composite_env UnicodeInplacePostStoreObservationClight._any
    (extracted_unicode_members UnicodeInplacePostStoreObservationClight._CRISPyUnicodeData) =
      Errors.OK (0, Ctypes.Full).

Theorem extracted_unicode_abi_offsets :
  extracted_unicode_abi_offsets_claim.
Proof. repeat split; reflexivity. Qed.

Definition extracted_unicode_state_bit_layout_claim : Prop :=
  Ctypes.field_offset extracted_unicode_composite_env UnicodeInplacePostStoreObservationClight._interned
    (extracted_unicode_members UnicodeInplacePostStoreObservationClight._CRISUnicodeState) =
      Errors.OK (0, Ctypes.Bits Ctypes.I32 Ctypes.Unsigned 0 2)
  /\ Ctypes.field_offset extracted_unicode_composite_env UnicodeInplacePostStoreObservationClight._kind
    (extracted_unicode_members UnicodeInplacePostStoreObservationClight._CRISUnicodeState) =
      Errors.OK (0, Ctypes.Bits Ctypes.I32 Ctypes.Unsigned 2 3)
  /\ Ctypes.field_offset extracted_unicode_composite_env UnicodeInplacePostStoreObservationClight._compact
    (extracted_unicode_members UnicodeInplacePostStoreObservationClight._CRISUnicodeState) =
      Errors.OK (0, Ctypes.Bits Ctypes.I32 Ctypes.Unsigned 5 1)
  /\ Ctypes.field_offset extracted_unicode_composite_env UnicodeInplacePostStoreObservationClight._ascii
    (extracted_unicode_members UnicodeInplacePostStoreObservationClight._CRISUnicodeState) =
      Errors.OK (0, Ctypes.Bits Ctypes.I32 Ctypes.Unsigned 6 1)
  /\ Ctypes.field_offset extracted_unicode_composite_env UnicodeInplacePostStoreObservationClight._statically_allocated
    (extracted_unicode_members UnicodeInplacePostStoreObservationClight._CRISUnicodeState) =
      Errors.OK (0, Ctypes.Bits Ctypes.I32 Ctypes.Unsigned 7 1).

Theorem extracted_unicode_state_bit_layout :
  extracted_unicode_state_bit_layout_claim.
Proof. repeat split; reflexivity. Qed.

Definition extracted_unicode_abi_layout_adequacy : Prop :=
  extracted_unicode_abi_sizes_claim /\
  extracted_unicode_abi_offsets_claim /\
  extracted_unicode_state_bit_layout_claim.

Theorem extracted_unicode_abi_layout_adequate :
  extracted_unicode_abi_layout_adequacy.
Proof.
  split; [exact extracted_unicode_abi_sizes |].
  split; [exact extracted_unicode_abi_offsets |].
  exact extracted_unicode_state_bit_layout.
Qed.

Theorem extracted_resource_strategy_identifiers_distinct :
  extracted_resource_failure_identifier <>
  extracted_strategy_identifier.
Proof. discriminate. Qed.

Theorem extracted_fast_generic_clight_bodies_distinct :
  Clight.fn_body extracted_fast_function <>
  Clight.fn_body extracted_generic_function.
Proof. simpl; discriminate. Qed.

Theorem extracted_fast_generic_layout_bodies_distinct :
  Clight.fn_body extracted_fast_layout_function <>
  Clight.fn_body extracted_generic_layout_function.
Proof. simpl; discriminate. Qed.

Theorem extracted_copy_kernel_clight_identity :
  extracted_copy_kernel_function =
  extracted_canonical_copy_kernel_function.
Proof. reflexivity. Qed.

Theorem extracted_copy_kernel_execution_agreement :
  statement_execution_agreement
    (Clight.fn_body extracted_copy_kernel_function)
    (Clight.fn_body extracted_canonical_copy_kernel_function).
Proof.
  rewrite extracted_copy_kernel_clight_identity.
  apply statement_execution_agreement_refl.
Qed.

Theorem extracted_copy_cell_1_to_1_body :
  Clight.fn_body
    extracted_copy_cell_1_to_1_function =
  unicode_copy_cell_body
    UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._from UnicodeInplacePostStoreObservationClight._t'1
    tuchar tuchar.
Proof. reflexivity. Qed.

Theorem extracted_copy_cell_1_to_1_identity :
  extracted_copy_cell_1_to_1_function =
  extracted_canonical_copy_cell_1_to_1_function.
Proof. reflexivity. Qed.

Theorem extracted_copy_cell_1_to_1_execution_agreement :
  statement_execution_agreement
    (Clight.fn_body
      extracted_copy_cell_1_to_1_function)
    (Clight.fn_body
      extracted_canonical_copy_cell_1_to_1_function).
Proof.
  rewrite extracted_copy_cell_1_to_1_identity.
  apply statement_execution_agreement_refl.
Qed.

Theorem extracted_copy_cell_1_to_1_executes :
  forall function_entry ge environment temporary_environment memory
    source_block destination_block source_offset destination_offset
    value final_memory,
    temporary_environment ! UnicodeInplacePostStoreObservationClight._from =
      Some (Values.Vptr source_block source_offset) ->
    temporary_environment ! UnicodeInplacePostStoreObservationClight._to =
      Some (Values.Vptr destination_block destination_offset) ->
    Memory.Mem.load AST.Mint8unsigned memory source_block
      (Integers.Ptrofs.unsigned source_offset) =
      Some (Values.Vint value) ->
    Memory.Mem.store AST.Mint8unsigned memory
      destination_block (Integers.Ptrofs.unsigned destination_offset)
      (Values.Vint (Integers.Int.zero_ext 8 value)) = Some final_memory ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment memory
      (Clight.fn_body
        extracted_copy_cell_1_to_1_function)
      Events.E0
      (PTree.set UnicodeInplacePostStoreObservationClight._t'1 (Values.Vint value)
        temporary_environment)
      final_memory ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment temporary_environment memory.
  intros source_block destination_block source_offset.
  intros destination_offset value final_memory Hfrom Hto Hload Hstore.
  rewrite extracted_copy_cell_1_to_1_body.
  eapply unicode_copy_cell_executes_load_cast_store
    with (source_chunk := AST.Mint8unsigned)
         (destination_chunk := AST.Mint8unsigned)
         (stored := Values.Vint (Integers.Int.zero_ext 8 value)).
  - discriminate.
  - exact Hfrom.
  - exact Hto.
  - reflexivity.
  - reflexivity.
  - exact Hload.
  - reflexivity.
  - exact Hstore.
Qed.

Theorem extracted_copy_cell_2_to_2_body :
  Clight.fn_body
    extracted_copy_cell_2_to_2_function =
  unicode_copy_cell_body
    UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._from UnicodeInplacePostStoreObservationClight._t'1
    tushort tushort.
Proof. reflexivity. Qed.

Theorem extracted_copy_cell_2_to_2_identity :
  extracted_copy_cell_2_to_2_function =
  extracted_canonical_copy_cell_2_to_2_function.
Proof. reflexivity. Qed.

Theorem extracted_copy_cell_2_to_2_execution_agreement :
  statement_execution_agreement
    (Clight.fn_body
      extracted_copy_cell_2_to_2_function)
    (Clight.fn_body
      extracted_canonical_copy_cell_2_to_2_function).
Proof.
  rewrite extracted_copy_cell_2_to_2_identity.
  apply statement_execution_agreement_refl.
Qed.

Theorem extracted_copy_cell_2_to_2_executes :
  forall function_entry ge environment temporary_environment memory
    source_block destination_block source_offset destination_offset
    value final_memory,
    temporary_environment ! UnicodeInplacePostStoreObservationClight._from =
      Some (Values.Vptr source_block source_offset) ->
    temporary_environment ! UnicodeInplacePostStoreObservationClight._to =
      Some (Values.Vptr destination_block destination_offset) ->
    Memory.Mem.load AST.Mint16unsigned memory source_block
      (Integers.Ptrofs.unsigned source_offset) =
      Some (Values.Vint value) ->
    Memory.Mem.store AST.Mint16unsigned memory
      destination_block (Integers.Ptrofs.unsigned destination_offset)
      (Values.Vint (Integers.Int.zero_ext 16 value)) = Some final_memory ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment memory
      (Clight.fn_body
        extracted_copy_cell_2_to_2_function)
      Events.E0
      (PTree.set UnicodeInplacePostStoreObservationClight._t'1 (Values.Vint value)
        temporary_environment)
      final_memory ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment temporary_environment memory.
  intros source_block destination_block source_offset.
  intros destination_offset value final_memory Hfrom Hto Hload Hstore.
  rewrite extracted_copy_cell_2_to_2_body.
  eapply unicode_copy_cell_executes_load_cast_store
    with (source_chunk := AST.Mint16unsigned)
         (destination_chunk := AST.Mint16unsigned)
         (stored := Values.Vint (Integers.Int.zero_ext 16 value)).
  - discriminate.
  - exact Hfrom.
  - exact Hto.
  - reflexivity.
  - reflexivity.
  - exact Hload.
  - reflexivity.
  - exact Hstore.
Qed.

Theorem extracted_copy_cell_4_to_4_body :
  Clight.fn_body
    extracted_copy_cell_4_to_4_function =
  unicode_copy_cell_body
    UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._from UnicodeInplacePostStoreObservationClight._t'1
    tuint tuint.
Proof. reflexivity. Qed.

Theorem extracted_copy_cell_4_to_4_identity :
  extracted_copy_cell_4_to_4_function =
  extracted_canonical_copy_cell_4_to_4_function.
Proof. reflexivity. Qed.

Theorem extracted_copy_cell_4_to_4_execution_agreement :
  statement_execution_agreement
    (Clight.fn_body
      extracted_copy_cell_4_to_4_function)
    (Clight.fn_body
      extracted_canonical_copy_cell_4_to_4_function).
Proof.
  rewrite extracted_copy_cell_4_to_4_identity.
  apply statement_execution_agreement_refl.
Qed.

Theorem extracted_copy_cell_4_to_4_executes :
  forall function_entry ge environment temporary_environment memory
    source_block destination_block source_offset destination_offset
    value final_memory,
    temporary_environment ! UnicodeInplacePostStoreObservationClight._from =
      Some (Values.Vptr source_block source_offset) ->
    temporary_environment ! UnicodeInplacePostStoreObservationClight._to =
      Some (Values.Vptr destination_block destination_offset) ->
    Memory.Mem.load AST.Mint32 memory source_block
      (Integers.Ptrofs.unsigned source_offset) =
      Some (Values.Vint value) ->
    Memory.Mem.store AST.Mint32 memory
      destination_block (Integers.Ptrofs.unsigned destination_offset)
      (Values.Vint value) = Some final_memory ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment memory
      (Clight.fn_body
        extracted_copy_cell_4_to_4_function)
      Events.E0
      (PTree.set UnicodeInplacePostStoreObservationClight._t'1 (Values.Vint value)
        temporary_environment)
      final_memory ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment temporary_environment memory.
  intros source_block destination_block source_offset.
  intros destination_offset value final_memory Hfrom Hto Hload Hstore.
  rewrite extracted_copy_cell_4_to_4_body.
  eapply unicode_copy_cell_executes_load_cast_store
    with (source_chunk := AST.Mint32)
         (destination_chunk := AST.Mint32)
         (stored := Values.Vint value).
  - discriminate.
  - exact Hfrom.
  - exact Hto.
  - reflexivity.
  - reflexivity.
  - exact Hload.
  - reflexivity.
  - exact Hstore.
Qed.

Theorem extracted_copy_cell_1_to_2_body :
  Clight.fn_body
    extracted_copy_cell_1_to_2_function =
  unicode_copy_cell_body
    UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._from UnicodeInplacePostStoreObservationClight._t'1
    tuchar tushort.
Proof. reflexivity. Qed.

Theorem extracted_copy_cell_1_to_2_identity :
  extracted_copy_cell_1_to_2_function =
  extracted_canonical_copy_cell_1_to_2_function.
Proof. reflexivity. Qed.

Theorem extracted_copy_cell_1_to_2_execution_agreement :
  statement_execution_agreement
    (Clight.fn_body
      extracted_copy_cell_1_to_2_function)
    (Clight.fn_body
      extracted_canonical_copy_cell_1_to_2_function).
Proof.
  rewrite extracted_copy_cell_1_to_2_identity.
  apply statement_execution_agreement_refl.
Qed.

Theorem extracted_copy_cell_1_to_2_executes :
  forall function_entry ge environment temporary_environment memory
    source_block destination_block source_offset destination_offset
    value final_memory,
    temporary_environment ! UnicodeInplacePostStoreObservationClight._from =
      Some (Values.Vptr source_block source_offset) ->
    temporary_environment ! UnicodeInplacePostStoreObservationClight._to =
      Some (Values.Vptr destination_block destination_offset) ->
    Memory.Mem.load AST.Mint8unsigned memory source_block
      (Integers.Ptrofs.unsigned source_offset) =
      Some (Values.Vint value) ->
    Memory.Mem.store AST.Mint16unsigned memory
      destination_block (Integers.Ptrofs.unsigned destination_offset)
      (Values.Vint (Integers.Int.zero_ext 16 value)) = Some final_memory ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment memory
      (Clight.fn_body
        extracted_copy_cell_1_to_2_function)
      Events.E0
      (PTree.set UnicodeInplacePostStoreObservationClight._t'1 (Values.Vint value)
        temporary_environment)
      final_memory ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment temporary_environment memory.
  intros source_block destination_block source_offset.
  intros destination_offset value final_memory Hfrom Hto Hload Hstore.
  rewrite extracted_copy_cell_1_to_2_body.
  eapply unicode_copy_cell_executes_load_cast_store
    with (source_chunk := AST.Mint8unsigned)
         (destination_chunk := AST.Mint16unsigned)
         (stored := Values.Vint (Integers.Int.zero_ext 16 value)).
  - discriminate.
  - exact Hfrom.
  - exact Hto.
  - reflexivity.
  - reflexivity.
  - exact Hload.
  - reflexivity.
  - exact Hstore.
Qed.

Theorem extracted_copy_cell_1_to_4_body :
  Clight.fn_body
    extracted_copy_cell_1_to_4_function =
  unicode_copy_cell_body
    UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._from UnicodeInplacePostStoreObservationClight._t'1
    tuchar tuint.
Proof. reflexivity. Qed.

Theorem extracted_copy_cell_1_to_4_identity :
  extracted_copy_cell_1_to_4_function =
  extracted_canonical_copy_cell_1_to_4_function.
Proof. reflexivity. Qed.

Theorem extracted_copy_cell_1_to_4_execution_agreement :
  statement_execution_agreement
    (Clight.fn_body
      extracted_copy_cell_1_to_4_function)
    (Clight.fn_body
      extracted_canonical_copy_cell_1_to_4_function).
Proof.
  rewrite extracted_copy_cell_1_to_4_identity.
  apply statement_execution_agreement_refl.
Qed.

Theorem extracted_copy_cell_1_to_4_executes :
  forall function_entry ge environment temporary_environment memory
    source_block destination_block source_offset destination_offset
    value final_memory,
    temporary_environment ! UnicodeInplacePostStoreObservationClight._from =
      Some (Values.Vptr source_block source_offset) ->
    temporary_environment ! UnicodeInplacePostStoreObservationClight._to =
      Some (Values.Vptr destination_block destination_offset) ->
    Memory.Mem.load AST.Mint8unsigned memory source_block
      (Integers.Ptrofs.unsigned source_offset) =
      Some (Values.Vint value) ->
    Memory.Mem.store AST.Mint32 memory
      destination_block (Integers.Ptrofs.unsigned destination_offset)
      (Values.Vint value) = Some final_memory ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment memory
      (Clight.fn_body
        extracted_copy_cell_1_to_4_function)
      Events.E0
      (PTree.set UnicodeInplacePostStoreObservationClight._t'1 (Values.Vint value)
        temporary_environment)
      final_memory ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment temporary_environment memory.
  intros source_block destination_block source_offset.
  intros destination_offset value final_memory Hfrom Hto Hload Hstore.
  rewrite extracted_copy_cell_1_to_4_body.
  eapply unicode_copy_cell_executes_load_cast_store
    with (source_chunk := AST.Mint8unsigned)
         (destination_chunk := AST.Mint32)
         (stored := Values.Vint value).
  - discriminate.
  - exact Hfrom.
  - exact Hto.
  - reflexivity.
  - reflexivity.
  - exact Hload.
  - reflexivity.
  - exact Hstore.
Qed.

Theorem extracted_copy_cell_2_to_4_body :
  Clight.fn_body
    extracted_copy_cell_2_to_4_function =
  unicode_copy_cell_body
    UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._from UnicodeInplacePostStoreObservationClight._t'1
    tushort tuint.
Proof. reflexivity. Qed.

Theorem extracted_copy_cell_2_to_4_identity :
  extracted_copy_cell_2_to_4_function =
  extracted_canonical_copy_cell_2_to_4_function.
Proof. reflexivity. Qed.

Theorem extracted_copy_cell_2_to_4_execution_agreement :
  statement_execution_agreement
    (Clight.fn_body
      extracted_copy_cell_2_to_4_function)
    (Clight.fn_body
      extracted_canonical_copy_cell_2_to_4_function).
Proof.
  rewrite extracted_copy_cell_2_to_4_identity.
  apply statement_execution_agreement_refl.
Qed.

Theorem extracted_copy_cell_2_to_4_executes :
  forall function_entry ge environment temporary_environment memory
    source_block destination_block source_offset destination_offset
    value final_memory,
    temporary_environment ! UnicodeInplacePostStoreObservationClight._from =
      Some (Values.Vptr source_block source_offset) ->
    temporary_environment ! UnicodeInplacePostStoreObservationClight._to =
      Some (Values.Vptr destination_block destination_offset) ->
    Memory.Mem.load AST.Mint16unsigned memory source_block
      (Integers.Ptrofs.unsigned source_offset) =
      Some (Values.Vint value) ->
    Memory.Mem.store AST.Mint32 memory
      destination_block (Integers.Ptrofs.unsigned destination_offset)
      (Values.Vint value) = Some final_memory ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment memory
      (Clight.fn_body
        extracted_copy_cell_2_to_4_function)
      Events.E0
      (PTree.set UnicodeInplacePostStoreObservationClight._t'1 (Values.Vint value)
        temporary_environment)
      final_memory ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment temporary_environment memory.
  intros source_block destination_block source_offset.
  intros destination_offset value final_memory Hfrom Hto Hload Hstore.
  rewrite extracted_copy_cell_2_to_4_body.
  eapply unicode_copy_cell_executes_load_cast_store
    with (source_chunk := AST.Mint16unsigned)
         (destination_chunk := AST.Mint32)
         (stored := Values.Vint value).
  - discriminate.
  - exact Hfrom.
  - exact Hto.
  - reflexivity.
  - reflexivity.
  - exact Hload.
  - reflexivity.
  - exact Hstore.
Qed.

Inductive extracted_copy_cell_pair : Type :=
    CopyCell1To1
  | CopyCell2To2
  | CopyCell4To4
  | CopyCell1To2
  | CopyCell1To4
  | CopyCell2To4.

Definition extracted_copy_cell_function
    (pair : extracted_copy_cell_pair) : Clight.function :=
  match pair with
  | CopyCell1To1 =>
      extracted_copy_cell_1_to_1_function
  | CopyCell2To2 =>
      extracted_copy_cell_2_to_2_function
  | CopyCell4To4 =>
      extracted_copy_cell_4_to_4_function
  | CopyCell1To2 =>
      extracted_copy_cell_1_to_2_function
  | CopyCell1To4 =>
      extracted_copy_cell_1_to_4_function
  | CopyCell2To4 =>
      extracted_copy_cell_2_to_4_function
  end.

Definition extracted_canonical_copy_cell_function
    (pair : extracted_copy_cell_pair) : Clight.function :=
  match pair with
  | CopyCell1To1 =>
      extracted_canonical_copy_cell_1_to_1_function
  | CopyCell2To2 =>
      extracted_canonical_copy_cell_2_to_2_function
  | CopyCell4To4 =>
      extracted_canonical_copy_cell_4_to_4_function
  | CopyCell1To2 =>
      extracted_canonical_copy_cell_1_to_2_function
  | CopyCell1To4 =>
      extracted_canonical_copy_cell_1_to_4_function
  | CopyCell2To4 =>
      extracted_canonical_copy_cell_2_to_4_function
  end.

Definition extracted_copy_cell_source_chunk
    (pair : extracted_copy_cell_pair) : AST.memory_chunk :=
  match pair with
  | CopyCell1To1 => AST.Mint8unsigned
  | CopyCell2To2 => AST.Mint16unsigned
  | CopyCell4To4 => AST.Mint32
  | CopyCell1To2 => AST.Mint8unsigned
  | CopyCell1To4 => AST.Mint8unsigned
  | CopyCell2To4 => AST.Mint16unsigned
  end.

Definition extracted_copy_cell_destination_chunk
    (pair : extracted_copy_cell_pair) : AST.memory_chunk :=
  match pair with
  | CopyCell1To1 => AST.Mint8unsigned
  | CopyCell2To2 => AST.Mint16unsigned
  | CopyCell4To4 => AST.Mint32
  | CopyCell1To2 => AST.Mint16unsigned
  | CopyCell1To4 => AST.Mint32
  | CopyCell2To4 => AST.Mint32
  end.

Definition extracted_copy_cell_stored_value
    (pair : extracted_copy_cell_pair) (value : Integers.Int.int) :
    Values.val :=
  match pair with
  | CopyCell1To1 => Values.Vint (Integers.Int.zero_ext 8 value)
  | CopyCell2To2 => Values.Vint (Integers.Int.zero_ext 16 value)
  | CopyCell4To4 => Values.Vint value
  | CopyCell1To2 => Values.Vint (Integers.Int.zero_ext 16 value)
  | CopyCell1To4 => Values.Vint value
  | CopyCell2To4 => Values.Vint value
  end.

Theorem extracted_copy_cell_execution_agreement :
  forall pair,
    statement_execution_agreement
      (Clight.fn_body (extracted_copy_cell_function pair))
      (Clight.fn_body (extracted_canonical_copy_cell_function pair)).
Proof.
  intros pair. destruct pair.
  - apply extracted_copy_cell_1_to_1_execution_agreement.
  - apply extracted_copy_cell_2_to_2_execution_agreement.
  - apply extracted_copy_cell_4_to_4_execution_agreement.
  - apply extracted_copy_cell_1_to_2_execution_agreement.
  - apply extracted_copy_cell_1_to_4_execution_agreement.
  - apply extracted_copy_cell_2_to_4_execution_agreement.
Qed.

Theorem extracted_copy_cell_executes_load_cast_store :
  forall pair function_entry ge environment temporary_environment memory
    source_block destination_block source_offset destination_offset
    value final_memory,
    temporary_environment ! UnicodeInplacePostStoreObservationClight._from =
      Some (Values.Vptr source_block source_offset) ->
    temporary_environment ! UnicodeInplacePostStoreObservationClight._to =
      Some (Values.Vptr destination_block destination_offset) ->
    Memory.Mem.load (extracted_copy_cell_source_chunk pair) memory
      source_block (Integers.Ptrofs.unsigned source_offset) =
      Some (Values.Vint value) ->
    Memory.Mem.store (extracted_copy_cell_destination_chunk pair) memory
      destination_block (Integers.Ptrofs.unsigned destination_offset)
      (extracted_copy_cell_stored_value pair value) = Some final_memory ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment memory
      (Clight.fn_body (extracted_copy_cell_function pair)) Events.E0
      (PTree.set UnicodeInplacePostStoreObservationClight._t'1 (Values.Vint value)
        temporary_environment)
      final_memory ClightBigstep.Out_normal.
Proof.
  intros pair. destruct pair; simpl; intros.
  - eapply extracted_copy_cell_1_to_1_executes;
      eassumption.
  - eapply extracted_copy_cell_2_to_2_executes;
      eassumption.
  - eapply extracted_copy_cell_4_to_4_executes;
      eassumption.
  - eapply extracted_copy_cell_1_to_2_executes;
      eassumption.
  - eapply extracted_copy_cell_1_to_4_executes;
      eassumption.
  - eapply extracted_copy_cell_2_to_4_executes;
      eassumption.
Qed.

Theorem extracted_copy_four_1_to_2_body :
  Clight.fn_body
    extracted_copy_four_1_to_2_function =
  unicode_copy_four_indexed_body
    UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._from
    UnicodeInplacePostStoreObservationClight._t'4 UnicodeInplacePostStoreObservationClight._t'3 UnicodeInplacePostStoreObservationClight._t'2 UnicodeInplacePostStoreObservationClight._t'1
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    tuchar tushort.
Proof. reflexivity. Qed.

Theorem extracted_copy_four_1_to_2_identity :
  extracted_copy_four_1_to_2_function =
  extracted_canonical_copy_four_1_to_2_function.
Proof. reflexivity. Qed.

Theorem extracted_copy_four_1_to_2_execution_agreement :
  statement_execution_agreement
    (Clight.fn_body
      extracted_copy_four_1_to_2_function)
    (Clight.fn_body
      extracted_canonical_copy_four_1_to_2_function).
Proof.
  rewrite extracted_copy_four_1_to_2_identity.
  apply statement_execution_agreement_refl.
Qed.

Theorem extracted_copy_four_1_to_4_body :
  Clight.fn_body
    extracted_copy_four_1_to_4_function =
  unicode_copy_four_indexed_body
    UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._from
    UnicodeInplacePostStoreObservationClight._t'4 UnicodeInplacePostStoreObservationClight._t'3 UnicodeInplacePostStoreObservationClight._t'2 UnicodeInplacePostStoreObservationClight._t'1
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    tuchar tuint.
Proof. reflexivity. Qed.

Theorem extracted_copy_four_1_to_4_identity :
  extracted_copy_four_1_to_4_function =
  extracted_canonical_copy_four_1_to_4_function.
Proof. reflexivity. Qed.

Theorem extracted_copy_four_1_to_4_execution_agreement :
  statement_execution_agreement
    (Clight.fn_body
      extracted_copy_four_1_to_4_function)
    (Clight.fn_body
      extracted_canonical_copy_four_1_to_4_function).
Proof.
  rewrite extracted_copy_four_1_to_4_identity.
  apply statement_execution_agreement_refl.
Qed.

Theorem extracted_copy_four_2_to_4_body :
  Clight.fn_body
    extracted_copy_four_2_to_4_function =
  unicode_copy_four_indexed_body
    UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._from
    UnicodeInplacePostStoreObservationClight._t'4 UnicodeInplacePostStoreObservationClight._t'3 UnicodeInplacePostStoreObservationClight._t'2 UnicodeInplacePostStoreObservationClight._t'1
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    tushort tuint.
Proof. reflexivity. Qed.

Theorem extracted_copy_four_2_to_4_identity :
  extracted_copy_four_2_to_4_function =
  extracted_canonical_copy_four_2_to_4_function.
Proof. reflexivity. Qed.

Theorem extracted_copy_four_2_to_4_execution_agreement :
  statement_execution_agreement
    (Clight.fn_body
      extracted_copy_four_2_to_4_function)
    (Clight.fn_body
      extracted_canonical_copy_four_2_to_4_function).
Proof.
  rewrite extracted_copy_four_2_to_4_identity.
  apply statement_execution_agreement_refl.
Qed.

Theorem extracted_copy_four_object_1_to_2_body :
  Clight.fn_body
    extracted_copy_four_object_1_to_2_function =
  unicode_object_data_copy_body
  (Clight.Sset UnicodeInplacePostStoreObservationClight._to_ascii
    (Clight.Ecast
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_object
        (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyObject noattr) noattr))
      (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject noattr) noattr)))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._from_ascii
    (Clight.Ecast
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_object
        (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyObject noattr) noattr))
      (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject noattr) noattr)))
  (unicode_data_route_body
    UnicodeInplacePostStoreObservationClight._t'7 UnicodeInplacePostStoreObservationClight._t'8 UnicodeInplacePostStoreObservationClight._to_data
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._to_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._compact)
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._to_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._ascii)
    (unicode_pointer_after_struct_from_typed_temp_expression
      UnicodeInplacePostStoreObservationClight._to_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject)
    (unicode_pointer_after_struct_from_cast_temp_expression
      UnicodeInplacePostStoreObservationClight._to_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyCompactUnicodeObject)
    (unicode_data_pointer_field_expression
      UnicodeInplacePostStoreObservationClight._to_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeObject UnicodeInplacePostStoreObservationClight._data
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeData UnicodeInplacePostStoreObservationClight._any))
  (unicode_data_route_body
    UnicodeInplacePostStoreObservationClight._t'5 UnicodeInplacePostStoreObservationClight._t'6 UnicodeInplacePostStoreObservationClight._from_data
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._from_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._compact)
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._from_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._ascii)
    (unicode_pointer_after_struct_from_typed_temp_expression
      UnicodeInplacePostStoreObservationClight._from_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject)
    (unicode_pointer_after_struct_from_cast_temp_expression
      UnicodeInplacePostStoreObservationClight._from_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyCompactUnicodeObject)
    (unicode_data_pointer_field_expression
      UnicodeInplacePostStoreObservationClight._from_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeObject UnicodeInplacePostStoreObservationClight._data
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeData UnicodeInplacePostStoreObservationClight._any))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._to
    (Clight.Ecast
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_data (Tpointer tvoid noattr))
      (Tpointer tushort noattr)))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._from
    (Clight.Ecast
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_data (Tpointer tvoid noattr))
      (Tpointer tuchar noattr)))
  (unicode_copy_four_indexed_body
    UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._from
    UnicodeInplacePostStoreObservationClight._t'4 UnicodeInplacePostStoreObservationClight._t'3 UnicodeInplacePostStoreObservationClight._t'2 UnicodeInplacePostStoreObservationClight._t'1
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    tuchar tushort).
Proof. reflexivity. Qed.

Theorem extracted_copy_four_object_1_to_2_identity :
  extracted_copy_four_object_1_to_2_function =
  extracted_canonical_copy_four_object_1_to_2_function.
Proof. reflexivity. Qed.

Theorem extracted_copy_four_object_1_to_2_execution_agreement :
  statement_execution_agreement
    (Clight.fn_body
      extracted_copy_four_object_1_to_2_function)
    (Clight.fn_body
      extracted_canonical_copy_four_object_1_to_2_function).
Proof.
  rewrite extracted_copy_four_object_1_to_2_identity.
  apply statement_execution_agreement_refl.
Qed.

Theorem extracted_copy_four_object_1_to_4_body :
  Clight.fn_body
    extracted_copy_four_object_1_to_4_function =
  unicode_object_data_copy_body
  (Clight.Sset UnicodeInplacePostStoreObservationClight._to_ascii
    (Clight.Ecast
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_object
        (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyObject noattr) noattr))
      (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject noattr) noattr)))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._from_ascii
    (Clight.Ecast
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_object
        (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyObject noattr) noattr))
      (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject noattr) noattr)))
  (unicode_data_route_body
    UnicodeInplacePostStoreObservationClight._t'7 UnicodeInplacePostStoreObservationClight._t'8 UnicodeInplacePostStoreObservationClight._to_data
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._to_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._compact)
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._to_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._ascii)
    (unicode_pointer_after_struct_from_typed_temp_expression
      UnicodeInplacePostStoreObservationClight._to_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject)
    (unicode_pointer_after_struct_from_cast_temp_expression
      UnicodeInplacePostStoreObservationClight._to_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyCompactUnicodeObject)
    (unicode_data_pointer_field_expression
      UnicodeInplacePostStoreObservationClight._to_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeObject UnicodeInplacePostStoreObservationClight._data
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeData UnicodeInplacePostStoreObservationClight._any))
  (unicode_data_route_body
    UnicodeInplacePostStoreObservationClight._t'5 UnicodeInplacePostStoreObservationClight._t'6 UnicodeInplacePostStoreObservationClight._from_data
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._from_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._compact)
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._from_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._ascii)
    (unicode_pointer_after_struct_from_typed_temp_expression
      UnicodeInplacePostStoreObservationClight._from_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject)
    (unicode_pointer_after_struct_from_cast_temp_expression
      UnicodeInplacePostStoreObservationClight._from_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyCompactUnicodeObject)
    (unicode_data_pointer_field_expression
      UnicodeInplacePostStoreObservationClight._from_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeObject UnicodeInplacePostStoreObservationClight._data
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeData UnicodeInplacePostStoreObservationClight._any))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._to
    (Clight.Ecast
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_data (Tpointer tvoid noattr))
      (Tpointer tuint noattr)))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._from
    (Clight.Ecast
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_data (Tpointer tvoid noattr))
      (Tpointer tuchar noattr)))
  (unicode_copy_four_indexed_body
    UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._from
    UnicodeInplacePostStoreObservationClight._t'4 UnicodeInplacePostStoreObservationClight._t'3 UnicodeInplacePostStoreObservationClight._t'2 UnicodeInplacePostStoreObservationClight._t'1
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    tuchar tuint).
Proof. reflexivity. Qed.

Theorem extracted_copy_four_object_1_to_4_identity :
  extracted_copy_four_object_1_to_4_function =
  extracted_canonical_copy_four_object_1_to_4_function.
Proof. reflexivity. Qed.

Theorem extracted_copy_four_object_1_to_4_execution_agreement :
  statement_execution_agreement
    (Clight.fn_body
      extracted_copy_four_object_1_to_4_function)
    (Clight.fn_body
      extracted_canonical_copy_four_object_1_to_4_function).
Proof.
  rewrite extracted_copy_four_object_1_to_4_identity.
  apply statement_execution_agreement_refl.
Qed.

Theorem extracted_copy_four_object_2_to_4_body :
  Clight.fn_body
    extracted_copy_four_object_2_to_4_function =
  unicode_object_data_copy_body
  (Clight.Sset UnicodeInplacePostStoreObservationClight._to_ascii
    (Clight.Ecast
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_object
        (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyObject noattr) noattr))
      (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject noattr) noattr)))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._from_ascii
    (Clight.Ecast
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_object
        (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyObject noattr) noattr))
      (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject noattr) noattr)))
  (unicode_data_route_body
    UnicodeInplacePostStoreObservationClight._t'7 UnicodeInplacePostStoreObservationClight._t'8 UnicodeInplacePostStoreObservationClight._to_data
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._to_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._compact)
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._to_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._ascii)
    (unicode_pointer_after_struct_from_typed_temp_expression
      UnicodeInplacePostStoreObservationClight._to_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject)
    (unicode_pointer_after_struct_from_cast_temp_expression
      UnicodeInplacePostStoreObservationClight._to_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyCompactUnicodeObject)
    (unicode_data_pointer_field_expression
      UnicodeInplacePostStoreObservationClight._to_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeObject UnicodeInplacePostStoreObservationClight._data
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeData UnicodeInplacePostStoreObservationClight._any))
  (unicode_data_route_body
    UnicodeInplacePostStoreObservationClight._t'5 UnicodeInplacePostStoreObservationClight._t'6 UnicodeInplacePostStoreObservationClight._from_data
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._from_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._compact)
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._from_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._ascii)
    (unicode_pointer_after_struct_from_typed_temp_expression
      UnicodeInplacePostStoreObservationClight._from_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject)
    (unicode_pointer_after_struct_from_cast_temp_expression
      UnicodeInplacePostStoreObservationClight._from_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyCompactUnicodeObject)
    (unicode_data_pointer_field_expression
      UnicodeInplacePostStoreObservationClight._from_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeObject UnicodeInplacePostStoreObservationClight._data
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeData UnicodeInplacePostStoreObservationClight._any))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._to
    (Clight.Ecast
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_data (Tpointer tvoid noattr))
      (Tpointer tuint noattr)))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._from
    (Clight.Ecast
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_data (Tpointer tvoid noattr))
      (Tpointer tushort noattr)))
  (unicode_copy_four_indexed_body
    UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._from
    UnicodeInplacePostStoreObservationClight._t'4 UnicodeInplacePostStoreObservationClight._t'3 UnicodeInplacePostStoreObservationClight._t'2 UnicodeInplacePostStoreObservationClight._t'1
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    tushort tuint).
Proof. reflexivity. Qed.

Theorem extracted_copy_four_object_2_to_4_identity :
  extracted_copy_four_object_2_to_4_function =
  extracted_canonical_copy_four_object_2_to_4_function.
Proof. reflexivity. Qed.

Theorem extracted_copy_four_object_2_to_4_execution_agreement :
  statement_execution_agreement
    (Clight.fn_body
      extracted_copy_four_object_2_to_4_function)
    (Clight.fn_body
      extracted_canonical_copy_four_object_2_to_4_function).
Proof.
  rewrite extracted_copy_four_object_2_to_4_identity.
  apply statement_execution_agreement_refl.
Qed.

Theorem extracted_copy_loop_object_1_to_2_body :
  Clight.fn_body
    extracted_copy_loop_object_1_to_2_function =
  unicode_copy_loop_object_body
  (Clight.Sset UnicodeInplacePostStoreObservationClight._to_ascii
    (Clight.Ecast
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_object
        (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyObject noattr) noattr))
      (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject noattr) noattr)))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._from_ascii
    (Clight.Ecast
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_object
        (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyObject noattr) noattr))
      (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject noattr) noattr)))
  (unicode_data_route_body
    UnicodeInplacePostStoreObservationClight._t'8 UnicodeInplacePostStoreObservationClight._t'9 UnicodeInplacePostStoreObservationClight._to_data
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._to_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._compact)
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._to_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._ascii)
    (unicode_pointer_after_struct_from_typed_temp_expression
      UnicodeInplacePostStoreObservationClight._to_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject)
    (unicode_pointer_after_struct_from_cast_temp_expression
      UnicodeInplacePostStoreObservationClight._to_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyCompactUnicodeObject)
    (unicode_data_pointer_field_expression
      UnicodeInplacePostStoreObservationClight._to_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeObject UnicodeInplacePostStoreObservationClight._data
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeData UnicodeInplacePostStoreObservationClight._any))
  (unicode_data_route_body
    UnicodeInplacePostStoreObservationClight._t'6 UnicodeInplacePostStoreObservationClight._t'7 UnicodeInplacePostStoreObservationClight._from_data
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._from_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._compact)
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._from_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._ascii)
    (unicode_pointer_after_struct_from_typed_temp_expression
      UnicodeInplacePostStoreObservationClight._from_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject)
    (unicode_pointer_after_struct_from_cast_temp_expression
      UnicodeInplacePostStoreObservationClight._from_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyCompactUnicodeObject)
    (unicode_data_pointer_field_expression
      UnicodeInplacePostStoreObservationClight._from_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeObject UnicodeInplacePostStoreObservationClight._data
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeData UnicodeInplacePostStoreObservationClight._any))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._to
    (Clight.Ebinop Cop.Oadd
    (Clight.Ecast (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_data (Tpointer tvoid noattr))
      (Tpointer tushort noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_start tulong)
    (Tpointer tushort noattr)))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._iter
    (Clight.Ebinop Cop.Oadd
    (Clight.Ecast (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_data (Tpointer tvoid noattr))
      (Tpointer tuchar noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_start tulong)
    (Tpointer tuchar noattr)))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._end
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._how_many tulong)
    (Tpointer tuchar noattr)))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._unrolled_count
    (Clight.Ebinop Cop.Osub
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._how_many tulong)
    (Clight.Ebinop Cop.Omod
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._how_many tulong)
      (Clight.Econst_long (Integers.Int64.repr 4) tulong)
      tulong) tulong))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._unrolled_end
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._unrolled_count tulong)
    (Tpointer tuchar noattr)))
  (Clight.Swhile (Clight.Ebinop Cop.Olt
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._unrolled_end (Tpointer tuchar noattr)) tint) (unicode_copy_four_then_two_sets_body
    UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._iter
    UnicodeInplacePostStoreObservationClight._t'5 UnicodeInplacePostStoreObservationClight._t'4 UnicodeInplacePostStoreObservationClight._t'3 UnicodeInplacePostStoreObservationClight._t'2
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    tuchar tushort
    (Clight.Sset UnicodeInplacePostStoreObservationClight._iter
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Econst_int (Integers.Int.repr 4) tint)
    (Tpointer tuchar noattr)))
    (Clight.Sset UnicodeInplacePostStoreObservationClight._to
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to (Tpointer tushort noattr))
    (Clight.Econst_int (Integers.Int.repr 4) tint)
    (Tpointer tushort noattr)))))
  (Clight.Swhile (Clight.Ebinop Cop.Olt
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._end (Tpointer tuchar noattr)) tint) (Clight.Ssequence
    (unicode_copy_cell_body
      UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._iter UnicodeInplacePostStoreObservationClight._t'1
      tuchar tushort)
    (Clight.Ssequence
      (Clight.Sset UnicodeInplacePostStoreObservationClight._to
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to (Tpointer tushort noattr))
    (Clight.Econst_int Integers.Int.one tint)
    (Tpointer tushort noattr)))
      (Clight.Sset UnicodeInplacePostStoreObservationClight._iter
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Econst_int Integers.Int.one tint)
    (Tpointer tuchar noattr)))))).
Proof. reflexivity. Qed.

Theorem extracted_copy_loop_object_1_to_2_identity :
  extracted_copy_loop_object_1_to_2_function =
  extracted_canonical_copy_loop_object_1_to_2_function.
Proof. reflexivity. Qed.

Theorem extracted_copy_loop_object_1_to_2_execution_agreement :
  statement_execution_agreement
    (Clight.fn_body
      extracted_copy_loop_object_1_to_2_function)
    (Clight.fn_body
      extracted_canonical_copy_loop_object_1_to_2_function).
Proof.
  rewrite extracted_copy_loop_object_1_to_2_identity.
  apply statement_execution_agreement_refl.
Qed.

Theorem extracted_copy_loop_object_1_to_4_body :
  Clight.fn_body
    extracted_copy_loop_object_1_to_4_function =
  unicode_copy_loop_object_body
  (Clight.Sset UnicodeInplacePostStoreObservationClight._to_ascii
    (Clight.Ecast
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_object
        (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyObject noattr) noattr))
      (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject noattr) noattr)))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._from_ascii
    (Clight.Ecast
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_object
        (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyObject noattr) noattr))
      (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject noattr) noattr)))
  (unicode_data_route_body
    UnicodeInplacePostStoreObservationClight._t'8 UnicodeInplacePostStoreObservationClight._t'9 UnicodeInplacePostStoreObservationClight._to_data
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._to_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._compact)
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._to_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._ascii)
    (unicode_pointer_after_struct_from_typed_temp_expression
      UnicodeInplacePostStoreObservationClight._to_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject)
    (unicode_pointer_after_struct_from_cast_temp_expression
      UnicodeInplacePostStoreObservationClight._to_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyCompactUnicodeObject)
    (unicode_data_pointer_field_expression
      UnicodeInplacePostStoreObservationClight._to_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeObject UnicodeInplacePostStoreObservationClight._data
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeData UnicodeInplacePostStoreObservationClight._any))
  (unicode_data_route_body
    UnicodeInplacePostStoreObservationClight._t'6 UnicodeInplacePostStoreObservationClight._t'7 UnicodeInplacePostStoreObservationClight._from_data
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._from_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._compact)
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._from_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._ascii)
    (unicode_pointer_after_struct_from_typed_temp_expression
      UnicodeInplacePostStoreObservationClight._from_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject)
    (unicode_pointer_after_struct_from_cast_temp_expression
      UnicodeInplacePostStoreObservationClight._from_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyCompactUnicodeObject)
    (unicode_data_pointer_field_expression
      UnicodeInplacePostStoreObservationClight._from_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeObject UnicodeInplacePostStoreObservationClight._data
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeData UnicodeInplacePostStoreObservationClight._any))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._to
    (Clight.Ebinop Cop.Oadd
    (Clight.Ecast (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_data (Tpointer tvoid noattr))
      (Tpointer tuint noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_start tulong)
    (Tpointer tuint noattr)))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._iter
    (Clight.Ebinop Cop.Oadd
    (Clight.Ecast (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_data (Tpointer tvoid noattr))
      (Tpointer tuchar noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_start tulong)
    (Tpointer tuchar noattr)))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._end
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._how_many tulong)
    (Tpointer tuchar noattr)))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._unrolled_count
    (Clight.Ebinop Cop.Osub
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._how_many tulong)
    (Clight.Ebinop Cop.Omod
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._how_many tulong)
      (Clight.Econst_long (Integers.Int64.repr 4) tulong)
      tulong) tulong))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._unrolled_end
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._unrolled_count tulong)
    (Tpointer tuchar noattr)))
  (Clight.Swhile (Clight.Ebinop Cop.Olt
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._unrolled_end (Tpointer tuchar noattr)) tint) (unicode_copy_four_then_two_sets_body
    UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._iter
    UnicodeInplacePostStoreObservationClight._t'5 UnicodeInplacePostStoreObservationClight._t'4 UnicodeInplacePostStoreObservationClight._t'3 UnicodeInplacePostStoreObservationClight._t'2
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    tuchar tuint
    (Clight.Sset UnicodeInplacePostStoreObservationClight._iter
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Econst_int (Integers.Int.repr 4) tint)
    (Tpointer tuchar noattr)))
    (Clight.Sset UnicodeInplacePostStoreObservationClight._to
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to (Tpointer tuint noattr))
    (Clight.Econst_int (Integers.Int.repr 4) tint)
    (Tpointer tuint noattr)))))
  (Clight.Swhile (Clight.Ebinop Cop.Olt
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._end (Tpointer tuchar noattr)) tint) (Clight.Ssequence
    (unicode_copy_cell_body
      UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._iter UnicodeInplacePostStoreObservationClight._t'1
      tuchar tuint)
    (Clight.Ssequence
      (Clight.Sset UnicodeInplacePostStoreObservationClight._to
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to (Tpointer tuint noattr))
    (Clight.Econst_int Integers.Int.one tint)
    (Tpointer tuint noattr)))
      (Clight.Sset UnicodeInplacePostStoreObservationClight._iter
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Econst_int Integers.Int.one tint)
    (Tpointer tuchar noattr)))))).
Proof. reflexivity. Qed.

Theorem extracted_copy_loop_object_1_to_4_identity :
  extracted_copy_loop_object_1_to_4_function =
  extracted_canonical_copy_loop_object_1_to_4_function.
Proof. reflexivity. Qed.

Theorem extracted_copy_loop_object_1_to_4_execution_agreement :
  statement_execution_agreement
    (Clight.fn_body
      extracted_copy_loop_object_1_to_4_function)
    (Clight.fn_body
      extracted_canonical_copy_loop_object_1_to_4_function).
Proof.
  rewrite extracted_copy_loop_object_1_to_4_identity.
  apply statement_execution_agreement_refl.
Qed.

Theorem extracted_copy_loop_object_2_to_4_body :
  Clight.fn_body
    extracted_copy_loop_object_2_to_4_function =
  unicode_copy_loop_object_body
  (Clight.Sset UnicodeInplacePostStoreObservationClight._to_ascii
    (Clight.Ecast
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_object
        (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyObject noattr) noattr))
      (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject noattr) noattr)))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._from_ascii
    (Clight.Ecast
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_object
        (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyObject noattr) noattr))
      (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject noattr) noattr)))
  (unicode_data_route_body
    UnicodeInplacePostStoreObservationClight._t'8 UnicodeInplacePostStoreObservationClight._t'9 UnicodeInplacePostStoreObservationClight._to_data
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._to_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._compact)
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._to_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._ascii)
    (unicode_pointer_after_struct_from_typed_temp_expression
      UnicodeInplacePostStoreObservationClight._to_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject)
    (unicode_pointer_after_struct_from_cast_temp_expression
      UnicodeInplacePostStoreObservationClight._to_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyCompactUnicodeObject)
    (unicode_data_pointer_field_expression
      UnicodeInplacePostStoreObservationClight._to_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeObject UnicodeInplacePostStoreObservationClight._data
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeData UnicodeInplacePostStoreObservationClight._any))
  (unicode_data_route_body
    UnicodeInplacePostStoreObservationClight._t'6 UnicodeInplacePostStoreObservationClight._t'7 UnicodeInplacePostStoreObservationClight._from_data
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._from_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._compact)
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._from_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._ascii)
    (unicode_pointer_after_struct_from_typed_temp_expression
      UnicodeInplacePostStoreObservationClight._from_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject)
    (unicode_pointer_after_struct_from_cast_temp_expression
      UnicodeInplacePostStoreObservationClight._from_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyCompactUnicodeObject)
    (unicode_data_pointer_field_expression
      UnicodeInplacePostStoreObservationClight._from_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeObject UnicodeInplacePostStoreObservationClight._data
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeData UnicodeInplacePostStoreObservationClight._any))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._to
    (Clight.Ebinop Cop.Oadd
    (Clight.Ecast (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_data (Tpointer tvoid noattr))
      (Tpointer tuint noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_start tulong)
    (Tpointer tuint noattr)))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._iter
    (Clight.Ebinop Cop.Oadd
    (Clight.Ecast (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_data (Tpointer tvoid noattr))
      (Tpointer tushort noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_start tulong)
    (Tpointer tushort noattr)))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._end
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tushort noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._how_many tulong)
    (Tpointer tushort noattr)))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._unrolled_count
    (Clight.Ebinop Cop.Osub
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._how_many tulong)
    (Clight.Ebinop Cop.Omod
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._how_many tulong)
      (Clight.Econst_long (Integers.Int64.repr 4) tulong)
      tulong) tulong))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._unrolled_end
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tushort noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._unrolled_count tulong)
    (Tpointer tushort noattr)))
  (Clight.Swhile (Clight.Ebinop Cop.Olt
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tushort noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._unrolled_end (Tpointer tushort noattr)) tint) (unicode_copy_four_then_two_sets_body
    UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._iter
    UnicodeInplacePostStoreObservationClight._t'5 UnicodeInplacePostStoreObservationClight._t'4 UnicodeInplacePostStoreObservationClight._t'3 UnicodeInplacePostStoreObservationClight._t'2
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    tushort tuint
    (Clight.Sset UnicodeInplacePostStoreObservationClight._iter
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tushort noattr))
    (Clight.Econst_int (Integers.Int.repr 4) tint)
    (Tpointer tushort noattr)))
    (Clight.Sset UnicodeInplacePostStoreObservationClight._to
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to (Tpointer tuint noattr))
    (Clight.Econst_int (Integers.Int.repr 4) tint)
    (Tpointer tuint noattr)))))
  (Clight.Swhile (Clight.Ebinop Cop.Olt
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tushort noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._end (Tpointer tushort noattr)) tint) (Clight.Ssequence
    (unicode_copy_cell_body
      UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._iter UnicodeInplacePostStoreObservationClight._t'1
      tushort tuint)
    (Clight.Ssequence
      (Clight.Sset UnicodeInplacePostStoreObservationClight._to
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to (Tpointer tuint noattr))
    (Clight.Econst_int Integers.Int.one tint)
    (Tpointer tuint noattr)))
      (Clight.Sset UnicodeInplacePostStoreObservationClight._iter
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tushort noattr))
    (Clight.Econst_int Integers.Int.one tint)
    (Tpointer tushort noattr)))))).
Proof. reflexivity. Qed.

Theorem extracted_copy_loop_object_2_to_4_identity :
  extracted_copy_loop_object_2_to_4_function =
  extracted_canonical_copy_loop_object_2_to_4_function.
Proof. reflexivity. Qed.

Theorem extracted_copy_loop_object_2_to_4_execution_agreement :
  statement_execution_agreement
    (Clight.fn_body
      extracted_copy_loop_object_2_to_4_function)
    (Clight.fn_body
      extracted_canonical_copy_loop_object_2_to_4_function).
Proof.
  rewrite extracted_copy_loop_object_2_to_4_identity.
  apply statement_execution_agreement_refl.
Qed.

Theorem extracted_copy_same_kind_object_body :
  Clight.fn_body extracted_copy_same_kind_object_function =
  unicode_same_kind_object_copy_body
  (Clight.Sset UnicodeInplacePostStoreObservationClight._from_ascii
    (Clight.Ecast
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_object
        (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyObject noattr) noattr))
      (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject noattr) noattr)))
  (Clight.Sset UnicodeInplacePostStoreObservationClight._to_ascii
    (Clight.Ecast
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_object
        (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyObject noattr) noattr))
      (Tpointer (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject noattr) noattr)))
  (unicode_kind_assignment_body
    UnicodeInplacePostStoreObservationClight._t'6 UnicodeInplacePostStoreObservationClight._from_kind
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._from_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._kind))
  (unicode_kind_assignment_body
    UnicodeInplacePostStoreObservationClight._t'5 UnicodeInplacePostStoreObservationClight._to_kind
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._to_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._kind))
  (unicode_data_route_body
    UnicodeInplacePostStoreObservationClight._t'3 UnicodeInplacePostStoreObservationClight._t'4 UnicodeInplacePostStoreObservationClight._from_data
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._from_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._compact)
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._from_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._ascii)
    (unicode_pointer_after_struct_from_typed_temp_expression
      UnicodeInplacePostStoreObservationClight._from_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject)
    (unicode_pointer_after_struct_from_cast_temp_expression
      UnicodeInplacePostStoreObservationClight._from_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyCompactUnicodeObject)
    (unicode_data_pointer_field_expression
      UnicodeInplacePostStoreObservationClight._from_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeObject UnicodeInplacePostStoreObservationClight._data
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeData UnicodeInplacePostStoreObservationClight._any))
  (unicode_data_route_body
    UnicodeInplacePostStoreObservationClight._t'1 UnicodeInplacePostStoreObservationClight._t'2 UnicodeInplacePostStoreObservationClight._to_data
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._to_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._compact)
    (unicode_state_bitfield_expression
      UnicodeInplacePostStoreObservationClight._to_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._ascii)
    (unicode_pointer_after_struct_from_typed_temp_expression
      UnicodeInplacePostStoreObservationClight._to_ascii UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject)
    (unicode_pointer_after_struct_from_cast_temp_expression
      UnicodeInplacePostStoreObservationClight._to_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyCompactUnicodeObject)
    (unicode_data_pointer_field_expression
      UnicodeInplacePostStoreObservationClight._to_object UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeObject UnicodeInplacePostStoreObservationClight._data
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeData UnicodeInplacePostStoreObservationClight._any))
  (unicode_external_call_body
    UnicodeInplacePostStoreObservationClight._memcpy
    (Tpointer tvoid noattr :: Tpointer tvoid noattr :: tulong :: nil)
    (Tpointer tvoid noattr) AST.cc_default
    ((Clight.Ebinop Cop.Oadd
    (Clight.Ecast (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_data (Tpointer tvoid noattr))
      (Tpointer tuchar noattr))
    (Clight.Ebinop Cop.Omul
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_kind tulong)
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_start tulong) tulong)
    (Tpointer tuchar noattr)) ::
  (Clight.Ebinop Cop.Oadd
    (Clight.Ecast (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_data (Tpointer tvoid noattr))
      (Tpointer tuchar noattr))
    (Clight.Ebinop Cop.Omul
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_kind tulong)
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_start tulong) tulong)
    (Tpointer tuchar noattr)) ::
  (Clight.Ebinop Cop.Omul
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_kind tulong)
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._how_many tulong) tulong) :: nil))
  (Clight.Ebinop Cop.Oeq
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_kind tulong)
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_kind tulong) tint).
Proof. reflexivity. Qed.

Theorem extracted_copy_same_kind_object_identity :
  extracted_copy_same_kind_object_function =
  extracted_canonical_copy_same_kind_object_function.
Proof. reflexivity. Qed.

Theorem extracted_copy_same_kind_object_execution_agreement :
  statement_execution_agreement
    (Clight.fn_body extracted_copy_same_kind_object_function)
    (Clight.fn_body extracted_canonical_copy_same_kind_object_function).
Proof.
  rewrite extracted_copy_same_kind_object_identity.
  apply statement_execution_agreement_refl.
Qed.

Inductive extracted_copy_four_pair : Type :=
    CopyFour1To2
  | CopyFour1To4
  | CopyFour2To4.

Definition extracted_copy_four_function
    (pair : extracted_copy_four_pair) : Clight.function :=
  match pair with
  | CopyFour1To2 =>
      extracted_copy_four_1_to_2_function
  | CopyFour1To4 =>
      extracted_copy_four_1_to_4_function
  | CopyFour2To4 =>
      extracted_copy_four_2_to_4_function
  end.

Definition extracted_canonical_copy_four_function
    (pair : extracted_copy_four_pair) : Clight.function :=
  match pair with
  | CopyFour1To2 =>
      extracted_canonical_copy_four_1_to_2_function
  | CopyFour1To4 =>
      extracted_canonical_copy_four_1_to_4_function
  | CopyFour2To4 =>
      extracted_canonical_copy_four_2_to_4_function
  end.

Definition extracted_copy_four_source_chunk
    (pair : extracted_copy_four_pair) : AST.memory_chunk :=
  match pair with
  | CopyFour1To2 => AST.Mint8unsigned
  | CopyFour1To4 => AST.Mint8unsigned
  | CopyFour2To4 => AST.Mint16unsigned
  end.

Definition extracted_copy_four_destination_chunk
    (pair : extracted_copy_four_pair) : AST.memory_chunk :=
  match pair with
  | CopyFour1To2 => AST.Mint16unsigned
  | CopyFour1To4 => AST.Mint32
  | CopyFour2To4 => AST.Mint32
  end.

Definition extracted_copy_four_source_type
    (pair : extracted_copy_four_pair) : Ctypes.type :=
  match pair with
  | CopyFour1To2 => tuchar
  | CopyFour1To4 => tuchar
  | CopyFour2To4 => tushort
  end.

Definition extracted_copy_four_destination_type
    (pair : extracted_copy_four_pair) : Ctypes.type :=
  match pair with
  | CopyFour1To2 => tushort
  | CopyFour1To4 => tuint
  | CopyFour2To4 => tuint
  end.

Definition extracted_copy_four_stored_value
    (pair : extracted_copy_four_pair) (value : Integers.Int.int) :
    Values.val :=
  match pair with
  | CopyFour1To2 => Values.Vint (Integers.Int.zero_ext 16 value)
  | CopyFour1To4 => Values.Vint value
  | CopyFour2To4 => Values.Vint value
  end.

Definition extracted_copy_four_execution_precondition
    (pair : extracted_copy_four_pair)
    (ge : Clight.genv)
    (temporary_environment : Clight.temp_env)
    (memory0 memory4 : Memory.Mem.mem) : Prop :=
  exists
    (source_base_block destination_base_block : Values.block)
    (source_base_offset destination_base_offset : Integers.ptrofs)
    (value0 value1 value2 value3 : Integers.Int.int)
    (memory1 memory2 memory3 : Memory.Mem.mem),
    temporary_environment ! UnicodeInplacePostStoreObservationClight._from =
      Some (Values.Vptr source_base_block source_base_offset) /\
    temporary_environment ! UnicodeInplacePostStoreObservationClight._to =
      Some (Values.Vptr destination_base_block destination_base_offset) /\
    Memory.Mem.load (extracted_copy_four_source_chunk pair) memory0
      source_base_block
      (Integers.Ptrofs.unsigned
        (unicode_indexed_offset ge
          (extracted_copy_four_source_type pair)
          source_base_offset (Integers.Int.repr 0))) =
      Some (Values.Vint value0) /\
    Memory.Mem.store (extracted_copy_four_destination_chunk pair) memory0
      destination_base_block
      (Integers.Ptrofs.unsigned
        (unicode_indexed_offset ge
          (extracted_copy_four_destination_type pair)
          destination_base_offset (Integers.Int.repr 0)))
      (extracted_copy_four_stored_value pair value0) = Some memory1 /\
    Memory.Mem.load (extracted_copy_four_source_chunk pair) memory1
      source_base_block
      (Integers.Ptrofs.unsigned
        (unicode_indexed_offset ge
          (extracted_copy_four_source_type pair)
          source_base_offset (Integers.Int.repr 1))) =
      Some (Values.Vint value1) /\
    Memory.Mem.store (extracted_copy_four_destination_chunk pair) memory1
      destination_base_block
      (Integers.Ptrofs.unsigned
        (unicode_indexed_offset ge
          (extracted_copy_four_destination_type pair)
          destination_base_offset (Integers.Int.repr 1)))
      (extracted_copy_four_stored_value pair value1) = Some memory2 /\
    Memory.Mem.load (extracted_copy_four_source_chunk pair) memory2
      source_base_block
      (Integers.Ptrofs.unsigned
        (unicode_indexed_offset ge
          (extracted_copy_four_source_type pair)
          source_base_offset (Integers.Int.repr 2))) =
      Some (Values.Vint value2) /\
    Memory.Mem.store (extracted_copy_four_destination_chunk pair) memory2
      destination_base_block
      (Integers.Ptrofs.unsigned
        (unicode_indexed_offset ge
          (extracted_copy_four_destination_type pair)
          destination_base_offset (Integers.Int.repr 2)))
      (extracted_copy_four_stored_value pair value2) = Some memory3 /\
    Memory.Mem.load (extracted_copy_four_source_chunk pair) memory3
      source_base_block
      (Integers.Ptrofs.unsigned
        (unicode_indexed_offset ge
          (extracted_copy_four_source_type pair)
          source_base_offset (Integers.Int.repr 3))) =
      Some (Values.Vint value3) /\
    Memory.Mem.store (extracted_copy_four_destination_chunk pair) memory3
      destination_base_block
      (Integers.Ptrofs.unsigned
        (unicode_indexed_offset ge
          (extracted_copy_four_destination_type pair)
          destination_base_offset (Integers.Int.repr 3)))
      (extracted_copy_four_stored_value pair value3) = Some memory4.

Theorem extracted_copy_four_execution_agreement :
  forall pair,
    statement_execution_agreement
      (Clight.fn_body (extracted_copy_four_function pair))
      (Clight.fn_body (extracted_canonical_copy_four_function pair)).
Proof.
  intros pair. destruct pair.
  - apply extracted_copy_four_1_to_2_execution_agreement.
  - apply extracted_copy_four_1_to_4_execution_agreement.
  - apply extracted_copy_four_2_to_4_execution_agreement.
Qed.

Theorem extracted_copy_four_1_to_2_executes :
  forall function_entry ge environment temporary_environment
    memory0 memory4,
    extracted_copy_four_execution_precondition
      CopyFour1To2 ge temporary_environment memory0 memory4 ->
    exists final_temporary_environment,
      ClightBigstep.exec_stmt function_entry ge environment
        temporary_environment memory0
        (Clight.fn_body extracted_copy_four_1_to_2_function)
        Events.E0 final_temporary_environment memory4
        ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment temporary_environment.
  intros memory0 memory4 Hprecondition.
  unfold extracted_copy_four_execution_precondition in Hprecondition.
  simpl in Hprecondition.
  destruct Hprecondition as
    (source_base_block & destination_base_block &
     source_base_offset & destination_base_offset &
     value0 & value1 & value2 & value3 &
     memory1 & memory2 & memory3 &
     Hfrom & Hto & Hload0 & Hstore0 &
     Hload1 & Hstore1 & Hload2 & Hstore2 &
     Hload3 & Hstore3).
  exists (PTree.set UnicodeInplacePostStoreObservationClight._t'1 (Values.Vint value3) (PTree.set UnicodeInplacePostStoreObservationClight._t'2 (Values.Vint value2) (PTree.set UnicodeInplacePostStoreObservationClight._t'3 (Values.Vint value1) (PTree.set UnicodeInplacePostStoreObservationClight._t'4 (Values.Vint value0) temporary_environment)))).
  rewrite extracted_copy_four_1_to_2_body.
  eapply unicode_copy_four_indexed_executes_from_cells with
         (temporary_environment1 := (PTree.set UnicodeInplacePostStoreObservationClight._t'4 (Values.Vint value0) temporary_environment))
         (temporary_environment2 := (PTree.set UnicodeInplacePostStoreObservationClight._t'3 (Values.Vint value1) (PTree.set UnicodeInplacePostStoreObservationClight._t'4 (Values.Vint value0) temporary_environment)))
         (temporary_environment3 := (PTree.set UnicodeInplacePostStoreObservationClight._t'2 (Values.Vint value2) (PTree.set UnicodeInplacePostStoreObservationClight._t'3 (Values.Vint value1) (PTree.set UnicodeInplacePostStoreObservationClight._t'4 (Values.Vint value0) temporary_environment))))
         (memory1 := memory1)
         (memory2 := memory2)
         (memory3 := memory3).
  - eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint8unsigned)
           (destination_chunk := AST.Mint16unsigned)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value0)
           (stored := Values.Vint (Integers.Int.zero_ext 16 value0))
           (final_memory := memory1).
    + discriminate.
    + exact Hfrom.
    + exact Hto.
    + reflexivity.
    + reflexivity.
    + exact Hload0.
    + reflexivity.
    + exact Hstore0.
  - eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint8unsigned)
           (destination_chunk := AST.Mint16unsigned)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value1)
           (stored := Values.Vint (Integers.Int.zero_ext 16 value1))
           (final_memory := memory2).
    + discriminate.
    + repeat rewrite PTree.gso by discriminate; exact Hfrom.
    + repeat rewrite PTree.gso by discriminate; exact Hto.
    + reflexivity.
    + reflexivity.
    + exact Hload1.
    + reflexivity.
    + exact Hstore1.
  - eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint8unsigned)
           (destination_chunk := AST.Mint16unsigned)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value2)
           (stored := Values.Vint (Integers.Int.zero_ext 16 value2))
           (final_memory := memory3).
    + discriminate.
    + repeat rewrite PTree.gso by discriminate; exact Hfrom.
    + repeat rewrite PTree.gso by discriminate; exact Hto.
    + reflexivity.
    + reflexivity.
    + exact Hload2.
    + reflexivity.
    + exact Hstore2.
  - eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint8unsigned)
           (destination_chunk := AST.Mint16unsigned)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value3)
           (stored := Values.Vint (Integers.Int.zero_ext 16 value3))
           (final_memory := memory4).
    + discriminate.
    + repeat rewrite PTree.gso by discriminate; exact Hfrom.
    + repeat rewrite PTree.gso by discriminate; exact Hto.
    + reflexivity.
    + reflexivity.
    + exact Hload3.
    + reflexivity.
    + exact Hstore3.
Qed.

Theorem extracted_copy_four_1_to_4_executes :
  forall function_entry ge environment temporary_environment
    memory0 memory4,
    extracted_copy_four_execution_precondition
      CopyFour1To4 ge temporary_environment memory0 memory4 ->
    exists final_temporary_environment,
      ClightBigstep.exec_stmt function_entry ge environment
        temporary_environment memory0
        (Clight.fn_body extracted_copy_four_1_to_4_function)
        Events.E0 final_temporary_environment memory4
        ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment temporary_environment.
  intros memory0 memory4 Hprecondition.
  unfold extracted_copy_four_execution_precondition in Hprecondition.
  simpl in Hprecondition.
  destruct Hprecondition as
    (source_base_block & destination_base_block &
     source_base_offset & destination_base_offset &
     value0 & value1 & value2 & value3 &
     memory1 & memory2 & memory3 &
     Hfrom & Hto & Hload0 & Hstore0 &
     Hload1 & Hstore1 & Hload2 & Hstore2 &
     Hload3 & Hstore3).
  exists (PTree.set UnicodeInplacePostStoreObservationClight._t'1 (Values.Vint value3) (PTree.set UnicodeInplacePostStoreObservationClight._t'2 (Values.Vint value2) (PTree.set UnicodeInplacePostStoreObservationClight._t'3 (Values.Vint value1) (PTree.set UnicodeInplacePostStoreObservationClight._t'4 (Values.Vint value0) temporary_environment)))).
  rewrite extracted_copy_four_1_to_4_body.
  eapply unicode_copy_four_indexed_executes_from_cells with
         (temporary_environment1 := (PTree.set UnicodeInplacePostStoreObservationClight._t'4 (Values.Vint value0) temporary_environment))
         (temporary_environment2 := (PTree.set UnicodeInplacePostStoreObservationClight._t'3 (Values.Vint value1) (PTree.set UnicodeInplacePostStoreObservationClight._t'4 (Values.Vint value0) temporary_environment)))
         (temporary_environment3 := (PTree.set UnicodeInplacePostStoreObservationClight._t'2 (Values.Vint value2) (PTree.set UnicodeInplacePostStoreObservationClight._t'3 (Values.Vint value1) (PTree.set UnicodeInplacePostStoreObservationClight._t'4 (Values.Vint value0) temporary_environment))))
         (memory1 := memory1)
         (memory2 := memory2)
         (memory3 := memory3).
  - eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint8unsigned)
           (destination_chunk := AST.Mint32)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value0)
           (stored := Values.Vint value0)
           (final_memory := memory1).
    + discriminate.
    + exact Hfrom.
    + exact Hto.
    + reflexivity.
    + reflexivity.
    + exact Hload0.
    + reflexivity.
    + exact Hstore0.
  - eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint8unsigned)
           (destination_chunk := AST.Mint32)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value1)
           (stored := Values.Vint value1)
           (final_memory := memory2).
    + discriminate.
    + repeat rewrite PTree.gso by discriminate; exact Hfrom.
    + repeat rewrite PTree.gso by discriminate; exact Hto.
    + reflexivity.
    + reflexivity.
    + exact Hload1.
    + reflexivity.
    + exact Hstore1.
  - eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint8unsigned)
           (destination_chunk := AST.Mint32)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value2)
           (stored := Values.Vint value2)
           (final_memory := memory3).
    + discriminate.
    + repeat rewrite PTree.gso by discriminate; exact Hfrom.
    + repeat rewrite PTree.gso by discriminate; exact Hto.
    + reflexivity.
    + reflexivity.
    + exact Hload2.
    + reflexivity.
    + exact Hstore2.
  - eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint8unsigned)
           (destination_chunk := AST.Mint32)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value3)
           (stored := Values.Vint value3)
           (final_memory := memory4).
    + discriminate.
    + repeat rewrite PTree.gso by discriminate; exact Hfrom.
    + repeat rewrite PTree.gso by discriminate; exact Hto.
    + reflexivity.
    + reflexivity.
    + exact Hload3.
    + reflexivity.
    + exact Hstore3.
Qed.

Theorem extracted_copy_four_2_to_4_executes :
  forall function_entry ge environment temporary_environment
    memory0 memory4,
    extracted_copy_four_execution_precondition
      CopyFour2To4 ge temporary_environment memory0 memory4 ->
    exists final_temporary_environment,
      ClightBigstep.exec_stmt function_entry ge environment
        temporary_environment memory0
        (Clight.fn_body extracted_copy_four_2_to_4_function)
        Events.E0 final_temporary_environment memory4
        ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment temporary_environment.
  intros memory0 memory4 Hprecondition.
  unfold extracted_copy_four_execution_precondition in Hprecondition.
  simpl in Hprecondition.
  destruct Hprecondition as
    (source_base_block & destination_base_block &
     source_base_offset & destination_base_offset &
     value0 & value1 & value2 & value3 &
     memory1 & memory2 & memory3 &
     Hfrom & Hto & Hload0 & Hstore0 &
     Hload1 & Hstore1 & Hload2 & Hstore2 &
     Hload3 & Hstore3).
  exists (PTree.set UnicodeInplacePostStoreObservationClight._t'1 (Values.Vint value3) (PTree.set UnicodeInplacePostStoreObservationClight._t'2 (Values.Vint value2) (PTree.set UnicodeInplacePostStoreObservationClight._t'3 (Values.Vint value1) (PTree.set UnicodeInplacePostStoreObservationClight._t'4 (Values.Vint value0) temporary_environment)))).
  rewrite extracted_copy_four_2_to_4_body.
  eapply unicode_copy_four_indexed_executes_from_cells with
         (temporary_environment1 := (PTree.set UnicodeInplacePostStoreObservationClight._t'4 (Values.Vint value0) temporary_environment))
         (temporary_environment2 := (PTree.set UnicodeInplacePostStoreObservationClight._t'3 (Values.Vint value1) (PTree.set UnicodeInplacePostStoreObservationClight._t'4 (Values.Vint value0) temporary_environment)))
         (temporary_environment3 := (PTree.set UnicodeInplacePostStoreObservationClight._t'2 (Values.Vint value2) (PTree.set UnicodeInplacePostStoreObservationClight._t'3 (Values.Vint value1) (PTree.set UnicodeInplacePostStoreObservationClight._t'4 (Values.Vint value0) temporary_environment))))
         (memory1 := memory1)
         (memory2 := memory2)
         (memory3 := memory3).
  - eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint16unsigned)
           (destination_chunk := AST.Mint32)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value0)
           (stored := Values.Vint value0)
           (final_memory := memory1).
    + discriminate.
    + exact Hfrom.
    + exact Hto.
    + reflexivity.
    + reflexivity.
    + exact Hload0.
    + reflexivity.
    + exact Hstore0.
  - eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint16unsigned)
           (destination_chunk := AST.Mint32)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value1)
           (stored := Values.Vint value1)
           (final_memory := memory2).
    + discriminate.
    + repeat rewrite PTree.gso by discriminate; exact Hfrom.
    + repeat rewrite PTree.gso by discriminate; exact Hto.
    + reflexivity.
    + reflexivity.
    + exact Hload1.
    + reflexivity.
    + exact Hstore1.
  - eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint16unsigned)
           (destination_chunk := AST.Mint32)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value2)
           (stored := Values.Vint value2)
           (final_memory := memory3).
    + discriminate.
    + repeat rewrite PTree.gso by discriminate; exact Hfrom.
    + repeat rewrite PTree.gso by discriminate; exact Hto.
    + reflexivity.
    + reflexivity.
    + exact Hload2.
    + reflexivity.
    + exact Hstore2.
  - eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint16unsigned)
           (destination_chunk := AST.Mint32)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value3)
           (stored := Values.Vint value3)
           (final_memory := memory4).
    + discriminate.
    + repeat rewrite PTree.gso by discriminate; exact Hfrom.
    + repeat rewrite PTree.gso by discriminate; exact Hto.
    + reflexivity.
    + reflexivity.
    + exact Hload3.
    + reflexivity.
    + exact Hstore3.
Qed.

Theorem extracted_copy_four_executes_load_cast_store :
  forall pair function_entry ge environment temporary_environment
    memory0 memory4,
    extracted_copy_four_execution_precondition
      pair ge temporary_environment memory0 memory4 ->
    exists final_temporary_environment,
      ClightBigstep.exec_stmt function_entry ge environment
        temporary_environment memory0
        (Clight.fn_body (extracted_copy_four_function pair)) Events.E0
        final_temporary_environment memory4 ClightBigstep.Out_normal.
Proof.
  intros pair. destruct pair; intros function_entry ge environment.
  all: intros temporary_environment memory0 memory4 Hprecondition.
  - eapply extracted_copy_four_1_to_2_executes.
    exact Hprecondition.
  - eapply extracted_copy_four_1_to_4_executes.
    exact Hprecondition.
  - eapply extracted_copy_four_2_to_4_executes.
    exact Hprecondition.
Qed.

Definition extracted_copy_four_object_function
    (pair : extracted_copy_four_pair) : Clight.function :=
  match pair with
  | CopyFour1To2 =>
      extracted_copy_four_object_1_to_2_function
  | CopyFour1To4 =>
      extracted_copy_four_object_1_to_4_function
  | CopyFour2To4 =>
      extracted_copy_four_object_2_to_4_function
  end.

Definition extracted_canonical_copy_four_object_function
    (pair : extracted_copy_four_pair) : Clight.function :=
  match pair with
  | CopyFour1To2 =>
      extracted_canonical_copy_four_object_1_to_2_function
  | CopyFour1To4 =>
      extracted_canonical_copy_four_object_1_to_4_function
  | CopyFour2To4 =>
      extracted_canonical_copy_four_object_2_to_4_function
  end.

Theorem extracted_copy_four_object_execution_agreement :
  forall pair,
    statement_execution_agreement
      (Clight.fn_body (extracted_copy_four_object_function pair))
      (Clight.fn_body
        (extracted_canonical_copy_four_object_function pair)).
Proof.
  intros pair. destruct pair.
  - apply extracted_copy_four_object_1_to_2_execution_agreement.
  - apply extracted_copy_four_object_1_to_4_execution_agreement.
  - apply extracted_copy_four_object_2_to_4_execution_agreement.
Qed.

Definition extracted_copy_loop_object_function
    (pair : extracted_copy_four_pair) : Clight.function :=
  match pair with
  | CopyFour1To2 =>
      extracted_copy_loop_object_1_to_2_function
  | CopyFour1To4 =>
      extracted_copy_loop_object_1_to_4_function
  | CopyFour2To4 =>
      extracted_copy_loop_object_2_to_4_function
  end.

Definition extracted_canonical_copy_loop_object_function
    (pair : extracted_copy_four_pair) : Clight.function :=
  match pair with
  | CopyFour1To2 =>
      extracted_canonical_copy_loop_object_1_to_2_function
  | CopyFour1To4 =>
      extracted_canonical_copy_loop_object_1_to_4_function
  | CopyFour2To4 =>
      extracted_canonical_copy_loop_object_2_to_4_function
  end.

Theorem extracted_copy_loop_object_execution_agreement :
  forall pair,
    statement_execution_agreement
      (Clight.fn_body (extracted_copy_loop_object_function pair))
      (Clight.fn_body
        (extracted_canonical_copy_loop_object_function pair)).
Proof.
  intros pair. destruct pair.
  - apply extracted_copy_loop_object_1_to_2_execution_agreement.
  - apply extracted_copy_loop_object_1_to_4_execution_agreement.
  - apply extracted_copy_loop_object_2_to_4_execution_agreement.
Qed.

Theorem extracted_unicode_compact_eval_from_load :
  forall environment temporary_environment memory ascii_identifier
    object_block object_offset state_word,
    temporary_environment ! ascii_identifier =
      Some (Values.Vptr object_block object_offset) ->
    Memory.Mem.load AST.Mint32 memory object_block
      (Integers.Ptrofs.unsigned
        (unicode_nested_field_offset object_offset
          32 0)) =
      Some (Values.Vint state_word) ->
    Clight.eval_expr extracted_action_globalenv environment
      temporary_environment memory
      (unicode_state_bitfield_expression
        ascii_identifier UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
        UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
        UnicodeInplacePostStoreObservationClight._compact)
      (Values.Vint
        (Cop.bitfield_extract Ctypes.I32 Ctypes.Unsigned
          5 1 state_word)).
Proof.
  intros environment temporary_environment memory ascii_identifier.
  intros object_block object_offset state_word Hbound Hload.
  eapply unicode_state_bitfield_eval_from_load
    with (state_delta := 32)
         (bit_delta := 0) (bit_position := 5)
         (bit_width := 1).
  - exact Hbound.
  - reflexivity.
  - reflexivity.
  - reflexivity.
  - reflexivity.
  - cbn; lia.
  - cbn; lia.
  - cbn; lia.
  - reflexivity.
  - exact Hload.
Qed.

Theorem extracted_unicode_ascii_eval_from_load :
  forall environment temporary_environment memory ascii_identifier
    object_block object_offset state_word,
    temporary_environment ! ascii_identifier =
      Some (Values.Vptr object_block object_offset) ->
    Memory.Mem.load AST.Mint32 memory object_block
      (Integers.Ptrofs.unsigned
        (unicode_nested_field_offset object_offset
          32 0)) =
      Some (Values.Vint state_word) ->
    Clight.eval_expr extracted_action_globalenv environment
      temporary_environment memory
      (unicode_state_bitfield_expression
        ascii_identifier UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
        UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
        UnicodeInplacePostStoreObservationClight._ascii)
      (Values.Vint
        (Cop.bitfield_extract Ctypes.I32 Ctypes.Unsigned
          6 1 state_word)).
Proof.
  intros environment temporary_environment memory ascii_identifier.
  intros object_block object_offset state_word Hbound Hload.
  eapply unicode_state_bitfield_eval_from_load
    with (state_delta := 32)
         (bit_delta := 0) (bit_position := 6)
         (bit_width := 1).
  - exact Hbound.
  - reflexivity.
  - reflexivity.
  - reflexivity.
  - reflexivity.
  - cbn; lia.
  - cbn; lia.
  - cbn; lia.
  - reflexivity.
  - exact Hload.
Qed.

Theorem extracted_unicode_kind_eval_from_load :
  forall environment temporary_environment memory ascii_identifier
    object_block object_offset state_word,
    temporary_environment ! ascii_identifier =
      Some (Values.Vptr object_block object_offset) ->
    Memory.Mem.load AST.Mint32 memory object_block
      (Integers.Ptrofs.unsigned
        (unicode_nested_field_offset object_offset
          32 0)) =
      Some (Values.Vint state_word) ->
    Clight.eval_expr extracted_action_globalenv environment
      temporary_environment memory
      (unicode_state_bitfield_expression
        ascii_identifier UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
        UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
        UnicodeInplacePostStoreObservationClight._kind)
      (Values.Vint
        (Cop.bitfield_extract Ctypes.I32 Ctypes.Unsigned
          2 3 state_word)).
Proof.
  intros environment temporary_environment memory ascii_identifier.
  intros object_block object_offset state_word Hbound Hload.
  eapply unicode_state_bitfield_eval_from_load
    with (state_delta := 32)
         (bit_delta := 0) (bit_position := 2)
         (bit_width := 3).
  - exact Hbound.
  - reflexivity.
  - reflexivity.
  - reflexivity.
  - reflexivity.
  - cbn; lia.
  - cbn; lia.
  - cbn; lia.
  - reflexivity.
  - exact Hload.
Qed.

Theorem extracted_unicode_data_pointer_eval_from_load :
  forall environment temporary_environment memory object_identifier
    object_block object_offset data_block data_offset,
    temporary_environment ! object_identifier =
      Some (Values.Vptr object_block object_offset) ->
    Memory.Mem.load AST.Mint64 memory object_block
      (Integers.Ptrofs.unsigned
        (unicode_nested_field_offset object_offset
          56 0)) =
      Some (Values.Vptr data_block data_offset) ->
    Clight.eval_expr extracted_action_globalenv environment
      temporary_environment memory
      (unicode_data_pointer_field_expression
        object_identifier UnicodeInplacePostStoreObservationClight._CRISPyObject
        UnicodeInplacePostStoreObservationClight._CRISPyUnicodeObject UnicodeInplacePostStoreObservationClight._data
        UnicodeInplacePostStoreObservationClight._CRISPyUnicodeData UnicodeInplacePostStoreObservationClight._any)
      (Values.Vptr data_block data_offset).
Proof.
  intros environment temporary_environment memory object_identifier.
  intros object_block object_offset data_block data_offset Hbound Hload.
  eapply unicode_data_pointer_field_eval_from_load
    with (data_delta := 56)
         (any_delta := 0)
         (pointer_chunk := AST.Mint64).
  - exact Hbound.
  - reflexivity.
  - reflexivity.
  - reflexivity.
  - reflexivity.
  - reflexivity.
  - exact Hload.
Qed.

Definition extracted_unicode_object_route_memory_precondition
    (route : unicode_data_route) (memory : Memory.Mem.mem)
    (object_block data_block : Values.block)
    (object_offset data_offset : Integers.ptrofs)
    (state_word : Integers.Int.int) : Prop :=
  Memory.Mem.load AST.Mint32 memory object_block
    (Integers.Ptrofs.unsigned
      (unicode_nested_field_offset object_offset
        32 0)) =
    Some (Values.Vint state_word) /\
  match route with
  | UnicodeCompactASCII =>
      Cop.bitfield_extract Ctypes.I32 Ctypes.Unsigned
        5 1 state_word =
        Integers.Int.one /\
      Cop.bitfield_extract Ctypes.I32 Ctypes.Unsigned
        6 1 state_word =
        Integers.Int.one /\
      data_block = object_block /\
      data_offset =
        unicode_indexed_offset extracted_action_globalenv
          (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject noattr) object_offset Integers.Int.one
  | UnicodeCompactNonASCII =>
      Cop.bitfield_extract Ctypes.I32 Ctypes.Unsigned
        5 1 state_word =
        Integers.Int.one /\
      Cop.bitfield_extract Ctypes.I32 Ctypes.Unsigned
        6 1 state_word =
        Integers.Int.zero /\
      data_block = object_block /\
      data_offset =
        unicode_indexed_offset extracted_action_globalenv
          (Tstruct UnicodeInplacePostStoreObservationClight._CRISPyCompactUnicodeObject noattr)
          object_offset Integers.Int.one
  | UnicodeLegacyData =>
      Cop.bitfield_extract Ctypes.I32 Ctypes.Unsigned
        5 1 state_word =
        Integers.Int.zero /\
      Memory.Mem.load AST.Mint64 memory object_block
        (Integers.Ptrofs.unsigned
          (unicode_nested_field_offset object_offset
            56 0)) =
        Some (Values.Vptr data_block data_offset)
  end.

Definition extracted_unicode_data_route_body
    (object_identifier ascii_identifier compact_identifier
      ascii_bit_identifier data_identifier : AST.ident) :
    Clight.statement :=
  (unicode_data_route_body
    compact_identifier ascii_bit_identifier data_identifier
    (unicode_state_bitfield_expression
      ascii_identifier UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._compact)
    (unicode_state_bitfield_expression
      ascii_identifier UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject
      UnicodeInplacePostStoreObservationClight._state UnicodeInplacePostStoreObservationClight._CRISUnicodeState
      UnicodeInplacePostStoreObservationClight._ascii)
    (unicode_pointer_after_struct_from_typed_temp_expression
      ascii_identifier UnicodeInplacePostStoreObservationClight._CRISPyASCIIObject)
    (unicode_pointer_after_struct_from_cast_temp_expression
      object_identifier UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyCompactUnicodeObject)
    (unicode_data_pointer_field_expression
      object_identifier UnicodeInplacePostStoreObservationClight._CRISPyObject
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeObject UnicodeInplacePostStoreObservationClight._data
      UnicodeInplacePostStoreObservationClight._CRISPyUnicodeData UnicodeInplacePostStoreObservationClight._any)).

Theorem extracted_unicode_data_route_executes :
  forall function_entry environment temporary_environment memory route
    object_identifier ascii_identifier compact_identifier
    ascii_bit_identifier data_identifier
    object_block object_offset data_block data_offset state_word,
    ascii_identifier <> compact_identifier ->
    ascii_identifier <> ascii_bit_identifier ->
    object_identifier <> compact_identifier ->
    object_identifier <> ascii_bit_identifier ->
    temporary_environment ! object_identifier =
      Some (Values.Vptr object_block object_offset) ->
    temporary_environment ! ascii_identifier =
      Some (Values.Vptr object_block object_offset) ->
    extracted_unicode_object_route_memory_precondition route memory
      object_block data_block object_offset data_offset state_word ->
    ClightBigstep.exec_stmt function_entry extracted_action_globalenv
      environment temporary_environment memory
      (extracted_unicode_data_route_body object_identifier ascii_identifier
        compact_identifier ascii_bit_identifier data_identifier)
      Events.E0
      (unicode_data_route_final_temps route compact_identifier
        ascii_bit_identifier data_identifier
        (Values.Vptr data_block data_offset) temporary_environment)
      memory ClightBigstep.Out_normal.
Proof.
  intros function_entry environment temporary_environment memory route.
  intros object_identifier ascii_identifier compact_identifier.
  intros ascii_bit_identifier data_identifier.
  intros object_block object_offset data_block data_offset state_word.
  intros Hascii_compact Hascii_ascii Hobject_compact Hobject_ascii.
  intros Hobject Hascii Hmemory.
  unfold extracted_unicode_data_route_body.
  destruct route; simpl in Hmemory |- *.
  - destruct Hmemory as
      (Hstate & Hcompact & Hascii_value & Hdata_block & Hdata_offset).
    subst data_block data_offset.
    eapply unicode_data_route_body_executes
      with (route := UnicodeCompactASCII).
    unfold unicode_data_route_evaluation_precondition.
    split.
    + rewrite <- Hcompact.
      eapply extracted_unicode_compact_eval_from_load; eassumption.
    + split.
      * rewrite <- Hascii_value.
        eapply extracted_unicode_ascii_eval_from_load.
        -- rewrite PTree.gso; [exact Hascii | exact Hascii_compact].
        -- exact Hstate.
      * apply unicode_pointer_after_struct_from_typed_temp_eval.
        rewrite PTree.gso by exact Hascii_ascii.
        rewrite PTree.gso by exact Hascii_compact.
        exact Hascii.
  - destruct Hmemory as
      (Hstate & Hcompact & Hascii_value & Hdata_block & Hdata_offset).
    subst data_block data_offset.
    eapply unicode_data_route_body_executes
      with (route := UnicodeCompactNonASCII).
    unfold unicode_data_route_evaluation_precondition.
    split.
    + rewrite <- Hcompact.
      eapply extracted_unicode_compact_eval_from_load; eassumption.
    + split.
      * rewrite <- Hascii_value.
        eapply extracted_unicode_ascii_eval_from_load.
        -- rewrite PTree.gso; [exact Hascii | exact Hascii_compact].
        -- exact Hstate.
      * apply unicode_pointer_after_struct_from_cast_temp_eval.
        rewrite PTree.gso by exact Hobject_ascii.
        rewrite PTree.gso by exact Hobject_compact.
        exact Hobject.
  - destruct Hmemory as (Hstate & Hcompact & Hdata).
    eapply unicode_data_route_body_executes
      with (route := UnicodeLegacyData).
    unfold unicode_data_route_evaluation_precondition.
    split.
    + rewrite <- Hcompact.
      eapply extracted_unicode_compact_eval_from_load; eassumption.
    + eapply extracted_unicode_data_pointer_eval_from_load.
      * rewrite PTree.gso; [exact Hobject | exact Hobject_compact].
      * exact Hdata.
Qed.

Definition extracted_copy_four_object_alias_temps
    (temporary_environment : Clight.temp_env)
    (to_object_block from_object_block : Values.block)
    (to_object_offset from_object_offset : Integers.ptrofs) :
    Clight.temp_env :=
  PTree.set UnicodeInplacePostStoreObservationClight._from_ascii
    (Values.Vptr from_object_block from_object_offset)
    (PTree.set UnicodeInplacePostStoreObservationClight._to_ascii
      (Values.Vptr to_object_block to_object_offset)
      temporary_environment).

Definition extracted_copy_four_object_to_route_temps
    (to_route : unicode_data_route)
    (temporary_environment : Clight.temp_env)
    (to_object_block from_object_block : Values.block)
    (to_object_offset from_object_offset : Integers.ptrofs)
    (to_data_block : Values.block) (to_data_offset : Integers.ptrofs) :
    Clight.temp_env :=
  unicode_data_route_final_temps to_route UnicodeInplacePostStoreObservationClight._t'7 UnicodeInplacePostStoreObservationClight._t'8
    UnicodeInplacePostStoreObservationClight._to_data (Values.Vptr to_data_block to_data_offset)
    (extracted_copy_four_object_alias_temps temporary_environment
      to_object_block from_object_block
      to_object_offset from_object_offset).

Definition extracted_copy_four_object_from_route_temps
    (to_route from_route : unicode_data_route)
    (temporary_environment : Clight.temp_env)
    (to_object_block from_object_block : Values.block)
    (to_object_offset from_object_offset : Integers.ptrofs)
    (to_data_block from_data_block : Values.block)
    (to_data_offset from_data_offset : Integers.ptrofs) :
    Clight.temp_env :=
  unicode_data_route_final_temps from_route UnicodeInplacePostStoreObservationClight._t'5 UnicodeInplacePostStoreObservationClight._t'6
    UnicodeInplacePostStoreObservationClight._from_data (Values.Vptr from_data_block from_data_offset)
    (extracted_copy_four_object_to_route_temps to_route
      temporary_environment to_object_block from_object_block
      to_object_offset from_object_offset to_data_block to_data_offset).

Definition extracted_copy_four_object_copy_temps
    (to_route from_route : unicode_data_route)
    (temporary_environment : Clight.temp_env)
    (to_object_block from_object_block : Values.block)
    (to_object_offset from_object_offset : Integers.ptrofs)
    (to_data_block from_data_block : Values.block)
    (to_data_offset from_data_offset : Integers.ptrofs) :
    Clight.temp_env :=
  PTree.set UnicodeInplacePostStoreObservationClight._from (Values.Vptr from_data_block from_data_offset)
    (PTree.set UnicodeInplacePostStoreObservationClight._to (Values.Vptr to_data_block to_data_offset)
      (extracted_copy_four_object_from_route_temps to_route from_route
        temporary_environment to_object_block from_object_block
        to_object_offset from_object_offset
        to_data_block from_data_block to_data_offset from_data_offset)).

Definition extracted_copy_four_object_execution_precondition
    (pair : extracted_copy_four_pair)
    (temporary_environment : Clight.temp_env)
    (memory0 memory4 : Memory.Mem.mem) : Prop :=
  exists (to_route from_route : unicode_data_route)
    (to_object_block from_object_block : Values.block)
    (to_data_block from_data_block : Values.block)
    (to_object_offset from_object_offset : Integers.ptrofs)
    (to_data_offset from_data_offset : Integers.ptrofs)
    (to_state_word from_state_word : Integers.Int.int),
    temporary_environment ! UnicodeInplacePostStoreObservationClight._to_object =
      Some (Values.Vptr to_object_block to_object_offset) /\
    temporary_environment ! UnicodeInplacePostStoreObservationClight._from_object =
      Some (Values.Vptr from_object_block from_object_offset) /\
    extracted_unicode_object_route_memory_precondition to_route memory0
      to_object_block to_data_block to_object_offset to_data_offset
      to_state_word /\
    extracted_unicode_object_route_memory_precondition from_route memory0
      from_object_block from_data_block from_object_offset from_data_offset
      from_state_word /\
    extracted_copy_four_execution_precondition pair
      extracted_action_globalenv
      (extracted_copy_four_object_copy_temps to_route from_route
        temporary_environment to_object_block from_object_block
        to_object_offset from_object_offset
        to_data_block from_data_block to_data_offset from_data_offset)
      memory0 memory4.

Theorem extracted_copy_four_object_1_to_2_executes :
  forall function_entry environment initial_temporary_environment
    memory0 memory4,
    extracted_copy_four_object_execution_precondition
      CopyFour1To2 initial_temporary_environment memory0 memory4 ->
    exists final_temporary_environment,
      ClightBigstep.exec_stmt function_entry extracted_action_globalenv
        environment initial_temporary_environment memory0
        (Clight.fn_body extracted_copy_four_object_1_to_2_function)
        Events.E0 final_temporary_environment memory4
        ClightBigstep.Out_normal.
Proof.
  intros function_entry environment initial_temporary_environment.
  intros memory0 memory4 Hprecondition.
  unfold extracted_copy_four_object_execution_precondition
    in Hprecondition.
  simpl in Hprecondition.
  destruct Hprecondition as
    (to_route & from_route &
     to_object_block & from_object_block &
     to_data_block & from_data_block &
     to_object_offset & from_object_offset &
     to_data_offset & from_data_offset &
     to_state_word & from_state_word &
     Hto_object & Hfrom_object & Hto_route & Hfrom_route & Hcopy).
  destruct (extracted_copy_four_executes_load_cast_store
    CopyFour1To2 function_entry extracted_action_globalenv environment
    (extracted_copy_four_object_copy_temps
      to_route from_route initial_temporary_environment
      to_object_block from_object_block
      to_object_offset from_object_offset
      to_data_block from_data_block
      to_data_offset from_data_offset) memory0 memory4 Hcopy)
    as (final_temporary_environment & Hcopy_execution).
  exists final_temporary_environment.
  rewrite extracted_copy_four_object_1_to_2_body.
  eapply unicode_object_data_copy_body_executes
    with (temporary_environment1 := (PTree.set UnicodeInplacePostStoreObservationClight._to_ascii
      (Values.Vptr to_object_block to_object_offset)
      initial_temporary_environment))
         (temporary_environment2 := (extracted_copy_four_object_alias_temps
      initial_temporary_environment
      to_object_block from_object_block
      to_object_offset from_object_offset))
         (temporary_environment3 := (extracted_copy_four_object_to_route_temps
      to_route initial_temporary_environment
      to_object_block from_object_block
      to_object_offset from_object_offset
      to_data_block to_data_offset))
         (temporary_environment4 := (extracted_copy_four_object_from_route_temps
      to_route from_route initial_temporary_environment
      to_object_block from_object_block
      to_object_offset from_object_offset
      to_data_block from_data_block
      to_data_offset from_data_offset))
         (temporary_environment5 := (PTree.set UnicodeInplacePostStoreObservationClight._to
      (Values.Vptr to_data_block to_data_offset)
      (extracted_copy_four_object_from_route_temps
      to_route from_route initial_temporary_environment
      to_object_block from_object_block
      to_object_offset from_object_offset
      to_data_block from_data_block
      to_data_offset from_data_offset)))
         (temporary_environment6 := (extracted_copy_four_object_copy_temps
      to_route from_route initial_temporary_environment
      to_object_block from_object_block
      to_object_offset from_object_offset
      to_data_block from_data_block
      to_data_offset from_data_offset)).
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Ecast.
    + apply Clight.eval_Etempvar. exact Hto_object.
    + reflexivity.
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Ecast.
    + apply Clight.eval_Etempvar.
      rewrite PTree.gso; [exact Hfrom_object | discriminate].
    + reflexivity.
  - eapply extracted_unicode_data_route_executes.
    + discriminate.
    + discriminate.
    + discriminate.
    + discriminate.
    + unfold extracted_copy_four_object_alias_temps.
      repeat rewrite PTree.gso by discriminate.
      exact Hto_object.
    + unfold extracted_copy_four_object_alias_temps.
      rewrite PTree.gso by discriminate. apply PTree.gss.
    + exact Hto_route.
  - eapply extracted_unicode_data_route_executes.
    + discriminate.
    + discriminate.
    + discriminate.
    + discriminate.
    + unfold extracted_copy_four_object_to_route_temps,
        extracted_copy_four_object_alias_temps.
      destruct to_route; simpl;
        repeat rewrite PTree.gso by discriminate;
        exact Hfrom_object.
    + unfold extracted_copy_four_object_to_route_temps,
        extracted_copy_four_object_alias_temps.
      destruct to_route; simpl;
        repeat rewrite PTree.gso by discriminate;
        apply PTree.gss.
    + exact Hfrom_route.
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Ecast.
    + apply Clight.eval_Etempvar.
      destruct to_route, from_route; simpl;
        repeat rewrite PTree.gso by discriminate;
        apply PTree.gss.
    + reflexivity.
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Ecast.
    + apply Clight.eval_Etempvar.
      rewrite PTree.gso by discriminate.
      destruct to_route, from_route; simpl;
        repeat rewrite PTree.gso by discriminate;
        apply PTree.gss.
    + reflexivity.
  - exact Hcopy_execution.
Qed.

Theorem extracted_copy_four_object_1_to_4_executes :
  forall function_entry environment initial_temporary_environment
    memory0 memory4,
    extracted_copy_four_object_execution_precondition
      CopyFour1To4 initial_temporary_environment memory0 memory4 ->
    exists final_temporary_environment,
      ClightBigstep.exec_stmt function_entry extracted_action_globalenv
        environment initial_temporary_environment memory0
        (Clight.fn_body extracted_copy_four_object_1_to_4_function)
        Events.E0 final_temporary_environment memory4
        ClightBigstep.Out_normal.
Proof.
  intros function_entry environment initial_temporary_environment.
  intros memory0 memory4 Hprecondition.
  unfold extracted_copy_four_object_execution_precondition
    in Hprecondition.
  simpl in Hprecondition.
  destruct Hprecondition as
    (to_route & from_route &
     to_object_block & from_object_block &
     to_data_block & from_data_block &
     to_object_offset & from_object_offset &
     to_data_offset & from_data_offset &
     to_state_word & from_state_word &
     Hto_object & Hfrom_object & Hto_route & Hfrom_route & Hcopy).
  destruct (extracted_copy_four_executes_load_cast_store
    CopyFour1To4 function_entry extracted_action_globalenv environment
    (extracted_copy_four_object_copy_temps
      to_route from_route initial_temporary_environment
      to_object_block from_object_block
      to_object_offset from_object_offset
      to_data_block from_data_block
      to_data_offset from_data_offset) memory0 memory4 Hcopy)
    as (final_temporary_environment & Hcopy_execution).
  exists final_temporary_environment.
  rewrite extracted_copy_four_object_1_to_4_body.
  eapply unicode_object_data_copy_body_executes
    with (temporary_environment1 := (PTree.set UnicodeInplacePostStoreObservationClight._to_ascii
      (Values.Vptr to_object_block to_object_offset)
      initial_temporary_environment))
         (temporary_environment2 := (extracted_copy_four_object_alias_temps
      initial_temporary_environment
      to_object_block from_object_block
      to_object_offset from_object_offset))
         (temporary_environment3 := (extracted_copy_four_object_to_route_temps
      to_route initial_temporary_environment
      to_object_block from_object_block
      to_object_offset from_object_offset
      to_data_block to_data_offset))
         (temporary_environment4 := (extracted_copy_four_object_from_route_temps
      to_route from_route initial_temporary_environment
      to_object_block from_object_block
      to_object_offset from_object_offset
      to_data_block from_data_block
      to_data_offset from_data_offset))
         (temporary_environment5 := (PTree.set UnicodeInplacePostStoreObservationClight._to
      (Values.Vptr to_data_block to_data_offset)
      (extracted_copy_four_object_from_route_temps
      to_route from_route initial_temporary_environment
      to_object_block from_object_block
      to_object_offset from_object_offset
      to_data_block from_data_block
      to_data_offset from_data_offset)))
         (temporary_environment6 := (extracted_copy_four_object_copy_temps
      to_route from_route initial_temporary_environment
      to_object_block from_object_block
      to_object_offset from_object_offset
      to_data_block from_data_block
      to_data_offset from_data_offset)).
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Ecast.
    + apply Clight.eval_Etempvar. exact Hto_object.
    + reflexivity.
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Ecast.
    + apply Clight.eval_Etempvar.
      rewrite PTree.gso; [exact Hfrom_object | discriminate].
    + reflexivity.
  - eapply extracted_unicode_data_route_executes.
    + discriminate.
    + discriminate.
    + discriminate.
    + discriminate.
    + unfold extracted_copy_four_object_alias_temps.
      repeat rewrite PTree.gso by discriminate.
      exact Hto_object.
    + unfold extracted_copy_four_object_alias_temps.
      rewrite PTree.gso by discriminate. apply PTree.gss.
    + exact Hto_route.
  - eapply extracted_unicode_data_route_executes.
    + discriminate.
    + discriminate.
    + discriminate.
    + discriminate.
    + unfold extracted_copy_four_object_to_route_temps,
        extracted_copy_four_object_alias_temps.
      destruct to_route; simpl;
        repeat rewrite PTree.gso by discriminate;
        exact Hfrom_object.
    + unfold extracted_copy_four_object_to_route_temps,
        extracted_copy_four_object_alias_temps.
      destruct to_route; simpl;
        repeat rewrite PTree.gso by discriminate;
        apply PTree.gss.
    + exact Hfrom_route.
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Ecast.
    + apply Clight.eval_Etempvar.
      destruct to_route, from_route; simpl;
        repeat rewrite PTree.gso by discriminate;
        apply PTree.gss.
    + reflexivity.
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Ecast.
    + apply Clight.eval_Etempvar.
      rewrite PTree.gso by discriminate.
      destruct to_route, from_route; simpl;
        repeat rewrite PTree.gso by discriminate;
        apply PTree.gss.
    + reflexivity.
  - exact Hcopy_execution.
Qed.

Theorem extracted_copy_four_object_2_to_4_executes :
  forall function_entry environment initial_temporary_environment
    memory0 memory4,
    extracted_copy_four_object_execution_precondition
      CopyFour2To4 initial_temporary_environment memory0 memory4 ->
    exists final_temporary_environment,
      ClightBigstep.exec_stmt function_entry extracted_action_globalenv
        environment initial_temporary_environment memory0
        (Clight.fn_body extracted_copy_four_object_2_to_4_function)
        Events.E0 final_temporary_environment memory4
        ClightBigstep.Out_normal.
Proof.
  intros function_entry environment initial_temporary_environment.
  intros memory0 memory4 Hprecondition.
  unfold extracted_copy_four_object_execution_precondition
    in Hprecondition.
  simpl in Hprecondition.
  destruct Hprecondition as
    (to_route & from_route &
     to_object_block & from_object_block &
     to_data_block & from_data_block &
     to_object_offset & from_object_offset &
     to_data_offset & from_data_offset &
     to_state_word & from_state_word &
     Hto_object & Hfrom_object & Hto_route & Hfrom_route & Hcopy).
  destruct (extracted_copy_four_executes_load_cast_store
    CopyFour2To4 function_entry extracted_action_globalenv environment
    (extracted_copy_four_object_copy_temps
      to_route from_route initial_temporary_environment
      to_object_block from_object_block
      to_object_offset from_object_offset
      to_data_block from_data_block
      to_data_offset from_data_offset) memory0 memory4 Hcopy)
    as (final_temporary_environment & Hcopy_execution).
  exists final_temporary_environment.
  rewrite extracted_copy_four_object_2_to_4_body.
  eapply unicode_object_data_copy_body_executes
    with (temporary_environment1 := (PTree.set UnicodeInplacePostStoreObservationClight._to_ascii
      (Values.Vptr to_object_block to_object_offset)
      initial_temporary_environment))
         (temporary_environment2 := (extracted_copy_four_object_alias_temps
      initial_temporary_environment
      to_object_block from_object_block
      to_object_offset from_object_offset))
         (temporary_environment3 := (extracted_copy_four_object_to_route_temps
      to_route initial_temporary_environment
      to_object_block from_object_block
      to_object_offset from_object_offset
      to_data_block to_data_offset))
         (temporary_environment4 := (extracted_copy_four_object_from_route_temps
      to_route from_route initial_temporary_environment
      to_object_block from_object_block
      to_object_offset from_object_offset
      to_data_block from_data_block
      to_data_offset from_data_offset))
         (temporary_environment5 := (PTree.set UnicodeInplacePostStoreObservationClight._to
      (Values.Vptr to_data_block to_data_offset)
      (extracted_copy_four_object_from_route_temps
      to_route from_route initial_temporary_environment
      to_object_block from_object_block
      to_object_offset from_object_offset
      to_data_block from_data_block
      to_data_offset from_data_offset)))
         (temporary_environment6 := (extracted_copy_four_object_copy_temps
      to_route from_route initial_temporary_environment
      to_object_block from_object_block
      to_object_offset from_object_offset
      to_data_block from_data_block
      to_data_offset from_data_offset)).
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Ecast.
    + apply Clight.eval_Etempvar. exact Hto_object.
    + reflexivity.
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Ecast.
    + apply Clight.eval_Etempvar.
      rewrite PTree.gso; [exact Hfrom_object | discriminate].
    + reflexivity.
  - eapply extracted_unicode_data_route_executes.
    + discriminate.
    + discriminate.
    + discriminate.
    + discriminate.
    + unfold extracted_copy_four_object_alias_temps.
      repeat rewrite PTree.gso by discriminate.
      exact Hto_object.
    + unfold extracted_copy_four_object_alias_temps.
      rewrite PTree.gso by discriminate. apply PTree.gss.
    + exact Hto_route.
  - eapply extracted_unicode_data_route_executes.
    + discriminate.
    + discriminate.
    + discriminate.
    + discriminate.
    + unfold extracted_copy_four_object_to_route_temps,
        extracted_copy_four_object_alias_temps.
      destruct to_route; simpl;
        repeat rewrite PTree.gso by discriminate;
        exact Hfrom_object.
    + unfold extracted_copy_four_object_to_route_temps,
        extracted_copy_four_object_alias_temps.
      destruct to_route; simpl;
        repeat rewrite PTree.gso by discriminate;
        apply PTree.gss.
    + exact Hfrom_route.
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Ecast.
    + apply Clight.eval_Etempvar.
      destruct to_route, from_route; simpl;
        repeat rewrite PTree.gso by discriminate;
        apply PTree.gss.
    + reflexivity.
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Ecast.
    + apply Clight.eval_Etempvar.
      rewrite PTree.gso by discriminate.
      destruct to_route, from_route; simpl;
        repeat rewrite PTree.gso by discriminate;
        apply PTree.gss.
    + reflexivity.
  - exact Hcopy_execution.
Qed.

Theorem extracted_copy_four_object_executes_from_memory :
  forall pair function_entry environment temporary_environment
    memory0 memory4,
    extracted_copy_four_object_execution_precondition pair
      temporary_environment memory0 memory4 ->
    exists final_temporary_environment,
      ClightBigstep.exec_stmt function_entry extracted_action_globalenv
        environment temporary_environment memory0
        (Clight.fn_body (extracted_copy_four_object_function pair))
        Events.E0 final_temporary_environment memory4
        ClightBigstep.Out_normal.
Proof.
  intros pair. destruct pair; intros function_entry environment.
  all: intros temporary_environment memory0 memory4 Hprecondition.
  - eapply extracted_copy_four_object_1_to_2_executes.
    exact Hprecondition.
  - eapply extracted_copy_four_object_1_to_4_executes.
    exact Hprecondition.
  - eapply extracted_copy_four_object_2_to_4_executes.
    exact Hprecondition.
Qed.


Definition extracted_copy_loop_unrolled_condition
    (pair : extracted_copy_four_pair) : Clight.expr :=
  match pair with
  | CopyFour1To2 =>
      (Clight.Ebinop Cop.Olt
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._unrolled_end (Tpointer tuchar noattr)) tint)
  | CopyFour1To4 =>
      (Clight.Ebinop Cop.Olt
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._unrolled_end (Tpointer tuchar noattr)) tint)
  | CopyFour2To4 =>
      (Clight.Ebinop Cop.Olt
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tushort noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._unrolled_end (Tpointer tushort noattr)) tint)
  end.

Definition extracted_copy_loop_tail_condition
    (pair : extracted_copy_four_pair) : Clight.expr :=
  match pair with
  | CopyFour1To2 =>
      (Clight.Ebinop Cop.Olt
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._end (Tpointer tuchar noattr)) tint)
  | CopyFour1To4 =>
      (Clight.Ebinop Cop.Olt
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._end (Tpointer tuchar noattr)) tint)
  | CopyFour2To4 =>
      (Clight.Ebinop Cop.Olt
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tushort noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._end (Tpointer tushort noattr)) tint)
  end.

Definition extracted_copy_loop_unrolled_body
    (pair : extracted_copy_four_pair) : Clight.statement :=
  match pair with
  | CopyFour1To2 =>
      (unicode_copy_four_then_two_sets_body
    UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._iter
    UnicodeInplacePostStoreObservationClight._t'5 UnicodeInplacePostStoreObservationClight._t'4 UnicodeInplacePostStoreObservationClight._t'3 UnicodeInplacePostStoreObservationClight._t'2
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    tuchar tushort
    (Clight.Sset UnicodeInplacePostStoreObservationClight._iter
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Econst_int (Integers.Int.repr 4) tint)
    (Tpointer tuchar noattr)))
    (Clight.Sset UnicodeInplacePostStoreObservationClight._to
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to (Tpointer tushort noattr))
    (Clight.Econst_int (Integers.Int.repr 4) tint)
    (Tpointer tushort noattr))))
  | CopyFour1To4 =>
      (unicode_copy_four_then_two_sets_body
    UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._iter
    UnicodeInplacePostStoreObservationClight._t'5 UnicodeInplacePostStoreObservationClight._t'4 UnicodeInplacePostStoreObservationClight._t'3 UnicodeInplacePostStoreObservationClight._t'2
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    tuchar tuint
    (Clight.Sset UnicodeInplacePostStoreObservationClight._iter
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Econst_int (Integers.Int.repr 4) tint)
    (Tpointer tuchar noattr)))
    (Clight.Sset UnicodeInplacePostStoreObservationClight._to
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to (Tpointer tuint noattr))
    (Clight.Econst_int (Integers.Int.repr 4) tint)
    (Tpointer tuint noattr))))
  | CopyFour2To4 =>
      (unicode_copy_four_then_two_sets_body
    UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._iter
    UnicodeInplacePostStoreObservationClight._t'5 UnicodeInplacePostStoreObservationClight._t'4 UnicodeInplacePostStoreObservationClight._t'3 UnicodeInplacePostStoreObservationClight._t'2
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    (Integers.Int.repr 0) (Integers.Int.repr 1)
    (Integers.Int.repr 2) (Integers.Int.repr 3)
    tushort tuint
    (Clight.Sset UnicodeInplacePostStoreObservationClight._iter
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tushort noattr))
    (Clight.Econst_int (Integers.Int.repr 4) tint)
    (Tpointer tushort noattr)))
    (Clight.Sset UnicodeInplacePostStoreObservationClight._to
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to (Tpointer tuint noattr))
    (Clight.Econst_int (Integers.Int.repr 4) tint)
    (Tpointer tuint noattr))))
  end.

Definition extracted_copy_loop_tail_body
    (pair : extracted_copy_four_pair) : Clight.statement :=
  match pair with
  | CopyFour1To2 =>
      (Clight.Ssequence
    (unicode_copy_cell_body
      UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._iter UnicodeInplacePostStoreObservationClight._t'1
      tuchar tushort)
    (Clight.Ssequence
      (Clight.Sset UnicodeInplacePostStoreObservationClight._to
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to (Tpointer tushort noattr))
    (Clight.Econst_int Integers.Int.one tint)
    (Tpointer tushort noattr)))
      (Clight.Sset UnicodeInplacePostStoreObservationClight._iter
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Econst_int Integers.Int.one tint)
    (Tpointer tuchar noattr)))))
  | CopyFour1To4 =>
      (Clight.Ssequence
    (unicode_copy_cell_body
      UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._iter UnicodeInplacePostStoreObservationClight._t'1
      tuchar tuint)
    (Clight.Ssequence
      (Clight.Sset UnicodeInplacePostStoreObservationClight._to
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to (Tpointer tuint noattr))
    (Clight.Econst_int Integers.Int.one tint)
    (Tpointer tuint noattr)))
      (Clight.Sset UnicodeInplacePostStoreObservationClight._iter
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Econst_int Integers.Int.one tint)
    (Tpointer tuchar noattr)))))
  | CopyFour2To4 =>
      (Clight.Ssequence
    (unicode_copy_cell_body
      UnicodeInplacePostStoreObservationClight._to UnicodeInplacePostStoreObservationClight._iter UnicodeInplacePostStoreObservationClight._t'1
      tushort tuint)
    (Clight.Ssequence
      (Clight.Sset UnicodeInplacePostStoreObservationClight._to
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to (Tpointer tuint noattr))
    (Clight.Econst_int Integers.Int.one tint)
    (Tpointer tuint noattr)))
      (Clight.Sset UnicodeInplacePostStoreObservationClight._iter
    (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tushort noattr))
    (Clight.Econst_int Integers.Int.one tint)
    (Tpointer tushort noattr)))))
  end.

Definition extracted_copy_loop_iter_plus_four_expression
    (pair : extracted_copy_four_pair) : Clight.expr :=
  match pair with
  | CopyFour1To2 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Econst_int (Integers.Int.repr 4) tint)
    (Tpointer tuchar noattr))
  | CopyFour1To4 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Econst_int (Integers.Int.repr 4) tint)
    (Tpointer tuchar noattr))
  | CopyFour2To4 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tushort noattr))
    (Clight.Econst_int (Integers.Int.repr 4) tint)
    (Tpointer tushort noattr))
  end.

Definition extracted_copy_loop_to_plus_four_expression
    (pair : extracted_copy_four_pair) : Clight.expr :=
  match pair with
  | CopyFour1To2 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to (Tpointer tushort noattr))
    (Clight.Econst_int (Integers.Int.repr 4) tint)
    (Tpointer tushort noattr))
  | CopyFour1To4 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to (Tpointer tuint noattr))
    (Clight.Econst_int (Integers.Int.repr 4) tint)
    (Tpointer tuint noattr))
  | CopyFour2To4 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to (Tpointer tuint noattr))
    (Clight.Econst_int (Integers.Int.repr 4) tint)
    (Tpointer tuint noattr))
  end.

Definition extracted_copy_loop_iter_plus_one_expression
    (pair : extracted_copy_four_pair) : Clight.expr :=
  match pair with
  | CopyFour1To2 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Econst_int Integers.Int.one tint)
    (Tpointer tuchar noattr))
  | CopyFour1To4 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Econst_int Integers.Int.one tint)
    (Tpointer tuchar noattr))
  | CopyFour2To4 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tushort noattr))
    (Clight.Econst_int Integers.Int.one tint)
    (Tpointer tushort noattr))
  end.

Definition extracted_copy_loop_to_plus_one_expression
    (pair : extracted_copy_four_pair) : Clight.expr :=
  match pair with
  | CopyFour1To2 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to (Tpointer tushort noattr))
    (Clight.Econst_int Integers.Int.one tint)
    (Tpointer tushort noattr))
  | CopyFour1To4 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to (Tpointer tuint noattr))
    (Clight.Econst_int Integers.Int.one tint)
    (Tpointer tuint noattr))
  | CopyFour2To4 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to (Tpointer tuint noattr))
    (Clight.Econst_int Integers.Int.one tint)
    (Tpointer tuint noattr))
  end.

Definition extracted_copy_loop_four_temps
    (temporary_environment : Clight.temp_env)
    (value0 value1 value2 value3 : Integers.Int.int) : Clight.temp_env :=
  PTree.set UnicodeInplacePostStoreObservationClight._t'2 (Values.Vint value3)
    (PTree.set UnicodeInplacePostStoreObservationClight._t'3 (Values.Vint value2)
      (PTree.set UnicodeInplacePostStoreObservationClight._t'4 (Values.Vint value1)
        (PTree.set UnicodeInplacePostStoreObservationClight._t'5 (Values.Vint value0)
          temporary_environment))).

Definition extracted_copy_loop_unrolled_next_temps
    (temporary_environment : Clight.temp_env)
    (value0 value1 value2 value3 : Integers.Int.int)
    (next_iter next_to : Values.val) : Clight.temp_env :=
  PTree.set UnicodeInplacePostStoreObservationClight._to next_to
    (PTree.set UnicodeInplacePostStoreObservationClight._iter next_iter
      (extracted_copy_loop_four_temps temporary_environment
        value0 value1 value2 value3)).

Definition extracted_copy_loop_tail_cell_temps
    (temporary_environment : Clight.temp_env)
    (value : Integers.Int.int) : Clight.temp_env :=
  PTree.set UnicodeInplacePostStoreObservationClight._t'1 (Values.Vint value) temporary_environment.

Definition extracted_copy_loop_tail_to_temps
    (temporary_environment : Clight.temp_env)
    (value : Integers.Int.int) (next_to : Values.val) : Clight.temp_env :=
  PTree.set UnicodeInplacePostStoreObservationClight._to next_to
    (extracted_copy_loop_tail_cell_temps temporary_environment value).

Definition extracted_copy_loop_tail_next_temps
    (temporary_environment : Clight.temp_env)
    (value : Integers.Int.int) (next_to next_iter : Values.val) :
    Clight.temp_env :=
  PTree.set UnicodeInplacePostStoreObservationClight._iter next_iter
    (extracted_copy_loop_tail_to_temps temporary_environment value next_to).

Definition extracted_copy_loop_four_iteration_precondition
    (pair : extracted_copy_four_pair)
    (temporary_environment : Clight.temp_env)
    (memory0 memory1 memory2 memory3 memory4 : Memory.Mem.mem)
    (source_base_block destination_base_block : Values.block)
    (source_base_offset destination_base_offset : Integers.ptrofs)
    (value0 value1 value2 value3 : Integers.Int.int) : Prop :=
  temporary_environment ! UnicodeInplacePostStoreObservationClight._iter =
    Some (Values.Vptr source_base_block source_base_offset) /\
  temporary_environment ! UnicodeInplacePostStoreObservationClight._to =
    Some (Values.Vptr destination_base_block destination_base_offset) /\
  Memory.Mem.load (extracted_copy_four_source_chunk pair) memory0
    source_base_block
    (Integers.Ptrofs.unsigned
      (unicode_indexed_offset extracted_action_globalenv
        (extracted_copy_four_source_type pair)
        source_base_offset (Integers.Int.repr 0))) =
    Some (Values.Vint value0) /\
  Memory.Mem.store (extracted_copy_four_destination_chunk pair) memory0
    destination_base_block
    (Integers.Ptrofs.unsigned
      (unicode_indexed_offset extracted_action_globalenv
        (extracted_copy_four_destination_type pair)
        destination_base_offset (Integers.Int.repr 0)))
    (extracted_copy_four_stored_value pair value0) = Some memory1 /\
  Memory.Mem.load (extracted_copy_four_source_chunk pair) memory1
    source_base_block
    (Integers.Ptrofs.unsigned
      (unicode_indexed_offset extracted_action_globalenv
        (extracted_copy_four_source_type pair)
        source_base_offset (Integers.Int.repr 1))) =
    Some (Values.Vint value1) /\
  Memory.Mem.store (extracted_copy_four_destination_chunk pair) memory1
    destination_base_block
    (Integers.Ptrofs.unsigned
      (unicode_indexed_offset extracted_action_globalenv
        (extracted_copy_four_destination_type pair)
        destination_base_offset (Integers.Int.repr 1)))
    (extracted_copy_four_stored_value pair value1) = Some memory2 /\
  Memory.Mem.load (extracted_copy_four_source_chunk pair) memory2
    source_base_block
    (Integers.Ptrofs.unsigned
      (unicode_indexed_offset extracted_action_globalenv
        (extracted_copy_four_source_type pair)
        source_base_offset (Integers.Int.repr 2))) =
    Some (Values.Vint value2) /\
  Memory.Mem.store (extracted_copy_four_destination_chunk pair) memory2
    destination_base_block
    (Integers.Ptrofs.unsigned
      (unicode_indexed_offset extracted_action_globalenv
        (extracted_copy_four_destination_type pair)
        destination_base_offset (Integers.Int.repr 2)))
    (extracted_copy_four_stored_value pair value2) = Some memory3 /\
  Memory.Mem.load (extracted_copy_four_source_chunk pair) memory3
    source_base_block
    (Integers.Ptrofs.unsigned
      (unicode_indexed_offset extracted_action_globalenv
        (extracted_copy_four_source_type pair)
        source_base_offset (Integers.Int.repr 3))) =
    Some (Values.Vint value3) /\
  Memory.Mem.store (extracted_copy_four_destination_chunk pair) memory3
    destination_base_block
    (Integers.Ptrofs.unsigned
      (unicode_indexed_offset extracted_action_globalenv
        (extracted_copy_four_destination_type pair)
        destination_base_offset (Integers.Int.repr 3)))
    (extracted_copy_four_stored_value pair value3) = Some memory4.

Definition extracted_copy_loop_tail_iteration_precondition
    (pair : extracted_copy_four_pair)
    (temporary_environment : Clight.temp_env)
    (memory0 memory1 : Memory.Mem.mem)
    (source_block destination_block : Values.block)
    (source_offset destination_offset : Integers.ptrofs)
    (value : Integers.Int.int) : Prop :=
  temporary_environment ! UnicodeInplacePostStoreObservationClight._iter =
    Some (Values.Vptr source_block source_offset) /\
  temporary_environment ! UnicodeInplacePostStoreObservationClight._to =
    Some (Values.Vptr destination_block destination_offset) /\
  Memory.Mem.load (extracted_copy_four_source_chunk pair) memory0
    source_block (Integers.Ptrofs.unsigned source_offset) =
    Some (Values.Vint value) /\
  Memory.Mem.store (extracted_copy_four_destination_chunk pair) memory0
    destination_block (Integers.Ptrofs.unsigned destination_offset)
    (extracted_copy_four_stored_value pair value) = Some memory1.

Theorem extracted_copy_loop_unrolled_body_executes :
  forall pair function_entry environment temporary_environment
    memory0 memory1 memory2 memory3 memory4
    source_base_block destination_base_block
    source_base_offset destination_base_offset
    value0 value1 value2 value3 next_iter next_to,
    extracted_copy_loop_four_iteration_precondition pair
      temporary_environment memory0 memory1 memory2 memory3 memory4
      source_base_block destination_base_block
      source_base_offset destination_base_offset
      value0 value1 value2 value3 ->
    Clight.eval_expr extracted_action_globalenv environment
      (extracted_copy_loop_four_temps temporary_environment
        value0 value1 value2 value3)
      memory4 (extracted_copy_loop_iter_plus_four_expression pair)
      next_iter ->
    Clight.eval_expr extracted_action_globalenv environment
      (PTree.set UnicodeInplacePostStoreObservationClight._iter next_iter
        (extracted_copy_loop_four_temps temporary_environment
          value0 value1 value2 value3))
      memory4 (extracted_copy_loop_to_plus_four_expression pair) next_to ->
    ClightBigstep.exec_stmt function_entry extracted_action_globalenv
      environment temporary_environment memory0
      (extracted_copy_loop_unrolled_body pair) Events.E0
      (extracted_copy_loop_unrolled_next_temps temporary_environment
        value0 value1 value2 value3 next_iter next_to)
      memory4 ClightBigstep.Out_normal.
Proof.
  intros pair. destruct pair; intros function_entry environment.
  all: intros temporary_environment memory0 memory1 memory2 memory3 memory4.
  all: intros source_base_block destination_base_block.
  all: intros source_base_offset destination_base_offset.
  all: intros value0 value1 value2 value3 next_iter next_to.
  all: intros Hiteration Hiter_advance Hto_advance.
  - unfold extracted_copy_loop_four_iteration_precondition in Hiteration.
    simpl in Hiteration.
    destruct Hiteration as
      (Hiter_bound & Hto_bound &
       Hload0 & Hstore0 & Hload1 & Hstore1 &
       Hload2 & Hstore2 & Hload3 & Hstore3).
    unfold extracted_copy_loop_unrolled_body,
      extracted_copy_loop_iter_plus_four_expression,
      extracted_copy_loop_to_plus_four_expression,
      extracted_copy_loop_four_temps,
      extracted_copy_loop_unrolled_next_temps in *.
    simpl in *.
    eapply unicode_copy_four_then_two_sets_executes.
    + eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint8unsigned)
           (destination_chunk := AST.Mint16unsigned)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value0)
           (stored := Values.Vint (Integers.Int.zero_ext 16 value0))
           (final_memory := memory1).
      * discriminate.
      * exact Hiter_bound.
      * exact Hto_bound.
      * reflexivity.
      * reflexivity.
      * exact Hload0.
      * reflexivity.
      * exact Hstore0.
    + eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint8unsigned)
           (destination_chunk := AST.Mint16unsigned)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value1)
           (stored := Values.Vint (Integers.Int.zero_ext 16 value1))
           (final_memory := memory2).
      * discriminate.
      * repeat rewrite PTree.gso by discriminate; exact Hiter_bound.
      * repeat rewrite PTree.gso by discriminate; exact Hto_bound.
      * reflexivity.
      * reflexivity.
      * exact Hload1.
      * reflexivity.
      * exact Hstore1.
    + eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint8unsigned)
           (destination_chunk := AST.Mint16unsigned)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value2)
           (stored := Values.Vint (Integers.Int.zero_ext 16 value2))
           (final_memory := memory3).
      * discriminate.
      * repeat rewrite PTree.gso by discriminate; exact Hiter_bound.
      * repeat rewrite PTree.gso by discriminate; exact Hto_bound.
      * reflexivity.
      * reflexivity.
      * exact Hload2.
      * reflexivity.
      * exact Hstore2.
    + eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint8unsigned)
           (destination_chunk := AST.Mint16unsigned)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value3)
           (stored := Values.Vint (Integers.Int.zero_ext 16 value3))
           (final_memory := memory4).
      * discriminate.
      * repeat rewrite PTree.gso by discriminate; exact Hiter_bound.
      * repeat rewrite PTree.gso by discriminate; exact Hto_bound.
      * reflexivity.
      * reflexivity.
      * exact Hload3.
      * reflexivity.
      * exact Hstore3.
    + apply ClightBigstep.exec_Sset. exact Hiter_advance.
    + apply ClightBigstep.exec_Sset. exact Hto_advance.
  - unfold extracted_copy_loop_four_iteration_precondition in Hiteration.
    simpl in Hiteration.
    destruct Hiteration as
      (Hiter_bound & Hto_bound &
       Hload0 & Hstore0 & Hload1 & Hstore1 &
       Hload2 & Hstore2 & Hload3 & Hstore3).
    unfold extracted_copy_loop_unrolled_body,
      extracted_copy_loop_iter_plus_four_expression,
      extracted_copy_loop_to_plus_four_expression,
      extracted_copy_loop_four_temps,
      extracted_copy_loop_unrolled_next_temps in *.
    simpl in *.
    eapply unicode_copy_four_then_two_sets_executes.
    + eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint8unsigned)
           (destination_chunk := AST.Mint32)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value0)
           (stored := Values.Vint value0)
           (final_memory := memory1).
      * discriminate.
      * exact Hiter_bound.
      * exact Hto_bound.
      * reflexivity.
      * reflexivity.
      * exact Hload0.
      * reflexivity.
      * exact Hstore0.
    + eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint8unsigned)
           (destination_chunk := AST.Mint32)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value1)
           (stored := Values.Vint value1)
           (final_memory := memory2).
      * discriminate.
      * repeat rewrite PTree.gso by discriminate; exact Hiter_bound.
      * repeat rewrite PTree.gso by discriminate; exact Hto_bound.
      * reflexivity.
      * reflexivity.
      * exact Hload1.
      * reflexivity.
      * exact Hstore1.
    + eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint8unsigned)
           (destination_chunk := AST.Mint32)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value2)
           (stored := Values.Vint value2)
           (final_memory := memory3).
      * discriminate.
      * repeat rewrite PTree.gso by discriminate; exact Hiter_bound.
      * repeat rewrite PTree.gso by discriminate; exact Hto_bound.
      * reflexivity.
      * reflexivity.
      * exact Hload2.
      * reflexivity.
      * exact Hstore2.
    + eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint8unsigned)
           (destination_chunk := AST.Mint32)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value3)
           (stored := Values.Vint value3)
           (final_memory := memory4).
      * discriminate.
      * repeat rewrite PTree.gso by discriminate; exact Hiter_bound.
      * repeat rewrite PTree.gso by discriminate; exact Hto_bound.
      * reflexivity.
      * reflexivity.
      * exact Hload3.
      * reflexivity.
      * exact Hstore3.
    + apply ClightBigstep.exec_Sset. exact Hiter_advance.
    + apply ClightBigstep.exec_Sset. exact Hto_advance.
  - unfold extracted_copy_loop_four_iteration_precondition in Hiteration.
    simpl in Hiteration.
    destruct Hiteration as
      (Hiter_bound & Hto_bound &
       Hload0 & Hstore0 & Hload1 & Hstore1 &
       Hload2 & Hstore2 & Hload3 & Hstore3).
    unfold extracted_copy_loop_unrolled_body,
      extracted_copy_loop_iter_plus_four_expression,
      extracted_copy_loop_to_plus_four_expression,
      extracted_copy_loop_four_temps,
      extracted_copy_loop_unrolled_next_temps in *.
    simpl in *.
    eapply unicode_copy_four_then_two_sets_executes.
    + eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint16unsigned)
           (destination_chunk := AST.Mint32)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value0)
           (stored := Values.Vint value0)
           (final_memory := memory1).
      * discriminate.
      * exact Hiter_bound.
      * exact Hto_bound.
      * reflexivity.
      * reflexivity.
      * exact Hload0.
      * reflexivity.
      * exact Hstore0.
    + eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint16unsigned)
           (destination_chunk := AST.Mint32)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value1)
           (stored := Values.Vint value1)
           (final_memory := memory2).
      * discriminate.
      * repeat rewrite PTree.gso by discriminate; exact Hiter_bound.
      * repeat rewrite PTree.gso by discriminate; exact Hto_bound.
      * reflexivity.
      * reflexivity.
      * exact Hload1.
      * reflexivity.
      * exact Hstore1.
    + eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint16unsigned)
           (destination_chunk := AST.Mint32)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value2)
           (stored := Values.Vint value2)
           (final_memory := memory3).
      * discriminate.
      * repeat rewrite PTree.gso by discriminate; exact Hiter_bound.
      * repeat rewrite PTree.gso by discriminate; exact Hto_bound.
      * reflexivity.
      * reflexivity.
      * exact Hload2.
      * reflexivity.
      * exact Hstore2.
    + eapply unicode_copy_indexed_cell_executes_load_cast_store
      with (source_chunk := AST.Mint16unsigned)
           (destination_chunk := AST.Mint32)
           (source_base_block := source_base_block)
           (destination_base_block := destination_base_block)
           (source_base_offset := source_base_offset)
           (destination_base_offset := destination_base_offset)
           (loaded := Values.Vint value3)
           (stored := Values.Vint value3)
           (final_memory := memory4).
      * discriminate.
      * repeat rewrite PTree.gso by discriminate; exact Hiter_bound.
      * repeat rewrite PTree.gso by discriminate; exact Hto_bound.
      * reflexivity.
      * reflexivity.
      * exact Hload3.
      * reflexivity.
      * exact Hstore3.
    + apply ClightBigstep.exec_Sset. exact Hiter_advance.
    + apply ClightBigstep.exec_Sset. exact Hto_advance.
Qed.

Theorem extracted_copy_loop_tail_body_executes :
  forall pair function_entry environment temporary_environment
    memory0 memory1 source_block destination_block
    source_offset destination_offset value next_to next_iter,
    extracted_copy_loop_tail_iteration_precondition pair
      temporary_environment memory0 memory1 source_block destination_block
      source_offset destination_offset value ->
    Clight.eval_expr extracted_action_globalenv environment
      (extracted_copy_loop_tail_cell_temps temporary_environment value)
      memory1 (extracted_copy_loop_to_plus_one_expression pair) next_to ->
    Clight.eval_expr extracted_action_globalenv environment
      (extracted_copy_loop_tail_to_temps temporary_environment value next_to)
      memory1 (extracted_copy_loop_iter_plus_one_expression pair) next_iter ->
    ClightBigstep.exec_stmt function_entry extracted_action_globalenv
      environment temporary_environment memory0
      (extracted_copy_loop_tail_body pair) Events.E0
      (extracted_copy_loop_tail_next_temps temporary_environment
        value next_to next_iter)
      memory1 ClightBigstep.Out_normal.
Proof.
  intros pair. destruct pair; intros function_entry environment.
  all: intros temporary_environment memory0 memory1.
  all: intros source_block destination_block source_offset destination_offset.
  all: intros value next_to next_iter.
  all: intros Hiteration Hto_advance Hiter_advance.
  - unfold extracted_copy_loop_tail_iteration_precondition
      in Hiteration.
    simpl in Hiteration.
    destruct Hiteration as
      (Hiter_bound & Hto_bound & Hload & Hstore).
    unfold extracted_copy_loop_tail_body,
      extracted_copy_loop_to_plus_one_expression,
      extracted_copy_loop_iter_plus_one_expression,
      extracted_copy_loop_tail_cell_temps,
      extracted_copy_loop_tail_to_temps,
      extracted_copy_loop_tail_next_temps in *.
    simpl in *.
    eapply ClightBigstep.exec_Sseq_1
      with (t1 := Events.E0) (t2 := Events.E0)
           (le1 := PTree.set UnicodeInplacePostStoreObservationClight._t'1 (Values.Vint value)
             temporary_environment)
           (m1 := memory1).
    + eapply unicode_copy_cell_executes_load_cast_store
        with (source_chunk := AST.Mint8unsigned)
             (destination_chunk := AST.Mint16unsigned)
             (source_block := source_block)
             (destination_block := destination_block)
             (source_offset := source_offset)
             (destination_offset := destination_offset)
             (loaded := Values.Vint value)
             (stored := Values.Vint (Integers.Int.zero_ext 16 value))
             (final_memory := memory1).
      * discriminate.
      * exact Hiter_bound.
      * exact Hto_bound.
      * reflexivity.
      * reflexivity.
      * exact Hload.
      * reflexivity.
      * exact Hstore.
    + eapply ClightBigstep.exec_Sseq_1
        with (t1 := Events.E0) (t2 := Events.E0)
             (le1 := PTree.set UnicodeInplacePostStoreObservationClight._to next_to
               (PTree.set UnicodeInplacePostStoreObservationClight._t'1 (Values.Vint value)
                 temporary_environment))
             (m1 := memory1).
      * apply ClightBigstep.exec_Sset. exact Hto_advance.
      * apply ClightBigstep.exec_Sset. exact Hiter_advance.
  - unfold extracted_copy_loop_tail_iteration_precondition
      in Hiteration.
    simpl in Hiteration.
    destruct Hiteration as
      (Hiter_bound & Hto_bound & Hload & Hstore).
    unfold extracted_copy_loop_tail_body,
      extracted_copy_loop_to_plus_one_expression,
      extracted_copy_loop_iter_plus_one_expression,
      extracted_copy_loop_tail_cell_temps,
      extracted_copy_loop_tail_to_temps,
      extracted_copy_loop_tail_next_temps in *.
    simpl in *.
    eapply ClightBigstep.exec_Sseq_1
      with (t1 := Events.E0) (t2 := Events.E0)
           (le1 := PTree.set UnicodeInplacePostStoreObservationClight._t'1 (Values.Vint value)
             temporary_environment)
           (m1 := memory1).
    + eapply unicode_copy_cell_executes_load_cast_store
        with (source_chunk := AST.Mint8unsigned)
             (destination_chunk := AST.Mint32)
             (source_block := source_block)
             (destination_block := destination_block)
             (source_offset := source_offset)
             (destination_offset := destination_offset)
             (loaded := Values.Vint value)
             (stored := Values.Vint value)
             (final_memory := memory1).
      * discriminate.
      * exact Hiter_bound.
      * exact Hto_bound.
      * reflexivity.
      * reflexivity.
      * exact Hload.
      * reflexivity.
      * exact Hstore.
    + eapply ClightBigstep.exec_Sseq_1
        with (t1 := Events.E0) (t2 := Events.E0)
             (le1 := PTree.set UnicodeInplacePostStoreObservationClight._to next_to
               (PTree.set UnicodeInplacePostStoreObservationClight._t'1 (Values.Vint value)
                 temporary_environment))
             (m1 := memory1).
      * apply ClightBigstep.exec_Sset. exact Hto_advance.
      * apply ClightBigstep.exec_Sset. exact Hiter_advance.
  - unfold extracted_copy_loop_tail_iteration_precondition
      in Hiteration.
    simpl in Hiteration.
    destruct Hiteration as
      (Hiter_bound & Hto_bound & Hload & Hstore).
    unfold extracted_copy_loop_tail_body,
      extracted_copy_loop_to_plus_one_expression,
      extracted_copy_loop_iter_plus_one_expression,
      extracted_copy_loop_tail_cell_temps,
      extracted_copy_loop_tail_to_temps,
      extracted_copy_loop_tail_next_temps in *.
    simpl in *.
    eapply ClightBigstep.exec_Sseq_1
      with (t1 := Events.E0) (t2 := Events.E0)
           (le1 := PTree.set UnicodeInplacePostStoreObservationClight._t'1 (Values.Vint value)
             temporary_environment)
           (m1 := memory1).
    + eapply unicode_copy_cell_executes_load_cast_store
        with (source_chunk := AST.Mint16unsigned)
             (destination_chunk := AST.Mint32)
             (source_block := source_block)
             (destination_block := destination_block)
             (source_offset := source_offset)
             (destination_offset := destination_offset)
             (loaded := Values.Vint value)
             (stored := Values.Vint value)
             (final_memory := memory1).
      * discriminate.
      * exact Hiter_bound.
      * exact Hto_bound.
      * reflexivity.
      * reflexivity.
      * exact Hload.
      * reflexivity.
      * exact Hstore.
    + eapply ClightBigstep.exec_Sseq_1
        with (t1 := Events.E0) (t2 := Events.E0)
             (le1 := PTree.set UnicodeInplacePostStoreObservationClight._to next_to
               (PTree.set UnicodeInplacePostStoreObservationClight._t'1 (Values.Vint value)
                 temporary_environment))
             (m1 := memory1).
      * apply ClightBigstep.exec_Sset. exact Hto_advance.
      * apply ClightBigstep.exec_Sset. exact Hiter_advance.
Qed.

Inductive extracted_copy_loop_unrolled_memory_trace
    (pair : extracted_copy_four_pair) (environment : Clight.env) :
    Clight.temp_env -> Memory.Mem.mem ->
    Clight.temp_env -> Memory.Mem.mem -> Prop :=
  | ExtractedCopyLoopUnrolledStop :
      forall temporary_environment memory condition_value,
        Clight.eval_expr extracted_action_globalenv environment
          temporary_environment memory
          (extracted_copy_loop_unrolled_condition pair) condition_value ->
        Cop.bool_val condition_value
          (Clight.typeof (extracted_copy_loop_unrolled_condition pair))
          memory = Some false ->
        extracted_copy_loop_unrolled_memory_trace pair environment
          temporary_environment memory temporary_environment memory
  | ExtractedCopyLoopUnrolledStep :
      forall temporary_environment memory0 condition_value
        source_base_block destination_base_block
        source_base_offset destination_base_offset
        value0 value1 value2 value3 memory1 memory2 memory3 memory4
        next_iter next_to final_temporary_environment final_memory,
        Clight.eval_expr extracted_action_globalenv environment
          temporary_environment memory0
          (extracted_copy_loop_unrolled_condition pair) condition_value ->
        Cop.bool_val condition_value
          (Clight.typeof (extracted_copy_loop_unrolled_condition pair))
          memory0 = Some true ->
        extracted_copy_loop_four_iteration_precondition pair
          temporary_environment memory0 memory1 memory2 memory3 memory4
          source_base_block destination_base_block
          source_base_offset destination_base_offset
          value0 value1 value2 value3 ->
        Clight.eval_expr extracted_action_globalenv environment
          (extracted_copy_loop_four_temps temporary_environment
            value0 value1 value2 value3)
          memory4 (extracted_copy_loop_iter_plus_four_expression pair)
          next_iter ->
        Clight.eval_expr extracted_action_globalenv environment
          (PTree.set UnicodeInplacePostStoreObservationClight._iter next_iter
            (extracted_copy_loop_four_temps temporary_environment
              value0 value1 value2 value3))
          memory4 (extracted_copy_loop_to_plus_four_expression pair)
          next_to ->
        extracted_copy_loop_unrolled_memory_trace pair environment
          (extracted_copy_loop_unrolled_next_temps temporary_environment
            value0 value1 value2 value3 next_iter next_to)
          memory4 final_temporary_environment final_memory ->
        extracted_copy_loop_unrolled_memory_trace pair environment
          temporary_environment memory0
          final_temporary_environment final_memory.

Theorem extracted_copy_loop_unrolled_trace_is_clight :
  forall pair function_entry environment temporary_environment memory
    final_temporary_environment final_memory,
    extracted_copy_loop_unrolled_memory_trace pair environment
      temporary_environment memory final_temporary_environment final_memory ->
    unicode_while_execution_trace function_entry extracted_action_globalenv
      environment (extracted_copy_loop_unrolled_condition pair)
      (extracted_copy_loop_unrolled_body pair)
      temporary_environment memory final_temporary_environment final_memory.
Proof.
  intros pair function_entry environment temporary_environment memory.
  intros final_temporary_environment final_memory Htrace.
  induction Htrace.
  - apply UnicodeWhileTraceStop with (condition_value := condition_value);
      assumption.
  - eapply UnicodeWhileTraceStep with
      (condition_value := condition_value)
      (temporary_environment1 :=
        extracted_copy_loop_unrolled_next_temps temporary_environment
          value0 value1 value2 value3 next_iter next_to)
      (memory1 := memory4).
    + exact H.
    + exact H0.
    + eapply extracted_copy_loop_unrolled_body_executes; eassumption.
    + exact IHHtrace.
Qed.

Inductive extracted_copy_loop_tail_memory_trace
    (pair : extracted_copy_four_pair) (environment : Clight.env) :
    Clight.temp_env -> Memory.Mem.mem ->
    Clight.temp_env -> Memory.Mem.mem -> Prop :=
  | ExtractedCopyLoopTailStop :
      forall temporary_environment memory condition_value,
        Clight.eval_expr extracted_action_globalenv environment
          temporary_environment memory
          (extracted_copy_loop_tail_condition pair) condition_value ->
        Cop.bool_val condition_value
          (Clight.typeof (extracted_copy_loop_tail_condition pair))
          memory = Some false ->
        extracted_copy_loop_tail_memory_trace pair environment
          temporary_environment memory temporary_environment memory
  | ExtractedCopyLoopTailStep :
      forall temporary_environment memory0 condition_value
        source_block destination_block source_offset destination_offset
        value memory1 next_to next_iter
        final_temporary_environment final_memory,
        Clight.eval_expr extracted_action_globalenv environment
          temporary_environment memory0
          (extracted_copy_loop_tail_condition pair) condition_value ->
        Cop.bool_val condition_value
          (Clight.typeof (extracted_copy_loop_tail_condition pair))
          memory0 = Some true ->
        extracted_copy_loop_tail_iteration_precondition pair
          temporary_environment memory0 memory1 source_block destination_block
          source_offset destination_offset value ->
        Clight.eval_expr extracted_action_globalenv environment
          (extracted_copy_loop_tail_cell_temps temporary_environment value)
          memory1 (extracted_copy_loop_to_plus_one_expression pair) next_to ->
        Clight.eval_expr extracted_action_globalenv environment
          (extracted_copy_loop_tail_to_temps temporary_environment value next_to)
          memory1 (extracted_copy_loop_iter_plus_one_expression pair)
          next_iter ->
        extracted_copy_loop_tail_memory_trace pair environment
          (extracted_copy_loop_tail_next_temps temporary_environment
            value next_to next_iter)
          memory1 final_temporary_environment final_memory ->
        extracted_copy_loop_tail_memory_trace pair environment
          temporary_environment memory0
          final_temporary_environment final_memory.

Theorem extracted_copy_loop_tail_trace_is_clight :
  forall pair function_entry environment temporary_environment memory
    final_temporary_environment final_memory,
    extracted_copy_loop_tail_memory_trace pair environment
      temporary_environment memory final_temporary_environment final_memory ->
    unicode_while_execution_trace function_entry extracted_action_globalenv
      environment (extracted_copy_loop_tail_condition pair)
      (extracted_copy_loop_tail_body pair)
      temporary_environment memory final_temporary_environment final_memory.
Proof.
  intros pair function_entry environment temporary_environment memory.
  intros final_temporary_environment final_memory Htrace.
  induction Htrace.
  - apply UnicodeWhileTraceStop with (condition_value := condition_value);
      assumption.
  - eapply UnicodeWhileTraceStep with
      (condition_value := condition_value)
      (temporary_environment1 :=
        extracted_copy_loop_tail_next_temps temporary_environment
          value next_to next_iter)
      (memory1 := memory1).
    + exact H.
    + exact H0.
    + eapply extracted_copy_loop_tail_body_executes; eassumption.
    + exact IHHtrace.
Qed.



Definition extracted_copy_loop_set_to_expression
    (pair : extracted_copy_four_pair) : Clight.expr :=
  match pair with
  | CopyFour1To2 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Ecast (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_data (Tpointer tvoid noattr))
      (Tpointer tushort noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_start tulong)
    (Tpointer tushort noattr))
  | CopyFour1To4 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Ecast (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_data (Tpointer tvoid noattr))
      (Tpointer tuint noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_start tulong)
    (Tpointer tuint noattr))
  | CopyFour2To4 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Ecast (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_data (Tpointer tvoid noattr))
      (Tpointer tuint noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_start tulong)
    (Tpointer tuint noattr))
  end.
Definition extracted_copy_loop_set_iter_expression
    (pair : extracted_copy_four_pair) : Clight.expr :=
  match pair with
  | CopyFour1To2 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Ecast (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_data (Tpointer tvoid noattr))
      (Tpointer tuchar noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_start tulong)
    (Tpointer tuchar noattr))
  | CopyFour1To4 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Ecast (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_data (Tpointer tvoid noattr))
      (Tpointer tuchar noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_start tulong)
    (Tpointer tuchar noattr))
  | CopyFour2To4 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Ecast (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_data (Tpointer tvoid noattr))
      (Tpointer tushort noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_start tulong)
    (Tpointer tushort noattr))
  end.
Definition extracted_copy_loop_set_end_expression
    (pair : extracted_copy_four_pair) : Clight.expr :=
  match pair with
  | CopyFour1To2 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._how_many tulong)
    (Tpointer tuchar noattr))
  | CopyFour1To4 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._how_many tulong)
    (Tpointer tuchar noattr))
  | CopyFour2To4 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tushort noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._how_many tulong)
    (Tpointer tushort noattr))
  end.
Definition extracted_copy_loop_unrolled_count_expression
    (pair : extracted_copy_four_pair) : Clight.expr :=
  match pair with
  | CopyFour1To2 =>
      (Clight.Ebinop Cop.Osub
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._how_many tulong)
    (Clight.Ebinop Cop.Omod
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._how_many tulong)
      (Clight.Econst_long (Integers.Int64.repr 4) tulong)
      tulong) tulong)
  | CopyFour1To4 =>
      (Clight.Ebinop Cop.Osub
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._how_many tulong)
    (Clight.Ebinop Cop.Omod
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._how_many tulong)
      (Clight.Econst_long (Integers.Int64.repr 4) tulong)
      tulong) tulong)
  | CopyFour2To4 =>
      (Clight.Ebinop Cop.Osub
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._how_many tulong)
    (Clight.Ebinop Cop.Omod
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._how_many tulong)
      (Clight.Econst_long (Integers.Int64.repr 4) tulong)
      tulong) tulong)
  end.
Definition extracted_copy_loop_set_unrolled_end_expression
    (pair : extracted_copy_four_pair) : Clight.expr :=
  match pair with
  | CopyFour1To2 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._unrolled_count tulong)
    (Tpointer tuchar noattr))
  | CopyFour1To4 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tuchar noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._unrolled_count tulong)
    (Tpointer tuchar noattr))
  | CopyFour2To4 =>
      (Clight.Ebinop Cop.Oadd
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._iter (Tpointer tushort noattr))
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._unrolled_count tulong)
    (Tpointer tushort noattr))
  end.

Definition extracted_copy_loop_alias_temps
    (temporary_environment : Clight.temp_env)
    (to_object_block from_object_block : Values.block)
    (to_object_offset from_object_offset : Integers.ptrofs) : Clight.temp_env :=
  PTree.set UnicodeInplacePostStoreObservationClight._from_ascii
    (Values.Vptr from_object_block from_object_offset)
    (PTree.set UnicodeInplacePostStoreObservationClight._to_ascii
      (Values.Vptr to_object_block to_object_offset) temporary_environment).

Definition extracted_copy_loop_to_route_temps
    (to_route : unicode_data_route) (temporary_environment : Clight.temp_env)
    (to_object_block from_object_block : Values.block)
    (to_object_offset from_object_offset : Integers.ptrofs)
    (to_data_block : Values.block) (to_data_offset : Integers.ptrofs) :
    Clight.temp_env :=
  unicode_data_route_final_temps to_route UnicodeInplacePostStoreObservationClight._t'8 UnicodeInplacePostStoreObservationClight._t'9
    UnicodeInplacePostStoreObservationClight._to_data (Values.Vptr to_data_block to_data_offset)
    (extracted_copy_loop_alias_temps temporary_environment
      to_object_block from_object_block to_object_offset from_object_offset).

Definition extracted_copy_loop_from_route_temps
    (to_route from_route : unicode_data_route)
    (temporary_environment : Clight.temp_env)
    (to_object_block from_object_block : Values.block)
    (to_object_offset from_object_offset : Integers.ptrofs)
    (to_data_block from_data_block : Values.block)
    (to_data_offset from_data_offset : Integers.ptrofs) : Clight.temp_env :=
  unicode_data_route_final_temps from_route UnicodeInplacePostStoreObservationClight._t'6 UnicodeInplacePostStoreObservationClight._t'7
    UnicodeInplacePostStoreObservationClight._from_data (Values.Vptr from_data_block from_data_offset)
    (extracted_copy_loop_to_route_temps to_route temporary_environment
      to_object_block from_object_block to_object_offset from_object_offset
      to_data_block to_data_offset).

Definition extracted_copy_loop_to_temps
    (to_route from_route : unicode_data_route)
    (temporary_environment : Clight.temp_env)
    (to_object_block from_object_block : Values.block)
    (to_object_offset from_object_offset : Integers.ptrofs)
    (to_data_block from_data_block : Values.block)
    (to_data_offset from_data_offset : Integers.ptrofs)
    (to_pointer : Values.val) : Clight.temp_env :=
  PTree.set UnicodeInplacePostStoreObservationClight._to to_pointer
    (extracted_copy_loop_from_route_temps to_route from_route
      temporary_environment to_object_block from_object_block
      to_object_offset from_object_offset to_data_block from_data_block
      to_data_offset from_data_offset).

Definition extracted_copy_loop_iter_temps
    (to_route from_route : unicode_data_route)
    (temporary_environment : Clight.temp_env)
    (to_object_block from_object_block : Values.block)
    (to_object_offset from_object_offset : Integers.ptrofs)
    (to_data_block from_data_block : Values.block)
    (to_data_offset from_data_offset : Integers.ptrofs)
    (to_pointer iter_pointer : Values.val) : Clight.temp_env :=
  PTree.set UnicodeInplacePostStoreObservationClight._iter iter_pointer
    (extracted_copy_loop_to_temps to_route from_route temporary_environment
      to_object_block from_object_block to_object_offset from_object_offset
      to_data_block from_data_block to_data_offset from_data_offset to_pointer).

Definition extracted_copy_loop_end_temps
    (to_route from_route : unicode_data_route)
    (temporary_environment : Clight.temp_env)
    (to_object_block from_object_block : Values.block)
    (to_object_offset from_object_offset : Integers.ptrofs)
    (to_data_block from_data_block : Values.block)
    (to_data_offset from_data_offset : Integers.ptrofs)
    (to_pointer iter_pointer end_pointer : Values.val) : Clight.temp_env :=
  PTree.set UnicodeInplacePostStoreObservationClight._end end_pointer
    (extracted_copy_loop_iter_temps to_route from_route temporary_environment
      to_object_block from_object_block to_object_offset from_object_offset
      to_data_block from_data_block to_data_offset from_data_offset
      to_pointer iter_pointer).

Definition extracted_copy_loop_unrolled_count_temps
    (to_route from_route : unicode_data_route)
    (temporary_environment : Clight.temp_env)
    (to_object_block from_object_block : Values.block)
    (to_object_offset from_object_offset : Integers.ptrofs)
    (to_data_block from_data_block : Values.block)
    (to_data_offset from_data_offset : Integers.ptrofs)
    (to_pointer iter_pointer end_pointer unrolled_count_value : Values.val) :
    Clight.temp_env :=
  PTree.set UnicodeInplacePostStoreObservationClight._unrolled_count unrolled_count_value
    (extracted_copy_loop_end_temps to_route from_route temporary_environment
      to_object_block from_object_block to_object_offset from_object_offset
      to_data_block from_data_block to_data_offset from_data_offset
      to_pointer iter_pointer end_pointer).

Definition extracted_copy_loop_ready_temps
    (to_route from_route : unicode_data_route)
    (temporary_environment : Clight.temp_env)
    (to_object_block from_object_block : Values.block)
    (to_object_offset from_object_offset : Integers.ptrofs)
    (to_data_block from_data_block : Values.block)
    (to_data_offset from_data_offset : Integers.ptrofs)
    (to_pointer iter_pointer end_pointer unrolled_count_value
      unrolled_end_pointer : Values.val) : Clight.temp_env :=
  PTree.set UnicodeInplacePostStoreObservationClight._unrolled_end unrolled_end_pointer
    (extracted_copy_loop_unrolled_count_temps to_route from_route
      temporary_environment to_object_block from_object_block
      to_object_offset from_object_offset to_data_block from_data_block
      to_data_offset from_data_offset to_pointer iter_pointer end_pointer
      unrolled_count_value).

Definition extracted_copy_loop_object_execution_precondition
    (pair : extracted_copy_four_pair) (environment : Clight.env)
    (temporary_environment : Clight.temp_env)
    (memory0 memory2 : Memory.Mem.mem) : Prop :=
  exists (to_route from_route : unicode_data_route)
    (to_object_block from_object_block to_data_block from_data_block :
      Values.block)
    (to_object_offset from_object_offset to_data_offset from_data_offset :
      Integers.ptrofs)
    (to_state_word from_state_word : Integers.Int.int)
    (to_pointer iter_pointer end_pointer unrolled_count_value
      unrolled_end_pointer : Values.val)
    (middle_temporary_environment final_temporary_environment :
      Clight.temp_env) (memory1 : Memory.Mem.mem),
    temporary_environment ! UnicodeInplacePostStoreObservationClight._to_object =
      Some (Values.Vptr to_object_block to_object_offset) /\
    temporary_environment ! UnicodeInplacePostStoreObservationClight._from_object =
      Some (Values.Vptr from_object_block from_object_offset) /\
    extracted_unicode_object_route_memory_precondition to_route memory0
      to_object_block to_data_block to_object_offset to_data_offset
      to_state_word /\
    extracted_unicode_object_route_memory_precondition from_route memory0
      from_object_block from_data_block from_object_offset from_data_offset
      from_state_word /\
    Clight.eval_expr extracted_action_globalenv environment
      (extracted_copy_loop_from_route_temps to_route from_route
        temporary_environment to_object_block from_object_block
        to_object_offset from_object_offset to_data_block from_data_block
        to_data_offset from_data_offset)
      memory0 (extracted_copy_loop_set_to_expression pair) to_pointer /\
    Clight.eval_expr extracted_action_globalenv environment
      (extracted_copy_loop_to_temps to_route from_route temporary_environment
        to_object_block from_object_block to_object_offset from_object_offset
        to_data_block from_data_block to_data_offset from_data_offset
        to_pointer)
      memory0 (extracted_copy_loop_set_iter_expression pair) iter_pointer /\
    Clight.eval_expr extracted_action_globalenv environment
      (extracted_copy_loop_iter_temps to_route from_route temporary_environment
        to_object_block from_object_block to_object_offset from_object_offset
        to_data_block from_data_block to_data_offset from_data_offset
        to_pointer iter_pointer)
      memory0 (extracted_copy_loop_set_end_expression pair) end_pointer /\
    Clight.eval_expr extracted_action_globalenv environment
      (extracted_copy_loop_end_temps to_route from_route temporary_environment
        to_object_block from_object_block to_object_offset from_object_offset
        to_data_block from_data_block to_data_offset from_data_offset
        to_pointer iter_pointer end_pointer)
      memory0 (extracted_copy_loop_unrolled_count_expression pair)
      unrolled_count_value /\
    Clight.eval_expr extracted_action_globalenv environment
      (extracted_copy_loop_unrolled_count_temps to_route from_route
        temporary_environment to_object_block from_object_block
        to_object_offset from_object_offset to_data_block from_data_block
        to_data_offset from_data_offset to_pointer iter_pointer end_pointer
        unrolled_count_value)
      memory0 (extracted_copy_loop_set_unrolled_end_expression pair)
      unrolled_end_pointer /\
    extracted_copy_loop_unrolled_memory_trace pair environment
      (extracted_copy_loop_ready_temps to_route from_route
        temporary_environment to_object_block from_object_block
        to_object_offset from_object_offset to_data_block from_data_block
        to_data_offset from_data_offset to_pointer iter_pointer end_pointer
        unrolled_count_value unrolled_end_pointer)
      memory0 middle_temporary_environment memory1 /\
    extracted_copy_loop_tail_memory_trace pair environment
      middle_temporary_environment memory1 final_temporary_environment memory2.

Theorem extracted_copy_loop_object_1_to_2_executes_from_memory :
  forall function_entry environment temporary_environment memory0 memory2,
    extracted_copy_loop_object_execution_precondition CopyFour1To2
      environment temporary_environment memory0 memory2 ->
    exists final_temporary_environment,
      ClightBigstep.exec_stmt function_entry extracted_action_globalenv
        environment temporary_environment memory0
        (Clight.fn_body extracted_copy_loop_object_1_to_2_function)
        Events.E0 final_temporary_environment memory2
        ClightBigstep.Out_normal.
Proof.
  intros function_entry environment temporary_environment memory0 memory2.
  intros Hprecondition.
  unfold extracted_copy_loop_object_execution_precondition in Hprecondition.
  destruct Hprecondition as
    (to_route & from_route & to_object_block & from_object_block &
     to_data_block & from_data_block & to_object_offset & from_object_offset &
     to_data_offset & from_data_offset & to_state_word & from_state_word &
     to_pointer & iter_pointer & end_pointer & unrolled_count_value &
     unrolled_end_pointer & middle_temporary_environment &
     final_temporary_environment & memory1 &
     Hto_object & Hfrom_object & Hto_route & Hfrom_route &
     Hset_to & Hset_iter & Hset_end & Hset_unrolled_count &
     Hset_unrolled_end & Hunrolled & Htail).
  exists final_temporary_environment.
  rewrite extracted_copy_loop_object_1_to_2_body.
  eapply unicode_copy_loop_object_body_executes
    with
      (temporary_environment1 :=
        PTree.set UnicodeInplacePostStoreObservationClight._to_ascii
          (Values.Vptr to_object_block to_object_offset)
          temporary_environment)
      (temporary_environment2 :=
        extracted_copy_loop_alias_temps temporary_environment
          to_object_block from_object_block
          to_object_offset from_object_offset)
      (temporary_environment3 :=
        extracted_copy_loop_to_route_temps to_route temporary_environment
          to_object_block from_object_block
          to_object_offset from_object_offset to_data_block to_data_offset)
      (temporary_environment4 :=
        extracted_copy_loop_from_route_temps to_route from_route
          temporary_environment to_object_block from_object_block
          to_object_offset from_object_offset to_data_block from_data_block
          to_data_offset from_data_offset)
      (temporary_environment5 :=
        extracted_copy_loop_to_temps to_route from_route
          temporary_environment to_object_block from_object_block
          to_object_offset from_object_offset to_data_block from_data_block
          to_data_offset from_data_offset to_pointer)
      (temporary_environment6 :=
        extracted_copy_loop_iter_temps to_route from_route
          temporary_environment to_object_block from_object_block
          to_object_offset from_object_offset to_data_block from_data_block
          to_data_offset from_data_offset to_pointer iter_pointer)
      (temporary_environment7 :=
        extracted_copy_loop_end_temps to_route from_route
          temporary_environment to_object_block from_object_block
          to_object_offset from_object_offset to_data_block from_data_block
          to_data_offset from_data_offset to_pointer iter_pointer end_pointer)
      (temporary_environment8 :=
        extracted_copy_loop_unrolled_count_temps to_route from_route
          temporary_environment to_object_block from_object_block
          to_object_offset from_object_offset to_data_block from_data_block
          to_data_offset from_data_offset to_pointer iter_pointer end_pointer
          unrolled_count_value)
      (temporary_environment9 :=
        extracted_copy_loop_ready_temps to_route from_route
          temporary_environment to_object_block from_object_block
          to_object_offset from_object_offset to_data_block from_data_block
          to_data_offset from_data_offset to_pointer iter_pointer end_pointer
          unrolled_count_value unrolled_end_pointer)
      (temporary_environment10 := middle_temporary_environment)
      (memory1 := memory1).
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Ecast.
    + apply Clight.eval_Etempvar. exact Hto_object.
    + reflexivity.
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Ecast.
    + apply Clight.eval_Etempvar.
      rewrite PTree.gso; [exact Hfrom_object | discriminate].
    + reflexivity.
  - eapply extracted_unicode_data_route_executes.
    + discriminate.
    + discriminate.
    + discriminate.
    + discriminate.
    + unfold extracted_copy_loop_alias_temps.
      repeat rewrite PTree.gso by discriminate. exact Hto_object.
    + unfold extracted_copy_loop_alias_temps.
      rewrite PTree.gso by discriminate. apply PTree.gss.
    + exact Hto_route.
  - eapply extracted_unicode_data_route_executes.
    + discriminate.
    + discriminate.
    + discriminate.
    + discriminate.
    + unfold extracted_copy_loop_to_route_temps,
        extracted_copy_loop_alias_temps.
      destruct to_route; simpl;
        repeat rewrite PTree.gso by discriminate; exact Hfrom_object.
    + unfold extracted_copy_loop_to_route_temps,
        extracted_copy_loop_alias_temps.
      destruct to_route; simpl;
        repeat rewrite PTree.gso by discriminate; apply PTree.gss.
    + exact Hfrom_route.
  - apply ClightBigstep.exec_Sset. exact Hset_to.
  - apply ClightBigstep.exec_Sset. exact Hset_iter.
  - apply ClightBigstep.exec_Sset. exact Hset_end.
  - apply ClightBigstep.exec_Sset. exact Hset_unrolled_count.
  - apply ClightBigstep.exec_Sset. exact Hset_unrolled_end.
  - apply unicode_while_executes_from_trace.
    pose proof
      (extracted_copy_loop_unrolled_trace_is_clight CopyFour1To2
        function_entry environment _ _ _ _ Hunrolled) as Htrace.
    simpl in Htrace. exact Htrace.
  - apply unicode_while_executes_from_trace.
    pose proof
      (extracted_copy_loop_tail_trace_is_clight CopyFour1To2
        function_entry environment _ _ _ _ Htail) as Htrace.
    simpl in Htrace. exact Htrace.
Qed.

Theorem extracted_copy_loop_object_1_to_4_executes_from_memory :
  forall function_entry environment temporary_environment memory0 memory2,
    extracted_copy_loop_object_execution_precondition CopyFour1To4
      environment temporary_environment memory0 memory2 ->
    exists final_temporary_environment,
      ClightBigstep.exec_stmt function_entry extracted_action_globalenv
        environment temporary_environment memory0
        (Clight.fn_body extracted_copy_loop_object_1_to_4_function)
        Events.E0 final_temporary_environment memory2
        ClightBigstep.Out_normal.
Proof.
  intros function_entry environment temporary_environment memory0 memory2.
  intros Hprecondition.
  unfold extracted_copy_loop_object_execution_precondition in Hprecondition.
  destruct Hprecondition as
    (to_route & from_route & to_object_block & from_object_block &
     to_data_block & from_data_block & to_object_offset & from_object_offset &
     to_data_offset & from_data_offset & to_state_word & from_state_word &
     to_pointer & iter_pointer & end_pointer & unrolled_count_value &
     unrolled_end_pointer & middle_temporary_environment &
     final_temporary_environment & memory1 &
     Hto_object & Hfrom_object & Hto_route & Hfrom_route &
     Hset_to & Hset_iter & Hset_end & Hset_unrolled_count &
     Hset_unrolled_end & Hunrolled & Htail).
  exists final_temporary_environment.
  rewrite extracted_copy_loop_object_1_to_4_body.
  eapply unicode_copy_loop_object_body_executes
    with
      (temporary_environment1 :=
        PTree.set UnicodeInplacePostStoreObservationClight._to_ascii
          (Values.Vptr to_object_block to_object_offset)
          temporary_environment)
      (temporary_environment2 :=
        extracted_copy_loop_alias_temps temporary_environment
          to_object_block from_object_block
          to_object_offset from_object_offset)
      (temporary_environment3 :=
        extracted_copy_loop_to_route_temps to_route temporary_environment
          to_object_block from_object_block
          to_object_offset from_object_offset to_data_block to_data_offset)
      (temporary_environment4 :=
        extracted_copy_loop_from_route_temps to_route from_route
          temporary_environment to_object_block from_object_block
          to_object_offset from_object_offset to_data_block from_data_block
          to_data_offset from_data_offset)
      (temporary_environment5 :=
        extracted_copy_loop_to_temps to_route from_route
          temporary_environment to_object_block from_object_block
          to_object_offset from_object_offset to_data_block from_data_block
          to_data_offset from_data_offset to_pointer)
      (temporary_environment6 :=
        extracted_copy_loop_iter_temps to_route from_route
          temporary_environment to_object_block from_object_block
          to_object_offset from_object_offset to_data_block from_data_block
          to_data_offset from_data_offset to_pointer iter_pointer)
      (temporary_environment7 :=
        extracted_copy_loop_end_temps to_route from_route
          temporary_environment to_object_block from_object_block
          to_object_offset from_object_offset to_data_block from_data_block
          to_data_offset from_data_offset to_pointer iter_pointer end_pointer)
      (temporary_environment8 :=
        extracted_copy_loop_unrolled_count_temps to_route from_route
          temporary_environment to_object_block from_object_block
          to_object_offset from_object_offset to_data_block from_data_block
          to_data_offset from_data_offset to_pointer iter_pointer end_pointer
          unrolled_count_value)
      (temporary_environment9 :=
        extracted_copy_loop_ready_temps to_route from_route
          temporary_environment to_object_block from_object_block
          to_object_offset from_object_offset to_data_block from_data_block
          to_data_offset from_data_offset to_pointer iter_pointer end_pointer
          unrolled_count_value unrolled_end_pointer)
      (temporary_environment10 := middle_temporary_environment)
      (memory1 := memory1).
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Ecast.
    + apply Clight.eval_Etempvar. exact Hto_object.
    + reflexivity.
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Ecast.
    + apply Clight.eval_Etempvar.
      rewrite PTree.gso; [exact Hfrom_object | discriminate].
    + reflexivity.
  - eapply extracted_unicode_data_route_executes.
    + discriminate.
    + discriminate.
    + discriminate.
    + discriminate.
    + unfold extracted_copy_loop_alias_temps.
      repeat rewrite PTree.gso by discriminate. exact Hto_object.
    + unfold extracted_copy_loop_alias_temps.
      rewrite PTree.gso by discriminate. apply PTree.gss.
    + exact Hto_route.
  - eapply extracted_unicode_data_route_executes.
    + discriminate.
    + discriminate.
    + discriminate.
    + discriminate.
    + unfold extracted_copy_loop_to_route_temps,
        extracted_copy_loop_alias_temps.
      destruct to_route; simpl;
        repeat rewrite PTree.gso by discriminate; exact Hfrom_object.
    + unfold extracted_copy_loop_to_route_temps,
        extracted_copy_loop_alias_temps.
      destruct to_route; simpl;
        repeat rewrite PTree.gso by discriminate; apply PTree.gss.
    + exact Hfrom_route.
  - apply ClightBigstep.exec_Sset. exact Hset_to.
  - apply ClightBigstep.exec_Sset. exact Hset_iter.
  - apply ClightBigstep.exec_Sset. exact Hset_end.
  - apply ClightBigstep.exec_Sset. exact Hset_unrolled_count.
  - apply ClightBigstep.exec_Sset. exact Hset_unrolled_end.
  - apply unicode_while_executes_from_trace.
    pose proof
      (extracted_copy_loop_unrolled_trace_is_clight CopyFour1To4
        function_entry environment _ _ _ _ Hunrolled) as Htrace.
    simpl in Htrace. exact Htrace.
  - apply unicode_while_executes_from_trace.
    pose proof
      (extracted_copy_loop_tail_trace_is_clight CopyFour1To4
        function_entry environment _ _ _ _ Htail) as Htrace.
    simpl in Htrace. exact Htrace.
Qed.

Theorem extracted_copy_loop_object_2_to_4_executes_from_memory :
  forall function_entry environment temporary_environment memory0 memory2,
    extracted_copy_loop_object_execution_precondition CopyFour2To4
      environment temporary_environment memory0 memory2 ->
    exists final_temporary_environment,
      ClightBigstep.exec_stmt function_entry extracted_action_globalenv
        environment temporary_environment memory0
        (Clight.fn_body extracted_copy_loop_object_2_to_4_function)
        Events.E0 final_temporary_environment memory2
        ClightBigstep.Out_normal.
Proof.
  intros function_entry environment temporary_environment memory0 memory2.
  intros Hprecondition.
  unfold extracted_copy_loop_object_execution_precondition in Hprecondition.
  destruct Hprecondition as
    (to_route & from_route & to_object_block & from_object_block &
     to_data_block & from_data_block & to_object_offset & from_object_offset &
     to_data_offset & from_data_offset & to_state_word & from_state_word &
     to_pointer & iter_pointer & end_pointer & unrolled_count_value &
     unrolled_end_pointer & middle_temporary_environment &
     final_temporary_environment & memory1 &
     Hto_object & Hfrom_object & Hto_route & Hfrom_route &
     Hset_to & Hset_iter & Hset_end & Hset_unrolled_count &
     Hset_unrolled_end & Hunrolled & Htail).
  exists final_temporary_environment.
  rewrite extracted_copy_loop_object_2_to_4_body.
  eapply unicode_copy_loop_object_body_executes
    with
      (temporary_environment1 :=
        PTree.set UnicodeInplacePostStoreObservationClight._to_ascii
          (Values.Vptr to_object_block to_object_offset)
          temporary_environment)
      (temporary_environment2 :=
        extracted_copy_loop_alias_temps temporary_environment
          to_object_block from_object_block
          to_object_offset from_object_offset)
      (temporary_environment3 :=
        extracted_copy_loop_to_route_temps to_route temporary_environment
          to_object_block from_object_block
          to_object_offset from_object_offset to_data_block to_data_offset)
      (temporary_environment4 :=
        extracted_copy_loop_from_route_temps to_route from_route
          temporary_environment to_object_block from_object_block
          to_object_offset from_object_offset to_data_block from_data_block
          to_data_offset from_data_offset)
      (temporary_environment5 :=
        extracted_copy_loop_to_temps to_route from_route
          temporary_environment to_object_block from_object_block
          to_object_offset from_object_offset to_data_block from_data_block
          to_data_offset from_data_offset to_pointer)
      (temporary_environment6 :=
        extracted_copy_loop_iter_temps to_route from_route
          temporary_environment to_object_block from_object_block
          to_object_offset from_object_offset to_data_block from_data_block
          to_data_offset from_data_offset to_pointer iter_pointer)
      (temporary_environment7 :=
        extracted_copy_loop_end_temps to_route from_route
          temporary_environment to_object_block from_object_block
          to_object_offset from_object_offset to_data_block from_data_block
          to_data_offset from_data_offset to_pointer iter_pointer end_pointer)
      (temporary_environment8 :=
        extracted_copy_loop_unrolled_count_temps to_route from_route
          temporary_environment to_object_block from_object_block
          to_object_offset from_object_offset to_data_block from_data_block
          to_data_offset from_data_offset to_pointer iter_pointer end_pointer
          unrolled_count_value)
      (temporary_environment9 :=
        extracted_copy_loop_ready_temps to_route from_route
          temporary_environment to_object_block from_object_block
          to_object_offset from_object_offset to_data_block from_data_block
          to_data_offset from_data_offset to_pointer iter_pointer end_pointer
          unrolled_count_value unrolled_end_pointer)
      (temporary_environment10 := middle_temporary_environment)
      (memory1 := memory1).
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Ecast.
    + apply Clight.eval_Etempvar. exact Hto_object.
    + reflexivity.
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Ecast.
    + apply Clight.eval_Etempvar.
      rewrite PTree.gso; [exact Hfrom_object | discriminate].
    + reflexivity.
  - eapply extracted_unicode_data_route_executes.
    + discriminate.
    + discriminate.
    + discriminate.
    + discriminate.
    + unfold extracted_copy_loop_alias_temps.
      repeat rewrite PTree.gso by discriminate. exact Hto_object.
    + unfold extracted_copy_loop_alias_temps.
      rewrite PTree.gso by discriminate. apply PTree.gss.
    + exact Hto_route.
  - eapply extracted_unicode_data_route_executes.
    + discriminate.
    + discriminate.
    + discriminate.
    + discriminate.
    + unfold extracted_copy_loop_to_route_temps,
        extracted_copy_loop_alias_temps.
      destruct to_route; simpl;
        repeat rewrite PTree.gso by discriminate; exact Hfrom_object.
    + unfold extracted_copy_loop_to_route_temps,
        extracted_copy_loop_alias_temps.
      destruct to_route; simpl;
        repeat rewrite PTree.gso by discriminate; apply PTree.gss.
    + exact Hfrom_route.
  - apply ClightBigstep.exec_Sset. exact Hset_to.
  - apply ClightBigstep.exec_Sset. exact Hset_iter.
  - apply ClightBigstep.exec_Sset. exact Hset_end.
  - apply ClightBigstep.exec_Sset. exact Hset_unrolled_count.
  - apply ClightBigstep.exec_Sset. exact Hset_unrolled_end.
  - apply unicode_while_executes_from_trace.
    pose proof
      (extracted_copy_loop_unrolled_trace_is_clight CopyFour2To4
        function_entry environment _ _ _ _ Hunrolled) as Htrace.
    simpl in Htrace. exact Htrace.
  - apply unicode_while_executes_from_trace.
    pose proof
      (extracted_copy_loop_tail_trace_is_clight CopyFour2To4
        function_entry environment _ _ _ _ Htail) as Htrace.
    simpl in Htrace. exact Htrace.
Qed.

Theorem extracted_copy_loop_object_executes_from_memory :
  forall pair function_entry environment temporary_environment memory0 memory2,
    extracted_copy_loop_object_execution_precondition pair environment
      temporary_environment memory0 memory2 ->
    exists final_temporary_environment,
      ClightBigstep.exec_stmt function_entry extracted_action_globalenv
        environment temporary_environment memory0
        (Clight.fn_body (extracted_copy_loop_object_function pair)) Events.E0
        final_temporary_environment memory2 ClightBigstep.Out_normal.
Proof.
  intros pair. destruct pair; intros function_entry environment.
  all: intros temporary_environment memory0 memory2 Hprecondition.
  - eapply extracted_copy_loop_object_1_to_2_executes_from_memory.
    exact Hprecondition.
  - eapply extracted_copy_loop_object_1_to_4_executes_from_memory.
    exact Hprecondition.
  - eapply extracted_copy_loop_object_2_to_4_executes_from_memory.
    exact Hprecondition.
Qed.



Lemma extracted_unicode_object_route_state_load :
  forall route memory object_block data_block object_offset data_offset
    state_word,
    extracted_unicode_object_route_memory_precondition route memory
      object_block data_block object_offset data_offset state_word ->
    Memory.Mem.load AST.Mint32 memory object_block
      (Integers.Ptrofs.unsigned
        (unicode_nested_field_offset object_offset
          32 0)) =
      Some (Values.Vint state_word).
Proof.
  intros route memory object_block data_block object_offset data_offset.
  intros state_word Hprecondition.
  unfold extracted_unicode_object_route_memory_precondition
    in Hprecondition.
  destruct route; exact (proj1 Hprecondition).
Qed.

Definition extracted_copy_same_kind_call_arguments :
    list Clight.expr :=
  ((Clight.Ebinop Cop.Oadd
    (Clight.Ecast (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_data (Tpointer tvoid noattr))
      (Tpointer tuchar noattr))
    (Clight.Ebinop Cop.Omul
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_kind tulong)
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_start tulong) tulong)
    (Tpointer tuchar noattr)) ::
  (Clight.Ebinop Cop.Oadd
    (Clight.Ecast (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_data (Tpointer tvoid noattr))
      (Tpointer tuchar noattr))
    (Clight.Ebinop Cop.Omul
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_kind tulong)
      (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_start tulong) tulong)
    (Tpointer tuchar noattr)) ::
  (Clight.Ebinop Cop.Omul
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_kind tulong)
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._how_many tulong) tulong) :: nil).

Definition extracted_copy_same_kind_selector_expression : Clight.expr :=
  (Clight.Ebinop Cop.Oeq
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._from_kind tulong)
    (Clight.Etempvar UnicodeInplacePostStoreObservationClight._to_kind tulong) tint).

Definition extracted_copy_same_kind_alias_temps
    (temporary_environment : Clight.temp_env)
    (from_object_block to_object_block : Values.block)
    (from_object_offset to_object_offset : Integers.ptrofs) :
    Clight.temp_env :=
  PTree.set UnicodeInplacePostStoreObservationClight._to_ascii
    (Values.Vptr to_object_block to_object_offset)
    (PTree.set UnicodeInplacePostStoreObservationClight._from_ascii
      (Values.Vptr from_object_block from_object_offset)
      temporary_environment).

Definition extracted_copy_same_kind_from_kind_temps
    (temporary_environment : Clight.temp_env)
    (from_object_block to_object_block : Values.block)
    (from_object_offset to_object_offset : Integers.ptrofs)
    (kind_int : Integers.Int.int) (kind_value : Values.val) :
    Clight.temp_env :=
  PTree.set UnicodeInplacePostStoreObservationClight._from_kind kind_value
    (PTree.set UnicodeInplacePostStoreObservationClight._t'6 (Values.Vint kind_int)
      (extracted_copy_same_kind_alias_temps temporary_environment
        from_object_block to_object_block
        from_object_offset to_object_offset)).

Definition extracted_copy_same_kind_to_kind_temps
    (temporary_environment : Clight.temp_env)
    (from_object_block to_object_block : Values.block)
    (from_object_offset to_object_offset : Integers.ptrofs)
    (kind_int : Integers.Int.int) (kind_value : Values.val) :
    Clight.temp_env :=
  PTree.set UnicodeInplacePostStoreObservationClight._to_kind kind_value
    (PTree.set UnicodeInplacePostStoreObservationClight._t'5 (Values.Vint kind_int)
      (extracted_copy_same_kind_from_kind_temps temporary_environment
        from_object_block to_object_block
        from_object_offset to_object_offset kind_int kind_value)).

Definition extracted_copy_same_kind_from_route_temps
    (from_route : unicode_data_route)
    (temporary_environment : Clight.temp_env)
    (from_object_block to_object_block from_data_block : Values.block)
    (from_object_offset to_object_offset from_data_offset : Integers.ptrofs)
    (kind_int : Integers.Int.int) (kind_value : Values.val) :
    Clight.temp_env :=
  unicode_data_route_final_temps from_route UnicodeInplacePostStoreObservationClight._t'3 UnicodeInplacePostStoreObservationClight._t'4
    UnicodeInplacePostStoreObservationClight._from_data (Values.Vptr from_data_block from_data_offset)
    (extracted_copy_same_kind_to_kind_temps temporary_environment
      from_object_block to_object_block
      from_object_offset to_object_offset kind_int kind_value).

Definition extracted_copy_same_kind_final_temps
    (from_route to_route : unicode_data_route)
    (temporary_environment : Clight.temp_env)
    (from_object_block to_object_block from_data_block to_data_block :
      Values.block)
    (from_object_offset to_object_offset from_data_offset to_data_offset :
      Integers.ptrofs)
    (kind_int : Integers.Int.int) (kind_value : Values.val) :
    Clight.temp_env :=
  unicode_data_route_final_temps to_route UnicodeInplacePostStoreObservationClight._t'1 UnicodeInplacePostStoreObservationClight._t'2
    UnicodeInplacePostStoreObservationClight._to_data (Values.Vptr to_data_block to_data_offset)
    (extracted_copy_same_kind_from_route_temps from_route
      temporary_environment from_object_block to_object_block
      from_data_block from_object_offset to_object_offset from_data_offset
      kind_int kind_value).

Definition extracted_copy_same_kind_object_execution_precondition
    (environment : Clight.env)
    (temporary_environment : Clight.temp_env)
    (memory0 memory1 : Memory.Mem.mem) (trace : Events.trace) : Prop :=
  exists (from_route to_route : unicode_data_route)
    (from_object_block to_object_block : Values.block)
    (from_data_block to_data_block memcpy_block : Values.block)
    (from_object_offset to_object_offset : Integers.ptrofs)
    (from_data_offset to_data_offset : Integers.ptrofs)
    (from_state_word to_state_word kind_int : Integers.Int.int)
    (kind_value result_value : Values.val)
    (argument_values : list Values.val),
    temporary_environment ! UnicodeInplacePostStoreObservationClight._from_object =
      Some (Values.Vptr from_object_block from_object_offset) /\
    temporary_environment ! UnicodeInplacePostStoreObservationClight._to_object =
      Some (Values.Vptr to_object_block to_object_offset) /\
    environment ! UnicodeInplacePostStoreObservationClight._memcpy = None /\
    extracted_unicode_object_route_memory_precondition from_route memory0
      from_object_block from_data_block from_object_offset from_data_offset
      from_state_word /\
    extracted_unicode_object_route_memory_precondition to_route memory0
      to_object_block to_data_block to_object_offset to_data_offset
      to_state_word /\
    Cop.bitfield_extract Ctypes.I32 Ctypes.Unsigned
      2 3 from_state_word = kind_int /\
    Cop.bitfield_extract Ctypes.I32 Ctypes.Unsigned
      2 3 to_state_word = kind_int /\
    Cop.sem_cast (Values.Vint kind_int) tint tulong memory0 =
      Some kind_value /\
    Clight.eval_expr extracted_action_globalenv environment
      (extracted_copy_same_kind_final_temps from_route to_route
        temporary_environment from_object_block to_object_block
        from_data_block to_data_block from_object_offset to_object_offset
        from_data_offset to_data_offset kind_int kind_value)
      memory0 extracted_copy_same_kind_selector_expression
      (Values.Vint Integers.Int.one) /\
    Clight.eval_exprlist extracted_action_globalenv environment
      (extracted_copy_same_kind_final_temps from_route to_route
        temporary_environment from_object_block to_object_block
        from_data_block to_data_block from_object_offset to_object_offset
        from_data_offset to_data_offset kind_int kind_value)
      memory0 extracted_copy_same_kind_call_arguments
      (Tpointer tvoid noattr :: Tpointer tvoid noattr :: tulong :: nil) argument_values /\
    Genv.find_symbol extracted_action_globalenv UnicodeInplacePostStoreObservationClight._memcpy =
      Some memcpy_block /\
    Genv.find_def extracted_action_globalenv memcpy_block =
      Some (AST.Gfun
        (Ctypes.External (AST.EF_external "memcpy"
      (AST.mksignature
        (AST.Xptr :: AST.Xptr :: AST.Xlong :: nil)
        AST.Xptr AST.cc_default))
          (Tpointer tvoid noattr :: Tpointer tvoid noattr :: tulong :: nil) (Tpointer tvoid noattr)
          AST.cc_default)) /\
    Events.external_call (AST.EF_external "memcpy"
      (AST.mksignature
        (AST.Xptr :: AST.Xptr :: AST.Xlong :: nil)
        AST.Xptr AST.cc_default))
      extracted_action_globalenv argument_values memory0 trace result_value
      memory1.

Theorem extracted_copy_same_kind_object_executes_from_memory :
  forall function_entry environment temporary_environment memory0 memory1
    trace,
    extracted_copy_same_kind_object_execution_precondition environment
      temporary_environment memory0 memory1 trace ->
    exists final_temporary_environment,
      ClightBigstep.exec_stmt function_entry extracted_action_globalenv
        environment temporary_environment memory0
        (Clight.fn_body extracted_copy_same_kind_object_function)
        trace final_temporary_environment memory1
        ClightBigstep.Out_normal.
Proof.
  intros function_entry environment temporary_environment memory0 memory1.
  intros trace Hprecondition.
  unfold extracted_copy_same_kind_object_execution_precondition
    in Hprecondition.
  destruct Hprecondition as
    (from_route & to_route &
     from_object_block & to_object_block &
     from_data_block & to_data_block & memcpy_block &
     from_object_offset & to_object_offset &
     from_data_offset & to_data_offset &
     from_state_word & to_state_word & kind_int &
     kind_value & result_value & argument_values &
     Hfrom_object & Hto_object & Hmemcpy_local &
     Hfrom_route & Hto_route & Hfrom_kind & Hto_kind & Hkind_cast &
     Hselector & Harguments & Hmemcpy_symbol & Hmemcpy_definition &
     Hexternal).
  exists (extracted_copy_same_kind_final_temps from_route to_route
    temporary_environment from_object_block to_object_block
    from_data_block to_data_block from_object_offset to_object_offset
    from_data_offset to_data_offset kind_int kind_value).
  rewrite extracted_copy_same_kind_object_body.
  eapply unicode_same_kind_object_copy_body_executes_selected
    with
      (temporary_environment1 :=
        PTree.set UnicodeInplacePostStoreObservationClight._from_ascii
          (Values.Vptr from_object_block from_object_offset)
          temporary_environment)
      (temporary_environment2 :=
        extracted_copy_same_kind_alias_temps temporary_environment
          from_object_block to_object_block
          from_object_offset to_object_offset)
      (temporary_environment3 :=
        extracted_copy_same_kind_from_kind_temps temporary_environment
          from_object_block to_object_block
          from_object_offset to_object_offset kind_int kind_value)
      (temporary_environment4 :=
        extracted_copy_same_kind_to_kind_temps temporary_environment
          from_object_block to_object_block
          from_object_offset to_object_offset kind_int kind_value)
      (temporary_environment5 :=
        extracted_copy_same_kind_from_route_temps from_route
          temporary_environment from_object_block to_object_block
          from_data_block from_object_offset to_object_offset
          from_data_offset kind_int kind_value)
      (temporary_environment6 :=
        extracted_copy_same_kind_final_temps from_route to_route
          temporary_environment from_object_block to_object_block
          from_data_block to_data_block from_object_offset to_object_offset
          from_data_offset to_data_offset kind_int kind_value)
      (selector_value := Values.Vint Integers.Int.one).
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Ecast.
    + apply Clight.eval_Etempvar. exact Hfrom_object.
    + reflexivity.
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Ecast.
    + apply Clight.eval_Etempvar.
      rewrite PTree.gso; [exact Hto_object | discriminate].
    + reflexivity.
  - eapply unicode_kind_assignment_body_executes.
    + discriminate.
    + rewrite <- Hfrom_kind.
      eapply extracted_unicode_kind_eval_from_load.
      * unfold extracted_copy_same_kind_alias_temps.
        rewrite PTree.gso by discriminate. apply PTree.gss.
      * eapply extracted_unicode_object_route_state_load.
        exact Hfrom_route.
    + exact Hkind_cast.
  - eapply unicode_kind_assignment_body_executes.
    + discriminate.
    + rewrite <- Hto_kind.
      eapply extracted_unicode_kind_eval_from_load.
      * unfold extracted_copy_same_kind_from_kind_temps,
          extracted_copy_same_kind_alias_temps.
        repeat rewrite PTree.gso by discriminate. apply PTree.gss.
      * eapply extracted_unicode_object_route_state_load.
        exact Hto_route.
    + exact Hkind_cast.
  - eapply extracted_unicode_data_route_executes.
    + discriminate.
    + discriminate.
    + discriminate.
    + discriminate.
    + unfold extracted_copy_same_kind_to_kind_temps,
        extracted_copy_same_kind_from_kind_temps,
        extracted_copy_same_kind_alias_temps.
      repeat rewrite PTree.gso by discriminate. exact Hfrom_object.
    + unfold extracted_copy_same_kind_to_kind_temps,
        extracted_copy_same_kind_from_kind_temps,
        extracted_copy_same_kind_alias_temps.
      repeat rewrite PTree.gso by discriminate. apply PTree.gss.
    + exact Hfrom_route.
  - eapply extracted_unicode_data_route_executes.
    + discriminate.
    + discriminate.
    + discriminate.
    + discriminate.
    + unfold extracted_copy_same_kind_from_route_temps,
        extracted_copy_same_kind_to_kind_temps,
        extracted_copy_same_kind_from_kind_temps,
        extracted_copy_same_kind_alias_temps.
      destruct from_route; simpl;
        repeat rewrite PTree.gso by discriminate; exact Hto_object.
    + unfold extracted_copy_same_kind_from_route_temps,
        extracted_copy_same_kind_to_kind_temps,
        extracted_copy_same_kind_from_kind_temps,
        extracted_copy_same_kind_alias_temps.
      destruct from_route; simpl;
        repeat rewrite PTree.gso by discriminate; apply PTree.gss.
    + exact Hto_route.
  - exact Hselector.
  - reflexivity.
  - eapply unicode_external_call_body_executes
      with (function_block := memcpy_block)
           (external_function := (AST.EF_external "memcpy"
      (AST.mksignature
        (AST.Xptr :: AST.Xptr :: AST.Xlong :: nil)
        AST.Xptr AST.cc_default)))
           (argument_values := argument_values)
           (result_value := result_value).
    + exact Hmemcpy_local.
    + exact Hmemcpy_symbol.
    + exact Hmemcpy_definition.
    + exact Harguments.
    + exact Hexternal.
Qed.


Theorem extracted_generic_canonical_clight_identity :
  extracted_generic_function = extracted_canonical_function.
Proof. reflexivity. Qed.

Theorem extracted_fast_canonical_execution_agreement :
  statement_execution_agreement_under_boolean_temp
    extracted_strategy_identifier
    (Clight.fn_body extracted_fast_function)
    (Clight.fn_body extracted_canonical_function).
Proof.
  simpl.
  apply statement_sequence_right_execution_agreement_under_boolean_temp.
  - apply if_normal_temp_preserving.
    + apply return_normal_temp_preserving.
    + apply skip_normal_temp_preserving.
  - apply statement_sequence_right_execution_agreement_under_boolean_temp.
    + apply if_normal_temp_preserving.
      * apply return_normal_temp_preserving.
      * apply skip_normal_temp_preserving.
    + apply statement_sequence_right_execution_agreement_under_boolean_temp.
      * apply if_normal_temp_preserving.
        -- apply if_normal_temp_preserving.
           ++ apply if_normal_temp_preserving.
              ** apply return_normal_temp_preserving.
              ** apply skip_normal_temp_preserving.
           ++ apply skip_normal_temp_preserving.
        -- apply skip_normal_temp_preserving.
      * apply boolean_temp_early_return_execution_agreement.
Qed.

Theorem extracted_action_execution_agreement :
  statement_execution_agreement_under_boolean_temp
    extracted_strategy_identifier
    (Clight.fn_body extracted_fast_function)
    (Clight.fn_body extracted_generic_function).
Proof.
  rewrite extracted_generic_canonical_clight_identity.
  exact extracted_fast_canonical_execution_agreement.
Qed.

Theorem extracted_generic_layout_canonical_clight_identity :
  extracted_generic_layout_function =
  extracted_canonical_layout_function.
Proof. reflexivity. Qed.

Theorem extracted_fast_layout_canonical_execution_agreement :
  statement_execution_agreement_under_boolean_temp
    extracted_strategy_identifier
    (Clight.fn_body extracted_fast_layout_function)
    (Clight.fn_body extracted_canonical_layout_function).
Proof.
  simpl.
  apply boolean_temp_early_return_execution_agreement.
Qed.

Theorem extracted_layout_execution_agreement :
  statement_execution_agreement_under_boolean_temp
    extracted_strategy_identifier
    (Clight.fn_body extracted_fast_layout_function)
    (Clight.fn_body extracted_generic_layout_function).
Proof.
  rewrite extracted_generic_layout_canonical_clight_identity.
  exact extracted_fast_layout_canonical_execution_agreement.
Qed.

Theorem extracted_memcpy_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_action_globalenv UnicodeInplacePostStoreObservationClight._memcpy =
      Some block /\
    Genv.find_def extracted_action_globalenv block =
      Some (AST.Gfun
        (Ctypes.External
          (AST.EF_external "memcpy"
            (AST.mksignature
              (AST.Xptr :: AST.Xptr :: AST.Xlong :: nil)
              AST.Xptr AST.cc_default))
          (tptr tvoid :: tptr tvoid :: tulong :: nil)
          (tptr tvoid) AST.cc_default)).
Proof.
  unfold extracted_action_globalenv.
  apply Genv.find_def_symbol. reflexivity.
Qed.

Theorem extracted_fast_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_action_globalenv
      UnicodeInplacePostStoreObservationClight.__CRISFast = Some block /\
    Genv.find_def extracted_action_globalenv block =
      Some (AST.Gfun (Ctypes.Internal extracted_fast_function)).
Proof.
  unfold extracted_action_globalenv, extracted_fast_function.
  apply Genv.find_def_symbol. reflexivity.
Qed.

Theorem extracted_generic_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_action_globalenv
      UnicodeInplacePostStoreObservationClight.__CRISGeneric = Some block /\
    Genv.find_def extracted_action_globalenv block =
      Some (AST.Gfun (Ctypes.Internal extracted_generic_function)).
Proof.
  unfold extracted_action_globalenv, extracted_generic_function.
  apply Genv.find_def_symbol. reflexivity.
Qed.

Print Assumptions extracted_fast_generic_clight_bodies_distinct.
Print Assumptions extracted_resource_strategy_identifiers_distinct.
Print Assumptions extracted_resize_allocator_classifier_body.
Print Assumptions extracted_resize_allocator_callback_globalenv_binding.
Print Assumptions extracted_resize_allocator_classifier_globalenv_binding.
Print Assumptions
  extracted_resize_allocator_classifier_executes_memory_error.
Print Assumptions extracted_resize_allocator_classifier_executes_success.
Print Assumptions extracted_fast_generic_layout_bodies_distinct.
Print Assumptions extracted_copy_kernel_clight_identity.
Print Assumptions extracted_copy_kernel_execution_agreement.
Print Assumptions extracted_copy_cell_1_to_1_body.
Print Assumptions extracted_copy_cell_1_to_1_identity.
Print Assumptions extracted_copy_cell_1_to_1_execution_agreement.
Print Assumptions extracted_copy_cell_1_to_1_executes.
Print Assumptions extracted_copy_cell_2_to_2_body.
Print Assumptions extracted_copy_cell_2_to_2_identity.
Print Assumptions extracted_copy_cell_2_to_2_execution_agreement.
Print Assumptions extracted_copy_cell_2_to_2_executes.
Print Assumptions extracted_copy_cell_4_to_4_body.
Print Assumptions extracted_copy_cell_4_to_4_identity.
Print Assumptions extracted_copy_cell_4_to_4_execution_agreement.
Print Assumptions extracted_copy_cell_4_to_4_executes.
Print Assumptions extracted_copy_cell_1_to_2_body.
Print Assumptions extracted_copy_cell_1_to_2_identity.
Print Assumptions extracted_copy_cell_1_to_2_execution_agreement.
Print Assumptions extracted_copy_cell_1_to_2_executes.
Print Assumptions extracted_copy_cell_1_to_4_body.
Print Assumptions extracted_copy_cell_1_to_4_identity.
Print Assumptions extracted_copy_cell_1_to_4_execution_agreement.
Print Assumptions extracted_copy_cell_1_to_4_executes.
Print Assumptions extracted_copy_cell_2_to_4_body.
Print Assumptions extracted_copy_cell_2_to_4_identity.
Print Assumptions extracted_copy_cell_2_to_4_execution_agreement.
Print Assumptions extracted_copy_cell_2_to_4_executes.
Print Assumptions extracted_copy_cell_execution_agreement.
Print Assumptions extracted_copy_cell_executes_load_cast_store.
Print Assumptions extracted_copy_four_1_to_2_body.
Print Assumptions extracted_copy_four_1_to_2_identity.
Print Assumptions extracted_copy_four_1_to_2_execution_agreement.
Print Assumptions extracted_copy_four_1_to_2_executes.
Print Assumptions extracted_copy_four_1_to_4_body.
Print Assumptions extracted_copy_four_1_to_4_identity.
Print Assumptions extracted_copy_four_1_to_4_execution_agreement.
Print Assumptions extracted_copy_four_1_to_4_executes.
Print Assumptions extracted_copy_four_2_to_4_body.
Print Assumptions extracted_copy_four_2_to_4_identity.
Print Assumptions extracted_copy_four_2_to_4_execution_agreement.
Print Assumptions extracted_copy_four_2_to_4_executes.
Print Assumptions extracted_copy_four_execution_agreement.
Print Assumptions extracted_copy_four_executes_load_cast_store.
Print Assumptions extracted_copy_four_object_1_to_2_body.
Print Assumptions extracted_copy_four_object_1_to_2_identity.
Print Assumptions extracted_copy_four_object_1_to_2_execution_agreement.
Print Assumptions extracted_copy_four_object_1_to_2_executes.
Print Assumptions extracted_copy_four_object_1_to_4_body.
Print Assumptions extracted_copy_four_object_1_to_4_identity.
Print Assumptions extracted_copy_four_object_1_to_4_execution_agreement.
Print Assumptions extracted_copy_four_object_1_to_4_executes.
Print Assumptions extracted_copy_four_object_2_to_4_body.
Print Assumptions extracted_copy_four_object_2_to_4_identity.
Print Assumptions extracted_copy_four_object_2_to_4_execution_agreement.
Print Assumptions extracted_copy_four_object_2_to_4_executes.
Print Assumptions extracted_copy_four_object_execution_agreement.
Print Assumptions extracted_copy_four_object_executes_from_memory.
Print Assumptions extracted_copy_loop_object_1_to_2_body.
Print Assumptions extracted_copy_loop_object_1_to_2_identity.
Print Assumptions extracted_copy_loop_object_1_to_2_execution_agreement.
Print Assumptions extracted_copy_loop_object_1_to_2_executes_from_memory.
Print Assumptions extracted_copy_loop_object_1_to_4_body.
Print Assumptions extracted_copy_loop_object_1_to_4_identity.
Print Assumptions extracted_copy_loop_object_1_to_4_execution_agreement.
Print Assumptions extracted_copy_loop_object_1_to_4_executes_from_memory.
Print Assumptions extracted_copy_loop_object_2_to_4_body.
Print Assumptions extracted_copy_loop_object_2_to_4_identity.
Print Assumptions extracted_copy_loop_object_2_to_4_execution_agreement.
Print Assumptions extracted_copy_loop_object_2_to_4_executes_from_memory.
Print Assumptions extracted_copy_loop_object_execution_agreement.
Print Assumptions extracted_copy_loop_object_executes_from_memory.
Print Assumptions extracted_copy_same_kind_object_body.
Print Assumptions extracted_copy_same_kind_object_identity.
Print Assumptions extracted_copy_same_kind_object_execution_agreement.
Print Assumptions extracted_copy_same_kind_object_executes_from_memory.
Print Assumptions extracted_memcpy_globalenv_binding.
Print Assumptions extracted_unicode_abi_sizes.
Print Assumptions extracted_unicode_abi_offsets.
Print Assumptions extracted_unicode_state_bit_layout.
Print Assumptions extracted_unicode_abi_layout_adequate.
Print Assumptions extracted_generic_canonical_clight_identity.
Print Assumptions extracted_fast_canonical_execution_agreement.
Print Assumptions extracted_action_execution_agreement.
Print Assumptions extracted_generic_layout_canonical_clight_identity.
Print Assumptions extracted_fast_layout_canonical_execution_agreement.
Print Assumptions extracted_layout_execution_agreement.
Print Assumptions extracted_fast_globalenv_binding.
Print Assumptions extracted_generic_globalenv_binding.
