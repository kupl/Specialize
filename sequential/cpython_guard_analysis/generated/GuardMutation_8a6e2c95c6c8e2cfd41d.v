From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_8a6e2c95c6c8e2cfd41d.
  Import CPythonStoreSubscr.

  Definition mutation_identity : string := "8a6e2c95c6c8e2cfd41d08eee11329ce247e73fa4b4394b3e0051b923af1b24c".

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
End GuardMutation_8a6e2c95c6c8e2cfd41d.

Print Assumptions GuardMutation_8a6e2c95c6c8e2cfd41d.guard_necessary.
