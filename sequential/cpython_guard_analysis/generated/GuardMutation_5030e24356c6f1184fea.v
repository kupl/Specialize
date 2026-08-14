From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_5030e24356c6f1184fea.
  Import CPythonStoreSubscr.

  Definition mutation_identity : string := "5030e24356c6f1184fea7b2dc5c1069eab6d2ffa98edb319ce19895f9f304916".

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
End GuardMutation_5030e24356c6f1184fea.

Print Assumptions GuardMutation_5030e24356c6f1184fea.guard_necessary.
