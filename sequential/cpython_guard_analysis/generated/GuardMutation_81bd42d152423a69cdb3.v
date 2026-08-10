From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_81bd42d152423a69cdb3.
  Import CPythonStoreSubscr.

  Definition mutation_identity : string := "81bd42d152423a69cdb3d9e6f0d73c0a35bd59e4795a5cfc8e26bc87cfa96e12".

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
End GuardMutation_81bd42d152423a69cdb3.

Print Assumptions GuardMutation_81bd42d152423a69cdb3.guard_necessary.
