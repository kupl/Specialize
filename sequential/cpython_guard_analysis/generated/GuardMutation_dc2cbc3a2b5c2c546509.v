From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallPurpose.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_dc2cbc3a2b5c2c546509.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral CPythonCallPurpose.

  Definition mutation_identity : string := "dc2cbc3a2b5c2c546509414de4a5d60c84b984cf83af2fa1faa0f4a935615334".
  Definition is_other (value : value) : bool :=
    match value with VOther _ => true | _ => false end.
  Definition witness_state : State :=
    {| stack := [VArgument 1; VNull; VOther 9];
       ip := 3; exc := None; events := []; oparg := 1;
       cached_function_version := 0; pep523_hooked := false;
       frame_stack_space := true; recursion_remaining := 2 |}.
  Definition witness : PurposeState :=
    {| purpose_machine_state := witness_state;
       purpose_callable_cache_tag := 9;
       purpose_callable_is_type := false;
       purpose_type_vectorcall := false;
       purpose_type_immutable := false;
       purpose_self_list_compatible := true;
       purpose_lock_acquired := true;
       purpose_heap := [];
       purpose_generic_completion := PurposeReturned 10 [];
       purpose_fast_completion := PurposeReturned 10 [];
       purpose_periodic_exception := None |}.

  Definition mutated_guard (input : PurposeState) : bool :=
    match physical_list_append_view (purpose_machine_state input) with
    | Some view =>
        match view_callable view with
        | VOther callable_tag =>
            (Nat.eqb callable_tag (purpose_callable_cache_tag input)) &&
            ((true) &&
             ((purpose_self_list_compatible input) && purpose_lock_acquired input))
        | _ => false
        end
    | None => false
    end.

  Definition raw_fast (input : PurposeState) : PurposeOutcome :=
    match physical_list_append_view (purpose_machine_state input) with
    | Some view =>
        if is_other (view_self view) &&
           (purpose_self_list_compatible input &&
            purpose_lock_acquired input) then
          complete_purpose (purpose_machine_state input) view
            (purpose_fast_completion input)
        else malformed_purpose input
    | None => malformed_purpose input
    end.

  Definition mutated_specialized (input : PurposeState) : PurposeOutcome :=
    if mutated_guard input then raw_fast input
    else PurposeDeoptimized (purpose_machine_state input) (purpose_heap input).

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_purpose CallListAppend witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_purpose_call CallListAppend witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_dc2cbc3a2b5c2c546509.

Print Assumptions GuardMutation_dc2cbc3a2b5c2c546509.guard_necessary.
