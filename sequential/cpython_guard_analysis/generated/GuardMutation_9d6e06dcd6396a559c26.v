From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_9d6e06dcd6396a559c26.
  Import CPythonStoreSubscr.

  Definition mutation_identity : string := "9d6e06dcd6396a559c2692edc5ec34a58900dc0ace8f7248b9e3b536d05b2f1f".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VExactInt index true :: VListSubclass _ items _ :: _ :: _ =>
        lock_available s &&
        match normalized_index index (List.length items) with
        | Some _ => true
        | None => false
        end
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VExactInt index true ::
          VListSubclass identity items behavior :: assigned :: rest =>
          match normalized_index index (List.length items) with
          | Some physical =>
              stored s rest
                (VListSubclass identity
                  (replace_nth items physical (value_payload assigned))
                  behavior)
          | None => raised s (stack s) EInternalInvariant
          end
      | _ => raised s (stack s) EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack :=
         [VExactInt 0 true;
          VListSubclass 7 [10] (MappingStores 42);
          VData 99];
       ip := 4; exc := None; lock_available := true |}.

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_store_subscr StoreListInt witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_store_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_9d6e06dcd6396a559c26.

Print Assumptions GuardMutation_9d6e06dcd6396a559c26.guard_necessary.
