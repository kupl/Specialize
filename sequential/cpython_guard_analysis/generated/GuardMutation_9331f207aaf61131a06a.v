From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallFixedPurpose.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_9331f207aaf61131a06a.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallFixedPurpose.

  Definition mutation_identity : string := "9331f207aaf61131a06aae2715db0a24fc7a39ef0cde358c7ae32688a34fffa3".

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
End GuardMutation_9331f207aaf61131a06a.

Print Assumptions GuardMutation_9331f207aaf61131a06a.guard_necessary.
