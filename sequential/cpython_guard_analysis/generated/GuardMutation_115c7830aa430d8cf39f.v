From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_subscr Require Import SubscriptGetitem.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_115c7830aa430d8cf39f.
  Import CPythonSubscriptGetitem.

  Definition mutation_identity : string := "115c7830aa430d8cf39f3df04067211be338e2ce8c6cda3922c56356f4b138e2".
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
       heap_cached_getitem := Some cached_function;
       heap_cached_getitem_version := 7 |}.
  Definition witness_object : object :=
    {| object_id := 5; object_type := witness_type |}.
  Definition witness_state : State :=
    {| stack := [VIndex 3; VObject witness_object];
       ip := 4; exc := None; events := [];
       pep523_hooked := true;
       frame_stack_space := true |}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: VObject container :: _ => heap_type_is_heap (object_type container) &&
        match heap_cached_getitem (object_type container) with
        | Some getitem =>
            Nat.eqb (function_version getitem)
              (heap_cached_getitem_version (object_type container)) &&
            frame_stack_space s
        | None => false
        end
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
End GuardMutation_115c7830aa430d8cf39f.

Print Assumptions GuardMutation_115c7830aa430d8cf39f.guard_necessary.
