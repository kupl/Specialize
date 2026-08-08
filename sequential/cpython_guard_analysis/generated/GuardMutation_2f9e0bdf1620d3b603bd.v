From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_subscr Require Import SubscriptGetitem.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_2f9e0bdf1620d3b603bd.
  Import CPythonSubscriptGetitem.

  Definition mutation_identity : string := "2f9e0bdf1620d3b603bdb656f1af4989e67b987418e8e00f4fe78043e532ce6c".
  Definition cached_function : py_function :=
    {| function_id := 42; function_version := 8;
       function_arity := 2; function_result := 42 |}.
  Definition generic_function : py_function :=
    {| function_id := 99; function_version := 7;
       function_arity := 2; function_result := 99 |}.
  Definition witness_type : heap_type_snapshot :=
    {| heap_type_id := 7;
       heap_type_is_heap := true;
       heap_lookup_getitem := Some generic_function;
       heap_cached_getitem := Some cached_function;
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
        (heap_type_is_heap (object_type container) &&
         match heap_cached_getitem (object_type container) with
         | Some _ => frame_stack_space s
         | None => false
         end)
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
End GuardMutation_2f9e0bdf1620d3b603bd.

Print Assumptions GuardMutation_2f9e0bdf1620d3b603bd.guard_necessary.
