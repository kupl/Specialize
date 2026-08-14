From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallPurpose.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_8e1863635749be6b97c9.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral CPythonCallPurpose.

  Definition mutation_identity : string := "8e1863635749be6b97c95b0a951801285ea5141722eb839d265e8a28f114ec69".
  Definition is_null_value (value : value) : bool :=
    match value with VNull => true | _ => false end.
  Definition witness_state : State :=
    {| stack := [VArgument 2; VArgument 1; VOther 88; VOther 9];
       ip := 3; exc := None; events := []; oparg := 2;
       cached_function_version := 0; pep523_hooked := false;
       frame_stack_space := true; recursion_remaining := 2 |}.
  Definition witness : PurposeState :=
    {| purpose_machine_state := witness_state;
       purpose_callable_cache_tag := 9;
       purpose_callable_is_type := false;
       purpose_type_vectorcall := false;
       purpose_type_immutable := false;
       purpose_self_list_compatible := false;
       purpose_lock_acquired := true;
       purpose_heap := [];
       purpose_generic_completion := PurposeReturned 10 [];
       purpose_fast_completion := PurposeReturned 10 [];
       purpose_periodic_exception := None |}.

  Definition raw_isinstance_view (s : State) : option call_view :=
    match stack s with
    | cls :: instance :: _ :: callable :: rest =>
        Some {| view_args := [cls; instance]; view_self := VNull;
                view_callable := callable; view_rest := rest |}
    | _ => None
    end.

  Definition mutated_guard (input : PurposeState) : bool :=
    match stack (purpose_machine_state input) with
    | _ :: _ :: marker :: VOther callable_tag :: _ =>
        (true) && (Nat.eqb callable_tag (purpose_callable_cache_tag input))
    | _ => false
    end.

  Definition mutated_specialized (input : PurposeState) : PurposeOutcome :=
    if mutated_guard input then
      match raw_isinstance_view (purpose_machine_state input) with
      | Some view =>
          complete_purpose (purpose_machine_state input) view
            (purpose_fast_completion input)
      | None => malformed_purpose input
      end
    else PurposeDeoptimized (purpose_machine_state input) (purpose_heap input).

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_purpose CallIsInstance witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_purpose_call CallIsInstance witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_8e1863635749be6b97c9.

Print Assumptions GuardMutation_8e1863635749be6b97c9.guard_necessary.
