From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_5624132e7b3303d01b88.
  Import CPythonToBool.

  Definition mutation_identity : string := "5624132e7b3303d01b88b1b14922cb24b588414657420c40143339c95c10a18e".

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
End GuardMutation_5624132e7b3303d01b88.

Print Assumptions GuardMutation_5624132e7b3303d01b88.relaxed_guard_refinement.
