From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallMethodDescriptor.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_5e822d01d2ffcf72436a.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallMethodDescriptor.

  Definition mutation_identity : string := "5e822d01d2ffcf72436a02a9a70a0cde67ced89a27b367f8acd61e740dc33876".

  Definition witness_machine_state : State :=
    {| stack := [VNull; VOther 7];
       ip := 3;
       exc := None;
       events := [];
       oparg := 0;
       cached_function_version := 0;
       pep523_hooked := false;
       frame_stack_space := true;
       recursion_remaining := 2 |}.

  Definition witness : MethodDescriptorState :=
    {| descriptor_non_py_state :=
         {| machine_state := witness_machine_state;
            generic_vectorcall_completion := CallReturned 10;
            raw_vectorcall_completion := CallReturned 10;
            periodic_exception := None |};
       descriptor_callable_tag := 7;
       descriptor_exact_type := true;
       descriptor_convention := DescriptorFastcallKeywords;
       descriptor_receiver_tag := 8;
       descriptor_receiver_exact_type := true;
       descriptor_receiver_compatible_type := true;
       descriptor_recursion_ok := true;
       descriptor_direct_completion := CallReturned 20 |}.

  Definition raw_receiver_tag
      (input : MethodDescriptorState) (view : call_view) : option nat :=
    match effective_arguments view with
    | VOther receiver_tag :: _ => Some receiver_tag
    | [] => Some (descriptor_receiver_tag input)
    | _ => None
    end.

  Definition mutated_guard (input : MethodDescriptorState) : bool :=
    match decode_call (descriptor_machine_state input) with
    | Some view =>
        match view_callable view, raw_receiver_tag input view with
        | VOther callable_tag, Some receiver_tag =>
            (Nat.eqb callable_tag (descriptor_callable_tag input)) &&
              (descriptor_exact_type input) &&
              (descriptor_convention_eqb (descriptor_convention input)
                (expected_descriptor_convention MethodDescriptorFastWithKeywords)) &&
              (true) &&
              (Nat.eqb receiver_tag (descriptor_receiver_tag input)) &&
              (descriptor_receiver_exact_type input) &&
              (if descriptor_requires_recursion_guard MethodDescriptorFastWithKeywords then
                 descriptor_recursion_ok input
               else true)
        | _, _ => false
        end
    | None => false
    end.

  Definition mutated_fast (input : MethodDescriptorState) : Outcome :=
    match decode_call (descriptor_machine_state input) with
    | Some view =>
        match effective_arguments view with
        | _ :: _ =>
            apply_periodic
              (periodic_exception (descriptor_non_py_state input))
              (complete_external_call (descriptor_machine_state input) view
                (descriptor_direct_completion input))
        | [] =>
            raise_without_pop
              (descriptor_machine_state input) EInternalInvariant
        end
    | None =>
        raise_without_pop (descriptor_machine_state input) EInternalInvariant
    end.

  Definition mutated_specialized (input : MethodDescriptorState) : Outcome :=
    if mutated_guard input then mutated_fast input
    else Deoptimized (descriptor_machine_state input).

  Theorem guard_necessary :
    mutated_guard witness = true /\
    descriptor_guard MethodDescriptorFastWithKeywords witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_method_descriptor_call witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_5e822d01d2ffcf72436a.

Print Assumptions GuardMutation_5e822d01d2ffcf72436a.guard_necessary.
