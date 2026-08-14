From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_01fafa4316b958f36916.
  Import CPythonStoreSubscr.

  Definition mutation_identity : string := "01fafa4316b958f369169d2875c1db09961e2ab8d207c2b95b60f56e4ca4989c".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VExactInt _ true :: VList _ _ :: _ :: _ => lock_available s
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VExactInt index true :: VList identity items :: assigned :: rest =>
          match normalized_index index (List.length items) with
          | Some _ => list_store s rest identity items index assigned
          | None => raised s (stack s) EInternalInvariant
          end
      | _ => raised s (stack s) EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VExactInt 0 true; VList 7 []; VData 99];
       ip := 4; exc := None; lock_available := true |}.

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_store_subscr StoreListInt witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_store_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_01fafa4316b958f36916.

Print Assumptions GuardMutation_01fafa4316b958f36916.guard_necessary.
