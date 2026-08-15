From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_5dbc9ba1aa4c6efb2274.
  Import CPythonStoreSubscr.

  Definition mutation_identity : string := "5dbc9ba1aa4c6efb22747e28f285cd19fa67b2a7941db986381ba8292e1b9b77".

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
End GuardMutation_5dbc9ba1aa4c6efb2274.

Print Assumptions GuardMutation_5dbc9ba1aa4c6efb2274.guard_necessary.
