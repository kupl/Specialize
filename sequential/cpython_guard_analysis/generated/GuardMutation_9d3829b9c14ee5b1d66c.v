From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallMethodDescriptor.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_9d3829b9c14ee5b1d66c.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallMethodDescriptor.

  Definition mutation_identity : string := "9d3829b9c14ee5b1d66c95477ef1e5b9117f8a12aa58a7ef6f90f39333defb9b".

  Definition witness_machine_state : State :=
    {| stack := [VOther 8; VNull; VOther 7];
       ip := 3;
       exc := None;
       events := [];
       oparg := 1;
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
       descriptor_exact_type := false;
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
              (true) &&
              (descriptor_convention_eqb (descriptor_convention input)
                (expected_descriptor_convention MethodDescriptorFastWithKeywords)) &&
              (descriptor_arity_guard MethodDescriptorFastWithKeywords
                (oparg (descriptor_machine_state input) +
                 has_self (view_self view))) &&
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
End GuardMutation_9d3829b9c14ee5b1d66c.

Print Assumptions GuardMutation_9d3829b9c14ee5b1d66c.guard_necessary.
