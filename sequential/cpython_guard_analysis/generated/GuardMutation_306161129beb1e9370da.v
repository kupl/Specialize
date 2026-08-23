From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallFixedPurpose.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_306161129beb1e9370da.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallFixedPurpose.

  Definition mutation_identity : string := "306161129beb1e9370daa5cef370f200637e62379eaac8728e0b8a9f061ca9c3".

  Definition witness_machine_state : State :=
    {| stack := [VArgument 5; VNull; VOther 7];
       ip := 3; exc := None; events := []; oparg := 1;
       cached_function_version := 0; pep523_hooked := false;
       frame_stack_space := true; recursion_remaining := 2 |}.

  Definition witness : FixedPurposeState :=
    {| fixed_non_py_state :=
         {| machine_state := witness_machine_state;
            generic_vectorcall_completion := CallRaised ERecursionError;
            raw_vectorcall_completion := CallRaised ERecursionError;
            periodic_exception := None |};
       fixed_callable_tag := 7;
       fixed_exact_cfunction := true;
       fixed_meth_o := true;
       fixed_cfunction_nonnull := true;
       fixed_recursion_ok := false;
       fixed_direct_completion := CallReturned 20 |}.

  Definition mutated_guard (input : FixedPurposeState) : bool :=
    match decode_call (fixed_machine_state input) with
    | Some view =>
        match view_callable view with
        | VOther tag =>
            Nat.eqb tag (fixed_callable_tag input) &&
            (fixed_exact_cfunction input &&
             (fixed_meth_o input &&
              (Nat.eqb (oparg (fixed_machine_state input) + has_self (view_self view)) 1 && true)))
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
End GuardMutation_306161129beb1e9370da.

Print Assumptions GuardMutation_306161129beb1e9370da.guard_necessary.
