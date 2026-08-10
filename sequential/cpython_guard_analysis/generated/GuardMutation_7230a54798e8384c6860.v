From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallOneArg.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_7230a54798e8384c6860.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral CPythonCallOneArg.

  Definition mutation_identity : string := "7230a54798e8384c6860a383a27cf2b4bf4f94e2d932be7c7c57e4caae4efa0e".

  Definition witness_machine_state : State :=
    {| stack := [VArgument 5; VArgument 6; VOther 1];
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
        | VOther tag => Nat.eqb tag 1
        | _ => false
        end
    | None => false
    end.

  Definition mutated_specialized (input : OneArgState) : Outcome :=
    if mutated_guard input then
      match decode_call (one_arg_machine_state input) with
      | Some view => complete_one_arg_direct CallTypeOne input view
      | None => raise_without_pop
          (one_arg_machine_state input) EInternalInvariant
      end
    else Deoptimized (one_arg_machine_state input).

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_one_arg CallTypeOne witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_one_arg_call witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_7230a54798e8384c6860.

Print Assumptions GuardMutation_7230a54798e8384c6860.guard_necessary.
