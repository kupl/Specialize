From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_13c9588ea95868b13855.
  Import CPythonToBool.

  Definition mutation_identity : string := "13c9588ea95868b138553f88df5f5c45031e406244d09ee52a5791fe9122c691".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | item :: _ => is_exact_int_ignoring_compactness item
    | [] => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | item :: rest => finish s rest (trusted_truth_fast item)
      | [] => raise_without_pop s EInternalInvariant
      end
    else Deoptimized s.

  Theorem relaxed_guard_refinement :
    forall s,
      mutated_guard s = true ->
      contextual_refinement
        (mutated_specialized s)
        (generic_to_bool s).
  Proof.
    intros [stk pc pending] Hguard.
    destruct stk as [|item rest]; [discriminate|].
    destruct item; simpl in Hguard; try discriminate; reflexivity.
  Qed.
End GuardMutation_13c9588ea95868b13855.

Print Assumptions GuardMutation_13c9588ea95868b13855.relaxed_guard_refinement.
