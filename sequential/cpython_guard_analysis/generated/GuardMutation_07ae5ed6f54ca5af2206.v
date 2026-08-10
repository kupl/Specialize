From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallOneArg.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_07ae5ed6f54ca5af2206.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral CPythonCallOneArg.

  Definition mutation_identity : string := "07ae5ed6f54ca5af220673472f5d589bcf1f4038f91b378003b62d7efc822933".

  Definition witness_machine_state : State :=
    {| stack := [VArgument 5; VNull; VOther 99];
       ip := 3;
       exc := None;
       events := [];
       oparg := 1;
       cached_function_version := 0;
       pep523_hooked := false;
       frame_stack_space := true;
       recursion_remaining := 2 |}.

  Definition witness : OneArgState :=
    {| one_arg_non_py_state :=
         {| machine_state := witness_machine_state;
            generic_vectorcall_completion := CallReturned 10;
            raw_vectorcall_completion := CallReturned 10;
            periodic_exception := None |};
       one_arg_direct_completion := CallReturned 20 |}.

  Definition mutated_guard (input : OneArgState) : bool :=
    match decode_call (one_arg_machine_state input) with
    | Some view =>
        match view_callable view with
        | VOther tag => match view_self view with VNull => true | _ => false end
        | _ => false
        end
    | None => false
    end.

  Definition mutated_specialized (input : OneArgState) : Outcome :=
    if mutated_guard input then
      match decode_call (one_arg_machine_state input) with
      | Some view => complete_one_arg_direct CallTupleOne input view
      | None => raise_without_pop
          (one_arg_machine_state input) EInternalInvariant
      end
    else Deoptimized (one_arg_machine_state input).

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_one_arg CallTupleOne witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_one_arg_call witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_07ae5ed6f54ca5af2206.

Print Assumptions GuardMutation_07ae5ed6f54ca5af2206.guard_necessary.
