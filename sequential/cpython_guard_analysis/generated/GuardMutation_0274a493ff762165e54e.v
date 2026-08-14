From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallOneArg.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_0274a493ff762165e54e.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral CPythonCallOneArg.

  Definition mutation_identity : string := "0274a493ff762165e54e308242c1fa0ddc622100eea279fc026b19b92d85516f".

  Definition witness_machine_state : State :=
    {| stack := [VArgument 5; VArgument 6; VOther 2];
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
            generic_vectorcall_completion := CallRaised ETypeError;
            raw_vectorcall_completion := CallRaised ETypeError;
            periodic_exception := None |};
       one_arg_direct_completion := CallReturned 20 |}.

  Definition mutated_guard (input : OneArgState) : bool :=
    match decode_call (one_arg_machine_state input) with
    | Some view =>
        match view_callable view with
        | VOther tag => Nat.eqb tag 2
        | _ => false
        end
    | None => false
    end.

  Definition mutated_specialized (input : OneArgState) : Outcome :=
    if mutated_guard input then
      match decode_call (one_arg_machine_state input) with
      | Some view => complete_one_arg_direct CallStrOne input view
      | None => raise_without_pop
          (one_arg_machine_state input) EInternalInvariant
      end
    else Deoptimized (one_arg_machine_state input).

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_one_arg CallStrOne witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_one_arg_call witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_0274a493ff762165e54e.

Print Assumptions GuardMutation_0274a493ff762165e54e.guard_necessary.
