From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallPurpose.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_f71384fa21cbb5bdc596.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral CPythonCallPurpose.

  Definition mutation_identity : string := "f71384fa21cbb5bdc5968f3df1fe03e17bba5d6f93a03e2bc3f7398145fa2a36".
  Definition witness_state : State :=
    {| stack := [VArgument 1; VNull; VOther 9];
       ip := 3; exc := None; events := []; oparg := 1;
       cached_function_version := 0; pep523_hooked := false;
       frame_stack_space := true; recursion_remaining := 2 |}.
  Definition witness : PurposeState :=
    {| purpose_machine_state := witness_state;
       purpose_callable_cache_tag := 9;
       purpose_callable_is_type := true;
       purpose_type_vectorcall := false;
       purpose_type_immutable := true;
       purpose_self_list_compatible := false;
       purpose_lock_acquired := true;
       purpose_heap := [];
       purpose_generic_completion := PurposeReturned 10 [];
       purpose_fast_completion := PurposeReturned 10 [];
       purpose_periodic_exception := None |}.

  Definition mutated_guard (input : PurposeState) : bool :=
    match decode_call (purpose_machine_state input) with
    | Some view =>
        match view_callable view with
        | VOther _ => purpose_callable_is_type input
        | _ => false
        end
    | None => false
    end.

  Definition raw_fast (input : PurposeState) : PurposeOutcome :=
    if purpose_callable_is_type input && purpose_type_vectorcall input then
      match decode_call (purpose_machine_state input) with
      | Some view =>
          apply_purpose_periodic (purpose_periodic_exception input)
            (complete_purpose (purpose_machine_state input) view
              (purpose_fast_completion input))
      | None => malformed_purpose input
      end
    else malformed_purpose input.

  Definition mutated_specialized (input : PurposeState) : PurposeOutcome :=
    if mutated_guard input then raw_fast input
    else PurposeDeoptimized (purpose_machine_state input) (purpose_heap input).

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_purpose CallBuiltinClass witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_purpose_call CallBuiltinClass witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_f71384fa21cbb5bdc596.

Print Assumptions GuardMutation_f71384fa21cbb5bdc596.guard_necessary.
