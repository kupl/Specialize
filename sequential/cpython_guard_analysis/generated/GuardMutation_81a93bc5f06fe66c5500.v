From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallFixedPurpose.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_81a93bc5f06fe66c5500.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallFixedPurpose.

  Definition mutation_identity : string := "81a93bc5f06fe66c55006babbf3a8c437e2d8eefa04bfb7b04f8bb3605dba1ad".

  Definition witness_machine_state : State :=
    {| stack := [VArgument 5; VNull; VOther 7];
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
       fixed_meth_o := false;
       fixed_cfunction_nonnull := true;
       fixed_recursion_ok := true;
       fixed_direct_completion := CallReturned 20 |}.

  Definition mutated_guard (input : FixedPurposeState) : bool :=
    match decode_call (fixed_machine_state input) with
    | Some view =>
        match view_callable view with
        | VOther tag =>
            Nat.eqb tag (fixed_callable_tag input) &&
            (fixed_exact_cfunction input &&
             (true &&
              (Nat.eqb (oparg (fixed_machine_state input) + has_self (view_self view)) 1 && fixed_recursion_ok input)))
        | _ => false
        end
    | None => false
    end.

  Definition mutated_specialized (input : FixedPurposeState) : Outcome :=
    if mutated_guard input then
      match decode_call (fixed_machine_state input) with
      | Some view => complete_fixed_direct CallBuiltinO input view
      | None => raise_without_pop
          (fixed_machine_state input) EInternalInvariant
      end
    else Deoptimized (fixed_machine_state input).

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_fixed_purpose CallBuiltinO witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_fixed_call witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_81a93bc5f06fe66c5500.

Print Assumptions GuardMutation_81a93bc5f06fe66c5500.guard_necessary.
