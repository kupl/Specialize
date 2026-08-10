From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_a416b886fc47834c63f5.
  Import CPythonStoreSubscr.

  Definition mutation_identity : string := "a416b886fc47834c63f5ed402613379f221a222e9efed29a7b4ac6cf72923efe".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: VMapping _ _ :: _ :: _ => true
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s
    then raised s (stack s) EInternalInvariant
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VDictKey 1; VMapping 7 (MappingStores 42); VData 99];
       ip := 4; exc := None; lock_available := true |}.

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_store_subscr StoreDict witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_store_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_a416b886fc47834c63f5.

Print Assumptions GuardMutation_a416b886fc47834c63f5.guard_necessary.
