From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallFixedPurpose.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_cda55fc38a2fc65fb0bd.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallFixedPurpose.

  Definition mutation_identity : string := "cda55fc38a2fc65fb0bdde95e9a885457cde7101d6278f60ee9cae2176cf901f".

  Definition witness_machine_state : State :=
    {| stack := [VArgument 5; VNull; VOther 99];
       ip := 3; exc := None; events := []; oparg := 1;
       cached_function_version := 0; pep523_hooked := false;
       frame_stack_space := true; recursion_remaining := 2 |}.

  Definition witness : FixedPurposeState :=
    {| fixed_non_py_state :=
         {| machine_state := witness_machine_state;
            generic_vectorcall_completion := CallReturned 10;
            raw_vectorcall_completion := CallReturned 10;
            periodic_exception := None |};
       fixed_callable_tag := 7;
       fixed_exact_cfunction := true;
       fixed_meth_o := true;
       fixed_cfunction_nonnull := true;
       fixed_recursion_ok := true;
       fixed_direct_completion := CallReturned 20 |}.

  Definition mutated_guard (input : FixedPurposeState) : bool :=
    match decode_physical_one_arg
      (fixed_machine_state input) with
    | Some view =>
        match view_callable view with
        | VOther tag => (match view_self view with VNull => true | _ => false end) && (true)
        | _ => false
        end
    | None => false
    end.

  Definition mutated_specialized (input : FixedPurposeState) : Outcome :=
    if mutated_guard input then
      match decode_physical_one_arg (fixed_machine_state input) with
      | Some view => complete_fixed_direct CallLen input view
      | None => raise_without_pop
          (fixed_machine_state input) EInternalInvariant
      end
    else Deoptimized (fixed_machine_state input).

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_fixed_purpose CallLen witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_fixed_call witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_cda55fc38a2fc65fb0bd.

Print Assumptions GuardMutation_cda55fc38a2fc65fb0bd.guard_necessary.
