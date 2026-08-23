From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_subscr Require Import SubscriptGetitem.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_ab5261b93c7472e2d7d8.
  Import CPythonSubscriptGetitem.

  Definition mutation_identity : string := "ab5261b93c7472e2d7d86cf16d763a4c0720fda1da2eadf77198c7e88a5dece9".
  Definition cached_function : py_function :=
    {| function_id := 42; function_version := 7;
       function_arity := 2; function_result := 42 |}.
  Definition generic_function : py_function :=
    {| function_id := 99; function_version := 7;
       function_arity := 2; function_result := 42 |}.
  Definition witness_type : heap_type_snapshot :=
    {| heap_type_id := 7;
       heap_type_is_heap := true;
       heap_lookup_getitem := Some generic_function;
       heap_cached_getitem := None;
       heap_cached_getitem_version := 7 |}.
  Definition witness_object : object :=
    {| object_id := 5; object_type := witness_type |}.
  Definition witness_state : State :=
    {| stack := [VIndex 3; VObject witness_object];
       ip := 4; exc := None; events := [];
       pep523_hooked := false;
       frame_stack_space := true |}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: VObject container :: _ => negb (pep523_hooked s) &&
        (heap_type_is_heap (object_type container) && frame_stack_space s)
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | subscript :: VObject container :: rest =>
          match heap_cached_getitem (object_type container) with
          | Some getitem => trusted_getitem_frame_fast s rest container subscript getitem
          | None => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_getitem witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_binary_subscr_getitem witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_ab5261b93c7472e2d7d8.

Print Assumptions GuardMutation_ab5261b93c7472e2d7d8.guard_necessary.
