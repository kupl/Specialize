From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_192ff24fe5f30377c99a.
  Import CPythonStoreSubscr.

  Definition mutation_identity : string := "192ff24fe5f30377c99ae994a39f1fce53518c2f57e7f502e6826826e1c59286".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: VOther _ :: _ :: _ => true
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s
    then raised s (stack s) EInternalInvariant
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VDictKey 1; VOther 7; VData 99];
       ip := 4; exc := None; lock_available := true |}.

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_store_subscr StoreDict witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_store_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_192ff24fe5f30377c99a.

Print Assumptions GuardMutation_192ff24fe5f30377c99a.guard_necessary.
